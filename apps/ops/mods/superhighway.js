/* PRE Ops module: superhighway. Super Highway TO paperwork (apps/super-highway) inside the one surface:
   the paperwork state on every TO (slots, document check, NetSuite vs paperwork, push approval, site drafts), a paperwork
   summary on overview, run, site and person, a Paperwork filter for every list, ready-to-push queue items, and the rules
   and sources in settings. Push approvals and "request sent" marks are shared through OPS.store('superhighway').
   The rule code between the SH:copy markers is copied by script from the verified page (apps/super-highway/index.html);
   apps/ops/checks/superhighway.py fails the guard if a copied line drifts from that page. Nothing here sends email:
   drafts are shown with a Copy button. Nothing here counts as shipped or received: that is NetSuite's (IF/IR). */
(() => {
const OPS = window.OPS, esc = OPS.esc;
const D = OPS.feed('superhighway') || {};
const ST = OPS.store('superhighway');
const KEY = s => String(s).replace(/[^A-Za-z0-9]/g, '_');
// viewer settings, same defaults as the old page (delivered in the last 30 days, RoadTex lanes hidden)
let fWin = '30', fg = false, q = '';
try { const p = JSON.parse(localStorage.getItem('ops.sh') || '{}'); if (p.win === '7') fWin = '7'; fg = !!p.fg; } catch (e) {}
const savePrefs = () => { try { localStorage.setItem('ops.sh', JSON.stringify({win: fWin, fg})); } catch (e) {} };
// push approvals live in the shared store (push_<TO>); the copied page code reads them as PUSHES[to]
const PUSHES = new Proxy({}, {get: (_, k) => { if (typeof k !== 'string') return undefined; const r = ST.get('push_' + KEY(k));
  return r && r.v && r.v.status !== 'cancelled' ? {...r.v, by: r.by, at: r.at} : undefined; }});
/* SH:copy begin: verbatim from apps/super-highway/index.html (copied by script; checks/superhighway.py compares) */
const md = s => { if(!s) return ''; const p=String(s).slice(0,10).split('-'); return p.length===3? `${+p[1]}/${+p[2]}` : s; };
const SLOTS = ['Packing list','Receipt'];   // required; BOL is shown but not counted
const hay = t => (t._h ??= [t.to,t.origin,t.dest,t.origin+' to '+t.dest,t.delivered,...t.slots.flatMap(x=>[x.slot,x.loc,x.doc&&x.doc.name,x.doc&&x.doc.src,x.doc&&x.doc.date])].filter(Boolean).join(' ').toLowerCase());
const qOk = h => !q || q.toLowerCase().split(/\s+/).filter(Boolean).every(w => h.includes(w));
const sets = () => (D.docsets||[]).filter(t => (fg || t.scope) && qOk(hay(t)));
const inWin = x => !x.due || (Date.parse(D.asof)-Date.parse(x.due))/864e5 <= +fWin;
const slotsOf = t => t.slots.filter(x => x.required && inWin(x));
const bolOf = t => t.slots.find(x => x.slot==='BOL');
const where = d => d.wms ? 'WMS export' : d.folder ? 'TO folder' : d.drive ? 'Drive' : d.wise ? 'WISE' : d.evista ? 'e-Vista' : /mail\.google/.test(d.url||'') ? 'Email' : 'Report';
const ageBucket = x => x.have ? (x.lag==null ? 'nodate' : x.lag===0 ? 'same' : x.lag<=2 ? 'l12' : 'l3') : ((x.open??0)<1 ? 'm01' : x.open<=5 ? 'm25' : 'm5');
const AGE = {all:'Any timing', same:'On file, same day', l12:'On file, 1 to 2 bd late', l3:'On file, 3+ bd late', m01:'Not due yet (under 24 business hours)', m25:'Missing, 1 to 5 bd', m5:'Missing, over 5 bd'};
const portal = x => x.have && x.doc && (x.doc.wise || x.doc.evista) && !x.doc.drive;
const cls = x => !x.have ? ((x.open||0)<1 ? 'notdue' : 'missing')   // SLA: 24 business hours (team 12/18)
  : (portal(x)||x.lag==null) ? 'nodate' : x.lag<=1 ? 'ontime' : 'late';
const bd = v => v==null ? 'NA' : v===0 ? 'Same day' : v+' bd';
const codeOf = loc => (D.siteCodes||{})[loc] || loc.toUpperCase().replace(/[^A-Z]/g,'');
const siteOR = loc => ((D.outreach||{}).sites||{})[codeOf(loc)] || null;
const ALWAYS_CC = ['logistics@davidprotein.com'];
function draftUrl(loc){
  const M = allSlots().filter(x=>x.loc===loc && !x.have && cls(x)==='missing').sort((a,b)=>(b.open||0)-(a.open||0));
  if(!M.length) return null;
  const o = siteOR(loc) || {}; const c = {code:codeOf(loc), to:o.to||[], cc:(o.cc||[]).filter(x=>!ALWAYS_CC.includes(x))};
  const pl=M.filter(x=>x.slot==='Packing list').length, rc=M.length-pl;
  const what=[pl?`${pl} packing list${pl>1?'s':''}`:'', rc?`${rc} receipt sheet${rc>1?'s':''}`:''].filter(Boolean).join(' and ');
  const lines=M.map(x=>`${x.t.to}: ${x.slot==='Packing list'?'packing list or signed BOL, truck left your site':'signed receipt sheet, truck arrived at your site'} ${md(x.due)}`).join('\n');
  const body=`Hi team,\n\nWe are missing ${what} from your site:\n\n${lines}\n\nCould you send those over when you get a chance?\n\nThank you,`;
  const q=new URLSearchParams({view:'cm',fs:'1',to:c.to.join(','),cc:c.cc.concat(ALWAYS_CC).join(','),su:`DP DOCS | ACTION NEEDED | ${c.code} | ${M.length} document${M.length>1?'s':''}`,body});
  return 'https://mail.google.com/mail/?'+[...q].map(([k,v])=>k+'='+encodeURIComponent(v)).join('&');
}
function allSlots(){ return sets().flatMap(t => slotsOf(t).map(x => ({...x, t}))); }
const CKL = {PASS:'Checked', REVIEW:'Review', BAD:'Bad document'};
const R = t => t.recon || {ns:{if:[],ir:[]},lines:[],flags:[],need:{if:false,ir:false},done:false};
const PUSH = to => PUSHES[to] || null;
const isDone = t => R(t).done || (PUSH(t.to)||{}).status === 'pushed';
// Archive (team 12/18): one week after IF/IR (and any IA) are in NetSuite AND every document is on file, Shipping Invoice included.
// A closed TO alone is never archived. Shipping invoices are not collected yet, so nothing archives until they are.
const hasInvoice = t => (t.slots||[]).some(x => x.slot==='Shipping invoice' && x.have);
const archived = t => isDone(t) && t.slots.filter(x=>x.required).every(x=>x.have) && hasInvoice(t) && (Date.parse(D.asof)-Date.parse(R(t).doneAt||D.asof))/864e5 >= 7;
const closerLook = t => flagged(t) || R(t).lines.some(l => l.ship && l.recv && !l.tie);
const flagged = t => R(t).flags.some(f => f.v !== 'PASS');
const hasNum = v => /^[\d,.]+/.test(v||'');
// ready = something to create, the document that backs it was read and matches, and nothing on the TO is flagged
const ready = t => { const r=R(t); if(r.autoApprove) return true; if(isDone(t) || flagged(t) || !r.lines.length) return false;
  const ifOk = r.need.if && r.lines.every(l => hasNum(l.pl) || hasNum(l.bol) || hasNum(l.wms_out)), irOk = r.need.ir && r.lines.every(l => hasNum(l.rc) || hasNum(l.wms_in));
  return ifOk || irOk; };
const CKT = {PASS:'good', REVIEW:'watch', BAD:'bad'};
const recCell = (l, k, dr) => { const v = l[k], wv = l['wms_'+dr];
  if (hasNum(v) || !wv) return valCell(v);
  const w = (l.wsrc||{})[dr]||{};
  return `<span title="${esc(w.src||'')} ${esc(md(w.date))}${w.raw?' · '+esc(w.raw):''}${(w.lots||[]).length?' · lots '+esc(w.lots.join(', ')):''}">${valCell(wv)}</span><div class="mute" style="font-size:10px">WMS export</div>`; };
const valCell = v => !v ? '<span class="mute">·</span>' : /^(n\/c|not read)$/.test(v) ? `<span class="mute">${esc(v)}</span>` : v==='wrong doc' ? '<span class="v bad">wrong doc</span>' : esc(v);
function emailUrl(t, f){
  // Exception email in Sam's structure (Derek 12/9). Never names another site, never gives sending instructions.
  const slot = (f.slot||'').split('/')[0], s = t.slots.find(x=>x.slot===slot) || {}, o = siteOR(s.loc||'') || {};
  const wrong = /^Wrong load/.test(f.why), when = (s.event==='departed'||slot!=='Receipt') ? 'left' : 'arrived at';
  const docw = slot==='Receipt' ? 'receipt sheet' : 'packing list';
  const su = wrong ? `DP DOCS | ${codeOf(s.loc||'')} | ${t.to} ${docw}` : `Discrepancy on ${t.to} ${docw} (David Protein)`;
  const shipped = R(t).lines.map(l=>`${l.item}: ${l.pl||l.bol||l.if||l.to}`).join('\n');
  const body = wrong
    ? `Hi team,\n\nThe ${docw} we have for ${t.to} shows a different TO. Could you send the ${docw} for ${t.to}, truck ${when} your site ${md(s.due)}?\n\nThank you,`
    : `Hi team,\n\nI'm reconciling ${t.to} and the ${docw} doesn't line up with what shipped. Before we correct anything, I need to find out whether the product is different or whether it was keyed wrong.\n\nShipped:\n${shipped}\n\nOn the ${docw}: ${f.why}\n\nCould your team check the pallet tags and case labels and send photos? If the labels match what shipped, please correct the ${docw} and send the corrected copy on this email.\n\nThank you,`;
  const qs=new URLSearchParams({view:'cm',fs:'1',to:(o.to||[]).join(','),cc:(o.cc||[]).filter(x=>!ALWAYS_CC.includes(x)).concat(ALWAYS_CC).join(','),su,body});
  return 'https://mail.google.com/mail/?'+[...qs].map(([k,v])=>k+'='+encodeURIComponent(v)).join('&');
}
function siteRoll(S) {  /* wrapper (not copied): viewComplete() roll-up lines below are verbatim */
  const K = ['ontime','late','missing','nodate','notdue'];
  const roll = L => { const o={n:L.length}; K.forEach(k=>o[k]=L.filter(x=>cls(x)===k).length);
    o.have=o.ontime+o.late+o.nodate; o.timed=o.ontime+o.late+o.missing;
    const lg=L.filter(x=>cls(x)==='ontime'||cls(x)==='late').map(x=>x.lag); o.avg=lg.length?lg.reduce((a,b)=>a+b,0)/lg.length:null; return o; };
  const NOTSITE=/^(RM Palmer|\d+ .*Rd|Unknown|Envision|Nellson ANJ|Mount Franklin)/i; /* retired sites removed (team 12/18) */ const locs=[...new Set(S.map(x=>x.loc))].filter(l=>!NOTSITE.test(l));
  const R=locs.map(l=>({l,...roll(S.filter(x=>x.loc===l)),pl:roll(S.filter(x=>x.loc===l&&x.slot==='Packing list')),rc:roll(S.filter(x=>x.loc===l&&x.slot==='Receipt'))}))
    .sort((a,b)=>a.l.localeCompare(b.l));   // alphabetical (team 12/18)
  const A=roll(S.filter(x=>!NOTSITE.test(x.loc)));
  const pc=(a,b)=>b?Math.round(100*a/b):null;
  return {R, A, pc};
}
/* SH:copy end */
// ---------- end of copied code ----------
const ok = !!(D.docsets && D.docsets.length);
const BY = {}, UP = {}; for (const t of D.docsets || []) BY[t.to] = t; for (const u of D.upcoming || []) UP[u.to] = u;
const core = to => !!(OPS.D && OPS.D.tos[to]);
// the core applies filters only to TOs in today's NetSuite pull; board-only TOs (e.g. TO1207) get the owner/site rule
// (hidden when either is set, like the core) and this module's own Paperwork filter, so the tiles never count them wrongly
const domVal = id => { const e = typeof document !== 'undefined' && document.getElementById ? document.getElementById(id) : null; return e ? e.value : ''; };
const pf = () => domVal('f_paper');
const inS = t => core(t.to) ? OPS.inScope(t.to) : !domVal('fOwner') && !domVal('fSite') && (!pf() || ftest(t.to, pf()));
const safe = u => /^https:\/\//.test(u || '') ? u : '';
const A = (u, label, cls) => safe(u) ? `<a${cls ? ` class="${cls}"` : ''} href="${esc(u)}" target="_blank" rel="noopener">${esc(label)}</a>` : esc(label);
const toL = to => core(to) ? OPS.toLink(to) : OPS.link('shto-' + OPS.slug(to), to);
const fdd = v => v ? OPS.fd(String(v).slice(0, 10)) : '';
const asofNote = () => `Super Highway paperwork as of ${esc(fdd(D.asof))}${D.asof < OPS.asof ? ' (older than today\'s ' + esc(fdd(OPS.asof)) + ' build)' : ''}`;
const CODE_SITE = c => OPS.D && OPS.D.sites[c] ? c : null;
const siteL = loc => CODE_SITE(codeOf(loc)) ? OPS.siteLink(codeOf(loc)) : OPS.link('docsite-' + OPS.slug(loc), loc);
let CAN = false;
const refreshCan = () => OPS.canWrite().then(v => { if (v !== CAN) { CAN = v; OPS.redraw(); } }).catch(() => {});

// ---------- state words and chips ----------
const CLS = {ontime: ['On time', 'sh-kg'], late: ['Late', 'sh-kw'], missing: ['Missing', 'sh-kx'], notdue: ['Not due yet', 'sh-ks'], nodate: ['On file', 'sh-kg']};
function chip(x, noCheck) {
  if (!x) return '';
  const c = cls(x), [w, k] = CLS[c];
  const txt = c === 'late' ? `Late, ${x.lag} bd` : c === 'missing' ? `Missing, ${x.open} bd` : c === 'notdue' ? 'Due, under 24 bh' : c === 'nodate' && portal(x) ? 'On file (portal)' : w;
  const ck = x.have && x.doc && x.doc.check ? x.doc.check.v : '';
  const lab = `<span class="sh-c ${k}">${esc(txt)}</span>${ck && ck !== 'PASS' && !noCheck ? ` <span class="sh-ck ${esc(ck)}" title="${esc(x.doc.check.why || '')}">${esc(CKL[ck] || ck)}</span>` : ''}`;
  return x.have && x.doc && safe(x.doc.drive || x.doc.url) ? `<a class="sh-a" href="${esc(safe(x.doc.drive || x.doc.url))}" target="_blank" rel="noopener" title="${esc(x.doc.name || '')}">${lab}</a>` : lab;
}
const slotOf = (t, s) => s === 'BOL' ? bolOf(t) : slotsOf(t).find(x => x.slot === s);
// today's NetSuite (core pull) wins over the board's 12/18 NetSuite read: its IF/IR documents and status are added
const nsNow = to => { const x = (OPS.D && OPS.D.tos[to]) || {}, d = x.docs || [];
  return {if: d.filter(z => z.type === 'IF').map(z => z.id), ir: d.filter(z => z.type === 'IR').map(z => z.id), shipped: ['PR', 'RC', 'CL'].includes(x.s), received: ['RC', 'CL'].includes(x.s)}; };
const nsH = t => { const r0 = R(t).ns || {if: [], ir: []}, nw = nsNow(t.to), n = {...r0, if: [...new Set([...(r0.if || []), ...nw.if])], ir: [...new Set([...(r0.ir || []), ...nw.ir])]}, p = PUSH(t.to) || {};
  if (n.closed && !(n.if || []).length && !p.ifNo && !p.irNo) return '<span class="note">Closed in NetSuite</span>';
  const ifs = [...new Set([...(n.if || []), ...(p.ifNo ? [p.ifNo] : [])])], irs = [...new Set([...(n.ir || []), ...(p.irNo ? [p.irNo] : [])])];
  return `${ifs.length ? `<b class="sh-g">${esc(ifs.join(', '))}</b>` : '<b class="sh-x">No IF</b>'} · ${irs.length ? `<b class="sh-g">${esc(irs.join(', '))}</b>` : '<b class="sh-x">No IR</b>'}`; };
const who = r => r ? ` · ${esc(OPS.nameOf(r.by))}, ${esc(fdd(r.at))}` : '';
const nextH = t => { const p = PUSH(t.to), r = ST.get('push_' + KEY(t.to));
  if (p && p.status === 'pushed') return `<span class="sh-g">In NetSuite${p.note ? ': ' + esc(p.note) : ''}</span>`;
  if (p && p.status === 'approved') return `<span class="sh-w">Approved${who(r)}: not in NetSuite yet</span>`;
  if (p && p.status === 'held') return `<span class="sh-x">Held: ${esc(p.reason || '')}</span>`;
  const chase = slotsOf(t).some(x => cls(x) === 'missing') ? ', chase the documents' : '';
  if (!kindsOf(t).length && (nsNow(t.to).received || isDone(t))) return `<span class="note">NetSuite done${chase}</span>`;
  if (R(t).autoApprove && kindsOf(t).length) return '<span class="sh-g">Ties out: ready to approve</span>';
  if (isDone(t)) return `<span class="note">NetSuite done${chase}</span>`;
  if (ready(t) && kindsOf(t).length) return '<span class="sh-g">Ready to push</span>';
  if (flagged(t)) return '<span class="sh-x">Check flags</span>';
  return '<span class="note">Waiting on documents</span>'; };
const kindsOf = t => { const r = R(t), nw = nsNow(t.to);   // duplicate guard: never propose what NetSuite (board or today's pull) already has
  return [r.need.if && !(r.ns.if || []).length && !nw.if.length && !nw.shipped ? 'IF' : null, r.need.ir && !(r.ns.ir || []).length && !nw.ir.length && !nw.received ? 'IR' : null].filter(Boolean); };

// ---------- drafts (never sent: Copy, or open as a Gmail draft) ----------
const DR = {};
function fromUrl(u) { const p = new URLSearchParams(u.split('?')[1] || ''); return {to: p.get('to') || '', cc: p.get('cc') || '', su: p.get('su') || '', body: p.get('body') || ''}; }
function draftBox(id, d, url, label) {
  DR[id] = d;
  return `<details class="sh-dr"><summary>${esc(label)}</summary><div class="sh-drb">
   <div class="note">To: ${esc(d.to || 'no contact on file')}${d.cc ? '<br>Cc: ' + esc(d.cc) : ''}<br>Subject: <b>${esc(d.su)}</b></div>
   <pre class="sh-pre">${esc(d.body)}</pre>
   <div class="sh-row"><button class="btn" type="button" data-mod="superhighway" data-act="copy" data-v="${esc(id)}">Copy</button>${url && safe(url) ? `<a class="btn ghost" href="${esc(url)}" target="_blank" rel="noopener">Open as a Gmail draft</a>` : ''}<span class="note">Not sent. You send it.</span></div></div></details>`;
}
const missingAt = loc => allSlots().filter(x => x.loc === loc && !x.have && cls(x) === 'missing');
function followUp(loc) {
  // reply in the open site thread (outreach rule): only what is still missing plus new misses; never names another partner
  const o = siteOR(loc); if (!o || !o.open || !o.thread_id) return null;
  const M = missingAt(loc).sort((a, b) => (b.open || 0) - (a.open || 0)); if (!M.length) return null;
  const pl = M.filter(x => x.slot === 'Packing list').length, rc = M.length - pl;
  const what = [pl ? `${pl} packing list${pl > 1 ? 's' : ''}` : '', rc ? `${rc} receipt sheet${rc > 1 ? 's' : ''}` : ''].filter(Boolean).join(' and ');
  const lines = M.map(x => `${x.t.to}: ${x.slot === 'Packing list' ? 'packing list or signed BOL, truck left your site' : 'signed receipt sheet, truck arrived at your site'} ${md(x.due)}`).join('\n');
  const cc = (o.cc || []).filter(x => !ALWAYS_CC.includes(x)).concat(ALWAYS_CC);
  return {to: (o.to || []).join(', '), cc: cc.join(', '), su: `Re: DP DOCS | ACTION NEEDED | ${codeOf(loc)}`,
    body: `Hi team,\n\nFollowing up on this thread: we are still missing ${what} from your site:\n\n${lines}\n\nCould you send those over when you get a chance?\n\nThank you,`};
}
function requestH(loc) {
  const o = siteOR(loc), code = codeOf(loc), mark = ST.get('req_' + KEY(code));
  const marked = mark && mark.v ? `<span class="note">Marked sent${who(mark)}</span> <button class="lk" data-mod="superhighway" data-act="unmark" data-v="${esc(code)}">Undo</button>` : '';
  if (o && o.open && o.thread_id) {
    const f = Math.max((o.touches || 1) - 1, 0), fu = followUp(loc);
    return `<p>${A('https://mail.google.com/mail/#all/' + encodeURIComponent(o.thread_id), 'Open thread')} · first sent ${esc(fdd(o.first_sent))}${f ? `, ${f} follow-up${f > 1 ? 's' : ''}` : ''}, last ${esc(fdd(o.last_touch))}${(o.requested || []).length ? ` · ${o.requested.length} documents asked` : ''}</p>
     ${f >= 3 ? `<p class="note sh-x">${f} follow-ups sent: automatic follow-ups stop after three and Derek decides the next step.</p>` : '<p class="note">The paperwork follow-up task replies in this thread on weekdays; use the draft below only to chase by hand.</p>'}
     ${o.note ? `<p class="note">${esc(o.note)}</p>` : ''}
     ${fu ? draftBox('fu-' + code, fu, null, `Follow-up reply draft (${missingAt(loc).length} document${missingAt(loc).length === 1 ? '' : 's'})`) : ''}${marked}`;
  }
  const u = draftUrl(loc);
  if (!u) return `<p class="note">Nothing past due from ${esc(loc)}${o && o.thread_id && !o.open ? ' · last thread closed ' + esc(fdd(o.last_touch)) : ''}.</p>`;
  return `${o && o.to && o.to.length ? '' : '<p class="note sh-x">No contact on file for this site: the draft has no To address.</p>'}${draftBox('rq-' + code, fromUrl(u), u, `Request draft (${missingAt(loc).length} document${missingAt(loc).length === 1 ? '' : 's'} past due)`)}
   <div class="sh-row">${marked || `<button class="btn ghost" type="button" data-mod="superhighway" data-act="mark" data-v="${esc(code)}">I sent it</button>`}</div>`;
}

// ---------- one TO ----------
function docH(x) {
  const d = x.doc || {}, u = d.drive || d.url;
  return `<div class="sh-doc"><span class="tag">${esc(where(d))}</span> ${A(u, d.name || 'document')}${d.check ? ` <span class="sh-ck ${esc(d.check.v)}" title="${esc(d.check.why || '')}">${esc(CKL[d.check.v] || d.check.v)}</span>` : ''}
   <div class="note">${esc(d.src || '')}${d.date ? ' · filed ' + esc(fdd(d.date)) : ''}${x.lag == null ? '' : x.lag === 0 ? ' · same day as the truck moved' : ` · ${x.lag} bd after the truck moved`}${safe(d.folder) ? ' · ' + A(d.folder, 'TO folder') : ''}</div></div>`;
}
function missH(x) {
  return `<div class="note">${x.open == null ? 'No move date' : `${x.open} bd since the truck ${x.event === 'departed' ? 'left' : 'arrived'} ${esc(fdd(x.due))} (${esc(String(x.dueSrc || '').toLowerCase())})`}</div><div class="note">Expected from <b>${siteL(x.loc)}</b></div>`;
}
function slotCard(t, x) {
  const win = !x.required || inWin(x), c = cls(x);
  const st = !x.required && !x.have ? '<span class="sh-c sh-ks">None filed</span>' : chip(x, true);
  return `<div class="sh-slot ${x.required ? CLS[c][1] : ''}"><div class="sh-row" style="justify-content:space-between"><b>${esc(x.slot)}</b>${st}</div>
   <div class="note">${x.required ? 'Required' : 'Shown, not counted'}${x.loc ? ' · from ' + siteL(x.loc) : ''}${!win ? ` · outside the ${esc(fWin)}-day window` : ''}${x.have ? ' · ' + esc(AGE[ageBucket(x)] || '') : ''}</div>
   ${x.have ? docH(x) : x.required ? missH(x) : ''}</div>`;
}
function reconH(t) {
  const r = R(t), P = r.plan || {lines: [], holds: []}, p = PUSH(t.to), rec = ST.get('push_' + KEY(t.to));
  const qn = v => v == null || v === '' ? '<span class="note">·</span>' : typeof v === 'number' ? esc(v.toLocaleString('en-US', {maximumFractionDigits: 2})) : esc(v);
  const src = v => v ? `<div class="note" style="font-size:11px">${esc(/^WMS/.test(v) ? 'WMS report' : v)}</div>` : '';
  const dl = x => x.delta == null ? '<span class="note">·</span>' : x.delta === 0 ? '<b class="sh-g">0%</b>' : `<b class="${Math.abs(x.delta) <= 3 ? 'sh-w' : 'sh-x'}">${x.delta > 0 ? '+' : ''}${esc(x.delta)}%</b>`;
  const nw = nsNow(t.to), ifIn = (r.ns.if || []).length || nw.if.length || nw.shipped;
  const lock = !CAN || !ST.shared() || ifIn || (p && ['approved', 'pushed'].includes(p.status));
  const rows = (P.lines || []).map((x, i) => `<tr><td><b>${esc(x.item)}</b><div class="note" style="font-size:11px">${x.parent ? 'PM ' + esc(x.parent) : ''}${x.spec ? ' · Spec ' + esc(x.spec) + (x.specId ? ' (#' + esc(x.specId) + ')' : '') : ''}</div></td>
    <td class="n">${qn(x.to)}</td><td class="n">${qn(x.ship)}${src(x.shipSrc)}</td><td class="n">${qn(x.recv)}${src(x.recvSrc)}</td><td class="n">${dl(x)}</td>
    <td><input type="text" class="sh-pv" data-mod="superhighway" data-chg="edit" data-v="${esc(t.to)}|${i}" value="${esc(EDITS[t.to + '|' + i] ?? (p && p.lines && p.lines[i] ? p.lines[i].ifQty : x.ifQty == null ? '' : x.ifQty))}" aria-label="IF quantity for ${esc(x.item)}" ${lock ? 'disabled' : ''}>${ifIn ? '<div class="note" style="font-size:11px">IF in NetSuite</div>' : ''}</td>
    <td class="n">${qn(x.irQty)}</td><td>${esc(x.lot || '')}<div class="note" style="font-size:11px">${esc(x.lotRule || '')}</div></td>
    <td>${x.post ? '<b class="sh-g">Post</b>' : '<b class="sh-w">Hold</b>'}${(x.actions || []).map(a => `<div class="note">${esc(a)}</div>`).join('')}</td></tr>`).join('');
  const head = `<p class="note">IF date <b>${P.ifDate ? esc(fdd(P.ifDate)) : '<span class="sh-x">unknown</span>'}</b> ${esc(P.ifDateSrc || '')} · IR date <b>${P.irDate ? esc(fdd(P.irDate)) : '<span class="sh-x">unknown</span>'}</b> ${esc(P.irDateSrc || '')}${(r.ns.if || []).length ? ' · NetSuite IF <b>' + esc(r.ns.if.join(', ')) + '</b>' : ''}${(r.ns.ir || []).length ? ' · NetSuite IR <b>' + esc(r.ns.ir.join(', ')) + '</b>' : ''}${nw.if.length || nw.ir.length ? ' · today in NetSuite <b>' + esc([...nw.if, ...nw.ir].join(', ')) + '</b>' : ''}</p>${(P.holds || []).map(h => `<p class="note sh-x">${esc(h)}</p>`).join('')}`;
  const kinds = kindsOf(t);
  const btns = !ST.shared() ? '<span class="note">Approving a push needs the page opened in Claude (shared approvals).</span>'
    : !CAN ? '<span class="note">Only editors of this page can approve a push.</span>'
    : p && p.status === 'approved' ? `<span class="sh-w">Approved${who(rec)}: ${esc((p.kinds || []).join(' + '))}. Not in NetSuite yet.</span> <button class="btn ghost" type="button" data-mod="superhighway" data-act="cancel" data-v="${esc(t.to)}">Cancel approval</button>`
    : p && p.status === 'pushed' ? `<span class="sh-g">In NetSuite: ${esc([p.ifNo, p.irNo].filter(Boolean).join(' · ') || 'posted')}${who(rec)}</span>`
    : p && p.status === 'held' ? `<span class="sh-x">Held: ${esc(p.reason || '')}</span>`
    : kinds.length ? `<button class="btn" type="button" data-mod="superhighway" data-act="approve" data-v="${esc(t.to)}">Approve for NetSuite: create ${esc(kinds.join(' + '))}</button>${(r.ns.if || []).length ? ` <span class="note">IF already in NetSuite (${esc(r.ns.if.join(', '))}): not posted again</span>` : ''}`
    : `<span class="note">Already in NetSuite${(r.ns.if || []).length || (r.ns.ir || []).length || nw.if.length || nw.ir.length ? ': ' + esc([...new Set([...(r.ns.if || []), ...(r.ns.ir || []), ...nw.if, ...nw.ir])].join(', ')) : ''}. Nothing to post; differences go to an IA at the receiver.</span>`;
  const cancelled = rec && rec.v && rec.v.status === 'cancelled' ? `<p class="note">Last approval cancelled${who(rec)}.</p>` : '';
  return `<h4 class="sh-h4">NetSuite vs paperwork${r.autoApprove && !p && kindsOf(t).length ? ' · <span class="sh-g">ties out on every line</span>' : ''}</h4>${head}
   <div class="scroll"><table class="sh-recon"><thead><tr><th>Item</th><th class="n">NS TO</th><th class="n">Shipper</th><th class="n">Receiver</th><th class="n">Δ</th><th>IF qty</th><th class="n">IR qty</th><th>Lot</th><th>Next step</th></tr></thead><tbody>${rows || '<tr><td colspan="9" class="note">No NetSuite lines in this build.</td></tr>'}</tbody></table></div>
   ${(r.lines || []).length ? `<details class="sh-dr"><summary>What each document says, per line</summary><div class="scroll sh-lines"><table class="sh-recon"><thead><tr><th>Item</th><th class="n">NS TO</th><th class="n">NS IF</th><th class="n">NS IR</th><th class="n">Shipping record</th><th class="n">BOL</th><th class="n">Receiving record</th><th>Ties out</th></tr></thead><tbody>${r.lines.map(l => `<tr><td><b>${esc(l.item)}</b>${l.uom ? `<div class="note" style="font-size:11px">${esc(l.uom)}</div>` : ''}</td><td class="n">${valCell(l.to)}</td><td class="n">${valCell(l.if)}</td><td class="n">${valCell(l.ir)}</td><td class="n">${recCell(l, 'pl', 'out')}</td><td class="n">${valCell(l.bol)}</td><td class="n">${recCell(l, 'rc', 'in')}</td><td>${l.tie ? '<b class="sh-g">Yes</b>' : l.ship && l.recv ? '<b class="sh-x">No</b>' : '<span class="note">·</span>'}</td></tr>`).join('')}</tbody></table></div><p class="note">As read by the document check: "n/c" not compared, "wrong doc" names another TO; a grey "WMS export" value comes from the UNIS nightly or Summit history export when the paperwork could not be read.</p></details>` : ''}
   <div class="sh-row" style="margin-top:8px">${btns}</div>${cancelled}
   <p class="note">Approving saves the quantities for the Super Highway NetSuite push run (Sam's IF/IR rules, live duplicate guard). Nothing counts as shipped or received until NetSuite shows the IF / IR.</p>`;
}
function flagsH(t) {
  const fl = R(t).flags || [];
  if (!fl.length) return '<p class="note">No document read yet.</p>';
  return fl.map((f, i) => `<div class="sh-flag"><span class="sh-ck ${esc(f.v)}">${esc(f.v === 'PASS' ? 'Passed' : CKL[f.v] || f.v)}</span> ${esc(f.slot)} · ${A(f.drive, f.doc || 'document')} · <span class="note">${esc(f.why)}</span>
    ${f.v !== 'PASS' && f.kind !== 'wms' ? draftBox('ex-' + KEY(t.to) + '-' + i, fromUrl(emailUrl(t, f)), emailUrl(t, f), 'Correction email to the site (draft)') : ''}</div>`).join('');
}
function notTracked(to) {
  // same reasons as IMD v2 shTruck(): booked or in transit = not due yet; otherwise outside the window or a lane not tracked
  const u = UP[to], x = OPS.D.tos[to] || {};
  if (u) return `<p>${u.scope ? '' : '<b>Lane not tracked by the Super Highway yet.</b> '}Booked or in transit${u.load ? ' (load ' + esc(u.load) + (u.status ? ', ' + esc(u.status) : '') + ')' : ''}: paperwork and IF/IR are not due until the truck moves. Waiting on <b>${u.inTransit ? 'delivery' : u.schedPU ? 'pickup' : 'booking details'}</b>${u.schedPU ? ' · pickup ' + esc(fdd(u.schedPU)) : ''}${u.schedDL ? ' · delivery ' + esc(fdd(u.schedDL)) : ''}. Owed then: ${esc((u.need || []).join(' and ').toLowerCase())}.</p>`;
  if (['PF', 'A'].includes(x.s)) return '<p class="note">Not shipped yet: the Super Highway starts the clock when the truck moves.</p>';
  return `<p class="note">Not on the Super Highway board: it tracks TOs that moved in the last ${esc(D.windowDays || 30)} days on its lanes (RealCold, ColdTrack, Core X, First Logistics and Hershey outbound are not tracked).</p>`;
}
function imdLinks(to) {
  const p = (OPS.D.tos[to] || {}).paper; if (!p) return '';
  const L = {f: 'TO folder', rec: 'Receipt', bol: 'BOL', pod: 'POD', pl: 'Packing list'};
  const ls = Object.entries(p).map(([k, v]) => { const u = typeof v === 'string' ? v : v && v.u; return safe(u) ? A(u, L[k] || k) : ''; }).filter(Boolean);
  return ls.length ? `<p class="note">Also linked on the IMD board (paperwork as of ${esc(fdd((OPS.D.sources || {}).Paperwork))}): ${ls.join(' · ')}</p>` : '';
}
function toSection(to) {
  const t = BY[to];
  if (!t) return notTracked(to) + imdLinks(to);
  const S2 = slotsOf(t), have = S2.filter(x => x.have).length, dr = (D.drafts || {})[t.to];
  const locs = [...new Set(t.slots.filter(x => x.required && !x.have && cls(x) === 'missing').map(x => x.loc))];
  return `<p class="lede" style="margin-bottom:10px">${esc(t.origin)} → ${esc(t.dest)}${t.delivered ? ' · delivered ' + esc(fdd(t.delivered)) : ''} · <b>${S2.length ? `${have} of ${S2.length} required documents on file` : 'nothing due in this window'}</b> · NetSuite ${nsH(t)} · ${nextH(t)}${t.scope ? '' : ' · <span class="note">RoadTex lane (hidden on the board unless switched on)</span>'}</p>
   <div class="sh-slots">${t.slots.map(x => slotCard(t, x)).join('')}</div>
   ${dr ? `<p class="note">Gmail draft already prepared for this TO (${esc(dr.to || '')})${dr.note ? ': ' + esc(dr.note) : ''} · ${A(dr.url, 'Open the draft')}</p>` : ''}
   ${locs.map(l => `<h4 class="sh-h4">Request from ${siteL(l)}</h4>${requestH(l)}`).join('')}
   <h4 class="sh-h4">Document check</h4>${flagsH(t)}
   ${reconH(t)}${imdLinks(to)}<p class="note">${asofNote()}; NetSuite documents from today's pull are added.</p>`;
}

// ---------- rollups ----------
function tableH(ts) {
  return `<div class="scroll"><table class="stack"><thead><tr><th>TO</th><th>Lane</th><th>Delivered</th><th>Packing list</th><th>Receipt</th><th>BOL</th><th>NetSuite</th><th>Next step</th></tr></thead><tbody>${ts.map(t => {
    const pl = slotOf(t, 'Packing list'), rc = slotOf(t, 'Receipt'), b = bolOf(t);
    return `<tr><td>${toL(t.to)}</td><td>${esc(t.origin)} → ${esc(t.dest)}</td><td>${esc(fdd(t.delivered))}</td><td>${pl ? chip(pl) : '<span class="note">not tracked</span>'}</td><td>${rc ? chip(rc) : '<span class="note">not due</span>'}</td><td>${b && b.have ? chip(b) : '<span class="note">none</span>'}</td><td>${nsH(t)}</td><td>${nextH(t)}</td></tr>`; }).join('')}</tbody></table></div>`;
}
const needs = t => slotsOf(t).some(x => !x.have && cls(x) === 'missing') || flagged(t) || (ready(t) && !PUSH(t.to) && kindsOf(t).length > 0);
function summary(ts, what) {
  const S2 = ts.flatMap(t => slotsOf(t).map(x => ({...x, t}))), have = S2.filter(x => x.have).length, miss = S2.filter(x => cls(x) === 'missing');
  const fl = ts.filter(flagged).length, rd = ts.filter(t => ready(t) && !PUSH(t.to) && kindsOf(t).length).length;
  const act = ts.filter(needs).sort((a, b) => Math.max(0, ...slotsOf(b).map(x => x.have ? 0 : x.open || 0)) - Math.max(0, ...slotsOf(a).map(x => x.have ? 0 : x.open || 0)));
  const rest = ts.length - act.length;
  return `<div class="kpis"><div class="kpi"><b>${S2.length ? Math.round(100 * have / S2.length) + '%' : 'NA'}</b><span>${have} of ${S2.length} documents on file</span></div>
   <div class="kpi ${miss.length ? 'bad' : ''}"><b>${miss.length}</b><span>missing, past due${miss.length ? ` (oldest ${Math.max(...miss.map(x => x.open || 0))} bd)` : ''}</span></div>
   <div class="kpi"><b>${fl}</b><span>TOs with a flagged document</span></div><div class="kpi good"><b>${rd}</b><span>ready to push to NetSuite</span></div></div>
   ${act.length ? `<p class="note">Needs action (${act.length}):</p>${tableH(act)}` : `<p class="note">Nothing on ${esc(what)} needs paperwork action.</p>`}
   ${rest ? `<details class="sh-dr"><summary>${rest} more TO${rest > 1 ? 's' : ''} with paperwork on file or not due yet</summary>${tableH(ts.filter(t => !needs(t)))}</details>` : ''}`;
}
// the old board's tiles with a location picked: TOs owing a document from these locations, and those with all of them on file
function siteSets(locs) { const T = sets().filter(t => slotsOf(t).some(x => locs.includes(x.loc))); return {T, Td: T.filter(t => slotsOf(t).filter(x => locs.includes(x.loc)).every(x => x.have))}; }
function siteBlock(locs, title) {
  const S2 = allSlots().filter(x => locs.includes(x.loc));
  const {R: rows} = siteRoll(S2), r = rows[0];
  const M = S2.filter(x => !x.have);
  const g = {}; M.forEach(x => (g[x.t.to] = g[x.t.to] || {t: x.t, xs: []}).xs.push(x));
  const G = Object.values(g).sort((a, b) => Math.max(...b.xs.map(x => x.open || 0)) - Math.max(...a.xs.map(x => x.open || 0)));
  const avg = v => v == null ? 'NA' : Math.round(v * 24) + 'h';
  const {T, Td} = siteSets(locs), pd = S2.filter(x => cls(x) === 'missing');
  const kp = r ? `<div class="kpis"><div class="kpi ${r.missing ? 'bad' : ''}"><b>${r.missing}</b><span>missing, past due${pd.length ? ` (oldest ${Math.max(...pd.map(x => x.open || 0))} bd)` : ''}</span></div><div class="kpi"><b>${r.n ? Math.round(100 * r.have / r.n) + '%' : 'NA'}</b><span>complete (${r.have}/${r.n})</span></div>
    <div class="kpi"><b>${r.timed ? Math.round(100 * r.ontime / r.timed) + '%' : 'NA'}</b><span>on time (${r.ontime}/${r.timed})</span></div><div class="kpi"><b>${avg(r.avg)}</b><span>avg time to receive (SLA 24 bh)</span></div><div class="kpi"><b>${T.length ? Math.round(100 * Td.length / T.length) + '%' : 'NA'}</b><span>complete TO sets (${Td.length}/${T.length})</span></div></div>
    <p class="note">Packing lists ${r.pl.have}/${r.pl.n} · receipt sheets ${r.rc.have}/${r.rc.n} · last ${esc(fWin)} days</p>` : `<p class="note">No paperwork due from ${esc(title)} in the last ${esc(fWin)} days${locs.some(l => new RegExp(D.consts.notSite, 'i').test(l)) ? ' (site not scored: ' + esc(D.consts.notSiteNote || 'retired') + ')' : ''}.</p>`;
  return `${kp}${locs.map(l => requestH(l)).join('')}
   ${G.length ? `<div class="scroll"><table class="stack"><thead><tr><th>TO</th><th>Lane</th><th>Missing</th><th class="n">Bd since truck moved</th><th>Moved</th><th>On file for this TO</th><th>Gmail draft</th></tr></thead><tbody>${G.map(({t, xs}) => {
     const o = Math.max(...xs.map(x => x.open || 0)), x = xs[0];
     const others = slotsOf(t).filter(s => s.have).map(s => A(s.doc.drive || s.doc.url, s.slot)).join(' · ') || '<span class="note">None</span>';
     const dr = (D.drafts || {})[t.to];
     return `<tr><td>${toL(t.to)}</td><td>${esc(t.origin)} → ${esc(t.dest)}</td><td><span class="sh-c ${o > 5 ? 'sh-kx' : o > 1 ? 'sh-kw' : 'sh-ks'}">${esc(xs.map(x => x.slot).join(' + '))}</span></td><td class="n">${x.open == null ? 'NA' : o}</td><td>${esc(fdd(x.due))} <span class="note">${esc(x.dueSrc || '')}</span></td><td>${others}</td><td>${dr && safe(dr.url) ? A(dr.url, 'Gmail draft') : '<span class="note">None drafted</span>'}</td></tr>`; }).join('')}</tbody></table></div>` : ''}
   <p class="note">${asofNote()}.</p>`;
}
const locsAll = () => [...new Set((D.docsets || []).flatMap(t => t.slots.map(x => x.loc)))];
const locsOfCode = c => [...new Set((D.docsets || []).flatMap(t => t.slots.map(x => x.loc)))].filter(l => codeOf(l) === c);

// ---------- overview: tiles and completeness by site ----------
function tiles() {
  const S2 = allSlots().filter(x => inS(x.t)), have = S2.filter(x => x.have);
  const T = sets().filter(t => inS(t) && slotsOf(t).length), done = T.filter(t => slotsOf(t).every(x => x.have));
  const on = S2.filter(x => cls(x) === 'ontime').length, timed = S2.filter(x => ['ontime', 'late', 'missing'].includes(cls(x))).length, pd = S2.filter(x => cls(x) === 'missing');
  return {n: S2.length, have: have.length, on, timed, pd: pd.length, oldest: pd.length ? Math.max(...pd.map(x => x.open || 0)) : 0, T: T.length, done: done.length};
}
function siteRows() { const {R: rows, A: all} = siteRoll(allSlots().filter(x => inS(x.t))); return {rows, all}; }
function overviewH() {
  const k = tiles(), {rows, all} = siteRows(), pc = (a, b) => b ? Math.round(100 * a / b) + '%' : 'NA';
  const tone = (v, g, o) => v == null ? '' : v >= g ? 'sh-g' : v >= o ? 'sh-w' : 'sh-x';
  const pcc = (a, b, g, o) => { const v = b ? Math.round(100 * a / b) : null; return v == null ? '<span class="note">·</span>' : `<b class="${tone(v, g, o)}">${v}%</b>`; };
  const avg = v => v == null ? '<span class="note">·</span>' : `<b class="${v * 24 <= 24 ? 'sh-g' : v * 24 <= 48 ? 'sh-w' : 'sh-x'}">${Math.round(v * 24)}h</b>`;
  const split = r => !r.n ? '<span class="note">·</span>' : `${r.have}/${r.n}${r.missing ? ` <b class="sh-x">−${r.missing}</b>` : ''}`;
  const tie = sets().filter(t => inS(t) && R(t).autoApprove && !PUSH(t.to) && kindsOf(t).length);
  const siteR = l => CODE_SITE(codeOf(l)) ? 'site-' + OPS.slug(codeOf(l)) : 'docsite-' + OPS.slug(l);
  const req = l => { const o = siteOR(l); if (o && o.open && o.thread_id) return `${A('https://mail.google.com/mail/#all/' + encodeURIComponent(o.thread_id), 'Thread')} <span class="note">${esc(fdd(o.first_sent))}${o.touches > 1 ? ' · ' + (o.touches - 1) + ' f/u' : ''}</span>`;
    return draftUrl(l) ? `${OPS.link(siteR(l), 'Draft request')}${o && o.to && o.to.length ? '' : ' <span class="note">no contact</span>'}` : '<span class="note">·</span>'; };
  return `<div class="sh-row" style="margin-bottom:10px"><select data-mod="superhighway" data-chg="win" aria-label="Paperwork window"><option value="30"${fWin === '30' ? ' selected' : ''}>Delivered in the last 30 days</option><option value="7"${fWin === '7' ? ' selected' : ''}>Last 7 days</option></select>
   <label class="note"><input type="checkbox" data-mod="superhighway" data-chg="fg"${fg ? ' checked' : ''}> Show RoadTex lanes</label><span class="note">${asofNote()}</span></div>
   <div class="kpis"><div class="kpi"><b>${pc(k.have, k.n)}</b><span>complete: ${k.have} of ${k.n} documents on file</span></div>
   <div class="kpi"><b>${pc(k.on, k.timed)}</b><span>on time: ${k.on} of ${k.timed} within 24 business hours</span></div>
   <div class="kpi ${k.pd ? 'bad' : ''}"><b>${k.pd}</b><span>missing, past due${k.pd ? ` (oldest ${k.oldest} bd)` : ''}</span></div>
   <div class="kpi"><b>${pc(k.done, k.T)}</b><span>complete TO sets: ${k.done} of ${k.T}</span></div></div>
   ${tie.length ? `<div class="sh-row" style="margin-bottom:10px">${ST.shared() && CAN ? `<button class="btn" type="button" data-mod="superhighway" data-act="bulk" data-v="${esc(tie.map(t => t.to).join(','))}">Approve all ${tie.length} that tie out</button>` : `<span class="note">${tie.length} TOs tie out on every line and can be approved${ST.shared() ? ' by an editor' : ' once the page is opened in Claude'}.</span>`}</div>` : ''}
   <div class="scroll"><table class="stack"><thead><tr><th>Site</th><th class="n">Missing</th><th class="n">Avg time to receive</th><th class="n">Complete</th><th class="n">On time</th><th class="n">Packing lists</th><th class="n">Receipt sheets</th><th>Request</th></tr></thead><tbody>
   <tr><td><b>All sites</b></td><td class="n">${all.missing}</td><td class="n">${avg(all.avg)}</td><td class="n">${pcc(all.have, all.n, 90, 60)} <span class="note">${all.have}/${all.n}</span></td><td class="n">${pcc(all.ontime, all.timed, 80, 50)} <span class="note">${all.ontime}/${all.timed}</span></td><td></td><td></td><td></td></tr>
   ${rows.map(r => `<tr><td>${siteL(r.l)}</td><td class="n">${r.missing ? `<b class="sh-x">${r.missing}</b>` : '<span class="note">0</span>'}</td><td class="n">${avg(r.avg)}</td><td class="n">${pcc(r.have, r.n, 90, 60)}</td><td class="n">${pcc(r.ontime, r.timed, 80, 50)}</td><td class="n">${split(r.pl)}</td><td class="n">${split(r.rc)}</td><td>${r.missing ? req(r.l) : '<span class="note">·</span>'}</td></tr>`).join('')}</tbody></table></div>
   ${docsByTo()}
   <p class="note">Every delivered TO owes a packing list (origin) and a receipt sheet (destination); BOL shown, not counted. Average time to receive is business hours from the truck moving to the document arriving (SLA 24). Pick a site for its missing documents and request draft; use the Paperwork filter to narrow every list. ${OPS.link('settings', 'Rules and sources')}</p>`;
}

// ---------- overview: Documents by TO (the old board's operating view) and the booked / in transit list ----------
const byDue = (a, b) => Math.max(...slotsOf(b).map(x => Date.parse(x.due) || 0)) - Math.max(...slotsOf(a).map(x => Date.parse(x.due) || 0));
const FLBL = () => Object.fromEntries(FILT);
function listFor(v) {   // the TOs the overview lists: the Paperwork filter's TOs, else open (not archived), like the old board
  return sets().filter(t => slotsOf(t).length && inS(t) && (v ? ftest(t.to, v) : !archived(t))).sort(byDue);
}
function pendingFor() {
  return (D.upcoming || []).filter(u => (fg || u.scope) && (core(u.to) ? OPS.inScope(u.to) : !domVal('fOwner') && !domVal('fSite') && (!pf() || pf() === 'pending')));
}
function pendingH(U) {
  return `<div class="scroll"><table class="stack"><thead><tr><th>TO</th><th>Lane</th><th>Owlery</th><th>Pickup</th><th>Delivery</th><th>Waiting on</th></tr></thead><tbody>${U.map(u => `<tr><td>${toL(u.to)}</td><td>${esc(u.origin || '')} → ${esc(u.dest || '')}</td><td>${esc(u.status || '')}${u.load ? ' · ' + esc(u.load) : ''}</td><td>${esc(fdd(u.schedPU))}</td><td>${u.schedDL ? esc(fdd(u.schedDL)) : '<span class="note">·</span>'}</td><td>${u.inTransit ? 'Delivery' : u.schedPU ? 'Pickup' : '<b class="sh-w">Booking details</b>'}</td></tr>`).join('')}</tbody></table></div>`;
}
function docsByTo() {
  const v = pf(), U = pendingFor();
  if (v === 'pending') return `<h4 class="sh-h4">Booked or in transit (${U.length})</h4><p class="note">Paperwork and IF/IR are not due until the truck moves.</p>${pendingH(U)}`;
  const T = listFor(v), cap = T.slice(0, 500);
  const hidden = v ? 0 : sets().filter(t => slotsOf(t).length && inS(t) && archived(t)).length;
  const pend = U.length ? `<details class="sh-dr"><summary>${U.length} more TO${U.length > 1 ? 's' : ''} booked or in transit: paperwork not due until the truck moves</summary>${pendingH(U)}</details>` : '';
  if (v) return `<h4 class="sh-h4">Documents by TO: ${esc(FLBL()[v] || v)} (${T.length})</h4>${T.length ? tableH(cap) : '<p class="note">No TO matches this Paperwork filter.</p>'}${T.length > 500 ? '<p class="note">First 500 shown.</p>' : ''}`;
  const act = T.filter(needs).sort((a, b) => Math.max(0, ...slotsOf(b).map(x => x.have ? 0 : x.open || 0)) - Math.max(0, ...slotsOf(a).map(x => x.have ? 0 : x.open || 0))), rest = T.filter(t => !needs(t));
  return `<h4 class="sh-h4">Documents by TO (${T.length} open${hidden ? ', ' + hidden + ' archived' : ''})</h4>
   ${act.length ? `<p class="note">Needs action first (${act.length}): missing past due, a flagged document, or ready to push. Pick a TO for its documents, the check and the NetSuite upload.</p>${tableH(act)}` : '<p class="note">Nothing needs paperwork action.</p>'}
   ${rest.length ? `<details class="sh-dr"><summary>${rest.length} more TO${rest.length > 1 ? 's' : ''} with paperwork on file or not due yet, newest first</summary>${tableH(rest.slice(0, 500))}</details>` : ''}${pend}`;
}

// ---------- settings: rules and sources ----------
function settingsH() {
  const c = D.consts || {}, o = (D.outreach || {}).sites || {};
  const src = D.src || {};
  return `<p class="note">${asofNote()} · NetSuite on the board ${esc(D.nsAsof || '')} · outreach state ${esc(fdd(D.outreachAsof))} · data from ${esc(D.from || '')}</p>
   ${(D.rules || []).map(g => `<h4 class="sh-h4">${esc(g.title)}</h4><ul class="sh-ul">${g.items.map(i => `<li>${i.h ? '<b>' + esc(i.h) + ':</b> ' : ''}${esc(i.t.replace('{owlery}', (src.owlery || {}).label || ''))}</li>`).join('')}</ul>`).join('')}
   <h4 class="sh-h4">Rules in the code</h4><div class="card"><dl>
    <dt>Required documents</dt><dd>${esc((c.slots || []).join(', '))} (${esc(c.slotsNote || '')})</dd>
    <dt>Past due</dt><dd>${esc(c.sla || '')}: not on file 1+ business day after the truck moved</dd>
    <dt>Timing buckets</dt><dd>${esc(Object.entries(AGE).filter(([k]) => k !== 'all').map(([, v]) => v).join(' · '))}</dd>
    <dt>Document check</dt><dd>${esc(Object.values(CKL).join(' / '))} · pass within ${esc(Math.round(100 * ((D.docCheck || {}).thresholds || {}).pass))}%, bad over ${esc(Math.round(100 * ((D.docCheck || {}).thresholds || {}).bad))}% · ${esc(Object.entries((D.docCheck || {}).summary || {}).map(([k, v]) => k + ' ' + v).join(', '))} as of ${esc(fdd((D.docCheck || {}).asof))}</dd>
    <dt>Always cc</dt><dd>${esc((c.alwaysCc || []).join(', '))}</dd>
    <dt>Sites not scored</dt><dd><code class="sh-code">${esc(c.notSite || '')}</code> (${esc(c.notSiteNote || '')})</dd>
    <dt>Ready to push</dt><dd>${esc(c.readyRule || '')}</dd>
    <dt>Archive</dt><dd>${esc(c.archive || '')}</dd>
    <dt>Site request</dt><dd>${esc(c.draftRule || '')}</dd>
    <dt>Correction email</dt><dd>${esc(c.exceptionRule || '')}</dd>
    <dt>Follow-ups</dt><dd>${esc((D.outreach || {}).rules || '')}</dd></dl></div>
   <h4 class="sh-h4">Sources</h4><div class="scroll"><table class="stack sh-wrap"><thead><tr><th>Source</th><th>What was read</th></tr></thead><tbody>${Object.entries(src).filter(([k]) => k !== 'asof').map(([k, v]) => `<tr><td>${esc(k)}</td><td>${esc(v && (v.label || v.why) || 'not identified')}${v && v.rows ? ' · ' + esc(v.rows) + ' rows' : ''}</td></tr>`).join('')}</tbody></table></div>
   <p>${Object.entries(D.folders || {}).map(([k, u]) => A(u, k)).join(' · ')}${D.docLog ? ' · ' + A(D.docLog, 'Document log') : ''}</p>
   <h4 class="sh-h4">Site contacts and request threads</h4><div class="scroll"><table class="stack sh-wrap"><thead><tr><th>Site</th><th>To</th><th>Cc</th><th>Thread</th><th class="n">Asked</th></tr></thead><tbody>${Object.entries(o).map(([k, s]) => `<tr><td>${CODE_SITE(k) ? OPS.siteLink(k) : (l => l ? OPS.link('docsite-' + OPS.slug(l), l) : esc(k))(Object.keys(D.siteCodes || {}).find(l => D.siteCodes[l] === k && locsAll().includes(l)))}</td><td>${esc((s.to || []).join(', ') || 'no contact')}</td><td>${esc((s.cc || []).filter(x => !ALWAYS_CC.includes(x)).concat(ALWAYS_CC).join(', '))}</td><td>${s.thread_id ? `${s.open ? 'open' : 'closed'} · ${esc(fdd(s.first_sent))}${s.touches > 1 ? ', ' + (s.touches - 1) + ' f/u' : ''}` : '<span class="note">none</span>'}</td><td class="n">${(s.requested || []).length}</td></tr>`).join('')}</tbody></table></div>
   <p class="note">Your view: <select data-mod="superhighway" data-chg="win" aria-label="Paperwork window"><option value="30"${fWin === '30' ? ' selected' : ''}>last 30 days</option><option value="7"${fWin === '7' ? ' selected' : ''}>last 7 days</option></select> <label><input type="checkbox" data-mod="superhighway" data-chg="fg"${fg ? ' checked' : ''}> show RoadTex lanes</label>. ${ST.shared() ? 'Approvals and sent marks are shared with everyone who opens this page.' : 'Approvals and sent marks are saved in this browser only until the page is opened in Claude.'}</p>`;
}

// ---------- the Paperwork filter (applies to the queue and every list) ----------
const FILT = [['missing', 'Missing, past due'], ['mpl', 'Packing list missing'], ['mrc', 'Receipt missing'], ['m25', 'Missing, 1 to 5 bd'], ['m5', 'Missing, over 5 bd'], ['m01', 'Due, under 24 business hours'], ['incomplete', 'Documents missing (any)'],
  ['flagged', 'Needs a closer look'], ['ready', 'Ready to push to NetSuite'], ['approved', 'Push approved, not posted'], ['pending', 'Booked or in transit (not due)'], ['complete', 'Complete set'],
  ['same', 'On file, same day'], ['l12', 'On file, 1 to 2 bd late'], ['l3', 'On file, 3+ bd late'], ['archived', 'Archived']];
function ftest(to, v) {
  if (v === 'pending') return !!UP[to] && (fg || UP[to].scope);   // old board's pending view: booked or in transit
  const t = BY[to]; if (!t || !(fg || t.scope)) return false;
  const S2 = slotsOf(t);
  if (v === 'missing') return S2.some(x => cls(x) === 'missing');
  if (v === 'mpl' || v === 'mrc') return S2.some(x => x.slot === (v === 'mpl' ? 'Packing list' : 'Receipt') && cls(x) === 'missing');
  if (v === 'incomplete') return !S2.every(x => x.have);
  if (v === 'complete') return S2.length > 0 && S2.every(x => x.have);
  if (v === 'flagged') return closerLook(t);
  if (v === 'ready') return ready(t) && !PUSH(t.to) && kindsOf(t).length > 0;
  if (v === 'approved') return (PUSH(t.to) || {}).status === 'approved';
  if (v === 'archived') return archived(t);
  return S2.some(x => ageBucket(x) === v);
}

// ---------- search: every word must appear on the TO's paperwork (old board's search) ----------
function searchHook() {
  const box = document.getElementById('search'); if (!box) return;
  let tm; box.addEventListener('input', () => { clearTimeout(tm); tm = setTimeout(() => {
    const v = box.value.trim(), m = document.getElementById('main'); if (!v || !m || !/Search/.test((m.querySelector('.crumb') || {}).textContent || '')) return;
    q = v; const hits = sets().filter(t => !core(t.to) || OPS.inScope(t.to)); q = '';
    const docHits = hits.filter(t => !t.to.toLowerCase().includes(v.toLowerCase())).slice(0, 40);
    if (!docHits.length) return;
    const s = document.createElement('section'); s.dataset.from = 'superhighway';
    s.innerHTML = `<h3>Paperwork matches (${docHits.length}${docHits.length === 40 ? '+' : ''})</h3><p class="note">TOs whose documents, sources or sites match every word. ${asofNote()}.</p>${tableH(docHits)}`;
    m.appendChild(s);
  }, 260); });
}

// ---------- actions ----------
const EDITS = {};
async function approve(to) {
  const t = BY[to]; if (!t || !CAN || !ST.shared()) return;
  const cur = PUSH(to); if (cur && (cur.status === 'approved' || cur.status === 'pushed')) return;   // duplicate guard (Derek 12/18)
  const kinds = kindsOf(t); if (!kinds.length) return;
  const P = R(t).plan || {lines: []};
  const lines = P.lines.map((l, i) => ({item: l.item, parent: l.parent || null, specId: l.specId || null, lot: l.lot || null, post: !!l.post,
    ifQty: String(EDITS[to + '|' + i] ?? (l.ifQty ?? '')), irQty: l.irQty == null ? null : String(EDITS[to + '|' + i] ?? l.irQty), actions: l.actions || []}));
  await ST.set('push_' + KEY(to), {to, kinds, lines, ifDate: P.ifDate || null, irDate: P.irDate || null, memoIF: P.memoIF || null, memoIR: P.memoIR || null,
    holds: P.holds || [], tieout: !!R(t).tieout, status: 'approved', nsIF: R(t).ns.if || [], nsIR: R(t).ns.ir || [], src: 'pre-ops'});
}
function copy(text, el) {
  const done = () => { el.textContent = 'Copied'; setTimeout(() => { el.textContent = 'Copy'; }, 1500); };
  if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, () => fallback());
  else fallback();
  function fallback() { const ta = document.createElement('textarea'); ta.value = text; document.body.appendChild(ta); ta.select(); try { document.execCommand('copy'); done(); } catch (e) {} ta.remove(); }
}

const CSS = `.sh-slots{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));gap:10px;margin:0 0 14px}
.sh-slot{border:1px solid var(--rule);border-top:5px solid var(--rule);border-radius:10px;padding:10px 12px}.sh-slot.sh-kg{border-top-color:var(--good)}.sh-slot.sh-kw{border-top-color:var(--watch)}.sh-slot.sh-kx{border-top-color:var(--bad)}.sh-slot.sh-ks{border-top-color:var(--sky)}
.sh-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.sh-doc{margin-top:6px;overflow-wrap:anywhere}
.sh-c{display:inline-block;font-size:12px;font-weight:600;border-radius:4px;padding:1px 7px;white-space:nowrap}.sh-c.sh-kg{background:color-mix(in srgb,var(--good) 16%,transparent);color:var(--good)}.sh-c.sh-kw{background:color-mix(in srgb,var(--watch) 18%,transparent);color:var(--watch)}.sh-c.sh-kx{background:color-mix(in srgb,var(--bad) 14%,transparent);color:var(--bad)}.sh-c.sh-ks{background:var(--tint);color:var(--royal)}
a.sh-a{text-decoration:none}.sh-g{color:var(--good)}.sh-w{color:var(--watch)}.sh-x{color:var(--bad)}
.sh-ck{display:inline-block;font-size:11px;font-weight:700;border-radius:3px;padding:0 5px;border:1px solid currentColor;cursor:help}.sh-ck.PASS{color:var(--good)}.sh-ck.REVIEW{color:var(--watch)}.sh-ck.BAD{color:var(--bad)}
.sh-h4{font-size:15px;margin:16px 0 6px}.sh-flag{margin:4px 0 8px;overflow-wrap:anywhere}
.sh-dr{margin:6px 0 10px}.sh-dr summary{cursor:pointer;color:var(--royal);font-weight:600;min-height:32px;padding:4px 0}.sh-drb{border:1px solid var(--rule);border-radius:8px;padding:10px;margin-top:4px}
.sh-pre{white-space:pre-wrap;overflow-wrap:anywhere;font:13px/1.5 Inter,system-ui,sans-serif;background:var(--panel);border-radius:6px;padding:8px 10px;margin:8px 0}
.sh-recon{min-width:760px}.sh-pv{width:96px;min-height:36px!important;font-size:14px!important}.sh-code{overflow-wrap:anywhere;word-break:break-all}.sh-wrap td{overflow-wrap:anywhere}.sh-ul{margin:0 0 10px;padding-left:20px;font-size:14px}.sh-ul li{margin:3px 0}.sh-lines .mute{color:var(--mute)}.sh-lines .v.bad{color:var(--bad);font-weight:600}`;

OPS.register({
  name: 'superhighway',
  init() {
    const s = document.createElement('style'); s.textContent = CSS; document.head.appendChild(s);
    if (!ok) return;
    OPS.addFilter({id: 'paper', label: 'Paperwork', options: FILT, test: ftest});
    const extra = (D.docsets || []).filter(t => !core(t.to)).map(t => t.to);
    OPS.addObject('shto', {label: 'Transfer order (paperwork only)', keys: () => extra,
      render: to => `<h2>${esc(to)}</h2><p class="lede">On the Super Highway board but not in today's NetSuite pull, so only its paperwork is shown.</p>${toSection(to)}`});
    const locs = [...new Set((D.docsets || []).flatMap(t => t.slots.map(x => x.loc)))].filter(l => !CODE_SITE(codeOf(l))).sort();
    OPS.addObject('docsite', {label: 'Paperwork site', keys: () => locs,
      render: l => `<h2>${esc(l)}</h2><p class="lede">Paperwork owed by ${esc(l)}: packing lists when trucks leave, receipt sheets when they arrive.</p>${siteBlock([l], l)}`});
    ST.on(() => refreshCan()); refreshCan(); searchHook();
  },
  sections: {
    overview: () => ok ? {title: 'Paperwork (Super Highway)', order: 30, html: overviewH()} : {title: 'Paperwork (Super Highway)', order: 30, html: `<p class="note">${esc(D.missing || 'Super Highway paperwork not pulled yet')}.</p>`},
    to: to => ({title: 'Paperwork', order: 5, id: 'sh-paper', html: ok ? toSection(to) : `<p class="note">${esc(D.missing || 'Super Highway paperwork not pulled yet')}.</p>`}),
    run: id => { if (!ok) return null; const r = OPS.D.runs.find(z => z.id === id); const ts = (r ? r.tos : []).filter(t => BY[t] && OPS.inScope(t) && (fg || BY[t].scope)).map(t => BY[t]);
      const nb = (r ? r.tos : []).filter(t => UP[t]).length;
      return {title: 'Paperwork', order: 20, html: ts.length ? summary(ts, 'this run') + (nb ? `<p class="note">${nb} more TO${nb > 1 ? 's are' : ' is'} booked or in transit: paperwork not due until the truck moves.</p>` : '') : `<p class="note">No TO on this run has moved in the last ${esc(fWin)} days${nb ? `; ${nb} booked or in transit` : ''}. ${asofNote()}.</p>`}; },
    site: code => { if (!ok) return null; const locs = locsOfCode(code); return locs.length ? {title: 'Paperwork owed by this site', order: 20, html: siteBlock(locs, OPS.SITE[code] || code)} : null; },
    person: p => { if (!ok) return null; const ts = sets().filter(t => core(t.to) && OPS.D.tos[t.to].owner === p && OPS.inScope(t.to));
      return ts.length ? {title: 'Paperwork on their TOs', order: 20, html: summary(ts, 'their TOs')} : null; },
    settings: () => ok ? {title: 'Super Highway paperwork: rules and sources', order: 30, html: settingsH()} : null,
  },
  after(kind, arg, main) {
    if (kind !== 'to') return;
    // the core card's simple paperwork links now point at the full section below
    for (const dt of main.querySelectorAll('.card dt')) if (dt.textContent === 'Paperwork' && dt.nextElementSibling) {
      const t = BY[arg]; const S2 = t ? slotsOf(t) : [];
      dt.nextElementSibling.innerHTML = t ? `${S2.filter(x => x.have).length} of ${S2.length} on file · ${S2.some(x => cls(x) === 'missing') ? '<b class="sh-x">missing past due</b> · ' : ''}<button class="lk" data-mod="superhighway" data-act="jump">see Paperwork</button>` : '<button class="lk" data-mod="superhighway" data-act="jump">see Paperwork</button>';
    }
  },
  queue() {
    if (!ok) return [];
    // ready to push (depends on shared approvals): the old board's "Ready to push" / "Ties out" state, one item per TO
    return sets().filter(t => core(t.to) && ready(t) && !PUSH(t.to) && kindsOf(t).length).map(t => ({sev: R(t).autoApprove ? 57 : 54, kind: 'to', obj: t.to, group: 'paperwork',
      title: `${t.to}: paperwork ${R(t).autoApprove ? 'ties out' : 'is in'}, approve the ${kindsOf(t).join(' + ')}`, why: `${t.origin} → ${t.dest}${t.delivered ? ', delivered ' + fdd(t.delivered) : ''} · paperwork as of ${fdd(D.asof)}`,
      act: 'Check the quantities on the TO and approve the push'}));
  },
  on(act, el, e) {
    const k = el.dataset.v;
    if (act === 'copy') { const d = DR[k]; if (d) copy(`To: ${d.to}\n${d.cc ? 'Cc: ' + d.cc + '\n' : ''}Subject: ${d.su}\n\n${d.body}`, el); }
    else if (act === 'approve') approve(k);
    else if (act === 'bulk') (async () => { for (const to of k.split(',')) await approve(to); })();
    else if (act === 'cancel') { const r = ST.get('push_' + KEY(k)); if (r && r.v && r.v.status === 'approved' && CAN) ST.set('push_' + KEY(k), {...r.v, status: 'cancelled'}); }
    else if (act === 'mark') ST.set('req_' + KEY(k), {sent: true, docs: allSlots().filter(x => codeOf(x.loc) === k && !x.have && cls(x) === 'missing').map(x => x.t.to + ' ' + x.slot)});
    else if (act === 'unmark') ST.set('req_' + KEY(k), null);
    else if (act === 'jump') { const s = document.getElementById('sh-paper'); if (s) s.scrollIntoView({block: 'start'}); }
    else if (act === 'edit') EDITS[k] = el.value;
    else if (act === 'win') { fWin = el.value === '7' ? '7' : '30'; savePrefs(); OPS.redraw(); }
    else if (act === 'fg') { fg = !!el.checked; savePrefs(); OPS.redraw(); }
  },
  _calc: {tiles, siteRows, cls, ageBucket, slotsOf, draftUrl, allSlots, BY, ftest, kindsOf, listFor, pendingFor, siteSets, ready, archived, closerLook, sets},
});
})();
