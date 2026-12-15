---
name: "pre"
description: "Production Readiness Execution (PRE): David Protein's standard timeline, RACI and exception process for getting raw materials to co-mans before a run. Use on /pre, PRE, drop-dead date, 5-week lock, or run timelines."
---

# PRE: Production Readiness Execution

Source of truth: Google Sheet "Production Readines Execution (PRE): SOP and RACI" (owner Chuck Fly, id `10FLn-EhGVApknbdGn1iFGQt5kYwZDAv8nUoyhpuT6Ws`). It is a living doc with open comments. Before relying on anything below for a decision, re-read the sheet with the Google Drive connector (`read_file_content`, includeComments true; for full cell values use `download_file_content` with xlsx export and parse with openpyxl). If the sheet disagrees with this skill, the sheet wins; say so in one line.

Derek sits in Logistics. Default lens: what Logistics owns, what it must hand off, what date it is due, and what is at risk. Never count anything as shipped or received unless Derek says so; open POs and vendor ETAs are risk, not coverage.

## What PRE is
The process that gets the right raw materials to co-mans before a run starts, from demand through freight delivery, and communicates status to everyone involved. Goal: all stakeholders confident in production coverage. One standard timeline gives predictability, accountability, visibility.

## Key terms
- T: production start date. Every step is due a set number of business days before T.
- SLA shipment date: first day the co-man can receive material.
- Drop-dead date: last day the co-man will receive material. Ends the freight step and anchors the timeline.
- 5-week lock: the 5 weeks before production start. Changes inside it follow the Exceptions process. Changes outside it wait for the Wednesday consumption plan.

## The 6 steps (owner, output)
1. Production Run Sizing (Production Planning): how much each run needs from demand plan, inventory, priority demand.
2. Sequencing (Production Planning): which SKUs run when. Output: locked production plan to Materials Planning.
3. Consumption Plan (Materials Planning): raw materials per run from BOMs. Sent to RM Inventory.
4. Coverage Plan (RM Inventory): deficits vs co-man and network inventory, where to pull from. Ends with a draft truck plan to Logistics. (Deficits are a sub-step, RM Inventory A.)
5. Logistics Plan (Logistics): final truck plan optimized for freight cost and timeline; TOs finalized in NetSuite.
6. Production Freight Execution (Logistics): trucks scheduled and shipped so all material is at the co-man by the drop-dead date; IFs/IRs completed as trucks move. NetSuite Transfer IF/IR is a trailing sub-step.

Other teams: Procurement (COAs, supplier POs, COAs to co-man), Manufacturing (requests production changes via thread), Co-man (sets SLA shipment and drop-dead dates, receives).
Each step depends on the one before. Materials Planning also signs off on demand changes inside the 5-week lock based on network inventory.

## Timeline builder logic (business days, backwards from dates)
Inputs: Production Start Date (T), Drop-Dead Date. Each step starts the day after the previous step ends. Chain is computed backward from the drop-dead date.
- Freight Execution Due = drop-dead date (if not a workday, prior workday). Start = Due minus its business-day length.
- Each earlier step: Due = WORKDAY(next step Start, -1); Start = WORKDAY(Due, -(days-1)).
- NetSuite Transfer IF/IR: Start = WORKDAY(Freight Due, 1); Due = WORKDAY(Start, days-1). Runs after drop-dead; intended to overlap Freight Execution in practice.
- Report each Due as T-n business days (NETWORKDAYS(due,T)-1) and T-n calendar days; flag "After production start" if Due > T.
- Check: drop-dead must be before T; IF/IR due must not pass T.

Duration sets in the sheet (Draft tab is the working version; Timeline Builder tab is labeled Illustrative):
| Step | Draft days | RS recommended | Illustrative tab |
|---|---|---|---|
| Run Sizing | 3 | 3 | 2 |
| Sequencing | 1 | 1 | 2 |
| Consumption Plan | 2 | 2 | 2 |
| Deficits | 1 | 3 | n/a |
| Coverage Plan | 1 | 1 | 2 |
| Logistics Plan | 2 | 1 | 2 |
| Freight Execution | 10 | 10 | 8 |
| IF/IR | 2 | 0 (happens during freight) | n/a |
Use the Draft column unless Derek says otherwise; state which set you used. Durations are still being debated (Rachael asked if 1 day is realistic for a step; Alex flagged a date). Do not present them as final.
Build timelines as a spreadsheet only when asked; if so, every derived date must be a live formula and Derek's hardcoded durations highlighted.

## RACI (A = accountable; one A per task)
Logistics is A on: Logistics Plan, Co-man production readiness plan alignment (co-man sharepoints, timing/contents of inbound trucks), Truck Building Roadmap, Production Freight Execution, NetSuite Transfer IF/IR, Flagging potential issues during ingredient logistics execution, RM PO Logistics (pickup/delivery appointments), RM PO date management post-ready (expected/actual, appointments, NetSuite/Owlery dates), Network Optimization and cost reduction. Logistics is C on: Deficits, Coverage Plan, Draft Logistics Plan, COAs, Pre-Production Inventory Availability Report, Item Master, Post-production consumption reconciliation inputs (I), and others; I on most planning steps.
Proposed, not confirmed (pending): Damages upon receipt (Logistics A), Short ships upon receipt (Logistics A), Warehouse inventory unavailable (no assignment yet; Derek asked Paul to add this section), RM PO logistics, RM PO date management (initial: Procurement A; post-ready: Logistics A).
Other As: RM Inventory = inventory accuracy, Deficits, Coverage Plan, Draft Logistics Plan, Availability Report, aging/expiration, root cause and updates; Production Planning = sizing, sequencing; Materials Planning = consumption plan, purchasing forecasts; Procurement = COAs, POs, PO IF/IR, new item onboarding; Manufacturing = post-production consumption reconciliation.
Item attributes/item master: Derek's position, agreed with Chuck on 11/3, is RM Inventory A/R, Procurement and Logistics C. RM Inventory contacts suppliers directly for corrected attributes and loops in the category manager (not works through them). Logistics still flags variances it sees at receiving (e.g. ASMB receives 23k lbs vs 24k expected) to RM Inventory for RCA. Chuck's comments also add: category manager kept in the loop on supplier communications; Logistics informed if already-built loads are affected.
RACI rules: exactly one A; multiple Rs allowed; keep Cs minimal, silence from a C is alignment; A should sit close to the work; everyone understands their RACI.

## Exceptions (change inside the 5-week lock)
Applies to any request that deviates from a previously shared plan.
Routing: production change (more bars, shift pack sizes) to Materials Planning (checks network inventory impact on later runs, adjusts MRP and consumption plan); pulling from a specific site to RM Inventory (latest deficit, validate free inventory, draft truck plan to Logistics); trucks to Logistics (final truck plan, TOs, Q&Ts, IFs/IRs, material at co-man by drop-dead date).
How to raise: (1) thread in #david-sct or email chain with exact request: materials, quantities, where, by when; (2) tag Materials Planning (Rachael), RM Inventory (Paul), Logistics (Derek, Samantha, Jonathan, or @logistics); (3) keep every follow-up in the same thread; (4) an owner who cannot finish on the expedited timeline says so and asks for help; (5) everyone stays in the thread even if someone else executes; (6) check the manufacturing forecast before pulling shared ingredients; (7) manufacturing changes like repacks follow the same thread and need Materials Planning sign-off.
Examples: increase BB-C12 by 100k bars; shift 150k bars PBC-C12 to PBC-C4; shift 50k pints Cookie Dough to TPB.

## Open items (as of 11/3/26, check the sheet for resolution)
- Several RACI rows marked "Proposed assignment, to be confirmed": PO logistics, PO date management (both stages), damages, short ships, warehouse inventory unavailable.
- Paul asked whether Logistics and RM Inventory should be informed when initial PO dates are set, and whether that is when appointment coordination begins. Unanswered.
- Timeline day counts and a flagged date on the Draft tab unresolved.

## How to use this skill
Default response to /pre with no other input: a one-screen summary for Logistics (steps and dates Logistics owns, current open items). Lead with the answer; no recap. With a T and drop-dead date: compute the full timeline and show Logistics-owned due dates first, flagging any step that lands after T or before today. With an exception request: say who it routes to, draft the thread post (exact materials, quantities, location, date, tags), and flag whether the run is inside the 5-week lock. With a RACI question: answer with the A, then Rs/Cs relevant to Logistics, and note if the row is still unconfirmed. Draft any Slack or email text in the style Derek prefers (emails as flowing prose, no bullets).