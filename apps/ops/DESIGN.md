# PRE Ops: one app (Derek 12/20)

Goal: one software-like experience, not a window onto other dashboards. The tab-per-app shell (step 3) was deleted 12/20.

v1 live (private): https://claude.ai/artifact/3GaicnaMjugnm4963iqM7c. Build `python3 apps/ops/build.py --date D` after the IMD v1 build; guard `tools/ops_guard.py`; data is `data.json` beside the page. v1 has the queue, network overview, run, TO, site and owner objects, and search. Not in yet: Super Highway paperwork actions, UNIS month/forecast, Work Board tasks.

## Spine: the Transfer Order
Every artifact is a lens on the same objects. One record per TO, built once per refresh from the shared pulls:
- NetSuite header, lines, IF/IR docs, owner (`ns.*`, `owners.py`)
- Ship signal: UNIS DN, Summit, ASMB REC# (`ship_merge.py`)
- Load: Owlery load, carrier, appointment, tracking (`owlery.*`, TRK, DOCK)
- Paperwork: Super Highway BOL/POD/COA state
- Close-out: IF/IR backlog state and age (close-out tracker)
- Run: the production run the TO feeds (RULES.runs, runmap)
Runs, warehouses, lanes and people are rollups of TO records, never separate copies.

## One surface, no tabs
There is no tab bar and no list of pages. The app is one screen that changes with what you are looking at:
- **Left: the work queue.** One ranked list of what needs action now, from every source at once: a run at risk, a TO not shipped, a truck without an appointment, missing BOL/POD, an IF/IR overdue, a warehouse over capacity next week, a Work Board task due. Each item says why it is there and what to do.
- **Centre: the thing you picked.** Pick a queue item, a search result or any name on screen, and the centre shows that object with everything about it in one place:
  - a **run**: coverage per material, every inbound TO with its truck, docs and receipt, the OTIF, and the email to send;
  - a **TO**: NetSuite lines and IF/IR, the load and tracking, the dock appointment, the paperwork state with the push/pull action, the close-out step, the owner;
  - a **warehouse**: pallets in and out this week and month, the forecast, and the TOs and trucks behind each number;
  - a **person**: their open TOs, the oldest ones, and what is blocked on them.
  Every number links to the records behind it, which open in the same centre pane. Nothing opens another app.
- **Top: one search and one filter bar** (run, site, owner, date). The filters apply to the queue and the centre at once.
The old dashboards become data and logic inside this surface: Super Highway is the paperwork state on every TO, the Close-Out Tracker is the close-out step and its queue items, UNIS week/month and the forecast are the warehouse object, and the Work Board is tasks in the same queue linked to their runs and TOs.

## Build order (each step ships behind the guard, patch publish)
1. `ops/data/TO.json`: one joined TO feed from the shared pulls, registered in v2's feed registry; parity against the current blocks.
2. The surface: queue + centre pane + search, with the run and TO objects first (they replace the Production runs and Shipments screens).
3. Paperwork and close-out as fields and queue items on the TO object (Super Highway and close-out pages retired after parity).
4. The warehouse object (UNIS week/month datasets and forecast engine output as feeds).
5. Work Board tasks in the queue; the person object.
6. Publish to the org-shared IMD slug (54a6e8ec) per `dashboards/inventory-movement-v2/build/MERGE_SPLIT.md.txt`; old artifacts get a one-line pointer, nothing deleted without Derek.
