/* PRE Ops module: warehouses (apps/ops/MODULES.md, parity in apps/ops/parity/warehouses.md).
   Lives on the site object (dock capacity, this week, logistics forecast, actuals, late POs), a dock-day object, the
   overview (network roll-up), settings (capacity calculator) and the queue (over-cap days).
   Logic copied from IMD v1 (thr, isHeavy, suggest, outsideOn: Warehouses tab + Rules) and the UNIS month view
   (months(), build(), buildNov(), weekHTML, trackChart) and IMD v2 (whMoves, whCost, unisRates, whKpiHTML).
   Calculator inputs are per viewer (localStorage); "handled" marks on dock days are shared (OPS.store). */
(() => {
  const F = OPS.feed('warehouses');
  const esc = OPS.esc, n0 = OPS.n0;
  const S = OPS.store('warehouses');
  const LS = 'preops.warehouses.v1';
  const LSUI = 'preops.warehouses.ui';
  const blankC = () => ({capDir: {}, cap: {}, outside: {}, show: {}, minHeavy: null, relMult: null, build: {}});
  let C = blankC(), UI = {off: 0, run: '', period: 'mtd', track: 'in', fcMonth: 'Dec 2026', week: null, calc: null, cat: '', whAll: false};
  try { Object.assign(C, JSON.parse(localStorage.getItem(LS) || '{}')); } catch (e) {}
  try { Object.assign(UI, JSON.parse(localStorage.getItem(LSUI) || '{}'), {week: null, calc: null}); } catch (e) {}
  const saveC = () => { try { localStorage.setItem(LS, JSON.stringify(C)); } catch (e) {} };
  const saveUI = () => { try { localStorage.setItem(LSUI, JSON.stringify({off: UI.off, run: UI.run, period: UI.period, track: UI.track, fcMonth: UI.fcMonth, cat: UI.cat, whAll: UI.whAll})); } catch (e) {} };

  // ---------- dates (IMD v1 helpers) ----------
  const pad = n => String(n).padStart(2, '0');
  const dn = i => Date.UTC(+i.slice(0, 4), +i.slice(5, 7) - 1, +i.slice(8, 10)) / 864e5;
  const fromDn = n => { const d = new Date(n * 864e5); return d.getUTCFullYear() + '-' + pad(d.getUTCMonth() + 1) + '-' + pad(d.getUTCDate()); };
  const add = (i, n) => fromDn(dn(i) + n);
  const dow = i => new Date(dn(i) * 864e5).getUTCDay();
  const DOW = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  const fmtL = d => d === 'OVERDUE' ? 'Late arrivals' : DOW[dow(d)] + ' ' + OPS.fd(d);
  const f0 = v => Math.round(+v || 0).toLocaleString('en-US');
  const usd = v => (+v < 0 ? '−$' : '$') + f0(Math.abs(+v || 0));
  const usdk = v => (Math.abs(+v) >= 1000 ? '$' + f0(v / 1000) + 'K' : usd(v));
  const pl = v => v == null ? '–' : (+v < 0 ? '(' + f0(-v) + ')' : f0(v));
  const dol = (v, sign) => v == null ? '–' : (+v < 0 ? '(' : '') + (sign ? '$' : '') + f0(Math.abs(+v)) + (+v < 0 ? ')' : '');
  const when = at => { try { const d = new Date(at); return d.toLocaleString('en-US', {month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit'}); } catch (e) { return ''; } };

  if (!F) { OPS.register({name: 'warehouses', sections: {site: () => ({title: 'Dock capacity and forecast', html: '<p class="note">Warehouse data was not built for this refresh (data/warehouses.json missing).</p>', order: 5})}}); return; }

  const T = F.T, R = F.rules, L = F.loads;
  const WH = R.wh; const whById = Object.fromEntries(WH.map(w => [w.id, w]));
  const label = id => (whById[id] || {}).label || OPS.SITE?.[id] || id;
  const whRoute = id => OPS.D.sites[id] ? 'site-' + OPS.slug(id) : 'wh-' + OPS.slug(id);
  const siteGo = id => OPS.D.sites[id] ? OPS.siteLink(id) : OPS.link('wh-' + OPS.slug(id), label(id));
  // cells: wh -> day -> {in: [load idx], out: [...]}
  const CELLS = {}, CATC = {};
  for (const [w, d, day, i] of F.ev) { const c = ((CELLS[w] ||= {})[day] ||= {in: [], out: []}); c[d].push(i); }
  // IMD v2 shipment categories (catOf, cut from the v2 page in the feed): a dock view can show one category only, and then
  // its heavy-day line is worked out on that category's loads, as v2 catWarehouses does
  const CATS = [['pr', 'Production runs'], ['fc', 'FG to fulfillment centers'], ['po', 'Purchase orders'], ['ot', 'Other']];
  const catCells = k => { if (!k) return CELLS; if (CATC[k]) return CATC[k]; const o = CATC[k] = {};
    for (const [w, d, day, i] of F.ev) if (L[i].cat === k) { const c = ((o[w] ||= {})[day] ||= {in: [], out: []}); c[d].push(i); } return o; };
  let CC = CELLS;
  const withCat = (k, fn) => { const keep = CC; CC = catCells(k); try { return fn(); } finally { CC = keep; } };
  const cell = (id, d) => (CC[id] || {})[d] || {in: [], out: []};
  const days = off => [...Array(R.window)].map((_, i) => add(T, off + i));

  // ---------- capacity rules: Derek's RULES (shared) + this viewer's calculator (IMD v1 Rules tab inputs) ----------
  const minHeavy = () => C.minHeavy != null ? C.minHeavy : R.minHeavy;
  const relMult = () => C.relMult != null ? C.relMult : R.relMult;
  const capOf = id => C.cap[id] != null && C.cap[id] !== '' ? +C.cap[id] : (R.cap[id] != null ? R.cap[id] : null);
  const showWh = w => C.show[w.id] != null ? C.show[w.id] : w.show;
  const dirCap = id => { const o = Object.assign({}, (R.capDir || {})[id] || {}, (C.capDir || {})[id] || {}); for (const k of Object.keys(o)) if (o[k] == null || o[k] === '') delete o[k]; return (o.in != null || o.out != null) ? o : null; };
  const capTxt = dc => [dc.in != null ? `${dc.in} in` : '', dc.out != null ? `${dc.out} out` : ''].filter(Boolean).join(' · ');
  const outside = id => +C.outside[id] || 0;
  const outsideOn = (id, d) => (d === 'OVERDUE' || dow(d) === 0 || dow(d) === 6) ? 0 : outside(id);
  function stats(id, ds) {  // v1 buildModel grid stats: weekday mean of loads in the window shown
    const wk = ds.filter(d => dow(d) > 0 && dow(d) < 6);
    const tot = wk.reduce((a, d) => a + cell(id, d).in.length + cell(id, d).out.length, 0);
    return {mean: wk.length ? tot / wk.length : 0};
  }
  const thr = (id, ds) => { const c = capOf(id); if (c != null) return {t: c, cap: true}; const dc = dirCap(id); if (dc) return {t: (dc.in != null ? dc.in : 0) + (dc.out != null ? dc.out : 0) || 1, cap: true, dir: dc};
    return {t: Math.max(minHeavy(), Math.ceil(relMult() * (stats(id, ds).mean + outside(id)))), cap: false}; };
  const cellN = (id, d) => { const c = cell(id, d); return c.in.length + c.out.length + outsideOn(id, d); };
  const isHeavy = (id, d, ds) => { if (d === 'OVERDUE') return false; const n = cellN(id, d), t = thr(id, ds); if (t.dir) { const c = cell(id, d); return (t.dir.in != null && c.in.length > t.dir.in) || (t.dir.out != null && c.out.length > t.dir.out); } return t.cap ? n > t.t : n >= t.t; };
  const ruleTxt = (id, ds) => { const t = thr(id, ds); return t.dir ? 'cap ' + capTxt(t.dir) + ' a day' : t.cap ? 'cap ' + t.t + ' a day' : 'no cap set, heavy at ' + t.t + ' or more loads'; };
  // slack to build (v1 buildModel), re-worked only when this viewer overrides a run's build date
  const buildOf = run => C.build[run] || (R.runs[run] || {}).build || null;
  function slackOf(x) {
    if (!C.build[x.run]) return x.slack;
    const b = buildOf(x.run); if (!(x.prod && b && x.flow !== 'out' && x.dest && x.dest === x.coman && x.landing)) return x.slack;
    return dn(b) - dn(x.landing);
  }
  const prioOf = x => { if (!C.build[x.run]) return x.prio; const s = slackOf(x); return !x.prod ? 3 : (s != null && s < 0 ? 0 : (s != null && s <= 2 ? 1 : 2)); };
  const slackTxt = s => s == null ? '—' : (s > 0 ? '+' : s < 0 ? '−' : '') + Math.abs(s) + 'd';
  function suggest(id, day, x, dir, asg, ds) {  // v1 suggest(): move a load off a heavy day to the nearest lighter weekday
    const pr = prioOf(x), sl = slackOf(x);
    if (pr < 2 && !(pr === 2 && sl != null && sl >= 3)) return null;
    let best = null;
    for (const d of ds) {
      if (d === day || dow(d) === 0 || dow(d) === 6) continue;
      if (isHeavy(id, d, ds)) continue;
      const n = cellN(id, d) + (asg[d] || 0), t = thr(id, ds).t, td = thr(id, ds).dir;
      if (td) { const cc = cell(id, d), k = dir === 'in' ? 'in' : 'out'; if (td[k] != null && cc[k].length + (asg[d] || 0) + 1 > td[k]) continue; }
      else { if (n + 1 >= t && !thr(id, ds).cap) continue; if (thr(id, ds).cap && n + 1 > t) continue; }
      const shift = dn(d) - dn(day);
      if (sl != null && sl - shift < 1) continue;
      const dist = Math.abs(shift);
      if (!best || dist < best.dist || (dist === best.dist && shift < 0)) best = {d, n, dist, shift};
    }
    if (best) asg[best.d] = (asg[best.d] || 0) + 1;
    return best;
  }

  // ---------- links ----------
  const tLink = t => OPS.D.tos[t] ? OPS.toLink(t) : esc(t);
  const rLink = r => OPS.D.runs.some(z => z.id === r) ? OPS.runLink(r) : esc(r);
  // the run a load serves: v1's run (Owlery refs / NetSuite tag), else for NetSuite-only TOs and POs the run tag on the TO in NetSuite
  const runOf = x => R.runs[x.run] ? x.run : ((x.tos || []).map(t => (OPS.D.tos[t] || {}).run).find(r => r && R.runs[r]) || x.run);
  const palv = x => x.pal || x.paln || 0;   // Owlery items pallets (v1), else the NetSuite TO pallet count
  const truck = x => (x.tos && x.tos.length ? x.tos.map(tLink).join(', ') : esc(x.id));
  const dayKey = (id, d) => id + ' ' + (d === 'OVERDUE' ? 'late' : d);
  const dayRoute = (id, d) => 'dock-' + OPS.slug(dayKey(id, d));
  const src = x => x.ext === 'PO' ? 'Open PO, by ETA (not a booked truck)' : x.ext === 'TO' ? 'NetSuite TO, no Owlery load' : x.nb ? 'Not booked in Owlery (plan)' : 'Owlery load ' + x.id;
  const nsTag = x => { const t = (x.tos || []).find(z => OPS.D.tos[z]); return t ? OPS.stTag(OPS.D.tos[t].s) : x.ext === 'PO' ? '<span class="note">PO</span>' : ''; };
  const handled = (id, d) => S.get('day:' + id + ':' + d);

  // ---------- dock grid for one site ----------
  const catSel = () => `<label class="note">Freight <select data-mod="warehouses" data-chg="cat" aria-label="Freight category"><option value="">all loads</option>${CATS.map(([k, l]) => `<option value="${k}"${UI.cat === k ? ' selected' : ''}>${esc(l)}</option>`).join('')}</select></label>`;
  const catNote = () => UI.cat ? `<p class="note"><b>${esc((CATS.find(c => c[0] === UI.cat) || [])[1])} only</b> (IMD v2 categories): counts and the heavy-day line use these loads alone. <button class="lk" data-mod="warehouses" data-act="cat" data-v="">Show all loads</button></p>` : '';
  const pager = () => `<button class="btn ghost" data-mod="warehouses" data-act="off" data-v="-14" ${UI.off ? '' : 'disabled'}>‹ Previous 14 days</button>
      <span class="note">${esc(fmtL(days(UI.off)[0]))} to ${esc(fmtL(days(UI.off)[R.window - 1]))}</span>
      <button class="btn ghost" data-mod="warehouses" data-act="off" data-v="14" ${UI.off >= 56 ? 'disabled' : ''}>Next 14 days ›</button>
      ${UI.off ? '<button class="btn ghost" data-mod="warehouses" data-act="off" data-v="0">Back to today</button>' : ''}`;
  const runSel = () => `<label class="note">Run focus <select data-mod="warehouses" data-chg="run" aria-label="Run focus"><option value="">none</option>${Object.keys(R.runs).map(k => `<option value="${esc(k)}"${k === UI.run ? ' selected' : ''}>${esc(k)}</option>`).join('')}</select></label>`;
  function grid(id) { return withCat(UI.cat, () => grid0(id)); }
  function grid0(id) {
    const ds = days(UI.off), cols = ['OVERDUE', ...ds], t = thr(id, ds);
    const rc = UI.run;
    return `<div class="wh-bar" role="group" aria-label="Dock plan dates">${pager()}${runSel()}${catSel()}</div>${catNote()}
    ${UI.off >= 14 ? '<p class="note">Owlery loads are pulled up to about 25 days ahead; past that the grid shows NetSuite TOs and open POs only.</p>' : ''}
    <div class="scroll"><div class="wh-grid">${cols.map(d => {
      const c = cell(id, d), ci = c.in.length, co = c.out.length, ex = outsideOn(id, d), tot = ci + co + ex, hv = isHeavy(id, d, ds);
      const we = d !== 'OVERDUE' && dow(d) % 6 === 0, mine = rc ? [...c.in, ...c.out].filter(i => runOf(L[i]) === rc).length : 0, h = handled(id, d);
      const head = `<span class="wh-d">${d === 'OVERDUE' ? 'Late' : DOW[dow(d)] + '<br>' + esc(OPS.fd(d))}</span>`;
      if (!tot) return `<div class="wh-c ${we ? 'we' : ''}">${head}<span class="wh-n note">·</span></div>`;
      return `<button class="wh-c ${we ? 'we' : ''} ${hv ? 'hv' : ''}" data-go="${esc(dayRoute(id, d))}" title="${esc(fmtL(d))}: ${ci} in, ${co} out${ex ? ', ' + ex + ' outside' : ''}${hv ? ' · over ' + (t.cap ? 'the dock cap' : 'the heavy-day line') : ''}" style="--r:${Math.min(1.6, tot / Math.max(1, t.t)).toFixed(2)}">${head}<b class="wh-n">${tot}</b><small>↓${ci} ↑${co}${ex ? ' +' + ex : ''}</small>${mine ? `<em>● ${mine}</em>` : ''}${h ? '<em class="ok">handled</em>' : ''}</button>`;
    }).join('')}</div></div>
    <p class="note">Big number = loads in and out that day: Owlery loads, NetSuite TOs not booked in Owlery yet, and open POs by ETA. ↓ in, ↑ out, + outside freight (your calculator). Red = ${esc(t.cap ? 'over the dock cap' : 'heavy (no cap set)')}. Pick a day for every load on it.${rc ? ' ● = loads of ' + esc(rc) + '.' : ''}</p>`;
  }

  function calcInline(id) {
    const dc = dirCap(id) || {}, d0 = (R.capDir || {})[id] || {};
    const inp = (k, v, ph, lbl, w) => `<label>${lbl}<input type="number" min="0" step="${w || 1}" class="wh-in" value="${v == null ? '' : esc(v)}" placeholder="${esc(ph)}" data-mod="warehouses" data-chg="${k}" data-v="${esc(id)}" aria-label="${esc(lbl + ' ' + label(id))}"></label>`;
    return `<details class="card wh-calc"${Object.keys(C.capDir[id] || {}).length || C.cap[id] != null || C.outside[id] ? ' open' : ''}><summary><b>Capacity calculator</b> <span class="note">${esc(ruleTxt(id, days(UI.off)))}</span></summary>
      <div class="wh-form">${inp('capin', dc.in, d0.in != null ? 'Derek: ' + d0.in : 'not set', 'Cap in (loads a day)')}${inp('capout', dc.out, d0.out != null ? 'Derek: ' + d0.out : 'not set', 'Cap out (loads a day)')}
      ${inp('cap', C.cap[id], R.cap[id] != null ? 'Derek: ' + R.cap[id] : 'auto', 'Total cap (optional)')}${inp('outside', C.outside[id] || '', '0', 'Outside freight (loads per weekday)')}
      ${inp('minh', C.minHeavy, R.minHeavy, 'Min heavy (loads)')}${inp('relm', C.relMult, R.relMult, 'Multiplier', 0.25)}</div>
      <p class="note">A day is heavy when its loads reach the larger of Min heavy and Multiplier × this dock's weekday average; a cap replaces that rule. Cap in / out flag a day over either side. Outside freight uses the dock but is not in Owlery: it is added to every weekday. Your numbers stay in this browser only; blank = Derek's rule (ASMB 8 in / 8 out, UNIS 3 out, confirmed 12/3). <button class="lk" data-mod="warehouses" data-act="reset" data-v="${esc(id)}">Reset this dock</button></p></details>`;
  }

  function nextKpis(id) {
    const ds = days(0); let i = 0, o = 0, pi = 0, po = 0, hv = [], na = 0;
    for (const d of ds) { const c = cell(id, d); i += c.in.length; o += c.out.length; for (const k of c.in) { pi += palv(L[k]); if (!palv(L[k])) na++; } for (const k of c.out) { po += palv(L[k]); if (!palv(L[k])) na++; } if (isHeavy(id, d, ds)) hv.push(d); }
    const late = cell(id, 'OVERDUE').in.length;
    return {i, o, pi, po, hv, late, na};
  }

  // ---------- this week (UNIS This Week, for every dock, from today's data) ----------
  function weekStart() { const w = dow(T); return w === 0 ? add(T, 1) : w === 6 ? add(T, 2) : add(T, 1 - w); }
  function thisWeek(id) { return withCat(UI.cat, () => thisWeek0(id)); }
  function thisWeek0(id) {
    const ws = weekStart(), wd = [0, 1, 2, 3, 4].map(k => add(ws, k)).filter(d => d >= T);
    const rows = wd.flatMap(d => ['in', 'out'].flatMap(dir => cell(id, d)[dir].map(i => ({d, dir, x: L[i]}))));
    const by = wd.map(d => { const c = cell(id, d); return {d, i: c.in.length, o: c.out.length, pi: c.in.reduce((a, k) => a + palv(L[k]), 0), po: c.out.reduce((a, k) => a + palv(L[k]), 0)}; });
    const mx = Math.max(1, ...by.map(b => b.i + b.o));
    const fw = id === 'UNIS' && F.fc ? (F.fc.weeks || []).find(w => w.w === ws) : null;
    const booked = rows.filter(r => r.x.ext !== 'PO' && !r.x.nb && r.x.ext !== 'TO').length;
    return `<p class="lede" style="margin-bottom:10px">${rows.length ? `${by.reduce((a, b) => a + b.i, 0)} loads in and ${by.reduce((a, b) => a + b.o, 0)} out, ${esc(OPS.fd(wd[0]))} to ${esc(OPS.fd(wd[wd.length - 1]))}; ${booked} of ${rows.length} have an Owlery load, the rest are NetSuite TOs or PO ETAs without a truck.` : 'No loads scheduled at this dock for the rest of this week.'}</p>
    ${fw ? `<p class="note">The UNIS forecast (as of ${esc(F.fc.asof)}) said ${f0(fw.in_total)} pallets in (${f0(fw.in_booked)} booked) and ${f0(fw.out_total)} out (${f0(fw.out_booked)} booked) for the week of ${esc(fw.week)}, ${usd(fw.cost_total)} all-in. <button class="lk" data-mod="warehouses" data-act="week" data-v="in|${esc(fw.week)}">What was in it</button></p>` : ''}
    <div class="bars" style="margin:8px 0 12px">${by.map(b => `<div class="r"><span class="nm">${esc(fmtL(b.d))}</span><span class="track"><i style="width:${b.i / mx * 100}%;background:var(--royal)"></i><i style="width:${b.o / mx * 100}%;background:var(--watch)"></i></span><span class="v">↓${b.i} ↑${b.o}</span></div>`).join('')}</div>
    ${rows.length ? `<div class="scroll"><table class="stack"><thead><tr><th>Day</th><th>Truck</th><th>Dir</th><th class="n">Pallets</th><th>From → to</th><th>NetSuite</th><th>Source</th><th>Broker</th></tr></thead><tbody>${rows.map(r => `<tr><td>${esc(fmtL(r.d))}</td><td>${truck(r.x)}</td><td>${r.dir === 'in' ? '↓ in' : '↑ out'}</td><td class="n">${palv(r.x) ? f0(palv(r.x)) : '?'}</td><td>${esc(r.x.from || '?')} → ${esc(r.x.to || '?')}</td><td>${nsTag(r.x)}</td><td>${esc(src(r.x))}</td><td>${r.x.brk ? esc(r.x.brk) : '<span class="note">NA</span>'}</td></tr>`).join('')}</tbody></table></div>` : ''}`;
  }

  // ---------- warehouse actuals + KPIs (IMD v2 whMoves / whCost / whKpiHTML) ----------
  const WHP = [['mtd', 'Month to date'], ['lm', 'Last month'], ['qtd', 'Quarter to date'], ['ytd', 'Year to date']];
  const WHPV = {mtd: 'last month', lm: 'month before', qtd: 'last quarter'};
  function whRange(t, p) { const m0 = t.slice(0, 7) + '-01'; if (p === 'lm') { const a = add(m0, -1).slice(0, 7) + '-01'; return [a, add(m0, -1)]; }
    if (p === 'qtd') { const m = +t.slice(5, 7), q = String(Math.floor((m - 1) / 3) * 3 + 1).padStart(2, '0'); return [t.slice(0, 4) + '-' + q + '-01', t]; }
    if (p === 'ytd') return [t.slice(0, 4) + '-01-01', t]; return [m0, t]; }
  function whPrev(t, p) { const m0 = t.slice(0, 7) + '-01'; if (p === 'mtd') return whRange(t, 'lm'); if (p === 'lm') { const e = add(add(m0, -1).slice(0, 7) + '-01', -1); return [e.slice(0, 7) + '-01', e]; }
    if (p === 'qtd') { const q0 = whRange(t, 'qtd')[0], e = add(q0, -1); return [whRange(e, 'qtd')[0], e]; } return null; }
  const palOf = x => x.palx || x.pal || x.paln || 0;
  function whMoves(id, a, b) {
    const y = {inL: 0, inP: 0, inNA: 0, outL: 0, outP: 0, outNA: 0, onT: 0, onN: 0, ins: [], outs: []};
    for (const i of F.done) { const x = L[i], p = palOf(x); if (UI.cat && x.cat !== UI.cat) continue;
      if (x.status === 'Delivered' && x.dd && x.dd >= a && x.dd <= b && x.dest === id) { y.inL++; if (p) y.inP += p; else y.inNA++; y.ins.push(x); if (x.ontime != null) { y.onN++; if (x.ontime) y.onT++; } }
      if ((x.status === 'Delivered' || x.status === 'In Progress') && x.pd && x.pd >= a && x.pd <= b && whOfLoc(x.from) === id) { y.outL++; if (p) y.outP += p; else y.outNA++; y.outs.push(x); } }
    return y;
  }
  const whRe = WH.map(w => [w.id, new RegExp(w.re, 'i')]);
  const whOfLoc = n => { n = String(n || '').split(',')[0].trim(); for (const [id, re] of whRe) if (re.test(n)) return id; return null; };
  function unisRates() { const D = (F.fc || {}).drivers || []; if (!D.length) return null; const sm = k => D.reduce((a, x) => a + (+x[k] || 0), 0);
    const ip = sm('in_plt'), op = sm('out_plt'), id = sm('in_deliv'), oo = sm('out_orders'); if (!ip || !op) return null;
    return {src: 'UNIS rate card as used in the logistics forecast (as of ' + F.fc.asof + ')', recv: sm('recv') / ip, store: sm('store') / ip, pick: sm('pick') / op, ordIn: id ? sm('ord_in') / id : 0, ordOut: oo ? sm('ord_out') / oo : 0}; }
  const RATECARD = {UNIS: unisRates};
  function whCost(id, y) { const f = RATECARD[id], r = f && f(); if (!r) return null; return {r, partial: !!(y.inNA || y.outNA), v: y.inP * (r.recv + r.store) + y.inL * r.ordIn + y.outP * r.pick + y.outL * r.ordOut}; }
  function owed(id) {  // v2 nsOwed: NetSuite documents owed on loads at this dock (NetSuite status only)
    const out = [];
    const seen = new Set();
    for (const i of new Set([...F.done, ...F.ev.map(e => e[3])])) { const x = L[i]; const tos = (x.tos || []).filter(t => OPS.D.tos[t] && !['RC', 'CL'].includes(OPS.D.tos[t].s)); if (!tos.length) continue;
      const pf = tos.some(t => OPS.D.tos[t].s === 'PF');
      let o = null, d = null; if (x.status === 'Delivered' && x.dest === id) { o = pf ? 'IF and IR to post' : 'IR to post'; d = x.dd; } else if (x.status === 'In Progress' && pf && whOfLoc(x.from) === id) { o = 'IF to post'; d = x.pd; }
      if (o) for (const t of tos) if (!seen.has(t)) { seen.add(t); out.push({t, o, d, x}); } }
    return out.sort((a, b) => (a.d || '').localeCompare(b.d || ''));
  }
  function actuals(id) {
    const P = UI.period, [a, b] = whRange(T, P), l = whPrev(T, P), A = whMoves(id, a, b), B = l ? whMoves(id, l[0], l[1]) : null;
    const PV = B && (B.inL + B.outL) ? WHPV[P] : null, kA = whCost(id, A), kB = B && whCost(id, B);
    const first = F.done.map(i => L[i]).filter(x => x.status === 'Delivered' && x.dd).map(x => x.dd).sort()[0];
    const pct = y => y.onN ? Math.round(100 * y.onT / y.onN) + '%' : 'NA';
    const plc = (n, na) => `${f0(n)}${na ? ` <span class="note" title="${na} load(s) with no pallet count">+${na} NA</span>` : ''}`;
    const k = (h, v, s) => `<div class="kpi"><b>${v}</b><span>${h}${s ? '<br>' + s : ''}</span></div>`;
    const list = (arr, dir) => arr.length ? `<details><summary>${arr.length} ${dir === 'in' ? 'inbound' : 'outbound'} load${arr.length === 1 ? '' : 's'}</summary><div class="scroll"><table class="stack"><thead><tr><th>${dir === 'in' ? 'Delivered' : 'Picked up'}</th><th>Truck</th><th class="n">Pallets</th><th>From → to</th><th>NetSuite</th>${dir === 'in' ? '<th>On time</th>' : ''}</tr></thead><tbody>${arr.slice().sort((p, q) => ((dir === 'in' ? q.dd : q.pd) || '').localeCompare((dir === 'in' ? p.dd : p.pd) || '')).map(x => `<tr><td>${esc(OPS.fd(dir === 'in' ? x.dd : x.pd))}</td><td>${truck(x)}</td><td class="n">${palOf(x) ? f0(palOf(x)) : 'NA'}</td><td>${esc(x.from || '?')} → ${esc(x.to || '?')}</td><td>${nsTag(x)}</td>${dir === 'in' ? `<td>${x.ontime == null ? '<span class="note">no dates</span>' : x.ontime ? 'yes' : '<b style="color:var(--bad)">late</b>'}</td>` : ''}</tr>`).join('')}</tbody></table></div></details>` : '';
    return `<div class="wh-bar" role="group" aria-label="Period">${WHP.map(([key, lb]) => `<button class="chip" data-mod="warehouses" data-act="period" data-v="${key}" aria-pressed="${P === key}">${lb}</button>`).join('')}${catSel()}</div>${catNote()}
    <p class="note">${esc(OPS.fd(a))} to ${esc(OPS.fd(b))}: loads Owlery shows delivered here (in) or picked up here (out), pallets from the TO's pallet count where known, else the Owlery items.${first && first > a ? ` Owlery history in this build starts ${esc(OPS.fd(first))}, so earlier days are not counted.` : ''} Only loads booked in Owlery are counted: PO deliveries on the vendor's freight are not in Owlery (the forecast's WISE actuals are the full UNIS count). Shipped and received in NetSuite only count once its documents post.</p>
    <div class="kpis">${k('inbound loads', A.inL, PV ? PV + ' ' + B.inL : '')}${k('pallets in', plc(A.inP, A.inNA), '')}${k('outbound loads', A.outL, PV ? PV + ' ' + B.outL : '')}${k('pallets out', plc(A.outP, A.outNA), '')}
      ${k('inbound on time', pct(A), (PV ? PV + ' ' + pct(B) + ' · ' : '') + 'vs Owlery scheduled')}${k('handling cost', kA ? usd(kA.v) + (kA.partial ? ' <span class="note">+ NA</span>' : '') : 'NA', kA ? (PV && kB ? PV + ' ' + usd(kB.v) + ' · ' : '') + 'receive, storage, pick, order fees' : 'no rate card for this dock yet')}</div>
    ${kA ? `<p class="note" title="${esc(kA.r.src)}">Rate card: $${kA.r.recv.toFixed(2)} receive · $${kA.r.store.toFixed(2)} first storage · $${kA.r.pick.toFixed(2)} pick · $${kA.r.ordIn.toFixed(0)} / $${kA.r.ordOut.toFixed(0)} order (in / out), from the logistics forecast drivers (as of ${esc(F.fc.asof)}).</p>` : ''}
    ${list(A.ins, 'in')}${list(A.outs, 'out')}`;
  }

  // ---------- logistics forecast (UNIS month view: UNISFC, as of Dec 7) ----------
  const FC = F.fc;
  const MN = {'Nov 2026': 'November', 'Dec 2026': 'December', 'Jan 2027': 'January'};
  const TITLE = {in: 'Pallets in', out: 'Pallets out', cost: 'Cost'};
  const NOTE = {Actual: 'Counted in WISE. Not a forecast.', Booked: 'A truck or dock time is set (Owlery, UNIS appointment).',
    Ordered: 'PO or TO exists, no truck yet. Spread over the weeks it will really land.', Estimated: 'No order yet. From the build plan and November pace.',
    'Freight out': 'Trucks leaving UNIS that we pay for.', 'Freight in': "Transfers into UNIS. POs ship on the vendor's freight.", 'UNIS fees': 'UNIS rate card: receive, first storage, pick, order fees.'};
  const PARTS = {in: [['Booked', 'in_booked'], ['Ordered', 'in_planned'], ['Estimated', 'in_likely']], out: [['Booked', 'out_booked'], ['Ordered', 'out_planned'], ['Estimated', 'out_likely']],
    cost: [['Freight out', 'freight_out'], ['Freight in', 'freight_in'], ['UNIS fees', 'unis']]};
  const fmtv = (dir, v) => dir === 'cost' ? usd(v) : f0(v);
  let WHY = null;
  const rowsWhy = () => { if (!WHY) { const w = FC.why || {cols: [], rows: []}; WHY = w.rows.map(r => Object.fromEntries(w.cols.map((c, i) => [c, r[i]]))); } return WHY; };
  function months() {  // copied from the UNIS month view months()
    const d = FC, out = {};
    ['Dec 2026', 'Jan 2027'].forEach(m => {
      const wk = d.weeks.filter(w => w.month === m), sum = k => wk.reduce((s, w) => s + +w[k], 0);
      const act = m === 'Dec 2026' ? d.dec_actual : {in_plt: 0, out_plt: 0};
      const st = (d.storage.find(s => s.month === (m === 'Dec 2026' ? 'Dec 1' : 'Jan 1')) || {});
      out[m] = {in: sum('in_total') + +act.in_plt, out: sum('out_total') + +act.out_plt, cost: sum('cost_total') + +(st.bill || 0), start: +st.pallets, bill: +(st.bill || 0), billOn: st.month, billKind: st.kind, wk, act};
    });
    return out;
  }
  const bookedPct = m => { const wk = FC.weeks.filter(w => w.month === m), s = k => wk.reduce((a, w) => a + +w[k], 0); return Math.round((s('in_booked') + s('out_booked')) / ((s('in_total') + s('out_total')) || 1) * 100); };
  function monthCards() {
    const M = months(), n = FC.nov_month || {};
    const card = (m, t, a, b, c, note) => `<button class="card wh-mc" data-mod="warehouses" data-act="month" data-v="${esc(m)}" aria-pressed="${UI.fcMonth === m}"><span class="note">${esc(t)}</span>
      <span class="wh-trio"><span><small>In</small><b>${a}</b></span><span><small>Out</small><b>${b}</b></span><span><small>Cost</small><b>${c}</b></span></span><span class="note">${note}</span></button>`;
    return `<div class="wh-cards">${card('Nov 2026', 'November · actual', f0(n.in_plt), f0(n.out_plt), usdk(n.cost), `forecast said ${f0(n.in_said_m)} in · ${f0(n.out_said_m)} out · no cost`)}
      ${card('Dec 2026', 'December · forecast', f0(M['Dec 2026'].in), f0(M['Dec 2026'].out), usdk(M['Dec 2026'].cost), bookedPct('Dec 2026') + '% booked')}
      ${card('Jan 2027', 'January · forecast', f0(M['Jan 2027'].in), f0(M['Jan 2027'].out), usdk(M['Jan 2027'].cost), 'mostly estimated')}</div>`;
  }
  function weekTable() {
    const ws = weekStart(), rows = FC.weeks, mx = Math.max(1, ...rows.map(r => Math.max(+r.in_total, +r.out_total)));
    const stk = (r, k) => `<span class="wh-stk" aria-hidden="true">${[['booked', 1], ['planned', .55], ['likely', .25]].map(([p, o]) => +r[k + '_' + p] > 0 ? `<i style="width:${+r[k + '_' + p] / mx * 100}%;opacity:${o};background:${k === 'in' ? 'var(--royal)' : 'var(--watch)'}"></i>` : '').join('')}</span>`;
    const nb = (dir, r, part, v) => `<button class="lk" data-mod="warehouses" data-act="week" data-v="${dir}|${esc(r.week)}${part ? '|' + esc(part) : ''}" title="Every PO, TO and truck in this number">${fmtv(dir, v)}</button>`;
    return `<div class="scroll"><table class="stack wh-wk"><thead><tr><th>Week of</th><th class="n">In: booked</th><th class="n">ordered</th><th class="n">estimated</th><th class="n">In total</th><th class="n">Out: booked</th><th class="n">ordered</th><th class="n">estimated</th><th class="n">Out total</th><th class="n">Freight out</th><th class="n">Freight in</th><th class="n">UNIS fees</th><th class="n">Cost</th></tr></thead><tbody>
    ${rows.map(r => `<tr${r.w === ws ? ' class="wh-now"' : ''}><td><b>${esc(r.week)}</b>${r.w < ws ? ' <span class="note">past</span>' : ''}</td>
      ${PARTS.in.map(([p, k]) => `<td class="n">${+r[k] ? nb('in', r, p, r[k]) : '0'}</td>`).join('')}<td class="n"><b>${nb('in', r, '', r.in_total)}</b>${stk(r, 'in')}</td>
      ${PARTS.out.map(([p, k]) => `<td class="n">${+r[k] ? nb('out', r, p, r[k]) : '0'}</td>`).join('')}<td class="n"><b>${nb('out', r, '', r.out_total)}</b>${stk(r, 'out')}</td>
      ${PARTS.cost.map(([p, k]) => `<td class="n">${nb('cost', r, p, r[k])}</td>`).join('')}<td class="n"><b>${nb('cost', r, '', r.cost_total)}</b></td></tr>`).join('')}</tbody></table></div>
    <div class="legend"><span><i style="background:var(--royal)"></i>In</span><span><i style="background:var(--watch)"></i>Out</span><span>dark = booked, mid = ordered, light = estimated</span><span>Highlighted row = the week ahead (as on this dock's This week)</span></div>`;
  }
  function weekHTML(st) {  // UNIS month view weekHTML: what is in each weekly number
    const dir = st.dir, wk = FC.weeks.find(w => w.week === st.key), rows = rowsWhy().filter(r => r.week === st.key && r.dir === dir);
    const parts = PARTS[dir].map(([k, f]) => { const ln = rows.filter(r => r.part === k); return {k, lines: ln, val: wk ? +wk[f] : 0}; }).filter(p => (p.val > 0.4 || p.lines.length) && (!st.part || p.k === st.part));
    const total = wk ? +wk[dir === 'cost' ? 'cost_total' : dir + '_total'] : 0;
    const ref = r => { const t = String(r.ref || ''); return OPS.D.tos[t] ? OPS.toLink(t) : `<b>${esc(t)}</b>`; };
    return `<div class="card wh-why" id="wh-why"><div class="wh-hd"><h4>${st.part ? esc(st.part) + ' · ' : ''}${TITLE[dir]} · week of ${esc(st.key)}</h4><button class="btn ghost" data-mod="warehouses" data-act="week" data-v="">Close</button></div>
      <p><b>${fmtv(dir, st.part && parts[0] ? parts[0].val : total)}</b>${st.part ? '' : ' = ' + parts.map(p => `${fmtv(dir, p.val)} ${dir === 'cost' ? esc(p.k) : esc(p.k.toLowerCase())}`).join(' + ')}</p>
      ${parts.map(p => `<details${(st.part || p.lines.length <= 8) ? ' open' : ''}><summary><b>${esc(p.k)}</b> ${fmtv(dir, p.val)} · ${p.lines.length} line${p.lines.length === 1 ? '' : 's'}</summary><p class="note">${esc(NOTE[p.k] || '')}</p>
        <div class="scroll"><table class="stack"><thead><tr><th>PO / TO / truck</th><th>What</th><th class="n">${dir === 'cost' ? 'Cost' : 'Pallets'}</th><th>How it is worked out</th><th>Source</th></tr></thead><tbody>
        ${p.lines.slice().sort((a, b) => dir === 'cost' ? b.cost - a.cost : b.plt - a.plt).map(r => `<tr><td>${ref(r)}</td><td>${esc(r.what)}</td><td class="n">${dir === 'cost' ? usd(r.cost) : (r.plt < 10 && r.plt % 1 ? (+r.plt).toFixed(1) : f0(r.plt))}</td><td>${esc(r.how)}</td><td class="note">${esc(r.src)}</td></tr>`).join('')}</tbody></table></div></details>`).join('')}
      <p class="note">Forecast as of ${esc(FC.asof)}: a PO or TO on this list is not received until NetSuite shows the IR.</p></div>`;
  }
  // month schedule: pallets drive each cost line (UNIS month view build() / buildNov())
  let CALC = {};
  function costRow(key, lbl, basis, cols, fn, sign, form, extra) {
    const cells = cols.map((c, i) => { const v = fn(c); if (v == null) return {v: '–'}; CALC[key + ':' + i] = form(c, i, v); return {v: dol(v, sign), k: key + ':' + i}; });
    const tot = cols.reduce((a, c) => a + (+fn(c) || 0), 0); CALC[key + ':M'] = form(null, 'M', tot);
    return Object.assign({label: lbl, basis, cells, tot: dol(tot, sign), totK: key + ':M'}, extra || {});
  }
  function schedHTML(m, cols, blocks, note, kind) {
    const td = c => c.wk ? `<td class="n"><button class="lk" data-mod="warehouses" data-act="week" data-v="${esc(c.wk)}" title="The POs, TOs and trucks in this number">${c.v}</button></td>` : c.k ? `<td class="n"><button class="lk wh-cl${UI.calc === c.k ? ' on' : ''}" data-mod="warehouses" data-act="calc" data-v="${esc(c.k)}">${c.v}</button></td>` : `<td class="n">${c.v}</td>`;
    const f = UI.calc && CALC[UI.calc];
    return `<h4 style="margin:14px 0 4px">${esc(MN[m])} · pallets and cost <span class="note">${esc(kind)}</span></h4><p class="note">${note}</p>
    ${f ? `<div class="card wh-formula"><b>How this is worked out</b><br>${esc(f)}</div>` : ''}
    <div class="scroll"><table class="wh-sched"><thead><tr><th></th><th>Basis</th>${cols.map(c => `<th class="n"><span class="note">${esc(c.sub)}</span><br>${esc(c.label)}</th>`).join('')}<th class="n">${esc(MN[m])}</th></tr></thead>
    ${blocks.map(b => `<tbody>${b.title ? `<tr class="wh-bh"><td colspan="${cols.length + 3}">${esc(b.title)}</td></tr>` : ''}${b.rows.map(r => `<tr class="${r.cls || ''}"><td>${r.sub ? '&nbsp;&nbsp;' : ''}${r.label}</td><td class="note">${esc(r.basis || '')}</td>${r.cells.map(td).join('')}${td({v: r.tot, k: r.totK})}</tr>`).join('')}</tbody>`).join('')}</table></div>`;
  }
  function build(m) {
    if (m === 'Nov 2026') return buildNov();
    CALC = {};
    const d = FC, M = months()[m], isDec = m === 'Dec 2026', dv = {}; (d.drivers || []).forEach(r => { dv[r.week] = r; });
    const first = isDec ? {act: true, bill: true, label: 'Dec 1–6', sub: 'actual'} : {bill: true, label: 'Jan 1', sub: 'billing'};
    const cols = [first].concat(M.wk.map(w => ({w, x: dv[w.week] || {}, label: w.week, sub: 'week of'})));
    const lbl = c => c ? (c.w ? 'week of ' + c.w.week : c.label) : MN[m];
    // pallet figures open the loads behind them (UNIS month view drill(): week|dir|week|month|part)
    const U = (fn, dr) => cols.map(c => { const v = fn(c); return {v: pl(v), wk: v != null && dr && c.w ? dr(c) : ''}; });
    const sum = fn => cols.reduce((a, c) => a + (+fn(c) || 0), 0);
    const at = (fn, i) => i === 'M' ? cols.reduce((a, c) => a + (c.w ? +fn(c) || 0 : 0), 0) : fn(cols[i]);
    const wv = k => c => c && c.w ? +c.w[k] : null, xv = k => c => c && c.w ? +c.x[k] : null;
    const units = dir => c => c.act ? +M.act[dir + '_plt'] : c.w ? +c.w[dir + '_total'] : null;
    const blk = dir => {
      const u = units(dir), n1 = dir === 'in' ? xv('in_deliv') : xv('out_orders'), n2 = dir === 'in' ? xv('in_trucks') : xv('out_trucks');
      const lines = dir === 'in' ? [
        ['recv', 'Receiving', '$6.25 / plt · $325 min / truck', xv('recv'), (c, i, v) => { const base = at(u, i) * 6.25, mn = at(xv('recv_min_n'), i); return `Receiving, ${lbl(c)}: ${f0(at(u, i))} pallets × $6.25 = ${usd(base)}, plus ${usd(v - base)} because ${f0(mn)} of the ${f0(at(n1, i))} deliveries are trucks under 52 pallets that pay the $325 minimum = ${usd(v)}`; }],
        ['store', 'First-month storage', '$10.50 / plt received', xv('store'), (c, i, v) => `First-month storage, ${lbl(c)}: ${f0(at(u, i))} pallets received × $10.50 = ${usd(v)}`],
        ['ordin', 'Order fees', '$22 / delivery', xv('ord_in'), (c, i, v) => `Order fees, ${lbl(c)}: ${f0(at(n1, i))} deliveries × $22 = ${usd(v)}`],
        ['frin', 'Freight in', 'Owlery cost / transfer load', wv('freight_in'), (c, i, v) => `Freight in, ${lbl(c)}: ${(+at(n2, i)).toFixed(1)} transfer trucks at their Owlery cost (lane average where no load is booked yet) = ${usd(v)}. POs ride the vendor's freight.`]
      ] : [
        ['pick', 'Picking', '$6.25 / plt shipped', xv('pick'), (c, i, v) => `Picking, ${lbl(c)}: ${f0(at(u, i))} pallets shipped × $6.25 = ${usd(v)}`],
        ['ordout', 'Order fees', '$22 / order', xv('ord_out'), (c, i, v) => `Order fees, ${lbl(c)}: ${(+at(n1, i)).toFixed(0)} orders × $22 = ${usd(v)}`],
        ['frout', 'Freight out', 'Owlery cost / load', wv('freight_out'), (c, i, v) => `Freight out, ${lbl(c)}: ${(+at(n2, i)).toFixed(1)} trucks at their Owlery cost (lane average where not booked yet) = ${usd(v)}`]
      ];
      const cost = c => c && c.w ? lines.reduce((a, l) => a + (+l[3](c) || 0), 0) : null;
      const memo = (isDec ? [['Already happened', 'WISE', c => c.act ? +M.act[dir + '_plt'] : null, null]] : []).concat(PARTS[dir].map(([lab, k]) => [lab, '', wv(k), lab]));
      const drill = part => c => `${dir}|${c.w.week}${part ? '|' + part : ''}`;
      return {title: dir === 'in' ? 'Inbound' : 'Outbound', rows: [
        {label: `<b>${dir === 'in' ? 'Pallets received' : 'Pallets shipped'}</b>`, basis: 'pallets', cells: U(u, drill('')), tot: pl(sum(u)), cls: 'wh-vol'},
        ...memo.map(([lab, bas, fn, part]) => ({sub: 1, label: esc(lab), basis: bas, cells: U(fn, part ? drill(part) : null), tot: pl(sum(fn))})),
        {sub: 1, label: dir === 'in' ? 'Deliveries' : 'Orders', basis: dir === 'in' ? 'trucks + parcels' : 'outbound orders', cells: U(c => c.w ? Math.round(+n1(c)) : null), tot: pl(Math.round(sum(n1)))},
        {sub: 1, label: dir === 'in' ? 'Transfer trucks' : 'Trucks', basis: 'loads we pay freight on', cells: U(c => c.w ? Math.round(+n2(c)) : null), tot: pl(Math.round(sum(n2)))},
        ...lines.map(([key, lab, bas, fn, form], i) => costRow(key, esc(lab), bas, cols, fn, i === 0, form, {sub: 1})),
        costRow(dir === 'in' ? 'cin' : 'cout', `<b>${dir === 'in' ? 'Inbound cost' : 'Outbound cost'}</b>`, '', cols, cost, true, (c, i, v) => `${dir === 'in' ? 'Inbound' : 'Outbound'} cost, ${lbl(c)}: ${lines.map(l => l[1].toLowerCase() + ' ' + usd(at(l[3], i))).join(' + ')} = ${usd(v)}`, {cls: 'wh-sub'}),
        {sub: 1, label: 'Cost per pallet', basis: '', cells: cols.map(c => ({v: c.w && +u(c) ? '$' + (cost(c) / u(c)).toFixed(2) : '–'})), tot: '$' + (sum(cost) / (sum(u) || 1)).toFixed(2)}]};
    };
    let run = M.start; const st = cols.map(c => { if (!c.act && !c.w) return null; const i = units('in')(c), o = units('out')(c), s0 = run; run = s0 + i - o; return {s: s0, i, o, e: run}; });
    const Sx = k => st.map(x => ({v: x ? pl(x[k] * (k === 'o' ? -1 : 1)) : '–'}));
    const bill = c => c && c.bill ? M.bill : null;
    const stor = {title: 'Storage', rows: [
      {label: '<b>Pallets on hand, closing</b>', basis: 'pallets', cells: Sx('e'), tot: pl(run), cls: 'wh-vol'},
      {sub: 1, label: 'Opening', cells: Sx('s'), tot: pl(M.start)}, {sub: 1, label: 'Received', cells: Sx('i'), tot: pl(M.in)}, {sub: 1, label: 'Shipped', cells: Sx('o'), tot: pl(-M.out)},
      costRow('stor', '<b>Storage cost</b>', '$10.50 × pallets on hand on the 1st', cols, bill, true, () => `Storage, billed ${M.billOn}: ${f0(M.start)} pallets on hand × $10.50 = ${usd(M.bill)}${M.billKind === 'Actual' ? ' (UNIS invoice)' : ' (forecast)'}`, {cls: 'wh-sub'})]};
    const bin = blk('in'), bout = blk('out');
    const tc = c => { if (!c) return null; const a = c.w ? +c.w.cost_total : 0, b = +(bill(c) || 0); return c.w || c.bill ? a + b : null; };
    const total = sum(tc), moved = c => c.act ? +M.act.in_plt + +M.act.out_plt : c.w ? +c.w.in_total + +c.w.out_total : null;
    const tot = {title: '', rows: [
      costRow('tot', '<b>Total warehousing cost</b>', '', cols, tc, true, (c, i, v) => `Total, ${lbl(c)}: inbound ${usd(at(x => x && x.w ? +x.w.freight_in + +x.x.recv + +x.x.store + +x.x.ord_in : null, i))} + outbound ${usd(at(x => x && x.w ? +x.w.freight_out + +x.x.pick + +x.x.ord_out : null, i))}${(i === 'M' ? M.bill : bill(cols[i])) ? ' + storage ' + usd(i === 'M' ? M.bill : bill(cols[i])) : ''} = ${usd(v)}`, {cls: 'wh-grand'}),
      {sub: 1, label: 'Cost per pallet handled', basis: 'in + out', cells: cols.map(c => ({v: c.w ? '$' + (+c.w.cost_total / (moved(c) || 1)).toFixed(2) : '–'})), tot: '$' + (total / ((M.in + M.out) || 1)).toFixed(2)}]};
    return schedHTML(m, cols, [bin, bout, stor, tot], `Each block starts with the pallets that move. Pick a $ figure to see what it is multiplied from; pick a pallet figure (or any weekly number in the table above) for the loads behind it.${isDec ? ' Dec 1–6 already happened: pallets from WISE, its handling and freight are not in this forecast; the Dec 1 storage bill is.' : ' The storage bill is charged on Jan 1.'}`, 'forecast');
  }
  function buildNov() {
    CALC = {};
    const d = FC, tr = (d.track || []).filter(r => r.w < '2026-12-01'), n = d.nov_month || {}, nb = d.nov_build || [], st0 = d.storage.find(s => s.month === 'Nov 1') || {}, st1 = d.storage.find(s => s.month === 'Dec 1') || {};
    const cols = tr.map(r => ({r, label: r.week, sub: 'week of'})), blank = cols.map(() => ({v: '–'}));
    const lines = k => nb.filter(r => r.sec === k).map((r, i) => { const key = 'nb' + k + i; CALC[key + ':M'] = `${r.label}: ${r.driver} = ${usd(r.amount)} · ${r.kind}: ${r.source}`;
      return {sub: 1, label: esc(r.label) + (r.kind === 'Actual' ? '' : ' <span class="note">est.</span>'), basis: r.driver, cells: blank, tot: dol(r.amount, i === 0), totK: key + ':M'}; });
    const sub = k => nb.filter(r => r.sec === k).reduce((a, r) => a + +r.amount, 0);
    const blk = dir => ({title: dir === 'in' ? 'Inbound' : 'Outbound', rows: [
      {label: `<b>${dir === 'in' ? 'Pallets received' : 'Pallets shipped'}</b>`, basis: 'pallets (WISE)', cells: cols.map(c => ({v: pl(c.r[dir + '_act'])})), tot: pl(n[dir + '_plt']), cls: 'wh-vol'},
      {sub: 1, label: 'Said that Monday', cells: cols.map(c => ({v: c.r[dir + '_pred'] == null ? 'none' : pl(c.r[dir + '_pred'])})), tot: pl(n[dir + '_said_m'])},
      ...lines(dir), {label: `<b>${dir === 'in' ? 'Inbound cost' : 'Outbound cost'}</b>`, cells: blank, tot: dol(sub(dir), true), cls: 'wh-sub'}]});
    return schedHTML('Nov 2026', cols, [blk('in'), blk('out'),
      {title: 'Storage', rows: [
        {label: '<b>Pallets on hand, Dec 1</b>', basis: 'UNIS bill', cells: blank, tot: pl(st1.pallets), cls: 'wh-vol'},
        {sub: 1, label: 'Opening, Nov 1', basis: 'UNIS bill', cells: blank, tot: pl(st0.pallets)},
        {sub: 1, label: 'Received less shipped', basis: 'WISE', cells: blank, tot: pl(+n.in_plt - +n.out_plt)},
        {sub: 1, label: 'Unexplained', basis: 'bill vs WISE', cells: blank, tot: pl(+st1.pallets - +st0.pallets - (+n.in_plt - +n.out_plt))},
        ...lines('stored'), {label: '<b>Storage cost</b>', cells: blank, tot: dol(sub('stored'), true), cls: 'wh-sub'}]},
      {title: '', rows: [{label: '<b>Total warehousing cost</b>', cells: blank, tot: dol(n.cost, true), cls: 'wh-grand'}, {sub: 1, label: 'Not included', basis: '17 loads with no cost yet', cells: blank, tot: ''}]}],
      'Actual. Pallets from WISE by week (weeks start Monday, so Nov 2 and Nov 30 run past the month); the month column is the calendar month. Costs are for the month: Owlery and Ramp where billed, the UNIS rate card where not (est.). Pick a $ figure to see what it comes from.', 'actual');
  }
  function accuracy() {  // predicted vs actual week by week (trackChart as a table) + each November forecast scored
    const k = UI.track, rows = FC.track || [], F2 = k === 'cost' ? usd : f0;
    const tone = (p, a) => p == null || a == null ? '' : +a > +p ? 'up' : +a < +p ? 'dn' : '';
    const sc = rows.filter(r => r[k + '_pred'] != null && r[k + '_act'] != null && +r[k + '_act']);
    const avg = sc.length ? Math.round(sc.reduce((a, r) => a + Math.abs(+r[k + '_pred'] - +r[k + '_act']) / +r[k + '_act'], 0) / sc.length * 100) : null;
    const mx = Math.max(1, ...rows.flatMap(r => [r[k + '_pred'], r[k + '_act']]).filter(v => v != null).map(Number));
    return `<div class="wh-bar" role="group" aria-label="Measure">${[['in', 'Pallets in'], ['out', 'Pallets out'], ['cost', 'Weekly cost']].map(([v, l]) => `<button class="chip" data-mod="warehouses" data-act="track" data-v="${v}" aria-pressed="${k === v}">${l}</button>`).join('')}
      <b>${avg == null ? 'No week scored yet' : `${sc.length} week${sc.length === 1 ? '' : 's'} scored · off ${avg}% on average`}</b></div>
    <div class="scroll"><table class="stack"><thead><tr><th>Week of</th><th class="n">Predicted that Monday</th><th class="n">Actual${k === 'cost' ? '' : ' (WISE)'}</th><th class="n">Off by</th><th>Bars</th><th>Prediction from</th></tr></thead><tbody>
    ${rows.map(r => { const p = r[k + '_pred'], a = r[k + '_act'], off = p != null && a != null && +a ? Math.round(Math.abs(+p - +a) / +a * 100) : null, t = tone(p, a);
      return `<tr><td>${esc(r.week)}</td><td class="n">${p == null ? 'none' : F2(p)}</td><td class="n">${a == null ? '<span class="note">not yet</span>' : F2(a)}</td><td class="n">${off == null ? (p == null && a != null ? 'n/f' : '') : `<b style="color:${t === 'up' ? 'var(--bad)' : t === 'dn' ? 'var(--watch)' : 'var(--good)'}">${t === 'up' ? '+' : t === 'dn' ? '−' : ''}${off}%</b>`}</td>
        <td style="min-width:120px"><span class="wh-pa"><i style="width:${(+p || 0) / mx * 100}%" class="p" title="predicted"></i><i style="width:${(+a || 0) / mx * 100}%" class="a" title="actual"></i></span></td><td class="note">${esc(r.pred_src || '')}${k === 'cost' && r.cost_note ? ' · ' + esc(r.cost_note) : ''}</td></tr>`; }).join('')}</tbody></table></div>
    <div class="legend"><span><i style="background:var(--idle)"></i>Predicted that Monday</span><span><i style="background:var(--royal)"></i>Actual</span><span>red = actual above the prediction, amber = below, n/f = no forecast that week</span>${k === 'cost' ? '<span>Actual cost = Owlery freight checked to Ramp + UNIS rate card; storage bill not included</span>' : ''}</div>
    <h4 style="margin:16px 0 4px">Each November forecast vs actual</h4>
    <div class="scroll"><table class="stack"><thead><tr><th>Forecast</th><th class="n">Said</th><th class="n">Actual</th><th class="n">Accuracy</th><th>Actual from</th><th>Note</th></tr></thead><tbody>
    ${(FC.nov_score || []).map(r => { const u = v => v == null ? 'none' : r.unit === '$' ? usd(v) : f0(v); return `<tr><td>${esc(r.what)}</td><td class="n">${u(r.said)}</td><td class="n">${u(r.actual)}</td><td class="n">${r.accuracy == null ? 'NA' : `<span class="wh-acc"><i style="width:${Math.max(0, Math.min(100, +r.accuracy))}%"></i></span> ${f0(r.accuracy)}%`}</td><td class="note">${esc(r.source)}</td><td class="note">${esc(r.note)}</td></tr>`; }).join('')}</tbody></table></div>`;
  }
  function storageBills() {
    const rows = FC.storage, mx = Math.max(1, ...rows.map(r => +r.pallets));
    const link = {'Nov 1': 'Nov 2026', 'Dec 1': 'Dec 2026', 'Jan 1': 'Jan 2027'};
    return `<div class="bars">${rows.map(r => `<div class="r"><span class="nm">${link[r.month] ? `<button class="lk" data-mod="warehouses" data-act="month" data-v="${link[r.month]}">${esc(r.month)}</button>` : esc(r.month)}</span><span class="track"><i style="width:${+r.pallets / mx * 100}%;background:var(--royal);opacity:${r.kind === 'Actual' ? 1 : .4}"></i></span><span class="v">${f0(r.pallets)} plt</span></div>`).join('')}</div>
    <div class="scroll"><table class="stack"><thead><tr><th>Billed on</th><th class="n">Pallets on hand</th><th class="n">Bill</th><th>Check</th><th>Kind</th><th>Invoice</th></tr></thead><tbody>${rows.map(r => `<tr><td>${esc(r.month)}</td><td class="n">${f0(r.pallets)}</td><td class="n">${usd(r.bill)}</td><td class="note">${f0(r.pallets)} × $10.50 = ${usd(+r.pallets * 10.5)}</td><td>${esc(r.kind === 'Actual' ? 'Actual' : 'Forecast')}</td><td>${esc(r.invoice || '')}</td></tr>`).join('')}</tbody></table></div>
    <p class="note">UNIS bills storage on the 1st at $10.50 a pallet on hand; light bars are this forecast.</p>
    <h4 style="margin:16px 0 4px">November cost</h4><div class="scroll"><table class="stack"><thead><tr><th>Bucket</th><th class="n">Amount</th><th>Kind</th><th>Source</th><th>Note</th></tr></thead><tbody>${(FC.nov_cost || []).map(r => `<tr><td>${esc(r.bucket)}</td><td class="n">${usd(r.amount)}</td><td>${esc(r.kind)}</td><td class="note">${esc(r.source)}</td><td class="note">${esc(r.note || '')}</td></tr>`).join('')}</tbody></table></div>`;
  }
  function forecast() {
    if (!FC || !FC.weeks) return '<p class="note">No logistics forecast built for this warehouse yet (only UNIS has one). The forecast engine (pre/claude/unis-engine/engine.py) needs its inputs pulled first.</p>';
    const m = ['Nov 2026', 'Dec 2026', 'Jan 2027'].includes(UI.fcMonth) ? UI.fcMonth : 'Dec 2026';
    let sched = ''; try { sched = build(m); } catch (e) { sched = `<p class="note">Could not build the ${esc(MN[m])} schedule: ${esc(e.message)}</p>`; }
    const stale = FC.asof_iso && FC.asof_iso < T;
    return `<p class="lede" style="margin-bottom:10px">Pallets in and out of UNIS Joliet and what they cost: booked (truck or dock time set), ordered (PO or TO, no truck) and estimated (no order yet). <b${stale ? ' style="color:var(--watch)"' : ''}>Forecast as of ${esc(FC.asof)}${stale ? `, ${dn(T) - dn(FC.asof_iso)} days old` : ''}</b>; the weeks before today are history, not a forecast. Pick a month, or any weekly number for the POs, TOs and trucks behind it.</p>
      ${monthCards()}
      <h4 style="margin:16px 0 4px">Week by week</h4>${weekTable()}
      ${UI.week ? weekHTML(UI.week) : ''}
      ${sched}
      <h4 style="margin:18px 0 4px">Forecast accuracy: predicted vs actual</h4>${accuracy()}
      <h4 style="margin:18px 0 4px">Pallets stored at UNIS and the storage bill</h4>${storageBills()}`;
  }

  function pastPOs(id) {
    if (F.pastPO == null) return '<p class="note">Open POs not pulled yet for this date (ns.dock_open_pos).</p>';
    const rows = F.pastPO[id] || [];
    if (!rows.length) return '';
    return `<details><summary><b>${rows.length} open PO${rows.length === 1 ? '' : 's'} past ETA, not received</b> <span class="note">not on the grid; NetSuite open POs ${esc(OPS.fd(F.po_asof))}</span></summary>
      <div class="scroll"><table class="stack"><thead><tr><th>PO</th><th>Vendor</th><th class="n">ETA</th><th class="n">Days late</th><th class="n">Lines</th><th class="n">Open qty</th></tr></thead><tbody>${rows.map(r => `<tr><td><b>${esc(r.id)}</b></td><td>${esc(r.vendor || '')}</td><td class="n">${esc(OPS.fd(r.eta))}</td><td class="n">${r.days}</td><td class="n">${r.lines ?? ''}</td><td class="n">${r.qty == null ? '' : n0(r.qty)}</td></tr>`).join('')}</tbody></table></div>
      <p class="note">An open PO is risk, not coverage: nothing here is received until NetSuite shows the IR.</p></details>`;
  }

  // ---------- network dock plan (IMD v1 gridV: every shown warehouse in one grid, totals row; run mode = docks the run touches) ----------
  function netGrid(whs, fk) { return withCat(UI.cat, () => netGrid0(whs, fk)); }
  function netGrid0(whs, fk) {
    const ds = days(UI.off), cols = ['OVERDUE', ...ds];
    if (UI.cat) { const used = new Set(Object.keys(CC).filter(w => Object.values(CC[w]).some(x => x.in.length + x.out.length))); if (UI.cat === 'fc') (F.fcDocks || []).forEach(w => used.add(w)); whs = WH.filter(w => used.has(w.id) && (!fk || whs.includes(w))); }
    if (!whs.length) return '<p class="note">No warehouses to show.</p>';
    const tot = d => whs.reduce((a, w) => a + cell(w.id, d).in.length + cell(w.id, d).out.length, 0);
    const td = (w, d) => { const c = cell(w.id, d), ci = c.in.length, co = c.out.length, ex = outsideOn(w.id, d), n = ci + co + ex, t = thr(w.id, ds), hv = isHeavy(w.id, d, ds), we = d !== 'OVERDUE' && dow(d) % 6 === 0, h = handled(w.id, d);
      const mine = (fk || UI.run) ? [...c.in, ...c.out].filter(i => runOf(L[i]) === (fk || UI.run)).length : 0;
      if (!n) return `<td class="wh-gc ${we ? 'we' : ''}"><span class="note">·</span></td>`;
      return `<td class="wh-gc ${we ? 'we' : ''} ${hv ? 'hv' : ''}" style="--r:${Math.min(1.6, n / Math.max(1, t.t)).toFixed(2)}"><button data-go="${esc(dayRoute(w.id, d))}" title="${esc(label(w.id) + ', ' + fmtL(d))}: ${ci} in, ${co} out${ex ? ', ' + ex + ' outside' : ''}${hv ? ' · over ' + (t.cap ? 'the dock cap' : 'the heavy-day line') : ''}"><b>${n}</b><small>↓${ci} ↑${co}${ex ? ' +' + ex : ''}</small>${mine ? `<em>● ${mine}</em>` : ''}${h ? '<em class="ok">✓</em>' : ''}</button></td>`; };
    return `<div class="wh-bar" role="group" aria-label="Dock plan dates">${pager()}${fk ? '' : runSel()}${catSel()}</div>${catNote()}
    ${UI.off >= 14 ? '<p class="note">Owlery loads are pulled up to about 25 days ahead; past that the grid shows NetSuite TOs and open POs only.</p>' : ''}
    <div class="scroll"><table class="wh-net"><thead><tr><th class="wh-w">Warehouse</th>${cols.map(d => `<th class="${d !== 'OVERDUE' && dow(d) % 6 === 0 ? 'we' : ''}">${d === 'OVERDUE' ? 'Late' : DOW[dow(d)] + '<br>' + esc(OPS.fd(d))}</th>`).join('')}</tr></thead><tbody>
    ${whs.map(w => `<tr><th class="wh-w">${siteGo(w.id)}<div class="note">${esc(ruleTxt(w.id, ds))}</div></th>${cols.map(d => td(w, d)).join('')}</tr>`).join('')}
    <tr class="wh-tot"><th class="wh-w">All shown</th>${cols.map(d => `<td>${tot(d) || ''}</td>`).join('')}</tr></tbody></table></div>
    <p class="note">Big number = loads in and out that day (Owlery loads, NetSuite TOs not booked in Owlery yet, open POs by ETA, one load each). ↓ in, ↑ out, + outside freight from your calculator. Red = over the dock cap (or heavy where no cap is set). Pick a number for the day's loads and move suggestions.${F.dock_pastPO && Object.keys(F.dock_pastPO).length ? ' Open POs past their ETA and not received, not on the grid: ' + Object.entries(F.dock_pastPO).map(([k, n]) => esc(label(k)) + ' ' + n).join(', ') + '.' : ''}${fk || UI.run ? ' ● = loads of ' + esc(fk || UI.run) + '.' : ''} ✓ = day marked handled.</p>`;
  }
  // IMD v1 Summary "Warehousing" card: heavy days on shown docks, run loads on them, busiest dock-day
  function whCard() {
    const ds = days(0), heavy = [], on = new Set(); let peak = null;
    for (const w of WH) { if (!showWh(w)) continue; for (const d of ds) { if (isHeavy(w.id, d, ds)) { heavy.push([w.id, d]); const c = cell(w.id, d); [...c.in, ...c.out].filter(i => R.runs[L[i].run]).forEach(i => on.add(L[i].id)); } const n = cellN(w.id, d); if (!peak || n > peak.n) peak = {n, w, d}; } }
    const c = on.size ? 'bad' : heavy.length ? 'watch' : 'good';
    return {c, heavy, on, peak, txt: c === 'bad' ? 'Run loads on heavy days' : c === 'watch' ? 'Heavy days ahead' : 'On track'};
  }

  // ---------- site object ----------
  function siteSection(id) {
    if (!whById[id]) return null;
    const k = nextKpis(id), ds = days(0);
    const hvl = k.hv.map(d => OPS.link(dayRoute(id, d), fmtL(d))).join(', ');
    return {order: 5, id: 'wh-cap', title: 'Dock capacity, next 14 days', html: `
      <div class="kpis"><div class="kpi"><b>${k.i}</b><span>loads in · ${f0(k.pi)} pallets</span></div><div class="kpi"><b>${k.o}</b><span>loads out · ${f0(k.po)} pallets</span></div>
        <div class="kpi ${k.hv.length ? 'bad' : 'good'}"><b>${k.hv.length}</b><span>${thr(id, ds).cap ? 'days over the cap' : 'heavy days'}</span></div>
        <div class="kpi ${k.late ? 'bad' : ''}"><b>${k.late}</b><span>late arrivals (in transit, past drop)</span></div>
        <div class="kpi"><b>${F.pastPO ? (F.pastPO[id] || []).length : 'NA'}</b><span>open POs past ETA</span></div></div>
      ${k.hv.length ? `<p class="note"><b>${thr(id, ds).cap ? 'Over the cap' : 'Heavy'}:</b> ${hvl}.</p>` : ''}
      ${grid(id)}${calcInline(id)}${pastPOs(id)}
      ${k.na ? `<p class="note">${k.na} load${k.na === 1 ? '' : 's'} in the 14 days have no pallet count yet (open POs and loads without items in Owlery).</p>` : ''}`};
  }

  function restSections(id) {
    const sec = (sid, title, html) => `<section data-from="warehouses" id="${sid}"><h3>${esc(title)}</h3>${html}</section>`;
    const ow = owed(id);
    return sec('wh-week', 'This week at ' + label(id), thisWeek(id)) + (id === 'UNIS' ? sec('wh-fc', 'Logistics forecast (UNIS)', forecast()) : '')
      + sec('wh-act', 'Warehouse actuals', actuals(id))
      + (ow.length ? sec('wh-owe', `NetSuite to post here (${ow.length})`, `<div class="scroll"><table class="stack"><thead><tr><th>TO</th><th>Owed</th><th class="n">Since</th><th>NetSuite</th><th>Route</th></tr></thead><tbody>${ow.map(o => `<tr><td>${tLink(o.t)}</td><td>${esc(o.o)}</td><td class="n">${esc(OPS.fd(o.d))}</td><td>${OPS.stTag(OPS.D.tos[o.t].s)}</td><td>${esc(o.x.from || '?')} → ${esc(o.x.to || '?')}</td></tr>`).join('')}</tbody></table></div><p class="note">From Owlery delivered / picked-up status vs NetSuite TO status: post the document, then it clears.</p>`) : '');
  }
  // a warehouse with no core site record (no NetSuite TO dock rows today: Nellson, the FCs, First Logistics ...): same views, own object
  function whView(id) {
    if (!whById[id]) return '<p class="note">Unknown warehouse.</p>';
    const k = siteSection(id), tos = Object.keys(OPS.D.tos).filter(t => (OPS.D.tos[t].sites || []).includes(id));
    return `<h2>${esc(label(id))}</h2><p class="lede">Dock plan, this week and actuals from the Owlery loads and NetSuite TOs that touch this dock. ${showWh(whById[id]) ? '' : 'Hidden from the network dock plan by default (settings).'}</p>
      <section data-from="warehouses" id="wh-cap"><h3>${esc(k.title)}</h3>${k.html}</section>${restSections(id)}`;
  }

  // ---------- run object: how the run sits in the dock plan (v1 Warehouses tab, run view) ----------
  function runSection(rid) {
    if (!R.runs[rid] && !(F.touch || {})[rid]) return null;
    const touch = new Set((F.touch || {})[rid] || []); for (const [w, , , i] of F.ev) if (runOf(L[i]) === rid) touch.add(w);
    const whs = UI.whAll ? WH.filter(w => showWh(w) || touch.has(w.id)) : WH.filter(w => touch.has(w.id));
    const ds = days(0); let n = 0; const hv = [];
    for (const w of WH) for (const d of ['OVERDUE', ...ds]) { const c = cell(w.id, d), m = [...c.in, ...c.out].filter(i => runOf(L[i]) === rid).length; n += m; if (m && isHeavy(w.id, d, ds)) hv.push([w.id, d, m]); }
    return {order: 45, id: 'wh-run', title: 'Dock plan for this run', html: `<p class="lede" style="margin-bottom:8px">${n} of this run's loads are on the docks in the next 14 days${hv.length ? `; <b style="color:var(--bad)">${hv.reduce((a, x) => a + x[2], 0)} on ${hv.length} heavy day${hv.length === 1 ? '' : 's'}</b>: ${hv.map(([w, d]) => OPS.link(dayRoute(w, d), label(w) + ' ' + fmtL(d))).join(', ')}` : ', none on a heavy day'}. Every load at the dock counts toward the cap.</p>
      <div class="wh-bar" role="group" aria-label="Warehouses"><button class="chip" data-mod="warehouses" data-act="whall" data-v="run" aria-pressed="${!UI.whAll}">Warehouses this run touches</button><button class="chip" data-mod="warehouses" data-act="whall" data-v="all" aria-pressed="${UI.whAll}">All warehouses</button></div>
      ${whs.length ? netGrid(whs, rid) : '<p class="note">This run has no active loads at a tracked dock.</p>'}`};
  }

  // ---------- dock-day object ----------
  function parseKey(key) { const m = /^(\S+) (late|\d{4}-\d{2}-\d{2})$/.exec(key || ''); return m ? [m[1], m[2] === 'late' ? 'OVERDUE' : m[2]] : [null, null]; }
  function dayView(key) { return withCat(UI.cat, () => dayView0(key)); }
  function dayView0(key) {
    const [id, d] = parseKey(key); if (!id) return '<p class="note">Unknown dock day.</p>';
    const off = d === 'OVERDUE' ? 0 : Math.max(0, Math.min(56, Math.floor((dn(d) - dn(T)) / 14) * 14)), ds = days(off);
    const c = cell(id, d), all = [...c.in.map(i => ({x: L[i], dir: 'in'})), ...c.out.map(i => ({x: L[i], dir: 'out'}))];
    all.sort((a, b) => ((UI.run && runOf(b.x) === UI.run ? 1 : 0) - (UI.run && runOf(a.x) === UI.run ? 1 : 0)) || prioOf(a.x) - prioOf(b.x) || ((slackOf(a.x) == null ? 99 : slackOf(a.x)) - (slackOf(b.x) == null ? 99 : slackOf(b.x))));
    const t = thr(id, ds), hv = isHeavy(id, d, ds), asg = {}, ex = outsideOn(id, d), h = handled(id, d);
    const top = all.filter(z => prioOf(z.x) <= 1);
    return `<h2>${esc(label(id))} · ${esc(fmtL(d))}</h2>
      <p class="lede">${all.filter(z => z.dir === 'in').length} in, ${all.filter(z => z.dir === 'out').length} out${ex ? `, plus ${ex} outside freight` : ''}. ${t.dir ? 'Dock cap ' + esc(capTxt(t.dir)) + ' a day.' : t.cap ? 'Dock cap ' + t.t + ' loads a day.' : 'No dock cap set: heavy at ' + t.t + ' or more loads a day.'} Back to ${siteGo(id)}.</p>${catNote()}
      ${hv ? `<div class="item hi" style="cursor:default"><b>${t.cap ? 'Over the dock cap' : 'Heavy day'}</b><span class="why">Dock first: ${top.length ? top.map(z => truck(z.x)).join(', ') : 'no run-critical loads here'}.</span><div class="act">Move a load that can slide (suggestions below) or confirm the dock can take it.</div></div>` : ''}
      ${d !== 'OVERDUE' ? `<div class="card" style="margin:0 0 18px">${h ? `<b>Handled</b> by ${esc(OPS.nameOf(h.by))}, ${esc(when(h.at))}${h.v && h.v.note ? ': ' + esc(h.v.note) : ''}. <button class="btn ghost" data-mod="warehouses" data-act="unhandle" data-v="${esc(id + ':' + d)}">Reopen</button>`
        : `<label class="note" style="display:block;margin-bottom:6px">What was done (for everyone)<input class="wh-note" id="wh-note" type="text" placeholder="e.g. TO3768 moved to Tue with ASMB" aria-label="What was done"></label><button class="btn" data-mod="warehouses" data-act="handle" data-v="${esc(id + ':' + d)}">Mark handled</button>`}
        ${S.shared() ? '' : '<p class="note">Saved in this browser only until shared storage connects.</p>'}</div>` : ''}
      <div class="scroll"><table class="stack"><thead><tr><th>Truck</th><th>Dir</th><th>Run</th><th class="n">Pallets</th><th>Route</th><th>NetSuite</th><th>Broker</th><th class="n">Before build</th>${hv ? '<th>Move suggestion</th>' : ''}</tr></thead><tbody>
      ${all.map(z => { const x = z.x, sg = hv ? suggest(id, d, x, z.dir, asg, ds) : null, s = slackOf(x);
        return `<tr><td>${truck(x)}<div class="note">${esc(src(x))}</div></td><td>${z.dir === 'in' ? '↓ in' : '↑ out'}</td><td>${rLink(runOf(x))}${runOf(x) !== x.run ? `<div class="note">${esc(x.run)}</div>` : ''}</td><td class="n">${palv(x) || '?'}</td><td>${esc(x.from || '?')} → ${esc(x.to || '?')}</td><td>${nsTag(x)}</td>
          <td>${x.brk ? `<span title="${esc(x.brkSrc || '')}">${esc(x.brk)}</span>` : x.ext === 'PO' ? '<span class="note">PO</span>' : `<span class="note" title="${esc(x.brkSrc || '')}">NA</span>`}</td>
          <td class="n" style="color:${s == null ? 'inherit' : s < 0 ? 'var(--bad)' : s <= 2 ? 'var(--watch)' : 'inherit'}">${slackTxt(s)}</td>${hv ? `<td>${sg ? 'Move to ' + esc(fmtL(sg.d)) : prioOf(x) <= 1 ? 'Hold: protects the build' : 'No lighter day'}</td>` : ''}</tr>`; }).join('')}</tbody></table></div>
      <p class="note">Before build = days between landing and the run's build date at its co-man (negative = lands after the build).${Object.keys(C.build).length ? ' Uses your build-date overrides from settings.' : ''} Only NetSuite counts as shipped or received.</p>`;
  }

  // ---------- overview roll-up ----------
  function overview() {
    const ds = days(0), shown = WH.filter(w => showWh(w) && (CELLS[w.id] || OPS.D.sites[w.id]));
    const rows = shown.map(w => { const k = nextKpis(w.id); return {w, k}; });
    const M = FC && FC.weeks ? months() : null, ws = weekStart(), fw = FC && FC.weeks ? FC.weeks.find(x => x.w === ws) : null;
    const K = whCard(), pill = {bad: 'var(--bad)', watch: 'var(--watch)', good: 'var(--good)'}[K.c];
    return {order: 35, id: 'wh-net', title: 'Dock plan and warehouse capacity', html: `<p class="lede" style="margin-bottom:8px"><b style="color:${pill}">${esc(K.txt)}</b>: ${K.heavy.length} ${K.heavy.length === 1 ? 'day' : 'days'} over the cap or heavy in the next 14 days, ${K.on.size} production-run load${K.on.size === 1 ? '' : 's'} on them${K.peak && K.peak.n ? `. Busiest: ${OPS.link(dayRoute(K.peak.w.id, K.peak.d), K.peak.w.id + ' ' + fmtL(K.peak.d))} (${K.peak.n} loads)` : ''}.</p>
      ${netGrid(WH.filter(w => showWh(w)))}
      <h4 style="margin:16px 0 4px">Next 14 days by dock</h4><div class="scroll"><table class="stack"><thead><tr><th>Dock</th><th class="n">Loads in</th><th class="n">Loads out</th><th class="n">Pallets in / out</th><th>Over cap / heavy</th><th>Rule</th><th class="n">POs past ETA</th></tr></thead><tbody>
      ${rows.map(({w, k}) => `<tr><td>${siteGo(w.id)}</td><td class="n">${k.i}</td><td class="n">${k.o}</td><td class="n">${f0(k.pi)} / ${f0(k.po)}</td><td>${k.hv.length ? k.hv.map(d => OPS.link(dayRoute(w.id, d), fmtL(d))).join(', ') : '<span class="note">none</span>'}${k.late ? ` · <b style="color:var(--bad)">${k.late} late</b>` : ''}</td><td class="note">${esc(ruleTxt(w.id, ds))}</td><td class="n">${F.pastPO ? (F.pastPO[w.id] || []).length : 'NA'}</td></tr>`).join('')}</tbody></table></div>
      ${M ? `<p class="note">UNIS logistics forecast (as of ${esc(FC.asof)}): December ${f0(M['Dec 2026'].in)} pallets in, ${f0(M['Dec 2026'].out)} out, ${usdk(M['Dec 2026'].cost)}; January ${f0(M['Jan 2027'].in)} in, ${f0(M['Jan 2027'].out)} out, ${usdk(M['Jan 2027'].cost)}.${fw ? ` Week of ${esc(fw.week)}: forecast ${f0(fw.in_total)} in / ${f0(fw.out_total)} out; ${cellsWeek('UNIS', ws)} loads scheduled today.` : ''} ${OPS.D.sites.UNIS ? OPS.link('site-unis', 'Open UNIS') : ''}</p>` : ''}
      <p class="note">Counts loads at each dock (Owlery, NetSuite TOs not in Owlery, open POs by ETA). Caps and heavy-day rules follow your capacity calculator (settings).</p>
      <h4 style="margin:16px 0 4px">Warehouse actuals, owned warehouses</h4>${netActuals()}`};
  }
  // IMD v2 whActuals: delivered inbounds and picked-up outbounds at every owned warehouse in the period, priced on its rate card
  function netActuals() {
    const P = UI.period, [a, b] = whRange(T, P), own = F.owned || ['UNIS'];
    const per = own.map(id => ({id, y: whMoves(id, a, b)})).filter(r => r.y.inL + r.y.outL);
    const plc = (n, na) => `${f0(n)}${na ? ` <span class="note" title="${na} load(s) with no pallet count">+${na} NA</span>` : ''}`;
    return `<div class="wh-bar" role="group" aria-label="Period">${WHP.map(([key, lb]) => `<button class="chip" data-mod="warehouses" data-act="period" data-v="${key}" aria-pressed="${P === key}">${lb}</button>`).join('')}${UI.cat ? `<span class="note">${esc((CATS.find(c => c[0] === UI.cat) || [])[1])} only</span>` : ''}</div>
    ${per.length ? `<div class="scroll"><table class="stack"><thead><tr><th>Warehouse</th><th class="n">Inbound loads</th><th class="n">Pallets in</th><th class="n">Outbound loads</th><th class="n">Pallets out</th><th class="n">Inbound on time</th><th class="n">Handling cost</th></tr></thead><tbody>
    ${per.map(({id, y}) => { const k = whCost(id, y); return `<tr><td>${siteGo(id)}</td><td class="n">${y.inL}</td><td class="n">${plc(y.inP, y.inNA)}</td><td class="n">${y.outL}</td><td class="n">${plc(y.outP, y.outNA)}</td><td class="n">${y.onN ? Math.round(100 * y.onT / y.onN) + '%' : '<span class="note">NA</span>'}</td><td class="n">${k ? usd(k.v) + (k.partial ? ' <span class="note">+ NA</span>' : '') : '<span class="note">no rate card yet</span>'}</td></tr>`; }).join('')}</tbody></table></div>`
      : `<p class="note">No loads moved through an owned warehouse ${esc(OPS.fd(a))} to ${esc(OPS.fd(b))}.</p>`}
    <p class="note">${esc(OPS.fd(a))} to ${esc(OPS.fd(b))}. Owned warehouses: UNIS, Summit and the FCs (co-man docks are on their own pages). Owlery delivered (in) and picked up (out); on time = Owlery actual delivery on or before its scheduled date; cost on the warehouse's rate card (UNIS only so far). Pick a warehouse for its loads.</p>`;
  }
  const cellsWeek = (id, ws) => { let i = 0, o = 0; for (let k = 0; k < 7; k++) { const c = cell(id, add(ws, k)); i += c.in.length; o += c.out.length; } return `${i} in / ${o} out`; };

  // ---------- settings: the full calculator ----------
  function settings() {
    const inp = (k, id, v, ph, w) => `<input type="number" min="0" step="${w || 1}" class="wh-in" value="${v == null ? '' : esc(v)}" placeholder="${esc(ph)}" data-mod="warehouses" data-chg="${k}" data-v="${esc(id)}" aria-label="${esc(k + ' ' + label(id))}">`;
    const runs = Object.entries(R.runs).filter(([k]) => OPS.D.runs.some(r => r.id === k && r.days >= -3));
    return {order: 30, id: 'wh-rules', title: 'Dock capacity rules (your calculator)', html: `
      <p class="note">These drive the dock plan on every warehouse, the network roll-up and the over-cap items in your queue. Blank = Derek's rule (shown as the placeholder). Saved in this browser only. <button class="lk" data-mod="warehouses" data-act="reset" data-v="*">Reset all to Derek's rules</button></p>
      <div class="wh-form"><label>Min heavy (loads)${inp('minh', '*', C.minHeavy, R.minHeavy)}</label><label>Multiplier${inp('relm', '*', C.relMult, R.relMult, 0.25)}</label></div>
      <div class="scroll"><table class="stack"><thead><tr><th>Warehouse</th><th>Shown</th><th>Cap in (loads a day)</th><th>Cap out (loads a day)</th><th>Total cap (optional)</th><th>Outside freight (loads per weekday)</th></tr></thead><tbody>
      ${WH.map(w => { const dc = dirCap(w.id) || {}, d0 = (R.capDir || {})[w.id] || {};
        return `<tr><td>${siteGo(w.id)}</td><td><input type="checkbox" ${showWh(w) ? 'checked' : ''} data-mod="warehouses" data-chg="show" data-v="${esc(w.id)}" aria-label="Show ${esc(w.label)}"></td>
        <td>${inp('capin', w.id, dc.in, d0.in != null ? d0.in : 'not set')}</td><td>${inp('capout', w.id, dc.out, d0.out != null ? d0.out : 'not set')}</td><td>${inp('cap', w.id, C.cap[w.id], R.cap[w.id] != null ? R.cap[w.id] : 'auto')}</td><td>${inp('outside', w.id, C.outside[w.id] || '', '0')}</td></tr>`; }).join('')}</tbody></table></div>
      <h4 style="margin:14px 0 4px">Build dates for "before build"</h4><p class="note">Change a live run's build date to see how much room each load has; the run's own date is the placeholder.</p>
      <div class="scroll"><table class="stack"><thead><tr><th>Run</th><th>Co-man</th><th>Build date</th></tr></thead><tbody>${runs.map(([k, v]) => `<tr><td>${rLink(k)}</td><td>${esc(v.coman || '')}</td><td><input type="date" class="wh-in" value="${esc(C.build[k] || v.build || '')}" data-mod="warehouses" data-chg="build" data-v="${esc(k)}" aria-label="Build date ${esc(k)}"></td></tr>`).join('')}</tbody></table></div>`};
  }

  // ---------- queue: days over the cap (or heavy with run loads), next 14 days ----------
  function queue() {
    const ds = days(0), out = [];
    for (const w of WH) { if (!showWh(w) || !CELLS[w.id]) continue; const t = thr(w.id, ds);
      for (const d of ds) { if (!isHeavy(w.id, d, ds) || handled(w.id, d)) continue;
        const c = cell(w.id, d), ls = [...c.in, ...c.out].map(i => L[i]), runL = ls.filter(x => x.prod), crit = ls.filter(x => prioOf(x) <= 1), dd = dn(d) - dn(T);
        if (!t.cap && !runL.length) continue;   // v1 Warehousing card: heavy without run loads is a watch, not an action
        const sev = Math.min(84, (dd <= 3 ? 70 : dd <= 7 ? 58 : 46) + (crit.length ? 8 : runL.length ? 4 : 0));
        out.push({sev, kind: 'other', group: 'trucks', obj: 'dock:' + w.id + ':' + d, go: dayRoute(w.id, d),
          title: `${w.label}: ${t.cap ? 'over the dock cap' : 'heavy dock day'} ${fmtL(d)}`,
          why: `${c.in.length} in, ${c.out.length} out (${ruleTxt(w.id, ds)})` + (crit.length ? '; run-critical: ' + [...new Set(crit.map(x => (x.tos[0] || x.id)))].join(', ') : runL.length ? '; carries run loads' : ''),
          act: 'Open the day: move a load that can slide or confirm the dock'}); } }
    return out;
  }

  // ---------- wiring ----------
  const CSS = `.wh-bar{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;margin:6px 0 10px}
.wh-bar select,.wh-in,.wh-note{min-height:36px;border:1px solid var(--rule);border-radius:8px;background:var(--bg);padding:4px 8px}
.wh-in{width:110px}.wh-bar .btn:disabled{opacity:.45;cursor:default}.wh-note{width:100%;margin-top:4px}
.wh-grid{display:grid;grid-template-columns:repeat(15,minmax(54px,1fr));gap:4px;min-width:860px}
.wh-c{display:flex;flex-direction:column;align-items:center;gap:1px;border:1px solid var(--rule);border-radius:8px;padding:6px 2px;background:color-mix(in srgb,var(--sky) calc(var(--r,0)*22%),var(--bg));font-size:12px;color:var(--ink);text-align:center;cursor:pointer}
div.wh-c{cursor:default;background:var(--bg)}.wh-c.we{background:var(--panel)}.wh-c:hover{border-color:var(--royal)}
.wh-c.hv{border:2px solid var(--bad);background:color-mix(in srgb,var(--bad) 12%,var(--bg))}
.wh-c .wh-d{color:var(--mute);font-size:11px;line-height:1.2}.wh-c .wh-n{font:700 20px/1.1 "Inter Tight",Inter,sans-serif}.wh-c small{color:var(--mute)}.wh-c em{font-style:normal;font-weight:600;color:var(--royal);font-size:11px}.wh-c em.ok{color:var(--good)}
.wh-calc{margin:14px 0}.wh-calc summary{cursor:pointer}.wh-form{display:flex;flex-wrap:wrap;gap:10px 16px;margin:10px 0}.wh-form label{display:flex;flex-direction:column;font-size:13px;color:var(--mute);gap:2px}
.wh-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr));gap:10px;margin:0 0 10px}
.wh-mc{display:flex;flex-direction:column;gap:6px;text-align:left;background:var(--bg);cursor:pointer}.wh-mc[aria-pressed=true]{outline:2px solid var(--royal)}
.wh-trio{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}.wh-trio small{display:block;color:var(--mute);font-size:12px}.wh-trio b{font:700 22px/1.1 "Inter Tight",Inter,sans-serif;font-variant-numeric:tabular-nums}
.wh-stk{display:flex;height:6px;margin-top:3px;background:var(--panel);border-radius:3px;overflow:hidden;min-width:60px}.wh-stk i{display:block;height:100%}
.wh-wk tr.wh-now td{background:var(--tint)}
.wh-why{margin:12px 0}.wh-hd{display:flex;justify-content:space-between;gap:8px;align-items:center;flex-wrap:wrap}.wh-hd h4{margin:0;font-size:16px}
.wh-sched td,.wh-sched th{white-space:nowrap}.wh-sched .wh-bh td{font-weight:700;background:var(--panel)}.wh-sched .wh-sub td{font-weight:600;border-top:1px solid var(--ink)}.wh-sched .wh-grand td{font-weight:700;border-top:2px solid var(--ink)}.wh-sched .wh-vol td{background:var(--tint)}
.wh-cl.on{background:color-mix(in srgb,var(--sky) 30%,transparent)}.wh-formula{margin:8px 0;background:var(--tint)}
.wh-pa{display:flex;flex-direction:column;gap:2px}.wh-pa i{display:block;height:6px;border-radius:2px}.wh-pa i.p{background:var(--idle)}.wh-pa i.a{background:var(--royal)}
.wh-acc{display:inline-block;width:60px;height:8px;border-radius:4px;background:var(--panel);overflow:hidden;vertical-align:middle}.wh-acc i{display:block;height:100%;background:var(--royal)}
.wh-net{border-collapse:separate;border-spacing:3px;min-width:900px}.wh-net th,.wh-net td{padding:0;border:0;text-align:center;font-size:12px}
.wh-net thead th{color:var(--mute);font-weight:500;line-height:1.2;padding:2px}.wh-net th.we{color:var(--idle)}
.wh-net .wh-w{text-align:left;min-width:150px;padding:4px 6px;font-weight:500;vertical-align:middle}.wh-net .wh-w .note{font-size:11px;font-weight:400}
.wh-gc{border:1px solid var(--rule)!important;border-radius:6px;background:color-mix(in srgb,var(--sky) calc(var(--r,0)*22%),var(--bg));min-width:50px;height:52px}
.wh-gc.we{background:var(--panel)}.wh-gc.hv{border:2px solid var(--bad)!important;background:color-mix(in srgb,var(--bad) 12%,var(--bg))}
.wh-gc button{all:unset;cursor:pointer;display:flex;flex-direction:column;align-items:center;justify-content:center;width:100%;height:100%;color:var(--ink)}
.wh-gc button:focus-visible{outline:2px solid var(--royal)}.wh-gc:hover{border-color:var(--royal)!important}
.wh-gc b{font:700 17px/1.1 "Inter Tight",Inter,sans-serif}.wh-gc small{color:var(--mute);font-size:11px}.wh-gc em{font-style:normal;font-weight:600;color:var(--royal);font-size:11px}.wh-gc em.ok{color:var(--good)}
.wh-tot td{font-weight:700;color:var(--mute);padding:4px 0!important}.wh-tot th{color:var(--mute)}
.wh-net .wh-w{position:sticky;left:0;z-index:1;background:var(--bg)}
@media(max-width:600px){.wh-net .wh-w{min-width:104px}.wh-net .wh-w .note{display:none}}
@media(max-width:600px){.wh-in{width:90px}}`;

  OPS.addObject('wh', {label: 'Warehouse', keys: () => WH.filter(w => !OPS.D.sites[w.id]).map(w => w.id), render: whView});
  OPS.addObject('dock', {label: 'Dock day', keys: () => { const k = new Set(); for (const [w, , day] of F.ev) if (day === 'OVERDUE' || (day >= T && day < add(T, 70))) k.add(dayKey(w, day)); return [...k]; }, render: dayView});

  OPS.register({
    name: 'warehouses',
    init() { const s = document.createElement('style'); s.textContent = CSS; document.head.appendChild(s); },
    sections: {
      overview: () => overview(),
      settings: () => settings(),
      site: id => siteSection(id),
      run: id => runSection(id),
    },
    after(kind, arg, main) {
      if ((kind !== 'site' || !whById[arg]) && kind !== 'wh') { if (UI.scrollTo) { const el = main.querySelector('#' + UI.scrollTo); UI.scrollTo = null; if (el) el.scrollIntoView({block: 'start'}); } return; }
      // the rest of the site object: this week, the forecast (UNIS), actuals, NetSuite owed. One section each, in order.
      if (kind === 'site') {
        const anchor = main.querySelector('#wh-cap'); if (!anchor) return;
        const tmp = document.createElement('div'); tmp.innerHTML = restSections(arg);
        let at = anchor; for (const n of [...tmp.children]) { at.after(n); at = n; }
      }
      if (UI.scrollTo) { const el = main.querySelector('#' + UI.scrollTo); UI.scrollTo = null; if (el) el.scrollIntoView({block: 'start'}); }
    },
    on(act, el) {
      const v = el.dataset.v;
      if (act === 'off') { UI.off = v === '0' ? 0 : Math.max(0, Math.min(56, UI.off + +v)); saveUI(); return OPS.redraw(); }
      if (act === 'run') { UI.run = el.value; saveUI(); return OPS.redraw(); }
      if (act === 'cat') { UI.cat = el.value != null && el.tagName === 'SELECT' ? el.value : (v || ''); saveUI(); return OPS.redraw(); }
      if (act === 'whall') { UI.whAll = v === 'all'; saveUI(); UI.scrollTo = 'wh-run'; return OPS.redraw(); }
      if (act === 'period') { UI.period = v; saveUI(); UI.scrollTo = 'wh-act'; return OPS.redraw(); }
      if (act === 'track') { UI.track = v; saveUI(); UI.scrollTo = 'wh-fc'; return OPS.redraw(); }
      if (act === 'month') { UI.fcMonth = v; UI.calc = null; saveUI(); UI.scrollTo = 'wh-fc'; const cur = OPS.current(); if (cur !== 'site-unis') return OPS.show('site-unis'); return OPS.redraw(); }
      if (act === 'week') { if (!v) { UI.week = null; return OPS.redraw(); } const [dir, key, part] = v.split('|'); UI.week = {dir, key, part}; UI.scrollTo = 'wh-why'; if (OPS.current() !== 'site-unis') return OPS.show('site-unis'); return OPS.redraw(); }
      if (act === 'calc') { UI.calc = UI.calc === v ? null : v; UI.scrollTo = null; return OPS.redraw(); }
      if (act === 'reset') { if (v === '*') C = blankC(); else { delete C.capDir[v]; delete C.cap[v]; delete C.outside[v]; delete C.show[v]; } saveC(); return OPS.redraw(); }
      if (act === 'handle') { const note = (document.getElementById('wh-note') || {}).value || ''; S.set('day:' + v, {status: 'handled', note: note.trim().slice(0, 300)}); return; }
      if (act === 'unhandle') { S.set('day:' + v, null); return; }
      // change events (data-chg)
      const num = el.value === '' ? null : +el.value;
      if (act === 'capin' || act === 'capout') { const k = act === 'capin' ? 'in' : 'out'; (C.capDir[v] ||= {})[k] = num; }
      else if (act === 'cap') C.cap[v] = num;
      else if (act === 'outside') C.outside[v] = num;
      else if (act === 'minh') C.minHeavy = num || null;
      else if (act === 'relm') C.relMult = num || null;
      else if (act === 'show') C.show[v] = el.checked;
      else if (act === 'build') { if (el.value && el.value !== (R.runs[v] || {}).build) C.build[v] = el.value; else delete C.build[v]; }
      else return;
      saveC(); OPS.redraw();
    },
    queue,
  });
})();
