---
name: "repack-loop"
description: "Runs David Protein's ASMB to BMC to Summit repack loop with Geneva's drop-trailer program. Use on /repack-loop, the Geneva drop program, weekly BMC loop planning, trailer pool status, or loop KPIs."
---

# Repack Loop (ASMB → BMC → Summit, Geneva drop trailers)

Master workflow for the BULK-132 repack loop. This skill owns the cross-site flow: Geneva's drop-trailer program, the weekly cadence, the trailer pool and the loop KPIs. Site rules stay in their own skills; load them, don't copy them.

Usage: `/repack-loop` (status) · `/repack-loop plan <week>` (weekly plan) · `/repack-loop board` (daily trailer board) · `/repack-loop close` (close-out) · `/repack-loop kpi` (KPI pull) · `/repack-loop <question>`.

## Step 0 — Load context (every run)
1. Freight project `claude/geneva-drop-trailer-program.md` (program rules, people, loop, open items). This is the governing source for the loop.
2. Skill `assemblers` (ASMB contacts, dock cap 8-10/day, appointment windows, packing slip gate, holidays).
3. Skill `bmc-workflow` (volume math, pre-notification, receiving requirements, TO creation, packets).
4. Skill `summit` (appointments by 3 PM day before, release emails, receiving, location 24).
5. Memory: BMC lane file (TO units, Geneva rates, lane manager David).
6. If an ASMB drop/preload conversation has been added to the program doc, apply it; until then treat ASMB preload timing as an open assumption and flag it in one line.

## Governing decisions (Derek, 11/19/2026)
- Single stack only until Derek says double stack (plastic trays). Use the single-stack truck math.
- Geneva books BMC appointments for this lane, weekly by load count. This replaces per-load carrier booking through bmcshippingdept@ in `bmc-workflow` Part 3. BMC pre-notification (POs entered before booking) still applies.
- On drop loads, hook/drop appointment times replace the "pickup = drop-off minus 4 hours" rule. Flag if Derek hasn't confirmed this for the run.
- Launch 11/24/2026. Ignore Thanksgiving for launch planning unless Derek raises it.
- Precedence when sources conflict: Derek's latest statement > program doc > site skill > older SOP text. Flag the conflict in one line, don't resolve silently.

## The loop (model)
ASMB McCook (2 dedicated doors, preloaded) → BMC receiving (~1.5 hr) → around building → BMC shipping (preloaded outbound) → Summit Cold → back to McCook.
- BMC: receiving and shipping are opposite sides; two check-ins; drop full + hook prior empty at receiving (3-door shuffle), drop empty + hook preload at shipping. Outbound drops dry only.
- Only the 8 AM pair is a guaranteed drop-and-hook. Noon pair goes live if 8 AM trailers aren't emptied. BMC never holds loaded trailers overnight.
- Inbound appts 6 AM-2 PM, outbound 6 AM-4 PM, booked about a week out. Short-notice inbound may be refused; outbound flexible.
- Pool estimate ~6-8 trailers at 4 loads/day, ~2 loops/driver/day [inferred].

## Workflow A — Weekly plan (`plan`, run Monday)
1. Volume: production schedule → bars → trays/pallets → trucks using `bmc-workflow` Part 1 (single stack, 30 pallets/van). Also outbound cartons → trucks (420/pallet, 44/van) and BMC repack cap ~60-62 pallets/day.
2. Pair the trucks by day: 2 × 8 AM drop, 2 × noon, extra as live. Flag any day over 4 inbound (needs more drivers/trailers or more live unloads) and any day over ASMB's 8-10 truck cap with other lanes counted.
3. Inbound/outbound balance per day: flag days where BMC outbound ≠ inbound (empty surplus or shortage at BMC shipping).
4. Pre-notify BMC (Nicholas L'Heureux, Jill Shatley) with POs per `bmc-workflow` Part 2. Wait for confirmation.
5. Draft the weekly schedule email to Geneva (Derrick, Jim; cc Steven, Sam, logistics@): appointments by load count for BMC inbound, BMC outbound preload pickups, ASMB preload hook times, Summit deliveries. Flowing prose plus an attached schedule file.
6. Summit: confirm each BMC → Summit delivery appointment is booked by 3 PM the day before (`summit` rules).
7. ASMB: draft the preload request to Karen and Pedro cc mccooklog@ (prose, TO/truck IDs, dates), per `assemblers`.
8. TOs last: create once Geneva/BMC times are confirmed, per `bmc-workflow` TO section and `to-netsuite-uploader`. Put appointment times in memo.
9. Output: week table (day, load ID, leg, appt, drop/live, trailer source), flags, drafts. Nothing sent; Derek sends.

## Workflow B — Daily trailer board (`board`)
Table of every pool trailer: ID, location (ASMB door, BMC receiving, BMC shipping, transit, Summit), state (empty/full/preloading), since when. Pull from Owlery/Convoy, Geneva updates and Gmail. Flag: noon pair went live, trailer at a site > 1 day, BMC shipping without a preload, ASMB doors empty at close. Escalation: BMC "per Steve" → Jose → Steven cell; Geneva Jim → Derrick; ASMB Pedro → Karen; Summit cservice@ → Janice.

## Workflow C — Close-out (`close`)
- ASMB → BMC: IF from ASMB shipment export via `asmb-outbound`.
- BMC IR: drops can be unloaded later the same day or worst case next morning; IR on BMC's actual receipt date, not drop time. Flag drop with no IR > 1 business day.
- BMC → Summit: IF on hook; IR when Summit confirms receipt (next morning).
- Gap table per `summit` close logic. Never count anything as shipped/received until Derek says so or NS shows it.

## Workflow D — KPIs (`kpi`)
Per day/week: minutes per loop; noon pair drop vs live; driver wait minutes; loads/driver/day; trailers by site; BMC IR lag; inbound appt requests refused; cost per load vs Arrive baseline (savings $110/load, net $60 after lane manager fee). Feed Wednesday check-ins (first: 12/2 with Derrick).

## Rules
- Read-only on external systems; drafts only.
- NetSuite via MCP connector only.
- Emails: flowing prose, no bullets; vendor tone clear and firm.
- Lead with the answer; terse; quantified; extras one line max.
- Keep the program doc current: after any decision, propose the edit to `claude/geneva-drop-trailer-program.md` and write it back once Derek confirms.