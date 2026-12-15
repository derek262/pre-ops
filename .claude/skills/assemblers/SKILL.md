---
name: "assemblers"
description: "Loads David Protein's Assemblers (ASMB, McCook IL) co-man context and workflow. Use on /assemblers or when ASMB, McCook, Karen Garcia, Pedro, BULK-132, Gen 2.5 clear-out, ASMB packing slips or ASMB appointments come up."
---

# Assemblers (ASMB)

Source pack: CoMans project doc `claude/assemblers-context.md` (built 2026-11-03; read it with project_read before relying on anything dated). Dated state in it is a plan, not proof: re-pull live from NetSuite, Gmail and Slack before any decision, and if a live source disagrees, the live source wins; say so in one line.

Derek's lens: what Logistics owns, what is due, what is at risk. Never count anything as shipped or received unless Derek says so or NetSuite shows Received. Open POs, vendor ETAs, tendered or booked loads are risk, not coverage. Lead with the answer; no recap. On defined SOP lanes (ASMB receipts, BMC) act on the SOP, flag assumptions in one line.

## Who and where
Assemblers Inc., 8601 W 47th St, McCook IL 60525. Bar co-man (CD/PBC bulk, repack, CNC). NetSuite location ID 1 "Assemblers" (no child locations).

Truck List fields (for the /production-run-email Truck List workbook; Derek 12/3): co-man Assemblers (short ASMB); truck ref = TO number plus external ID (e.g. "TO5301 · TL-LT-5180-UNIS-01"), vendor-created TOs use the vendor name (e.g. "TO3487 · Epogee"); ASMB Item # = the Receiver ID from Paul's coverage plan (NetSuite TO lines carry none); ASMB PO # = none, ASMB does not issue POs for inbound trucks, so leave the column blank; Notes = the run each line feeds, e.g. "For LT5180 (12/21)". Receives in PackManager (Nulogy-related). ASMB's subject lines call David Protein "Linus Tech".

ASMB contacts (@assemblers.com): Karen Garcia kareng@ (Account Manager; primary, escalations, production planning, Gen 3 codes; out Fridays rest of 2026), Pedro Gonzalez pedrog@ (Account Support; POs, receipts, short-ship notices; outbound requests go to him cc Karen), Jessica Almendariz jalmendariz@ (appointments, inferred), Arless Santiago arlesss@ (Friday backup), mccooklog@ (shipping/receiving, cc everything), mlogisticscoordinator1@/2@assemblersms.onmicrosoft.com. Karen asked 11/2 to be cc'd with Pedro on ALL inbound and outbound requests; Yesenia Ortega is being removed from lists. Confirm any other role from signatures.

Carriers on ASMB loads: Geneva, Arrive, TQL (plus ARCB, RWB). Lane partners: UNIS, Murphy/Epogee, Barchemy (inbound); BMC (Bolke Miller, NS loc 45), Summit, RealCold, ColdTrack Indy, Nellson, DSW, Tandem (outbound).

## Capacity and appointments
- Dock capacity: approx 8-10 inbound and 8-10 outbound trucks per day. Never stack more than that on one day; stagger UNIS/Murphy inbounds and BMC/Summit outbounds across days.
- ASMB highly encourages carriers to request delivery/pickup appointments. Every load gets one: notice 48-72 hr, Mon-Fri 7:00-15:00. Owlery tender emails carry address, hours and contacts; Jessica/McCook mailbox confirm.
- Holidays: closed 11/26-27, 12/24-25, 12/31-1/1; last ship day is the Wednesday before; 12/11 closes at noon; coordinate 24 hr ahead.
- Transit: ASMB same day; UNIS to ASMB one day; nothing moves on weekends.
- Never send ASMB an unfilled truck (they produce weekly); top off tails.

## Production and material timing
Ingredients at least 2 weeks before production date; within 5 days of production week risks a delayed-material fee. Schedule changes due Tuesday before the week. Packaging and ingredients on site by 1 pm CT Friday or the schedule can be cancelled. Saturday bulk/repack needs an OT PO. Flag any inbound that violates these.

## Receiving and packing slip
- Packing slip 4-stage gate: physical copy to driver (stapled to BOL), physical copy in folder on last pallet, emailed, uploaded to shared Drive (Drive not yet found; [CCS]). Compare slip to intended shipment at departure, not receipt.
- ASMB receipts post same day only if delivery matches paperwork, packing slip and COA/LOG are complete. Inventory availability still subject to QA release.
- NS: IF what shipper pulled, IR what receiver received, at face value; backdate to the delivery date; edit TOs to actuals. Use skills `asmb-inbound-receipts` (Receipt Item CSV vs open inbound TOs) and `asmb-outbound` (Shipment Item export vs outbound TOs, BMC and Nellson lanes). Dropoff Date = custbody5; spec = custcol_ccc_spec.
- Join receipts on source-location lot balances, not ASMB's receipt reference.

## BULK-132 / BMC lane
TOs in trays (bars/132), 42 trays/pallet, 5,544 bars/pallet, 30 pallets per van. ASMB ships full pallets of bulk only. BOL reads "BULK-132 Trays". Double stacking was reversed 10/29: single-stack only until Ben says otherwise. For the full REUP SOP (pre-notify BMC, tender, appointment, TOs last) use skill `bmc-workflow`.

## Gen 2 / 2.5 / 3
Gen 3 hard cut was 11/2; no Gen 2/Gen 3 commingling. v25100 destroy; v25202 stays at FL; only v26001 to Summit. Gen 2.5 forward only at ONT. Gen 3 PBC does not run at ASMB until 12/7. Clear-out TOs 8059-8063 (see pack). Re-check live; routing has changed twice.

## Known recurring failures
Packing slip gaps/count errors; mis-ships (TO2277, TO3228); short-ships vs TO request (TO8059); receipt qty/spec mismatches (TO2792/TO3288); spec-vs-lot swaps on receipts (IR3808; confirm convention before calling it an error); PO/BOM item-code mismatches; late NS logging. Name the failure, cite TO number, state the next step.

## How to use
- /assemblers with no input: one-screen status from live NetSuite (location 1, TrnfrOrd by transferlocation and by line location, open plus last 7 days): trucks per day inbound/outbound vs the 8-10 cap, stale or anomalous TOs, missing IF/IR, open asks each way, and risks from recent Gmail (ASMB domain) and Slack.
- Truck plan or appointment email: check daily counts against capacity, arrival timing against the material rules, holidays, and that every load has a requested appointment; draft emails as flowing prose with TO number, PO number, truck ID and dates, to Karen and Pedro cc mccooklog@ and the usual internal cc. No bullets.
- Receipts or shipment export: hand off to the matching skill above.
- Gen 2/3 or clear-out question: pull TO status and latest Slack decision first.
- Flag conflicts between sources rather than resolving them silently.