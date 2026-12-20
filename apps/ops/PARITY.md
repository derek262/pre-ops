# PRE Ops vs IMD v1, IMD v2 and Super Highway: feature parity (12/20, after the swarm)

Every feature was built by one agent and then re-checked by a second, skeptical agent against the old page on the same 12/20 data (old page logic run headless, numbers compared). Each module's own rows, with the numbers compared, are in `parity/<module>.md`; the guard runs each module's `checks/<module>.py` on every build.

| Module | In | Partial | Dropped | Detail |
|---|---|---|---|---|
| backend | 17 | 1 | 0 | [parity/backend.md](parity/backend.md) |
| logistics | 13 | 2 | 0 | [parity/logistics.md](parity/logistics.md) |
| materials | 15 | 0 | 1 | [parity/materials.md](parity/materials.md) |
| scorecard | 22 | 1 | 1 | [parity/scorecard.md](parity/scorecard.md) |
| superhighway | 17 | 2 | 4 | [parity/superhighway.md](parity/superhighway.md) |
| trucks | 15 | 2 | 1 | [parity/trucks.md](parity/trucks.md) |
| warehouses | 19 | 3 | 3 | [parity/warehouses.md](parity/warehouses.md) |
| **Total** | **118** | **11** | **10** | |

The rule stands: an old page is retired only when Derek has used PRE Ops in its place and every row it owns is "in" or a dropped row he accepts.

## Partial and dropped, with the reason
- **backend, partial:** Backend for editors only (LG.can). The clean-up list is visible to everyone, read-only for viewers. Mark fixed, undo and the clean-up queue items are for editors only, through OPS.canWrite (the core already has it), as in the logistics and paperwork modules. In local preview without shared storage it works in this browser only and says so. The old tab also hid the list from non-editors.
- **logistics, partial:** Create board (old page wrote lg/<id>/meta/src + lg/index). 'Copy board data' now copies both records the old homeCreate wrote ({v,engine,data,tokens,file,at} and {id,title,build,src:'db',engine,file}), with ids made unique the same way. Clipboard read back: asmb-lt5181-1215, asmb-lt5182-1215, unis-lt5182-1215. PRE Ops cannot write into the old artifact's db; Claude does that step.
- **logistics, partial:** Board content (trucks, checks, rulings, approval). Fixed real bugs: the module counted mixed lines as 0.2 pallet each (the engine uses ceil(n/5) and only when mix is on), ignored the tray lb and trailer-type overrides, read deliver-by from TARGETP instead of the engine's ssla input, and counted rulings answered without the engine's rule. I copied 41 engine functions from lg/engine-exit.html by script (ENG block, guard-checked) and run them on each board. Compared with the engine page (window.__board) on the same packed board + state in 3 states (full, voided, partial): every truck's trailer, pickup, delivery, pallets, gross and lines match, and so do the KPIs (2 of 2 ready / 32 pallets / 56,240 lb; voided shows 1 of 2 ready, 1 late, 'approval voided'), rulings answered (5/5, 0/5) and approval validity. Read-only: placing trucks, answering rulings and G1 approval stay on the IMD v1 Logistics tab.
- **materials, dropped:** PO that fills a UNIS short item. The old page also showed NA. ns.dock_open_pos has no item column, so it can't be matched. The page shows 'needs a NetSuite PO-lines-by-item pull (not pulled yet)'.
- **scorecard, partial:** Shipments and Live or archived filters (OPS.addFilter cat/life). Apply through inScope everywhere. The core ignores module filters on overview run cards and run queue items, so the module now hides them itself (Shipments=FG to FCs: 6 run cards → 0, 3 run queue items hidden). Queue chip counts still come from the core.
- **scorecard, dropped:** Old-run scoring from HIST (scoreRun). HIST is empty in both old pages, so there is nothing to score.
- **superhighway, partial:** Document filter fSlot (shipping record only / receiving record only). The filters 'Packing list missing' (9) and 'Receipt missing' (30) equal the old page, and the site table has separate packing list and receipt columns. The headline tiles and the completeness table are not recomputed for one document type.
- **superhighway, partial:** Push approval (editors only, duplicate guard, cancel, bulk tie-out approve). Stored in OPS.store('superhighway') as push_<TO>, with who and when. The old artifact's pushes/<TO> db and the fire_trigger auto-start are not connected.
- **superhighway, dropped:** v2 'Approve for NetSuite: update IF/IR' (UPDATE). The newer SH page (12/18) removed it: differences go to an IA at the receiver.
- **superhighway, dropped:** COA slot. There is no COA slot in shw.json or on either old page.
- **superhighway, dropped:** v2 shCls rule (open<=1). Replaced by the newer SH rule: open<1, 24 business hours.
- **superhighway, dropped:** Tabs, tab memory, theme button. Dropped on purpose: one surface with no tabs (Derek 12/20).
- **trucks, partial:** Manual per-truck drop date. TO3717 drop by hand re-runs flags; run build/drop-dead overrides belong to the rules/settings owner
- **trucks, partial:** v2 Every open truck (GTRK) with groups, Needs action, search, line items, CSV. 221 = 221 by load/category/tracker status (pr 26, fc 60, po 40, ot 95); Needs action 123; CSV headers match. BOL/PL/Receipt columns blank (Super Highway owns per-TO paperwork)
- **trucks, dropped:** Truck detail/archive table. empty in the old page (stub; isArch always false)
- **warehouses, partial:** $ formula on schedule cells. Same formula text as v1 ('Receiving, week of Dec 7: 514 pallets x $6.25 = $3,213, plus $4,487 ... = $7,699'). v1's source-cell highlight is not ported
- **warehouses, partial:** UNIS This Week. Rebuilt from 12/20 loads on every site. wk_days/wk_list/trust are blob datasets not in the repo
- **warehouses, partial:** Delivered-load pallets (v2 NSX line pallets). NSX is not in the 12/20 blocks and ns.to_lines has no pallet column; falls back to EXT.to then Owlery items as v2 does, and shows '+N NA'
- **warehouses, dropped:** UNIS Month View datasets actus/cleanup/late_pos/po_delay/flags/wpi/lanes. Only /_blob pointers in apps/unis-month-view/datasets
- **warehouses, dropped:** Drop/SLA input. No warehouse math reads it; owned by the run/scorecard modules
- **warehouses, dropped:** Forecast engine rerun. engine.py inputs are not in the repo; forecast shown as of Dec 7 with a label

## Fixed after the swarm
- The agents found NSD dates cut to 10 characters ('Dec 18, 20') in the ported IMD v1 build (not on the live page). Cause: the Owlery adapter passed raw MCP dates; owlery_api.md requires America/Chicago ISO. Fixed in `shared/adapters.ct` (tested); 0 bad dates now, all module parity checks pass on the corrected data. The modules' own normalizers stay as a safety net.

## What the modules still need (data, core API, owners)
- (backend) A full build (all modules) fails ops_guard only on the logistics module: 'copied block ENG differs from the IMD v1 page'. That is not this module; backend's own check passes in the full build too.
- (backend) The old Rules build-date override also moved truck priority and slack everywhere. In PRE Ops only the warehouses calculator's 'before build' uses it, and only per browser. Making it shared and used by trucks and scorecard is for those modules.
- (backend) The calculator's what-if values are per browser (warehouses module), as on the old page. Keeping a value for everyone still means editing RULES in the IMD v1 build.
- (backend) Other modules' store keys show raw in the cross-module audit (for example ck__...). Giving each module a label hook would make the rows read better.
- (backend) The 12/20 IMD v1 refresh cuts NSD dates to 10 characters, so the refresh script should be fixed at its source. The scorecard and backend modules now each repair the dates themselves.
- (logistics) Core: a way for a module to run an interactive board. The Truck Execution Board engine needs placing, rulings and G1 approval. The board maths is now native (ENG block), but the interactive UI and its live state (in the old artifact's db lg/<id>/board/state) are not in PRE Ops.
- (logistics) Core: show() always sets main.scrollTop = 0 (and scrollIntoView under 900 px), even when it redraws the same object. Every OPS.store snapshot from any module therefore jumps the reader to the top. The logistics module works around this for its own redraws (after() restores the position). A core fix would cover every module.
- (logistics) Core: index() runs once, so object keys added later (boards from a pasted lg/index) cannot be routed. Those are shown inline on the overview instead.
- (logistics) Core/publish: the feed copies x/*.json into <out>/x. apps.json 'ops' publish.files must include x/, or boards fail to load once published.
- (logistics) Data: the board key and lg/index are only in the old IMD v1 artifact's Editors-only db. Old checklist ticks (db runChecklist) and live board state are not readable from the repo.
- (logistics) Derek: confirm the checklist deadline rule (before trucks move = drop-dead minus 9 business days, trucks moving = drop-dead, IR = drop-dead plus 2). Until old ticks are re-entered, live runs show 3-7 past-due items each.
- (logistics) No pulls needed.
- (materials) Core: sections always render below the core content, so after('run') removes the core 'Materials: plan vs TO lines' section by matching its h3 text. A core hook to replace a core section by id would be cleaner.
- (materials) Core: search has no module hook. The module adds its material results by listening on #search and inserting a section after the core's 160ms debounce. A sections.search(query) hook would remove that timing coupling.
- (materials) Core: OPS.redraw() resets the centre pane's scroll to the top. The module saves and restores the scroll position around its own redraws.
- (materials) Cross-module: the manual truck status rule reads OPS.store('trucks') key 'st_<lead TO>'. If trucks.js changes its key format, coverage stops following manual statuses (checks/materials.py would catch this only for the old-page comparison, not a trucks key change).
- (materials) Pull: a NetSuite PO-lines-by-item pull is needed to fill 'PO that fills demand' for UNIS short items (ns.dock_open_pos has headers only).
- (materials) Data: EXT.mat 'needed' is 11/23 demand, and UNIS codes don't map to NetSuite item names, so each material object can't show its UNIS stock. A code-to-item map would allow that and a fresh short check.
- (scorecard) Upstream data bug (highest): the 12/20 IMD v1 refresh truncates NSD dates to 10 chars ('Dec 8, 202') on 117 fields / 45 TOs. The old page scores those trucks late (network 19% vs 44% true on-time). The module repairs and flags them; refresh_dashboard.py should be fixed.
- (scorecard) Core: overview run cards and run queue items ignore OPS.addFilter filters unless owner/site is set. The module hides them via after() plus a MutationObserver on #ql, but the queue chip counts stay unfiltered. A core fix is cleaner.
- (scorecard) Core: an OPS.filterValue(id) API. The module reads the #f_cat / #f_life selects today.
- (scorecard) Pulls not in shared/sources.json: Chuck's posting-lag queries for raw materials (now read from the page's RMLAG block, as of 12/16) and for FG/mfg/retail (only v2 data/LAGX.json, as of 12/9).
- (scorecard) Owlery API carrier is empty on every load. A carrier field in the owlery.loads pull would fill the carrier objects.
- (scorecard) FG to retail has no feed (same as v2): a retail sales-order loads pull is needed.
- (scorecard) Run build-date override (v1 S.ovr.build) is held by the warehouses module and is not shared. If it becomes a shared store, scorecard should read it for fallback SLAs and month-to-date runs.
- (scorecard) Not this module: the trucks module's own guard check fails when built alone (python3 apps/ops/build.py --only trucks then tools/ops_guard.py: 'trucks differ, new only [...]').
- (superhighway) The Super Highway NetSuite push task (trig_01B27U5iz2EVjg1p89Bjt8j2) still reads the old artifact's pushes/<TO> db. To act on approvals made here it must also read mods/superhighway/items push_* and write back status 'pushed' with ifNo/irNo. The page cannot start that run itself because the core has no fire_trigger capability.
- (superhighway) Register shw.json as a shared pull (e.g. 'shw.board'). Until then the feed reads apps/super-highway/shw.json (as of 12/18) and labels it with that date.
- (superhighway) Core: board-only TOs (not in today's NetSuite pull) skip all module filters in OPS.inScope. This module works around it for its own filter only; other modules' filters cannot be applied to them.
- (superhighway) Core: expose the current filter values (st) to modules. This module reads #f_paper, #fOwner and #fSite from the DOM.
- (superhighway) Core search hook: the module still appends 'Paperwork matches' with its own input listener.
- (trucks) ops_guard browser smoke should visit every addObject key (#trucks-all, #trucks-open, #load-*), not only core routes
- (trucks) Core: let a module section sit above core content on the TO object (the truck card currently renders below core sections)
- (trucks) Fresh Site closures (CAL / Big Sheet holiday) pull in shared/sources.json; only v2's 12/9 copy exists
- (trucks) IMD v1 refresh truncates NSD dates to 10 characters ('Dec 21, 20'); the feed normalizes them, but the v1 refresh should be fixed at the source
- (trucks) EXT inputs (rides/split/shared/extra/blocked) are stale hand-kept blocks; they need an owner and a refresh
- (trucks) Run build/drop-dead date overrides (v1 S.ovr) need an owning module (rules/settings)
- (trucks) Super Highway module should expose per-TO BOL/PL/Receipt slot state so the open-trucks CSV can fill those columns
- (warehouses) Dataset blobs for unis-month-view (actus, cleanup, late_pos, po_delay, flags, wpi, lanes) and unis-this-week (wk_days, wk_list, trust), or pulls that produce them
- (warehouses) Pulls ns.unis_open_pos_tos and Vasari run-outs to rerun the UNIS forecast engine instead of showing the Dec 7 block
- (warehouses) NetSuite TO line pallets (v2 NSX) as a pull: pallets on most delivered loads are NA without it
- (warehouses) Rate cards for Summit and the FCs (only UNIS has one, taken from the forecast drivers)
- (warehouses) Core: core site objects exist only for docks in D.sites. Worked around with a module 'wh' object type (#wh-rcl etc.)
- (warehouses) Core: more than one section per module per object kind. Worked around by inserting after #wh-cap in after()
- (warehouses) Core: ops_guard smoke could also open #site-unis, #wh-* and module routes such as dock-day and run dock-plan toggles
