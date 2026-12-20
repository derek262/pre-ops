# PRE Ops: one app (Derek 12/20)

## The base is Inventory Movement v2, exactly (Derek 12/20, final)
- Derek rejected the custom redesign (v3: master page, tabs, charts): "pull the v2 design exactly with how it was ... we can build from there". The published page is v2's page code and layout, unchanged, refreshed with today's data.
- Never redesign the UI wholesale again. Add a feature into the v2 tab where v2 would show it, in v2's own components and styles, as a small patch at a fixed anchor (`apps/ops/v2/*`, applied by `apps/ops/v2_build.py`, which fails if an anchor moves).
- Added so far:
  - Production runs timeline on the Summary front page and in the Production runs view: each run's trucks at their delivery dates against drop-dead and build, using v2's truck states and colors. Derek liked this.
- Feature library: the v3 code (`apps/ops/index.html`, `mods/`, `feeds/`, `checks/`) holds the functionality Derek liked: work queue, record pages, IF/IR aging, lanes, Super Highway actions, scorecard, materials, checklist boards. Port pieces into v2 one at a time, on his say-so.
- Build: IMD v1 build, then `python3 apps/ops/v2_build.py --v1 out/imd-v1/index.html --out out/ops`, then `python3 tools/publish_gate.py ops out/ops`. The gate runs `tools/ops_v2_guard.py`: v2's guard, then every tab in a browser at 1440 and 400 px. Publish in patch mode.
- Data: v2's shared feeds (NS, NSD, DOCK, TRK, OWLAPI, SNAP, BASE, EXT, MAILEV, RMLAG, OWNERS_TBL, NSASOF) and RULES.runs come from today's v1 build. v2-only feeds (UNISFC, CAL, GENEVA, LAGX, DOCX, NSX) are carried as v2 has them (12/10) until their pulls are ported.

## History (superseded designs, kept for reference)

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
