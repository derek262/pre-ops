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

## Layout A: master page + tabs (Derek 12/20, picked from A/B/C)
- **Design goal:** an operating system for the network (the Foundry idea). One set of objects (run, TO, load, material, warehouse, carrier, document, person) that every view reads, actions on those objects, and a master page that is the common operating picture.
- **Mass visualization, first principles:** every area answers its core question as a chart first, list second. A run is ready when its materials are at the co-man by drop-dead. So Home shows, in order:
  1. Production runs timeline: each TO at its drop date against drop-dead and build.
  2. Raw material coverage per run.
  3. IF/IR to post, by age.
  4. Trucks by day.
  5. Network lanes heat matrix.
  6. Pallets by warehouse.
  7. Needs action.

  Every mark is clickable and lands on the same TO, run or lane. Every chart has hover detail and a "Show as table" view. Status colors are used only for state.
- **Tab order and contents follow Inventory Movement v2** (Summary, Raw materials, Trucks, Warehouses, Scorecard, Logistics, Rules). Paperwork comes after Warehouses. Final order:
  - Home
  - Raw materials
  - Trucks & IF/IR
  - Warehouses
  - Paperwork
  - Scorecard
  - Runs & checklist
  - Rules & data
- **Inside each tab:** it leads with "Needs action here", then what v2 put first in that tab, then the module sections.
- **Record pages** (run, TO, site, person) group every module's sections into sub-tabs by area. A record is the same page wherever you click it.
- **Header (Derek 12/20):** one line only: name, as-of, search and one Filters button (site and module filters in a drop-down). No by-person views: no owner filter, no owner chart, no people in search.
- **No side queue rail.** The queue lives on Home and on each tab's "Needs action here". Tab badges count urgent items.
- **A new feature** goes into a tab or Home as a chart or section, never a new artifact.

## Build order (each step ships behind the guard, patch publish)
1. `ops/data/TO.json`: one joined TO feed from the shared pulls, registered in v2's feed registry; parity against the current blocks.
2. The surface: queue + centre pane + search, with the run and TO objects first (they replace the Production runs and Shipments screens).
3. Paperwork and close-out as fields and queue items on the TO object (Super Highway and close-out pages retired after parity).
4. The warehouse object (UNIS week/month datasets and forecast engine output as feeds).
5. Work Board tasks in the queue; the person object.
6. Publish to the org-shared IMD slug (54a6e8ec) per `dashboards/inventory-movement-v2/build/MERGE_SPLIT.md.txt`; old artifacts get a one-line pointer, nothing deleted without Derek.
