/* PRE Ops module: materials (apps/ops/MODULES.md). Raw material coverage on every run, one object per material, the
   raw-material network object (held up by material, UNIS stock check, posting lag) and links from TOs and sites.
   Numbers come from feeds/materials.py, which is the IMD v1 Raw materials logic line for line (checked against the old
   page's own JS by checks/materials.py). Received = NetSuite RC/CL with an IR; in transit is a pickup signal (risk). */
(() => {
  const O = window.OPS, esc = O.esc, n0 = O.n0, fd = O.fd, slug = O.slug;
  const S = O.store('materials');
  const MAT = [['full', 'Fully covered', 'good'], ['partial', 'Partially covered', 'watch'], ['transit', 'In transit', 'sky'], ['pending', 'Pending shipment', 'idle'], ['notcov', 'Not covered', 'bad']];
  const STL = {rcv: 'Received (IR in NetSuite)', unv: 'Closed with no IR: not counted', trn: 'In transit (pickup signal)', pen: 'Pending shipment', extra: 'Pending, tracked outside NetSuite run tags'};
  const MANP = {trn: 'In transit (manual truck status)', pen: 'Pending shipment (manual truck status)'};
  const STC = {rcv: 'good', unv: 'watch', trn: 'sky', pen: 'idle', extra: 'idle'};
  const FILT = {}; let EDIT = null, LAGF = 'All', MQ = '';
  const F = () => O.feed('materials');
  const mlink = n => O.link('material-' + slug(n), n);
  const rlink = k => O.D.runs.some(r => r.id === k) ? O.runLink(k) : esc(k);
  const pill = (c, t, title) => `<span class="mpill ${c}"${title ? ` title="${esc(title)}"` : ''}>${esc(t)}</span>`;
  const q0 = v => v ? n0(v) : '—';
  const sortL = L => L.slice().sort((a, b) => (a.flags.full - b.flags.full) || (b.pen - a.pen) || a.n.localeCompare(b.n));  // the old page's order
  const nkey = (k, n) => slug(k) + '~' + slug(n);
  const noFeed = () => '<p class="note">Raw material coverage is not in this build (data/materials.json missing).</p>';
  const tl = t => O.D.tos[t] ? O.toLink(t) : esc(t);
  // TO numbers inside free text (held-up rows) open the TO
  const linkTOs = v => esc(v).replace(/\bTO\d{3,}\b/g, t => O.D.tos[t] ? O.toLink(t) : t);
  const when = at => new Date(at).toLocaleString('en-US', {month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit'});

  // Manual truck status (old page: MAN / manOf in toState). PRE Ops keeps it in the trucks module's shared store, keyed by the
  // truck's lead TO exactly as trucks.js writes it. Old rule: only when NetSuite has not received or closed the TO; "planned"
  // makes it pending shipment, "in transit" or "delivered" makes it in transit (picked up). NetSuite received always wins.
  const TS = O.store('trucks'), MANL = {planned: 'Planned', transit: 'In transit', delivered: 'Delivered'};
  const manOf = t => { const s = TS.get('st_' + String(t).replace(/[^A-Za-z0-9]+/g, '_')); return s && MANL[s.v] ? s : null; };
  const flagsOf = r => { const tg = r.target;
    return {full: tg > 0 && r.rcv >= tg - .5, partial: r.rcv > .5 && r.rcv < tg - .5, transit: r.trn > .5, pending: r.pen > .5, notcov: r.hasReq ? (tg - (r.rcv + r.trn + r.pen) > .5) : null}; };
  function cov(k) {  // the run's coverage with manual truck statuses applied (identical to the feed when none are set)
    const F0 = F(), X = F0 && F0.runs[k]; if (!X) return X;
    let hit = false;
    const list = X.list.map(r => {
      let ch = false; const y = {...r};
      y.tos = r.tos.map(e => { const [t, q, st] = e; if (st !== 'trn' && st !== 'pen') return e;
        const m = manOf(t); if (!m) return e; const ns = m.v === 'planned' ? 'pen' : 'trn'; ch = true;
        if (ns !== st) { y[st] -= q; y[ns] += q; } return [t, q, ns, m]; });
      if (!ch) return r; hit = true;
      y.flags = flagsOf(y); y.gap = y.hasReq ? Math.max(0, y.target - (y.rcv + y.trn + y.pen)) : null; return y; });
    return hit ? {...X, list: sortL(list), man: true} : X;
  }
  const manTxt = m => m ? ` · manual status ${MANL[m.v]} by ${O.nameOf(m.by)}, ${when(m.at)}` : '';

  function css() {
    const st = document.createElement('style');
    st.textContent = `.mpill{display:inline-block;font-size:12px;font-weight:600;border-radius:999px;padding:1px 8px;white-space:nowrap;margin:1px 2px 1px 0}
.mpill.good{background:color-mix(in srgb,var(--good) 16%,transparent);color:var(--good)}.mpill.watch{background:color-mix(in srgb,var(--watch) 18%,transparent);color:var(--watch)}
.mpill.sky{background:color-mix(in srgb,var(--sky) 20%,transparent);color:var(--royal)}.mpill.idle{background:var(--panel);color:var(--mute);border:1px solid var(--rule)}
.mpill.bad{background:color-mix(in srgb,var(--bad) 14%,transparent);color:var(--bad)}
.mstk{display:flex;height:12px;min-width:110px;border-radius:3px;overflow:hidden;background:var(--panel);position:relative}.mstk i{display:block;height:100%}
.mstk b{position:absolute;top:-2px;bottom:-2px;width:2px;background:var(--ink)}
.mcov td{vertical-align:middle}.mcov details summary{cursor:pointer;color:var(--mute);font-size:12px}.mcov details div{font-size:13px;padding:2px 0}
.mgap{color:var(--bad);font-weight:600}.mnote{font-size:12px;color:var(--mute);margin-top:2px}.mnote b{color:var(--ink);font-weight:600}
.mform{display:flex;gap:6px;flex-wrap:wrap;margin-top:4px}.mform input{flex:1 1 200px}
.mrow{display:grid;grid-template-columns:minmax(120px,220px) minmax(0,1fr) auto;gap:10px;align-items:center;padding:6px 0;border-bottom:1px solid var(--rule);font-size:14px}
.mrow .d{color:var(--mute);font-size:12px}
@media(max-width:600px){.mrow{grid-template-columns:minmax(0,1fr)}.mstk{min-width:0}}`;
    document.head.appendChild(st);
  }

  const stk = r => { const t = Math.max(r.target, r.rcv + r.trn + r.pen, 1), w = v => v / t * 100;
    return `<div class="mstk" title="Received ${n0(r.rcv)} · in transit ${n0(r.trn)} · pending ${n0(r.pen)} · ${r.hasReq ? 'planned' : 'ordered'} ${n0(r.target)}"><i style="width:${w(r.rcv)}%;background:var(--good)"></i><i style="width:${w(r.trn)}%;background:var(--sky)"></i><i style="width:${w(r.pen)}%;background:var(--idle)"></i>${r.hasReq && r.target ? `<b style="left:calc(${w(r.target)}% - 1px)"></b>` : ''}</div>`; };
  const chips = r => MAT.filter(m => r.flags[m[0]]).map(m => pill(m[2], m[1])).join(' ') || '—';
  const counts = X => Object.fromEntries(MAT.map(m => [m[0], X.list.filter(r => r.flags[m[0]]).length]));
  const segOf = X => { const c = counts(X), n = X.list.length || 1, col = {full: 'var(--good)', partial: 'var(--watch)', transit: 'var(--sky)', pending: 'var(--idle)', notcov: 'var(--bad)'};
    // one bar per ingredient by its most advanced state (fully covered, else partial, else in transit, else pending, else not covered)
    const b = {full: 0, partial: 0, transit: 0, pending: 0, notcov: 0};
    for (const r of X.list) b[r.flags.full ? 'full' : r.flags.notcov ? 'notcov' : r.flags.partial ? 'partial' : r.flags.transit ? 'transit' : 'pending']++;
    return `<div class="seg" title="${MAT.map(m => m[1] + ' ' + c[m[0]]).join(' · ')}">${Object.entries(b).map(([k, v]) => v ? `<i style="width:${v / n * 100}%;background:${col[k]}"></i>` : '').join('')}</div>`; };

  function noteHTML(k, n, quiet) {  // quiet: show a saved note only (run table); notes are added on the material
    const key = nkey(k, n), v = S.get(key);
    if (quiet && !v && EDIT !== key) return '';
    if (EDIT === key) return `<div class="mform"><input type="text" id="mnote-in" value="${esc(v ? v.v : '')}" placeholder="Why the gap is fine, or what is being done" aria-label="Note for ${esc(n)} on ${esc(k)}">
      <button class="btn" data-mod="materials" data-act="nsave" data-key="${esc(key)}">Save</button><button class="btn ghost" data-mod="materials" data-act="ncancel">Cancel</button></div>`;
    return v ? `<div class="mnote"><b>${esc(v.v)}</b> · ${esc(O.nameOf(v.by))}, ${esc(when(v.at))}${S.shared() ? '' : ' (this browser only)'} <button class="lk" data-mod="materials" data-act="note" data-key="${esc(key)}">edit</button></div>`
      : `<div class="mnote"><button class="lk" data-mod="materials" data-act="note" data-key="${esc(key)}">Add a note</button>${S.shared() ? '' : ' <span>(this browser only)</span>'}</div>`;
  }

  function tosLine(k, r) {
    if (!r.tos.length) return '<div class="note">No TO carries it for this run.</div>';
    const F0 = F();
    return r.tos.map(([t, q, st, m]) => `<div>${tl(t)} · ${n0(q)} · ${pill(STC[st], m ? MANP[st] : STL[st], m ? 'Manual truck status' : st === 'trn' ? (F0.states[t] || {}).sig : '')}${m ? `<span class="note">${esc(manTxt(m))}</span>` : ''}${F0.split.includes(t) || F0.shared[t] ? ' <span class="note">(split between runs)</span>' : ''}</div>`).join('');
  }

  function runSection(k) {
    const F0 = F(); if (!F0) return {title: 'Raw materials coverage', order: 5, html: noFeed(), id: 'mat-cov'};
    const X = cov(k); if (!X) return null;
    const L = sortL(X.list), c = counts(X), f = FILT[k] || 'all', shown = f === 'all' ? L : L.filter(r => r.flags[f]);
    const blocked = F0.held.blocked.filter(b => b.run === k), short = F0.held.short;
    const t = F0.text, offTop = X.off.slice(0, 3).map(([n, d]) => `${mlink(n)} ${d > 0 ? '+' : '−'}${n0(Math.abs(d))}`).join(', ');
    let h = `<p class="lede" style="margin-bottom:10px">${esc(t.covered || 'Covered = received in NetSuite. Open orders and ETAs are risk.')} ${X.list.length} ingredient${X.list.length === 1 ? '' : 's'}: ${c.full} fully covered, <b style="color:var(--bad)">${X.anyPlan ? c.notcov : 'NA'}</b> not covered${X.req ? `, ${X.off.length} of ${X.offTotal} off plan` : ''}.${X.archived ? ' The old dashboard has archived this run (finished or in the run log).' : ''}</p>`;
    if (!L.length) return {title: 'Raw materials coverage', order: 5, id: 'mat-cov', html: h + '<div class="empty">No NetSuite transfer order lines for this run.</div>'};
    h += `<div class="chips" style="padding:0 0 10px">` + `<button class="chip" data-mod="materials" data-act="filt" data-key="${esc(k)}" data-v="all" aria-pressed="${f === 'all'}">All ingredients ${L.length}</button>` +
      MAT.map(m => `<button class="chip" data-mod="materials" data-act="filt" data-key="${esc(k)}" data-v="${m[0]}" aria-pressed="${f === m[0]}">${esc(m[1])} ${m[0] === 'notcov' && !X.anyPlan ? 'NA' : c[m[0]]}</button>`).join('') + `</div>`;
    h += `<div class="scroll"><table class="stack mcov"><thead><tr><th>Ingredient</th><th class="n">${X.anyPlan ? 'Planned' : 'Ordered'}</th><th class="n">Received</th><th class="n">In transit</th><th class="n">Pending shipment</th><th class="n">Not covered</th><th style="min-width:120px">Coverage</th><th>Status</th></tr></thead><tbody>` +
      (shown.map(r => `<tr><td>${mlink(r.n)}<details><summary>${r.tos.length} TO${r.tos.length === 1 ? '' : 's'}</summary>${tosLine(k, r)}</details>${noteHTML(k, r.n, true)}</td>
        <td class="n">${n0(r.target)}</td><td class="n">${q0(r.rcv)}</td><td class="n">${q0(r.trn)}</td><td class="n">${q0(r.pen)}</td><td class="n">${r.flags.notcov ? `<span class="mgap">${n0(r.gap)}</span>` : '—'}</td><td>${stk(r)}</td><td>${chips(r)}</td></tr>`).join('')
       || `<tr><td colspan="8"><div class="empty">No ingredients with this status.</div></td></tr>`) + `</tbody></table></div>`;
    h += `<p class="note">Quantities are NetSuite units: lb for ingredients, each for packaging. ${X.unver.length ? `${X.unver.length} transfer order${X.unver.length === 1 ? ' is' : 's are'} closed in NetSuite with no IF or IR (${X.unver.map(tl).join(', ')}), so their material is not counted as received.` : ''}${X.man ? ' A manual truck status (set on the truck) moves some of this between pending shipment and in transit; NetSuite received always wins.' : ''}</p>`;
    // Ingredients off plan (old Scorecard "Deviation from plan" card, matDev)
    h += `<h3 style="font-size:16px;margin:16px 0 6px">Ingredients off plan${X.req ? `: ${pill(X.off.length ? 'watch' : 'good', X.off.length ? 'Off plan' : 'On plan')} ${X.off.length} of ${X.offTotal}` : ''}</h3>` +
      (!X.req ? '<p class="note">NA: no production plan with ingredient quantities is loaded for this run. Needs the planned quantity of each ingredient.</p>'
        : !X.off.length ? '<p class="note">Every ingredient on posted TOs matches the plan.</p>'
        : `<p class="note">${offTop}${X.off.length > 3 ? `, and ${X.off.length - 3} more` : ''}. Plan vs quantities on posted TOs.</p>${X.off.length > 3 ? `<details><summary>All ${X.off.length}</summary><p class="note">${X.off.map(([n, d]) => `${mlink(n)} ${d > 0 ? '+' : '−'}${n0(Math.abs(d))}`).join(', ')}</p></details>` : ''}`);
    h += `<h3 style="font-size:16px;margin:16px 0 6px">Held up by material</h3><p class="note">${esc(t.held || '')} UNIS stock check: ${esc(F0.held.src)}.</p>` + (blocked.length || short.length ? heldTable(blocked, short, true) : `<p class="note"><b>Nothing is held up by material.</b></p>`);
    h += `<details><summary>How coverage is counted</summary>${!X.anyPlan && t.noplan ? `<p class="note">${esc(t.noplan)}</p>` : ''}<p class="note">${esc(t.notcov || '')}</p>
      <p class="note">In transit means Owlery, a warehouse ship report or a Geneva email shows the pickup; NetSuite has not received it yet. A manual truck status set on the truck counts as the old dashboard counted it: planned is pending shipment, in transit or delivered is in transit, and NetSuite received always wins.</p>
      <p class="note">Plan source: ${esc(F0.src.reqSrc || '')}</p></details>`;
    return {title: 'Raw materials coverage', order: 5, id: 'mat-cov', html: h};
  }

  function poCell(ref) {  // the planner's PO (old page) plus what NetSuite's open-PO pull says about it today
    const P = F().held.po;
    if (!ref) return '<span class="note">No filling PO recorded for this line.</span>';
    if (!P) return `${esc(ref)}<div class="note">NetSuite open-PO pull not pulled yet.</div>`;
    const x = P.po[ref];
    if (!x) return esc(ref);
    return esc(ref) + (x.lines.length ? x.lines.map(l => `<div class="note">NetSuite: ${esc(l.st)}, ETA ${esc(fd(l.eta))}, ${n0(l.open)} open at ${esc(l.loc)}. Open, not received.</div>`).join('')
      : `<div class="note">Not in NetSuite's open POs due ${esc(fd(P.from))} to ${esc(fd(P.to))} (pulled ${esc(fd(P.asof))}): received, closed or due outside that window.</div>`);
  }
  function heldTable(blocked, short, inRun) {
    return `<div class="scroll"><table class="stack"><thead><tr><th>Truck</th><th>Material</th><th>Why it is held up</th><th>PO that fills demand</th></tr></thead><tbody>` +
      blocked.map(x => `<tr><td>${linkTOs(x.id)}${inRun ? '' : O.D.runs.some(r => r.id === x.run) ? '<br>' + O.runLink(x.run) : `<br><span class="note">${esc(x.run)} (not on the run list)</span>`}</td><td>${esc(x.mat)}</td><td>${linkTOs(x.why)}</td><td>${poCell(x.po)}</td></tr>`).join('') +
      short.map(m => `<tr><td>UNIS trucks carrying ${esc(m.code)}</td><td>${esc(m.code)} ${esc(m.name)}</td><td>${n0(m.need)} cs needed, ${n0(m.avail)} available at UNIS</td><td><span class="note">PO lookup needs a NetSuite PO-lines-by-item pull (not pulled yet).</span></td></tr>`).join('') +
      `</tbody></table></div>`;
  }

  // ---------- material object ----------
  function materialView(n) {
    const F0 = F(); if (!F0) return noFeed();
    const M = F0.mats[n] || {runs: [], tos: []};
    const rows = M.runs.map(k => { const X = cov(k); return {k, r: X.list.find(x => x.n === n), X}; }).filter(x => x.r)
      .sort((a, b) => (b.X.reg - a.X.reg) || (F0.runmeta[a.k].build || '').localeCompare(F0.runmeta[b.k].build || ''));
    const live = rows.filter(x => x.X.reg), tot = f => live.reduce((a, x) => a + (x.r[f] || 0), 0);
    const share = {};  // TO -> [[run, qty, state]] counted toward each run's coverage
    for (const x of rows) for (const [t, q, st, m] of x.r.tos) (share[t] = share[t] || []).push([x.k, q, st, m]);
    const tos = M.tos.filter(([t]) => !O.D.tos[t] || O.inScope(t));
    let h = `<h2>${esc(n)}</h2><p class="lede">Needed or carried by ${rows.length} run${rows.length === 1 ? '' : 's'} (${live.length} still on the run list); on ${M.tos.length} transfer order${M.tos.length === 1 ? '' : 's'} in the NetSuite pull. Covered = received in NetSuite.</p>
    <div class="kpis"><div class="kpi"><b>${n0(tot('target'))}</b><span>planned, runs on the list</span></div><div class="kpi good"><b>${n0(tot('rcv'))}</b><span>received</span></div>
    <div class="kpi"><b>${n0(tot('trn'))}</b><span>in transit</span></div><div class="kpi"><b>${n0(tot('pen'))}</b><span>pending shipment</span></div><div class="kpi bad"><b>${n0(live.reduce((a, x) => a + (x.r.flags.notcov ? x.r.gap : 0), 0))}</b><span>not covered</span></div></div>`;
    h += `<section><h3>By run</h3><div class="scroll"><table class="stack mcov"><thead><tr><th>Run</th><th class="n">Build</th><th class="n">Planned</th><th class="n">Received</th><th class="n">In transit</th><th class="n">Pending</th><th class="n">Not covered</th><th style="min-width:110px">Coverage</th><th>Status</th></tr></thead><tbody>` +
      rows.map(({k, r, X}) => `<tr><td>${rlink(k)}${X.reg ? '' : ' <span class="note">archived</span>'}${noteHTML(k, n)}</td><td class="n">${fd(F0.runmeta[k].build)}</td><td class="n">${n0(r.target)}${r.hasReq ? '' : '<div class="note">ordered</div>'}</td><td class="n">${q0(r.rcv)}</td><td class="n">${q0(r.trn)}</td><td class="n">${q0(r.pen)}</td><td class="n">${r.flags.notcov ? `<span class="mgap">${n0(r.gap)}</span>` : '—'}</td><td>${stk(r)}</td><td>${chips(r)}</td></tr>`).join('') +
      `</tbody></table></div></section>`;
    h += `<section><h3>Transfer orders carrying it</h3>${tos.length ? `<div class="scroll"><table class="stack"><thead><tr><th>TO</th><th>Lane</th><th class="n">Qty on TO</th><th class="n">Ship/rec'd</th><th>NetSuite</th><th>Counts toward</th><th class="n">Ship</th><th class="n">Drop</th></tr></thead><tbody>` +
      tos.map(([t, q, r]) => { const x = O.D.tos[t] || {};
        return `<tr><td>${tl(t)}</td><td>${esc(x.from || '')}${x.from || x.to ? ' → ' : ''}${esc(x.to || '')}</td><td class="n">${n0(q)}</td><td class="n">${r == null ? '' : n0(r)}</td><td>${O.D.tos[t] ? O.stTag(x.s) : '<span class="note">not a NetSuite TO here</span>'}</td>
        <td>${(share[t] || []).map(([k, q2, st, m]) => `<div>${rlink(k)} ${n0(q2)} ${pill(STC[st], m ? MANP[st] : STL[st], m ? 'Manual truck status' + manTxt(m) : st === 'trn' ? (F0.states[t] || {}).sig : '')}</div>`).join('') || '<span class="note">no run</span>'}</td><td class="n">${fd(x.ship)}</td><td class="n">${fd(x.drop)}</td></tr>`; }).join('') +
      `</tbody></table></div>` : '<p class="note">No TO in this view carries it.</p>'}<p class="note">"Counts toward" is the share the old dashboard credits to each run (shared TOs split by plan). Only NetSuite counts as received.</p></section>`;
    return h;
  }

  // ---------- raw material network object ----------
  function lagHTML() {  // old rmLagHTML: headline, six tiles with the change from the prior month, trend, month table, sites
    const L = F().lag; if (!L) return '<p class="note">Raw material posting lag not pulled yet (RMLAG block missing).</p>';
    const FL = ['All', 'TO IF', 'TO IR', 'PO IR'], st = L.stats, f = LAGF;
    const ms = L.months.filter(m => m < L.cur && st[m + '|' + f]), c = st[ms[ms.length - 1] + '|' + f], p = st[ms[ms.length - 2] + '|' + f];
    const mL = m => new Date(m + '-15T12:00:00').toLocaleDateString('en-US', {month: 'long', year: 'numeric'});
    const mS = m => new Date(m + '-15T12:00:00').toLocaleDateString('en-US', {month: 'short'});
    const sg = (v, d1) => v == null ? 'NA' : (v > 0 ? '+' : '') + (d1 ? v.toFixed(1) : v);
    const dc = (v, lower) => v == null || v === 0 ? '' : ((lower ? v < 0 : v > 0) ? 'color:var(--good)' : 'color:var(--bad)');
    let h = `<div class="chips" style="padding:0 0 10px">${FL.map(x => `<button class="chip" data-mod="materials" data-act="lagf" data-v="${esc(x)}" aria-pressed="${f === x}">${x === 'All' ? 'All raw materials' : esc(x)}</button>`).join('')}</div>`;
    if (!c) return h + '<p class="note">No raw-material IFs or IRs in NetSuite for this type.</p>';
    const noun = {All: 'raw-material IFs and IRs', 'TO IF': 'raw-material TO item fulfillments', 'TO IR': 'raw-material TO item receipts', 'PO IR': 'raw-material PO item receipts'}[f];
    h += `<p>In <b>${mL(c.m)}</b>, <b>${c.ot}%</b> of ${noun} were posted within 2 business days of the actual ship or receive date (${sg(p ? c.ot - p.ot : null)} pts vs ${p ? mL(p.m) : 'the prior month'}). Median ${c.med} business days. ${c.prov ? pill('watch', 'Provisional') : pill('good', 'Final')}</p>`;
    const pm = p ? new Date(p.m + '-15T12:00:00').toLocaleDateString('en-US', {month: 'long'}) : 'the prior month';
    const kpi = (t, v, d, cs, tail) => `<div class="kpi"><b>${v}</b><span>${t}</span><span style="display:block"><span style="${cs || ''}">${d}</span> ${tail || 'from ' + pm}</span></div>`;
    h += `<div class="kpis">` +
      kpi('records', n0(c.n), p ? sg(c.n - p.n) : 'NA', '', p ? `from ${pm}'s ${n0(p.n)}` : 'from the prior month') +
      kpi('within 2 business days', c.ot + '%', sg(p ? c.ot - p.ot : null) + ' pts', dc(p ? c.ot - p.ot : null)) +
      kpi('same day', c.sd + '%', sg(p ? c.sd - p.sd : null) + ' pts', dc(p ? c.sd - p.sd : null)) +
      kpi('median lag', c.med + ' d', sg(p ? c.med - p.med : null), dc(p ? c.med - p.med : null, 1)) +
      kpi('average lag', c.avg.toFixed(1) + ' d', sg(p ? Math.round((c.avg - p.avg) * 10) / 10 : null, 1), dc(p ? c.avg - p.avg : null, 1)) +
      kpi('P90 lag', c.p90 + ' d', sg(p ? c.p90 - p.p90 : null), dc(p ? c.p90 - p.p90 : null, 1)) + `</div>`;
    // trend: closed months only (the month in progress reads near 100% because late postings have not arrived yet)
    const cm = L.months.filter(m => m < L.cur), curN = st[L.cur + '|' + f] ? st[L.cur + '|' + f].n : 0;
    const W = 1100, H = 260, ml = 34, mr = 56, mt = 12, mb = 24, xs = cm.length > 1 ? (W - ml - mr) / (cm.length - 1) : 0, X = i => ml + i * xs, Y = v => mt + (H - mt - mb) * (1 - v / 100);
    const COL = {All: 'var(--ink)', 'TO IF': 'var(--sky)', 'TO IR': 'var(--good)', 'PO IR': 'var(--watch)'};
    let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Share of raw-material IFs and IRs posted within 2 business days, by month" style="display:block;width:100%;max-width:100%">`;
    for (const t of [0, 25, 50, 75, 100]) svg += `<line x1="${ml}" x2="${W - mr}" y1="${Y(t)}" y2="${Y(t)}" stroke="var(--rule)"/><text x="${ml - 6}" y="${Y(t) + 4}" text-anchor="end" font-size="11" fill="var(--mute)">${t}%</text>`;
    cm.forEach((m, i) => { svg += `<text x="${X(i)}" y="${H - 6}" text-anchor="middle" font-size="11" fill="var(--mute)">${mS(m)}</text>`; });
    const LB = [];
    for (const g of FL) { const pts = cm.map((m, i) => st[m + '|' + g] ? [X(i), Y(st[m + '|' + g].ot), st[m + '|' + g]] : null).filter(Boolean); if (!pts.length) continue;
      const on = f === g, op = f === 'All' || on ? 1 : .25;
      svg += `<polyline fill="none" stroke="${COL[g]}" stroke-width="${on ? 3 : 1.5}" ${g !== 'All' && !on ? 'stroke-dasharray="5 4"' : ''} opacity="${op}" points="${pts.map(q => q[0] + ',' + q[1]).join(' ')}"/>`;
      for (const q of pts) svg += `<circle cx="${q[0]}" cy="${q[1]}" r="3.5" fill="${q[2].prov ? 'var(--bg)' : COL[g]}" stroke="${COL[g]}" opacity="${op}"><title>${esc(g)} · ${mL(q[2].m)}: ${q[2].ot}% (${q[2].n} records)</title></circle>`;
      const last = pts[pts.length - 1]; LB.push({x: last[0] + 6, y: last[1] + 4, t: last[2].ot + '%', c: COL[g], op}); }
    LB.sort((a, b) => a.y - b.y); for (let i = 1; i < LB.length; i++) if (LB[i].y - LB[i - 1].y < 11) LB[i].y = LB[i - 1].y + 11;
    for (const l of LB) svg += `<text x="${l.x}" y="${l.y}" font-size="11" fill="${l.c}" opacity="${l.op}">${l.t}</text>`;
    h += `<h4 style="margin:14px 0 4px">Share posted within 2 business days, by month</h4><div class="legend">${FL.map(g => `<span><i style="background:${COL[g]}"></i>${g === 'All' ? 'All RM' : esc(g)}</span>`).join('')}<span>Open circles are provisional months.${curN ? ` ${mL(L.cur)} (in progress, ${curN} records so far) is left off until it closes: late postings for it have not happened yet, so it would read near 100%.` : ''}</span></div>${svg + '</svg>'}`;
    h += `<h4 style="margin:14px 0 4px">Lag by month (business days) · ${f === 'All' ? 'All raw materials' : esc(f)}</h4><div class="scroll"><table class="stack"><thead><tr><th>Month</th><th class="n">Records</th><th class="n">Within 2 days</th><th class="n">Same day</th><th class="n">P20</th><th class="n">Median</th><th class="n">Avg</th><th class="n">P80</th><th class="n">P90</th></tr></thead><tbody>` +
      L.months.filter(m => st[m + '|' + f]).map(m => { const s = st[m + '|' + f];
        return m === L.cur ? `<tr><td>${mL(m)} <span class="note">in progress, not scored</span></td><td class="n">${s.n}</td><td class="n">–</td><td class="n">–</td><td class="n">–</td><td class="n">–</td><td class="n">–</td><td class="n">–</td><td class="n">–</td></tr>`
          : `<tr><td>${mL(m)}${s.prov ? ' <span class="note">provisional</span>' : ''}</td><td class="n">${s.n}</td><td class="n">${s.ot}%</td><td class="n">${s.sd}%</td><td class="n">${s.p20}</td><td class="n">${s.med}</td><td class="n">${s.avg.toFixed(1)}</td><td class="n">${s.p80}</td><td class="n">${s.p90}</td></tr>`; }).join('') + `</tbody></table></div>`;
    const key = f === 'All' ? null : f, pc = a => a ? Math.round(100 * a[1] / a[0]) + '%' : '–';
    const sr = L.sites.filter(x => x.n >= 5 && (!key || x.f[key])).sort((a, b) => key ? b.f[key][0] - a.f[key][0] : b.n - a.n);
    h += `<h4 style="margin:14px 0 4px">Sites, last 90 days</h4><div class="scroll" style="max-height:420px"><table class="stack"><thead><tr><th>Site</th><th class="n">Records</th><th class="n">Per week</th><th class="n">Within 2 days</th><th class="n">TO IF</th><th class="n">TO IR</th><th class="n">PO IR</th></tr></thead><tbody>` +
      sr.map(x => `<tr><td>${x.code && O.D.sites[x.code] ? O.siteLink(x.code) + (O.SITE[x.code] === x.s ? '' : ` <span class="note">${esc(x.s)}</span>`) : esc(x.s)}</td><td class="n">${x.n}</td><td class="n">${(x.n / (90 / 7)).toFixed(1)}</td><td class="n"><b>${Math.round(100 * x.ot / x.n)}%</b></td><td class="n">${pc(x.f['TO IF'])}</td><td class="n">${pc(x.f['TO IR'])}</td><td class="n">${pc(x.f['PO IR'])}</td></tr>`).join('') + `</tbody></table></div>`;
    h += `<p class="note">${esc(L.sitesNote || 'Sites with 5 or more records.')}</p>`;
    return h + `<details><summary>How the KPI is defined</summary><p class="note">${esc(L.def || '')} As of ${esc(L.asof)}.</p></details>`;
  }

  function networkView() {
    const F0 = F(); if (!F0) return noFeed();
    const C = {}; for (const k of Object.keys(F0.runs)) C[k] = cov(k);
    const runs = Object.keys(F0.runs).sort((a, b) => (F0.runs[b].reg - F0.runs[a].reg) || (F0.runmeta[a].build || '').localeCompare(F0.runmeta[b].build || ''));
    const reg = runs.filter(k => F0.runs[k].reg);
    const gapBy = {};
    for (const k of reg) for (const r of C[k].list) if (r.flags.notcov) gapBy[r.n] = (gapBy[r.n] || 0) + r.gap;
    const names = Object.keys(F0.mats).filter(n => !MQ || n.toLowerCase().includes(MQ.toLowerCase())).sort((a, b) => (gapBy[b] || 0) - (gapBy[a] || 0) || a.localeCompare(b));
    const nc = reg.reduce((a, k) => a + C[k].list.filter(r => r.flags.notcov).length, 0);
    const stockOld = F0.held.inv_asof && F0.held.inv_asof < O.asof;
    let h = `<h2>${nc ? `${nc} ingredient gap${nc === 1 ? '' : 's'} across ${reg.length} runs` : 'Raw materials: every planned ingredient is on a TO'}</h2>
    <p class="lede">Coverage per run, ingredients off plan, everything held up by material, the UNIS stock check and how fast raw-material moves get posted in NetSuite. Covered = received in NetSuite; open orders and ETAs are risk.</p>`;
    h += `<section><h3>Runs</h3>${runs.map(k => { const X = C[k], c = counts(X), m = F0.runmeta[k];
      return `<div class="mrow"><div>${rlink(k)}<div class="d">${esc(m.coman)} · builds ${fd(m.build)}${X.reg ? '' : ' · archived'}</div></div><div>${segOf(X)}<div class="d">${X.list.length} ingredients · ${c.full} fully covered · ${c.transit} in transit · ${c.pending} pending${X.req ? ` · ${X.off.length} off plan` : ''}</div></div><div>${X.anyPlan && c.notcov ? pill('bad', c.notcov + ' not covered') : X.anyPlan ? pill('good', 'All on TOs') : pill('idle', 'No plan')}</div></div>`; }).join('')}
      <div class="legend" style="margin-top:8px"><span><i style="background:var(--good)"></i>Fully covered</span><span><i style="background:var(--watch)"></i>Partly received</span><span><i style="background:var(--sky)"></i>In transit</span><span><i style="background:var(--idle)"></i>Pending shipment</span><span><i style="background:var(--bad)"></i>Not covered</span></div></section>`;
    // old global Scorecard "Deviation from plan" card: matDev over the runs in view (scopeKeys), largest first
    const sc = F0.scope || reg, mk = sc.filter(k => F0.runs[k].req);
    const off = sc.flatMap(k => F0.runs[k].offRaw ? F0.runs[k].offRaw.map(([n, d]) => [n, d, k]) : []).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]));
    const tot = mk.reduce((a, k) => a + F0.runs[k].offTotal, 0), pt = mk.length < sc.length ? ` Based on ${mk.length} of ${sc.length} runs that have a plan.` : '';
    h += `<section><h3>Ingredients off plan ${mk.length ? `${pill(off.length ? 'watch' : 'good', off.length ? 'Off plan' : 'On plan')} ${off.length} of ${tot}` : ''}</h3>` +
      (!mk.length ? '<p class="note">NA: no run on the list has a plan with ingredient quantities.</p>'
        : `<p class="note">${off.length ? off.slice(0, 3).map(([n, d]) => `${mlink(n)} ${d > 0 ? '+' : '−'}${n0(Math.abs(d))}`).join(', ') + (off.length > 3 ? `, and ${off.length - 3} more` : '') + '. Plan vs quantities on posted TOs.' : 'Every ingredient on posted TOs matches the plan.'}${esc(pt)}</p>` +
          (off.length ? `<details><summary>All ${off.length}, by run</summary><div class="scroll"><table class="stack"><thead><tr><th>Ingredient</th><th>Run</th><th class="n">On posted TOs vs plan</th></tr></thead><tbody>${off.map(([n, d, k]) => `<tr><td>${mlink(n)}</td><td>${rlink(k)}</td><td class="n">${d > 0 ? '+' : '−'}${n0(Math.abs(d))}</td></tr>`).join('')}</tbody></table></div></details>` : '')) + `</section>`;
    const blocked = F0.held.blocked, short = F0.held.short;
    h += `<section><h3>Held up by material</h3><p class="note">${esc(F0.text.held || '')} UNIS stock check: ${esc(F0.held.src)}.</p>${blocked.length || short.length ? heldTable(blocked, short) : '<p class="note"><b>Nothing is held up by material.</b></p>'}</section>`;
    h += `<section><h3>UNIS raw material stock check</h3><p class="note">${stockOld ? `<b style="color:var(--watch)">As of ${fd(F0.held.inv_asof)}</b>, not today: ` : ''}${esc(F0.held.src)}. Cases.${nowNote()}</p>${stockTable()}</section>`;
    h += `<section><h3>NetSuite posting lag, raw material logistics</h3>${lagHTML()}</section>`;
    h += `<section><h3>Every material</h3><input type="text" data-mod="materials" data-chg="mq" id="mq" value="${esc(MQ)}" placeholder="Filter materials" aria-label="Filter materials" style="width:100%;max-width:360px;margin-bottom:8px">
      <div class="scroll"><table class="stack"><thead><tr><th>Material</th><th class="n">Runs</th><th class="n">TOs</th><th class="n">Not covered (runs on the list)</th></tr></thead><tbody>` +
      names.map(n => `<tr><td>${mlink(n)}</td><td class="n">${F0.mats[n].runs.length}</td><td class="n">${F0.mats[n].tos.length}</td><td class="n">${gapBy[n] ? `<span class="mgap">${n0(gapBy[n])}</span>` : '—'}</td></tr>`).join('') + `</tbody></table></div></section>`;
    return h;
  }
  const nowNote = () => { const N = F().held.now;
    return N && N.asof ? ` "Now" columns: ${esc(N.src)} (${esc(fd(N.asof))}), same item codes, all lots added up. "Needed" is still the ${esc(fd(F().held.inv_asof))} demand, so short is judged on the old date only.` : ' Today\'s UNIS inventory report is not pulled yet (drive.unis_nightly).'; };
  function stockTable() {
    const F0 = F(), N = (F0.held.now && F0.held.now.asof) ? F0.held.now : null, d = N ? fd(N.asof) : '', o = fd(F0.held.inv_asof);
    return `<div class="scroll"><table class="stack"><thead><tr><th>Item</th><th class="n">Needed (${esc(o)})</th><th class="n">Available</th><th class="n">On hand</th><th class="n">Allocated</th><th class="n">On hold</th><th class="n">Incoming</th>${N ? `<th class="n">Available now (${esc(d)})</th><th class="n">Incoming now</th>` : ''}</tr></thead><tbody>` +
      F0.held.stock.map(m => { const x = N && N.items[m.code];
        return `<tr><td><b>${esc(m.code)}</b> ${esc(m.name)}</td><td class="n">${n0(m.need)}</td><td class="n"${m.avail < m.need ? ' style="color:var(--bad);font-weight:600"' : ''}>${n0(m.avail)}</td><td class="n">${n0(m.onhand)}</td><td class="n">${n0(m.alloc)}</td><td class="n">${n0(m.hold)}</td><td class="n">${n0(m.inc)}</td>` +
          (N ? (x ? `<td class="n" title="On hand ${n0(x.onhand)}, allocated ${n0(x.alloc)}, on hold ${n0(x.hold)}">${n0(x.avail)}</td><td class="n">${n0(x.inc)}</td>` : '<td class="n" colspan="2"><span class="note">not in today\'s report</span></td>') : '') + `</tr>`; }).join('') + `</tbody></table></div>`;
  }

  // search: the core finds TOs whose lines carry a material; add the material objects themselves on top of its results
  function searchHook() {
    const box = document.getElementById('search'); if (!box) return;
    box.addEventListener('input', () => setTimeout(() => {
      const v = box.value.trim().toLowerCase(), m = document.getElementById('main'), cr = m && m.querySelector('.crumb span');
      if (!v || !cr || cr.textContent !== 'Search' || m.querySelector('[data-from="materials-search"]')) return;
      const hit = Object.keys(F().mats).filter(n => n.toLowerCase().includes(v)).sort((a, b) => a.localeCompare(b));
      const nw = 'raw materials network'.includes(v) || v.includes('material');
      if (!hit.length && !nw) return;
      const sec = document.createElement('section'); sec.dataset.from = 'materials-search';
      sec.innerHTML = `<h3>Raw materials</h3><p>${[...(nw ? [O.link('materials-network', 'All raw materials')] : []), ...hit.slice(0, 40).map(mlink)].join(' · ')}${hit.length > 40 ? ` <span class="note">+${hit.length - 40} more</span>` : ''}</p>`;
      const lede = m.querySelector('.lede'); lede ? lede.after(sec) : m.appendChild(sec);
    }, 260));
  }

  O.register({
    name: 'materials',
    init() {
      css();
      const F0 = F(); if (!F0) return;
      O.addObject('material', {label: 'Raw material', keys: () => Object.keys(F0.mats), render: materialView});
      O.addObject('materials', {label: 'Raw materials', keys: () => ['network'], render: networkView});
      searchHook();
      window.__materials = {cov};  // read by checks/materials.py (manual truck status parity with the old page)
    },
    sections: {
      run: runSection,
      overview() {
        const F0 = F(); if (!F0) return null;
        const live = F0.reg.filter(k => O.D.runs.some(r => r.id === k && r.days >= -3));
        if (!live.length) return null;
        return {title: 'Raw material coverage', order: 30, html: live.map(k => { const X = cov(k), c = counts(X), m = F0.runmeta[k];
          return `<div class="mrow"><div>${rlink(k)}<div class="d">${esc(m.coman)} · builds ${fd(m.build)}</div></div><div>${segOf(X)}<div class="d">${X.list.length} ingredients · ${c.full} fully covered · ${c.transit} in transit · ${c.pending} pending</div></div><div>${X.anyPlan && c.notcov ? pill('bad', c.notcov + ' not covered') : X.anyPlan ? pill('good', 'All on TOs') : pill('idle', 'No plan')}</div></div>`; }).join('')
          + `<p class="note" style="margin-top:8px">${O.link('materials-network', 'All raw materials')}: every run, held up by material${F0.held.blocked.length ? ` (${F0.held.blocked.length})` : ''}, the UNIS stock check and the posting lag.</p>`};
      },
      to(t) {
        const F0 = F(); if (!F0) return null;
        const rows = [];
        for (const k of Object.keys(F0.runs)) for (const r of cov(k).list) for (const [t2, q, st, m] of r.tos) if (t2 === t) rows.push([r.n, k, q, st, m]);
        if (!rows.length) return null;
        return {title: 'Counts toward run coverage', order: 15, html: `<div class="scroll"><table class="stack"><thead><tr><th>Material</th><th>Run</th><th class="n">Qty credited</th><th>Counted as</th></tr></thead><tbody>` +
          rows.map(([n, k, q, st, m]) => `<tr><td>${mlink(n)}</td><td>${rlink(k)}</td><td class="n">${n0(q)}</td><td>${pill(STC[st], m ? MANP[st] : STL[st])}${m ? `<div class="note">${esc(manTxt(m).slice(3))}</div>` : st === 'trn' && (F0.states[t] || {}).sig ? `<div class="note">${esc(F0.states[t].sig)}</div>` : ''}</td></tr>`).join('') +
          `</tbody></table></div><p class="note">${F0.split.includes(t) || F0.shared[t] ? 'This TO is shared between runs; each run is credited its share (old dashboard rule). ' : ''}Received counts only with an IR in NetSuite.</p>`};
      },
      site(s) {
        const F0 = F(); if (!F0) return null;
        const L = F0.lag, rows = L ? L.sites.filter(x => x.code === s) : [];
        const stock = s === 'UNIS' && F0.held.stock.length;
        if (!rows.length && !stock) return null;
        let h = '';
        if (rows.length) { const pc = a => a ? Math.round(100 * a[1] / a[0]) + '%' : '–';
          h += `<div class="scroll"><table class="stack"><thead><tr><th>Posting lag, last 90 days</th><th class="n">Records</th><th class="n">Within 2 days</th><th class="n">TO IF</th><th class="n">TO IR</th><th class="n">PO IR</th></tr></thead><tbody>` +
            rows.map(x => `<tr><td>${esc(x.s)}</td><td class="n">${x.n}</td><td class="n"><b>${Math.round(100 * x.ot / x.n)}%</b></td><td class="n">${pc(x.f['TO IF'])}</td><td class="n">${pc(x.f['TO IR'])}</td><td class="n">${pc(x.f['PO IR'])}</td></tr>`).join('') + `</tbody></table></div><p class="note">Raw-material IFs and IRs posted within 2 business days, as of ${esc(L.asof)}. ${O.link('materials-network', 'All sites and months')}</p>`; }
        if (stock) h += `<h3 style="font-size:16px;margin:16px 0 6px">Raw material stock check</h3><p class="note">${F0.held.inv_asof && F0.held.inv_asof < O.asof ? `<b style="color:var(--watch)">As of ${fd(F0.held.inv_asof)}</b>, not today: ` : ''}${esc(F0.held.src)}. Cases.${nowNote()}</p>` + stockTable();
        return {title: 'Raw materials', order: 60, html: h};
      },
    },
    after(kind, arg, main) {
      if (kind === 'run') {  // the coverage section replaces the core's simple "plan vs TO lines" view (same place on the page)
        for (const s of main.querySelectorAll('section:not([data-from])')) { const h = s.querySelector('h3'); if (h && /^Materials: plan vs TO lines/.test(h.textContent)) s.remove(); }
      }
      if (kind === 'to' && F()) {  // item names in the core Lines table open the material
        for (const s of main.querySelectorAll('section:not([data-from])')) { const h = s.querySelector('h3'); if (!h || h.textContent !== 'Lines') continue;
          for (const td of s.querySelectorAll('tbody td:first-child')) { const n = td.textContent; if (F().mats[n]) td.innerHTML = mlink(n); } }
      }
      if (EDIT) { const i = main.querySelector('#mnote-in'); if (i) i.focus({preventScroll: true}); }
    },
    on(act, el) {
      // redraw in place: the core scrolls to the top on redraw, so keep where the person was
      const keep = fn => { const m = document.getElementById('main'), a = m.scrollTop, y = scrollY; fn(); m.scrollTop = a; scrollTo(0, y); };
      if (act === 'filt') keep(() => { FILT[el.dataset.key] = el.dataset.v; O.redraw(); });
      else if (act === 'lagf') keep(() => { LAGF = el.dataset.v; O.redraw(); });
      else if (act === 'note') keep(() => { EDIT = el.dataset.key; O.redraw(); });
      else if (act === 'ncancel') keep(() => { EDIT = null; O.redraw(); });
      else if (act === 'nsave') { const v = (document.getElementById('mnote-in') || {}).value || ''; EDIT = null; keep(() => S.set(el.dataset.key, v.trim() || null)); }
      else if (act === 'mq') keep(() => { MQ = el.value; O.redraw(); });
    },
  });
})();
