# Inventory Movement Dashboard: Logistics tab (Truck Execution Boards, Editors only)

Built 12/7 evening on Derek's ask: the Truck Execution Boards are no longer separate artifacts. They live in a Logistics tab inside the Material Movement Dashboard (https://claude.ai/artifact/BTHXaTha2T4wqWrq4ZaaLB#logistics), and only Editors of the dashboard (and Derek as owner) can open it. Live since dashboard version 1796689767-0e6c.

## Who sees what
| Person | Logistics tab | Board data |
|---|---|---|
| Owner (Derek) and Editors of the dashboard | Shown | Read and write |
| Viewers (the rest of the org, any invited guests) | Not shown; #logistics in the link falls back to Summary | Refused: db rule `lg` needs Editor to read or write. The board files are AES-256-GCM ciphertext, and the key sits only in db `lg/index` |

"Logistics team" = the people Derek makes Editors of the dashboard. There are no custom groups. Editors can also edit and republish the dashboard, and an Editor could publish looser rules, so the lock is an access rule, not encryption against Editors.

Verified 12/7: db_get and db_list of `lg/*` as view and interact return nothing; a view-level write is refused. In the viewer check, a Viewer gets 7 tabs and no Logistics, an Editor gets the tab and every board.

## How it is built
- Engine block between `/* ===== LG:start` and `/* ===== LG:end ===== */` in index.html, plus a `#lg` host div beside `#view` and a `logistics` entry in TABS. `render()` hides `#view` on this tab and never rebuilds the board frames, so a db snapshot re-render does not reload a board. Patch script: `claude/lg_dashboard_patch.py in.html out.html` (anchors must match once, else it stops). Re-run it only if an engine rebuild ever drops the LG block.
- Each board = an artifact file `x/<random>.json` = AES-256-GCM over gzip({html, seed}), additional data = run id. Packer: `claude/lg_pack.py` (pack, unpack, newkey). Board HTML runs unchanged in a same-origin frame (`srcdoc`). A shim maps the board's `window.claude.use('db')` to db paths `lg/<run>/<board path>` (e.g. `lg/ont/board/state`). `use('comments')` returns null, because comments on the org-shared dashboard would be visible to every viewer, so the board falls back to "say go in chat".
- db `lg/index` (Editors only) = `{key, runs:[{id, title, file, build, legacy}]}`. The tab lists runs from it: future builds first, by build date; past builds greyed.
- seed: the first time an Editor opens a board whose state doc is missing, the tab writes the seed (the legacy board's saved plan and approval) to db. All 7 seeded in Derek's browser 12/7 19:31 ET (db holds 7 board-state docs).
- Board writes are copied into the page realm (`lgCopy`) before db sees them: the db API refuses objects built in the frame's realm (found in testing: "Not saved").
- The daily refresh needs no change: it swaps data blocks only, and publish_version keeps the `x/` files. Never publish the dashboard with publish_files `mode: replace` without listing the `x/` files, or the boards disappear (state stays in db).

## Runs moved 12/7 (legacy artifacts now carry a "moved" banner; changes there are not used)
| id | Run | Legacy board | State at move |
|---|---|---|---|
| ont | Nellson ONT exit · 12/14 | KLL6D2MANfboU1B8C6MXyQ | Approved 12/7 (hash 11dd8f90) |
| anj | ANJ exit · 12/14 | DMh7c2LRU3iVvUekZ8u7s7 | Not approved |
| asmb | LT5180 · 12/21 + LT5136/LT5137 · 12/28 | Nj36JY6e2hZgua4VwAAWE4 | Reads not approved: the stored approval (12/3 21:59, hash 2ef92247) no longer matches its plan after the 12/3 22:21 edit, same on the legacy page. Committed dates are already in the dashboard (BASE.to) |
| idm | IDM 12/14 | JigdVZxVQaxJ9EJB9TMUBd | Approved 12/1 |
| th | TH LT5099 · 12/14 + LT5100 · 12/28 | UFDjs9sxZMvn5gr8eADDwZ | Never approved (placed dates used) |
| hs | HS 12/7 | H3SaBY51K5p62sG3irjfQa | Approved 12/3 |
| lt5135 | LT5135 · 12/7 + LT5179 · 12/14 | GDCNvR99u4FZMyF2LqWRAR | Approved 11/23 |
Not moved: Eh7ZPyHmdhj6KYSRuun7rr (reference IDM build, no placements; the reference HTML in the Project is still the template).

## New run (replaces "publish to the run's artifact URL")
1. Build the board HTML exactly as the spec says (copy the reference, swap the data block, Playwright tests).
2. `db_get` `lg/index` on the dashboard (owner/Editor) for the key and run list.
3. `python3 lg_pack.py pack --key <key> --id <runid> --html board.html --out x/<12 random hex>.json` (no --seed for a new run). Run id: lowercase letters, digits, hyphen; never `index`.
4. `publish_files` to the dashboard, mode patch, only that `x/` file, `shared_live: org`, base_version from a fresh get_artifact.
5. `db_write` merge `lg/index` with the runs array plus the new entry (read the doc version first; send the whole runs array).
6. Open https://claude.ai/artifact/BTHXaTha2T4wqWrq4ZaaLB#logistics and check the run shows and saves. Report "Board is live in the Logistics tab".

## Update a board's data block (OWNERS, dock schedule re-pull before G1, plan change)
`unpack` its `x/` file with the key → edit the data block only → `pack` to the SAME file name and run id → publish_files patch. State in db is untouched, so placements and rulings carry over; an approval stays valid only if the hashed fields are unchanged. The daily refresh step 1a (OWNERS) should now unpack, set OWNERS and repack the active boards instead of writing into Eh7ZPy.

## Retire a run
Remove its entry from `lg/index.runs` (merge the shorter array). Leave the `x/` file and db state for the record unless Derek says to delete.

## Drop a plan, get a board (Logistics tab landing; version 1796692568-37b1)
Derek 12/7 20:14 (standing): no separate Home tab, no slim Summary row (Summary top tiles stay exactly as they were), and no row of every run. The Logistics tab opens on the drop box; boards are picked from one "Open a board" menu (Active, then Past builds). "New board from a plan" returns to the drop box. Viewers see none of it; everyone lands on Summary as before.
- Drop Paul's Coverage Plan (.xlsx, sheet "Coverage Plan": header row with Origin, Spec ID, "To <destination>" columns, UOM, Qty / Pack, Packs / Pallet; section A = book, section B "Hold" = not on trucks) on the drop box, or anywhere on the dashboard (an .xlsx dropped anywhere opens Logistics). Read in the browser (zip + XML, no library); formulas recomputed (packs = round(qty / qty per pack), pallets = ceil(packs / packs per pallet)).
- Preview: origin, destinations, lines, plan pallets, lb, trucks proposed, held and split lines. Edit run name and deliver-by, then Create board; the board opens.
- Build rules (claude/lgbuild.js): one origin per file; spec NC* = reefer (frozen never on dry; dry may ride a reefer); lb lines weigh their qty; each (ea) lines are packaging at 800 lb per pallet until the board's ruling sets the real figure; one-pallet lines under 1,000 lb ride mixed pallets (5 per pallet); a line bigger than a truck splits at whole pallets (SPEC/1, SPEC/2); trucks fill first-fit by weight per destination (44,000 lb / 30 positions dry, 43,500 / 26 reefer, 45 lb tare per pallet); transit default by origin (Ontario/Anjou 4, Chicago sites 1); deliver-by default = earliest pickup (next business day) + transit + 2 business days; TO header owners from the dashboard's open-TO counts. ONT plan 12/7 gives 5 trucks, same as the hand-built ONT board.
- Storage: board data in db lg/<id>/meta/src (Editors only); shared template = artifact file lg/engine-exit.html (code only), built from the ONT exit board by claude/make_engine.py. Fix the template once and every dropped board gets it.
- Not yet: NetSuite stock check as the person (board says "NetSuite stock not checked"), dock lanes, posting TOs on approval (today: approve, then tell Claude "go").

## Re-apply after someone republishes from an old base
A chat publishing the dashboard from an older copy can drop these blocks (12/7 ~20:00 one publish undid a change). Check index.html for "LG:start" and "HOME:start"; if missing, run on the live file: lg_dashboard_patch.py, then home_patch.py (lgbuild.js beside it). The x/ and lg/ files survive every publish_version. Never apply a Summary tile redesign (Derek reverted it 12/7). Before any publish run claude/dashboard_guard.py (exit 1 = do not publish); it checks every piece above plus the x/ and lg/ files.

## Open (phase 2, not built)
- Approving at Gate G1 writes BASE.to / meta.plans automatically (today still done by Claude at TO posting).
- Boards read dock lanes and OWNERS live from the dashboard instead of their own data block.
- One engine for every board (exit-move and multi-run variants) instead of per-run copies.
