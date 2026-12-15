---
name: "mountaintop-workflow"
description: "Runs David Protein's Mountaintop Beverage (MTB) RTD lane end to end: run readiness, inbound, release-to-ship, MTB to Roadtex TOs, tender and OpenDock emails, IF/IR close-out. Use for /mtb, MTB, Mtop, Mountaintop, LT4910 or RTD runs."
---

# Mountaintop Beverage (MTB) Workflow

Lane: MTB (6000 Rail St, Morgantown WV 26501) tolls David's RTD protein shakes, 12 oz PET. Inbound = RM + packaging to MTB. Outbound = FG MTB -> Roadtex (Greenfield IN) via Arrive, dry van. Derek = primary POC for inbound and outbound logistics.
Full context lives in CoMans project: `claude/mountaintop-brief.md` (facts, contacts, conflicts) and `claude/mountaintop-context.md` (OpenDock + directions). Read the brief first; newest dated source wins.

## Standing rules (apply every time)
- Read-only until Derek approves. TOs are prepared for his review, never posted to NetSuite unprompted. Emails drafted, never sent.
- NetSuite via MCP connector only. No browser automation.
- Never count anything as shipped or received. Open PO, ETA, planned pickup, or release email = risk to report, not coverage. Derek says when something shipped. NS status is reported as the NS record.
- SOP lane: act without clarifying questions; flag assumptions in one line.
- Replies: lead with the answer, terse fragments, quantified, house abbreviations bare. Emails: natural flowing prose, no bullets or headers; vendor tone clear and firm.
- Keep David voices to MTB small; address Ally for material, Justin/Theresa for shipping, Jake for schedule; cc Allison. Ben Moore now carries MTB comms.

## Constants
- NS locations: Mountaintop Beverage 125; RoadTex - Inbound, RTD 159 (ship-to for FG TOs); Roadtex - David Protein 143. Never use "DO NOT USE RoadTex - Indy" 156.
- Items: DP-RTD-VAN-C12 (MTB FG 04512), DP-RTD-CHOC-C12 (FG 04511; NS id 4145), DP-RTD-CCM-C12 (new on 11/16 run). Quantity in cases (12 ct).
- Pallet = 182 cases. Full truck = 20 pallets = 3,640 cases, ~41,400 lb (2,070 lb/pallet planning basis), dry van, class 60. Tails run short (TO2952: 2,913 cases, 17 pallets, 34,019 lb). [Confirm pallet weight basis with MTB; 2,075 and interlock unverified.]
- Lot = month-day-year code from MTB release email (e.g. SEP2727). Spec ID is the NS lot. TO header: EXW, custbody5 = dropoff date, Owlery sync on. Drop-off = Owlery Delivered Date.
- Roadtex dock address: [confirm 6817 W 300 N vs 6484 W 300 N before any BOL].
- Hours: outbound 7 days 7a-5p; inbound M-F 7a-3p (milk may be overnight); 1-hr unload windows; receipt posted within 24 hr. 30 appointments/day across MTB customers. Plastic seals.
- Holiday: closed 11/26, 12/25, 1/1; ship-only 11/27 (also ships 11/28-29), first receiving 11/30; 12/24 ship-only, back 12/26; 12/31 normal; 1/2 back.

## Phase 1: Run readiness (T-6 wks to run start)
1. Pull the PO (LTxxxx) from NS and the matching tab of the Production Readiness Tracker (Drive, "David / Mountaintop | Production Readiness Tracker").
2. Confirm PO status in NS (Pending Supervisor Approval vs approved) and that MTB accepted in writing. Accepted PO is firm, non-cancellable.
3. For each tracker line: inbound ref, qty, UOM, est. delivery, status, COA, MTB receipt confirmation. Blank = at risk. Report count at risk vs total items.
4. Rule: ingredients at MTB >=2 wks before run; suppliers need a hold instruction or they ship on ready date (caused ~5 unplanned pallets). Flavors lead 8 wks. EPG totes plugged in ~7 days ahead (longer in winter).
5. Output: readiness table (item, need-by, ETA, owner, risk). Chase list to Ally. No coverage credit for ETAs.

## Phase 2: Inbound
- Owners: Sky = UF milk (MMPA 36 hr notice, TC Jacoby 24 hr); Amy = packaging; Matt Kandrac = other materials; Paul = inventory/TO booking; Derek/Jonathan Yoh = tender.
- Each inbound load: Owlery tender with Load ID + contents a few days ahead; Ally books OpenDock inbound slot by load type (Dry ingredients / Packaging Components & Misc / Bulk Liquid).
- Check holiday windows and MTB hours before choosing a drop date.
- Update tracker inbound ref + ETA; MTB receipt confirmation only when MTB confirms.

## Phase 3: Production notice -> release
- "PRODUCTION END" email = made, not shippable. "RELEASED" email (it@ to releasedlotsdavid@, sends 6a/noon/6p/midnight) = available to ship. 5-day free storage from QA release, then $15/pallet/day.
- Size trucks to RELEASED lots only, net of damage and QA samples (8/18 short-ship lesson).
- Capture per lot: lot code, flavor, cases released, release date.

## Phase 4: Outbound TO build (prepared for review)
1. Inputs: released lots + Roadtex/Big Geyser demand. Big Geyser (57-65 48th St, Maspeth NY) direct orders: keep Dylan Phaneuf in loop; retail orders should be full pallets.
2. Build trucks: 20 pallets / 3,640 cases per van; one tail; never split a lot across trucks without noting it. Show pallets, cases, lb per truck.
3. One TO per truck: from loc 125, to 159, items in cases, lot from release email, ship date, dropoff date (custbody5). Use skill `to-netsuite-uploader` for create/verify mechanics.
4. Present a review table (TO#, truck, flavor, lot, cases, pallets, lb, ship date, drop date). Flag assumptions in one line. Post only after Derek approves.

## Phase 5: Tender + appointments
- Tender through Owlery to Arrive (preferred; Johnny Ashman, Cole Woods). Awarded rate $1,300.28/load; any quote above it = flag.
- Docs (Load ID + contents) to MTB a few days before pickup. Draft broker/appointment email (prose) for Derek.
- MTB shipping appointment via OpenDock (Justin confirms): load type Shipping/Finished Goods (60 min), all docks. Contacts: Theresa Hennen (main), Matthew Reichard (Fri-Sun), Justin Smyth.
- Last-minute qty changes allowed if updated paperwork reaches MTB by 8am ET; else pickup slips a day plus fee.

## Phase 6: Close-out
- IF = picked up, IR = delivered. Date = when freight actually moved. Same-day logging. Drop-off = Owlery Delivered Date.
- Collect PODs from Arrive and load into Owlery. Reconcile cases shipped vs TO; short ships get an MTB credit request.
- Reply to invoice issues with Jonathan Yoh: invoice vs awarded rate ($1,600 vs $1,300.28 dispute open).

## Phase 7: Post-run
- Ask Ally for post-run consumption report (starting inventory, consumption, ending inventory); it needs chasing every run.
- Yield: MTB does not compute it. Loss allowance 4% (run 1 = 4.64%); reimbursement claim by written request within 30 days.
- Update the brief: volumes, lots, lessons.

## Open items to carry (see brief section K)
LT4910 inbound dates blank; LT4910 NS approval; LT4846 destination (MTB vs UNIS); net-new item setup at MTB; pallet label fixes; freight invoice dispute; Roadtex address; pallet weight basis.

## Output defaults
- Status asks: answer first, then the table. Spreadsheets fully linked (live formulas, Derek's hardcoded rules highlighted).
- Weekly update: "Updates" by business line (RTD/MTB as its own line), then Last week's WIG / This Week's WIG, terse fragments.