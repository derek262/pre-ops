/* Scorecard (apps/ops/MODULES.md). OTIF to SLA and to the logistics plan per run, NetSuite posting lag (per run, per owner,
   the close-out tracker and Chuck's four areas), on time by shipment category, carriers, and the Shipments and
   Live | Archived filters. Logic ported from IMD v1/v2 (otifProd, otifLog, lagStats, rmLagHTML/lagHTML, otdBy, catOf):
   see feeds/scorecard.py and parity/scorecard.md. */
(() => {
const O = window.OPS, esc = O.esc, fd = O.fd, slug = O.slug;
const S = O.store('scorecard');
let F = null, AREA = 'rm', FLOW = {}, TOR = {};
const AREAS = {rm: ['Raw material logistics', ['All', 'TO IF', 'TO IR', 'PO IR'], 'All raw materials', 'raw-material IFs and IRs',
    'TO item fulfillments and receipts and PO item receipts with a packaging or raw material item, from 8/1/2026; HallPass sites excluded.', 'Sites, last 90 days'],
  fg: ['Finished good logistics', ['All', 'TO IF', 'TO IR'], 'All finished goods', 'finished-good IFs and IRs (co-man to FC)',
    'TO item fulfillments and receipts on finished-good transfer orders from the manufacturers into the fulfillment centers (Chuck\'s FG location lists), from 8/1/2026.', 'Lanes (manufacturer > FC), last 90 days'],
  mfg: ['Manufacturing', ['All', 'PO IR'], 'All outsourced PO receipts', 'outsourced PO item receipts at the manufacturers',
    'Item receipts on outsourced purchase orders (form 644) at the finished-good manufacturers, from 8/1/2026.', 'Manufacturers, last 90 days'],
  so: ['Retail fulfillment', ['All', 'SO IF'], 'All SO fulfillments', 'sales-order item fulfillments',
    'Sales order item fulfillments, from 8/1/2026; HallPass sites excluded.', 'Ship-from sites, last 90 days']};
const COL = {All: 'var(--ink)', 'TO IF': 'var(--sky)', 'TO IR': 'var(--good)', 'PO IR': 'var(--watch)', 'SO IF': 'var(--sky)'};
const pct = (a, b) => b ? Math.round(100 * a / b) : null;
const P = v => v == null ? '<span class="note">NA</span>' : v + '%';
const r1 = x => x == null ? 'NA' : String(Math.round(x * 10) / 10);
const tag = (cls, t, title) => `<span class="tag" style="${{g: 'background:color-mix(in srgb,var(--good) 16%,transparent);color:var(--good)', x: 'background:color-mix(in srgb,var(--bad) 14%,transparent);color:var(--bad)', w: 'background:color-mix(in srgb,var(--watch) 18%,transparent);color:var(--watch)', s: ''}[cls] || ''}"${title ? ` title="${esc(title)}"` : ''}>${esc(t)}</span>`;
const fdy = d => d ? fd(d) + (d.slice(0, 4) !== O.asof.slice(0, 4) ? ' ' + d.slice(0, 4) : '') : '';
const dn = i => Date.UTC(+i.slice(0, 4), +i.slice(5, 7) - 1, +i.slice(8, 10)) / 864e5;
const runOk = k => O.D.runs.some(r => r.id === k);
const runL = k => k ? (runOk(k) ? O.runLink(k) : esc(k)) : '';
const toL = t => O.D.tos[t] ? O.toLink(t) : esc(t);
const carL = c => c ? O.link('carrier-' + slug(c), c) : '<span class="note">NA</span>';
const catL = c => O.link('ship-' + slug(catName(c)), catName(c));
const catName = c => ((F && F.catNames.find(x => x[0] === c)) || [c, c])[1];
const fval = id => { const el = document.getElementById('f_' + id); return el ? el.value : ''; };
const who = r => r ? `${esc(O.nameOf(r.by))}, ${esc(new Date(r.at).toLocaleString('en-US', {month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit'}))}` : '';
const shared = () => S.shared() ? '' : ' <span class="note">(saved in this browser only until the shared store connects)</span>';

/* Manual truck status (v1 MAN / setMan), owned by the trucks module: read from its shared store, never written here.
   Like the old toState it only moves a truck between "not yet due" and "delivered, no date" and between the IF/IR to-do
   lists; NetSuite received or closed always wins, and it never changes OTIF. */
const TOF = {};
const manOf = t => { const TF = O.feed('trucks'); if (!TF) return null;
  if (!TOF._b) { for (const i of TF.items || []) for (const z of i.tos || []) TOF[z] = i; TOF._b = 1; }
  const i = TOF[t]; if (!i) return null; const v = O.store('trucks').get('st_' + String(i.kind === 'x' ? i.id : i.to).replace(/[^A-Za-z0-9]+/g, '_'));
  return v && ['planned', 'transit', 'delivered'].includes(v.v) ? v : null; };
/* toState / trackAll (v1): picked, dropped, IF and IR to post, days waiting */
function stateOf(x) {
  const mo = !x.done && manOf(x.to); let picked = x.picked, dropped = x.dropped;
  if (mo) { if (mo.v === 'planned') { picked = false; dropped = false; } else if (mo.v === 'transit') { picked = true; dropped = false; } else { picked = true; dropped = true; } }
  const needIF = !x.done && picked && !x.hasIF, needIR = !x.done && dropped && !x.hasIR, T = O.asof;
  return {mo, picked, dropped, needIF, needIR, wIF: needIF && x.pickD ? Math.max(0, dn(T) - dn(x.pickD)) : 0, wIR: needIR && x.cur ? Math.max(0, dn(T) - dn(x.cur)) : 0};
}
function track(k) {
  const o = {all: [], done: [], ok: [], ifDo: [], irDo: []};
  for (const x of (F.runs[k] ? F.runs[k].trucks : [])) { const s = {x, ...stateOf(x)}; o.all.push(s);
    if (x.done) o.done.push(s); else if (!s.needIF && !s.needIR) o.ok.push(s); if (s.needIF) o.ifDo.push(s); if (s.needIR) o.irDo.push(s); }
  return o;
}
const desTxt = d => d[0] === 'removed' ? `${d[1]} removed` : d[0] === 'chg' ? `${d[1]} ${O.n0(d[2])} → ${O.n0(d[3])}` : d[0] === 'added' ? `${d[1]} added (${O.n0(d[2])})` : 'closed in NetSuite with no IF or IR';

/* SLA: an override saved in the shared store wins over RULES / the fallback (v1 Rules tab, S.ovr.drop) */
const slaOf = k => { const o = S.get('sla-' + slug(k)), r = F.runs[k] || {}; return o && o.v ? {d: o.v, src: 'override', o} : {d: r.sla, src: r.slaSrc}; };
/* otifProd (v1), per run, with the per-truck verdicts */
function otif(k) {
  const R = F.runs[k], sla = slaOf(k).d, T = O.asof; const o = {ok: 0, late: 0, pend: 0, nodate: 0, fullKnown: 0, pass: 0, rows: [], na: !sla};
  for (const x of (R ? R.trucks : [])) {
    const dd = x.dd || sla; let v;
    if (!dd) v = 'na'; else if (x.dlv) v = x.dlv <= dd ? 'ok' : 'late'; else if (dn(T) > dn(dd)) v = 'late'; else v = (stateOf(x).dropped || x.done) ? 'nodate' : 'pend';
    o.rows.push({x, dd, v, afterBuild: !!(x.dlv && R.build && x.dlv > R.build)});
    if (v === 'ok' || v === 'late') { o[v]++; if (x.oq != null && x.rq != null) { o.fullKnown++; if (v === 'ok' && x.full === 'ok') o.pass++; } }
    else if (v === 'pend' || v === 'nodate') o[v]++;
  }
  o.n = o.ok + o.late; o.pct = o.n ? o.ok / o.n : null; o.otif = o.n && o.fullKnown === o.n ? o.pass / o.n : null;
  return o;
}
const otifMany = ks => ks.map(k => [k, otif(k)]).reduce((a, [k, o]) => { if (o.na) { a.naRuns.push(k); return a; } for (const x of ['ok', 'late', 'pend', 'nodate', 'fullKnown', 'pass']) a[x] += o[x]; return a; }, {ok: 0, late: 0, pend: 0, nodate: 0, fullKnown: 0, pass: 0, naRuns: []});
const fin = a => { a.n = a.ok + a.late; a.pct = a.n ? a.ok / a.n : null; a.otif = a.n && a.fullKnown === a.n ? a.pass / a.n : null; return a; };
/* otifLog (v1): delivered by our planned date, only once the run's plan is loaded */
function otifLog(k) {
  const R = F.runs[k], T = O.asof, o = {ok: 0, late: 0, pend: 0, na: !R || !R.plan};
  if (o.na) return o;
  for (const x of R.trucks) { if (!x.plan) continue; if (x.dlv) x.dlv <= x.plan ? o.ok++ : o.late++; else if (dn(T) > dn(x.plan)) o.late++; else o.pend++; }
  o.n = o.ok + o.late; o.pct = o.n ? o.ok / o.n : null; return o;
}
/* lagStats (v1) */
function lagOf(k) {
  const A = (F.runs[k] ? F.runs[k].trucks : []).flatMap(x => x.lags.map(l => ({t: l[0], doc: l[1], to: x.to, move: l[2], made: l[3], lag: l[4]})));
  const st = a => { const n = a.length; if (!n) return {n: 0, same: 0, pct: null, avg: null, worst: null, w2: null};
    return {n, same: a.filter(x => x.lag === 0).length, pct: a.filter(x => x.lag === 0).length / n * 100, avg: a.reduce((s, x) => s + x.lag, 0) / n, worst: Math.max(...a.map(x => x.lag)), w2: a.filter(x => x.lag <= 2).length / n * 100}; };
  return {all: A, IF: st(A.filter(a => a.t === 'IF')), IR: st(A.filter(a => a.t === 'IR')), both: st(A)};
}
/* variance (v1): trucks landing later than the plan, trucks added, trucks dropped */
function dev(k) {
  const R = F.runs[k]; if (!R || !R.plan) return null;
  const rows = R.trucks.filter(x => x.plan).map(x => ({to: x.to, plan: x.plan, cur: x.cur, dt: x.cur && x.plan ? dn(x.cur) - dn(x.plan) : 0}));
  return {late: rows.filter(r => r.dt > 0).sort((a, b) => b.dt - a.dt), added: [...R.trucks.filter(x => !x.plan).map(x => x.to), ...(R.noTO || [])], gone: R.gone, n: rows.length,
    des: R.trucks.filter(x => x.plan && x.des && x.des.length).map(x => ({to: x.to, des: x.des}))};
}
const fullTag = x => x.full === 'ok' ? tag('g', 'In full') : x.full === 'short' && x.rq > 0 ? tag('x', 'Short', `Received ${O.n0(x.rq)} of ${O.n0(x.oq)}`) : '<span class="note">no receipt</span>';
const verdict = r => r.v === 'ok' ? (r.afterBuild ? tag('x', 'After build') : tag('g', 'On time')) : r.v === 'late' ? (r.x.dlv ? tag(r.afterBuild ? 'x' : 'w', r.afterBuild ? 'After build' : 'After SLA') : tag('x', 'Not delivered, SLA passed'))
  : r.v === 'pend' ? tag('s', 'Not yet due') : r.v === 'nodate' ? tag('w', 'Delivered, no date', 'Owlery or a carrier shows it delivered, but there is no Owlery delivered date and no IF + IR yet') : tag('s', 'No SLA');
const card = (t, v, s, cls) => `<div class="card"><div class="note">${t}</div><div style="font:700 28px/1.15 'Inter Tight',Inter,sans-serif;margin:4px 0${cls ? ';color:var(--' + cls + ')' : ''}">${v}</div><div class="note">${s}</div></div>`;
const grid = h => `<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr));gap:10px;margin:0 0 16px">${h}</div>`;
const otifTxt = o => o.n ? `${Math.round((o.otif != null ? o.otif : o.pct) * 100)}% ${o.otif != null ? 'OTIF' : 'on time'}` : 'NA';

/* ---------- run object ---------- */
function runSection(k) {
  if (!F) return {title: 'Scorecard', html: '<p class="note">Scorecard data was not built for this refresh.</p>', order: 30};
  const R = F.runs[k]; if (!R) return null;
  const sl = slaOf(k), o = otif(k), L = otifLog(k), G = lagOf(k), V = dev(k);
  const slaLine = `<div class="card" style="margin:0 0 14px"><div style="display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center">
    <span><b>SLA (deliver by): ${sl.d ? esc(fdy(sl.d)) : 'not set'}</b> ${sl.src === 'fallback' ? tag('w', 'Fallback', 'No co-man SLA on file: build date minus the fallback days. Confirm it with the co-man.') : sl.src === 'override' ? tag('s', 'Override') : ''}</span>
    <label class="note" style="display:flex;gap:6px;align-items:center">Change <input type="date" value="${esc(sl.d || '')}" data-mod="scorecard" data-chg="sla" data-run="${esc(k)}" aria-label="SLA date for ${esc(k)}"></label>
    ${sl.src === 'override' ? `<button class="btn ghost" data-mod="scorecard" data-act="slareset" data-run="${esc(k)}">Back to ${esc(fdy(R.sla) || 'rules')}</button>` : ''}</div>
    <p class="note" style="margin:6px 0 0">${sl.src === 'override' ? `Set by ${who(sl.o)}. Rules say ${esc(fdy(R.sla) || 'nothing')}.${shared()} ` : ''}${esc(R.slaNote || (R.slaSrc === 'fallback' ? 'No co-man SLA on file.' : 'SLA set in the run rules.'))}</p></div>`;
  const tiles = grid(
    card('OTIF for production', o.n ? otifTxt(o) : o.na ? 'NA' : 'NA', o.n ? `${o.ok} of ${o.n} trucks by the SLA${o.late ? `, ${o.late} late` : ''}${o.pend ? `, ${o.pend} not yet due` : ''}.${o.otif != null ? ` ${o.pass} on time and in full (received quantities).` : ' In full: NA until received quantities are in for every truck.'}` : o.na ? 'Set an SLA date for the run.' : `${o.pend} trucks not yet due.`, o.n ? (o.late ? 'bad' : o.otif != null && o.otif < 1 ? 'watch' : 'good') : '') +
    card('OTIF to logistics plan', L.na ? 'NA' : L.n ? Math.round(L.pct * 100) + '% on time' : 'NA', L.na ? 'No production plan loaded for this run yet.' : L.n ? `${L.ok} of ${L.n} trucks by our planned date${L.pend ? `, ${L.pend} not yet due` : ''}.` : 'Nothing due yet.') +
    card('NetSuite posted in 2 business days', G.both.n ? Math.round(G.both.w2) + '%' : 'NA', G.both.n ? `${G.both.n} document${G.both.n === 1 ? '' : 's'}: IF ${P(G.IF.n ? Math.round(G.IF.w2) : null)}, IR ${P(G.IR.n ? Math.round(G.IR.w2) : null)} within 2 business days. Same day ${Math.round(G.both.pct)}% (IF ${P(G.IF.n ? Math.round(G.IF.pct) : null)}, IR ${P(G.IR.n ? Math.round(G.IR.pct) : null)}), target 80%. Average ${r1(G.both.avg)} business days (IF ${r1(G.IF.avg)}, IR ${r1(G.IR.avg)}), worst ${G.both.worst}.` : 'No IF or IR documents yet.', G.both.n ? (G.both.w2 >= 80 ? 'good' : 'bad') : '') +
    card('Deviation from plan', V ? `${V.late.length} later` : 'NA', V ? `${V.late.length} of ${V.n} trucks land later than planned${V.late.length ? ' (' + V.late.slice(0, 3).map(r => esc(r.to) + ' +' + r.dt + 'd').join(', ') + ')' : ''}. ${V.added.length} added${V.added.length ? ' (' + V.added.slice(0, 4).map(esc).join(', ') + ')' : ''}, ${V.gone.length} dropped${V.gone.length ? ' (' + V.gone.map(esc).join(', ') + ')' : ''}. ${V.des.length} load${V.des.length === 1 ? '' : 's'} changed vs plan.` : 'Needs the run\'s production plan.', V && (V.late.length || V.added.length) ? 'watch' : '') +
    (R.hasReq ? card('Ingredients off plan', `${R.off.length} of ${R.offTotal}`, R.off.length ? R.off.slice(0, 3).map(([n, d]) => esc(n) + ' ' + (d > 0 ? '+' : '−') + O.n0(Math.abs(d))).join(', ') + (R.off.length > 3 ? `, and ${R.off.length - 3} more` : '') + '. Plan vs posted TO lines.' : 'Every ingredient on posted TOs matches the plan.', R.off.length ? 'watch' : 'good') : ''));
  const log = R.runlog ? `<p class="note">Finished run (run log, archived ${esc(fdy(R.runlog.archived))}): ${R.runlog.ok} of ${R.runlog.n} on time to SLA when it closed. ${esc(R.runlog.note || '')}</p>` : R.archived ? '<p class="note">Finished: every TO received or closed in NetSuite.</p>' : '';
  const pvn = V && (V.late.length || V.des.length || V.added.length || V.gone.length) ? `<details style="margin:0 0 12px"><summary>Plan vs now: ${V.late.length} later, ${V.des.length} load${V.des.length === 1 ? '' : 's'} changed, ${V.added.length} added, ${V.gone.length} dropped</summary>
    <div class="scroll"><table class="stack"><thead><tr><th>TO</th><th>Plan</th><th>Now</th><th class="n">Days</th><th>Load changed vs plan</th></tr></thead><tbody>${R.trucks.filter(x => x.plan && ((x.cur && x.cur > x.plan) || (x.des && x.des.length))).map(x => `<tr><td>${toL(x.to)}</td><td>${esc(fdy(x.plan))}</td><td>${esc(fdy(x.cur))}</td><td class="n">${x.cur && x.cur > x.plan ? '+' + (dn(x.cur) - dn(x.plan)) : ''}</td><td>${esc((x.des || []).map(desTxt).join('; '))}</td></tr>`).join('')}
    ${V.added.map(t => `<tr><td>${toL(t)}</td><td class="note">not in the plan</td><td></td><td></td><td>${(R.noTO || []).includes(t) ? 'Owlery load with no TO' : 'added'}</td></tr>`).join('')}${V.gone.map(t => `<tr><td>${esc(t)}</td><td class="note">in the plan</td><td class="note">no longer in NetSuite</td><td></td><td>dropped</td></tr>`).join('')}</tbody></table></div>
    <p class="note">Plan = the run's logistics plan as approved (frozen). Now = Owlery delivered date, else Geneva, else Owlery's delivery date, else the TO dates.</p></details>` : '';
  const rows = o.rows.filter(r => O.inScope(r.x.to));
  const tbl = `<div class="scroll"><table class="stack"><thead><tr><th>TO</th><th>Delivered</th><th>SLA</th><th>On time</th><th>In full</th><th>Plan</th><th>Carrier</th><th class="n">IF lag</th><th class="n">IR lag</th></tr></thead><tbody>${rows.map(r => { const x = r.x, lf = x.lags.find(l => l[0] === 'IF'), lr = x.lags.find(l => l[0] === 'IR');
    return `<tr><td>${toL(x.to)}${x.fix.length ? ` <span class="note" title="${esc('Dates read back from the refresh: ' + x.fix.map(f => f[0] + ' ' + f[1] + ' → ' + (f[2] || '?')).join('; '))}">(date fixed)</span>` : ''}</td><td>${x.dlv ? esc(fdy(x.dlv)) + `<br><span class="note">${esc(x.dsrc)}</span>` : '<span class="note">—</span>'}</td><td>${esc(fdy(r.dd))}</td><td>${verdict(r)}</td>
      <td>${fullTag(x)}${(m => m ? `<br><span class="note" title="${esc('Manual status set by ' + O.nameOf(m.by))}">manual: ${esc(m.v)}</span>` : '')(!x.done && manOf(x.to))}</td><td>${x.plan ? esc(fdy(x.plan)) : '<span class="note">added</span>'}</td>
      <td>${carL(x.carrier)}</td><td class="n">${lf ? lf[4] + 'd' : ''}</td><td class="n">${lr ? lr[4] + 'd' : ''}</td></tr>`; }).join('')}</tbody></table></div>`;
  return {title: 'Scorecard', order: 30, id: 'sc-run', html: slaLine + tiles + log + pvn + tbl +
    `<p class="note">Delivered = Owlery delivered date, else the IR date once IF and IR are both posted. Late if delivered after the SLA, or not delivered and the SLA has passed. Lag = business days from the move to the day the IF or IR was created (Chuck's formula). <button class="btn ghost" data-mod="scorecard" data-act="copy" data-run="${esc(k)}">Copy scorecard text</button></p>`};
}
function runText(k) {
  const R = F.runs[k], o = otif(k), L = otifLog(k), G = lagOf(k), V = dev(k), sl = slaOf(k);
  const f = x => x == null ? 'n/a' : Math.round(x) + '%';
  return [`${k}: scorecard as of ${fd(O.asof)}`, `SLA ${sl.d || 'not set'}${sl.src === 'fallback' ? ' (fallback)' : ''}; builds ${R.build} at ${R.coman}.`,
    `OTIF for production: ${o.n ? otifTxt(o) + ` (${o.ok} of ${o.n} trucks by the SLA${o.late ? ', ' + o.late + ' late' : ''})` : 'NA'}${o.pend ? `, ${o.pend} not yet due` : ''}.`,
    `OTIF to logistics plan: ${L.na ? 'no plan loaded' : L.n ? Math.round(L.pct * 100) + '% (' + L.ok + ' of ' + L.n + ')' : 'nothing due yet'}.`,
    (Tk => `Trucks: ${Tk.all.length} TOs. ${Tk.done.length} closed out in NetSuite, ${Tk.ok.length} on track, ${Tk.ifDo.length} IFs to do, ${Tk.irDo.length} IRs to do.` + (Tk.ifDo.length ? ` IFs to do: ${Tk.ifDo.map(s => s.x.to + ' (' + s.wIF + 'd)').join(', ')}.` : '') + (Tk.irDo.length ? ` IRs to do: ${Tk.irDo.map(s => s.x.to + ' (' + s.wIR + 'd)').join(', ')}.` : ''))(track(k)),
    V ? `Time vs plan: ${V.late.length} of ${V.n} trucks landing later than planned${V.late.length ? ': ' + V.late.map(r => r.to + ' +' + r.dt + 'd').join(', ') : ''}.` : 'Time vs plan: no plan loaded.',
    V ? `Load design: ${V.des.length} trucks changed.${V.des.length ? ' ' + V.des.map(r => r.to + ': ' + r.des.map(desTxt).join('; ')).join(' | ') + '.' : ''}` : '',
    V ? `Added trucks: ${V.added.length}${V.added.length ? ' (' + V.added.join(', ') + ')' : ''}. Dropped trucks: ${V.gone.length}${V.gone.length ? ' (' + V.gone.join(', ') + ')' : ''}.` : '',
    `Same-day logging: IF ${f(G.IF.pct)} (${G.IF.same} of ${G.IF.n}), IR ${f(G.IR.pct)} (${G.IR.same} of ${G.IR.n}). Average lag ${G.both.avg == null ? 'n/a' : r1(G.both.avg)} days, worst ${G.both.worst == null ? 'n/a' : G.both.worst} days. Target 80% same day.`,
    `Late trucks: ${o.rows.filter(r => r.v === 'late').map(r => r.x.to + (r.x.dlv ? ' delivered ' + r.x.dlv : ' not delivered')).join(', ') || 'none'}.`].filter(Boolean).join('\n');
}

/* ---------- overview: network scorecard ---------- */
function trkStats(D) {
  const q = (v, p) => { v = v.slice().sort((a, b) => a - b); if (!v.length) return 0; const k = (v.length - 1) * p, f = Math.floor(k), c = Math.min(f + 1, v.length - 1); return v[f] + (v[c] - v[f]) * (k - f); };
  const b = D.map(r => r[4]), n = b.length;
  return n ? {n, w2: b.filter(v => v <= 2).length / n * 100, sd: b.filter(v => v === 0).length / n * 100, p20: q(b, .2), med: q(b, .5), avg: b.reduce((s, x) => s + x, 0) / n, p80: q(b, .8), p90: q(b, .9)} : {n: 0};
}
/* the old global Scorecard "On time and in full" and "Deviation from plan" (scorecardTab global: otifCard, deviationHTML) over live runs */
function netTiles(ks) {
  const Pn = fin(otifMany(ks)), lg = ks.map(k => [k, otifLog(k)]), Lg = lg.reduce((a, [k, o]) => { if (o.na) a.naRuns.push(k); else { a.ok += o.ok; a.late += o.late; a.pend += o.pend; } return a; }, {ok: 0, late: 0, pend: 0, naRuns: []});
  Lg.n = Lg.ok + Lg.late; Lg.pct = Lg.n ? Lg.ok / Lg.n : null;
  const pk = ks.filter(k => F.runs[k] && F.runs[k].plan), Vs = pk.map(dev), part = pk.length < ks.length ? ` Based on ${pk.length} of ${ks.length} runs that have a plan.` : '';
  const late = Vs.flatMap(v => v.late), added = Vs.flatMap(v => v.added), gone = Vs.flatMap(v => v.gone), des = Vs.flatMap(v => v.des), n = Vs.reduce((a, v) => a + v.n, 0);
  const mk = ks.filter(k => F.runs[k] && F.runs[k].hasReq), off = mk.flatMap(k => F.runs[k].off).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1])), tot = mk.reduce((a, k) => a + F.runs[k].offTotal, 0);
  const na = (o, why) => o.naRuns.length ? ` ${o.naRuns.length} run${o.naRuns.length === 1 ? '' : 's'} not scored (${why}).` : '';
  return card('OTIF for production, live runs', Pn.n ? otifTxt(Pn) : 'NA', Pn.n ? `${Pn.ok} of ${Pn.n} trucks on time to the SLA${Pn.late ? `, ${Pn.late} late` : ''}${Pn.pend ? `, ${Pn.pend} not yet due` : ''}.${Pn.otif != null ? ` ${Pn.pass} on time and in full.` : ' In full: NA until received quantities are in for every truck.'}${na(Pn, 'no SLA date')} ${ks.length} live runs.` : `No delivered trucks to score yet.${na(Pn, 'no SLA date')}`, Pn.n ? (Pn.late ? 'bad' : 'good') : '') +
    card('OTIF to logistics plan, live runs', Lg.n ? Math.round(Lg.pct * 100) + '% on time' : 'NA', Lg.n ? `${Lg.ok} of ${Lg.n} trucks by our planned date${Lg.late ? `, ${Lg.late} late` : ''}${Lg.pend ? `, ${Lg.pend} not yet due` : ''}.${na(Lg, 'no logistics plan loaded')}` : `Nothing due yet.${na(Lg, 'no logistics plan loaded')}`, Lg.n ? (Lg.late ? 'watch' : 'good') : '') +
    card('Deviation from plan, live runs', pk.length ? `${late.length} later` : 'NA', pk.length ? `${late.length} of ${n} trucks in the plan land later than planned. ${added.length} added${added.length ? ' (' + added.slice(0, 4).map(esc).join(', ') + (added.length > 4 ? '…' : '') + ')' : ''}, ${gone.length} dropped, ${des.length} load${des.length === 1 ? '' : 's'} changed.${part}` : 'No production plan loaded for these runs yet.', pk.length && (late.length || added.length) ? 'watch' : pk.length ? 'good' : '') +
    card('Ingredients off plan, live runs', mk.length ? `${off.length} of ${tot}` : 'NA', mk.length ? (off.length ? off.slice(0, 3).map(([nm, d]) => esc(nm) + ' ' + (d > 0 ? '+' : '−') + O.n0(Math.abs(d))).join(', ') + (off.length > 3 ? `, and ${off.length - 3} more` : '') + '. Plan vs quantities on posted TOs.' : 'Every ingredient on posted TOs matches the plan.') + (mk.length < ks.length ? ` Based on ${mk.length} of ${ks.length} runs that have a plan.` : '') : 'Needs the planned quantity of each ingredient.', mk.length ? (off.length ? 'watch' : 'good') : '');
}
function overviewSection() {
  if (!F) return null;
  const life = fval('life'), cat = fval('cat');
  const live = F.live, Pn = fin(otifMany(live)), mt = fin(otifMany(F.mtdRuns)), TD = F.trk.D, TB = F.trk.B, A = trkStats(TD), IF = trkStats(TD.filter(r => r[0] === 'IF')), IR = trkStats(TD.filter(r => r[0] === 'IR'));
  const o5 = TB.filter(x => x[2] > 5).length, fcm = F.cats.fc.mtd, pom = F.cats.po.mtd;
  let h = grid(netTiles(live) +
    card(`OTIF, ${new Date(O.asof + 'T12:00:00').toLocaleString('en-US', {month: 'long'})} to date`, mt.n ? otifTxt(mt) : 'NA', `Production runs built this month: ${mt.n ? mt.ok + ' of ' + mt.n + ' trucks by the SLA' : 'NA'} (${F.mtdRuns.length} runs). FG to FCs on time ${P(fcm.pct)} (${fcm.n} loads) · POs ${P(pom.pct)} (${pom.n}), to Owlery's scheduled date.`) +
    card('NetSuite posted in 2 business days', A.n ? Math.round(A.w2) + '%' : 'NA', A.n ? `IF ${Math.round(IF.w2)}% · IR ${Math.round(IR.w2)}% of ${A.n} documents · same day ${Math.round(A.sd)}% · target 80%. ${esc(F.trk.range || '')}` : 'Close-out tracker not loaded.', A.n ? (A.w2 >= 80 ? 'good' : 'bad') : '') +
    card('Delivered, no IR yet', String(TB.length), o5 ? `${o5} waiting over 5 days` : 'none over 5 days', o5 ? 'bad' : 'good'));
  // by run (live first, then finished; the Live | Archived filter picks one)
  const ks = F.order.filter(k => F.runs[k].trucks.length || F.runs[k].runlog).filter(k => !life || (life === 'arch') === F.runs[k].archived);
  h += `<h4 style="margin:4px 0 6px">By run</h4><div class="scroll"><table class="stack"><thead><tr><th>Run</th><th>SLA</th><th class="n">On time to SLA</th><th class="n">Logistics plan</th><th class="n">Same-day IF/IR</th><th class="n">IF/IR in 2 days</th><th class="n">Avg days to post</th><th>What went wrong</th></tr></thead><tbody>${ks.map(k => {
    const R = F.runs[k], o = otif(k), l = otifLog(k), g = lagOf(k).both, sl = slaOf(k), lt = o.rows.filter(r => r.v === 'late');
    const note = R.runlog ? (R.runlog.note || (R.runlog.late ? R.runlog.late + ' late' : 'Nothing')) : lt.length ? lt.length + ' late: ' + lt.slice(0, 3).map(r => r.x.to).join(', ') + (lt.length > 3 ? '…' : '') : '';
    const sub = `${R.archived ? 'Finished' : 'Live'} · ${esc((F.coname || {})[R.coman] || R.coman || '')}${R.build ? ' · builds ' + esc(fdy(R.build)) : ''} · ${R.trucks.length} truck${R.trucks.length === 1 ? '' : 's'}`;
    const rl = R.runlog, onT = rl && rl.n ? `<span title="${esc('Frozen in the run log when it was archived ' + (rl.archived || '') + '; live recount ' + (o.n ? o.ok + ' of ' + o.n : 'none'))}">${Math.round(100 * rl.ok / rl.n)}% <span class="note">(${rl.ok}/${rl.n})</span></span>` : null;
    return `<tr><td style="min-width:190px">${runL(k)}<br><span class="note">${sub}</span></td><td style="white-space:nowrap">${esc(fdy(sl.d))}${sl.src === 'override' ? ' ' + tag('s', 'override') : sl.src === 'fallback' ? ' ' + tag('w', 'fallback') : ''}</td><td class="n">${onT || (o.n ? Math.round(o.pct * 100) + `% <span class="note">(${o.ok}/${o.n})</span>` : '<span class="note">' + (o.na ? 'no SLA' : 'none due') + '</span>')}</td>
      <td class="n">${l.na ? '<span class="note">no plan</span>' : l.n ? Math.round(l.pct * 100) + '%' : '<span class="note">none due</span>'}</td><td class="n">${g.n ? Math.round(g.pct) + '%' : '<span class="note">NA</span>'}</td><td class="n">${g.n ? Math.round(g.w2) + '%' : '<span class="note">NA</span>'}</td><td class="n">${g.n ? r1(g.avg) : ''}</td><td title="${esc(note)}" style="min-width:200px">${esc(note.length > 70 ? note.slice(0, 68) + '…' : note)}</td></tr>`; }).join('')}</tbody></table></div>`;
  // by category (v2 Scorecard: on time by category)
  h += `<h4 style="margin:18px 0 6px">On time by shipment category</h4><div class="scroll"><table class="stack"><thead><tr><th>Category</th><th class="n">Last 90 days</th><th class="n">Delivered loads</th><th class="n">Late</th><th class="n">Last month</th><th class="n">This month</th><th>Live loads now</th><th class="n">Truck issues</th></tr></thead><tbody>${F.catNames.filter(([c]) => c !== 'ot').map(([c]) => { const x = F.cats[c];
    return `<tr${cat === c ? ' style="background:var(--tint)"' : ''}><td>${catL(c)}</td><td class="n"><b>${x.d90.pct == null ? (c === 'rt' ? '<span class="note">no retail feed yet</span>' : '<span class="note">NA</span>') : x.d90.pct + '%'}</b></td><td class="n">${x.d90.n}</td><td class="n">${x.d90.late}</td><td class="n">${P(x.pm.pct)}</td><td class="n">${P(x.mtd.pct)}</td><td>${liveTxt(c)}</td><td class="n">${issN(c)}</td></tr>`; }).join('')}</tbody></table></div>
    <p class="note">On time = delivered on or before Owlery's scheduled delivery date (OTD, not OTIF). Production runs also carry OTIF to the co-man SLA above. Owlery rows as of ${esc(fd(F.asof.snap))}.</p>`;
  // by carrier
  const cs = Object.keys(F.carriers).map(c => ({c, ...carStats(c)})).sort((a, b) => b.n - a.n);
  h += `<h4 style="margin:18px 0 6px">By carrier</h4>${cs.length ? `<div class="scroll"><table class="stack"><thead><tr><th>Carrier</th><th class="n">TOs</th><th class="n">On time to SLA</th><th class="n">On time to schedule</th><th>Last delivery</th></tr></thead><tbody>${cs.map(x => `<tr><td>${carL(x.c)}</td><td class="n">${x.n}</td><td class="n">${x.sla.n ? Math.round(100 * x.sla.ok / x.sla.n) + `% <span class="note">(${x.sla.ok}/${x.sla.n})</span>` : '<span class="note">NA</span>'}</td><td class="n">${x.otd.n ? Math.round(100 * x.otd.ok / x.otd.n) + `% <span class="note">(${x.otd.ok}/${x.otd.n})</span>` : '<span class="note">NA</span>'}</td><td>${esc(fdy(x.last))}</td></tr>`).join('')}</tbody></table></div>` : '<p class="note">No carrier on any TO yet.</p>'}
    <p class="note">Carrier as the old pages read it: Owlery API carrier, Geneva status emails, the UNIS Outbound Schedule Report, then the WISE DN carrier. The Owlery API returns no carrier on any load today, so TOs moved by brokers booked in Owlery have no carrier here yet.</p>`;
  h += lagBlock() + trkBlock(A, IF, IR, TD, TB);
  return {title: 'Scorecard', order: 30, id: 'sc-net', html: h};
}
/* v2 allSummary: live loads by state per category; truck issues come from the trucks module (v2 issuesOf), when it is loaded */
const LST = [['delivered', 'delivered', 'g'], ['transit', 'in transit', 's'], ['planned', 'planned', ''], ['late', 'late or stale', 'x']];
const liveTxt = c => { const v = F.cats[c] && F.cats[c].live; if (!v || !v.n) return `<span class="note">${c === 'rt' ? 'No retail feed yet' : 'Nothing live'}</span>`;
  return `<b>${v.n}</b> <span class="note">${LST.filter(([k]) => v[k]).map(([k, l]) => v[k] + ' ' + l).join(' · ')}</span>`; };
const issN = c => { const TF = O.feed('trucks'); if (!TF || !TF.issues) return '<span class="note" title="Truck issues come from the Trucks lens">–</span>'; const n = TF.issues.filter(x => x.c === c).length; return n ? `<b style="color:var(--bad)">${n}</b>` : '0'; };
function carStats(c) {
  const rows = carRows(c), sla = {ok: 0, n: 0}, otd = {ok: 0, n: 0}; let last = null;
  for (const r of rows) { if (r.v === 'ok' || r.v === 'late') { sla.n++; if (r.v === 'ok') sla.ok++; }
    if (r.sd && r.ad) { otd.n++; if (r.ad <= r.sd) otd.ok++; } const d = r.dlv || r.ad; if (d && (!last || d > last)) last = d; }
  return {n: rows.length, sla, otd, last};
}
function carRows(c) {
  return (F.carriers[c] ? F.carriers[c].tos : []).map(([t, k]) => { const ot = F.otdTo[t] || [];
    if (k) { const o = TOR[k] || (TOR[k] = otif(k)), r = o.rows.find(z => z.x.to === t); return {t, k, ...r, dlv: r && r.x.dlv, sd: r ? r.x.sd : ot[0], ad: r ? r.x.ad : ot[1]}; }
    return {t, k: null, v: null, sd: ot[0], ad: ot[1], load: ot[2], st: ot[3]}; }).filter(r => O.inScope(r.t));
}

/* Chuck's IF/IR Posting Lag dashboard, all four areas (v2 Summary > NetSuite execution) */
function lagBlock() {
  const ar = Object.keys(AREAS).filter(a => F.lag[a]); if (!ar.length) return '<p class="note">Posting-lag history not loaded.</p>';
  if (!F.lag[AREA]) AREA = ar[0];
  const A = F.lag[AREA], C = AREAS[AREA], FL = C[1].filter(f => f === 'All' || A.ST[Object.keys(A.ST).find(s => s.endsWith('|' + f))] ), Fv = FLOW[AREA] && FL.includes(FLOW[AREA]) ? FLOW[AREA] : 'All';
  const us = A.months.filter(m => m < A.curM && A.ST[m + '|' + Fv]), c = A.ST[us[us.length - 1] + '|' + Fv], p = A.ST[us[us.length - 2] + '|' + Fv];
  const mL = m => new Date(m + '-15T12:00:00').toLocaleDateString('en-US', {month: 'long', year: 'numeric'}), mS = m => new Date(m + '-15T12:00:00').toLocaleDateString('en-US', {month: 'short'});
  const sg = (v, d1) => v == null ? 'NA' : (v > 0 ? '+' : '') + (d1 ? v.toFixed(1) : v);
  const dc = (v, lower) => v == null || v === 0 ? '' : ((lower ? v < 0 : v > 0) ? 'color:var(--good)' : 'color:var(--bad)');
  let h = `<h4 style="margin:18px 0 6px">NetSuite posting lag, by area</h4>
   <div class="chips" style="padding:0" role="group" aria-label="NetSuite area">${ar.map(a => `<button class="chip" data-mod="scorecard" data-act="area" data-v="${a}" aria-pressed="${a === AREA}">${esc(AREAS[a][0])}</button>`).join('')}</div>
   <div class="chips" style="padding:6px 0 0" role="group" aria-label="Document type">${FL.map(f => `<button class="chip" data-mod="scorecard" data-act="flow" data-v="${esc(f)}" aria-pressed="${f === Fv}">${esc(f === 'All' ? C[2] : f)}</button>`).join('')}</div>`;
  if (!c) return h + '<p class="note">Nothing in NetSuite for this type.</p>';
  const pmL = p ? new Date(p.m + '-15T12:00:00').toLocaleDateString('en-US', {month: 'long'}) : 'the prior month';
  const cc = (t, v, d, st, tail) => `<div class="card"><div class="note">${t}</div><div style="font:700 24px/1.15 'Inter Tight',Inter,sans-serif;margin:4px 0">${v}</div><div class="note"><span style="${st || ''}">${d}</span> ${tail || 'from ' + esc(pmL)}</div></div>`;
  h += `<p style="margin:10px 0">In <b>${esc(mL(c.m))}</b>, <b>${c.ot}%</b> of ${esc(((F.noun || {})[AREA] || {})[Fv] || (Fv === 'All' ? C[3] : Fv + ' documents'))} were posted within 2 business days of the actual ship or receive date (${sg(p ? c.ot - p.ot : null)} pts vs ${esc(p ? mL(p.m) : 'the prior month')}). Median ${c.med} business days. ${c.prov ? tag('w', 'Provisional') : tag('g', 'Final')} <span class="note">As of ${esc(fd(A.asof))}${A.asof < O.asof ? ' (older than today)' : ''}.</span></p>`;
  h += `<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,140px),1fr));gap:8px;margin:0 0 12px">` +
    cc('Volume', c.n.toLocaleString('en-US'), p ? sg(c.n - p.n) : 'NA', '', p ? `from ${esc(pmL)}'s ${p.n.toLocaleString('en-US')}` : 'from the prior month') +
    cc('Within 2 business days', c.ot + '%', sg(p ? c.ot - p.ot : null) + ' pts', dc(p ? c.ot - p.ot : null)) + cc('Same day', c.sd + '%', sg(p ? c.sd - p.sd : null) + ' pts', dc(p ? c.sd - p.sd : null)) +
    cc('Median lag', c.med + ' d', sg(p ? c.med - p.med : null), dc(p ? c.med - p.med : null, 1)) + cc('Average lag', c.avg.toFixed(1) + ' d', sg(p ? Math.round((c.avg - p.avg) * 10) / 10 : null, 1), dc(p ? c.avg - p.avg : null, 1)) +
    cc('P90 lag', c.p90 + ' d', sg(p ? c.p90 - p.p90 : null), dc(p ? c.p90 - p.p90 : null, 1)) + `</div>`;
  // trend: closed months only
  const cm = A.months.filter(m => m < A.curM), curN = A.ST[A.curM + '|' + Fv] ? A.ST[A.curM + '|' + Fv].n : 0;
  const W = 720, H = 220, ml = 34, mr = 44, mt = 12, mb = 24, xs = cm.length > 1 ? (W - ml - mr) / (cm.length - 1) : 0, X = i => ml + i * xs, Y = v => mt + (H - mt - mb) * (1 - v / 100);
  let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Share posted within 2 business days, by month" style="display:block;width:100%;max-width:820px">`;
  for (const t of [0, 25, 50, 75, 100]) svg += `<line x1="${ml}" x2="${W - mr}" y1="${Y(t)}" y2="${Y(t)}" stroke="var(--rule)"/><text x="${ml - 6}" y="${Y(t) + 4}" text-anchor="end" font-size="11" fill="var(--mute)">${t}%</text>`;
  cm.forEach((m, i) => { svg += `<text x="${X(i)}" y="${H - 6}" text-anchor="middle" font-size="11" fill="var(--mute)">${esc(mS(m))}</text>`; });
  const LB = [];
  for (const f of FL) { const pts = cm.map((m, i) => A.ST[m + '|' + f] ? [X(i), Y(A.ST[m + '|' + f].ot), A.ST[m + '|' + f]] : null).filter(Boolean); if (!pts.length) continue;
    const on = Fv === f, op = Fv === 'All' || on ? 1 : .3;
    svg += `<polyline fill="none" stroke="${COL[f]}" stroke-width="${on ? 3 : 1.5}" ${f !== 'All' && !on ? 'stroke-dasharray="5 4"' : ''} opacity="${op}" points="${pts.map(q => q[0] + ',' + q[1]).join(' ')}"/>`;
    for (const q of pts) svg += `<circle cx="${q[0]}" cy="${q[1]}" r="3.5" fill="${q[2].prov ? 'var(--bg)' : COL[f]}" stroke="${COL[f]}" opacity="${op}"><title>${esc(f)} · ${esc(mL(q[2].m))}: ${q[2].ot}% (${q[2].n} records)</title></circle>`;
    const last = pts[pts.length - 1]; LB.push({x: last[0] + 6, y: last[1] + 4, t: last[2].ot + '%', c: COL[f], op}); }
  LB.sort((a, b) => a.y - b.y); for (let i = 1; i < LB.length; i++) if (LB[i].y - LB[i - 1].y < 12) LB[i].y = LB[i - 1].y + 12;
  for (const l of LB) svg += `<text x="${l.x}" y="${l.y}" font-size="11" fill="${l.c}" opacity="${l.op}">${l.t}</text>`;
  svg += '</svg>';
  h += `<div class="legend" style="margin:4px 0">${FL.map(f => `<span><i style="background:${COL[f]}"></i>${esc(f === 'All' ? 'All' : f)}</span>`).join('')}<span>Open circles are provisional months.${curN ? ` ${esc(mL(A.curM))} (in progress, ${curN} records so far) is left off until it closes.` : ''}</span></div>${svg}`;
  const sites = A.sites.filter(x => x.n >= 5 && (Fv === 'All' || x.f[Fv])).sort((a, b) => Fv !== 'All' ? b.f[Fv][0] - a.f[Fv][0] : b.n - a.n);
  const pc = a => a ? Math.round(100 * a[1] / a[0]) + '%' : '<span class="note">–</span>';
  h += `<details style="margin:10px 0"><summary>Lag by month and by site · ${esc(Fv === 'All' ? C[2] : Fv)}</summary>
   <div class="scroll"><table class="stack"><thead><tr><th>Month</th><th class="n">Records</th><th class="n">Within 2 days</th><th class="n">Same day</th><th class="n">P20</th><th class="n">Median</th><th class="n">Avg</th><th class="n">P80</th><th class="n">P90</th></tr></thead><tbody>${A.months.filter(m => A.ST[m + '|' + Fv]).map(m => { const s = A.ST[m + '|' + Fv];
     return m === A.curM ? `<tr><td>${esc(mL(m))} <span class="note">in progress, not scored</span></td><td class="n">${s.n}</td>${'<td class="n note">–</td>'.repeat(7)}</tr>` : `<tr><td>${esc(mL(m))}${s.prov ? ' <span class="note">provisional</span>' : ''}</td><td class="n">${s.n}</td><td class="n">${s.ot}%</td><td class="n">${s.sd}%</td><td class="n">${s.p20}</td><td class="n">${s.med}</td><td class="n">${s.avg.toFixed(1)}</td><td class="n">${s.p80}</td><td class="n">${s.p90}</td></tr>`; }).join('')}</tbody></table></div>
   <h4 style="margin:12px 0 6px">${esc(C[5])}</h4><div class="scroll" style="max-height:420px;overflow-y:auto"><table class="stack"><thead><tr><th>Site</th><th class="n">Records</th><th class="n">Per week</th><th class="n">Within 2 days</th>${FL.slice(1).map(f => `<th class="n">${esc(f)}</th>`).join('')}</tr></thead><tbody>${sites.map(x => `<tr><td>${esc(x.s)}</td><td class="n">${x.n}</td><td class="n">${(x.n / (90 / 7)).toFixed(1)}</td><td class="n"><b>${Math.round(100 * x.ot / x.n)}%</b></td>${FL.slice(1).map(f => `<td class="n">${pc(x.f[f])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
   <p class="note">Sites with 5 or more records. ${esc(C[4])} Lag = business days (Mon–Fri) from the actual ship or receive date to the day the record was created; holidays count; never below 0. Headline = share within 2 business days; goal = same day. A month is provisional until 10 business days after it ends. Source: Chuck's IF/IR Posting Lag dashboard queries, as of ${esc(A.asof)}.</p></details>`;
  return h;
}
/* TO Close-Out Tracker detail (v1 trkHTML) */
function trkBlock(A, IF, IR, D, Bk) {
  if (!A.n) return '';
  const w = x => Math.round(x);
  const pdt = s => { const m = s.split(' ')[0].split('/'); return new Date(+m[2], +m[0] - 1, +m[1]); };
  const mon = d => { const x = new Date(d); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return x; };
  const wk = {}; for (const r of D) { const k = mon(pdt(r[3])).getTime(); (wk[k] = wk[k] || []).push(r); }
  const asofW = mon(new Date(O.asof + 'T12:00:00')).getTime();
  const bar = (lab, v, max, tail, warn) => `<div style="display:grid;grid-template-columns:90px minmax(0,1fr) 70px;gap:10px;align-items:center;margin:4px 0;font-size:13px"><span class="note">${lab}</span><span style="background:var(--panel);height:14px;border-radius:3px;overflow:hidden"><i style="display:block;height:100%;width:${max ? (v / max * 100).toFixed(1) : 0}%;background:${warn ? 'var(--watch)' : 'var(--sky)'}"></i></span><b style="text-align:right">${tail}</b></div>`;
  const bk = [['0 days', r => r === 0], ['1 day', r => r === 1], ['2 days', r => r === 2], ['3–5 days', r => r >= 3 && r <= 5], ['6–10 days', r => r >= 6 && r <= 10], ['11+ days', r => r >= 11]].map(([t, f]) => [t, D.filter(x => f(x[4])).length]);
  const bl = [['Today', r => r === 0], ['1–2 days', r => r >= 1 && r <= 2], ['3–5 days', r => r >= 3 && r <= 5], ['6–10 days', r => r >= 6 && r <= 10], ['11+ days', r => r >= 11]].map(([t, f]) => [t, Bk.filter(x => f(x[2])).length]);
  const old = Bk.slice().sort((a, b) => b[2] - a[2]).slice(0, 6);
  const trow = (l, s) => `<tr><td>${l}</td><td class="n">${s.n}</td><td class="n">${w(s.w2)}%</td><td class="n">${w(s.sd)}%</td><td class="n">${r1(s.p20)}</td><td class="n">${r1(s.med)}</td><td class="n">${r1(s.avg)}</td><td class="n">${r1(s.p80)}</td><td class="n">${r1(s.p90)}</td></tr>`;
  return `<details style="margin:10px 0"><summary>TO close-out tracker: every TO IF and IR, ${esc(F.trk.range || '')}</summary>
   <p>${w(A.w2)}% of TO fulfillments and receipts are posted within 2 business days; same day is ${w(A.sd)}%. Median lag ${r1(A.med)} business days, P90 ${r1(A.p90)} (target 5 or less). ${Bk.length} delivered TOs have no IR yet.</p>
   <div class="scroll"><table class="stack"><thead><tr><th>Type</th><th class="n">Volume</th><th class="n">≤ 2 days</th><th class="n">Same day</th><th class="n">P20</th><th class="n">Median</th><th class="n">Avg</th><th class="n">P80</th><th class="n">P90</th></tr></thead><tbody>${trow('All', A)}${trow('TO IF', IF)}${trow('TO IR', IR)}</tbody></table></div>
   <div class="grid2" style="margin-top:12px"><div><h4 style="margin:0 0 6px">Within 2 business days, by week posted</h4>${Object.keys(wk).map(Number).sort((a, b) => a - b).map(k => { const s = trkStats(wk[k]), d = new Date(k); return bar(`Wk of ${d.getMonth() + 1}/${d.getDate()}${k >= asofW ? ' *' : ''}`, s.w2, 100, `${w(s.w2)}% · ${s.n}`, true); }).join('')}<p class="note">* Current week.</p></div>
   <div><h4 style="margin:0 0 6px">Business days from move to post</h4>${bk.map(([t, n], i) => bar(t, n, Math.max(...bk.map(x => x[1])), n, i >= 3)).join('')}
   <h4 style="margin:12px 0 6px">Delivered, not received: ${Bk.length} TOs by days waiting</h4>${bl.map(([t, n], i) => bar(t, n, Math.max(...bl.map(x => x[1])), n, i >= 2)).join('')}
   <p style="margin:8px 0 0">${old.map(x => `${toL(x[0])} <b style="color:var(--watch)">${x[2]} d</b>`).join(' · ')}</p></div></div>
   <p class="note">Targets (proposed, not agreed): 80% or more within 2 business days (now ${w(A.w2)}%), P90 of 5 business days or less (now ${r1(A.p90)}), no delivered TO waiting more than 5 days (now ${Bk.filter(x => x[2] > 5).length}). RealCold, ColdTrack and RoadTex excluded. As of ${esc(F.trk.asof || '')}.</p></details>`;
}

/* ---------- TO object: its line on the scorecard ---------- */
function toSection(t) {
  if (!F) return null;
  const x0 = O.D.tos[t] || {}, k = x0.run && F.runs[x0.run] && F.runs[x0.run].trucks.some(z => z.to === t) ? x0.run : null;
  const c = F.tocat[t], car = F.tocar[t], ot = F.otdTo[t];
  let body = '';
  if (k) { const o = otif(k), r = o.rows.find(z => z.x.to === t), x = r.x;
    body = `<dt>On time</dt><dd>${verdict(r)} <span class="note">delivered ${esc(fdy(x.dlv) || 'not yet')}${x.dsrc ? ' (' + esc(x.dsrc) + ')' : ''}; ${esc(x0.run)} SLA ${esc(fdy(r.dd))}</span></dd>
     <dt>In full</dt><dd>${fullTag(x)}</dd>
     ${x.plan ? `<dt>Plan</dt><dd>${esc(fdy(x.plan))}${x.cur && x.cur > x.plan ? ` · now ${esc(fdy(x.cur))} (+${dn(x.cur) - dn(x.plan)}d)` : ''}</dd>` : ''}
     ${x.des && x.des.length ? `<dt>Load vs plan</dt><dd>${esc(x.des.map(desTxt).join('; '))}</dd>` : ''}
     <dt>Posting lag</dt><dd>${x.lags.length ? x.lags.map(l => `${esc(l[0])} ${esc(l[1])}: ${l[4]} business day${l[4] === 1 ? '' : 's'}`).join(' · ') : 'no IF or IR yet'}${(z => z.needIF || z.needIR ? ' · ' + [z.needIF ? `IF to post (${z.wIF}d since pickup)` : '', z.needIR ? `IR to post (${z.wIR}d since delivery)` : ''].filter(Boolean).join(', ') + (z.mo ? ' <span class="note">with the manual status</span>' : '') : '')(stateOf(x))}</dd>`; }
  if (ot && (ot[0] || ot[1])) body += `<dt>Owlery schedule</dt><dd>${ot[0] ? 'scheduled ' + esc(fdy(ot[0])) : ''}${ot[1] ? ' · delivered ' + esc(fdy(ot[1])) + ' ' + (ot[0] ? (ot[1] <= ot[0] ? tag('g', 'On time') : tag('w', (dn(ot[1]) - dn(ot[0])) + 'd late')) : '') : ''}</dd>`;
  body += `<dt>Carrier</dt><dd>${car ? carL(car[0]) + ` <span class="note">${esc(car[1])}</span>` : '<span class="note">none on record</span>'}</dd><dt>Category</dt><dd>${c ? catL(c) : '—'}</dd>`;
  return {title: 'Scorecard', order: 45, html: `<div class="card"><dl>${body}</dl></div>`};
}

/* ---------- person: IF/IR posting lag on their TOs ---------- */
function personSection(p) {
  if (!F) return null;
  const X = F.people[p]; if (!X || (!X.docs.length && !X.waiting.length)) return null;
  const s = trkStats(X.docs.map(d => [d[0], d[1], d[3], d[4], d[5]])), net = trkStats(F.trk.D), w = x => Math.round(x);
  const slow = X.docs.slice().sort((a, b) => b[5] - a[5]).filter(d => d[5] > 2).slice(0, 10);
  return {title: 'NetSuite posting lag', order: 40, html: `<div class="kpis"><div class="kpi ${s.n ? (s.w2 >= 80 ? 'good' : 'bad') : ''}"><b>${s.n ? w(s.w2) + '%' : 'NA'}</b><span>IF/IR within 2 business days (network ${w(net.w2)}%)</span></div>
    <div class="kpi"><b>${s.n ? w(s.sd) + '%' : 'NA'}</b><span>same day</span></div><div class="kpi"><b>${s.n ? r1(s.med) : 'NA'}</b><span>median business days</span></div><div class="kpi"><b>${s.n}</b><span>documents</span></div>
    <div class="kpi ${X.waiting.length ? 'bad' : ''}"><b>${X.waiting.length}</b><span>delivered, no IR yet</span></div></div>
    ${slow.length ? `<div class="scroll"><table class="stack"><thead><tr><th>Document</th><th>TO</th><th>Moved</th><th>Posted</th><th class="n">Business days</th></tr></thead><tbody>${slow.map(d => `<tr><td>${esc(d[1])}</td><td>${toL(d[2])}</td><td>${esc(d[3])}</td><td>${esc(d[4])}</td><td class="n">${d[5]}</td></tr>`).join('')}</tbody></table></div>` : ''}
    ${X.waiting.length ? `<p>Waiting on an IR: ${X.waiting.sort((a, b) => b[2] - a[2]).map(r => `${toL(r[0])} <span class="note">${r[2]} d</span>`).join(' · ')}</p>` : ''}
    <p class="note">From the TO close-out tracker (${esc(F.trk.range || '')}), matched to the TO owner through NetSuite's IF/IR list. Slowest documents over 2 business days shown.</p>`};
}

/* ---------- carrier object ---------- */
function carrierView(c) {
  const st = carStats(c), rows = carRows(c), srcs = (F.carriers[c] || {}).srcs || {};
  return `<h2>${esc(c)}</h2><p class="lede">${st.n} TOs on record. Source: ${esc(Object.entries(srcs).map(([k, v]) => k + ' (' + v + ')').join(', '))}.</p>
   <div class="kpis"><div class="kpi ${st.sla.n ? (st.sla.ok === st.sla.n ? 'good' : 'bad') : ''}"><b>${st.sla.n ? Math.round(100 * st.sla.ok / st.sla.n) + '%' : 'NA'}</b><span>on time to the run SLA (${st.sla.ok} of ${st.sla.n})</span></div>
   <div class="kpi"><b>${st.otd.n ? Math.round(100 * st.otd.ok / st.otd.n) + '%' : 'NA'}</b><span>on time to Owlery's schedule (${st.otd.ok} of ${st.otd.n})</span></div><div class="kpi"><b>${esc(fdy(st.last) || '—')}</b><span>last delivery</span></div></div>
   <section><h3>Loads</h3><div class="scroll"><table class="stack"><thead><tr><th>TO</th><th>Run</th><th>Lane</th><th>Delivered</th><th>SLA</th><th>On time to SLA</th><th>Owlery scheduled</th><th>NetSuite</th></tr></thead><tbody>${rows.sort((a, b) => String(b.dlv || b.ad || '').localeCompare(String(a.dlv || a.ad || ''))).map(r => { const x = O.D.tos[r.t] || {};
     return `<tr><td>${toL(r.t)}</td><td>${runL(r.k)}</td><td>${esc(x.from || (F.otdTo[r.t] || [])[4] || '?')} → ${esc(x.to || (F.otdTo[r.t] || [])[5] || '?')}</td><td>${esc(fdy(r.dlv || r.ad) || '—')}</td><td>${r.k ? esc(fdy(r.dd)) : ''}</td><td>${r.k ? verdict(r) : '<span class="note">not a run TO</span>'}</td><td>${esc(fdy(r.sd))}${r.sd && r.ad ? ' ' + (r.ad <= r.sd ? tag('g', 'on time') : tag('w', (dn(r.ad) - dn(r.sd)) + 'd late')) : ''}</td><td>${O.stTag(x.s)}</td></tr>`; }).join('') || '<tr><td colspan="8" class="note">No TOs in the current filters.</td></tr>'}</tbody></table></div></section>
   <p class="note">Shipped and received count only when NetSuite shows it; Owlery and carrier dates are signals.</p>`;
}

/* ---------- shipment category object (v2 Shipments categories) ---------- */
function shipView(name) {
  const c = (F.catNames.find(x => x[1] === name) || [])[0], X = F.cats[c]; if (!X) return '<p class="note">Unknown category.</p>';
  const life = fval('life');
  const doneTo = t => ['RC', 'CL'].includes((O.D.tos[t] || {}).s);
  const isLive = r => !((r[5] || /^(Delivered|Invoiced)$/.test(r[6])) && (!/^TO\d/.test(r[0]) || !O.D.tos[r[0]] || doneTo(r[0])));
  const loads = X.loads.filter(r => !/^TO\d/.test(r[0]) || !O.D.tos[r[0]] || O.inScope(r[0]));
  const lv = loads.filter(isLive), ar = loads.filter(r => !isLive(r));
  const tbl = rs => `<div class="scroll"><table class="stack"><thead><tr><th>Order</th><th>Load</th><th>Route</th><th>Scheduled</th><th>Delivered</th><th>Owlery</th><th>NetSuite</th></tr></thead><tbody>${rs.slice(0, 300).map(r => `<tr><td>${toL(r[0])}${r[8] ? `<br><span class="note">${esc(r[8])}</span>` : ''}</td><td>${esc(r[1])}</td><td>${esc(r[2])} → ${esc(r[3])}</td><td>${esc(fdy(r[4]))}</td><td>${esc(fdy(r[5]))}${r[4] && r[5] ? ' ' + (r[5] <= r[4] ? tag('g', 'on time') : tag('w', (dn(r[5]) - dn(r[4])) + 'd late')) : ''}</td><td>${esc(r[6])}</td><td>${O.D.tos[r[0]] ? O.stTag(O.D.tos[r[0]].s) : '<span class="note">' + esc(r[7] === 'PO' ? 'PO' : '—') + '</span>'}</td></tr>`).join('') || '<tr><td colspan="7" class="note">Nothing here.</td></tr>'}</tbody></table></div>${rs.length > 300 ? `<p class="note">First 300 of ${rs.length}.</p>` : ''}`;
  const pm = new Date(O.asof.slice(0, 7) + '-01T12:00:00'); pm.setMonth(pm.getMonth() - 1);
  return `<h2>${esc(name)}</h2><p class="lede">Live loads now: ${liveTxt(c)}.${O.feed('trucks') ? ` Truck issues: ${issN(c)}.` : ''} Below, ${lv.length} live and ${ar.length} archived orders in Owlery's export (${esc(fd(F.asof.snap))}). Live = not delivered, or delivered while a TO still owes its IF or IR in NetSuite.${c === 'rt' ? ' Retail sales-order loads have no feed yet; returns, RMAs and demos fall under Other.' : ''}</p>
   ${c === 'pr' ? grid(netTiles(F.live)) : ''}
   <div class="kpis"><div class="kpi"><b>${P(X.d90.pct)}</b><span>on time, last 90 days (${X.d90.ok} of ${X.d90.n})</span></div><div class="kpi"><b>${P(X.pm.pct)}</b><span>${esc(pm.toLocaleString('en-US', {month: 'long'}))} (${X.pm.ok} of ${X.pm.n})</span></div><div class="kpi"><b>${P(X.mtd.pct)}</b><span>this month so far (${X.mtd.ok} of ${X.mtd.n})</span></div></div>
   ${c === 'pr' ? `<p class="note">Production runs also carry OTIF to the co-man SLA on each run: ${F.live.map(k => O.runLink(k)).join(' · ')}.</p>` : ''}
   ${life !== 'arch' ? `<section><h3>Live orders (${lv.length})</h3>${tbl(lv)}</section>` : ''}
   ${X.late.length ? `<section><h3>Late deliveries, last 90 days</h3><div class="scroll"><table class="stack"><thead><tr><th>Order</th><th>Load</th><th>Route</th><th>Scheduled</th><th>Delivered</th><th class="n">Days late</th></tr></thead><tbody>${X.late.map(r => `<tr><td>${toL(r[0])}</td><td>${esc(r[1])}</td><td>${esc(r[2])} → ${esc(r[3])}</td><td>${esc(fdy(r[4]))}</td><td>${esc(fdy(r[5]))}</td><td class="n" style="color:var(--bad)">${r[6]}</td></tr>`).join('')}</tbody></table></div></section>` : ''}
   ${life !== 'live' ? `<section><h3>Archived orders (${ar.length})</h3>${life === 'arch' ? tbl(ar) : `<details><summary>Show archived orders</summary>${tbl(ar)}</details>`}</section>` : ''}
   <p class="note">On time = delivered on or before Owlery's scheduled delivery date. When a carrier reschedules, Owlery overwrites the scheduled date, so a rescheduled load can read on time. The Shipments filter in the top bar applies this category to every queue item, run, site and person.</p>`;
}

/* The core applies module filters to TOs but not to run cards on the overview or run items in the queue (listed as a core
   need). Until it does, hide those whose run has no TO left in the Shipments / Live or archived filters. */
function hideRuns(root) {
  if (!F || !root || (!fval('cat') && !fval('life'))) return;
  const ok = id => { const r = O.D.runs.find(z => 'run-' + slug(z.id) === id); return !r || r.tos.some(t => O.inScope(t)); };
  for (const el of root.querySelectorAll('button.run[data-go^="run-"], .item[data-go^="run-"]')) if (!ok(el.dataset.go)) el.hidden = true;
}
O.register({
  name: 'scorecard',
  init() {
    F = O.feed('scorecard');
    if (!F) return;
    S.on(() => { TOR = {}; });
    O.addFilter({id: 'cat', label: 'Shipments', options: F.catNames.map(([c, l]) => [c, l]), test: (t, v) => (F.tocat[t] || 'ot') === v});
    O.addFilter({id: 'life', label: 'Live or archived', options: [['live', 'Live'], ['arch', 'Archived']], test: (t, v) => { const s = (O.D.tos[t] || {}).s; return (v === 'arch') === (s === 'RC' || s === 'CL'); }});
    O.addObject('carrier', {label: 'Carrier', keys: () => Object.keys(F.carriers), render: carrierView});
    O.addObject('ship', {label: 'Shipment category', keys: () => F.catNames.map(x => x[1]), render: shipView});
    const ql = document.getElementById('ql'); if (ql && window.MutationObserver) new MutationObserver(() => hideRuns(ql)).observe(ql, {childList: true});
  },
  after(kind, arg, main) { if (kind === 'overview') hideRuns(main); },
  sections: {
    overview: () => { TOR = {}; return overviewSection(); },
    run: k => runSection(k), to: t => toSection(t), person: p => personSection(p),
  },
  on(act, el) {
    if (act === 'area') { AREA = el.dataset.v; O.redraw(); }
    else if (act === 'flow') { FLOW[AREA] = el.dataset.v; O.redraw(); }
    else if (act === 'sla') { const v = el.value; if (!v || /^\d{4}-\d{2}-\d{2}$/.test(v)) { TOR = {}; S.set('sla-' + slug(el.dataset.run), v || null); } }
    else if (act === 'slareset') { TOR = {}; S.set('sla-' + slug(el.dataset.run), null); }
    else if (act === 'copy') { const t = runText(el.dataset.run); (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(() => { el.textContent = 'Copied'; }, () => { el.insertAdjacentHTML('afterend', `<textarea readonly style="width:100%;min-height:160px;margin-top:8px">${esc(t)}</textarea>`); }); }
  },
});
})();
