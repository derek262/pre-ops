# materials: raw material coverage (IMD v1/v2 Raw materials) in PRE Ops

Module files: `apps/ops/mods/materials.js`, `apps/ops/feeds/materials.py`, `apps/ops/checks/materials.py`.
The feed is the old page's logic line for line (owlRows, buildModel loads/cls/run, toState, matTos, _others, matLines,
materials, matDev, matSection, regKeys/runFinished/scopeKeys, rmLagHTML stats). The manual truck status rule of the old
`toState` (MAN) runs in the browser (`cov()` in mods/materials.js) because the status is shared state: it reads the
trucks module's store (`OPS.store('trucks')`, key `st_<lead TO>`, the same key trucks.js writes).

`checks/materials.py` (run by `tools/ops_guard.py`) loads `out/imd-v1/index.html` (12/20 refresh) in headless Chromium
and compares on the same day's data, failing the guard on any difference:
- every run x ingredient: target, ordered, received, in transit, pending, the five flags, and ingredient order;
- the run list (`regKeys`), the global-view runs (`scopeKeys`), unverified TO counts;
- "Ingredients off plan" per run (count, total, top 3 names) and for the global view (`matDev` over `scopeKeys`);
- "Held up by material" rows the old Trucks tab shows for each run (12 runs);
- the posting lag for each type (All, TO IF, TO IR, PO IR): headline, the six tiles with their change from the prior
  month, the month table and the sites table, cell by cell;
- manual truck status: sets the same statuses on both pages (old `MAN.ov`; PRE Ops trucks store) and compares every run
  x ingredient again. The statuses tried are a pending TO set to in transit, a pending TO set to delivered, an in-transit
  TO set to planned, a received TO set to planned (NetSuite must win) and a closed-no-IR TO set to delivered;
- that IMD v2's coverage, toState, matSection, matDev, deviationHTML and rmLagHTML code is byte-identical to v1's.
Tamper tests: changing one coverage number by 5, one lag cell by 1, or the manual rule (delivered counted as pending)
each make the check fail.

| Feature | Old page and where | New location | Status | How it was checked (12/20 data) |
|---|---|---|---|---|
| Coverage per run per ingredient: planned (or ordered), received, in transit, pending shipment, coverage bar | v1/v2 Raw materials tab (run view), `materialsTab`/`materials()` | Run object, "Raw materials coverage" section; replaces the core's "plan vs TO lines" in the same place. Adds a "Not covered" quantity column | in | 200/200 rows equal to the old JS. Rendered tables read back with Playwright on all 12 runs: every cell equal to the old tab's cells (e.g. Nellson ONT Collagen 109,808 / 38,669 / 67,923 / —) |
| Status flags (Fully covered, Partially covered, In transit, Pending shipment, Not covered; NA without a plan) | same, `r.flags`, `MAT` | Status pills per row | in | flags equal on all 200 rows; Not covered per run: Nellson ONT 1, IDM 1, HS 6, LT5099 14, LT5100 11, LT5180 1 |
| Status filter buttons with counts (All ingredients N, each status) | same, `S.matF` | Chips on the run section | in | chip labels read back on all 12 runs equal the old buttons (e.g. Nellson ONT: All 18, Fully 0, Partially 1, In transit 18, Pending 7, Not covered 1) |
| Shared and split TOs between runs (EXT.shared by plan, EXT.split) | `matLines`, `_others` | Same numbers; the row's TO list and the TO object say "split between runs" | in | TO5160/5305/5307/5313 shares inside the 200-row match |
| Requirement from plan (BASE.req), from BASE.to when only a truck plan exists, else ordered | `materials()` | Same | in | anyPlan equal for all 12 runs |
| EXT.extra (Barchemy TO3408-3410) counted as pending | `materials()` | Same, labelled "Pending, tracked outside NetSuite run tags" | in | LT5179 High Protein Midnight Chunks equal |
| Closed in NetSuite with no IF/IR not counted as received | `materials()` unver | Note under the table naming the TOs (linked when they are NetSuite TOs) | in | counts equal: HS 2, LT5099 2, LT5100 1, others 0 |
| Manual truck status moves a TO between pending and in transit (NetSuite received wins) | `toState` + MAN (`manOf`, `setMan`, shared db) | Applied in `cov()` from the trucks module's shared status (set on the TO or truck); the TO line says "manual truck status by <name>, <time>" | in | check: 5 statuses set on both pages, all rows equal; it moved trn on the old page. Integration: in a materials+trucks build, clicking the trucks "In transit" chip on TO3747 moved Nellson ONT in transit 136,112 -> 186,737 |
| Notes: "Covered = received in NetSuite", "What Not covered means", "Requirement is the quantity ordered", units | `materialsTab` | Run section lede and "How coverage is counted" | in | text copied from the page by the feed (`_js_str`), not retyped |
| Ingredients off plan, run view (count of total, top 3 with +/−, "Every ingredient ... matches the plan", NA without plan) | v1/v2 Scorecard run view, `deviationHTML` / `matDev` | Run section "Ingredients off plan" with the full list behind "All N", names link to the material | in | count, total and top 3 names equal for all 12 runs (LT5181 6 of 19: Collagen +39,089, Acid Casein +19,345, Glycerin +2,800) |
| Ingredients off plan, global view (all runs in view, "Based on X of Y runs") | v1/v2 Scorecard global, `deviationHTML(M, scopeKeys)` | Network object "Ingredients off plan", with every row by run | in | 24 of 117, top 3 Gold RV +68,500, Collagen +39,089, Gold SPB +27,000: equal |
| Held up by material: EXT.blocked rows for the run, then UNIS items short of stock (avail < need), with the stock check source | v1/v2 Trucks tab, `matSection` (run and global) | Run section (that run's rows), network object (all rows, runs linked; a run not on the run list is labelled) and queue items | in, better | rows equal on all 12 runs (LT5182: UNIS-12 / TO3728; 0 UNIS short). TO numbers in the text link to the TO |
| PO that fills demand on a held-up row | `matSection` (planner's PO text) | Same text plus what NetSuite's open-PO pull says today (status, ETA, open qty, location; "open, not received") | in, better | 12/20: LT5207 Actus Pending Receipt, ETA 12/28, 42,329 open at UNIS - Chicago; LT4988 not in open POs due 12/6-1/13 |
| PO that fills a UNIS short item | `matSection` (showed NA: no connector) | "PO lookup needs a NetSuite PO-lines-by-item pull (not pulled yet)" | dropped until the pull exists | the old page showed NA too; ns.dock_open_pos has no item, so it cannot be matched |
| UNIS stock check numbers (needed, available, on hand, allocated, hold, incoming) | EXT.mat (the old page showed only short rows) | Network object and the UNIS site object, 11/23 as-of shown as not today; plus "Available now" and "Incoming now" from today's UNIS Current Inventory Report (same codes, lots added up) | in, better | 15 rows from EXT.mat; 12/20 nightly: e.g. FC2051 available 2, incoming 79. "Short" keeps the old rule on the old date only (need is 11/23 demand) |
| Raw material posting lag: headline, provisional/final, 6 tiles with change vs prior month, trend chart, month table, sites last 90 days, type filter, KPI definition | v1/v2 Scorecard global, `rmLagHTML` | Network object; each site's rows also on its site object (site links) | in | all four types: headline, tiles, month table and sites table equal cell by cell (All Nov 2026 37% / median 4, 747 records −40 from October's 787). Chart ported from the old SVG code; definition text copied by script |
| Queue: shortages the old page flags | Red "Not covered" pill; Held up by material rows; UNIS short | Queue items (group runs), only for runs on the old run list inside the core's live window | in | 12/20: "LT5182 · 1/11: held up by material" (sev 69), "Nellson ONT · 12/14: 1 ingredient not covered" (sev 55, built 12/18) |
| Material objects (#material-<slug>) | none (new; Derek 12/8 row 27 "Products view") | Every run needing or carrying it, totals, every NetSuite TO carrying it with each run's credited share; linked from run rows, TO Lines, the network list and search | new | 74 materials; Collagen 7 runs, 39 TOs |
| Raw materials network object (#materials-network) | none (new) | Linked from the overview section and search | new | screenshots 1400 and 400 px |
| Shared notes per run x material (who, when) | none (new) | Material object; a saved note shows on the run row. OPS.store('materials') | new | Playwright: note saved and shown escaped with name and time; "(this browser only)" without shared storage |
| Search finds materials | none (new) | Material and network links added above the core's search results | new | "collagen" lists the Collagen material above its 39 TOs |
| IMD v2 Raw materials, Held up by material, Deviation, RM posting lag | v2, same code, data ~12/9 | Same module (v1 parity is v2 parity); PRE Ops uses the 12/20 data | in | check diffs the six v2 code blocks against v1 (identical) |
| Global "Runs" swatch column on the Raw materials tab | `materialsTab` glob | Material object lists every run | in | unreachable on the old page (global hides the tab) |
| CALC block, LAGX (FG, manufacturing, retail posting lag) | UNIS forecast / v2 Scorecard | not in this module | n/a | other modules |
