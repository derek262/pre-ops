/**
 * NetSuite Super Highway - Freight Inbox Document Collector
 * ----------------------------------------------------------
 * Runs inside the freight@ mailbox (Apps Script project owned by that account).
 * Finds BOLs, packing lists, receipts and PODs from partner emails, files each PDF
 * to Drive, and writes one row per (document, TO) to the "Super Highway - Freight Docs Index"
 * sheet. The Super Highway build reads that sheet as a document source.
 *
 * v3 (12/7): subject "DP DOCS | <SITE>", one email for many TOs, PDFs named by TO; multi-file emails read by OCR
 *     (Drive advanced service) instead of trusting attachment order.
 * v2 (12/4): DP DOCS subject standard, BMC body lists ("BO###### // TO####", "Inbound PO : TO####"), BMC DELIVERY/DELVIERY
 *     subjects, Tandem multi-TO subjects mapped by the PO in the file name. Action layer: SuperHighwayActions.gs.
 * Read-only on Gmail except one label ("SuperHighway/Filed"). Never sends email.
 *
 * SETUP (once, signed in as the freight inbox account):
 *   1. script.google.com > New project > paste this file > Save.
 *   2. Run setup()  -> approve the Gmail / Drive / Sheets permissions.
 *      It creates the Drive folder + index sheet, shares both with SHARE_WITH, and
 *      installs the triggers (every 15 min new mail, nightly "wanted" sweep).
 *   3. Run backfill() a few times (each run does ~5 min) until the log says "Backfill complete".
 *   4. Copy the folder + sheet links from the log (View > Logs) to Derek.
 *   5. Optional, once: run discovery() until the log says "Discovery complete". The "Discovery" tab
 *      lists every way paperwork reaches this inbox (sender, subject pattern, attachment type, portal links)
 *      and how much of it the collector misses. Add the top missed patterns to PARTNERS / KINDS.
 */

// ---------------- CONFIG ----------------
const CFG = {
  SHARE_WITH: ['derek@davidprotein.com'],         // get edit access to the folder + index sheet
  ROOT_FOLDER_NAME: 'Super Highway - Freight Inbox Docs',
  INDEX_NAME: 'Super Highway - Freight Docs Index',
  LABEL: 'SuperHighway/Filed',
  BACKFILL_DAYS: 120,
  INCREMENTAL_DAYS: 3,
  MAX_RUN_MS: 5 * 60 * 1000,                       // stay under the 6 min Apps Script limit
  // sender domain -> location name used on the dashboard
  PARTNERS: {
    'assemblers.com': 'ASMB',
    'bolkemiller.com': 'BMC',
    'unisco.com': 'UNIS',
    'summitcold.com': 'Summit',
    'tandemfoods.com': 'Tandem',
    'nellsonllc.com': 'Nellson',
    'idahomilk.us': 'Idaho Milk',
    'owlery.ai': 'Owlery',
    'realcold.com': 'RealCold',
    'secure-wms.com': 'RealCold',          // Extensiv WMS emails ("TO5151, TO5151")
    'coldtrack.com': 'ColdTrack',
    'corexcrown.com': 'Core X',
    'murphywarehouse.com': 'Murphy',
    'barchemyllc.com': 'Barchemy',
    'hersheyicecream.com': 'Hershey',
    'arwlgc.com': 'Long Grove',            // replies on Long Grove dropoffs
    'dswdist.com': 'DSW',
    'envisioncold.com': 'Envision',
    'denaliingredients.com': 'Denali',
    'bridgetownnaturalfoods.com': 'Bridgetown',
    'trucoursefoods.com': 'TruCourse',
  },
  // carriers / brokers: their attachments on an Owlery thread are signed BOLs (pickup) or PODs (dropoff)
  CARRIERS: ['arrivelogistics.com', 'tql.com', 'arcb.com', 'rxo.com', 'rwbtrucking.com', 'genevatrans.com', 'genevalg.com',
             'echo.com', 'jbhunt.com', 'odfl.com', 'roserocket.com'],
  SKIP_SUBJECT: /^(recall|undeliverable|automatic reply|out of office)\b|e-vista scheduled query|quote request|tender|appointment (proposed|confirmed|cancelled|scheduled|dock)|loads preview|eod snapshot/i,
  SKIP_DOMAINS: ['davidprotein.com', 'medicibrands.com', 'roadtex.com'],   // internal + carrier invoices
  KEYWORDS: '(BOL OR "bill of lading" OR "packing list" OR "packing slip" OR "pick ticket" OR receipt OR received OR receiving OR POD OR "proof of delivery" OR "delivery receipt" OR TO OR "transfer order")',
};

// kind rules: first match wins, checked against filename, then subject, then body
const KINDS = [
  ['Skip', /\b(invoice|statement|remit|coa|certificate of analysis|spec sheet|msds|sds)\b/i, /commercial invoice/i],
  ['Commercial invoice', /commercial invoice|ci1|bsf189/i],
  ['POD', /\bpod\b|proof of delivery|delivery receipt|signed bol/i],
  ['Receipt', /\brec(eipt)?\s*#|\brec\d+|receiving report|\breceipt\b|\bde\w*(ry|ries) to\b|inbound po\s*:/i],   // BMC: DELIVERY / DELIVERIES / DELOVERIES / DELVIERY TO BMC, "Inbound PO : TO####"
  ['BOL', /\bbol\b|bill of lading|\bb\/l\b|straight bill|shipping documents/i],
  ['Packing list', /packing\s*(list|slip)|pick\s*ticket|shipping manifest|ship order/i],   // ASMB sends its packing list as "Ship Order #######.pdf"
];
const LEG = { 'BOL / Packing list': 'out', 'Owlery BOL (unsigned)': 'plan', 'Owlery packing list (unsigned)': 'plan', 'Receipt': 'in', 'POD': 'in', 'BOL': 'out', 'Packing list': 'out', 'Commercial invoice': 'out' };
// Owlery's own "Details and documents" emails carry the BOL / packing list Owlery GENERATES before the truck moves.
// They are filed as 'Owlery BOL (unsigned)' / 'Owlery packing list (unsigned)': useful to have, never proof it shipped.
const SITE_CODES = ['ASMB', 'BMC', 'SUMMIT', 'UNIS', 'TANDEM', 'BARCHEMY', 'LONGGROVE', 'NELLSON-ONT', 'NELLSON-ANJ', 'DSW', 'ENVISION', 'BRIDGETOWN', 'SANY', 'IDAHOMILK', 'MTB'];
const OWLERY_THREAD = /details and documents for (pickup|dropoff)/i;
const TO_RE = /\bTO[#:\-]?\s?(\d{4,8})\b/g;
// Loads Owlery names without a TO number: "PO # 148114", "TH PO #482709", "LT4951-1", "TO-LT4816", "TOGN - LT4708",
// and load names like "TL-HS-1124-UNIS-01". Saved in the ref column; the dashboard maps them to the Owlery order.
const REF_RES = [/\bTO[A-Z]{0,3}\s*-\s*LT\d{4}(?:-\d+)?\b/gi, /\b(?:TH\s*)?PO\s*#?\s*\d{5,7}\b/gi, /\bLT\d{4}(?:-\d+)?\b/g, /\b(?:TL|LTL|REUP)-[A-Z0-9]+(?:-[A-Z0-9]+)+/g];   // uppercase TO only, so 'ship to 60431' is not read as a TO

// ---------------- ENTRY POINTS ----------------
function setup() {
  const st = state_();
  ensureIndex_(st);
  GmailApp.getUserLabelByName(CFG.LABEL) || GmailApp.createLabel(CFG.LABEL);
  ScriptApp.getProjectTriggers().forEach(t => ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger('incremental').timeBased().everyMinutes(15).create();
  ScriptApp.newTrigger('wanted').timeBased().atHour(22).everyDays(1).create();
  ScriptApp.newTrigger('backfill').timeBased().everyHours(1).create();   // stops itself once complete
  Logger.log('Folder: ' + DriveApp.getFolderById(st.folderId).getUrl());
  Logger.log('Index sheet: ' + SpreadsheetApp.openById(st.sheetId).getUrl());
  Logger.log('Wanted list: drop wanted.csv (one TO per line) in the folder; the nightly sweep searches all mail for those TOs.');
}

/** New mail, last few days. Runs every 15 minutes. */
function incremental() {
  run_(`has:attachment newer_than:${CFG.INCREMENTAL_DAYS}d ${partnerOrKeyword_()}`, 'incremental');
}

/** One-time history pass, resumable. */
function backfill() {
  const p = PropertiesService.getScriptProperties();
  if (p.getProperty('backfillDone') === '1') {
    ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'backfill').forEach(t => ScriptApp.deleteTrigger(t));
    Logger.log('Backfill complete');
    return;
  }
  const done = run_(`has:attachment newer_than:${CFG.BACKFILL_DAYS}d ${partnerOrKeyword_()}`, 'backfill', +(p.getProperty('backfillStart') || 0));
  if (done.complete) { p.setProperty('backfillDone', '1'); Logger.log('Backfill complete'); }
  else p.setProperty('backfillStart', String(done.next));
}

/** Searches all mail for TOs the dashboard still shows as missing paperwork (wanted.csv in the folder). */
function wanted() {
  const st = state_();
  const it = DriveApp.getFolderById(st.folderId).getFilesByName('wanted.csv');
  if (!it.hasNext()) { Logger.log('No wanted.csv'); return; }
  const tos = it.next().getBlob().getDataAsString().split(/[\r\n,]+/).map(s => s.trim()).filter(s => s.length > 3);   // TO numbers and Owlery load names (PO # 148114, LT4951-1)
  for (let i = 0; i < tos.length; i += 15) {
    const q = `has:attachment newer_than:${CFG.BACKFILL_DAYS}d (${tos.slice(i, i + 15).map(t => `"${t.replace(/"/g, '')}"`).join(' OR ')})`;
    const r = run_(q, 'wanted');
    if (r.timeout) break;
  }
}

// ---------------- CORE ----------------
function run_(query, mode, start) {
  const t0 = Date.now(), st = state_(), sh = ensureIndex_(st);
  const seen = new Set();
  if (sh.getLastRow() > 1) sh.getRange(2, 1, sh.getLastRow() - 1, 15).getValues().forEach(r => { seen.add(r[0]); seen.add(`${r[2]}|${r[9]}|${r[14]}`); });
  const label = GmailApp.getUserLabelByName(CFG.LABEL) || GmailApp.createLabel(CFG.LABEL);
  let pos = start || 0, filed = 0;
  while (true) {
    const threads = GmailApp.search(query, pos, 50);
    if (!threads.length) return { complete: true, next: pos, filed };
    for (const th of threads) {
      let touched = false;
      for (const m of th.getMessages()) {
        const from = (m.getFrom().match(/<([^>]+)>/) || [, m.getFrom()])[1].toLowerCase();
        const dom = from.split('@')[1] || '';
        if (CFG.SKIP_DOMAINS.some(d => dom.endsWith(d))) continue;
        const subj = m.getSubject() || '', body = (m.getPlainBody() || '').slice(0, 6000);
        if (CFG.SKIP_SUBJECT.test(subj.replace(/^((re|fw|fwd):\s*)+/i, ''))) continue;
        const partner = Object.keys(CFG.PARTNERS).find(d => dom.endsWith(d));
        const atts = m.getAttachments({ includeInlineImages: false });
        const docIdx = atts.map((a, i) => (docType_(a.getContentType() || '', a.getName() || '', a.getSize()) || dom.endsWith('secure-wms.com')) ? i : -1).filter(i => i >= 0);
        atts.forEach((a, i) => {
          const ct = a.getContentType() || '', nm = a.getName() || `attachment${i}`;
          if (docIdx.indexOf(i) < 0) return;
          const key = `${m.getId()}:${i}`;
          if (seen.has(key)) return;
          const d = decide_(dom, subj, nm, body, docIdx.indexOf(i), docIdx.length);
          if (!d) { seen.add(key); return; }
          if (d.match === 'needs-ocr' || d.match === 'multi') {          // read the scan and keep the one listed TO it shows
            const hit = bestTO_(ocrTOs_(a.copyBlob()), d.tos);
            if (hit) { d.tos = [hit]; d.match = 'ocr'; } else d.match = 'multi';
          }
          const { kind, tos } = d;
          if (!tos.length && !d.ref && !partner && !d.carrier) return;   // nothing ties it to a TO, a load or a partner
          const dupKey = `${tos[0] || ''}|${nm}|${a.getSize()}`;          // same file re-sent on a Re: / Fw:
          if (seen.has(dupKey)) { seen.add(key); return; }
          seen.add(dupKey);
          const loc = d.loc || (partner ? CFG.PARTNERS[partner] : dom);
          const day = Utilities.formatDate(m.getDate(), 'America/Chicago', 'yyyy-MM-dd');
          const file = DriveApp.getFolderById(st.folderId).createFile(a.copyBlob());
          const place = placeFile_(st.folderId, file, d, kind, loc, day, nm);
          const gm = `https://mail.google.com/mail/#all/${m.getId()}`;
          const rows = (tos.length ? tos : ['']).map(to => [key, new Date(), to, kind || 'Unknown', LEG[kind] || '', loc, from, subj, day, nm, file.getUrl(), gm, m.getId(), tos.join(' '), a.getSize(), mode, d.ref || '', d.match || '', place]);
          sh.getRange(sh.getLastRow() + 1, 1, rows.length, rows[0].length).setValues(rows);
          seen.add(key); filed++; touched = true;
        });
        if (Date.now() - t0 > CFG.MAX_RUN_MS) { if (touched) th.addLabel(label); Logger.log(`${mode}: filed ${filed}, paused`); return { complete: false, timeout: true, next: pos, filed }; }
      }
      if (touched) th.addLabel(label);
    }
    pos += threads.length;
  }
}

function classify_(name, subj, body) {
  for (const src of [name, subj, body.slice(0, 1500)]) {
    for (const [k, re, unless] of KINDS) {
      if (k === 'Skip' && src !== name && src !== subj) continue;   // only skip on filename / subject wording
      if (re.test(src) && !(unless && unless.test(src))) return k;
    }
  }
  return null;
}
/**
 * Decides what one attachment is. Returns null to skip it, else {kind, tos, loc, carrier, ref}.
 * Order: skip noise > Owlery-generated docs > partner-specific rules > signed replies on Owlery threads > keyword rules.
 */
/**
 * Which TO a file belongs to (match column): 'name' = TO in the file name; 'ref' = the file name carries its own
 * PO / LT number (it does NOT inherit the subject's TOs); 'subject' = the only TO in the subject;
 * 'position' = the subject lists N TOs and the email carries exactly N files, matched in order
 * (BMC "DELIVERIES TO BMC TO3471, TO3470, ..." sends one receipt per TO in subject order, checked by OCR);
 * 'multi' = several TOs and the file count does not line up: filed, but the dashboard does not count it;
 * 'body' = the only TO found in the email body.
 */
function decide_(dom, subj, name, body, pos, nFiles) {
  const s0 = subj.replace(/^((re|fw|fwd):\s*)+/i, '');
  const isReply = /^(re|fw|fwd):/i.test(subj);
  const carrier = CFG.CARRIERS.some(c => dom.endsWith(c));
  const nameTOs = uniq_(matchAll_(name)), nameRefs = uniq_(refs_(name)), subjTOs = uniq_(matchAll_(s0));
  let tos = [], match = '', refs = [];
  if (nameTOs.length) { tos = nameTOs; match = 'name'; }
  else if (nameRefs.length) { refs = nameRefs; match = 'ref'; }
  else if (subjTOs.length === 1) { tos = subjTOs; match = 'subject'; }
  else if (subjTOs.length > 1 && nFiles > 1) { tos = subjTOs; match = 'needs-ocr'; }   // order is not reliable (BMC TO8057/TO8058 came reversed): OCR decides
  else if (subjTOs.length > 1) { tos = subjTOs; match = 'multi'; }
  else {
    refs = uniq_(refs_(s0));
    if (refs.length) match = 'ref';
    else { const b = uniq_(matchAll_((body || '').slice(0, 3000))); if (b.length === 1) { tos = b; match = 'body'; } else if (b.length) { tos = b.slice(0, 6); match = 'multi'; } }
  }
  if (!tos.length && !refs.length) { refs = uniq_(refs_((body || '').slice(0, 2000))).slice(0, 6); if (refs.length) match = 'ref'; }
  const out = (kind, extra) => Object.assign({ kind, tos, carrier, match, ref: refs.join(' ') }, extra || {});
  const facility = (s0.replace(/^\[[^\]]*\]\s*/, '').split(' - ').slice(1).join(' - ') || '').trim() || undefined;   // "...dropoff TO8076, TL-... - UNIS - Chicago" -> "UNIS - Chicago"

  // 1) Our own standard wins. Subject "DP DOCS | BMC" (anything after is ignored); ONE email can carry any number of TOs;
  //    each PDF is named with its TO number ("TO3364.pdf", or "TO3364 TO3365.pdf" when one scan covers two trucks).
  //    The document type comes from the site's role on that TO (shipper = packing list, receiver = receipt), read from wanted_detail.csv.
  //    A reply on our "DP DOCS | ACTION NEEDED | BMC | ..." request counts the same way.
  const dp = /^DP\s*DOCS\b/i.test(s0);
  if (dp && (isReply || !/action needed|second request|escalation/i.test(s0))) {
    const site = (s0.toUpperCase().split('|').map(x => x.trim()).find(x => SITE_CODES.indexOf(x) >= 0)) || '';
    let t = nameTOs.length ? nameTOs : (nFiles === 1 && uniq_(matchAll_(s0 + ' ' + (body || '').slice(0, 2000))).length === 1 ? uniq_(matchAll_(s0 + ' ' + (body || '').slice(0, 2000))) : []);
    const m = nameTOs.length ? 'dp-name' : t.length ? 'dp-single' : 'needs-ocr';
    if (!t.length) t = uniq_(matchAll_(s0 + ' ' + (body || '').slice(0, 3000)));      // candidates for OCR
    const role = t.length ? roleOf_(t[0], site) : '';
    const k = role === 'PACKING LIST' ? 'BOL / Packing list' : role === 'RECEIPT' ? 'Receipt' : (classify_(name, '', '') || 'Document');
    return { kind: k, tos: t, carrier, match: m, ref: '', loc: site || undefined };
  }
  // 2) Body lists one document per line, in file order: BMC "DAVID OUTBOUND BOL 11/18" ("BO115516 // TO3373") and
  //    "DELIVERIES TO BMC | Various PO's" ("Inbound PO : TO3367"). N lines + N files -> matched by position.
  if (!nameTOs.length && subjTOs.length <= 1) {
    const b4 = (body || '').slice(0, 4000);
    const lines = (b4.match(/\/\/\s*\S+|inbound po\s*:\s*\S+/gi) || []).map(x => (x.match(/TO\d{4,8}/i) || [''])[0].toUpperCase());
    const listed = lines.filter(Boolean);
    if (listed.length > 1 || (listed.length === 1 && !subjTOs.length)) {
      const k0 = /outbound/i.test(s0) ? 'BOL / Packing list' : 'Receipt';
      const loc0 = CFG.PARTNERS[Object.keys(CFG.PARTNERS).find(d => dom.endsWith(d))];
      // Attachment order does NOT follow the body order (checked by OCR 12/7: BMC 11/16 and 11/19 emails were out of order),
      // so the file is read (OCR) and matched to whichever listed TO it shows. See run_ / ocrTOs_.
      return { kind: k0, tos: listed, carrier, match: 'needs-ocr', ref: '', loc: loc0 };
    }
  }
  // 3) Tandem multi-TO subject "TO3469-2026-00-56417,TO8195-2026-00-55953": the file name carries the Tandem PO -> its TO
  if (dom.endsWith('tandemfoods.com') && subjTOs.length > 1 && !nameTOs.length) {
    const pairs = {}; let pm; const PRE = /(TO\d{4,8})\s*-?\s*(?:PO#?\s*)?(\d{4}-\d{2}-\d{5})/gi;
    while ((pm = PRE.exec(s0))) pairs[pm[2]] = pm[1].toUpperCase();
    const hit = Object.keys(pairs).find(po => name.indexOf(po) >= 0);
    if (hit) return { kind: 'Receipt', tos: [pairs[hit]], carrier, match: 'tandem-po', ref: '', loc: 'Tandem' };
  }
  // 4) BMC receipt subjects with no other keyword ("DELIVERY TO BMC TO8097") are receipts
  if (dom.endsWith('bolkemiller.com') && /\bde\w*(ry|ries) to bmc\b/i.test(s0)) {
    const k1 = classify_(name, '', '');
    if (k1 !== 'Skip') return { kind: 'Receipt', tos, carrier, match, ref: refs.join(' '), loc: 'BMC' };
  }
  // Owlery-generated paperwork (not signed)
  if (dom.endsWith('owlery.ai') && OWLERY_THREAD.test(s0)) {
    if (/^bol\b/i.test(name)) return out('Owlery BOL (unsigned)', { loc: facility });
    if (/^packing list/i.test(name)) return out('Owlery packing list (unsigned)', { loc: facility });
    return out('Owlery document', { loc: facility });
  }
  // Summit e-Vista "Attached Image": scanned order documents named OR-<order>_001.pdf, no TO in the email
  if (dom.endsWith('summitcold.com') && /^attached image/i.test(s0)) {
    const ref = (name.match(/\b(OR|IR|RC)-?\d+/i) || [''])[0];
    return out(/^OR/i.test(ref) ? 'BOL' : 'Receipt', { ref: ref || refs.join(' '), loc: 'Summit' });   // OR = outbound order (assumed); match to TO via the e-Vista history report
  }
  // Tandem: the PDFs named "TO#### PO# ..." are their receiving paperwork
  if (dom.endsWith('tandemfoods.com') && tos.length && !classify_(name, subj, '')) return out('Receipt', { loc: 'Tandem' });
  // A facility or carrier replying on an Owlery "Details and documents" thread with a file = the signed copy
  if (isReply && OWLERY_THREAD.test(s0) && !dom.endsWith('owlery.ai')) {
    if (/^bol - /i.test(name)) return out('Owlery BOL (unsigned)', { loc: facility });              // Owlery's file forwarded back
    if (/^packing list - /i.test(name)) return out('Owlery packing list (unsigned)', { loc: facility });
    const k = classify_(name, '', '');
    if (k === 'Skip') return null;
    const leg = /for dropoff/i.test(s0) ? 'POD' : 'BOL';
    return out(k || leg, { signed: true, loc: facility });
  }
  // RealCold's Extensiv WMS ("TO5151, TO5151"): shipment confirmations, kept separate until a sample is checked
  if (dom.endsWith('secure-wms.com')) return out('WMS confirmation', { loc: 'RealCold' });
  const k = classify_(name, subj, body);
  if (k === 'Skip') return null;
  // Assemblers' outbound BOL email ("Linus Technology BOL 8158866xx PO TO####") is also its packing list
  if (k === 'BOL' && dom.endsWith('assemblers.com')) return out('BOL / Packing list', { loc: 'ASMB' });
  return out(k);
}

function matchAll_(s) { const out = []; let m; TO_RE.lastIndex = 0; while ((m = TO_RE.exec(s || ''))) out.push('TO' + m[1]); return out; }
function uniq_(a) { return [...new Set(a)]; }
function refs_(s) { const out = []; for (const re of REF_RES) { re.lastIndex = 0; let m; while ((m = re.exec(s || ''))) out.push(m[0].replace(/\s+/g, ' ').trim()); } return out; }
function partnerOrKeyword_() {
  const froms = Object.keys(CFG.PARTNERS).map(d => `from:${d}`).join(' OR ');
  return `{${froms} ${CFG.KEYWORDS}} -from:davidprotein.com`;
}

// ---------------- STORAGE ----------------
function state_() {
  const p = PropertiesService.getScriptProperties();
  let folderId = p.getProperty('folderId'), sheetId = p.getProperty('sheetId');
  if (!folderId) {
    const f = DriveApp.createFolder(CFG.ROOT_FOLDER_NAME);
    CFG.SHARE_WITH.forEach(e => f.addEditor(e));
    folderId = f.getId(); p.setProperty('folderId', folderId);
  }
  if (!sheetId) {
    const ss = SpreadsheetApp.create(CFG.INDEX_NAME);
    DriveApp.getFileById(ss.getId()).moveTo(DriveApp.getFolderById(folderId));
    CFG.SHARE_WITH.forEach(e => ss.addEditor(e));
    sheetId = ss.getId(); p.setProperty('sheetId', sheetId);
  }
  return { folderId, sheetId };
}
function ensureIndex_(st) {
  const ss = SpreadsheetApp.openById(st.sheetId);
  const sh = ss.getSheetByName('Index') || ss.getSheets()[0].setName('Index');
  if (sh.getLastRow() === 0) {
    sh.appendRow(['key', 'filed_at', 'to', 'kind', 'leg', 'partner', 'sender', 'subject', 'email_date', 'attachment', 'drive_url', 'gmail_url', 'message_id', 'all_tos', 'bytes', 'mode', 'ref', 'match', 'to_folder']);
    sh.setFrozenRows(1);
  }
  if (sh.getRange(1, 19).getValue() !== 'to_folder') sh.getRange(1, 17, 1, 3).setValues([['ref', 'match', 'to_folder']]);
  return sh;
}
const _sub = {};
function subFolder_(rootId, name) {
  if (_sub[name]) return _sub[name];
  const root = DriveApp.getFolderById(rootId), it = root.getFoldersByName(name);
  return (_sub[name] = it.hasNext() ? it.next() : root.createFolder(name));
}


// ---------------- ONE FOLDER PER TRUCK ----------------
/**
 * Every file lives in a folder named for its truck: TOs/TO5242/ holds that TO's receipt sheet, packing list, BOL.
 * Loads without a TO number get a folder named for their Owlery load ("PO # 148114", "LT4951-1").
 * A file whose name carries two TOs lives in the first and gets a shortcut in the second.
 * Owlery's own generated BOL / packing list -> _Owlery generated (not proof). Can't tell which TO -> _Needs review.
 * Returns the URL of the folder the file landed in.
 */
function placeFile_(rootId, file, d, kind, loc, day, nm) {
  const tos = d.tos || [], ref = (d.ref || '').split(' ')[0];
  const label = (kind || 'Document') + ' - ' + loc + ' - ' + day + ' - ' + nm;
  let target;
  if (/^Owlery/.test(kind || '')) target = subFolder_(rootId, '_Owlery generated');
  else if (d.match === 'multi') target = subFolder_(rootId, '_Needs review');
  else if (tos.length || ref) target = toFolder_(rootId, tos[0] || ref);
  else target = subFolder_(rootId, '_Unmatched');
  file.setName(label.slice(0, 180));
  file.moveTo(target);
  if (d.match !== 'multi') tos.slice(1).forEach(t => { try { toFolder_(rootId, t).createShortcut(file.getId()); } catch (e) {} });
  return target.getUrl();
}
const _tof = {};
function toFolder_(rootId, name) {
  name = String(name).replace(/[\/\\]/g, '-').trim();
  if (_tof[name]) return _tof[name];
  const tos = subFolder_(rootId, 'TOs'), it = tos.getFoldersByName(name);
  return (_tof[name] = it.hasNext() ? it.next() : tos.createFolder(name));
}

/**
 * Run once (repeat until the log says "Reorganize complete"): moves every file already filed into its truck folder
 * using the one-file-one-TO rule, and rewrites the Index so each file is listed once per TO it really belongs to.
 */
function reorganize() {
  const t0 = Date.now(), st = state_(), sh = ensureIndex_(st), n = sh.getLastRow() - 1;
  if (n < 1) return;
  const v = sh.getRange(2, 1, n, 19).getValues();
  const byKey = {}, order = [];
  v.forEach(r => { if (!byKey[r[0]]) { byKey[r[0]] = []; order.push(r[0]); } byKey[r[0]].push(r); });
  const files = {};   // message -> sorted attachment indexes, to rebuild position matching
  order.forEach(k => { const [mid, i] = String(k).split(':'); (files[mid] = files[mid] || []).push(+i); });
  Object.values(files).forEach(a => a.sort((x, y) => x - y));
  const out = [];
  let done = 0, moved = 0;
  for (const k of order) {
    const rows = byKey[k], r0 = rows[0];
    if (r0[18] || Date.now() - t0 > CFG.MAX_RUN_MS) { rows.forEach(r => out.push(r)); continue; }   // already placed, or out of time
    const [mid, i] = String(k).split(':');
    const dom = String(r0[6]).split('@')[1] || '';
    const d = decide_(dom, String(r0[7]), String(r0[9]), '', files[mid].indexOf(+i), files[mid].length) || { kind: 'Skip', tos: [], match: '' };
    const kind = d.kind || r0[3] || 'Unknown';
    const loc = d.loc || r0[5];
    let place = '';
    try {
      const id = (String(r0[10]).match(/\/d\/([^/]+)/) || [])[1];
      if (id) { place = placeFile_(st.folderId, DriveApp.getFileById(id), d, kind, loc, String(r0[8]).slice(0, 10), String(r0[9])); moved++; }
    } catch (e) { place = 'error: ' + e.message; }
    (d.tos.length ? d.tos : ['']).forEach(to => {
      const r = r0.slice(); r[2] = to; r[3] = kind; r[4] = LEG[kind] || ''; r[5] = loc; r[13] = d.tos.join(' ');
      r[16] = d.ref || r0[16]; r[17] = d.match || 'unknown'; r[18] = place || 'no file'; out.push(r);
    });
    done++;
  }
  sh.getRange(2, 1, n, 19).clearContent();
  if (out.length) sh.getRange(2, 1, out.length, 19).setValues(out);
  const left = order.filter(k => !(out.find(r => r[0] === k) || [])[18]).length;
  Logger.log(left ? `Moved ${moved} files; ${left} left, run reorganize() again` : `Reorganize complete: ${moved} files moved this run`);
}

// ---------------- RE-SORT ROWS ALREADY FILED ----------------
/** Run once after updating the rules: re-labels kind / leg / location on rows already in the Index (files stay where they are). */
function reclassify() {
  const sh = ensureIndex_(state_()), n = sh.getLastRow() - 1;
  if (n < 1) return;
  const rng = sh.getRange(2, 1, n, 17), v = rng.getValues();
  let changed = 0;
  v.forEach(r => {
    const dom = String(r[6]).split('@')[1] || '';
    const d = decide_(dom, String(r[7]), String(r[9]), '');
    const kind = d ? (d.kind || 'Unknown') : 'Skip';
    const loc = (d && d.loc) || r[5];
    if (kind !== r[3] || loc !== r[5]) { r[3] = kind; r[4] = LEG[kind] || ''; r[5] = loc; changed++; }
    if (d && d.ref && !r[16]) r[16] = d.ref;
    if (!r[2] && d && d.tos.length) r[2] = d.tos[0];
  });
  rng.setValues(v);
  Logger.log(`Re-sorted ${changed} of ${n} rows`);
}

// ---------------- ATTACHMENT TYPES ----------------
// PDFs, scans (TIFF), phone photos of paperwork (JPG/PNG/HEIC over 60 KB, so logos and signature images are skipped),
// and spreadsheet packing lists (XLSX/XLS/CSV).
function docType_(ct, nm, bytes) {
  if (/pdf/i.test(ct) || /\.pdf$/i.test(nm)) return 'pdf';
  if (/tiff?/i.test(ct) || /\.tiff?$/i.test(nm)) return 'scan';
  if ((/image\/(jpe?g|png|heic)/i.test(ct) || /\.(jpe?g|png|heic)$/i.test(nm)) && bytes > 60000) return 'photo';
  if (/sheet|excel|csv/i.test(ct) || /\.(xlsx?|csv)$/i.test(nm)) return 'sheet';
  return null;
}

// ---------------- DISCOVERY ----------------
/**
 * One-off census of HOW paperwork reaches this inbox, so the collector rules can be widened.
 * Scans the last 120 days of external mail (resumable: run it until the log says "Discovery complete").
 * Writes a "Discovery" tab: one row per sender domain + subject pattern, with counts, attachment types,
 * links found in the body (portals, Drive, carrier POD sites), whether a TO number appears,
 * and how many of those emails the collector already files. Sort by "missed" and add rules for the top rows.
 */
function discovery() {
  const t0 = Date.now(), p = PropertiesService.getScriptProperties(), st = state_();
  const agg = JSON.parse(p.getProperty('disc') || '{}');
  let pos = +(p.getProperty('discPos') || 0);
  const q = `newer_than:${CFG.BACKFILL_DAYS}d -from:davidprotein.com (has:attachment OR has:drive OR http OR ${CFG.KEYWORDS})`;
  while (Date.now() - t0 < CFG.MAX_RUN_MS) {
    const threads = GmailApp.search(q, pos, 100);
    if (!threads.length) { writeDiscovery_(st, agg); p.deleteProperty('disc'); p.deleteProperty('discPos'); Logger.log('Discovery complete'); return; }
    for (const th of threads) for (const m of th.getMessages()) {
      const from = ((m.getFrom().match(/<([^>]+)>/) || [, m.getFrom()])[1] || '').toLowerCase(), dom = from.split('@')[1] || '?';
      if (CFG.SKIP_DOMAINS.some(d => dom.endsWith(d))) continue;
      const subj = m.getSubject() || '', body = (m.getPlainBody() || '').slice(0, 8000);
      const pat = subj.replace(/^((re|fw|fwd):\s*)+/i, '').replace(/\d+/g, '#').replace(/\s+/g, ' ').trim().slice(0, 70);
      const atts = m.getAttachments({ includeInlineImages: false });
      const types = atts.map(a => docType_(a.getContentType() || '', a.getName() || '', a.getSize()) || 'other');
      const hosts = uniq_((body.match(/https?:\/\/[^\s/>"')]+/gi) || []).map(u => u.replace(/^https?:\/\//i, '').toLowerCase()))
        .filter(h => !/google\.com$|gstatic|aka\.ms|microsoft|outlook|linkedin|facebook|twitter|instagram|mimecast|proofpoint/.test(h));
      const hasTO = matchAll_(subj + ' ' + body).length > 0;
      if (!types.some(t => t !== 'other') && !dom.endsWith('secure-wms.com')) continue;   // only emails that carry a file
      if (CFG.SKIP_SUBJECT.test(subj.replace(/^((re|fw|fwd):\s*)+/i, ''))) continue;
      const caught = atts.some(a => { const d = decide_(dom, subj, a.getName() || '', body);
        return d && d.kind && (d.tos.length || d.carrier || Object.keys(CFG.PARTNERS).some(x => dom.endsWith(x))); });
      const looksLikePaperwork = /bol|bill of lading|packing|pick ticket|receipt|received|pod|proof of delivery|delivered|shipped|\bTO\d{4}/i.test(subj + ' ' + body.slice(0, 2000) + ' ' + atts.map(a => a.getName()).join(' '));
      if (!looksLikePaperwork) continue;
      const k = dom + ' | ' + pat;
      const r = agg[k] || (agg[k] = { n: 0, caught: 0, to: 0, types: {}, hosts: {}, sample: subj.slice(0, 90), link: '', last: '' });
      r.n++; if (caught) r.caught++; if (hasTO) r.to++;
      types.forEach(t => r.types[t] = (r.types[t] || 0) + 1);
      hosts.slice(0, 5).forEach(h => r.hosts[h] = (r.hosts[h] || 0) + 1);
      if (!caught || !r.link) r.link = `https://mail.google.com/mail/#all/${m.getId()}`;
      r.last = Utilities.formatDate(m.getDate(), 'America/Chicago', 'yyyy-MM-dd');
    }
    pos += threads.length;
  }
  p.setProperty('disc', JSON.stringify(trimAgg_(agg))); p.setProperty('discPos', String(pos));
  writeDiscovery_(st, agg);
  Logger.log(`Discovery paused at thread ${pos}; run again to continue`);
}
function trimAgg_(agg) {   // Script Properties cap is ~500 KB: keep the biggest patterns
  return Object.fromEntries(Object.entries(agg).sort((a, b) => b[1].n - a[1].n).slice(0, 800));
}
function writeDiscovery_(st, agg) {
  const ss = SpreadsheetApp.openById(st.sheetId), sh = ss.getSheetByName('Discovery') || ss.insertSheet('Discovery');
  sh.clear();
  const top = o => Object.entries(o).sort((a, b) => b[1] - a[1]).slice(0, 4).map(([k, v]) => `${k} ${v}`).join(', ');
  const rows = Object.entries(agg).map(([k, r]) => {
    const [dom, pat] = k.split(' | ');
    return [dom, pat, r.n, r.caught, r.n - r.caught, r.to, top(r.types), top(r.hosts), r.sample, r.last, r.link];
  }).sort((a, b) => b[4] - a[4]);
  sh.getRange(1, 1, 1, 11).setValues([['sender_domain', 'subject_pattern', 'emails', 'collector_files', 'missed', 'with_TO#', 'attachment_types', 'links_in_body', 'sample_subject', 'last_seen', 'sample_email']]);
  if (rows.length) sh.getRange(2, 1, rows.length, 11).setValues(rows);
  sh.setFrozenRows(1);
}


// ---------------- OCR + ROLE HELPERS (v3, 12/7) ----------------
/** TO numbers printed on a scanned PDF, with counts. Needs the Drive advanced service (Services > Drive API v2). Returns {} if unavailable. */
function ocrTOs_(blob) {
  try {
    if (!/pdf|image/i.test(blob.getContentType() || '')) return {};
    const f = Drive.Files.insert({ title: 'ocr-tmp', mimeType: MimeType.GOOGLE_DOCS }, blob, { ocr: true, ocrLanguage: 'en' });
    const txt = DocumentApp.openById(f.id).getBody().getText();
    Drive.Files.remove(f.id);
    const out = {}; (txt.toUpperCase().replace(/T0(\d{4})/g, 'TO$1').match(/TO\s?\d{4,8}/g) || []).forEach(t => { t = t.replace(/\s/g, ''); out[t] = (out[t] || 0) + 1; });
    return out;
  } catch (e) { Logger.log('OCR unavailable: ' + e.message); return {}; }
}
function bestTO_(counts, candidates) {
  const c = (candidates || []).filter(t => counts[t]).sort((a, b) => counts[b] - counts[a]);
  return c.length && (c.length === 1 || counts[c[0]] > counts[c[1]]) ? c[0] : '';
}
/** 'PACKING LIST' or 'RECEIPT': what this site owes on this TO, from wanted_detail.csv (written by the build). */
let _roles = null;
function roleOf_(to, site) {
  if (!_roles) {
    _roles = {};
    try {
      const it = DriveApp.getFolderById(state_().folderId).getFilesByName('wanted_detail.csv');
      if (it.hasNext()) { const rows = Utilities.parseCsv(it.next().getBlob().getDataAsString()); const h = rows.shift();
        rows.forEach(r => { const o = {}; h.forEach((k, i) => o[k] = r[i]); _roles[o.to + '|' + o.site] = o.doc; _roles[o.to + '|'] = _roles[o.to + '|'] || o.doc; }); }
    } catch (e) {}
  }
  return _roles[to + '|' + site] || _roles[to + '|'] || '';
}
