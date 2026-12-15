---
name: "pre-run"
description: "Runs David Protein's PRE end to end for ONE production run: co-man skill, TO design, TOs, warehouse DNs, dashboard go-live, daily live monitoring, receipts and wrap-up. Use on /pre-run, 'run PRE for LT####', or 'put this run live'."
---

# PRE run: one production run, same steps every time

This skill runs the PRE SOP (skill `pre` owns the timeline, RACI and terms) for one run, or a pair of runs that share trucks. It holds only the order of work and the gates. Rules live in the skill that owns them: co-man rules in the co-man skill, truck building in /to-process, TO fields in /to-netsuite-uploader, the dashboard in /production-readiness-dashboard, emails in /production-run-email. If two skills disagree, the owner wins. Lead replies with the answer; no recap of steps.

## Hard rules (every phase)
- Never count anything as shipped or received unless NetSuite shows it (IF for shipped; IR or quantityshiprecv for received) or Derek says so. Open POs, vendor ETAs, tendered or booked loads are risk, never coverage.
- Two gates, never skipped: G1 = Derek's go on the open rulings before any TO is posted; G2 = Derek's yes on the WISE summary before any DN or RN is saved. Emails are drafts only.
- Approval means post. Finish all pre-flight (parent items, VIA records, location ids, duplicate check, payloads, packs and pallets) before G1, then post the TOs the moment he approves, without asking again.
- Every number states its basis (unit, source, as-of). Lb and eaches are never summed.
- The plan lives on the Truck Execution Board, not in a workbook. Order: plan, then dashboard, then post. Build an Excel only on Derek's explicit ask (every derived value a live formula, his rules as amber named inputs). The one standing exception is the Truck List workbook that /production-run-email attaches to every truck email. Never use the /to-process workbook flow from /pre-run.
- Scale by configuration: a run is the same pipeline with a different co-man skill, origin set and need file. Never hardcode one run's trucks, dates or rules into the board or a skill.
- Checks must be able to fail: negative-test each one.
- A live source that disagrees with a skill wins; say so in one line.
- NetSuite connector must be attached before Phase 2 and before any step that needs NetSuite. If its tools are missing, stop, tell Derek it needs reconnecting (only he can reauthorize), and wait. Never show NA for something NetSuite holds; never use the browser for NetSuite.
- SLA = the last day material can be delivered for the run (deliver-by). Use the word SLA everywhere; never "drop-dead". The SLA comes from the co-man skill (ASMB: the day before the 5-day delayed-material window). If the co-man has none, use 2 days before production, label it ASSUMED, and ask Derek to confirm.
- Pallets come from NetSuite (# of Pallets on the TO line), never Owlery.
- Transit runs on calendar days; warehouses and co-mans pick up and receive only on business days. Delivery = pickup + transit calendar days, rolled forward to the next open receiving day (Thu pickup + 3 = Mon).
- A comment Derek gives once is a standing rule: write it into the owning skill in the same session.

## Run state file
One file per run: `PRODUCTION_RUNS/<run folder>/run_state.json`. Fields: runs (LT numbers), co_man, dest_location_id, production_dates, sla (confirmed or ASSUMED), board_url, placements (truck id, pickup day, lines with run), rulings (id, text, status), TOs (tranid, externalId, truck, status), DNs/RNs, dashboard_runmap_added, last_daily_refresh, open_items. Read it first on every invocation, update it at the end of every phase, create it in Phase 0 if missing. It is the one record of run progress; the dashboard shows status, it does not hold it.

## Phase 0: Intake and timeline (skill `pre`)
1. Inputs: run LT number(s), production date T, co-man, coverage plan or deficit file. Ask once, multiple choice, for anything missing.
2. Build the timeline backward from the SLA per `pre`. Logistics-owned due dates first. Flag any step that lands after T or before today, and whether the run is inside the 5-week lock (if so, route per the Exceptions process in `pre`).
3. Record the SLA per run (ASSUMED until Derek confirms).

## Phase 1: Load the co-man context
Load the destination's skill first and take from it: NetSuite location id, contacts, appointment and notice rules, daily dock caps, holidays, material timing, naming, receiver ID convention, known failure patterns.

| Co-man or lane | Skill |
|---|---|
| Assemblers (ASMB) | /assemblers |
| BMC repack (ASMB to BMC to Summit) | /bmc-workflow (/repack-loop for the weekly loop) |
| Barchemy | /barchemy-workflow |
| Mountaintop (MTB) | /mountaintop-workflow |
| Idaho Milk | /idaho-workflow |
| Tandem | /tandem |
| Hershey | /hershey |
| Turkey Hill | /turkey-hill |
| Summit (storage) | /summit |
| UNIS (warehouse) | /unis |

No skill for the co-man (Nellson, MFF, Envision, others): use /to-process generic rules, say so in one line, and ask Derek for contacts and caps before drafting any notice.

## Phase 2: Plan and date the trucks (Truck Execution Board)
1. Need: the coverage plan or deficit file Derek sends (per spec, per run, lb). Ask once if it is not attached.
2. Supply before trucks:
   - On hand: /inventory-lookup-gdrive (UNIS Available column; ASMB csv has Status and Qty swapped).
   - Not there yet: NetSuite open POs via SuiteQL (PurchOrd, status B/E, ETA = transactionline.expectedreceiptdate), for every destination in the weeks in view, since they drive the dock lanes. Not the PO Tracker Google Sheet (the Drive connector returns its headers only). A PO counts only on its ETA; past-ETA POs are listed, not counted; no ETA is undated.
   - Net open TOs at the origin; say when netting could not be confirmed.
   - Per line: covered by on-hand through this run's cumulative need (later runs include earlier runs' need), else the first future PO that covers it, else no dated PO.
   - Ask Derek before netting a large co-man on-hand against need.
   - Show existing dock appointments for the origin and co-man; name docks with no appointment data (e.g. Murphy), where each PO counts as one truck.
3. Design trucks with the /to-process packing objective and caps (Derek 12/3). Before naming a truck, check NetSuite that its externalId base is unused. A truck may carry several runs' lines; it posts one TO per run.
4. Build the board by copying, never from scratch or memory: read project docs `claude/truck_execution_board_design_spec.md` and `claude/truck_execution_board_reference.html`, copy the reference, and change only the data block (LINES, trucks, CAPS, DEFAULTS, DASH, lane data, RUNL, OWNERS, rulings). After any approved UI change, update both docs the same turn. Reference look: artifact GDCNvR99u4FZMyF2LqWRAR.
5. Board behavior Derek approved (the spec holds the detail; test each with headless Playwright before publishing):
   - Hero line with each run's SLA; on or before SLA is good, after is bad, colored on the truck and the drop target.
   - Fixed bottom bay of unscheduled trucks; drag with pointer events (HTML5 drag and drop does not work); a placed truck leaves the bay until re-grabbed; no per-truck token bar.
   - Truck top line: run badge(s), reference id (UNIS-01 style), pallets vs 30, gross lb vs 44,000, stock status, pickup day, transit and delivery day, ready or to-fix. Click opens load, pickup and checks. No appointment time field.
   - Checks per truck: weight, positions, stock vs pickup date, delivery window, origin pickup load, co-man dock load, need vs loaded per material per run. Pickup suggestions minimize the max dock load ratio.
   - Every flag has a Fix or Confirm button that acts now.
   - Bulk select and move material lines or whole pallets between trucks, across runs; one mover in the truck card top bar; "Send each line back to its origin truck" on mixed trucks; empty trucks disappear.
   - Multi-stop is derived, never a button: lines from more than one origin make a multi-stop truck (stop headers, origin-colored chips, one TO per stop).
   - Dry may ride a reefer; frozen never rides dry.
   - No instruction paragraphs, footnotes or basis text; one muted as-of line.
   - Show UNIS outbound trucks and every dock outbounded to, with the co-man inbound dock cap. Dock lanes come from the Inventory Movement Dashboard schedule (Owlery loads, NetSuite TOs and POs, UNIS nightly outbound), re-pulled right before G1.
   - "Confirm before posting" (rulings) shows only after every truck has a pickup day, below the trucks; the automatic need check is its first row as a Confirmed/Denied chip.
   - The post panel is editable (co-man PO #, external ID, memo); every field defaults to the generated value per /to-netsuite-uploader; only edits that differ are stored; the memo rebuilds when a PO # is typed and reads "[PO # pending]" until then.
   - TO header employee ruling offers Samantha White, Derek, Tal Yishay and Jonathan Yue with open-TO counts now and with this run, from the dashboard TO-owner view (project doc `claude/dashboard_to_owners.md`); never invent counts.
   - Approval is valid only if it hashes to the current placements and trucks; any edit voids it.
6. Publish as ONE board page (Artifact tool, single file, iOS style, light and dark). Persist placements with the artifact db capability and read them back as the plan of record.
7. Label assumed values (SLA, dock caps, transit, earliest delivery) ASSUMED until Derek confirms. Publish open rulings as a short list: what, impact in lb or trucks, default if unanswered. A ruling exists only for a real open decision backed by a source: never for what the board already shows, for the truck design itself, for flags not proven in NetSuite, or for an alternative the plan already settles.

## Gate G1: rulings and go
Run the Phase 3 pre-flight before presenting G1. Derek answers the rulings, dates the trucks and approves on the board; the board never posts by itself. Right after publishing, poll board state every 5 minutes (send_later), read the plan back from the artifact db, verify the approval hash against the current plan and that every ruling is answered, and post the moment it is approved. If the approved plan conflicts with a ruling or rule change, fix the board, clear the approval and say why in one line. Record each ruling (dated, numbered) in the state file.

## Phase 3: Post the TOs (/to-netsuite-uploader with the co-man skill)
- One TO per run per truck, one TO per stop on a multi-stop truck. Pickup day = shipDate; delivery = the board's delivery day. All fields, names, memos, multi-stop tags and patch limits per /to-netsuite-uploader. Read one recent TO of the same lane first and copy its pattern.
- Item per line: the item on the spec's VIA record, from the plan's PM and spec ids only (Derek 12/1); never look items up in the item master by external id or call a plan PM id inactive. A spec with no active parent item (EPG-S) is not posted; route it per Phase 4.
- Header memo carries the LT number and the co-man PO numbers on every TO, vendor-direct lanes included (Barchemy TOs with no LT showed as false "Not covered"); if one cannot be tagged, tell Derek.
- Transit follows the board; flag any difference from the co-man skill in one line.
- Check each vendor-direct truck's delivery against the SLA and build date; tell Derek in one line if one lands after build.
- Post one TO per call; never blind-retry (query by externalId first); read every TO back; record TO numbers in the state file.
- Connect the plan to the dashboard in the same motion: for every posted TO write BASE.to[TO] = {r: run key, ship: board pickup day, drop: board delivery day, lines: as posted} and add the run key to BASE.meta.plans (without it, Deviation from plan and OTIF to logistics plan show NA).
- Report per truck: TO number, internal id, externalId, pickup and drop, lines, lb and pallets.

## Phase 4: Warehouse and carrier actions
Order after G1: TOs, then UNIS DNs and RNs (G2), then dashboard (Phase 5), then the co-man notice.
- UNIS origin TOs: /unis-dn-rn-creator (summary, G2, create, cross-check); UNIS inbound: RN the same way. After G2, read every DN back from WISE (GET /v2/joliet/bam/outbound/order/{DN}) and record DN, status, cases, lb and pallets per TO; check UNIS Available per DN item.
- Other origin warehouses: that warehouse's skill or /to-process pickup steps.
- Held up by material: list only trucks or runs that could not get a DN or TO because of material, with the material and the PO that fills it. The PO comes from the planner's coverage plan Note column, exactly as written (e.g. "Relies on PO LT4665 landing at UNIS"); NetSuite only confirms whether it is received. No note: use NetSuite and say the PO is not from the plan; plan and NetSuite disagree: show both and flag it.
- EPG-S from Murphy: Epogee creates the TO, not us. Post a message to #material-movements (C09V4T29R3J) tagging Savan Khurana (U09L13CH0PM): "we need N full loads of EPG-S (21 totes each, N x 21 totes total) shipped from Murphy to Assemblers. Please set up the transfer orders for pickup <weekday date> with delivery <next day>." Add the run number. Murphy transit is 1 day.
- Co-man PO numbers (Idaho: one POIC per truck): get them before posting TOs and saving DNs. If posting goes first, the PO goes only in header memos (patchable); line memos carry the co-man item number alone, never a placeholder.
- Co-man notice: /production-run-email owns the format and the Truck List workbook. Ask Derek once for equipment (Dry or Reefer) and pallets on vendor loads.
- Before anything leaves (dashboard, email, workbook), truck count and pallets per truck must match the approved board. A multi-stop truck is one truck everywhere; on the dashboard list the follower TO in EXT.rides {follower: lead}.
- Not Claude's in /pre-run: Owlery tenders, OpenDock or other appointments, COAs, warehouse pickup notices. Never list them as open items or next steps.

## Phase 5: Go live (dashboard)
Add the run to the dashboard runmap (memo regex, co-man, build date, SLA) and the plan ingredient totals, then refresh with /production-readiness-dashboard (it owns every dashboard rule). Before calling it live, confirm the run shows the right TO count and Raw materials shows no false "Not covered". Explanations (truck states, "shipped and received as expected", how short ships are caught) live on the dashboard page, not in chat.
Slack run thread at go-live: follow PRE project doc `claude/slack_run_threads.md` with `claude/run_updater.py` on the dashboard just published: one parent message plus a baseline. Destination comes from the registry only: shadow = Derek's DM (U091GPHBKPV), live = #material-movements (C09V4T29R3J) with updates as thread replies. Never post to the channel while the registry says shadow. Never @mention anyone; never use the words quote, q&t, tender or convoy there (Convoy bot and Jonathan's tag check watch that channel). Add any truck Derek accepts as late to the run's `accepted` list with a dated note.

## Phase 6: Daily while live
The scheduled tasks do the refresh: 'PRE Dashboard | Daily refresh' (9:35am CT weekdays, with Slack run-thread updates in step 6b) and the 1:30pm Owlery check-in. When Derek runs /pre-run on a live run, read the dashboard and the state file and lead with runs at risk and exact missing quantities per material (required, shipped, in transit, received, missing, what closes the gap). Draft the run email with /production-run-email (ACTION NEEDED subject if the run flipped to Action needed). When a co-man receipt export arrives for a co-man without its own receipt skill, reconcile it with /run-readiness.

## Phase 7: Receipts and close-out
ASMB: /asmb-inbound-receipts. UNIS inbound: /unis-inbound-receipts. BMC lane: /asmb-outbound and /bmc-workflow. Others: /run-readiness. Each reconciles against open inbound TOs, previews per line, gets sign-off, edits TOs to actuals, verifies, and hands Derek an ordered click list for IF and IR. Update the state file with received quantities and residual missing.

## Phase 8: Wrap-up (build date + 2 days)
Final production OTIF (delivered by the SLA, no credit for co-man exceptions), final missing quantities, lessons as skill edits. One wrap-up email draft, then stop daily emails for the run. The Slack thread wraps up automatically and the run is closed in the registry.

## Measures (on request and at wrap-up)
Production OTIF per run; days from coverage plan to posted TOs; share of TOs right the first time (no later patches); IF and IR posted same day; manual handoffs per run (target zero); drafts sent unedited.