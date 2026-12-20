# Shipments rework (Derek 12/9 17:44) — preview, not live yet

Preview (private): https://claude.ai/artifact/HuihNmmTF7gZJmrMQDuqRK, built on live seq 117 data. Live dashboard untouched. Restore point: claude/dashboard_restore_point_2026-12-09.md.

## What Derek asked
- Global view = **Shipments** with categories Production runs, FG to fulfillment centers, FG to retail, Purchase orders (answers 12/9).
- Navigation: chips for the categories, a Live | Archived toggle, the same tabs inside each (his pick).
- Each category gets the same style Summary, Trucks, Warehouses and Scorecard as production runs have now.
- OTIF lives on each category's Scorecard; NetSuite execution (Chuck's IF/IR Posting Lag dashboard, all of it) is on All shipments > Scorecard.
- All shipments: Trucks = every truck still open in NetSuite, tracker format; Warehouses = Logistics forecast for everyone; Scorecard = NetSuite execution + on time by category.
- "Logistics forecast", not "Freight forecast" (live since seq 116).
- Derek updates the piping for all categories.

## Derek 12/9 18:15 changes (in the preview)
- All shipments > Trucks = every truck in the FG Shipment Tracker workbook's columns plus Category and On time; Issues only toggle; Download CSV (also in the Shipments bar). Needs the `downloads` capability declared on the live dashboard at swap (declare first, then publish).
- NetSuite execution back on the Scorecard (All shipments > Scorecard, first section).
- Logistics tab only inside Production runs.
- FG to FCs: BMC removed as a destination (intermediate goods, not FG); BMC to Summit still counts.
- FG to retail: emptied until a retail feed exists (returns, RMAs, demos go to Other).
- Purchase orders grouped by delivery location (vendors listed per row).
- FG warehouses: co-man docks plus every FC dock (Summit, RealCold Lockhart/Clearfield/East Hanover, ColdTrack Indy/Edison, Roadtex, Core X, Envision); FC inbound from POs still needs piping.

## Derek 12/9 19:07 (in the preview)
- All shipments > Warehouses stays the Logistics forecast. Picker: Global (nets every warehouse forecast in the exact UNIS month-view format; add a warehouse to WHFC in the SHIP block when its forecast data exists, same shape as UNISFC), UNIS Chicago, then the owned warehouses Summit Cold, RealCold Lockhart / Clearfield / East Hanover, ColdTrack Indy / Edison, Roadtex, Core X, Envision (placeholder until their pipeline exists). Today Global = UNIS only.
- Every category's Warehouses tab (Production runs included) = dock plan and Warehouse actuals (delivered inbounds and picked-up outbounds at owned warehouses, priced on the warehouse rate card). Rate card loaded: UNIS only (rates the forecast uses). Others need rate cards; FG and PO loads need pallet counts.
- Global issue cards open that category's Trucks page (19:40).

## Derek 12/9 20:27 (in the preview, seq 8)
- All shipments > Trucks: NetSuite superhighway merged in. Shows only trucks still open in NetSuite (not delivered, or a TO not G/H); once IF and IR post the truck drops off the global list and stays in its category's Trucks. Columns add NetSuite (IF and IR to post / IR to post / IF to post + business days) and Docs (superhighway index). Two views: Trucks and Line items (one row per TO line: SKU, spec, qty ordered/received, cases, pallets, IF #, IR #). CSV follows the view.
- Truck tiles (every category): BOL, packing list and NetSuite lines removed.
- Category Warehouses: dock plan first, then Warehouse actuals with a side bar (Month to date, Last month, Quarter to date, Year to date). Click a warehouse name on the dock plan for its KPIs: inbound/outbound this month, inbound on time, handling cost, next 14 days, NetSuite to post.
- 21:03: Warehouse actuals table removed from every category (the per-warehouse KPIs replace it). The Month to date / Last month / Quarter to date / Year to date picker now sits on the KPI panel; a prior-period comparison shows only when that period has loads in the data.
- 21:23: "NetSuite: IFs and IRs to post" section removed from Production runs Trucks (Summary card now opens Trucks by day).
- 21:46: All shipments > Trucks attached to the page (no inner scroll window; header sticks under the page bar; horizontal scroll only under 1300px). Blank tracker columns hidden on screen, kept in the CSV. Superhighway merged in as six columns: BOL, PL, Rcpt (signed copies from the Freight Docs Index, via tools docs_from_index.py into the DOCX block), IF, IR (NetSuite NSX), Inv (Owlery load status Invoiced). ✓ done, "due" amber up to 3 business days after due, red "Nd" over 3 = reach out (also in Notes / Issues only and the CSV). Due: BOL, PL, IF at pickup; receipt, IR, invoice at delivery. Preliminary invoices: no source yet.
- 23:28: NetSuite Superhighway merged into All shipments (Derek: follow the Superhighway on documents counted, past due and lanes; other lanes built later).
  - Backend stays the TO Paperwork Board artifact (EdbHQ7qRAdzcRkshiEeb8a): collector, WISE / e-Vista / WMS pulls, document check, recon; it publishes shw.json. The dashboard serves a server-side copy at sh/shw.json (copy_file from_slug 6e62b4ae-5b61-49b2-a490-8d2aff0e3eb7 shw.json -> sh/shw.json), fetched only when Trucks or Scorecard opens. Refresh: the 9:35am CT daily refresh task, step 6c (added 12/9 23:48), copies it to the preview every weekday, and to the live dashboard once live has sh/shw.json (after the swap); it skips and pushes if shw.json is more than 2 days old.
  - Trucks columns: BOL (shown), PL, Rcpt from the Superhighway (✓ / ? review / ✗ bad, "due", red Nd past due after 1 bd, n/a lane not tracked), IF and IR from NSX (past due after 1 bd). Invoice column and the DOCX columns removed (DOCX feed kept in the data split, unread).
  - Click a TO: documents, document check with exception email drafts, NetSuite vs paperwork with editable push quantities, Approve for NetSuite (editors only).
  - Paperwork view (Trucks | Line items | Paperwork): Superhighway tiles, missing by site with Draft request / open thread, documents by TO (open, ready to push, flagged, incomplete, all), window, site and document filters; search box on every view.
  - Scorecard: Paperwork by site (completeness, on time, packing lists, receipts, request) plus sources and rules.
  - Push approvals moved to the dashboard db: pushes/<TO> (rule read view, write admin, declared on the preview). The Superhighway's two old approvals were both cancelled, nothing to migrate. Whoever posts approved pushes to NetSuite must read the dashboard's pushes collection now. At swap: declare the pushes rule on live too.
  - Data split (other session, 12/9): build = join the preview, ship_patch delta, imd_split with --registry, guard (dashboard_guard_shipments.py + imd_join.py + imd_split.py beside it), publish index.html only.
- Production runs Scorecard: OTIF once, at the top.
- FG to FCs Summary: Delivering today + open-loads status bar only (Live loads, Late or stale, Delivering in 7 days, NetSuite owed tiles removed).
- Open: team-locked views (asked Derek which teams and what each sees); FG-by-lot inventory view (proposal below).

## How loads are classified (catOf in the SHIP block)
1. Production runs: load's run is in RULES.runs, or any of its TOs is tagged to a run in NetSuite.
2. FG to retail: empty for now (no feed).
3. Purchase orders: open PO by ETA (DOCK), or an Owlery order with an LT#### reference and no TO.
4. FG to fulfillment centers: destination is an FC other than BMC, and the origin is a co-man or another FC. FC and co-man lists = Chuck's FG query location ids (FCs 17,21,71,176,18,19,20,29,24,159,143,82,47,45: RealCold, ColdTrack, Summit Cold, BMC, Envision, Core X, Roadtex; co-mans 1,2,32,10,126,164,57,180,121,125).
5. Everything else = Other (raw-material moves not tied to a run, samples, events): counted in All shipments > Trucks only.
- Live = not delivered, or any TO on the load not G/H in NetSuite (NSX status, else NS). Archived = delivered and every TO G/H (or no TO). Production runs keep the run rule: finished runs are archived.

## NSX block (new data, refresh daily)
- `NSX = {asof, to:{TO:{s:statusLetter, l:[[item,spec,qty,rcv,pallets,packs]], f:[[IF#,trandate,created]], r:[[IR#,...]]}}}` for every TO on a load (12/9: 519 TOs, 910 lines, 724 IF/IR). Snapshot: preview artifact file build/nsx.json.txt (12/9).
- Queries: TO lines (BUILTIN.DF(tl.item), custcol_ccc_spec_id, quantity, quantityshiprecv, custcol_ccc_of_pallets, custcol_ccc_of_packs, t.status) and IF/IR docs (BUILTIN.DF(tl.createdfrom) LIKE 'Transfer Order #TO%') for the TO list, parsed by script (strip thousands commas).
- Swap checklist adds: dashboard_restore.py DATA += LAGX, NSX; live guard += NSX, whKpiHTML, LINE_COLS checks; declare `downloads` + db rules on live before publishing.

## FG by lot (proposal, not built)
- Produced: production run = outsourced PO LT#### → Work Order (line createdfrom "Purchase Order #LT####") → Assembly Build at the co-man location, lots via inventoryassignment (item category 4).
- Pulled: TO Item Fulfillments from the co-man with lots via inventoryassignment.
- Remaining per run/lot = produced − pulled; NetSuite on-hand (inventorybalance) at the co-man = burden on the co-man. "Run fully pulled" when remaining = 0 on every lot.

## Piping still needed (per category)
- FG to retail: no outbound retail sales-order loads in Owlery's report or API pull (only SO returns, RMAs, a demo). Needs a feed: Owlery SO loads if booked there, or NetSuite SO + customer pickup schedule.
- All categories: on time is vs Owlery's current scheduled delivery; Owlery overwrites it on reschedule. Needs a first-scheduled baseline per load (daily refresh keeps the first date it saw).
- OTIF (in full) for FG/PO/retail: NSX now has shipped vs received per TO line; PO receipts still need pulling.
- PO loads: no pallet counts yet, so their handling cost is left out of actuals.
- LAGX (FG, manufacturing, retail posting lag) and NSX must be refreshed with RMLAG every daily refresh: Chuck's queries fg_hist, fg_site_90d, mfg_hist, mfg_site_90d, so_hist, so_site_90d (his artifact Q5oiG5yGeZLfKth7PEWtRM, datasets collection), written by script into the LAGX block.
- Cost forecast and rate cards for every warehouse beyond UNIS.

## Files
- claude/ship_patch.py + claude/ship_block.js: apply on top of the live page (`python3 ship_patch.py index.html ship_block.js lagx.json out.html nsx.json`), idempotent. Branch guard: claude/dashboard_guard_shipments.py.
- Swap to live = run ship_patch on a FRESH read of live (keeps today's data), declare downloads + db rules, guard (SHIP, LAGX, NSX checks), Playwright, publish patch mode, change-log post.
