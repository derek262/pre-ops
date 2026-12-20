/**
 * NetSuite Super Highway - ACTION LAYER (second file in the same Apps Script project as SuperHighwayDocs.gs)
 * --------------------------------------------------------------------------------------------------------
 * Chases missing paperwork on a timer, watches the replies, files what comes back, and logs "misfires"
 * (a site says it already sent the document somewhere else) so Derek decides: ask them to change, or change our process.
 *
 * Built 12/4 to test later: ACT.MODE = 'draft' by default. Nothing is sent until MODE = 'send'.
 *
 * Inputs
 *   - wanted_detail.csv in the freight Drive folder (written by build.py next to wanted.csv; one row per missing document).
 *   - "Contacts" tab in the Index sheet: one row per site code (fill it once; installActions() creates it with headers).
 * Outputs (tabs in the Index sheet)
 *   - Outreach: every reminder made (date, site, step, TOs, thread, draft or sent).
 *   - Misfires: replies that say the document went elsewhere, with a Decision column Derek fills.
 *   - Process changes: misfires Derek marked "Add to our process" (picked up by the Claude backstop skill).
 *
 * SETUP: paste this as a second file (File > New > Script, name SuperHighwayActions), Save, run installActions() once,
 * fill the Contacts tab, then test with remindNow() while ACT.MODE = 'draft'.
 */
const ACT = {
  MODE: 'draft',                       // 'draft' = Gmail drafts in freight@ for review; 'send' = sends on schedule
  FROM_NAME: 'David Protein Freight',
  ALWAYS_CC: ['logistics@davidprotein.com'],
  ESCALATE_TO: ['derek@davidprotein.com'],
  // Ladder, in business days since the truck left (packing list) or arrived (receipt). One email per site per day, never per TO.
  STEPS: [
    { step: 1, minBd: 1, label: 'ACTION NEEDED', ccOwner: false },
    { step: 2, minBd: 3, label: 'SECOND REQUEST', ccOwner: true },
    { step: 3, minBd: 5, label: 'ESCALATION', internalOnly: true },   // goes to Derek + Slack, not the site
  ],
  SLACK_WEBHOOK: '',                   // optional incoming-webhook URL for #david-logistics
  MONITOR_DAYS: 21,
  // A reply that says the document already went somewhere else
  MISFIRE_RE: /(already|previously) (sent|sent it|emailed|uploaded)|sent (it|them|this) (to|over)|was sent to|emailed (it )?to|in (the )?(portal|wise|e-?vista|sharepoint|dropbox)|uploaded (it )?to|check (your|the) (portal|inbox)|sent on \d{1,2}\/\d{1,2}/i,
};

// ---------------- SETUP ----------------
function installActions() {
  const ss = SpreadsheetApp.openById(state_().sheetId);
  tab_(ss, 'Contacts', ['site', 'to (comma separated)', 'cc (comma separated)', 'site manager (step 2 cc)', 'David Protein owner (cc)', 'active (Y/N)', 'notes']);
  tab_(ss, 'Outreach', ['date', 'site', 'step', 'mode', 'docs', 'TOs', 'thread_id', 'draft_or_message_id', 'oldest_bd']);
  const mf = tab_(ss, 'Misfires', ['date', 'site', 'sender', 'what they said', 'where they say it went', 'TOs mentioned', 'thread_id', 'Decision', 'handled']);
  mf.getRange('H2:H1000').setDataValidation(SpreadsheetApp.newDataValidation().requireValueInList(['Ask site to change', 'Add to our process', 'Ignore'], true).build());
  tab_(ss, 'Process changes', ['date', 'site', 'pattern to add (where docs actually go)', 'example thread', 'status']);
  ScriptApp.getProjectTriggers().filter(t => ['remind', 'monitor', 'handleMisfires'].indexOf(t.getHandlerFunction()) >= 0).forEach(t => ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger('remind').timeBased().atHour(7).everyDays(1).inTimezone('America/Chicago').create();
  ScriptApp.newTrigger('monitor').timeBased().everyHours(1).create();
  ScriptApp.newTrigger('handleMisfires').timeBased().everyHours(2).create();
  Logger.log('Action layer installed in ' + ACT.MODE + ' mode. Fill the Contacts tab: ' + ss.getUrl());
}
function remindNow() { remind(true); }

// ---------------- 1. REMIND ----------------
function remind(force) {
  const day = new Date().getDay();
  if (!force && (day === 0 || day === 6)) return;                       // business days only
  const st = state_(), ss = SpreadsheetApp.openById(st.sheetId);
  const rows = wantedDetail_(st);
  if (!rows.length) { Logger.log('No wanted_detail.csv or nothing missing'); return; }
  const contacts = contacts_(ss), out = ss.getSheetByName('Outreach');
  const today = Utilities.formatDate(new Date(), 'America/Chicago', 'yyyy-MM-dd');
  const doneToday = new Set(out.getLastRow() > 1 ? out.getRange(2, 1, out.getLastRow() - 1, 3).getValues().filter(r => fmt_(r[0]) === today).map(r => r[1] + '|' + r[2]) : []);
  const bySite = {};
  rows.filter(r => +r.open_bd >= ACT.STEPS[0].minBd).forEach(r => (bySite[r.site] = bySite[r.site] || []).push(r));
  const escalations = [];
  Object.keys(bySite).forEach(site => {
    const list = bySite[site].sort((a, b) => +b.open_bd - +a.open_bd), oldest = +list[0].open_bd;
    const stp = ACT.STEPS.filter(s => oldest >= s.minBd).pop();
    if (doneToday.has(site + '|' + stp.step)) return;
    if (stp.internalOnly) { escalations.push({ site, list, oldest }); return; }   // the site already had steps 1 and 2
    const c = contacts[site];
    if (!c || c.active === 'N') { out.appendRow([today, site, stp.step, 'skipped: no contact', list.length, list.map(r => r.to).join(' '), '', '', oldest]); return; }
    const xlsx = requestXlsx_(site, list);
    const nm = list.length === 1 ? '1 document missing' : list.length + ' documents missing';
    const subj = `DP DOCS | ${stp.step >= 2 ? 'SECOND REQUEST' : 'ACTION NEEDED'} | ${site} | ${nm}`;
    const html = requestHtml_(site, list, stp.step);
    const cc = ACT.ALWAYS_CC.concat(c.cc, c.owner ? [c.owner] : [], stp.step >= 2 && c.manager ? [c.manager] : []).filter(Boolean).join(',');
    const opts = { htmlBody: html, cc, name: ACT.FROM_NAME, attachments: [xlsx] };
    let id = '', th = '';
    if (ACT.MODE === 'send') { GmailApp.sendEmail(c.to.join(','), subj, stripHtml_(html), opts); const t = GmailApp.search(`in:sent subject:"${subj}" newer_than:1d`, 0, 1)[0]; th = t ? t.getId() : ''; }
    else { const d = GmailApp.createDraft(c.to.join(','), subj, stripHtml_(html), opts); id = d.getId(); th = d.getMessage().getThread().getId(); }
    out.appendRow([today, site, stp.step, ACT.MODE, list.length, list.map(r => r.to + ' ' + (r.doc === 'RECEIPT' ? 'receipt' : 'packing list')).join(', '), th, id, oldest]);
  });
  if (escalations.length) escalate_(escalations, today, out);
}

function requestHtml_(site, list, step) {
  // Derek 12/7: ask only for these documents; no sending instructions, no other partner names.
  const pl = list.filter(r => r.doc !== 'RECEIPT').length, rc = list.length - pl;
  const what = [pl ? `${pl} packing list${pl > 1 ? 's' : ''}` : '', rc ? `${rc} receipt sheet${rc > 1 ? 's' : ''}` : ''].filter(Boolean).join(' and ');
  const lead = step >= 2 ? `Following up on our earlier note, we are still missing ${what} from your site.` : `We are missing ${what} from your site.`;
  return `<p>Hi team,</p><p>${lead} The attached sheet lists each TO. Could you send those over when you get a chance?</p><p>Thank you,</p>`;
}

/** Truck List style workbook: one row per document, Summary tab with live COUNTIF formulas. No other partner names, no sending instructions. */
function requestXlsx_(site, list) {
  const tmp = SpreadsheetApp.create(`DP_Paperwork_Request_${site}_${Utilities.formatDate(new Date(), 'America/Chicago', 'yyyy-MM-dd')}`);
  const ws = tmp.getSheets()[0].setName('Missing Documents');
  ws.getRange('A1').setValue(`David Protein: paperwork needed from ${site}`).setFontWeight('bold').setFontSize(14).setFontColor('#0D2C71');
    const hdr = ['TO #', 'Document we need', 'Truck at your site', 'Business days open'];
  ws.getRange(4, 1, 1, 4).setValues([hdr]).setFontWeight('bold').setFontColor('#FFFFFF').setBackground('#0D2C71');
  let r = 5;
  list.slice().sort((a, b) => String(a.moved).localeCompare(String(b.moved))).forEach(x => {
    const pl = x.doc !== 'RECEIPT', mv = fmt_(x.moved);
    ws.getRange(r, 1, 1, 4).setValues([[x.to, pl ? 'Packing list or signed BOL' : 'Signed receipt sheet or POD', (pl ? 'Left your site ' : 'Arrived at your site ') + mv, +x.open_bd]]);
    ws.getRange(r, 1).setFontWeight('bold'); r++;
  });
  const last = r - 1;
  [12, 30, 30, 12].forEach((w, i) => ws.setColumnWidth(i + 1, w * 7));
  ws.setFrozenRows(4);
  const s2 = tmp.insertSheet('Summary');
  s2.getRange('A1').setValue(`${site}: documents outstanding`).setFontWeight('bold').setFontColor('#0D2C71');
  s2.getRange('A3:B6').setValues([['Packing lists or signed BOLs', `=COUNTIF('Missing Documents'!B5:B${last},"Packing list*")`],
                                   ['Signed receipt sheets or PODs', `=COUNTIF('Missing Documents'!B5:B${last},"Signed receipt*")`],
                                   ['Total documents', '=B3+B4'], ['Oldest, business days open', `=MAX('Missing Documents'!D5:D${last})`]]);
  s2.setColumnWidth(1, 420);
  SpreadsheetApp.flush();
  const blob = UrlFetchApp.fetch(`https://docs.google.com/spreadsheets/d/${tmp.getId()}/export?format=xlsx`, { headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken() } }).getBlob().setName(tmp.getName() + '.xlsx');
  DriveApp.getFileById(tmp.getId()).setTrashed(true);
  return blob;
}

/** Acts on Derek's Decision column. "Ask site to change" -> polite reply draft on the thread; "Add to our process" -> Process changes tab. */
function handleMisfires() {
  const ss = SpreadsheetApp.openById(state_().sheetId), mf = ss.getSheetByName('Misfires'), pc = ss.getSheetByName('Process changes');
  if (mf.getLastRow() < 2) return;
  const v = mf.getRange(2, 1, mf.getLastRow() - 1, 9).getValues();
  v.forEach((r, i) => {
    if (!r[7] || r[8]) return;
    const th = GmailApp.getThreadById(String(r[6]).split(':')[0]);
    if (r[7] === 'Ask site to change' && th) {
      const msg = 'Thank you, we found it.';
      if (ACT.MODE === 'send') th.reply(msg, { cc: ACT.ALWAYS_CC.join(',') }); else th.createDraftReply(msg, { cc: ACT.ALWAYS_CC.join(',') });
    }
    if (r[7] === 'Add to our process') pc.appendRow([new Date(), r[1], r[4], th ? th.getPermalink() : r[6], 'New']);
    mf.getRange(i + 2, 9).setValue(new Date());
  });
}

// ---------------- 4. HEALTH CHECK ----------------
/** Run any time: per partner, how many emails with attachments arrived in the last 7 days vs how many the Index filed. Gaps = rules to add. */
function healthCheck() {
  const st = state_(), sh = ensureIndex_(st), since = new Date(Date.now() - 7 * 864e5);
  const filed = {}; if (sh.getLastRow() > 1) sh.getRange(2, 1, sh.getLastRow() - 1, 13).getValues().forEach(r => { if (new Date(r[1]) >= since) (filed[r[5]] = filed[r[5]] || new Set()).add(r[12]); });
  Object.keys(CFG.PARTNERS).forEach(d => {
    const n = GmailApp.search(`from:${d} has:attachment newer_than:7d`, 0, 200).reduce((a, t) => a + t.getMessages().filter(m => m.getFrom().toLowerCase().indexOf(d) >= 0 && m.getDate() >= since).length, 0);
    const f = (filed[CFG.PARTNERS[d]] || new Set()).size;
    if (n) Logger.log(`${CFG.PARTNERS[d].padEnd(12)} emails with files ${String(n).padStart(4)}   filed ${String(f).padStart(4)}   ${n > f ? 'GAP ' + (n - f) : 'ok'}`);
  });
}

// ---------------- helpers ----------------
function tab_(ss, name, hdr) {
  const sh = ss.getSheetByName(name) || ss.insertSheet(name);
  if (sh.getLastRow() === 0) { sh.appendRow(hdr); sh.setFrozenRows(1); sh.getRange(1, 1, 1, hdr.length).setFontWeight('bold'); }
  return sh;
}
function contacts_(ss) {
  const sh = ss.getSheetByName('Contacts'), out = {};
  if (!sh || sh.getLastRow() < 2) return out;
  const split = s => String(s || '').split(/[,;\s]+/).filter(x => /@/.test(x));
  sh.getRange(2, 1, sh.getLastRow() - 1, 6).getValues().forEach(r => { if (r[0]) out[String(r[0]).trim().toUpperCase()] = { to: split(r[1]), cc: split(r[2]), manager: split(r[3])[0], owner: split(r[4])[0], active: String(r[5] || 'Y').toUpperCase() }; });
  return out;
}
function wantedDetail_(st) {
  const it = DriveApp.getFolderById(st.folderId).getFilesByName('wanted_detail.csv');
  if (!it.hasNext()) return [];
  const rows = Utilities.parseCsv(it.next().getBlob().getDataAsString()), h = rows.shift();
  return rows.filter(r => r.length === h.length).map(r => Object.fromEntries(h.map((k, i) => [k, r[i]])));
}
function fmt_(d) { return d instanceof Date ? Utilities.formatDate(d, 'America/Chicago', 'yyyy-MM-dd') : String(d).slice(0, 10); }
function stripHtml_(h) { return h.replace(/<\/p>/g, '\n\n').replace(/<[^>]+>/g, '').trim(); }

/** Run once after installActions(): pre-fills Contacts with the addresses confirmed from each site's own emails (12/4). Owners left blank. */
function seedContacts() {
  const sh = SpreadsheetApp.openById(state_().sheetId).getSheetByName('Contacts');
  if (sh.getLastRow() > 1) { Logger.log('Contacts already has rows; not overwriting'); return; }
  const rows = [
    ['BMC', 'GZires@bolkemiller.com, JFigueroa@bolkemiller.com', 'bmcshippingdept@bolkemiller.com', 'GCervantes@bolkemiller.com', '', 'Y', 'receipts: Gabriel / Jose; outbound BOLs: JVillegas@bolkemiller.com'],
    ['ASMB', 'rrosas@assemblers.com, cclara@assemblers.com', 'mccooklog@assemblers.com', 'kareng@assemblers.com', '', 'Y', 'Rodrigo = outbound BOL, Christopher = REC#'],
    ['TANDEM', 'shelley.supinsky@tandemfoods.com, Receiving@tandemfoods.com', '', 'mike.misleany@tandemfoods.com', '', 'Y', ''],
    ['UNIS', 'matthew.david@unisco.com, davidprotein.joliet@unisco.com', '', '', '', 'Y', 'also pulled from WISE by API'],
    ['SUMMIT', 'cservice@summitcold.com, janice@summitcold.com', '', '', '', 'Y', 'also in e-Vista'],
    ['NELLSON-ONT', 'ontwarehouse@nellsonllc.com, Norma.Gutierrez@nellsonllc.com, Fatima.Aguilera@nellsonllc.com', '', '', '', 'Y', ''],
    ['NELLSON-ANJ', 'shippinganj@nellsonllc.com, ANJ.Packaging@nellsonllc.com, Helene.Gilbert@nellsonllc.com', '', '', '', 'Y', ''],
    ['DSW', 'Green.Orders@dswdist.com, appts@dswdist.com', '', '', '', 'Y', ''],
    ['ENVISION', 'elpaso.shipping@envisioncold.com, brenda.acosta@envisioncold.com', 'elpaso.receiving@envisioncold.com', '', '', 'Y', ''],
    ['BARCHEMY', '', '', '', '', 'N', 'add contact'], ['LONGGROVE', '', '', '', '', 'N', 'add contact'], ['BRIDGETOWN', '', '', '', '', 'N', 'add contact'],
    ['SANY', '', '', '', '', 'N', 'add contact'], ['IDAHOMILK', '', '', '', '', 'N', 'add contact'], ['MTB', '', '', '', '', 'N', 'add contact'],
  ];
  sh.getRange(2, 1, rows.length, rows[0].length).setValues(rows);
}
