/* PRE Ops module `trucks` (apps/ops/MODULES.md). The IMD v1/v2 Trucks tab, inside the one surface:
   - every truck's status, level (act today / watch / delivered / on track) and Action line, on its TO, its run, its site and the overview;
   - "only problem loads" as queue items, an overview section and a top-bar filter (old v2 Trucks tab, v1 card borders);
   - manual truck status (old tcedit / sted / setst / setMan, "Back to source"), a manual new drop date, and Handled / Action notes,
     all shared through OPS.store('trucks') with who and when; NetSuite still wins (a TO NetSuite shows received is never overridden);
   - broker / carrier, rides with, split TOs, shared runs, dock timing and the Owlery dropoff email events (MAILEV) on the TO.
   Logic: classify() and unis() are the old Trucks tab card (IMD v1 trucksTab) and unisLine; feeds/trucks.py ports the rest and
   checks/trucks.py runs the old pages to prove the same answers. classify() here must equal classify() in the feed. */
(function () {
const MLAB = {planned: 'Planned', transit: 'In transit', delivered: 'Delivered'}, MCLS = {planned: 'idle', transit: 'sky', delivered: 'good'};
const O3 = ['planned', 'transit', 'delivered'];
const fmt = i => i ? `${+i.slice(5, 7)}/${+i.slice(8, 10)}` : '—';

function unis(u, cur) {  // IMD v1 unisLine on the feed's DN facts -> [class, text, dn]
  if (!u) return null;
  const moved = /^(Delivered|In transit)/.test(cur || ''), st = String(u.status || '').toUpperCase().replace(/\s+/g, '_'), bd = u.bd, ship = u.ship;
  const low = x => x.toLowerCase().replace(/_/g, ' ');
  if (/COMMIT.?FAIL/.test(st)) return ['bad', 'Commit failed', u.dn];
  if (moved && !/SHIP/.test(st) && !u.shipped) return ['', (u.dn ? (st ? low(st) : 'status unknown') : 'no DN') + ', WISE not updated', u.dn];
  if (st === 'SHORT_SHIPPED') return ['watch', 'Short shipped' + (u.shipped ? ' ' + fmt(u.shipped) : ''), u.dn];
  if (st === 'SHIPPED' || u.shipped) return ['', 'shipped' + (u.shipped ? ' ' + fmt(u.shipped) : ''), u.dn];
  if (/PICKED|LOAD|PACK|STAG/.test(st)) return ['', low(st), u.dn];
  if (!u.dn && !st) return bd != null && bd <= 3 ? ['watch', 'No DN yet, ships ' + fmt(ship), null] : ['', 'no DN yet', null];
  if (st === 'IMPORTED') return bd != null && bd <= 2 ? ['watch', 'Still Imported, not committed', u.dn] : ['', 'imported', u.dn];
  if (/PLANNED|COMMITTED|PICKING|OPEN/.test(st)) {
    if (bd != null && bd < 0) return ['watch', 'Not shipped, was due ' + fmt(ship), u.dn];
    if (bd === 0 && st !== 'PICKING') return ['watch', 'Still ' + st.charAt(0) + st.slice(1).toLowerCase() + ' on ship day, not picked', u.dn];
    return ['', st.toLowerCase(), u.dn];
  }
  return ['', low(st), u.dn];
}
function classify(i, man) {  // the IMD v1 Trucks tab card with an optional manual status (same as classify() in feeds/trucks.py)
  if (i.kind === 'x') {
    const st = i.stSrc, mx = man && man !== i.srcKind ? man : null;
    const lvl = (mx ? mx === 'delivered' : st[1] === 'good') ? 'ok' : st[1] === 'bad' ? 'bad' : st[1] === 'watch' ? 'watch' : 'idle';
    return {st: mx ? [MLAB[mx], MCLS[mx]] : st, lvl, why: i.xwhy || null, man: mx};
  }
  const mo = man && !i.done && man !== i.srcKind ? man : null;
  let st = mo ? (i.load ? [MLAB[mo], MCLS[mo]] : {delivered: ['Delivered', 'good'], transit: ['In transit', 'sky'], planned: ['Planned', 'idle']}[mo]) : i.stSrc;
  const d = i.d, after = !!(i.b && d !== 'none' && d > i.b), pastsl = !!(!after && i.sl && d !== 'none' && d > i.sl);
  const dly = !!(i.og && d !== 'none' && d > i.og), dlyF = dly && !i.exit, nt = i.note, hd = !!(nt && nt.k === 'ok');
  let ul = unis(i.u, st[0]); if (ul && hd && ul[0] === 'watch') ul = ['', ul[1], ul[2]];
  const uR = !!(ul && ul[0] === 'bad'), uO = !!(ul && ul[0] === 'watch'), mev = i.mail;
  const lvl = mev && mev.kind === 'conflict' ? 'watch' : st[1] === 'good' ? 'ok' : (after || uR || st[1] === 'bad') ? 'bad' : (pastsl || dlyF || uO || st[1] === 'watch') ? 'watch' : 'idle';
  const deliv = st[1] === 'good', shortU = !!(ul && /^Short shipped/.test(ul[1]));
  const why = nt ? null : uR ? 'Ask UNIS to recommit the DN' : after && !deliv ? 'Move the drop or the build date' : mev && mev.kind === 'conflict' ? 'Confirm delivery with the receiver'
    : st[0] === 'No load found' ? 'Confirm the load is booked in Owlery' : shortU ? 'Confirm what was short and whether it was replaced' : uO && !deliv ? 'Nudge UNIS to pick the DN'
    : /^(Stale pickup|Overdue)/.test(st[0]) ? 'Confirm the pickup and ETA with the carrier'
    : (pastsl || dlyF) && !deliv ? (/^Planned/.test(st[0]) ? 'Pull the pickup in, or confirm the later date still works for the run' : 'Get an ETA from the carrier') : null;
  return {st, lvl, why, after, pastsl, dly, ul, man: mo};
}
function nsCalc(n, done, man, T) {  // IMD v1 toState (manual status applied, NetSuite RC/CL wins) + the card's nsline text
  if (!n) return null;
  let picked = !!n.pk, dropped = !!n.dp;
  if (man && !done) { picked = man !== 'planned'; dropped = man === 'delivered'; }
  const needIF = !done && picked && !n.IF[0], needIR = !done && dropped && !n.IR[0];
  const days = (a, b) => Math.round((Date.parse(a + 'T00:00:00Z') - Date.parse(b + 'T00:00:00Z')) / 864e5);
  const wIF = needIF && n.pickD ? Math.max(0, days(T, n.pickD)) : 0, wIR = needIR && n.dropD ? Math.max(0, days(T, n.dropD)) : 0;
  const fi = n.IF[0] ? n.IF : null, ri = n.IR[0] ? n.IR : null, dd = x => x ? fmt(x) : '';
  let t, c = '';
  if (done) { t = 'NetSuite closed' + (fi ? ' · IF ' + dd(fi[1]) : '') + (ri ? ' · IR ' + dd(ri[1]) : ''); c = 'good'; }
  else if (needIF && needIR) { t = `Post IF and IR · delivered ${dd(n.dropD)}, ${wIR}d waiting`; c = Math.max(wIF, wIR) > 2 ? 'bad' : 'watch'; }
  else if (needIR) { t = `Post IR · delivered ${dd(n.dropD)}, ${wIR}d waiting` + (fi ? ' · IF ' + dd(fi[1]) + ' ✓' : ''); c = wIR > 2 ? 'bad' : 'watch'; }
  else if (needIF) { t = `Post IF · picked up ${dd(n.pickD)}, ${wIF}d waiting`; c = wIF > 2 ? 'bad' : 'watch'; }
  else if (fi) t = `IF ${dd(fi[1])} ✓ · IR when delivered`;
  else t = `IF due at pickup${n.pickD ? ' ' + dd(n.pickD) : ''} · IR at delivery`;
  return {needIF, needIR, wIF, wIR, t, c, owed: !done && (needIF || needIR), days: Math.max(needIF ? wIF : 0, needIR ? wIR : 0)};
}
function keyDate(i, stat, d) {  // IMD v1 keyDate(i, stat): delivered date, "picked up" or "pickup" with the time when Owlery has one
  if (i.kind === 'x') return /^Delivered/.test(stat) ? (i.kdD || (d && d !== 'none' ? fmt(d) : '')) : (i.pu ? 'pickup ' + fmt(i.pu) : '');
  if (/^Delivered/.test(stat)) return i.kdD || (d && d !== 'none' ? fmt(d) : '');
  if (/In transit|Picked|Shipped/.test(stat)) return i.kdP ? 'picked up ' + i.kdP : '';
  return i.kdS ? 'pickup ' + i.kdS : '';
}
function statusCore(i, c, d) {  // the old card's status line (.t2): status, key date, lands after build / past SLA, delayed from
  const kd = keyDate(i, c.st[0], d);
  return c.st[0] + (kd ? (/^\d/.test(kd) ? ' ' : ' · ') + kd : '') + (i.kind === 'x' ? '' : (c.after ? ' · lands after build' : c.pastsl ? ' · past SLA' : '') + (c.dly ? ' · delayed from ' + fmt(i.og) : ''));
}
if (typeof module !== 'undefined' && module.exports) module.exports = {classify, unis, nsCalc, keyDate, statusCore};
const OPS = typeof window !== 'undefined' && window.OPS; if (!OPS || !OPS.register) return;

// ---------- data + shared state ----------
const F = OPS.feed('trucks'), esc = OPS.esc, S = OPS.store('trucks');
const key = (p, id) => p + '_' + String(id).replace(/[^A-Za-z0-9]+/g, '_');
const BY = {}, OF = {};   // truck by id; truck by every TO on it
for (const i of (F && F.items) || []) { BY[i.id] = i; for (const t of i.tos) OF[t] = i; }
const ISS = (F && F.issues) || [], ISSTO = {};
for (const x of ISS) for (const t of x.tos) (ISSTO[t] = ISSTO[t] || []).push(x);
const K = {build: 'Lands after build', sla: 'Lands after the co-man SLA', late: 'Past delivery date', stale: 'Pickup passed, not picked up', nb: 'Not booked, pickup within 3 days',
  ns: 'NetSuite IF/IR over 2 business days', owl: 'Owlery not updated (pickup over a week ago)', data: 'Missing dates in Owlery'};
const SEV = {build: 80, sla: 72, late: 68, nb: 66, stale: 62, ns: 56, owl: 44, data: 42};
const lead = i => i.kind === 'x' ? i.id : i.to;
const manOf = i => { const s = S.get(key('st', lead(i))); return s && MLAB[s.v] ? s : null; };
const noteOf = i => { const s = S.get(key('note', lead(i))); return s && s.v ? {k: s.v.k || null, t: s.v.t || '', by: s.by, at: s.at} : (i.note ? {k: i.note.k, t: i.note.t, seed: true} : null); };
const etaOf = i => { const s = S.get(key('eta', lead(i))); return s && /^\d{4}-\d{2}-\d{2}$/.test(s.v || '') ? s : null; };
function view(i) {  // the card as it stands now: manual status, manual drop date and shared note applied
  const m = manOf(i), e = etaOf(i), n = noteOf(i);
  const j = Object.assign({}, i, {note: n ? (n.k ? {k: n.k, t: n.t} : null) : null});
  if (e) j.d = e.v;
  const c = classify(j, m ? m.v : null);
  const ns = i.kind === 'x' ? null : nsCalc(i.ns, i.done, m ? m.v : null, OPS.asof);   // old toState uses the stored status as is
  return Object.assign(c, {i, d: j.d, m: c.man ? m : null, e, n, ns, core: statusCore(i, c, j.d), prob: c.lvl === 'bad' || c.lvl === 'watch', handled: !!(j.note && j.note.k === 'ok')});
}
const LV = {bad: ['Act today', 'bad'], watch: ['Watch', 'watch'], ok: ['Delivered', 'good'], idle: ['On track', 'mute']};
const when = at => at ? fmt(String(at).slice(0, 10)) : '';
const who = s => s && s.by !== undefined ? `${esc(OPS.nameOf(s.by))}${s.at ? ' · ' + esc(when(s.at)) : ''}` : '';
const shortRun = k => String(k || '').split(' · ')[0];
const runL = k => OPS.D.runs.some(r => r.id === k) ? OPS.runLink(k) : esc(k);
const toL = t => OPS.D.tos[t] ? OPS.toLink(t) : esc(t);
const httpsA = (u, l) => /^https:\/\//.test(u || '') ? `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(l)}</a>` : '';
const dName = k => (F && F.dname && F.dname[k]) || (OPS.SITE || {})[k] || k;
const destTxt = i => i.kind === 'x' ? esc(i.route || '') : `${esc(i.from || (OPS.D.tos[i.to] || {}).from || '?')} → ${esc((i.dests || []).map(dName).join(', ') || (OPS.D.tos[i.to] || {}).to || '?')}`;
const every = () => ((F && F.items) || []).map(view);           // every registered run, finished ones too (old run mode)
const all = () => ((F && F.items) || []).filter(i => i.live).map(view);   // the live runs (old global Trucks tab)
const probs = () => all().filter(v => v.prob).sort((a, b) => (a.lvl === 'bad' ? 0 : 1) - (b.lvl === 'bad' ? 0 : 1) || (a.handled ? 1 : 0) - (b.handled ? 1 : 0) || String(a.d).localeCompare(String(b.d)));
const inScope = v => v.i.tos.some(t => !OPS.D.tos[t] || OPS.inScope(t));

// ---------- site closures (IMD v2 calSite / calDay / calFlag on the Big Sheet holiday tab; CALSITE copied by script) ----------
const CAL = (F && F.cal) || null, CALRE = ((CAL && CAL.site_re) || []).map(([p, n]) => [new RegExp(p, 'i'), n]);
const calSite = loc => { loc = String(loc || ''); for (const [re, n] of CALRE) if (re.test(loc)) return n; return null; };
function calDay(loc, d) { if (!CAL || !d || d === 'none') return null; const n = calSite(loc); if (!n) return null; return CAL.days.find(x => x.site === n && x.date === String(d).slice(0, 10)) || null; }
const calTip = x => `${x.site} · ${x.holiday}: ${x.status}${x.hours ? ' (' + x.hours + ')' : ''}${x.notes ? '. ' + x.notes : ''} · Big Sheet of Important Things, as of ${fmt(CAL.asof)}`;
function clos(v) {  // pickup and drop of this truck on a closed or limited day at that site
  const i = v.i, t0 = OPS.D.tos[i.to] || {}, out = [];
  const pu = calDay(i.puLoc || i.from || t0.from, i.puD), dr = calDay(i.drLoc || (i.dests || []).map(dName).slice(-1)[0] || t0.to, v.d);
  for (const [x, w, d] of [[pu, 'Pickup', i.puD], [dr, 'Drop', v.d]]) if (x) { const closed = /^Closed/.test(x.status); out.push({closed, d, w, x, txt: `${w} ${fmt(d)}: ${x.site} ${closed ? 'closed' : 'limited hours'} (${x.holiday})`, tip: calTip(x)}); }
  return out;
}
function rowClos(r) {  // the same flags on an open-truck row (v2 calFlag on shipper + pickup, receiver + delivery)
  return [[calDay(r.from, r.pd), 'Pickup', r.pd], [calDay(r.to, r.dd), 'Delivery', r.dd]].filter(z => z[0]).map(([x, w, d]) => ({closed: /^Closed/.test(x.status), txt: `${w} ${fmt(d)}: ${/^Closed/.test(x.status) ? 'site closed' : 'limited hours'}`, tip: calTip(x)}));
}
function closuresTable(days) {  // v2 "Site closures · next 3 weeks" with the open trucks that pick up or drop on each day
  if (!CAL) return '<p class="note">Site closure calendar not loaded.</p>';
  const T = OPS.asof, end = new Date(Date.parse(T + 'T12:00:00Z') + days * 864e5).toISOString().slice(0, 10), by = {};
  for (const x of CAL.days) if (x.date >= T && x.date <= end) (by[x.date] = by[x.date] || []).push(x);
  const hit = {}; for (const v of all()) if (v.lvl !== 'ok') for (const z of clos(v)) if (z.d >= T) (hit[z.d] = hit[z.d] || []).push(v.i);
  const dates = Object.keys(by).sort(), nm = a => a.length > 6 ? a.slice(0, 6).join(', ') + ' +' + (a.length - 6) : a.join(', ');
  return `<p class="note">From the Big Sheet of Important Things (holiday tab, as of ${esc(fmt(CAL.asof))}). Trucks picking up or delivering on these days are flagged on their cards and in the queue.</p>`
    + (dates.length ? `<div class="scroll"><table class="stack"><thead><tr><th>Date</th><th>Closed</th><th>Limited or modified</th><th>Trucks that day</th></tr></thead><tbody>${dates.map(d => { const a = by[d], c = a.filter(x => /^Closed/.test(x.status)).map(x => x.site), l = a.filter(x => !/^Closed/.test(x.status)).map(x => x.site + (x.hours ? ' (' + x.hours + ')' : ''));
      return `<tr><td><b>${esc(fmt(d))}</b> <span class="note">${esc(a[0].holiday)}</span></td><td title="${esc(c.join(', '))}">${esc(nm(c)) || '·'}</td><td title="${esc(l.join(', '))}">${esc(nm(l)) || '·'}</td><td>${(hit[d] || []).map(i => toL(i.to || i.id)).join(', ') || '<span class="note">none</span>'}</td></tr>`; }).join('')}</tbody></table></div>` : `<p class="note">No site closures in the next ${Math.round(days / 7)} weeks.</p>`);
}

// ---------- NetSuite: IFs and IRs to post (IMD v1 nsSection: trackAll with the manual status, asExpected, lagStats) ----------
function nsTable(keys) {
  const T = OPS.asof, rows = [], seen = new Set(), glob = keys.length > 1;
  for (const r of (F.nsrows || []).filter(r => keys.includes(r.run))) {
    if (seen.has(r.to)) continue; const m = S.get(key('st', r.to)), c = nsCalc(r, r.done, m && MLAB[m.v] ? m.v : null, T);
    if (c.needIF || c.needIR) { seen.add(r.to); rows.push({r, c, m: m && MLAB[m.v] ? m : null}); }
  }
  rows.sort((a, b) => b.c.days - a.c.days);
  const L = {IF: [0, 0], IR: [0, 0]}; for (const k of keys) for (const t of ['IF', 'IR']) { const x = ((F.lag || {})[k] || {})[t] || [0, 0]; L[t][0] += x[0]; L[t][1] += x[1]; }
  const f = x => x[0] ? Math.round(x[1] / x[0] * 100) + '%' : 'NA';
  return `<p class="note">An IF is due once a truck is picked up, an IR once it is dropped off. Trucks that shipped and received exactly as expected are the easy ones to post. Same-day logging so far: IF ${f(L.IF)} (${L.IF[1]} of ${L.IF[0]}), IR ${f(L.IR)} (${L.IR[1]} of ${L.IR[0]}), target 80%.</p>`
    + (rows.length ? `<div class="scroll"><table class="stack"><thead><tr><th>Truck</th>${glob ? '<th>Run</th>' : ''}<th>Post</th><th>Moved</th><th class="n">Days waiting</th><th>As expected?</th></tr></thead><tbody>${rows.map(({r, c, m}) =>
      `<tr><td>${toL(r.to)}${m ? ` <span class="tag tk-mantag">Manual: ${esc(MLAB[m.v])}</span>` : ''}</td>${glob ? `<td>${runL(r.run)}</td>` : ''}<td><b>${c.needIF && c.needIR ? 'IF, then IR' : c.needIF ? 'IF' : 'IR'}</b></td><td>${esc(fmt(c.needIF ? r.pickD : r.dropD))}</td><td class="n tk-${c.days >= 3 ? 'bad' : c.days >= 1 ? 'watch' : 'good'}">${c.days}</td><td><span class="tk-${r.ax[0] === 'na' ? 'mute' : r.ax[0] === 'idle' ? 'mute' : r.ax[0]}">${esc(r.ax[1])}</span></td></tr>`).join('')}</tbody></table></div>` : '<p class="note">Nothing to post right now.</p>');
}

// ---------- small pieces ----------
function lvTag(v) { const [l, c] = LV[v.lvl]; return `<span class="tk-lv tk-${c}">${l}</span>`; }
function statusTxt(v) {
  const d = v.d !== 'none' ? v.d : null, deliv = /^Delivered/.test(v.st[0]);
  return esc(v.core) + (d && !deliv ? ` <span class="tk-drop">· drops ${esc(fmt(d))}</span>` : '');
}
function manMark(v) {
  return (v.m ? `<span class="tag tk-man" title="Set by hand; NetSuite still decides shipped and received">Manual: ${esc(MLAB[v.m.v])} · ${who(v.m)} · source says ${esc(v.i.stSrc[0])}</span>` : '')
    + (v.e ? ` <span class="tag tk-man">Drop date set by hand: ${esc(fmt(v.e.v))} · ${who(v.e)} · source ${esc(fmt(v.i.d !== 'none' ? v.i.d : ''))}</span>` : '');
}
function actLine(v) {
  if (v.handled) return `<div class="tk-hd">Handled: ${esc(v.n ? v.n.t : '')}${v.n && !v.n.seed ? ' · ' + who(v.n) : ''}</div>`;
  if (v.n && v.n.k === 'act') return `<div class="tk-act">Action: ${esc(v.n.t)}${!v.n.seed ? ' · ' + who(v.n) : ''}</div>`;
  return v.why ? `<div class="tk-act">Action: ${esc(v.why)}</div>` : '';
}
function card(v, opt = {}) {
  const i = v.i, ul = v.ul, mev = i.mail;
  const ids = i.tos.map(toL).join(' + ');
  const brk = i.brk ? `<span title="${esc(i.brk.src)}">${esc(i.brk.b)}</span>` : mev && mev.carrier ? `<span title="From the Owlery email">${esc(mev.carrier)}</span>` : '';
  return `<div class="tk-card tk-b-${v.lvl}"><div class="tk-h"><b>${ids}</b>${lvTag(v)}</div>
   <div class="tk-r">${destTxt(i)} · ${(i.runs || [i.k]).map(k => runL(k)).join(' + ')}</div>
   <div class="tk-s">${statusTxt(v)}</div>${manMark(v)}
   ${ul ? `<div class="tk-u ${ul[0] ? 'tk-' + ul[0] : ''}">UNIS: ${esc(ul[1])}${ul[2] ? ' · ' + esc(ul[2]) : ''}</div>` : ''}
   ${mev && !(mev.kind === 'appt' || mev.kind === 'tender' || (mev.kind === 'enroute' && v.lvl === 'ok')) ? `<div class="tk-u ${mev.kind === 'conflict' ? 'tk-watch' : ''}">Email ${esc(fmt(mev.d))}${mev.t ? ' ' + esc(mev.t) : ''} · ${esc({delivered: 'arrived', conflict: 'conflict', enroute: 'en route'}[mev.kind] || mev.kind)}: ${esc(mev.note)} ${httpsA(mev.url, 'thread')}</div>` : ''}
   ${v.ns && v.ns.owed ? `<div class="tk-u tk-${v.ns.c}">NetSuite: ${esc(v.ns.t)}</div>` : ''}${clos(v).map(z => `<div class="tk-u tk-${z.closed ? 'bad' : 'watch'}" title="${esc(z.tip)}">${esc(z.txt)}</div>`).join('')}
   ${actLine(v)}${i.kind === 'x' && i.xwhy ? `<div class="tk-u tk-bad">${esc(i.xwhy)}</div>` : ''}
   <div class="tk-r">${[brk, i.pal ? esc(i.pal) + ' plt' : '', i.lb ? OPS.n0(i.lb) + ' lb' : '', i.kind === 'x' ? esc(i.qty || '') : ''].filter(Boolean).join(' · ')}</div>
   ${opt.edit ? editor(v) : ''}</div>`;
}
function editor(v) {
  const i = v.i; if (i.done) return '<div class="note">NetSuite shows this TO received or closed, so its status is not set by hand.</div>';
  const cur = v.m ? v.m.v : i.srcKind, L = lead(i);
  return `<div class="tk-ed" role="group" aria-label="Set truck status"><span class="note">Set status</span>${O3.map(k => `<button class="chip" data-mod="trucks" data-act="set" data-v="${esc(L)}|${k}" aria-pressed="${cur === k}">${MLAB[k]}</button>`).join('')}${v.m ? `<button class="chip" data-mod="trucks" data-act="set" data-v="${esc(L)}|reset">Back to source</button>` : ''}</div>`;
}
const shareNote = () => S.shared() ? '' : '<p class="note">Saved in this browser only until shared storage connects.</p>';

// ---------- the TO object ----------
function toSection(t) {
  const i = OF[t], x = (F && F.to && F.to[t]) || {}, iss = ISSTO[t] || [];
  if (!i && !Object.keys(x).length && !iss.length && !((F && F.blocked) || []).some(z => z.id.includes(t))) return null;
  const v = i && view(i), L = i ? lead(i) : t;
  let h = '';
  if (v) {
    const ml = v.m && v.m.v;
    h += `<div class="grid2"><div>${card(v, {edit: true})}
     <div class="tk-row"><label class="note" for="tk-eta">New drop date (by hand)</label><input id="tk-eta" type="date" value="${esc(v.e ? v.e.v : '')}" data-mod="trucks" data-chg="eta" data-v="${esc(L)}">${v.e ? `<button class="chip" data-mod="trucks" data-act="eta-x" data-v="${esc(L)}">Clear</button>` : ''}</div>
     <div class="tk-row"><label class="note" for="tk-note">Note on this flag</label><input id="tk-note" type="text" value="${esc(v.n && v.n.t || '')}" placeholder="What was done, or what is needed">
      <button class="chip" data-mod="trucks" data-act="note" data-v="${esc(L)}|ok">Handled</button><button class="chip" data-mod="trucks" data-act="note" data-v="${esc(L)}|act">Needs someone</button>${v.n && v.n.k ? `<button class="chip" data-mod="trucks" data-act="note" data-v="${esc(L)}|clear">Clear</button>` : ''}</div>
     ${shareNote()}</div>
     <div class="card"><dl>
      <dt>Status from sources</dt><dd>${esc(i.stSrc[0])}${i.stNote ? ` <span class="note">(${esc(i.stNote)})</span>` : ''}${i.load ? ` <span class="note">Owlery load ${esc(i.load.id)} · ${esc(i.load.status)}</span>` : ''}</dd>
      <dt>Key date</dt><dd>${v.d !== 'none' ? esc(fmt(v.d)) : '—'}${v.e ? ` <span class="note">by hand; source ${esc(i.d !== 'none' ? fmt(i.d) : 'none')}</span>` : ''}${i.b ? ` <span class="note">build ${esc(fmt(i.b))}${i.sl ? ', SLA ' + esc(fmt(i.sl)) : ''}</span>` : i.exit ? ' <span class="note">clear-out run: no build or SLA flags</span>' : ''}</dd>
      <dt>Broker</dt><dd>${i.brk ? `${esc(i.brk.b)} <span class="note">${esc(i.brk.src)}</span>` : x.brk ? esc(x.brk.b) : 'NA'}</dd>
      <dt>NetSuite</dt><dd>${v.ns ? `<span class="tk-${v.ns.c || 'mute'}">${esc(v.ns.t)}</span>${i.ns && i.ns.IF[0] ? ` <span class="note">${esc(i.ns.IF[0])}${i.ns.IR[0] ? ' · ' + esc(i.ns.IR[0]) : ''}</span>` : ''}${ml ? ' <span class="note">(with the manual status)</span>' : ''}` : 'No NetSuite TO'}</dd>
      ${i.kind === 'x' && i.nsTxt ? `<dt>Note</dt><dd>${esc(i.nsTxt)}</dd>` : ''}
      ${i.kind === 'x' ? `<dt>Pickup</dt><dd>${i.pu ? esc(fmt(i.pu)) : 'TBD'}${i.drT ? ' · delivery appointment ' + esc(i.drT) : ''}</dd>${(i.lines || []).length ? `<dt>Contents</dt><dd>${i.lines.map(l => `<div>${esc(l[0])} · ${OPS.n0(l[1])} lb</div>`).join('')}</dd>` : ''}` : ''}
      ${clos(v).length ? `<dt>Site closure</dt><dd>${clos(v).map(z => `<div class="tk-${z.closed ? 'bad' : 'watch'}">${esc(z.txt)} <span class="note">${esc(z.tip)}</span></div>`).join('')}</dd>` : ''}
     </dl></div></div>`;
    const dr = draft(v); if (dr) h += `<div class="card" style="margin-top:12px"><b>Draft</b> <span class="note">not sent; copy it into an email</span><p class="tk-draft" id="tk-dr">${esc(dr)}</p><button class="btn ghost" data-mod="trucks" data-act="copy" data-v="tk-dr">Copy</button></div>`;
  }
  const rows = [];
  if (!i && x.brk) rows.push(['Broker', `${esc(x.brk.b)} <span class="note">${esc(x.brk.src)}</span>`]);
  for (const bl of ((F && F.blocked) || []).filter(z => new RegExp('\\b' + t + '\\b').test(z.id))) rows.push(['Held up by material', `<b>${esc(bl.mat)}</b>: ${esc(bl.why)} <span class="note">PO that fills it: ${esc(bl.po || 'none recorded')}</span>`]);
  if (x.on) rows.push(['Rides on', `${toL(x.on)} <span class="note">one truck, counted once</span>`]);
  if (x.with) rows.push(['Rides with it', x.with.map(toL).join(', ')]);
  if (x.shared) rows.push(['Shared by runs', x.shared.map(runL).join(' + ')]);
  if (x.split) rows.push(['Split by run', Object.entries(x.split).map(([k, ls]) => `<div><b>${runL(k)}</b>: ${esc(ls.map(l => l[0] + ' ' + OPS.n0(l[1])).join(', '))}</div>`).join('')]);
  if (x.load) rows.push(['Owlery load', `${esc(x.load.id)} · ${esc(x.load.status)}${x.load.tos.length > 1 ? ' · carries ' + x.load.tos.map(toL).join(', ') : ''}${(x.load.pu || []).map(p => `<div class="note">Pickup ${esc(p.loc)} ${esc(fmt(p.d))}${p.t ? ' ' + esc(p.t) : ''}</div>`).join('')}${(x.load.dr || []).map(p => `<div class="note">Drop ${esc(p.loc)} ${esc(fmt(p.d))}${p.t ? ' ' + esc(p.t) : ''}</div>`).join('')}`]);
  if (x.geneva) { const g = x.geneva; rows.push(['Geneva email', `${esc(g.status || '')}${g.pu && g.pu.act ? ' · picked up ' + esc(fmt(g.pu.act)) : ''}${g.dr && g.dr.act ? ' · delivered ' + esc(fmt(g.dr.act)) : ''}${g.plt ? ' · ' + esc(g.plt) + ' plt' : ''} <span class="note">as of ${esc(String((F.src || {})['Geneva emails'] || '').slice(0, 10))}</span>`]); }
  if (x.mail) { const m = x.mail; rows.push(['Dropoff email', `<b>${esc({delivered: 'Arrived', conflict: 'Conflict', enroute: 'En route', appt: 'Appointment', tender: 'Tendered'}[m.kind] || m.kind)}</b> ${esc(fmt(m.d))}${m.t ? ' ' + esc(m.t) : ''} · ${esc(m.from || '')}: ${esc(m.note || '')} ${httpsA(m.url, 'thread')}${m.carrier ? ' · ' + esc(m.carrier) : ''} <span class="note">email read ${esc((F.src || {})['Owlery email threads'] || '')}; not a NetSuite receipt</span>`]); }
  if (x.dock) rows.push(['Dock', x.dock.map(r => `<div>${r.dir === 'in' ? 'Inbound' : 'Outbound'} ${esc(fmt(r.d))} at ${OPS.D.sites[r.wh] ? OPS.siteLink(r.wh) : esc(r.wh)}${r.pal ? ' · ' + esc(r.pal) + ' plt' : ''} <span class="note">${esc(r.frm || '')} → ${esc(r.to || '')}</span></div>`).join('')]);
  if (rows.length) h += `<div class="card" style="margin-top:12px"><dl>${rows.map(([a, b]) => `<dt>${esc(a)}</dt><dd>${b}</dd>`).join('')}</dl></div>`;
  if (iss.length) h += `<div style="margin-top:12px">${iss.map(z => `<div class="item ${SEV[z.k] >= 65 ? 'hi' : ''}" style="cursor:default"><b>${esc(z.t)}</b><span class="why">Owlery load ${esc(z.load)} · ${esc(z.from || '?')} → ${esc(z.to || '?')}${z.dr ? ' · drop ' + esc(fmt(z.dr)) : ''}</span><div class="act">${esc(z.a)}</div></div>`).join('')}</div>`;
  return {title: 'Truck', order: 15, id: 'tk-to', html: h};
}
function draft(v) {  // prose only; never sent
  const i = v.i, w = v.n && v.n.k === 'act' ? v.n.t : v.why; if (!w) return null;
  const tos = i.tos.join(' and '), dt = i.d !== 'none' ? fmt(i.d) : 'the planned date';
  if (/UNIS/.test(w)) return `Hi UNIS team, could you please ${/recommit/.test(w) ? 'recommit' : 'pick and stage'} ${v.ul && v.ul[2] ? v.ul[2] : 'the DN'} for ${tos} today? It is due to ship ${i.u && i.u.ship ? 'on ' + fmt(i.u.ship) : 'now'} for ${shortRun(i.k)}, and WISE still shows it ${i.u && i.u.status ? String(i.u.status).toLowerCase().replace(/_/g, ' ') : 'without a DN'}, not picked. Please reply with the pickup time once it is ready. Thank you.`;
  if (/ETA|pickup/.test(w)) return `Hi, could you please confirm the pickup and current ETA for ${tos}${i.brk ? ' (' + i.brk.b + ')' : ''}? We have it dropping ${dt} for ${shortRun(i.k)} and need to confirm it still lands in time. Thank you.`;
  return null;
}

// ---------- run, overview, site ----------
function list(vs, empty) {
  return vs.length ? `<div class="tk-grid">${vs.map(v => card(v)).join('')}</div>` : `<p class="note">${esc(empty)}</p>`;
}
function byDay(vs, runs, dest) {  // IMD v1 Trucks by day: build lines for the runs shown (not clear-outs; the destination filter applies)
  const days = [...new Set(vs.map(v => v.d))], ex = new Set(F.exit || []);
  const builds = runs.filter(k => !ex.has(k) && (!dest || dest === 'all' || !(F.coman || {})[k] || F.coman[k] === dest)).map(k => [k, (F.builds || {})[k]]).filter(x => x[1]);
  for (const [, b] of builds) if (!days.includes(b)) days.push(b);
  days.sort((a, b) => a === 'none' ? 1 : b === 'none' ? -1 : a < b ? -1 : 1);
  const dl = v => dName((v.i.dests || []).slice(-1)[0] || ''), bk = v => (F.builds || {})[v.i.k] || '9999-12-31';
  return days.map(d => {
    const cs = vs.filter(v => v.d === d).sort((x, y) => dl(x).localeCompare(dl(y)) || bk(x).localeCompare(bk(y)) || String(x.i.to || x.i.id).localeCompare(String(y.i.to || y.i.id)));
    const pl = builds.filter(x => x[1] === d).map(x => `<div class="tk-prod" role="separator">${esc(String(x[0]).split(' ')[0])} production starts ${esc(fmt(d))}: trucks below arrive after the build</div>`).join('');
    return `${pl}<div class="tk-day"><div class="tk-dl"><b>${d === 'none' ? 'No date' : esc(new Date(d + 'T12:00:00').toLocaleDateString('en-US', {weekday: 'short'})) + ' ' + esc(fmt(d))}</b>${d === OPS.asof ? ' · today' : ''}<span class="note">${cs.length ? cs.length + ' truck' + (cs.length > 1 ? 's' : '') : 'No trucks'}</span></div>${cs.length ? `<div class="tk-grid">${cs.map(v => card(v)).join('')}</div>` : ''}</div>`;
  }).join('');
}
function counts(vs) { const c = {bad: 0, watch: 0, ok: 0, idle: 0}; for (const v of vs) c[v.lvl]++; return c; }
function kpis(c, n) {
  return `<div class="kpis"><div class="kpi bad"><b>${c.bad}</b><span>act today</span></div><div class="kpi"><b style="color:var(--watch)">${c.watch}</b><span>watch</span></div><div class="kpi good"><b>${c.ok}</b><span>delivered</span></div><div class="kpi"><b>${c.idle}</b><span>on track</span></div><div class="kpi"><b>${n}</b><span>trucks</span></div></div>`;
}
const legend = '<p class="note">Act today: lands after build, DN commit failed, overdue. Watch: past SLA or later than planned, UNIS nudge, no load near pickup. Clear-out runs have no build or SLA flags. A manual status is marked; NetSuite decides shipped and received.</p>';
function runSection(id) {
  if (!F) return null;
  const live = (F.keys || []).includes(id), vs = every().filter(v => (v.i.runs || [v.i.k]).includes(id)).filter(inScope);
  if (!vs.length) return {title: 'Trucks', order: 12, html: `<p class="note">No trucks for this run in Owlery or NetSuite. Live runs: ${F.keys.map(runL).join(', ')}.</p>`};
  const p = live ? vs.filter(v => v.prob) : [];
  return {title: `Trucks · ${vs.length}`, order: 12, id: 'tk-run', html: (live ? '' : '<p class="note">Finished run: every TO received or closed in NetSuite (or moved to the run log). Its trucks as they finished.</p>')
    + kpis(counts(vs), vs.length) + (live ? (p.length ? `<h4 class="tk-h4">Problem loads · ${p.length}</h4>${list(p.sort((a, b) => (a.lvl === 'bad' ? 0 : 1) - (b.lvl === 'bad' ? 0 : 1)), '')}` : '<p class="note">No problem loads on this run.</p>') : '')
    + `<details class="tk-more"${live ? '' : ' open'}><summary>All ${vs.length} trucks by day</summary>${byDay(vs, [id])}</details>`
    + `<details class="tk-more"><summary>NetSuite: IFs and IRs to post · ${nsCount([id])}</summary>${nsTable([id])}</details>${legend}`};
}
function nsCount(keys) { const T = OPS.asof, seen = new Set(); for (const r of (F.nsrows || []).filter(r => keys.includes(r.run))) { const m = S.get(key('st', r.to)), c = nsCalc(r, r.done, m && MLAB[m.v] ? m.v : null, T); if (c.needIF || c.needIR) seen.add(r.to); } return seen.size; }
function overviewSection() {
  if (!F) return {title: 'Problem loads', order: 25, html: '<p class="note">Truck data not built yet.</p>'};
  const vs = all().filter(inScope), p = vs.filter(v => v.prob), c = counts(vs);
  const ik = {}; for (const x of ISS) if (!x.tos.length || x.tos.some(t => !OPS.D.tos[t] || OPS.inScope(t))) (ik[x.k] = ik[x.k] || []).push(x);
  return {title: `Problem loads · ${p.length} of ${vs.length} trucks`, order: 25, id: 'tk-ov', html: kpis(c, vs.length) + list(p, 'No problem loads on the live runs.')
    + `<p>${OPS.link('trucks-all', `All ${vs.length} trucks by day`)} · ${OPS.link('trucks-open', `Every open truck (${(F.open || []).length}, all shipments)`)} · live runs ${F.keys.map(runL).join(', ')}</p>`
    + `<h4 class="tk-h4">Site closures · next 3 weeks</h4>${closuresTable(21)}`
    + `<h4 class="tk-h4">Truck issues across every shipment · ${ISS.length}</h4><p class="note">Every Owlery load, not only run trucks (IMD v2 "only problem loads"), most urgent first.</p>`
    + Object.keys(K).filter(k => ik[k]).map(k => `<details class="tk-more"><summary><b>${esc(K[k])}</b> · ${ik[k].length}</summary>${issueTable(ik[k])}</details>`).join('')
    + legend + `<p class="note">Sources: ${Object.entries(F.src || {}).filter(([, v]) => v).map(([k, v]) => esc(k) + ' ' + esc(v)).join(' · ')}.</p>`};
}
function issueTable(xs) {
  return `<div class="scroll"><table class="stack"><thead><tr><th>Load</th><th>TOs</th><th>Kind</th><th>Route</th><th class="n">Pickup</th><th class="n">Drop</th><th>Broker</th><th>Do</th></tr></thead><tbody>${xs.map(x =>
    `<tr><td>${OPS.link('load-' + OPS.slug(x.load), x.load)}</td><td>${x.tos.map(toL).join(', ') || '—'}</td><td>${esc((F.cats || {})[x.c] || x.c)}</td><td>${esc(x.from || '?')} → ${esc(x.to || '?')}</td><td class="n">${esc(fmt(x.pu))}</td><td class="n">${esc(fmt(x.dr))}</td><td>${esc(x.brk ? x.brk.b : 'NA')}</td><td>${esc(x.a)}</td></tr>`).join('')}</tbody></table></div>`;
}
const SITEOF = {ASMB: 'ASMB', UNIS: 'UNIS', SUMMIT: 'SUMMIT', BMC: 'BMC', TANDEM: 'TANDEM'};
function siteSection(s) {
  if (!F) return null;
  const vs = all().filter(v => (v.i.dests || []).includes(SITEOF[s] || s) && v.lvl !== 'ok').filter(inScope);
  if (!vs.length) return null;
  const p = vs.filter(v => v.prob);
  return {title: `Trucks delivering here · ${vs.length} open`, order: 30, html: (p.length ? list(p, '') : '<p class="note">None of them is a problem load.</p>') + `<details class="tk-more"><summary>All ${vs.length} open trucks by day</summary>${byDay(vs, [])}</details>`};
}

// ---------- the board and load objects ----------
let DEST = 'all';
function board() {
  const vs = all().filter(inScope), dc = {};
  for (const v of vs) for (const k of v.i.dests || []) dc[k] = (dc[k] || 0) + 1;
  if (DEST !== 'all' && !dc[DEST]) DEST = 'all';
  const shown = DEST === 'all' ? vs : vs.filter(v => (v.i.dests || []).includes(DEST));
  return `<h2>Trucks by day</h2><p class="lede">${vs.length} trucks on the live runs (${F.keys.map(runL).join(', ')}); ${vs.filter(v => v.prob).length} need attention. Pick a TO or run to open it.</p>
   <div class="chips" role="group" aria-label="Delivering to"><button class="chip" data-mod="trucks" data-act="dest" data-v="all" aria-pressed="${DEST === 'all'}">All locations ${vs.length}</button>${Object.keys(dc).sort((a, b) => dc[b] - dc[a]).map(k => `<button class="chip" data-mod="trucks" data-act="dest" data-v="${esc(k)}" aria-pressed="${DEST === k}">${esc(dName(k))} ${dc[k]}</button>`).join('')}</div>
   <p>${OPS.link('trucks-open', `Every open truck across all shipments (${(F.open || []).length})`)}</p>
   ${kpis(counts(shown), shown.length)}${byDay(shown, F.keys, DEST)}${legend}
   <section><h3>NetSuite: IFs and IRs to post · ${nsCount(F.keys)}</h3>${nsTable(F.keys)}</section>
   <section><h3>Held up by material</h3><p class="note">Trucks we could not build a DN or TO for because of material. UNIS stock check: ${esc(F.srcINV || 'not read')}.</p>${!(F.blocked || []).length && !(F.short || []).length ? '<p class="note">Nothing is held up by material.</p>' : ''}${(F.short || []).map(m => `<div class="item" style="cursor:default"><b>UNIS trucks carrying ${esc(m.code)} ${esc(m.name)}</b><span class="why">${OPS.n0(m.need)} cs needed, ${OPS.n0(m.avail)} available at UNIS</span></div>`).join('')}</section>
   ${(F.blocked || []).length ? `<section><h3>Held up by material · ${F.blocked.length}</h3><div class="scroll"><table class="stack"><thead><tr><th>Truck</th><th>Run</th><th>Material</th><th>Why</th><th>PO that fills demand</th></tr></thead><tbody>${F.blocked.map(b => `<tr><td>${esc(b.id)}</td><td>${runL(b.run)}</td><td>${esc(b.mat)}</td><td>${esc(b.why)}</td><td>${esc(b.po || 'none recorded')}</td></tr>`).join('')}</tbody></table></div></section>` : ''}`;
}
function loadView(id) {
  const xs = ISS.filter(x => OPS.slug(x.load) === OPS.slug(id)), o = (F.open || []).find(r => OPS.slug(r.load) === OPS.slug(id));
  if (!xs.length && !o) return '<p class="note">Load not found.</p>';
  const x = xs[0] || {load: o.load, tos: o.tos, c: o.c, status: o.status, from: o.from, to: o.to, run: o.run, brk: o.brk};
  return `<h2>Owlery load ${esc(x.load)}</h2><p class="lede">${esc(canon(x.from) || '?')} → ${esc(canon(x.to) || '?')} · ${esc((F.cats || {})[x.c] || x.c)} · ${esc(x.status)}${x.run ? ' · ' + esc(x.run) : ''}</p>
   ${o ? `<div class="card"><dl><dt>Tracker status</dt><dd>${esc(o.st)}</dd><dt>Moved</dt><dd>pickup ${esc(o.pd ? fmt(o.pd) + (o.pt && o.pt !== '00:00' ? ' ' + o.pt : '') : '?')} → delivery ${esc(o.dd ? fmt(o.dd) + (o.dt && o.dt !== '00:00' ? ' ' + o.dt : '') : '?')}${rowClos(o).map(z => ` <span class="tk-${z.closed ? 'bad' : 'watch'}" title="${esc(z.tip)}">${esc(z.txt)}</span>`).join('')}${o.ot ? ` <span class="tk-${/^Late/.test(o.ot) ? 'bad' : 'good'}">${esc(o.ot)}</span>` : ''}</dd><dt>NetSuite</dt><dd>${gtNs(o.ds)}</dd><dt>Next step</dt><dd>${gtSteps(o).map(z => `<div class="tk-${z.c}">${esc(z.t)}${z.why ? ` <span class="note">${esc(z.why)}</span>` : ''}</div>`).join('')}</dd></dl></div>` : ''}
   ${xs.map(z => `<div class="item ${SEV[z.k] >= 65 ? 'hi' : ''}" style="cursor:default"><b>${esc(z.t)}</b><span class="why">Pickup ${esc(fmt(z.pu))} · drop ${esc(fmt(z.dr))}${z.brk ? ' · ' + esc(z.brk.b) : ''}</span><div class="act">${esc(z.a)}</div></div>`).join('')}
   <div class="card"><dl><dt>TOs on it</dt><dd>${x.tos.map(toL).join(', ') || 'none (not a TO load)'}</dd><dt>Broker</dt><dd>${x.brk ? esc(x.brk.b) + ' <span class="note">' + esc(x.brk.src) + '</span>' : 'NA'}</dd></dl></div>
   <p class="note">From the Owlery 6am CSV and the Owlery API (${esc((F.src || {})['Owlery API'] || '')}). Only NetSuite counts as shipped or received.</p>`;
}

// ---------- every open truck (IMD v2 All shipments > Trucks: GTRK trkRows / gtSteps / gtGrp, trkCSV, catTrucks) ----------
const CANON = ((F && F.canon) || []).map(([p, n]) => [new RegExp(p, 'i'), n]);
const canon = n => { n = String(n || '').trim(); for (const [re, v] of CANON) if (re.test(n)) return v; return n; };
const CATSHORT = {pr: 'Production runs', fc: 'FG to FCs', rt: 'FG to retail', po: 'POs', ot: 'Other'};
const GT_ISS = [[/^Owlery not updated/, 'Update or close in Owlery', 'bad'], [/^Past delivery date/, 'Past delivery date: confirm with the carrier', 'bad'],
  [/^Pickup passed/, 'Missed pickup: confirm with the carrier', 'bad'], [/^Lands after/, 'Lands after the co-man SLA', 'bad']];
const GT_GRP = ['Delivered: close out in NetSuite', 'On the road', 'Booked and planned', 'Stale in Owlery: update or close'];
const LSTL = {delivered: ['Delivered', 'good'], transit: ['In transit', 'mute'], planned: ['Planned', 'mute'], nb: ['Not booked', 'bad'], late: ['Late or stale', 'bad']};
const addD = (d, n) => new Date(Date.parse(d + 'T12:00:00Z') + n * 864e5).toISOString().slice(0, 10);
function gtSteps(r) {  // v2 gtSteps without the paperwork steps (packing list / receipt requests and pushes are on the TO, Super Highway)
  const out = [];
  for (const t of r.iss) { const m = GT_ISS.find(x => x[0].test(t)); out.push(m ? {t: m[1], c: m[2], why: t} : {t, c: 'watch'}); }
  for (const sl of ['if', 'ir']) { const x = r.ds[sl]; if (x.st === 'reach') out.push({t: `Post the ${sl.toUpperCase()} in NetSuite`, c: 'bad', why: `${x.late} business days since ${fmt(x.due)}`}); }
  if (!out.length) {
    if (r.ls === 'transit') out.push({t: 'In transit', c: 'mute'});
    else if (r.ls === 'planned') out.push({t: r.pd ? 'Picks up ' + fmt(r.pd) : 'Planned', c: 'mute'});
    else if (r.ls === 'nb') out.push({t: 'Not booked', c: 'watch'});
    else if (r.status === 'Delivered') out.push({t: ['if', 'ir'].some(k => r.ds[k].st === 'due') ? 'Waiting on paperwork (not past due)' : 'Waiting on documents', c: 'mute'});
    else out.push({t: 'No action', c: 'mute'});
  }
  return out;
}
const gtAct = r => gtSteps(r).some(z => z.c !== 'mute');
const gtGrp = r => r.status === 'Delivered' ? 0 : r.status === 'In Progress' ? 1 : (r.dd || '') < addD(OPS.asof, -7) ? 3 : 2;
function gtNs(ds) {
  const one = (x, l) => x.st === 'ok' ? `<span class="tk-good">${esc(x.done)}</span>` : x.st === 'part' ? `<span class="tk-watch">${esc(x.done)} part</span>` : x.st === 'na' ? `<span class="note">${l} n/a</span>`
    : x.st === 'nyd' ? `<span class="note">${l} not due</span>` : x.st === 'reach' ? `<b class="tk-bad">No ${l} · ${x.late} bd</b>` : `<span class="tk-watch">${l} due</span>`;
  return `<div>${one(ds.if, 'IF')}</div><div>${one(ds.ir, 'IR')}</div>`;
}
const docCSV = x => x.st === 'ok' ? x.done : x.st === 'part' ? x.done + ' (part)' : x.st === 'na' ? 'n/a' : x.st === 'nyd' ? 'Not due' : x.st === 'reach' ? 'Missing ' + x.late + 'd' : 'Due';
const linesOf = r => r.tos.flatMap(t => ((OPS.D.tos[t] || {}).lines || []).map(l => [t, ...l]));
const TRK_COLS = ['Category', 'Status', 'TO #', 'PO', 'SKU', 'Description', 'Shipper', 'COO', 'Receiver', 'COD', 'Broker', 'Truck Type', 'BOL #', 'Pickup Date', 'Pickup Appt', 'Delivery Date', 'Delivery Appt', 'Qty (Cases)', 'Units per Case', 'Qty (Units)', 'Cases per Pallet', 'Qty (Pallets)', 'Freight Cost ($)', 'IF #', 'IR #', 'BOL', 'Packing list', 'Receipt', 'IF', 'IR', 'On time', 'Notes'];
const LINE_COLS = ['Category', 'Status', 'TO #', 'PO', 'SKU', 'Spec', 'Shipper', 'Receiver', 'Broker', 'Pickup Date', 'Delivery Date', 'Qty ordered', 'Qty received', 'Qty (Cases)', 'Qty (Pallets)', 'IF #', 'IR #', 'On time'];
function trkVals(r) {  // v2 trkRows row.v (the FG Shipment Tracker columns); BOL / packing list / receipt are blank here, they are on each TO
  const ln = linesOf(r), sku = ln.length === 1 ? ln[0][1] : ln.length ? ln.length + ' items' : '';
  return [CATSHORT[r.c], r.st, r.tos.join(' + ') || (r.c === 'po' ? '' : r.load), r.po, sku, '', canon(r.from), '', canon(r.to), '', r.brk ? r.brk.b : '', '', '', r.pd, r.pt, r.dd, r.dt, r.cs, '', '', '', r.pal, '',
    r.fs.join(' '), r.rs.join(' '), '', '', '', docCSV(r.ds.if), docCSV(r.ds.ir), r.ot, r.iss.join('; ')];
}
function lineVals(r) {
  const v = trkVals(r), ln = linesOf(r);
  return ln.length ? ln.map(l => [v[0], v[1], l[0], r.po, l[1] || '', '', v[6], v[8], v[10], r.pd, r.dd, l[2] == null ? '' : l[2], l[3] == null ? '' : l[3], '', v[21], v[23], v[24], r.ot])
    : [[v[0], v[1], v[2], r.po, '', '', v[6], v[8], v[10], r.pd, r.dd, '', '', '', v[21], v[23], v[24], r.ot]];
}
let OPEN = {f: 'all', tl: 'truck', q: ''};
function openRows() {
  const q = OPEN.q.toLowerCase().split(/\s+/).filter(Boolean);
  return (F.open || []).filter(r => !r.tos.length || r.tos.some(t => !OPS.D.tos[t] || OPS.inScope(t)))
    .filter(r => OPEN.f === 'act' ? gtAct(r) : true)
    .filter(r => { if (!q.length) return true; const h = (trkVals(r).join(' ') + ' ' + r.load).toLowerCase(); return q.every(w => h.includes(w)); });
}
function openView() {
  if (!F) return '<p class="note">Truck data not built yet.</p>';
  const R0 = F.open || [], R = openRows(), nI = R0.filter(gtAct).length, owe = R0.filter(r => r.nsx).length;
  const seg = (act, cur, opts) => `<div class="chips" role="group">${opts.map(([v, l]) => `<button class="chip" data-mod="trucks" data-act="${act}" data-v="${v}" aria-pressed="${cur === v}">${esc(l)}</button>`).join('')}</div>`;
  const tm = (d, t) => d ? fmt(d) + (t && t !== '00:00' ? ' ' + t : '') : '?';
  const truck = r => r.tos.length ? r.tos.map(toL).join(' + ') : OPS.link('load-' + OPS.slug(r.load), r.c === 'po' && r.po ? r.po : r.load);
  let h = `<h2>Open trucks · ${R0.length}</h2><p class="lede">Every truck still open in NetSuite, across all shipments, grouped by what it needs next: ${owe} with an IF or IR to post. A truck drops off once its IF and IR are posted. Packing list, receipt and BOL are on each TO (Super Highway paperwork).</p>
   <div class="tk-row">${seg('otl', OPEN.tl, [['truck', 'Trucks'], ['line', 'Line items']])}${seg('of', OPEN.f, [['all', 'All ' + R0.length], ['act', 'Needs action ' + nI]])}
    <input type="search" id="tk-oq" placeholder="Search TO, site, broker, PO" value="${esc(OPEN.q)}" data-mod="trucks" data-chg="oq" aria-label="Search open trucks"><button class="btn ghost" data-mod="trucks" data-act="csv">Download CSV</button></div>`;
  if (OPEN.tl === 'line') {
    const rows = R.flatMap(lineVals);
    return h + `<p class="note">${rows.length} lines from today's NetSuite TO lines (ordered, shipped/received). The CSV keeps the same columns.</p><div class="scroll"><table class="stack"><thead><tr>${LINE_COLS.filter(c => !['Spec', 'Qty (Cases)'].includes(c)).map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>${rows.map(v => `<tr>${v.map((x, k) => ['Spec', 'Qty (Cases)'].includes(LINE_COLS[k]) ? '' : `<td${[11, 12, 14].includes(k) ? ' class="n"' : ''}>${k === 2 && OPS.D.tos[x] ? toL(x) : esc(k === 9 || k === 10 ? fmt(x) : typeof x === 'number' ? OPS.n0(x) : x)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
  }
  const G = [[], [], [], []]; for (const r of R) G[gtGrp(r)].push(r);
  return h + `<div class="scroll"><table class="stack tk-gt"><thead><tr><th>Truck</th><th>Lane</th><th>Moved</th><th>NetSuite</th><th>Next step</th></tr></thead><tbody>`
    + G.map((g, i) => g.length ? `<tr class="tk-gg"><td colspan="5" data-l=""><b>${GT_GRP[i]}</b> · ${g.length}${g.filter(gtAct).length ? ` <span class="note">· ${g.filter(gtAct).length} need action</span>` : ''}</td></tr>` + g.map(r => {
      const st = gtSteps(r), ls = LSTL[r.ls], cl = rowClos(r), ln = linesOf(r);
      return `<tr><td>${truck(r)}<div class="note">${esc(CATSHORT[r.c])}${r.po ? ' · ' + esc(r.po) : ''}${ln.length ? ' · ' + esc(ln.length === 1 ? ln[0][1] : ln.length + ' items') : ''}${r.run ? ' · ' + runL(r.run) : ''}</div></td>
        <td>${esc(canon(r.from) || '?')} → ${esc(canon(r.to) || '?')}${r.brk ? `<div class="note">${esc(r.brk.b)}</div>` : ''}</td>
        <td><span class="tk-${ls[1]}">${ls[0]}</span><div class="note" title="Pickup ${esc(tm(r.pd, r.pt))} · delivery ${esc(tm(r.dd, r.dt))}">${esc(r.pd ? fmt(r.pd) : '?')} → ${esc(r.dd ? fmt(r.dd) : '?')}</div>${cl.map(z => `<div class="tk-${z.closed ? 'bad' : 'watch'}" title="${esc(z.tip)}">${esc(z.txt)}</div>`).join('')}${/^Late/.test(r.ot) ? `<div class="tk-bad">${esc(r.ot)}</div>` : ''}</td>
        <td>${gtNs(r.ds)}</td><td>${st.map((z, k) => `<div class="${z.c === 'mute' ? 'note' : 'tk-' + z.c}"${z.why ? ` title="${esc(z.why)}"` : ''}>${k ? '' : '<b>'}${esc(z.t)}${k ? '' : '</b>'}</div>`).join('')}</td></tr>`; }).join('') : '').join('')
    + (R.length ? '' : '<tr><td colspan="5" class="note">No trucks for this filter.</td></tr>') + `</tbody></table></div>`;
}
function csvDownload() {  // v2 trkCSV: every tracker column; a file, nothing is sent anywhere
  const q = v => { v = v == null ? '' : String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
  const R = openRows(), line = OPEN.tl === 'line', cols = line ? LINE_COLS : TRK_COLS, rows = line ? R.flatMap(lineVals) : R.map(trkVals);
  const txt = '\ufeff' + [cols, ...rows].map(a => a.map(q).join(',')).join('\r\n'), fn = 'Shipments_' + (line ? 'line_items_' : 'trucks_') + OPS.asof + '.csv';
  (async () => { let dl = null; try { dl = window.claude && window.claude.use ? await window.claude.use('downloads') : null; } catch (e) {}
    if (dl) { try { await dl.save({filename: fn, data: txt}); } catch (e) {} return; }
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([txt], {type: 'text/csv;charset=utf-8'})); a.download = fn; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500); })();
}
const CATNAME = {'Production runs': 'pr', 'FG to fulfillment centers': 'fc', 'FG to retail': 'rt', 'Purchase orders': 'po', 'Other': 'ot'};
function catSection(name) {  // v2 catTrucks on the shipment category object: live loads by delivery day, old open loads folded
  const c = CATNAME[name]; if (!F || !c) return null;
  if (c === 'pr') return {title: 'Trucks', order: 40, html: `<p class="note">Production-run trucks are on each run (live runs ${F.keys.map(runL).join(', ')}) and on ${OPS.link('trucks-all', 'Trucks by day')}.</p>`};
  const Ls = (F.open || []).filter(r => r.c === c), T = OPS.asof, cut = addD(T, -7), old = [], by = {};
  if (!Ls.length) return {title: 'Trucks', order: 40, html: '<p class="note">Nothing live here.</p>'};
  for (const r of Ls) { const d = r.dn0 || r.pd0 || 'none'; if (d !== 'none' && d < cut && r.status !== 'Delivered') { old.push(r); continue; } (by[d] = by[d] || []).push(r); }
  const cardR = r => { const [lab, cl] = LSTL[r.ls], id = r.tos.length ? r.tos.map(toL).join(' + ') : OPS.link('load-' + OPS.slug(r.load), c === 'po' && r.po ? r.po : r.load);
    const pu = r.pd0 ? (r.status === 'Delivered' || r.status === 'In Progress' ? 'picked up ' : 'pickup ') + fmt(r.pd0) : 'pickup not set', dl = r.dn0 ? (r.status === 'Delivered' ? 'delivered ' : 'delivers ') + fmt(r.dn0) : 'delivery not set';
    return `<div class="tk-card tk-b-${cl === 'good' ? 'ok' : cl === 'bad' ? 'bad' : 'idle'}"><div class="tk-h"><b>${id}</b><span class="tk-lv tk-${cl}">${lab}</span></div><div class="tk-r">${esc(canon(r.from) || '?')} → ${esc(canon(r.to) || '?')}</div><div class="tk-s">${esc(pu)} · ${esc(dl)}</div>${rowClos(r).map(z => `<div class="tk-u tk-${z.closed ? 'bad' : 'watch'}" title="${esc(z.tip)}">${esc(z.txt)}</div>`).join('')}<div class="tk-r">Broker: ${r.brk ? esc(r.brk.b) : 'NA'}${r.pal ? ' · ' + esc(r.pal) + ' plt' : ''}</div>${r.nsx ? `<div class="tk-u tk-watch">NetSuite: ${esc(r.nsx)}</div>` : ''}</div>`; };
  const days = Object.keys(by).sort((a, b) => a === 'none' ? 1 : b === 'none' ? -1 : a.localeCompare(b));
  return {title: `Trucks by day · ${Ls.length} live loads`, order: 40, html: `<p class="note">By delivery day. Broker and dates from the Owlery API; NetSuite from the TO.</p>`
    + (old.length ? `<details class="tk-more"><summary>${old.length} load${old.length > 1 ? 's' : ''} dated over a week ago, still open in Owlery · close or update them in Owlery</summary><div class="tk-grid">${old.map(cardR).join('')}</div></details>` : '')
    + days.map(d => `<div class="tk-day"><div class="tk-dl"><b>${d === 'none' ? 'No date' : esc(new Date(d + 'T12:00:00').toLocaleDateString('en-US', {weekday: 'short'})) + ' ' + esc(fmt(d))}</b>${d === T ? ' · today' : ''}<span class="note">${by[d].length} truck${by[d].length > 1 ? 's' : ''}</span></div><div class="tk-grid">${by[d].sort((a, b) => String(a.to).localeCompare(String(b.to)) || String(a.load).localeCompare(String(b.load))).map(cardR).join('')}</div></div>`).join('')};
}

// ---------- queue: problem loads (depend on manual statuses, so built here) ----------
function queue() {
  if (!F) return [];
  const Q = [], coreT = new Set(OPS.D.queue.filter(q => q.kind === 'to' && /no truck|pickup/.test(q.title)).map(q => q.obj));
  for (const v of all()) {
    const i = v.i, t = i.tos.find(x => OPS.D.tos[x]);
    if (v.m && v.m.v !== 'planned' && t && !i.done && i.ns && (v.m.v === 'delivered' ? !i.ns.IR[0] : !i.ns.IF[0]))
      Q.push({sev: 60, kind: 'to', obj: t, group: 'receipts', title: `${t}: marked ${MLAB[v.m.v].toLowerCase()} by hand, no ${v.m.v === 'delivered' ? 'IR' : 'IF'} in NetSuite`, why: `Set by ${OPS.nameOf(v.m.by)} ${when(v.m.at)}; source says ${i.stSrc[0]}`, act: `Post the ${v.m.v === 'delivered' ? 'IR' : 'IF'} once the paperwork confirms it`});
    if (!v.prob || v.handled || (t && coreT.has(t))) continue;
    const w = (v.n && v.n.k === 'act' ? v.n.t : v.why);
    Q.push({sev: v.lvl === 'bad' ? 74 : w ? 60 : 52, kind: t ? 'to' : 'other', obj: t || i.id, group: 'trucks', go: t ? undefined : 'trucks-all',
      title: `${i.id}: ${v.st[0]}${v.after ? ', lands after build' : v.pastsl ? ', past SLA' : v.dly ? ', later than planned' : v.ul && v.ul[0] ? ', UNIS ' + v.ul[1].toLowerCase() : ''}`,
      why: `${shortRun(i.k)} · ${i.from || '?'} → ${(i.dests || []).map(dName).join(', ')}${v.d !== 'none' ? ' · drops ' + fmt(v.d) : ''}${v.m || v.e ? ' · set by hand' : ''}`, act: w || 'Watch it'});
  }
  for (const v of all()) {
    if (v.lvl === 'ok' || !inScope(v)) continue; const t = v.i.tos.find(x => OPS.D.tos[x]);
    for (const z of clos(v)) if (z.d >= OPS.asof) Q.push({sev: z.closed ? 70 : 55, kind: t ? 'to' : 'other', obj: t || v.i.id, group: 'trucks', go: t ? undefined : 'trucks-all',
      title: `${v.i.id}: ${z.w.toLowerCase()} ${fmt(z.d)}, ${z.x.site} ${z.closed ? 'closed' : 'limited hours'}`, why: `${z.x.holiday} · ${shortRun(v.i.k)} · Big Sheet as of ${fmt(CAL.asof)}`,
      act: z.closed ? `Move the ${z.w.toLowerCase()} or confirm ${z.x.site} will take it` : `Confirm the appointment fits ${z.x.hours || 'the shortened hours'}`});
  }
  const seen = new Set(Q.map(q => q.obj));
  const grp = {};
  for (const x of ISS) {
    const t = x.tos.find(z => OPS.D.tos[z]);
    if (['owl', 'data', 'ns'].includes(x.k) || (t && (seen.has(t) || coreT.has(t)))) { (grp[x.k] = grp[x.k] || []).push(x); continue; }
    if (t && OF[t]) continue;  // a run truck: its card above already decides
    seen.add(t || x.load);
    Q.push({sev: SEV[x.k], kind: t ? 'to' : 'other', obj: t || x.load, group: 'trucks', go: t ? undefined : 'load-' + OPS.slug(x.load),
      title: `${t || 'Load ' + x.load}: ${x.t.toLowerCase()}`, why: `${(F.cats || {})[x.c] || x.c} · ${x.from || '?'} → ${x.to || '?'}${x.dr ? ' · drop ' + fmt(x.dr) : ''}`, act: x.a});
  }
  for (const [k, xs] of Object.entries(grp)) {
    const core = new Set(OPS.D.queue.map(q => q.obj)), left = k === 'ns' ? xs.filter(x => !x.tos.some(t => core.has(t))) : xs;
    if (left.length) Q.push({sev: SEV[k], kind: 'other', obj: 'trucks-' + k, go: 'trucks-all', group: k === 'ns' ? 'receipts' : 'trucks',
      title: `${left.length} Owlery load${left.length > 1 ? 's' : ''}: ${K[k].toLowerCase()}`, why: left.slice(0, 4).map(x => x.tos[0] || x.load).join(', ') + (left.length > 4 ? '…' : ''), act: k === 'ns' ? 'Post them in NetSuite' : k === 'owl' ? 'Close or update the loads in Owlery' : 'Add the missing dates in Owlery'});
  }
  return Q;
}

// ---------- manual status everywhere the core shows the TO ----------
function after(kind, arg, main) {
  if (!F) return;
  if (kind === 'to' && OF[arg]) {
    const v = view(OF[arg]); const st = main.querySelectorAll('.steps .step');
    if (v.m && st.length >= 5) {
      const mark = (el, txt) => { el.classList.add('sig'); const s = document.createElement('span'); s.className = 'tk-manstep'; s.textContent = txt; el.appendChild(s); };
      const tag = `Manual · ${OPS.nameOf(v.m.by)} ${when(v.m.at)}`;
      if (v.m.v !== 'planned' && !st[2].classList.contains('sig')) mark(st[2], tag);
      if (v.m.v === 'delivered' && !st[4].classList.contains('sig')) mark(st[4], tag);
    }
  }
  for (const b of main.querySelectorAll('table button.lk[data-go^="to-"]')) {
    const t = b.textContent, i = OF[t]; if (!i || b.nextElementSibling?.classList.contains('tk-mantag')) continue;
    const v = view(i); if (!v.m && !(v.prob && kind !== 'overview')) continue;
    const s = document.createElement('span'); s.className = 'tag tk-mantag ' + (v.m ? '' : 'tk-' + LV[v.lvl][1]);
    s.textContent = v.m ? 'Manual: ' + MLAB[v.m.v] : LV[v.lvl][0]; s.title = v.m ? 'Truck status set by hand by ' + OPS.nameOf(v.m.by) : (v.why || v.st[0]);
    b.insertAdjacentElement('afterend', s);
  }
}

async function on(act, el) {
  const [L, k] = String(el.dataset.v || '').split('|');
  if (act === 'set') await S.set(key('st', L), k === 'reset' ? null : k);
  else if (act === 'otl') { OPEN.tl = L; OPS.redraw(); }
  else if (act === 'of') { OPEN.f = L; OPS.redraw(); }
  else if (act === 'oq') { OPEN.q = el.value || ''; OPS.redraw(); const n = document.getElementById('tk-oq'); if (n) { n.focus(); try { n.setSelectionRange(n.value.length, n.value.length); } catch (e) {} } }
  else if (act === 'csv') csvDownload();
  else if (act === 'eta') { const v = el.value; await S.set(key('eta', L), /^\d{4}-\d{2}-\d{2}$/.test(v) ? v : null); }
  else if (act === 'eta-x') await S.set(key('eta', L), null);
  else if (act === 'note') { const t = (document.getElementById('tk-note') || {}).value || ''; await S.set(key('note', L), k === 'clear' ? {k: null, t: ''} : {k, t: t.trim() || (k === 'ok' ? 'Handled' : 'Needs someone')}); }
  else if (act === 'dest') { DEST = L; OPS.redraw(); }
  else if (act === 'copy') { const t = document.getElementById(L); if (t) { try { await navigator.clipboard.writeText(t.textContent); el.textContent = 'Copied'; } catch (e) { el.textContent = 'Select the text to copy'; } } }
}

OPS.addObject('trucks', {label: 'Trucks', keys: () => ['all', 'open'], render: k => !F ? '<p class="note">Truck data not built yet.</p>' : k === 'open' ? openView() : board()});
OPS.addObject('load', {label: 'Owlery load', keys: () => [...new Set([...ISS.map(x => x.load), ...((F && F.open) || []).map(r => r.load)])], render: loadView});
OPS.addFilter({id: 'truck', label: 'Trucks', options: [['problem', 'Problem loads only'], ['manual', 'Manual status set']],
  test: (t, v) => { const i = OF[t]; if (!i || (v === 'problem' && !i.live)) return false; const w = view(i); return v === 'problem' ? w.prob : !!w.m; }});
OPS.register({name: 'trucks',
  init() {
    const st = document.createElement('style');
    st.textContent = `.tk-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,260px),1fr));gap:10px;margin:6px 0 10px}
.tk-card{border:1px solid var(--rule);border-left:5px solid var(--idle);border-radius:8px;padding:9px 11px;font-size:13px;background:var(--bg)}
.tk-b-bad{border-left-color:var(--bad)}.tk-b-watch{border-left-color:var(--watch)}.tk-b-ok{border-left-color:var(--good)}
.tk-h{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;font-size:14px}.tk-r{color:var(--mute)}.tk-s{font-weight:600;margin-top:2px}
.tk-lv{font-size:12px;font-weight:700}.tk-bad{color:var(--bad)}.tk-watch{color:var(--watch)}.tk-good{color:var(--good)}.tk-mute{color:var(--mute)}
.tk-act{color:var(--royal);font-weight:600;margin-top:3px}.tk-hd{color:var(--good);font-weight:600;margin-top:3px}.tk-u{margin-top:2px}
.tk-man,.tk-mantag{background:color-mix(in srgb,var(--watch) 18%,transparent);color:var(--ink);white-space:normal;margin-top:3px}.tk-mantag{margin-left:6px}
.tk-ed,.tk-row{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:8px}.tk-row label{flex:1 0 100%}.tk-row input[type=text]{flex:1 1 200px}
.tk-day{margin:0 0 8px}.tk-dl{display:flex;gap:10px;align-items:baseline;border-bottom:1px solid var(--rule);padding:4px 0}
.tk-prod{margin:10px 0 6px;padding:6px 10px;border-left:4px solid var(--royal);background:var(--tint);font-weight:600;font-size:13px}
.tk-more{margin:8px 0}.tk-more summary{cursor:pointer;padding:6px 0;color:var(--royal);font-weight:600}.tk-h4{font-size:15px;margin:14px 0 4px}
.tk-manstep{display:block;font-size:12px;color:var(--watch);font-weight:600}.tk-draft{white-space:pre-wrap;margin:6px 0}
.tk-drop{font-weight:400;color:var(--mute)}.tk-gg td{background:var(--tint)}.tk-gt td{vertical-align:top}.tk-row input[type=search]{flex:1 1 200px}.tk-gt td:nth-child(4){white-space:nowrap}@media(max-width:600px){.tk-gg td{padding-inline-start:0!important}}`;
    document.head.appendChild(st);
  },
  sections: {to: toSection, run: runSection, overview: overviewSection, site: siteSection, ship: catSection},
  after, on, queue});
})();
