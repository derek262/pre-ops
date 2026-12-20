# PRE Ops: one app (Derek 12/20)

Goal: one software-like experience, not a window onto other dashboards. The tab-per-app shell (`apps/shell`, step 3) is retired as a direction: it stays unpublished-to-others and gets no more work.

## Spine: the Transfer Order
Every artifact is a lens on the same objects. One record per TO, built once per refresh from the shared pulls:
- NetSuite header, lines, IF/IR docs, owner (`ns.*`, `owners.py`)
- Ship signal: UNIS DN, Summit, ASMB REC# (`ship_merge.py`)
- Load: Owlery load, carrier, appointment, tracking (`owlery.*`, TRK, DOCK)
- Paperwork: Super Highway BOL/POD/COA state
- Close-out: IF/IR backlog state and age (close-out tracker)
- Run: the production run the TO feeds (RULES.runs, runmap)
Runs, warehouses, lanes and people are rollups of TO records, never separate copies.

## Views (one nav, one design, one search, one TO detail panel)
| View | Absorbs | Answers |
|---|---|---|
| Today (home) | Not-updated flag, short watch, SH follow-ups, close-out aging | What needs action now, ranked |
| Runs | IMD v2 Production runs, OTIF, logistics checklist | Is each run covered, what's at risk |
| Shipments | IMD v2 Shipments, Dock plan, Tracking | What is moving, late, or unbooked |
| Warehouses | UNIS This Week, UNIS Month View, Warehouse Forecast, UNISFC | Pallets in/out per site, week and month |
| Paperwork & close-out | Super Highway board, Close-Out Tracker | Which TOs lack docs or IF/IR |
| My work | Work Board | Derek's tasks, linked to the TOs and runs they touch |
Clicking a TO anywhere opens the same detail panel with every source above. Owners and run tags filter every view.

## Build order (each step ships behind the guard, patch publish)
1. `ops/data/TO.json`: one joined TO feed from the shared pulls, registered in v2's feed registry; parity against the current blocks.
2. TO detail panel + global search in the v2 page; Runs and Shipments views read TO.json.
3. Paperwork & close-out view (Super Highway + close-out logic moved in as feeds, their pages retired after parity).
4. Warehouses view (UNIS week/month datasets + forecast engine output as feeds).
5. Today view, then My work.
6. Publish to the org-shared IMD slug (54a6e8ec) per `dashboards/inventory-movement-v2/build/MERGE_SPLIT.md.txt`; old artifacts get a one-line pointer, nothing deleted without Derek.
