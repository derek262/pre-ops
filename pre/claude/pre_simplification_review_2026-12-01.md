# PRE simplification review: /pre-run + /production-readiness-dashboard (12/1/2026)

Goal: visibility tool first, operational tool second, then one dashboard every team uses. Sources reviewed: both SKILL.md files, board design spec, dashboard daily refresh, digestion changes 12/1, TO owners spec, dock board memory.

## Bottom line

The work itself is fine. What makes it heavy is the plumbing: two separate pages (the board and the dashboard) that copy data into each other, a data block that is kept by hand, scripts that only run from Derek's laptop, and skill text that repeats rules the project docs already hold. Fix the plumbing in four moves and about half the steps go away.

## 1. Structural moves (ranked by steps removed)

| # | Move | Kills | Tradeoff |
|---|---|---|---|
| A | **Take the data out of the HTML.** The page becomes a fixed engine, published only when the design changes. The daily refresh writes data only (artifact db collections, or a data.json patched with publish_files). | Fragment cutting, "not built on live version" conflicts, re-merging `e` after every script run, carrying EXT.orig forward, daily full Playwright run, the OneDrive v4 copy, the dated backup and the md5 check (artifact versions are the backup) | One-time migration of the engine to read from db; test once |
| B | **One truck object, one page.** The Truck Execution Board becomes the run's Plan mode. After G1 the same truck cards flip to execution states (Posted, Shipped, Delivered, Received). | Copying dock lanes from the dashboard into the board, writing OWNERS into the board's data block, one new artifact per run, the copy-the-reference no-drift protocol (with one engine there is nothing to drift) | Bigger single engine; do it after A |
| C | **EXT becomes feeds; zero hand-kept fields.** to/osr come from the UNIS nightly (already built). orig = plan snapshot written at G1. shared = TO line memos 'spec \| run'. extra = non-posted legs (EPG-S, Barchemy) as trucks on the board. sla comes from the co-man skill. blocked = computed (need minus on hand minus dated PO). feeds as-of dates are written by the refresh. | The hand-maintenance step, and "stale EXT" lines in every summary | Each field needs one rule written once |
| D | **Cloud-only pipeline.** Move refresh_dashboard.py, ship_signals.py and runmap into project docs (trk_refresh.py is already there). | Laptop-awake dependency and device staging in the 7:12 task | None |
| E | **Turn recurring rulings into confirmed defaults** in the co-man skill: UNIS→ASMB transit 1 day, stack limit, ASMB SLA rule, multi-stop = one TO per stop. | 3 to 5 rulings per run, and ASSUMED labels | Needs Derek's yes once |

Operational add-on to D: ask Assemblers whether Nulogy can email the Shipment and Receipt Item reports on a schedule. If it can, the last attended step (Derek's Chrome sign-in) goes away and the pipeline runs fully unattended.

## 2. /pre-run: cut or merge

| Step today | Proposal |
|---|---|
| Phase 0: recompute the full PRE timeline every run | Keep only the SLA token and the 5-week-lock flag, shown on the hero card |
| Phase 2, steps 4, 5, 5b and 5c (about half the skill) restate the board spec | One line: build from the spec and reference doc. The spec owns the rules. |
| Gate G2: WISE summary before any DN | Fold into G1 when the DN lines mirror the TO lines. Keep G2 only when UNIS availability is short. (decision) |
| WISE DN read-back (GET order) | Drop it. Keep the cross-check at creation; status comes from the UNIS nightly the next morning. |
| Co-man notice: 3 deliverables (Claude Doc, Google Doc copy, graphic) | One deliverable: a Gmail draft with a real HTML table, so nothing needs copying. The graphic becomes a link to the run view. (decision) |
| Phase 5: go-live as its own step (runmap add, refresh) | Automatic at G1. Approval writes the run to the runmap, with the memo regex taken from the externalId pattern. |
| Phase 6: daily loop | Delete it. The scheduled refresh is the loop. Draft the run email only when state changes (Action needed or SLA at risk). (decision) |
| /run-readiness per-run dashboard | Fold into the dashboard as the inbound check (Nulogy receipt qty vs IF qty, already logged as an open item) |
| "Standing comments" section | Delete it; it duplicates rules the owning skills already hold |
| "Next stage (not built yet)" | Promote it to the roadmap below; it is now the stated goal |

## 3. /production-readiness-dashboard: cut or fix

- Daily step 1 still says "Derek drops in the Owlery CSV". Point it at the Gmail 6am report.
- The appointment source order puts WISE first, but WISE was dropped 12/1. Remove it.
- v4.html save, dated backup and md5: drop after move A.
- Playwright on every tab daily: run it only after engine changes. Daily checks become data assertions (owner counts sum to open TOs, no NA spike vs yesterday, TO count per run unchanged unless the plan changed).
- The Paul password-workbook section: retire it if the coverage plan has replaced that workbook. Either way, take the file password out of the skill text.
- The v13 design section: move it into a project spec doc, like the board's, and have the skill point to it.
- Known limits: the Owlery daily email now exists. Remove that line.

## 4. Contradictions to resolve now

1. **Multi-run truck.** Phase 2.3 and the board say one TO per run. Phase 3 says it posts once, with the first run's externalId and both runs in Related Transaction.
2. **PO Tracker sheet.** Phase 2.2 says not to use it (the Drive connector returns schema only). Phase 6 says the dashboard keeps updating from it.
3. **TO header employee.** The preferences doc and Phase 3 fix it as Samantha White. The 12/1 board picks it through a bandwidth ruling.
4. **Appointment source.** The dashboard v13 section uses WISE. The 12/1 rule drops WISE.
5. **Delivery check.** Phase 2.5 still lists an "earliest delivery" window. The rule is SLA only.
6. **Uploader default employee.** It is 971, and /pre-run overrides it to 54996 every run. Fix it at the source.

## 5. Target UI: 8 tabs become 4

Today there are 8 tabs: Summary, Materials, Trucks, Warehouses, Scorecard, Rules, Audit, Backend. Three of them are about the dashboard itself, not the runs.

1. **Today (home).** The page answers "are we OK and what do I do" in under 10 seconds.
   - Run strip: one tile per live run showing On track or At risk, SLA in N days, trucks delivered n/N, lines received n/N (lb and eaches never summed).
   - Do-now queue: every flag is verb + object + owner + due + button or skill (Post IF TO5160, Chase Owlery load, Book ASMB appt). Sorted by due date. Owner comes from the TO header employee.
   - Next 5 business days: dock lanes for every dock.
2. **Runs.** Pick a run. Before G1 it is Plan mode (today's board); after G1 it is Execution mode. Same truck card in both, plus a materials gap that lists only what is short and what closes it.
3. **Network.** Warehouses (all docks) plus the TO Close-Out scorecard.
4. **Backend.** Feeds and as-of dates, TO owners, rules, audit, TMS clean-up (Rules, Audit and Backend merged).

Principles: a number shows only if it changes a decision; red only when an action is owed; no explanatory text on the page (hover only); one truck-card component everywhere; a "My items" filter by owner.

## 6. Path to the all-teams dashboard

- **Data contract.** Each team module emits rows `{team, run, object, status, due, owner, action, source, as_of}`. The page renders them in the Do-now queue and the lanes. Teams are filters, not tabs, so adding a team adds rows, not screens.
- **Onboarding order** (by dependency on PRE):
  1. Procurement: PO ETAs drive held-up material, with owner from /procurement-roles.
  2. Planning: Vasari production orders fill the runmap automatically (run, build date, co-man). Check whether they carry the LT#.
  3. Quality: COA and release holds (for example MTB release-to-ship).
  4. Warehouse receipts: UNIS, Summit, ASMB.
  5. Freight finance: invoice audit exceptions.
- **Entry rule.** A module goes live only when its feed is automated. No hand-kept modules.

## 7. KPIs

| KPI | Target |
|---|---|
| Plan-to-posted time per run (coverage plan in, TOs posted) | Same business day |
| Derek touches per run | 1 approval + 3 or fewer rulings |
| Unattended refresh success, weekdays, laptop off | 95% or more |
| Hand-kept EXT fields | 0 |
| Do-now items open more than 2 business days | 0 |
| Time to answer "is run X on track" from home | Under 10 seconds |

Baselines: pull from the run state files for LT5135/LT5179 and IDM 12/14. Not yet measured.

## 8. Sequence

1. Text-only cleanup: fix the contradictions, trim both skills, confirm the defaults. No build.
2. Move A + D: data out of the HTML; cloud scripts.
3. Move C + the Today tab with the Do-now queue (this is the visibility-to-operational switch).
4. Move B: the board becomes the Runs Plan mode; retire the per-run board artifacts.
5. Team modules in the order in section 6.

## 9. Decisions needed from Derek

1. Multi-run truck: one TO per run, or one TO total?
2. TO header employee: always Samantha, or the bandwidth ruling?
3. Fold G2 into G1 when DN = TO lines?
4. Co-man notice as a single Gmail draft with an HTML table?
5. Daily run email only when state changes?
6. Confirm the defaults: UNIS→ASMB 1 day, stack limit, ASMB SLA rule, multi-stop = one TO per stop.

## 10. Addendum 12/4: check against what changed since 12/1

### Corrections to the 12/1 review

- The daily task moved to 9:35am CT on 12/4 and is still bound to Derek's computer; on 12/4 it waited until the computer came online (fired 10:05 CT). Move D now has a measured cost, not a theoretical one. A cloud-only manual path (dashboard-refresh-manual) already exists; the only device-bound piece left is ship signals (UNIS nightly and Summit are already in Drive, so ship_signals.py can run in the cloud once it is a project doc). Nulogy is the only feed that truly needs Derek.
- The Assemblers ask is already drafted (Gmail draft to Karen Garcia, 12/2, unsent). Action is send, not draft. ASMB REC# emails already cover receipt dates since 12/2; the Nulogy reports would add ship dates and quantities.
- Decision 1 has a live conflict: Derek stated one TO per run (board, 11/30), but TO5305, TO5307 and TO5313 were posted as shared TOs across LT5179/LT5180 and need EXT.split to divide them. Practice contradicts rule.
- Decision 6, multi-stop = one TO per stop: Derek's 12/1 rule ("a consolidated truck that posts as one TO per stop is still one truck") already implies it. Needs a one-word confirm only.
- Decision 4: the Google Doc copy exists because Derek copies tables from it. A Gmail draft with a real table plus the Truck List Excel (12/1 rule, owned by /production-run-email) covers that need, so this decision retires the Google Doc preference.
- New hand-kept items added since 12/1 that move C must also cover: EXT.feeds, EXT.split, the PLANNED rows (removed by hand once an Owlery load exists), the CHK checklist block, and the recommended planned-date field for unbooked TOs.

### Added suggestions (ranked by manual work removed)

| # | Suggestion | Kills | KPI |
|---|---|---|---|
| F | **One plan snapshot at G1.** Approval writes a single record per truck: TO, run, planned ship, planned drop, lines and split. It replaces EXT.orig, PLANNED, EXT.split and the planned-date field, and the engine never falls back to trandate. | The trandate-fallback patch made on 12/1 and again 12/4, the false IDM "Watch" on 12/4, PLANNED row clean-up | Manual patches per refresh: about 4 today, target 0 |
| G | **Fix the recurring script patches at the source.** refresh_dashboard.py writes `e`; never uses trandate; keeps an earlier delivered date when a TO drops off the Owlery CSV; carries UNIS ship json forward itself. trk_refresh.py accepts comma or newline ids. | Four hand steps repeated in every refresh | Same as F |
| H | **Feed freshness is a gate, not a footnote.** Each feed has a max age (Owlery 1 business day, UNIS 1, Nulogy 2). Past it, the affected run tile shows "can't confirm" in grey, not green. | Status shown as fine on Nulogy data 3 days old | Run tiles on stale data: 0 |
| I | **Source conflicts become Do-now items.** When sources disagree (TO5160: Owlery delivered, UNIS still PICKED), raise "Confirm TO5160 delivered" instead of silently letting the earliest date win. | Silent wrong states | Unresolved conflicts older than 1 business day: 0 |
| J | **Delivered-not-received aging in the Do-now queue.** Delivered with no IF/IR past 2 business days gets an item with a Post IF/IR button (today: TO5165, TO5183). Feeds the TRK on-time KPI directly. | Hunting for these in the summary text | TRK within 2 business days: 43% today, target 80% |
| K | **Owner by action type, not by TO header.** If the header is always Samantha, owner-from-header puts every item on her. Map: IF/IR = TO header employee, appointment = Derek, PO ETA = /procurement-roles, quality hold = quality owner. | A useless owner column and an unusable "My items" filter | Do-now items with a real owner: 100% |
| L | **One state-change event drives every broadcast.** Run email, per-run Slack thread and the change-log post fire from the same event (run status change, run added or finished, rule or layout change). | Three separate rules deciding when to post | Posts with no state change: 0 |
| M | **Co-man checklist ticks itself where data can.** TOs posted, DNs created, appointment booked, IF and IR tick from NSD/EXT; only judgment items stay manual. | Ticking boxes the dashboard already knows | Manual ticks per run: judgment items only |
| N | **TRK from SuiteQL only.** One query for IF/IR by TO replaces three saved searches, pagination and the summary-equals-detail stop (the detail search missed TO5162's IF/IR once). | Paging, mismatch stops, the SuiteQL cross-check | TRK pull calls: 1 |
| O | **Run lifecycle is automatic.** A run archives when every TO is received and closed; runs enter from Vasari production orders. | Stale runs in runmap.json, filtered runmap hand-off | Hand edits to runmap: 0 |

### Updated sequence

1. Text-only cleanup plus G (script fixes) and send the Karen draft. No new build.
2. A + D + F: data out of the HTML, cloud scripts, plan snapshot.
3. C + Today tab with Do-now queue, including H, I, J and K.
4. B: board becomes Runs Plan mode; M and L ride along.
5. N and O, then team modules.
