# Production Readiness Dashboard: digestion and display changes (12/1/2026)

Owner: Derek Schmaeling. Purpose of this file: a regression guard. If any behaviour below stops working, compare against this list first. Related: `claude/dashboard_daily_refresh.md` (pipeline), `claude/LT5135_LT5179_run_state.md` (runs), scheduled task `PRE Dashboard | Daily refresh | Weekdays 7:12am CT` (trig_01EbnfaQEzaeGv8ux2Z5E8Ay).

Live artifact: https://claude.ai/artifact/BTHXaTha2T4wqWrq4ZaaLB (version 31 after the 12/1 changes; 12/2 added ASMB REC# email intake).

## 1. Rules Derek set (do not change without him)

1. Skip the per-run Excel on a first /pre-run. Go straight to the dashboard with all items and ideal TOs. Do not change the /production-run-email skill.
2. Owlery 6am report column L = Actual Delivery. If it is filled and Load Status is still Open, the load counts as Delivered, using the actual date.
3. UNIS shipped comes from the Daily Shipping Report tab of the UNIS nightly workbook in Drive (via inventory-lookup-gdrive). No WISE login is needed. WISE is dropped from the daily steps.
4. Summit shipped comes from the Summit InventoryHistory file (TRANSACTION TYPE = Shipped Order).
5. EARLIEST-DATE RULE: ship date = earliest of Owlery pickup, UNIS shipped, Summit shipped, Nulogy outbound ship. Delivered date = earliest of Owlery delivered date and Nulogy ASMB receipt date.
6. A truck already delayed at least a day versus its original plan (example TO5160) gets its own amber colour and a key swatch.
7. Never type or store any Nulogy or WISE password. Nulogy is used only from Derek's own signed-in Chrome, in a session where he is present. The WISE password was pasted in chat once on 12/1, so he should rotate it. It is not stored anywhere.

## 2. Files changed (on Derek's computer, `Deficit Dashboard/dashboard_tools/`)

- `refresh_dashboard.py` (backup: `refresh_dashboard.py.bak`):
  - New `iso()` accepts both `YYYY-MM-DD HH:MM` (new report) and `M/D/YYYY` (legacy).
  - New `_row()` reads the new 6am schema (Order Number, Order Reference Numbers, Load Status, Scheduled/Actual Pickup, Scheduled/Actual Delivery) and the legacy All-loads schema. For the new schema: pickup = Actual Pickup else Scheduled Pickup; drop = Actual Delivery else Scheduled Delivery; if Actual Delivery is filled and status is Open, status becomes Delivered and `auto=True`.
  - New `--ship ship.json` argument. NSD gets `ad`, `auto`, `wh` (warehouse signals).
  - Earliest-date block just before `owl=`: ship = min(Owlery pickup, UNIS shipped, Summit shipped, Nulogy out); owl = min(Owlery delivered date when Delivered or Invoiced, Nulogy in); drop = owl or drop.
  - Trandate fallback fixed in the 12/1 refresh (section 9).
- `ship_signals.py` (new): `python3 ship_signals.py --unis unis.txt --summit summit.txt --nulogy nulogy_YYYY-MM-DD.json --out ship.json`.
  - UNIS: sheet `Outbound Schedule Report` (PLANNED, PICKED, PACKED, LOADED) and sheet `Daily Shipping Report` (SHIPPED, ShippedDate, ShippedTime, carrier, pallets, weight, ReferenceNo = TO). Shipping Report wins.
  - Summit: rows where TRANSACTION TYPE = Shipped Order, TO from REFERENCE 1/2, date from effective date, quantity from net weight.
  - Nulogy: merges `{"out":{TO:date},"in":{TO:date}}`.
  - Output shape: `{TO:{unis:{dn,status,shipped,at,carrier,ship_cs,plt,lb}, summit:{shipped,qty}, nulogy:{out,in}}}`.
- `nulogy_2026-12-01.json` (new): earliest ship date per TO (outbound report, 36 TOs) and earliest receipt date per TO (inbound report). Regenerate from the Nulogy CSVs in Drive.

## 3. Dashboard changes (published as v26 to v29)

- v26 click-to-set truck status (admin only). Shared via the `db` capability, collection `truckStatus`, doc id = TO, `{st:'planned'|'transit'|'delivered', at}`. NetSuite received/closed always wins. A manual override never counts as received material. Rules `[{path:"truckStatus",read:"view",write:"admin"}]` plus the `user` capability.
- v27/28: `EXT.orig` map of original planned drop dates (TO5158 to 5160 = 11/25, TO5161 to 5164 = 11/30, TO5165 to 5167 and TO5183 = 12/1). Card shows amber "delayed from m/d" when current drop is later and the truck is not delivered and not already red. Key swatch `.k-watch`: "Delayed at least a day vs original plan". Cards also show "Owlery actual delivery … (load was still Open, treated as Delivered)" and "UNIS <status>" and "Summit shipped <date>".
- v29: card line "ASMB (Nulogy) shipped <date> received <date>".
- Publishing tip: the 7:12 refresh publishes too. If a publish is refused as "not built on the live version", read the live artifact and re-apply these edits onto it. Never overwrite it with an older file.

## 4. Drive structure (shared drive Inventory Ops, folder `Inbound outbound recipes Daily`, id 1COV2A26EhYHzXjqPAw41do5nSSNelJSV)

Mirrors Inventory Reports (id 1ajMZFJVgxYbobIG42BoxXpJ_SF9GKkfO):
- `By Date` (1Xpadf3CffTW7H15XV2z0n7wWO2RATry_) with `yyyy.mm.dd` subfolders, then a site folder. Today: `2026.12.01/ASMB` holds the two Nulogy CSVs.
- `By Site` (14QP8VzrQxWI4AN_9ZSrHJbDX2qSpEV7D) with 12 site folders: Summit, UNIS, ASMB, Long Grove, Turkey Hill, Hershey, Tandem, DSW, MTB, FL, BMC, Nellson. `ASMB/2026.12.01` holds the same two CSVs.
- `Master Inventory` (1-F6jn08Xk9Nav3VP4oRBcGv-TTQA4OTT).
- File names: `ASMB_2026.12.01_1035_Nulogy Shipment Item Report.csv` and `…Receipt Item Report.csv`.

## 5. Nulogy daily steps (attended only)

1. Chrome must be signed in to Nulogy (Assemblers Inc - McCook customer portal, app.nulogy.net). The sign-in is Derek's.
2. Bookmarks > Outbound_Report_Linus Technology Inc (Shipment Item Report) and Inbound_Report (Receipt Item Report). The bookmark date range is stale (July), so set the last 7 days, or open the report URL with `from_threshold`/`to_threshold`. Remove the "Item Customer name" filter (and the `item_customer_name` column on the inbound report) if it errors as invalid; this portal holds only David Protein data. Click Generate Report, wait about 20 seconds, then Export (CSV).
3. CSVs land in Downloads (`Shipment Item (N).csv`, `Receipt Item (N).csv`). Upload both to `By Date/yyyy.mm.dd/ASMB` and `By Site/ASMB/yyyy.mm.dd`. Rebuild `nulogy_<date>.json` (earliest `Actual ship date` and `Received at` per TO, TOs regexed from the reference fields).
4. The 7:12am scheduled task never signs in. It uses the latest `nulogy_*.json` and states its date as possibly stale.

## 6. Scheduled task prompt (updated 12/1)

Step 3: new Owlery schema and column L rule. Step 3b: UNIS Daily Shipping Report, Summit InventoryHistory, Nulogy json, earliest-date rule, `ship_signals.py` then `--ship ship.json`. Step 5: `EXT.orig` carried forward, never overwritten. Step 8: no sign-ins or passwords. Summary must name auto-Delivered TOs, UNIS/Summit/Nulogy counts and the Nulogy file date.

## 7. Regression checklist (after any refresh)

- Trucks tab key shows the amber "Delayed" swatch; TO5160 shows "delayed from 11/25".
- TO5158, TO5159, TO5163, TO5164 and TO5169 (Open in Owlery with Actual Delivery filled on 12/1 data) show Delivered.
- TO5158, TO5159, TO5163, TO5164, TO5166 and TO5173 show UNIS SHIPPED 11/30; TO5183 shows LOADED.
- NSD entries carry `ad`, `auto` and `wh`.
- No page errors in the Playwright check; click-to-set status still works for admins.
- Nothing in any prompt, file or memory contains a password.

## 8. Open items

Stale runs in the device `runmap.json`; Gmail draft with TO5183 wording; PK0328 trays PO; stale inventory check in the daily refresh; Derek's definition of "delayed" (assumed: current drop later than original plan); the "claude skills" ASMB links in #david-logistics not located (local synced asmb-outbound and asmb-inbound-receipts used); save only the /pre-run skill-edit card, not the email-skill card.

## 9. 12/1 status refresh (artifact v30) and fixes found by it

First full refresh with the new rules (no Nulogy rerun; used nulogy_2026-12-01.json). Result: column L, UNIS, Summit and Nulogy signals all flow into the dashboard.

Fixes made during the refresh (all in the Deficit Dashboard files and the live dashboard):
- `refresh_dashboard.py` reads the Owlery CSV as `utf-8-sig`. The 6am report starts with a BOM, which broke the first column (Order Number), so no TO matched and column L never fired. Keep this.
- Trandate fallback fixed: ship/drop now default to the TO trandate only when no Owlery pickup, no IF and no warehouse ship signal exist. Before, the 11/23 trandate beat a real UNIS shipped date (TO5166 showed ship 11/23).
- Dashboard engine `toState()`: a UNIS, Summit or Nulogy ship signal on or before today counts as picked, so a truck with no Owlery load (TO5166) shows In transit and "post IF" instead of Planned.
- EXT.osr and EXT.to DN statuses are overwritten from the UNIS nightly Daily Shipping Report (TO5158, 5159, 5163, 5164, 5166, 5173 now SHIPPED). Cards no longer show "UNIS PLANNED" next to "UNIS SHIPPED".
- `e` (header employee) is merged back into NS after the script run, as the script does not write it. Keep the merge in every refresh.
- Publish fragment: from the LAST `<title>` to the last `</body>` of the output file (the artifact file carries the wrapper twice).

Checks on the v30 run: no page errors, no NaN/undefined, no overflow on any tab, amber key present, TO5158/5159/5160/5163/5164 Delivered via Owlery column L, TO5162/5184 delivered via Nulogy receipt, TO5183 shows UNIS LOADED.

Data conflict to watch: TO5160 has Owlery Actual Delivery 11/30 14:00 (so Delivered) but the UNIS report still shows its DN as PICKED, not SHIPPED. NetSuite has no IF yet for TO5158-5167.

## 10. v31 (12/1): slimmer cards, click-to-cycle status, Backend tab, Rules sources

Derek's requests, all built into the page (the daily refresh carries them forward; do not change the page code unless he asks):
- Truck card cut to what is needed: truck and run, state, ONE evidence line ("UNIS shipped 11/30 · ASMB received 11/30 · Owlery delivered 11/30"), pallets and pounds, "Post IF" / "Post IR" only when one is owed. Route, DN and carrier moved inside Contents. Removed: "load was still Open" note, NS code, IF 0 / IR 0 counts.
- Status override: the three-button panel is gone. An admin clicks the card to cycle Planned, In transit, Delivered, then back to the source status (override removed). Key text says so. Cards carry data-cur and data-src for this.
- TMS clean-up tab renamed Backend and pushed to the far right. It holds: Data feeds (EXT.feeds, with as-of), TO owners (moved off the Scorecard; still feeds the Truck Execution Board OWNERS block), and the TMS clean-up table. Scorecard no longer shows TO owners.
- Rules tab: new "How a truck's dates and status are decided" table (ship date, delivered date, column L, shipped signal, UNIS status, delayed amber, status override, card lines) and "Where the data comes from" table (from EXT.feeds). Audit data-sources row for UNIS status updated.
- EXT.feeds is a new hand-kept list in EXT. The daily refresh updates the as-of dates (scheduled prompt step 5c).

Open question logged: inbound check. Today only the Nulogy receipt DATE per TO is digested. Receipt Item CSV also has item, lot, base quantity and expected quantity, so a received-vs-shipped check (quantity and item) is buildable. Not built.

## 11. ASMB receipt emails (12/2): the "assemblers bot"

Why ASMB receipts did not update on their own: the dashboard never read ASMB's automatic "Linus tech REC#nnnnnnn PO#TOxxxx" receipt emails, and the Nulogy feed needs Derek's signed-in Chrome, so it is stale between attended sessions.

Fix: the 7:12 scheduled task (step 3c) now searches Gmail `from:assemblers.com subject:"REC#" newer_than:5d`, parses the TO after PO#, uses the email's sent date (America/Chicago) as the receipt date, writes `asmbrec.json` ({"TO5161":"2026-12-01"}) and passes `--asmbrec asmbrec.json` to `ship_signals.py`. That sets `nulogy.in` (earliest date wins), so the card shows "ASMB received <date>" and the earliest-date rule for delivered applies. EXT.feeds gets a row "ASMB receipt emails (REC#)".
- These emails do NOT make material Received on the Raw materials tab. That still needs the NetSuite IR and a closed TO.
- REC# emails seen 12/2: TO5158, 5161, 5162, 5163, 5167, 5183, 5184, TO3457.
- Draft to Karen Garcia (cc Pedro, mccooklog, freight@) asking ASMB to auto-send the Nulogy Shipment Item and Receipt Item reports daily by 6:00 AM CT is in Gmail, unsent. Once those arrive daily, ingest them like the Nulogy CSVs.

## 12. Co-man checklist on the run Summary (12/2, artifact v37)

Derek asked for a checklist for the co-man each run delivers to, from that co-man's workflow, so he can operate from the dashboard. Built into the page (carry it forward; do not change the page code unless he asks):
- Single-run Summary now shows "Co-man checklist: <co-man>" under the run header. Data block `CHK` (TH from the turkey-hill skill, ASMB from assemblers, IDM from idaho-workflow) in three groups: Plan, Post and book, Move and receive. Runs whose co-man has no CHK entry show "No workflow checklist for this co-man yet" (HS 12/7 Hershey is not on the dashboard yet).
- Ticks are shared through db collection `runChecklist` (doc id = run key + item id, admin writes, everyone reads). Capabilities declared on publish: db rules truckStatus + runChecklist, plus user. Keep both rules on every republish or ticks stop saving.
- Right-hand tags (TOs in NetSuite, DNs, IF, IR) are computed from NSD/EXT. They never tick a box.
- To change an item, edit CHK in the page; to add a co-man, add a CHK key and a CONAME entry.
