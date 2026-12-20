/* PRE Ops module `backend`: Rules, Audit and Backend (old IMD v1/v2 tabs 'rules', 'audit', 'clean').
   Lives inside the settings object (#settings, "Rules & backend"), plus small cards on the run, TO and site objects,
   a TMS-load object (#tms-<load>) and queue items (group 'other'). Data: data/backend.json (feeds/backend.py), which is
   the old page's own functions run on the same day's data. Clean-up ticks go through OPS.store('backend') with who and
   when (editors only once storage is shared, as the old Backend tab was editors only). Rule values are shown here as
   Derek's rules in the build; they are changed live where they act: the dock calculator (warehouses module) and the
   run's SLA (scorecard module), so there is one control per rule. */
(() => {
  const F = OPS.feed('backend') || {};
  const O = F.old || {};
  const S = OPS.store('backend');
  const esc = OPS.esc, fd = OPS.fd, n0 = OPS.n0, slug = OPS.slug;
  const D = () => OPS.D;
  const ui = {act: '', open: {}};
  const CLEAN = O.cleanup || [];
  const byLoad = {}; for (const c of CLEAN) byLoad[c.id] = c;
  const byTo = {}; for (const c of CLEAN) for (const t of c.tos || []) (byTo[t] = byTo[t] || []).push(c);
  const runIds = () => new Set(D().runs.map(r => r.id));
  const rl = k => runIds().has(k) ? OPS.runLink(k) : esc(k);
  const tl = t => D().tos[t] ? OPS.toLink(t) : esc(t);
  const when = at => { if (!at) return ''; const d = new Date(at); return isNaN(d) ? esc(at) : esc(d.toLocaleString('en-US', {month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit'})); };
  const stamp = e => e ? `<span class="note">${esc(OPS.nameOf(e.by))}, ${when(e.at)}</span>` : '';
  const ageDays = d => { if (!d || !/^\d{4}-\d{2}-\d{2}/.test(d)) return null; return Math.round((new Date(D().asof + 'T12:00:00') - new Date(d.slice(0, 10) + 'T12:00:00')) / 864e5); };
  const at = s => s ? fd(s.slice(0, 10)) + (s.length > 15 ? ' ' + s.slice(11, 16) + ' UTC' : '') : '';
  const fresh = (d, okDays = 1) => { const a = ageDays(d); return a == null ? `<span class="tag bk-x">${d ? 'date unreadable' : 'not pulled'}</span>` : a <= 0 ? '<span class="tag RC">today</span>' : a <= okDays ? `<span class="tag">${a} day${a === 1 ? '' : 's'} old</span>` : `<span class="tag bk-w">${a} days old</span>`; };
  const tbl = (head, rows, cls = 'stack') => `<div class="scroll"><table class="${cls}"><thead><tr>${head.map(h => `<th${/^(Rows|Pallets|Loads|Trucks|#)$/.test(h) ? ' class="n"' : ''}>${esc(h)}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div>`;
  const tr = cells => `<tr>${cells.map(c => `<td>${c}</td>`).join('')}</tr>`;
  const block = (src, h) => (src || []).find(b => b.h === h) || {items: []};
  const table = (src, h) => (block(src, h).items.find(i => i.t === 'table')) || {head: [], rows: []};
  const paras = (src, h) => block(src, h).items.filter(i => i.t === 'p').map(i => i.text);
  const oldTable = (src, h) => { const t = table(src, h); return t.rows.length ? tbl(t.head, t.rows.map(r => tr(r.map(esc)))) : '<p class="note">Not found in the old page.</p>'; };
  const failNote = O.fail ? `<p class="note bk-bad">Could not run the old page's logic on today's data (${esc(O.fail)}). Rules, audit and clean-up below are missing until the next build.</p>` : '';

  // ---------- who may edit (old page: Backend tab for editors only, LG.can) ----------
  let CAN = false;
  const refreshCan = () => OPS.canWrite().then(v => { v = !!v; if (v !== CAN) { CAN = v; OPS.redraw(); } }).catch(() => {});
  const canEdit = () => !S.shared() || CAN;   // local preview: this browser only (said on screen)
  const hasMod = n => (D().mods || []).some(m => m.name === n);
  const SC = () => hasMod('scorecard') ? OPS.store('scorecard') : null;   // read only: the run SLA override lives there
  const slaOv = k => { const st = SC(); const e = st && st.get('sla-' + slug(k)); return e && e.v ? e : null; };
  const jumpWh = label => hasMod('warehouses') ? `<button class="lk" data-mod="backend" data-act="jump" data-v="wh-rules">${esc(label)}</button>` : '';
  // a tick is stale when Owlery still lists the load on a refresh after the day it was marked fixed
  const localDay = at => { const d = new Date(at); return isNaN(d) ? '' : d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
  const fixOf = c => S.get('fix-' + slug(c.id));
  const staleFix = fx => !!fx && localDay(fx.at) < D().asof;
  const isOpen = c => { const fx = fixOf(c); return !fx || staleFix(fx); };
  const OLDKEY = 'over-30-days';
  const lc1 = t => t.charAt(0).toLowerCase() + t.slice(1);

  // ---------- queue (client side, so a clean-up ticked as fixed leaves the queue for everyone) ----------
  // which clean-ups get their own queue item: Owlery/NetSuite disagreements (kinds 1-2) and anything dated in the last 30 days;
  // older stale loads go into one roll-up item so the queue stays about today's work
  const cleanAge = c => ageDays(c.key === 4 ? c.dr : c.pu);
  const ownItem = c => c.key <= 2 || (cleanAge(c) != null && cleanAge(c) <= 30);
  const oldLoads = () => CLEAN.filter(c => c.key <= 4 && !ownItem(c));
  function cleanItem(c) {
    if (c.key > 4 || !ownItem(c) || !isOpen(c)) return null;
    const fx = fixOf(c);
    const t = (c.tos || []).find(x => D().tos[x]);
    if (t && D().queue.some(i => i.obj === t)) return null; // the TO is already in the queue; its card carries the TMS fix
    const a = cleanAge(c), recent = a != null && a <= 14;
    const sev = c.key === 4 ? (recent ? 58 : 40) : c.key === 3 ? (t ? (recent ? 52 : 38) : (recent ? 45 : 32)) : c.key === 2 ? 50 : 42;
    const short = {1: 'Owlery still open, NetSuite done', 2: 'NetSuite shipped, Owlery not updated', 3: 'pickup date passed, nothing moved', 4: 'drop date passed, still in transit'}[c.key];
    return {sev: fx ? Math.max(sev, 50) : sev, kind: t ? 'to' : 'other', obj: t || c.id, group: 'other', go: 'tms-' + slug(c.id),
      title: `Load ${c.id}${t ? ' (' + t + ')' : ''}: ${fx ? 'marked fixed, still open in Owlery' : short}`,
      why: fx ? `${OPS.nameOf(fx.by)} marked it fixed ${localDay(fx.at)}; Owlery still lists it on ${D().asof}. ${c.why}` : c.why, act: c.act};
  }
  function queue() {
    const q = [];
    if (O.fail) q.push({sev: 70, kind: 'other', obj: 'backend', group: 'other', go: 'settings', title: 'Rules and clean-up could not be read from the old page', why: String(O.fail).slice(0, 140), act: 'Rebuild after the IMD v1 build; check node and Playwright'});
    for (const f of D().feed_failures || []) q.push({sev: 80, kind: 'other', obj: 'feed-' + f.mod, group: 'other', go: 'settings', title: `Module ${f.mod} failed to build`, why: String(f.error || '').slice(0, 160), act: 'Open Rules & backend, fix the feed, rebuild'});
    for (const p of F.pulls || []) if (p.cur && p.cur.gate && p.cur.gate !== 'ok') q.push({sev: 62, kind: 'other', obj: 'pull-' + p.id, group: 'other', go: 'settings', title: `Pull ${p.id} failed its row gate`, why: `${p.cur.rows} rows, expected ${p.cur.exp ?? p.min}`, act: 'Re-pull before trusting views built on it'});
    for (const [k, v] of Object.entries(D().sources || {})) { const a = ageDays(v); if (v == null || a == null || a > 3) q.push({sev: 48, kind: 'other', obj: 'src-' + k, group: 'other', go: 'settings', title: `${k} data is ${v == null ? 'missing' : a == null ? 'undated' : a + ' days old'}`, why: `As of ${v || 'never'}; views built on it say so`, act: 'Refresh the source or confirm it is expected'}); }
    if (!canEdit()) return q;   // clean-ups are editors' work (old Backend tab)
    for (const c of CLEAN) { const i = cleanItem(c); if (i) q.push(i); }
    const old = oldLoads().filter(isOpen);
    if (old.length) q.push({sev: 34, kind: 'other', obj: 'tms-old', group: 'other', go: 'tms-' + OLDKEY, title: `${old.length} Owlery loads over 30 days past their date, never closed`,
      why: Object.entries(old.reduce((a, c) => (a[c.act] = (a[c.act] || 0) + 1, a), {})).map(([k, v]) => v + ' ' + lc1(k)).join(' · '), act: 'Close or cancel them in Owlery, then mark each fixed'});
    return q;
  }

  // ---------- settings sections ----------
  function summary() {
    const act = CLEAN.filter(c => c.key <= 4), open = act.filter(isOpen);
    const stale = Object.values(D().sources || {}).filter(v => { const a = ageDays(v); return v == null || a == null || a > 1; }).length;
    const fails = (D().feed_failures || []).length, ov = (O.runs || []).filter(r => slaOv(r.k)).length;
    const k = (n, l, id, cls = '') => `<button class="kpi bk-k ${cls}" data-mod="backend" data-act="jump" data-v="${id}"><b>${n0(n)}</b><span>${esc(l)}</span></button>`;
    return `${failNote}<div class="kpis">${k(open.length, 'TMS clean-ups to act on', 'bk-clean', open.length ? 'bad' : '')}${k(CLEAN.length - act.length, 'loads missing a date', 'bk-clean')}${k((O.tosMissing || []).length, 'TOs in Owlery, not in NetSuite', 'bk-clean')}${k(stale, 'sources older than a day', 'bk-fresh', stale ? 'bad' : '')}${k(ov, 'run SLAs overridden', 'bk-rules')}${k(fails, 'module feeds failed', 'bk-fresh', fails ? 'bad' : '')}</div>
    <p class="note">Old dashboard ${esc(O.sub || '')}. Everything here is the old page's own logic run on today's data, plus PRE Ops' own rules. ${S.shared() ? (CAN ? 'Clean-up ticks are shared with everyone who opens the app.' : 'Only editors can mark clean-ups fixed.') : 'Clean-up ticks save in this browser only until the app runs inside Claude (shared storage not connected).'}</p>`;
  }

  function freshness() {
    const src = Object.entries(D().sources || {}).map(([k, v]) => tr([esc(k), esc(v || 'not pulled'), fresh(v)]));
    const pulls = (F.pulls || []).map(p => tr([`<code>${esc(p.id)}</code>`, esc(p.system || ''), esc((p.apps || []).join(', ') || 'no app yet'),
      p.cur ? esc(at(p.cur.at)) : '<span class="note">not pulled for this date</span>',
      p.cur ? `${n0(p.cur.rows)}${p.cur.exp != null ? ' of ' + n0(p.cur.exp) : ''}` : '',
      p.cur ? (p.cur.gate === 'ok' ? '<span class="tag RC">gate ok</span>' : `<span class="tag bk-x">${esc(p.cur.gate || 'no gate')}</span>`) : (p.prev ? `last ${esc(fd(p.prev.date))}, ${n0(p.prev.rows)} rows` : '—')]));
    const ext = (F.extFeeds || []).map(f => tr([`<b>${esc(f.n)}</b>`, esc(f.from), esc(f.gives), esc(f.asof) + (f.auto ? '' : ' <span class="tag bk-w">not automatic</span>'), /^\d{4}-\d{2}-\d{2}/.test(f.asof || '') ? fresh(f.asof) : '<span class="note">kept by hand</span>']));
    const R = F.report || {};
    const steps = (R.steps || []).map(s => tr([esc(s.step), s.status === 'ran' ? '<span class="tag RC">ran</span>' : `<span class="tag bk-w">${esc(s.status)}</span>`]));
    const cnt = Object.entries(R.counts || {}).map(([k, v]) => `${esc(k)} ${esc(typeof v === 'number' ? n0(v) : v)}`).join(' · ');
    const v2 = (F.v2 || {}).feeds || [];
    const mods = D().mods || [], fails = D().feed_failures || [];
    return `<p class="lede">Every source with its as-of date. Anything not from today says how old it is; views built on it show the same date.</p>
    <h4>What PRE Ops is built from</h4>${tbl(['Source', 'As of', 'Freshness'], src)}
    <h4>Shared pulls (shared/sources.json, saved under state/pulls/${esc(F.asof || '')})</h4>${tbl(['Pull', 'System', 'Used by', 'Pulled', 'Rows', 'Gate'], pulls)}
    <p class="note">Pulls are saved by the connector tasks; this app never calls NetSuite, Owlery, Gmail or Drive itself. A pull not saved for today shows its last saved date.</p>
    <h4>Feeds the old dashboard listed (EXT.feeds)</h4>${tbl(['Feed', 'Source', 'What it gives', 'As of', 'Freshness'], ext)}
    ${paras(O.rulesTab, 'Where the data comes from').map(t => `<p class="note">${esc(t)}</p>`).join('')}
    <h4>IMD v1 build, ${esc(fd(R.date || ''))}</h4>${steps.length ? tbl(['Step', 'Status'], steps) : '<p class="note">No build report found.</p>'}
    <p class="note">${cnt}${(R.carried || []).length ? ' · carried forward: ' + esc(R.carried.join(', ')) : ' · nothing carried forward'}${R.ship_state ? ` · ship signals from ${esc(R.ship_state.tos)} TOs` : ''}</p>
    <h4>IMD v2 split page data (built ${esc(F.v2 && F.v2.build || 'unknown')}, older than today)</h4>
    ${tbl(['Feed', 'Status', 'Source', 'As of'], v2.map(f => tr([esc(f.feed), esc(f.status || ''), esc(f.source || ''), f.asof ? esc(f.asof) : '<span class="note">no date in file</span>'])))}
    <h4>PRE Ops modules in this build</h4>
    <p>${mods.map(m => `<span class="tag">${esc(m.name)}${m.feed ? ' · feed' : ''}</span>`).join(' ') || '<span class="note">none</span>'}</p>
    ${fails.length ? fails.map(f => `<div class="item hi" style="cursor:default"><b>Module ${esc(f.mod)} failed</b><span class="why">${esc(f.error)}</span></div>`).join('') : '<p class="note">Every module feed built.</p>'}`;
  }

  function rules() {
    const c = O.consts || {};
    const app = (F.appRules || []).map(([a, b]) => tr([`<b>${esc(a)}</b>`, esc(b)]));
    const prio = (O.prio || []).map((p, i) => tr([`<b>${esc(p)}</b>`, esc(['A production truck that would land after the run\'s build date.', `A production truck landing ${c.TIGHT ?? 2} days or less before the build.`, 'A production truck with more slack than that.', 'Not a production run (customer orders, unlinked loads, open POs).'][i] || '')]));
    const nv = v => v == null || v === '' ? '<span class="note">not set</span>' : esc(v);
    const W = O.wh || [], wh = hasMod('warehouses');
    const capTxt = w => [w.capIn != null ? w.capIn + ' in' : '', w.capOut != null ? w.capOut + ' out' : '', w.cap != null ? w.cap + ' total' : ''].filter(Boolean).join(' · ');
    const whName = w => D().sites[w.id] ? OPS.siteLink(w.id) : `<b>${esc(w.label)}</b>`;
    // Derek's rules in the build; the live what-if controls belong to the dock calculator (one control per rule)
    const whTable = tbl(['Warehouse', 'Shown', 'Cap in', 'Cap out', 'Total cap', 'Outside freight'],
      W.map(w => tr([whName(w), w.show ? 'yes' : 'no', nv(w.capIn), nv(w.capOut), nv(w.cap), nv(w.outside)])));
    const capped = W.filter(w => capTxt(w)), hidden = W.filter(w => !w.show);
    const whLine = `<p>Derek's rules: ${capped.length ? capped.map(w => `${whName(w)} ${esc(capTxt(w))}`).join(' · ') + ' loads a day; no dock cap elsewhere' : 'no dock caps set'}. ${W.length - hidden.length} of ${W.length} warehouses shown${hidden.length ? ` (hidden: ${hidden.map(w => esc(w.label)).join(', ')})` : ''}. No outside freight set.</p>`;
    const runs = (O.runs || []).map(r => { const o = slaOv(r.k);
      return tr([rl(r.k), esc(r.comanLabel || r.coman), esc(fd(r.build)),
        (o ? `<b>${esc(fd(o.v))}</b> <span class="tag bk-w">override</span><div class="bk-pn">Set by ${stamp(o)}; rules say ${esc(fd(r.sla))}</div>` : esc(fd(r.sla)) + (r.fallback ? ' <span class="tag bk-w">fallback</span>' : ''))
          + `<div class="bk-pn${r.fallback ? ' bk-bad' : ''}">${esc(r.slaNote || '')}</div>`,
        r.plan === 'yes' ? '<span class="tag RC">Yes</span>' : r.plan === 'totals' ? '<span class="tag bk-w">Ingredient totals only</span>' : '<span class="note">No</span>']); });
    const terms = Object.entries(F.forecastTerms || {}).map(([k, v]) => tr([`<b>${esc(k)}</b>`, esc(v)]));
    return `<p class="lede">Every rule the app uses, in plain words, with Derek's values as they are in the build. Each value is changed in one place, where it acts: dock limits in the dock calculator, a run's SLA on the run.</p>
    <h4>How PRE Ops ranks the work queue</h4>${tbl(['Rule', 'What the app does'], app, '')}
    <h4>What the status labels mean</h4>${oldTable(O.rulesTab, 'What the status labels mean')}
    <h4>How a truck's dates and status are decided</h4>${oldTable(O.rulesTab, "How a truck's dates and status are decided")}
    <h4>Truck priority</h4>${prio.length ? tbl(['Label', 'When'], prio, '') : '<p class="note">Not found.</p>'}
    <h4>Heavy dock day</h4><p>${esc(paras(O.rulesTab, 'Heavy day')[0] || '')}</p>
    <div class="bk-rg"><label>Min heavy (loads)<span class="bk-ro">${esc(c.minHeavy ?? '')}</span></label><label>Multiplier<span class="bk-ro">${esc(c.relMult ?? '')}</span></label><label>Days shown<span class="bk-ro">${esc(c.window ?? '')}</span></label></div>
    <h4>Warehouse dock limits</h4>${wh ? whLine : whTable}
    ${paras(O.rulesTab, 'Warehouses').map(t => `<p class="note">${esc(t)}</p>`).join('')}
    <p class="note">${wh ? `To try other limits, a heavier day or outside freight, use the ${jumpWh('dock capacity calculator')}: the dock plan on every warehouse, the network roll-up and the over-cap queue items recompute at once, as the old Rules tab did (this browser only). A value to keep for everyone goes into RULES in the build.` : 'The warehouse module is not in this build, so there is no dock calculator to try other values.'}</p>
    <h4>Run registry</h4>${paras(O.rulesTab, 'Run registry').map(t => `<p class="note">${esc(t)}</p>`).join('')}
    ${tbl(['Run', 'Co-man', 'Build date', 'SLA', 'Plan loaded'], runs)}
    <p class="note">${hasMod('scorecard') ? 'Change a run\'s SLA on the run itself (Scorecard): it is shared with everyone, named, and OTIF recomputes at once. ' : ''}${wh ? `Try another build date in the ${jumpWh('dock calculator')} (this browser). ` : ''}SLA fallback: when a co-man has no SLA on file, the SLA is ${esc(c.slaFallbackDays ?? '')} days before the build and is labelled as a fallback.</p>
    ${(O.untagged || []).length ? `<p class="note">TOs with no production run in NetSuite: <b>${(O.untagged || []).map(tl).join(', ')}</b>.</p>` : '<p class="note">Every TO on the board has a production run tag (RULES.untagged is empty).</p>'}
    <h4>Rules the old dashboard follows</h4>${oldTable(O.auditTab, 'Rules the dashboard follows')}
    <h4>Column meanings (old Trucks tab)</h4>${oldTable(O.auditTab, 'Column meanings (Trucks tab)')}
    ${terms.length ? `<h4>UNIS forecast terms</h4>${tbl(['Term', 'Meaning'], terms, '')}` : ''}`;
  }

  function audit() {
    const E = allEdits(), edits = E.slice(0, 200).map(x => tr([esc(x.mod), editText(x), esc(OPS.nameOf(x.e.by)), when(x.e.at)]));
    const ch = (F.changes || []).map(c => tr([`<code>${esc(c.name)}</code>`, esc(c.who || '—'), esc(c.when ? c.when + (c.time ? ' ' + c.time : '') : '—'), esc(c.why), esc(c.src)]));
    const days = []; for (const r of F.comments || []) { let d = days.find(x => x.day === r.day); if (!d) days.push(d = {day: r.day, rows: []}); d.rows.push(r); }
    const crow = r => `<tr data-bkc="${esc((r.comment + ' ' + r.rule + ' ' + r.impl + ' ' + r.open).toLowerCase())}"><td class="n">${esc(r.n)}</td><td>${esc(r.comment)}</td><td>${esc(r.rule)}</td><td>${esc(r.impl)}${r.open && r.open !== '—' ? `<div class="bk-pn"><b>Open:</b> ${esc(r.open)}</div>` : ''}</td></tr>`;
    const tn = F.old && O.tnote ? Object.entries(O.tnote.to || {}).map(([t, n]) => tr([tl(t), n.k === 'ok' ? '<span class="tag RC">handled</span>' : `<span class="tag bk-w">${esc(n.k)}</span>`, esc(n.t)])) : [];
    const lg = table(O.runLog, 'Run log');
    const q = (block(O.auditTab, "Alignment with Chuck's NetSuite posting-lag logic").items.find(i => i.t === 'pre') || {}).text;
    return `<p class="lede">What changed, who changed it and why: edits made here, the design changes in the old pages, Derek's standing rules, notes on trucks and finished runs.</p>
    <h4>Edits made in PRE Ops (every module)</h4>${edits.length ? tbl(['Where', 'Change', 'By', 'When'], edits) + (E.length > 200 ? `<p class="note">Newest 200 of ${n0(E.length)}.</p>` : '') : '<p class="note">No shared edits yet: no SLA overrides, ticks, approvals or clean-up marks.</p>'}
    <p class="note">${S.shared() ? 'Shared edits from every module (SLA overrides, checklist ticks, paperwork approvals, truck statuses, clean-up marks), newest first.' : 'Shared storage is not connected here, so this lists only edits made in this browser.'} The dock calculator's what-if values stay in each viewer's browser and are not listed.</p>
    <h4>Design changes in the old dashboard code</h4>${tbl(['Change', 'Asked by', 'When', 'What and why', 'Page'], ch)}
    <h4>Derek's comments and the standing rule each became (${n0((F.comments || []).length)})</h4>
    <input id="bk-cq" type="search" class="bk-q" placeholder="Filter comments, e.g. SLA, UNIS, Epogee" aria-label="Filter Derek's comments">
    ${days.map((d, i) => `<details class="bk-day"${i === 0 ? ' open' : ''}><summary><b>${esc(d.day)}</b> <span class="note">${d.rows.length} comment${d.rows.length === 1 ? '' : 's'}</span></summary>${tbl(['#', 'Derek said', 'Standing rule', 'Where it lives'], d.rows.map(crow))}</details>`).join('')}
    <p class="note">From pre/claude/derek_comments_log.md, newest first. A rule Derek gives once is standing.</p>
    <h4>Truck notes${O.tnote ? ' (as of ' + esc(fd(O.tnote.asof)) + ')' : ''}</h4>${tn.length ? tbl(['TO', 'State', 'Note'], tn) : '<p class="note">No truck notes.</p>'}
    <h4>Finished runs and what went wrong</h4>${lg.rows.length ? tbl(lg.head, lg.rows.map(r => tr([rl(r[0]), ...r.slice(1).map(esc)]))) : '<p class="note">No finished runs yet.</p>'}
    <p class="note">${esc(paras(O.runLog, 'Run log')[0] || '').replace('Click one to see its trucks.', 'Pick a run to open it.')}${O.repaired ? ` The old page's own run log, after repairing ${n0(O.repaired)} NetSuite dates the refresh cut short (the same repair the scorecard makes), so on-time numbers match each run's scorecard.` : ''}</p>
    <h4>How the old dashboard was designed</h4>${oldTable(O.auditTab, 'Data sources')}
    <h4>Alignment with Chuck's NetSuite posting-lag logic</h4>${oldTable(O.auditTab, "Alignment with Chuck's NetSuite posting-lag logic")}
    ${q ? `<details><summary>Documents query with Chuck's raw material filter <button class="btn ghost" data-mod="backend" data-act="copyq">Copy</button> <span class="note" id="bk-qmsg"></span></summary><pre class="bk-pre">${esc(q)}</pre></details>` : ''}
    ${paras(O.auditTab, 'Refresh').map(t => `<p class="note">${esc(t)}</p>`).join('')}`;
  }

  function cleanSec() {
    const acts = [...new Set(CLEAN.map(c => c.act))];
    const cnt = a => CLEAN.filter(c => c.act === a).length;
    const rows = CLEAN.filter(c => !ui.act || c.act === ui.act).map(c => {
      const fx = fixOf(c);
      return `<tr class="${fx && !staleFix(fx) ? 'bk-done' : ''}"><td>${OPS.link('tms-' + slug(c.id), c.id)}</td><td>${rl(c.run)}</td><td>${esc(c.st)}</td><td class="n">${c.pu ? fd(c.pu) : '—'}</td><td class="n">${c.dr ? fd(c.dr) : '—'}</td><td>${esc(c.from || '?')} → ${esc(c.to || '?')}</td><td>${(c.tos || []).map(tl).join(', ')}</td><td>${esc(c.why)}</td><td><b>${esc(c.act)}</b></td><td>${fixBtn(c)}</td></tr>`;
    });
    const old = oldLoads();
    return `<p class="lede">Loads where Owlery and NetSuite disagree, so the views ignore or flag them. Disagreements, and anything dated in the last 30 days, are each in the work queue (group Other) until someone marks them fixed; ${old.length ? `the ${OPS.link('tms-' + OLDKEY, old.length + ' older ones')} are one roll-up item there` : 'older ones are one roll-up item there'}; missing dates stay on this list.${canEdit() ? '' : ' Only editors can mark a load fixed.'}</p>
    ${(O.tosMissing || []).length ? `<p class="note"><b>${esc(O.tosMissing.join(', '))}</b> ${O.tosMissing.length > 1 ? 'are' : 'is'} referenced in Owlery but not found as a transfer order in NetSuite.</p>` : ''}
    <div class="chips bk-chips"><button class="chip" data-mod="backend" data-act="cf" data-v="" aria-pressed="${!ui.act}">All ${CLEAN.length}</button>${acts.map(a => `<button class="chip" data-mod="backend" data-act="cf" data-v="${esc(a)}" aria-pressed="${ui.act === a}">${esc(a)} ${cnt(a)}</button>`).join('')}
    <button class="btn ghost" data-mod="backend" data-act="csv">Copy as CSV</button><span class="note" id="bk-csvmsg"></span></div>
    ${tbl(['Load', 'Run', 'Owlery status', 'Pickup', 'Drop', 'Route', 'TOs', 'Why', 'Action', 'Fixed'], rows)}
    <p class="note">TO owners (the old Backend's owner counts) are on the ${OPS.link('', 'network overview')} and each owner's page.</p>`;
  }
  function fixBtn(c) {
    const fx = fixOf(c), ed = canEdit();
    if (fx) return `<span class="tag ${staleFix(fx) ? 'bk-w' : 'RC'}">${staleFix(fx) ? 'marked fixed, still in Owlery' : 'fixed'}</span> ${stamp(fx)}${ed ? ` <button class="lk" data-mod="backend" data-act="unfix" data-v="${esc(c.id)}">undo</button>` : ''}`;
    return ed ? `<button class="btn ghost" data-mod="backend" data-act="fix" data-v="${esc(c.id)}">Mark fixed</button>` : '<span class="note">open</span>';
  }
  // every shared edit, from every module's store (read only), newest first
  function allEdits() {
    const out = [];
    for (const m of D().mods || []) { let st; try { st = OPS.store(m.name); } catch (e) { continue; }
      for (const [k, e] of Object.entries(st.all() || {})) if (e && e.at) out.push({mod: m.name, k, e}); }
    return out.sort((a, b) => String(b.e.at).localeCompare(String(a.e.at)));
  }
  function editText(x) {
    const {mod, k, e} = x, v = e.v;
    if (mod === 'backend' && k.startsWith('fix-') && v && v.load) return `Load ${byLoad[v.load] ? OPS.link('tms-' + slug(v.load), v.load) : esc(v.load)} marked fixed in TMS`;
    if (mod === 'scorecard' && k.startsWith('sla-')) { const r = (O.runs || []).find(r => 'sla-' + slug(r.k) === k); return `SLA for ${r ? rl(r.k) : esc(k.slice(4))} set to <b>${esc(fd(String(v)))}</b>${r ? ` (rules say ${esc(fd(r.sla))})` : ''}`; }
    const val = typeof v === 'object' ? Object.entries(v || {}).filter(([, y]) => y != null && y !== '' && typeof y !== 'object').map(([a, y]) => a + ': ' + y).join(', ') : String(v);
    return `<code>${esc(k)}</code>${val ? ' · ' + esc(val.slice(0, 160)) : ''}`;
  }
  const cleanCard = c => `<div class="item ${c.key <= 2 ? '' : 'hi'}" style="cursor:default"><b>Load ${OPS.link('tms-' + slug(c.id), c.id)}: ${esc(c.act)}</b><span class="why">${esc(c.why)} · Owlery ${esc(c.st)}, ${esc(c.from || '?')} → ${esc(c.to || '?')}${c.pu ? ', pickup ' + fd(c.pu) : ''}${c.dr ? ', drop ' + fd(c.dr) : ''}</span><div class="act">${fixBtn(c)}</div></div>`;

  function oldView() {
    const L = oldLoads(), open = L.filter(isOpen), by = L.reduce((a, c) => (a[c.act] = (a[c.act] || 0) + 1, a), {});
    return `<h2>${n0(L.length)} Owlery loads over 30 days past their date</h2>
    <p class="lede">Never delivered, cancelled or closed in Owlery, and more than 30 days past the pickup (or drop) date. ${n0(open.length)} still open${L.length - open.length ? `, ${n0(L.length - open.length)} marked fixed` : ''}. ${Object.entries(by).map(([k, v]) => v + ' ' + esc(lc1(k))).join(' · ')}.</p>
    ${tbl(['Load', 'Run', 'Owlery status', 'Pickup', 'Drop', 'Route', 'TOs', 'Why', 'Action', 'Fixed'], L.map(c => { const fx = fixOf(c);
      return `<tr class="${fx && !staleFix(fx) ? 'bk-done' : ''}"><td>${OPS.link('tms-' + slug(c.id), c.id)}</td><td>${rl(c.run)}</td><td>${esc(c.st)}</td><td class="n">${c.pu ? fd(c.pu) : '—'}</td><td class="n">${c.dr ? fd(c.dr) : '—'}</td><td>${esc(c.from || '?')} → ${esc(c.to || '?')}</td><td>${(c.tos || []).map(tl).join(', ')}</td><td>${esc(c.why)}</td><td><b>${esc(c.act)}</b></td><td>${fixBtn(c)}</td></tr>`; }))}
    <p class="note">Old loads only skew the views; Owlery status never counts as shipped or received. ${OPS.link('settings', 'All clean-ups and the CSV')}</p>`;
  }
  function tmsView(id) {
    if (id === OLDKEY) return oldView();
    const c = byLoad[id]; if (!c) return '<p class="note">This load is not on today\'s clean-up list.</p>';
    return `<h2>Load ${esc(c.id)}</h2><p class="lede">${esc(c.why)}.</p>${cleanCard(c)}
    <div class="grid2" style="margin-top:14px"><div class="card"><dl>
      <dt>Owlery status</dt><dd>${esc(c.st)}</dd><dt>NetSuite</dt><dd>${esc(c.ns || '—')}</dd>
      <dt>TOs</dt><dd>${(c.tos || []).map(tl).join(', ') || 'none linked'}</dd><dt>Run</dt><dd>${rl(c.run)}</dd></dl></div>
     <div class="card"><dl><dt>Pickup</dt><dd>${esc(c.from || '?')}${c.pu ? ' · ' + fd(c.pu) : ' · no date'}</dd><dt>Drop</dt><dd>${esc(c.to || '?')}${c.dr ? ' · ' + fd(c.dr) : ' · no date'}</dd>
      <dt>Carrier</dt><dd>${esc(c.broker || '—')}</dd>${c.pal ? `<dt>Pallets</dt><dd>${n0(c.pal)}</dd>` : ''}</dl></div></div>
    <p class="note">From the old dashboard's TMS clean-up on ${esc(fd(D().asof))}. Owlery status never counts as shipped or received; only NetSuite does. ${OPS.link('settings', 'All clean-ups')}</p>`;
  }

  // ---------- object cards ----------
  // run: only what no other section on the run says (the scorecard owns SLA, OTIF and the finished state)
  function runCard(id) {
    const r = (O.runs || []).find(x => x.k === id); if (!r || r.plan === 'yes') return null;
    return {title: 'Run rules', order: 80, html: `<p>${r.plan === 'totals' ? '<span class="tag bk-w">Ingredient totals only</span> No truck plan loaded' : '<span class="tag bk-w">No plan loaded</span> No logistics plan loaded'} for this run, so deviation from plan and OTIF to the logistics plan are not real numbers yet. <span class="note">${OPS.link('settings', 'Run registry')}</span></p>`};
  }
  // site: the warehouses module draws the live dock rules on the site; this card is only the fallback when it is not built
  function siteCard(s) {
    if (hasMod('warehouses')) return null;
    const w = (O.wh || []).find(x => x.id === s); if (!w) return null; const c = O.consts || {};
    const caps = [w.capIn != null ? w.capIn + ' in' : '', w.capOut != null ? w.capOut + ' out' : '', w.cap != null ? w.cap + ' total' : ''].filter(Boolean).join(' · ');
    return {title: 'Dock rules', order: 80, html: `<p>${caps ? `Dock limit ${esc(caps)} loads a day; a day over it is flagged.` : `No dock cap set: a day is heavy at ${esc(c.minHeavy)} loads or ${esc(c.relMult)}× this warehouse's weekday average, whichever is larger.`}${w.outside ? ` Outside freight: ${esc(w.outside)} loads per weekday.` : ''} <span class="note">${OPS.link('settings', 'Rules')}</span></p>`};
  }
  function toCard(t) {
    const cs = byTo[t] || [], n = O.tnote && (O.tnote.to || {})[t];
    if (!cs.length && !n) return null;
    return {title: 'TMS clean-up and notes', order: 60, html: cs.map(cleanCard).join('') + (n ? `<p><b>Truck note${O.tnote.asof ? ' (as of ' + esc(fd(O.tnote.asof)) + ')' : ''}:</b> ${esc(n.t)} ${n.k === 'ok' ? '<span class="tag RC">handled</span>' : ''}</p>` : '')};
  }

  // settings: one section holding the parts in reading order, each with its own heading and anchor
  const PARTS = [['bk-sum', 'Backend at a glance', summary], ['bk-fresh', 'Data freshness', freshness], ['bk-rules', 'Rules', rules],
    ['bk-audit', 'Audit: what changed and why', audit], ['bk-clean', 'Backend clean-up: Owlery vs NetSuite', cleanSec]];
  const settingsSec = () => ({order: 10, html: PARTS.map(([id, t, fn]) => { let h; try { h = fn(); } catch (e) { console.error(e); h = `<p class="note">Could not draw: ${esc(e.message)}</p>`; }
    return `<div id="${id}" class="bk-part"><h3>${esc(t)}</h3>${h}</div>`; }).join('')});

  OPS.addObject('tms', {label: 'TMS load', keys: () => [...CLEAN.map(c => c.id), OLDKEY], render: tmsView});
  OPS.register({
    name: 'backend',
    init() {
      const st = document.createElement('style');
      st.textContent = `.bk-k{text-align:left;cursor:pointer;font:inherit;color:inherit;background:var(--bg);border:1px solid var(--rule);border-radius:10px;padding:10px 14px}.bk-k:hover{border-color:var(--royal)}
      .bk-part{margin-top:28px}.bk-part:first-child{margin-top:8px}.bk-part>h3{font-size:20px;padding-bottom:6px;border-bottom:1px solid var(--rule);margin-bottom:10px}
      section[data-from=backend] h4{margin:18px 0 6px;font-size:15px}
      .bk-pn{font-size:12px;color:var(--mute);margin-top:2px}
      .bk-rg{display:flex;flex-wrap:wrap;gap:12px 24px}.bk-rg label{display:flex;flex-direction:column;gap:4px;font-size:13px;color:var(--mute)}.bk-ro{color:var(--ink);font-size:15px}
      .tag.bk-w{background:color-mix(in srgb,var(--watch) 18%,transparent);color:var(--watch)}.tag.bk-x{background:color-mix(in srgb,var(--bad) 16%,transparent);color:var(--bad)}
      .bk-bad{color:var(--bad)}.bk-done td{opacity:.55}.bk-chips{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:8px 0}
      .bk-q{width:min(100%,360px);margin:4px 0 8px;padding:5px 8px;border:1px solid var(--rule);border-radius:6px;background:var(--bg)}
      .bk-day{margin:4px 0}.bk-day summary{cursor:pointer;padding:4px 0}.bk-pre{white-space:pre-wrap;word-break:break-word;font-size:12px;background:var(--panel);padding:10px;border-radius:6px}
      section[data-from=backend] code{font-size:12px;overflow-wrap:anywhere}section[data-from=backend] td:first-child code{white-space:nowrap}`;
      document.head.appendChild(st);
      refreshCan(); S.on(() => { if (!CAN) refreshCan(); });
    },
    sections: {
      settings: settingsSec,
      run: runCard, site: siteCard, to: toCard,
    },
    queue,
    after(kind, arg, main) {
      if (kind !== 'settings') return;
      const q = main.querySelector('#bk-cq'); if (!q) return;
      q.addEventListener('input', () => { const v = q.value.trim().toLowerCase();
        for (const d of main.querySelectorAll('.bk-day')) { let n = 0; for (const r of d.querySelectorAll('tr[data-bkc]')) { const ok = !v || r.dataset.bkc.includes(v); r.hidden = !ok; if (ok) n++; } d.hidden = !n; if (v && n) d.open = true; } });
    },
    async on(act, el) {
      const v = el.dataset.v;
      if (act === 'jump') { document.getElementById(v)?.scrollIntoView({block: 'start'}); return; }
      if (act === 'cf') { ui.act = v; OPS.redraw(); setTimeout(() => document.getElementById('bk-clean')?.scrollIntoView({block: 'start'}), 0); return; }
      if (act === 'fix') { if (canEdit()) await S.set('fix-' + slug(v), {load: v, done: true}); return; }
      if (act === 'unfix') { if (canEdit()) await S.set('fix-' + slug(v), null); return; }
      if (act === 'csv' || act === 'copyq') {
        const txt = act === 'csv' ? O.csv || '' : (block(O.auditTab, "Alignment with Chuck's NetSuite posting-lag logic").items.find(i => i.t === 'pre') || {}).text || '';
        const m = document.getElementById(act === 'csv' ? 'bk-csvmsg' : 'bk-qmsg'); const done = s => { if (m) m.textContent = s; };
        try { await navigator.clipboard.writeText(txt); done(act === 'csv' ? CLEAN.length + ' rows copied. Paste into Excel.' : 'Copied'); } catch (e) { done('Copy blocked here. Select the text instead.'); }
      }
    },
  });
})();
