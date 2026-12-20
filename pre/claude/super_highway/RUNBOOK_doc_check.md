
## Document check: OCR vs NetSuite (Derek 12/9)
Goal: every filed document is the right load, and its amounts agree with NetSuite. Bad documents get flagged on the page (badge on the document + "Document check" tab). Code in this project: `doc_check.py`, `ocr_docs.py`, `ns_truth.py`, `apply_checks.py`. Results: `doc_checks.json` (project).

Run after `build.py`, before publishing:
1. Queue: `python3 doc_check.py --shw shw.json --queue-out queue.json` (every Drive-filed document per TO; one file can sit on several TOs).
2. OCR cache: Drive search `title contains 'Super Highway - OCR cache'` (folder 1EaAcr3hmLj175AVVBCQ1ZytuxPrZDB14), download the newest, `tar xzf` into `txt/`. Download only files in queue.json with no `txt/<fid>.txt` (Drive download_file_content, copy the saved blob to `pdf/<fid>.<ext>`; more than ~20 files: split across 2-4 subagents). Then `python3 ocr_docs.py pdf txt` (pdftotext when the PDF has text, else tesseract 300 dpi, all pages up to 40; ~8 files a minute on 2 cores).
3. NetSuite truth (MCP connector, pageSize 1000, every page; TO list from queue.json):
   - `ns_ifir_p*.json`: `SELECT t.tranid, t.type, t.trandate, BUILTIN.DF(tl.createdfrom) AS from_to, i.itemid, tl.quantity, BUILTIN.DF(ia.inventorynumber) AS lot, ia.quantity AS lotqty FROM transaction t JOIN transactionline tl ON tl.transaction = t.id JOIN item i ON i.id = tl.item LEFT JOIN inventoryassignment ia ON ia.transaction = t.id AND ia.transactionline = tl.id WHERE t.type IN ('ItemShip','ItemRcpt') AND tl.mainline = 'F' AND tl.itemtype IS NOT NULL AND BUILTIN.DF(tl.createdfrom) IN ('Transfer Order #TO####', ...)`
   - `ns_uom.json` (optional; ns_truth falls back to Eaches for Gold/BULK/DP-/Frozen/EPG/Heat Seals items, Pound otherwise): `SELECT DISTINCT i.itemid, BUILTIN.DF(tl.units) AS uom FROM transaction t JOIN transactionline tl ON tl.transaction = t.id JOIN item i ON i.id = tl.item WHERE t.type = 'TrnfrOrd' AND tl.mainline = 'F' AND tl.itemtype IS NOT NULL AND t.tranid IN (...)`
   - `python3 ns_truth.py shw.json ns_uom.json ns_ifir_p*.json > ns_truth.json`
4. `python3 doc_check.py --queue queue.json --truth ns_truth.json --txt txt --out doc_checks.json --csv doc_checks.csv`
5. `python3 apply_checks.py shw.json doc_checks.json ns_truth.json --asof <date>`, then publish as usual (keep the page's capabilities: omit `capabilities` on republish so db + user carry forward).
6. Save: `tar czf ocr_cache.tar.gz -C txt .` -> Drive create_file (sha256 file reference, contentMimeType application/gzip, disableConversionToGoogleType) in folder 1EaAcr3hmLj175AVVBCQ1ZytuxPrZDB14, title `Super Highway - OCR cache <date>.tar.gz`; trash caches older than the newest 2. project_write `claude/super_highway/doc_checks.json`.
7. Push Derek only when a document turns BAD that was not BAD in the previous doc_checks.json.

Rules (do not break):
- Verdicts: **BAD** = the document prints another TO number and not this one (wrong load), or its lot numbers belong only to other TOs, or a quantity printed with the NetSuite unit next to the item ("29,925 lb", "18480 eaches") is off by more than 10%. **REVIEW** = 2 to 10% off, no TO or lot readable (photos, blank scans), unreadable, a one-digit OCR near-miss on the TO (8/9, 5/6, 1/7 ...), or a variance on a document that covers several TOs. **PASS** = TO number (or a lot, when no TO is printed) matches and every amount that could be read is within 2%.
- Thresholds: `THRESH = {'pass': 0.02, 'bad': 0.10}` in doc_check.py (or `--pass-pct` / `--bad-pct`).
- NetSuite reference per item = TO ordered, IF shipped or IR received, whichever is closest. Units are never converted except kg -> lb; cases / pallets vs pounds = "not comparable", not a variance.
- Evidence: any number on the document can confirm an amount; only a single labelled figure on the item's own line (or the next) can accuse. Repeated per-pallet figures, pack specs ("500 EA / CASE", "25LB BX"), item codes ("21474 - ...") and dates are ignored.
- A printed TO number beats a lot: lots are often split across several TOs.
- `BAD_IS_MISSING = False` in apply_checks.py: a BAD document still fills its slot (no automatic re-request) until Derek switches it on.

## Page (Derek 12/9: no extra tabs, first principles)
- Everything lives in **Documents by TO**. One line per TO: packing list, receipt, NetSuite IF/IR and the next step. Click the TO for the document check (every flag, with a Gmail draft link for flagged documents), the BOL, and NetSuite next to the packing list, BOL and receipt per item, with an editable "Push" value per line.
- Filter default **Open work (hide done in NetSuite)**: done = IF and IR posted, everything ordered received, no flagged document, or a push marked pushed. Other options: Ready to push, Flagged documents, Incomplete sets, Everything.
- Ready to push = nothing flagged, and the document behind it read and matching (packing list or BOL for an IF, receipt for an IR).
- `recon` per docset (apply_checks.py): ns {if, ir, closed}, lines [{item, to, if, ir, pl, bol, rc, push}], flags, need {if, ir}, done.
- Item check (doc_check.py): a printed BULK-132/150 item code not on the TO = Review (TO3461: Summit keyed 30 cs as BULK-150-FB).
- Exception emails from the page follow Sam's structure (problem + TO in the subject, shipped vs on-the-document, numbered asks, a date); they never name another site and never give sending instructions.

## Push approvals -> NetSuite
- Page capability `db`, rules: everyone in the org reads, only page editors write. Approve = `pushes/<TO>` {to, kinds: [IF, IR] or [UPDATE], lines: [{item, qty}], by (user id), at, status: approved, nsIF, nsIR}. Cancel sets status cancelled.
- Executor (Claude, when Derek asks "post approved pushes" or on a schedule once he approves one): ArtifactData `query` pushes where status == approved. For each: re-read the TO in NetSuite (SuiteQL); stop and mark `status: blocked` with a note if the TO changed or lines no longer match. IF/IR create = `ns_transformRecord` transfer order -> item fulfillment / item receipt with the approved quantity per line (lots from the IF/IR inventory detail when required); UPDATE = `ns_updateRecord` on the existing IF/IR lines. Then `update` the doc with if_version: status pushed, result (IF/IR number), pushedAt. Never post anything without an approved doc; never post a TO whose docs are flagged Bad.
