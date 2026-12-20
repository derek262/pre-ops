# Truck Execution Board: design spec and UI evolution

WHERE BOARDS LIVE (Derek 12/7 evening, standing; claude/derek_comments_log.md rows 20 and 23; procedure claude/logistics_tab.md). Boards are no longer separate artifacts. They live in the Inventory Movement Dashboard's Logistics tab (https://claude.ai/artifact/BTHXaTha2T4wqWrq4ZaaLB#logistics), Editors only. Two ways in:
- From Paul's Coverage Plan: anyone on logistics drops the .xlsx in the Logistics tab; the dashboard builds the board on the shared template lg/engine-exit.html (made from the ONT exit board, section 14, by claude/make_engine.py) with data in db lg/<id>/meta/src. Build rules: claude/lgbuild.js and claude/logistics_tab.md.
- Hand-built (a run the drop box cannot build yet, e.g. several origins or the multi-run engine): build the HTML as below, then pack it with claude/lg_pack.py into an x/ file of the dashboard and add it to db lg/index. Never publish a standalone board artifact.
The legacy board artifacts listed below carry a "moved" banner; their state was copied into the dashboard 12/7 and changes there are not used. A structural change to the template is made in make_engine.py (or the ONT source), tested, published as lg/engine-exit.html, and reaches every dropped board. Run claude/dashboard_guard.py before any dashboard publish.

Purpose: one page per production run (or pair of runs) where Derek dates trucks, moves material, sees stock and dock load, edits the TOs that will post, clears flags, and approves (Gate G1) before any TO posts. Nothing on the page posts to NetSuite or WISE.

Canonical code: Project doc `claude/truck_execution_board_reference.html` (the IDM 12/14 build, single file, about 60 KB). To make a new run's board by hand, copy it and swap only the data block (section 5). Do not rewrite it from a description. Legacy examples (moved, read-only): claude.ai/artifact/Eh7ZPyHmdhj6KYSRuun7rr (IDM 12/14 reference), claude.ai/artifact/GDCNvR99u4FZMyF2LqWRAR (LT5135/LT5179). Multi-run engine (section 13): claude.ai/artifact/Nj36JY6e2hZgua4VwAAWE4 (ASMB 12/21 + 12/28). Exit moves from one Nellson origin to several destinations (section 14): ANJ exit claude.ai/artifact/DMh7c2LRU3iVvUekZ8u7s7, ONT exit claude.ai/artifact/KLL6D2MANfboU1B8C6MXyQ (source of the drop-box template).

## 0. No-drift protocol (read first, every run)

1. Load this spec and the reference HTML from the Project before touching the board. Never rebuild from a description or from memory of an earlier board.
2. Copy the reference. Change ONLY the data block (section 5). Any structural change is made in the reference first, tested, written back to the Project, then used.
3. Test before publishing (Playwright): no page errors, no horizontal scroll at 400 px, auto-place works, drag a truck chip to a day and to the bay, approval voids on edit, frozen never moves onto a dry truck, a multi-stop truck produces one TO row per stop, Accept anyway unlocks approval and Undo relocks it (section 15).
4. Put it in the dashboard's Logistics tab (WHERE BOARDS LIVE above): drop Paul's plan, or pack the hand-built HTML with lg_pack.py into x/ and add it to lg/index. Never publish a board to its own artifact URL (superseded 12/7). Report only what changed.
5. Standing rules from Derek (never ask again): Confirm before posting appears only after every truck has a pickup day, and sits below the trucks; the TO post is editable on the board; multi-stop trucks are marked on the board and post one TO per stop; dock lanes come from the Inventory Movement Dashboard schedule; every flag has an in-page action; unscheduled trucks live in the fixed bottom bay; a line that is not on hand shows one compact chip with its ready date and the PO numbers it relies on (section 13), no extra explanation row; approval is never a dead end: the board says exactly why it can't approve, every blocking check can be accepted anyway, and every acceptance or ruling answer can be rolled back (section 15).

## 1. How the UI evolved

1. Per-run linked truck-plan workbook (xlsx). Retired: too heavy per run.
2. Dock Appointment Board: design tab, readiness table, dock lanes, appointment times. Too complicated; Derek asked to first-principles it.
3. Single-table draft: one table of trucks. Better, but no execution feel.
4. Execution board v1: per-truck top line with metrics, click a truck to open it, drag trucks onto days, UNIS outbound and every receiving dock shown (not only Assemblers), move material between trucks.
5. iOS restyle: system font, grouped rounded cards, hairline separators, blue accent, light and dark.
6. Pickup-day focus: appointment time field removed; the pickup day at the origin is the thing he sets; delivery is derived (pickup plus transit) and transit shows in the truck's top line and hero. Trucks renamed to reference ids (UNIS-01, SUMMIT-01) instead of T1-01 codes. Material lines can move across production runs; a mixed truck posts as one TO per run.
7. Later refinements (11/24 to 11/30):
   - Delivery check became an SLA: on or before the deliver-by date is good, after is late (not an earliest/latest window). Hero card per run shows "Deliver by <date>".
   - Unscheduled trucks live in a fixed bar at the bottom of the screen; drag up onto a day, drag back to unschedule.
   - Every flag carries in-page action buttons (fix or confirm). A flag with nothing to do is not acceptable.
   - Bulk movement: checkbox multi-select of lines, "Select all", "fold this whole truck into" another.
   - Dock lanes include NetSuite POs due (receiving lane), not only Owlery loads.
   - "Confirm before posting" rulings card with named inputs (deliver-by date, transit, stack limit, option rulings).
   - Approve plan (Gate G1) card; approval is tied to a hash of the plan, so any edit voids it.
   - Saved state (artifact `db` capability) so edits survive refresh.
   - Pointer-event drag (mouse and touch), grip handle, auto-scroll, hover highlight green (on time) or red (late).
   - Need-check table by material; KPI row.
8. 12/1 refinements: rulings gated until every truck is placed and moved below the trucks; editable post (Idaho PO #, external ID, TO memo per TO) with a "What will post" preview in the Approve card; multi-stop trucks; trailer type editable (frozen never on dry, dry may ride a reefer); dock lanes sourced from the dashboard schedule.
9. 12/1 to 12/3 (ASMB 12/21 + 12/28): multi-run engine (section 13); PO chip on each not-ready line, "PO ready 12/11 · relies on LT5191" (Derek 12/3: a long explanation row was tried and replaced with the compact chip the same day).
10. 12/7 (ONT exit): Derek had the plan the way he wanted it but could not approve (two UNIS trucks landed after the deliver-by) and could not see why. Added Accept anyway, the "Why you can't approve yet" list and Undo (section 15).
11. 12/7 evening: boards moved into the dashboard's Logistics tab (Editors only); the Logistics tab opens on a drop box that builds a board from Paul's Coverage Plan (WHERE BOARDS LIVE above).

## 2. Page anatomy, top to bottom

1. Header: eyebrow (run, co-man), H1 "Truck Execution Board" with amber pill "DRAFT, nothing posts to NetSuite or WISE", a single muted as-of line (date, dashboard refresh date). No instruction paragraphs, no basis paragraph, no footnotes under the lanes or controls: the page explains itself and the details live in the rulings.
2. Hero cards (one per run, auto-fit grid): run badge, big "Deliver by <Day m/d>", status line (confirmed or assumed), counts "n on time, n late, n not scheduled". Second card if the requester has a target date: "On site by <date>", the pickup day that requires, counts by target.
3. Docks by day card: buttons "Place all on the recommended pickup day" and "Clear". Horizontally scrolling grid. Columns = open business days from today to production day (production day marked, closed days greyed). Rows (lanes):
   - Each origin's pickups (drop target). Cell shows "n of limit", the scheduled-from-dashboard line (for example "2 planned, appt 12/1"), and the truck chips placed there (a multi-stop truck shows a chip in each of its stop lanes). Over limit turns red.
   - Origin receiving: open NetSuite POs by ETA plus Owlery loads (info only, risk not a cap).
   - Co-man deliveries: derived from pickup plus transit, dimmed chips, "n of limit".
   Footnote on sources and the dashboard refresh date.
4. Save status line (aria-live).
5. Control row: transit business days select (0 to 5), earliest pickup date input, a line stating the basis of the transit value and that it is ASSUMED until confirmed.
6. KPI row: trucks ready to post; pallets and gross lb; peak per day (origin pickups / co-man arrivals vs stack limit); trucks delivering after SLA; trucks with stock not on hand.
7. Live message line.
8. Run section: run badge, H2 with production date, deliver-by and truck count, then truck cards (see 3). There is no separate need-check table.
9. Confirm before posting card, BELOW the trucks. Until every truck has a pickup day it shows only "These rulings appear once every truck has a pickup day (n of N placed)". Once all are placed: "n of N answered". The first row is the automatic Need check, a Confirmed or Denied chip with one line of detail (every material loaded for the plan amount, pallets match packs per pallet, all on hand; lb and eaches never summed); Denied blocks approval. Then each ruling row with a status chip (Answered / Needs you), the question, and its control (date plus Confirm, transit confirm, stack limit plus Confirm, or option buttons); an answered ruling also shows Undo, which reopens it. Rulings can drive the plan (a rush ruling places all trucks and acknowledges the notice flags).
10. Approve plan (Gate G1) card with Approve and Revoke, then "Why you can't approve yet (n)" (one row per blocker with its own action buttons, see section 15), then "Checks you accepted anyway (n)" with Undo per row and Undo all, then the "What will post" table (one short line under it only): one row per TO (external ID, truck with "stop n of N" chip, From to To, pickup, drop-off, lines, pallets, PO # or "needed", memo). Enabled only when every ruling is answered and every truck is ready (a check accepted anyway counts as ready). TOs post only after Idaho returns the PO numbers.
11. Basis paragraph (sources, tare rule, as-of dates).
12. Fixed bottom bay: bulk-move bar when lines are selected, then "Unscheduled trucks (n of N)" with draggable chips ("2p 41k, by 12/11" style).
13. Toast (bottom centre, 2.2 s) for confirmations.

## 3. Truck card

Collapsed top line (grid): grip handle (drag the truck), run badge with production date, reference id (bold mono) with "Origin(s) to Co-man, Dry or Reefer" and a "Multi-stop" tag when set, pallets x / cap with a thin bar, gross lb x / cap with bar (bars turn red when over), stock chip (on hand / short) with line count, "Pickup at <origin>" with the day, "Deliver" with the day (green if on or before SLA, red if after) and a "Transit n business days" pill, and a chip: "ready" (green) or "n to fix" (red). Click anywhere (except controls and grip) opens it.

Expanded body, two columns:
- Left, Load: drag a line onto another truck or tap Move. Toolbar: Select all lines; "fold this whole truck into" select plus Move all lines. Grouped list of lines: checkbox, run badge, spec id (mono), name and receiver id, qty, packs, pallets, gross lb, stock chip, Move button. The stock chip reads "on hand", "PO ready <m/d> · relies on <PO #s>" (amber) or "short · relies on <PO #s>" / "short · no PO" (red). Move opens an inline row with a destination select (compatible trucks, New truck, New reefer truck) and Move/Cancel. Empty truck shows "Empty truck. It will not post."
- Right, Pickup at <origin>: grouped rows: pickup day select (each option reads "Day, arrives m/d", tagged recommended or rush), transit, delivery day, deliver-by (assumed), Trailer select (Dry or Reefer), Multi-stop toggle. Then "Post (edit before approval)": one block per TO with Idaho PO # (one per truck, applies to every stop), External ID and TO memo (blank = default shown as placeholder). Then Checks.

Checks (each is OK / WATCH / FIX pill, bold label, plain detail, action buttons; every WATCH or FIX except Pickup day and frozen-on-dry also carries "Accept anyway", see section 15):
- Weight: gross vs cap; fix = move overflow to a new truck.
- Positions: pallets vs 30; same fix.
- Temperature and origin: one origin unless the truck is marked multi-stop (fix: Mark as multi-stop); frozen never rides a dry trailer (fix: Switch trailer to reefer); either way: send lines back to their origin truck. Not acceptable anyway.
- Stock vs pickup: each line on hand (CS) vs packs needed. Fail lists lines.
- Pickup day: not set gives WATCH with "Place on best day". Not acceptable anyway.
- Notice: pickup before the earliest allowed pickup is WATCH; actions Confirm rush or Move to earliest.
- SLA deliver-by: late is FIX; actions Move to earliest day, Accept anyway.
- Requester target: later than the target date is WATCH; actions Confirm later arrival or Move to the pickup that hits it.
- Pickup load, one check per stop origin: trucks out of that origin that day (including those already scheduled) vs stack limit; action Move to best day.
- Co-man dock load: trucks arriving that day vs stack limit; same action.

Truck state: unscheduled, fix (any FIX), warn (any WATCH), ok.

## 4. Visual system (iOS style)

- Font: -apple-system, SF Pro, system-ui, 15 px / 1.4. H1 34 px bold, tight tracking. Numbers use tabular figures.
- Light tokens: bg #f2f2f7, panel #fff, panel2 #f2f2f7, ink #000, muted #6c6c70, hairline rgba(60,60,67,.18), accent #007aff, ok #248a3d, warn #b25000, bad #d70015, run 1 #007aff, run 2 #af52de, run 3 #c93400, closed #e5e5ea.
- Dark tokens (prefers-color-scheme, plus data-theme override): bg #000, panel #1c1c1e, panel2 #2c2c2e, ink #fff, muted #98989f, accent #0a84ff, ok #30d158, warn #ff9f0a, bad #ff453a, run 2 #bf5af2, run 3 #ff9f0a.
- Status backgrounds are the status colour at 14 to 20 percent alpha (chips, pills, hover cells).
- Shapes: cards 16 px radius on panel with no border; KPI tiles 14 px; buttons 12 px, 40 px min height (44 on touch), primary filled accent, ghost = accent-soft fill; chips fully round 12 px bold; grouped lists on panel2 with 0.5 px separators; truck chips on lanes are filled run colour, white 12 px text, two lines (id, then "np nk" or "arrives").
- Run identity: run 1 blue, run 2 purple, run 3 orange, as badge on truck top line, each line and each lane chip. Closed days grey at 75 percent opacity.
- Layout: max width 1180, 16 px side gutters with safe-area insets, collapses to one column under 1000 px; lane grid is a fixed-width scroller (150 px label column plus 11 to 18 day columns).
- Drag affordances: grab cursor, ghost chip follows pointer (fixed, 94 percent opacity, shadow), valid target cells highlight green (on time) or red (late), bay and cards highlight accent; auto-scroll near viewport edges and inside the lane scroller.

## 5. Data block to swap per run (everything else is generic)

- Run label, production date, requester target date, TODAY.
- LINES: id (spec), parent id, name, receiver id, qty and uom, packs, packs per pallet, pallets, net lb, tare per pallet, temp (dry or reefer), origin, on-hand CS at origin, pack type, package flag; for lines not on hand also pos (PO #s counted with NetSuite dates), ppos (with Paul's dates), allpo (every open PO for the item).
- BASE_TRUCKS (id, origin, type, title) and DEFAULT_ASSIGN rule. CAPS per trailer type: dry 44,000 lb and 30 positions; reefer 43,500 lb and 30.
- Existing dock load maps by day: origin pickups scheduled (with status text), origin receiving POs by ETA and Owlery loads, co-man inbound. Source these from the latest warehouse schedule on the published Inventory Movement Dashboard (see section 8), not a separate NetSuite-only pull.
- DEFAULTS: deliver-by, transit business days, earliest pickup, stack limit. Source them from the co-man skill; label ASSUMED until Derek confirms.
- Rulings list RL (question, kind, options) per run.
- Weights: plan net plus tare (VIA gross less net where present, else 45 lb per pallet).
- TO external ID pattern and memo pattern (run label, Idaho PO #) for the post defaults.
- Boards built from a dropped plan get this block from claude/lgbuild.js (buildBoard), written to db lg/<id>/meta/src; the template reads it in place of /*@@DATA@@*/.

## 6. Behaviour rules worth keeping

- Pickup days are open business days from today up to (not including) production day.
- Delivery = pickup plus transit business days. Recommended day = first open day at or after earliest pickup whose delivery is on or before deliver-by, with origin load and arrival load under the stack limit.
- Moves are same-origin only, unless the destination truck is marked multi-stop. Frozen lines never move onto a dry trailer; dry lines may move onto a reefer. New truck creates the next id (UNIS-03) and opens it; New reefer truck creates a reefer at the same origin.
- Overflow fix moves the lightest lines to a new truck until weight and positions fit.
- Approval stores a hash of assignments, placements, extra trucks, inputs, multi-stop flags, trailer types, post edits, rulings, confirmed rulings and accepted-anyway checks; any change voids it and says so in the toast.
- State saves 400 ms after a change to `board/state` (db capability; inside the dashboard this maps to db lg/<run>/board/state). Loads on open; shows "No saved plan yet" or "Not saved" fallbacks. Never rely on localStorage.
- Open POs and ETAs are risk, never coverage: stock chip counts on-hand only.

## 7. Why a recreation may not carry over

The first LT5135/LT5179 board was built in pieces with a Python build step that injected a data JSON into a template (`__DATA__`); a fresh chat only sees the published HTML or a description, so it re-invents the layout. Fix: always start a new hand-built run from the reference HTML in the Project, change the data block only, then pack it into the dashboard (WHERE BOARDS LIVE). Boards from a dropped plan always use the one template, so they cannot drift.

## 8. Warehouse schedule source (dock lanes)

- The Docks by day lanes must use the latest warehouse schedule from the published Inventory Movement Dashboard (claude.ai/artifact/BTHXaTha2T4wqWrq4ZaaLB). The dashboard refreshes daily from Owlery, NetSuite TOs and the UNIS nightly Outbound Schedule. Read the artifact, parse the SNAP csv (Owlery All-loads) and EXT.osr (UNIS status and appointment dates).
- Take from it, for every dock in the weeks in view: current pickups and deliveries per day with status (PLANNED, PICKED, appointment date, Owlery load). Then add NetSuite POs due by ETA (each PO counted as one truck). Say which docks have no appointment data (for example Murphy, Idaho, Summit).
- The board shows the dashboard's last refresh date and the pull date, and says so if the dashboard is more than one day old.
- Re-pull the schedule right before the Approve plan (Gate G1) step and refresh the dock-load maps and as-of date, so approval is against current load, not the day-one snapshot. Flag any placed truck whose day is now over the stack limit.
- Boards built from a dropped plan have empty dock lanes for now (open item in claude/logistics_tab.md).

## 9. Building a new board

- From Paul's Coverage Plan: drop it in the dashboard's Logistics tab (WHERE BOARDS LIVE). Nothing else to build.
- By hand: start from the Project reference build (`claude/truck_execution_board_reference.html`), never from a description. Copy it and change only the data block in section 5. If the board changes structurally, edit the reference and write it back to the Project so the next run inherits it. Then pack it into the dashboard with claude/lg_pack.py.
- Until the reference HTML is rewritten with it, run `claude/board_patch_accept_anyway.py in.html out.html` on the copy before packing (section 15). Its anchors match the reference and the ANJ/ONT exit boards; it stops with an error if an anchor is missing, so a silent partial patch cannot ship.

## 10. Multi-stop trucks and how the NetSuite post changes

- A multi-stop truck picks up at more than one origin (for example UNIS Chicago and Summit Cold, which are close) and delivers to one co-man. It is marked on the board (Multi-stop toggle on the truck, "Multi-stop" tag on the card and chips, "stop n of N" chips in the post preview). Any trailer holding frozen lines must be a reefer.
- NetSuite holds one From and one To location per Transfer Order, so a multi-stop truck posts ONE TO PER STOP: same Idaho (co-man) destination and shared drop-off date, each TO's From = that stop's origin, only that stop's lines, its own external ID (`TL-<RUN>-<TRUCK>-<ORIGIN>`, for example TL-IDM-1214-SUMMIT-01-UNIS), memo `Reference Idaho PO # <PO> | <RUN> | <TRUCK> | stop n of N`, ship date = that stop's pickup day, custbody5 (Dropoff Date) = the delivery day. A single-stop truck posts one TO with `TL-<RUN>-<TRUCK>`.
- The Idaho PO # is one per truck and is the same on every stop's TO. TOs post only after the PO number is in the post fields.
- Downstream: a UNIS DN is created only for the UNIS stop's TO (and an RN only for TOs received at UNIS); Summit stops follow the Summit pickup process; Owlery carries the stops as one load listing every TO reference; IF/IR are posted per TO.
- ASSUMED convention: derived from the NetSuite one-From/one-To structure and from how the dashboard shows shared loads. Derek has not confirmed it. If a co-man or warehouse needs a different pattern, change the post defaults in the data block, not the layout.

## 11. Multi-stop visuals and trucks (12/1)

- Folding one truck into a truck from another origin (button, bulk move or drag) makes the destination multi-stop automatically; the emptied truck disappears from the board and its placement is dropped. Frozen lines still never go onto a dry trailer.
- Origin is always visible: lane chips of a multi-stop truck appear in each stop's pickup lane, coloured by that origin (UNIS blue, Summit teal) with "TRUCK · n/N" and "np from ORIGIN"; the truck card route reads "Summit → UNIS → Idaho Milk"; the Load list is grouped under "Stop n of N · pick up at ORIGIN" headers with pallets and lb per stop, and each line carries an origin pill.

- Post fields (PO #, external ID, memo) always show the generated value filled in. A custom override is stored only when the edited value differs from the generated one; the memo rebuilds itself when the PO # is typed. Until then the PO reads "[PO # pending]", never blank underscores.

- Multi-stop is derived, never toggled: a truck is multi-stop whenever its lines come from more than one origin. No button, no "mark as multi-stop" fix action.

- The Temperature and origin check offers "Send each line back to its origin truck" whenever a truck carries lines from another origin. There is no multi-stop button anywhere.

## 12. TO header employee ruling (bandwidth)

- The ruling shows who holds how many open TOs: each option reads "Name · N open", and the question lists "now" and "with this run" counts (this run's TO count = one per leg).
- Counts come from the data block `OWNERS={asof,open:{name:count}}`, written from the Inventory Movement Dashboard TO-owner view (see claude/dashboard_to_owners.md). Boards built from a dropped plan take the counts from the dashboard's NetSuite data at build time. While `asof` is null the ruling says the counts load on the next dashboard refresh; never show invented counts.

- No separate "N lines selected / Move selected" bar. The truck card top bar (Select all lines, destination select incl. New truck, button) is the only mover: with lines ticked it reads "Move N selected", otherwise "Move all lines".

## 13. Multi-run engine and PO readiness (ASMB 12/21 + 12/28, 12/1 to 12/3)

- Config instead of hardcoded run: RUNS array (id, colour class, prod, SLA, slaOk, 2-week mark), ORG map with per-origin calendar transit (UNIS, Summit, Murphy), COMAN name, CLOSED holidays, CM_IN existing co-man inbound by day, EXT_PRE. Truck SLA = earliest SLA of the runs on it; target check = co-man 2-week ingredient rule per run.
- Line stock states: on hand (item available covers cumulative need through the run), on a dated future PO (ready = day after the covering ETA), only with Paul's dates (counts only if the PO-date ruling says so), none, vendor (Epogee). Past-ETA POs are never counted.
- Not-ready line chip (Derek 12/3, standing): one compact chip, nothing else on the line. Amber "PO ready 12/11 · relies on LT5191" (PO #s that make it ready under the current PO-date ruling); red "short · relies on LT5046 + LT5171 + LT5304" (every open PO for the item) or "short · no PO". Quantities, ETAs and past-ETA detail stay in the Stock vs pickup check and in chat, not on the line.
- Hold: a truck with no stock or PO can be held by ruling; held trucks post nothing and the need check skips them.
- Posting mode ruling: one TO per truck (lines tagged spec | run, Related Transaction lists runs, external ID from the run with the most lb) or one TO per run per truck.
- Before naming a new truck, check NetSuite for an existing TL-LT-<run>-<TRUCK> external ID (12/3: UNIS-11 was taken by TO5183, so the LT5179 adds truck is UNIS-12).

## 14. Exit moves (one Nellson origin, several destinations; ANJ 12/7, ONT 12/7)

- Built on the ANJ exit board: ORIGIN, DESTS and DNAME instead of an origin per line; a truck with lines for more than one destination is multi-stop by destination and posts one TO per stop (`TL-<ORIGIN>-CHI-nn-<DEST>`); transit in calendar days rolled to the next open receiving day; NetSuite on hand at the origin is checked by spec lot (`ns`) with a plan-qty vs NetSuite-qty ruling; small lines (`mix`) ride shared mixed pallets (5 lines per pallet).
- A line too big for one truck is split into whole-pallet parts with their own ids (ONT PT5439/1 and PT5439/2); the need check compares each part to its packs per pallet.
- Plan-changing rulings act in eff(): ONT `to3405` Hold drops the SPB line; `epg` Via UNIS switches EPG-S to the UNIS stop.
- The ONT exit board is the source of the drop-box template lg/engine-exit.html (claude/make_engine.py): run-specific text becomes tokens, the data block and rulings come from the dropped plan. Dropping the ONT plan of 12/7 rebuilds the same 5 trucks.

## 16. Generic multi-run engine (12/16, four boards at once: ASMB LT5181/82, Tandem LT5187, TH 12/28, HS 1/4 + 1/11)

- Built from the ASMB multi-run engine by claude/make_engine_generic.py into claude/board_engine_generic.html (Accept anyway patch included). Nothing co-man-specific is left in code: the data block (/*@@DATA@@*/) carries TITLE, ASOF_LINE, COMAN {name, short, notice}, CLOSED (pickup calendar) and CM_CLOSED (co-man receiving calendar, e.g. Hershey 12/19-1/3 shutdown), RUNS (optional rel = LT tag when a run is split into waves, pickTo = last pickup day, tgtLab/tgtName for the target check), ORG (any origin incl. Assemblers; vendor origins post nothing), OUT/OUT_DET (scheduled pickups per origin, including other PRE boards' planned trucks as "(plan)"), POF (co-man PO field per truck; null for ASMB), EXTF/MEMOF (external ID and memo; multi-stop legs use -MS-STOPn and "MS n/N | route" per to-netsuite-uploader), RLDATA (rulings), MIXRULE (mixed pallets count 1 position per 3 lines when the mix ruling allows).
- Data per run is generated by gen_boards.py in the session workspace; trucks packed per /to-process objective. Seeds carry the recommended placements.

## 15. Approval is never a dead end (Derek 12/7, standing)

- The Approve card lists "Why you can't approve yet (n)": every unscheduled truck, every WATCH or FIX check by truck with that check's own buttons, a denied Need check, and (once all trucks are placed) every unanswered ruling. The short note above it only counts.
- Every WATCH or FIX check except Pickup day and frozen-on-dry carries "Accept anyway". An accepted check reads OK with "Accepted anyway by you." and an "Undo accept" button; the truck counts as ready.
- "Checks you accepted anyway (n)" in the Approve card lists each acceptance (truck, check, arrival day) with Undo, plus "Undo all accepted checks". Answered rulings carry Undo too. Accepting, undoing or reopening a ruling is part of the approval hash, so it voids an existing approval.
- Claude still reports accepted checks in its post summary (for example "CHI-05 accepted late, arrives Fri 12/18 vs deliver-by Mon 12/14").
- Code: `claude/board_patch_accept_anyway.py`. Live on the ONT exit board from 12/7, and in the drop-box template.
