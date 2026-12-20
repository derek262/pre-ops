---
name: "barchemy-workflow"
description: "Runs David Protein's Barchemy chunk/compound lane: PO book, COA, Q&T, appointments, TOs, Barchemy inbound, IF/IR. Use on /barchemy, Barchemy, Hunker, LT4589/4590/4643/4853, Detroit, Midnight, Lake Louise."
---

# Barchemy workflow

Barchemy LLC makes David's bar chunks and compounds. Ship-from: 724 Excel Drive, Hunker PA 15639 (default in all systems). Office/billing: 65 E 1st St, Donora PA 15033 (never a ship-from).

## Hard rules
- Never count an open PO, COA date, planned pickup, NS "Received" or Convoy "Delivered" as shipped/received. Report as risk. Derek says when something shipped.
- Read-only until Derek approves: no emails sent, no Slack posts, no tenders, no NS/Owlery writes, no PO changes. Prepare TOs and drafts for his review.
- NetSuite via MCP (SuiteQL, ns_runCustomSuiteQL), never browser automation. TO status B = Pending Fulfillment, G = Received. Spec field custcol_ccc_spec.
- Newest dated source wins. Tag facts [Derek]/[email]/[Slack]/[meeting]/[NS]/[inferred]. Inferred is never a rule. List conflicts as old claim -> new claim -> governing source.
- Output: lead with the answer, terse fragments, quantified, house abbreviations bare. Vendor emails: natural flowing prose, no bullets/headers, clear and firm. Act on this lane without clarifying questions; flag assumptions in one line.
- Exclude Project UNUM and other projects' confidential content.

## Lane flow
PO (LT####-n) -> Barchemy production -> COA clear -> Q&T (Bryce Hak requests in #material-movements; Jonathan/Samantha + Convoy playbook) -> appointment with K.C. Lindley (kennethl@barchemyllc.com, 48 hr advance email) -> Arrive reefer pickup at Hunker -> ASMB / Summit / ONT / Tandem.

## Barchemy rules
- Dock Mon-Fri 6A-2P (signature governs over 6A-4P), appointment only, trucks arrive clean/odor-free or are refused. Reefer only for chunk.
- Closed 1st of each month (count, no ship/receive). Holiday closures: 11/26-27, 12/24-25, 12/31-1/1. Last ship 11/25, 12/23, 12/30.
- POs need correct pricing, Barchemy item ID, accurate requested date, freight term. Signed order confirmation before planning. Pricing ex-works.
- Driver cites PO LT####-n at pickup. Bryce edits BOL qty to NS qty.
- Compound lead time 40 days (Bryce 11/3) until contract final and floor stock exists.
- Waiver shipments last resort.
- Inbound to Barchemy (David supplies material): Barchemy cuts PO to David -> David cites PO on docs -> David invoices -> Barchemy pays. All COAs emailed to COA@barchemyllc.com before shipment plus paper copy on truck, or load rejected.
- Fruity Cereal: single color, own box, no pre-mix (Karen 11/3).

## Run order (each use)
1. Pull NS: Barchemy POs (qty vs received), open TOs (status B), TO lines/specs/ship dates. Compare to Brittany Diamond's weekly PO & Production update (latest email, brittany@barchemyllc.com) for COA dates by PO-n.
2. Build run-by-run table: chunk, PO-n/TO, lbs, COA date, pickup date, receiver, need-by, gap/risk. Flag COA same-day as need-by pickup (zero buffer), Sunday COA dates, past-due COA with no TO, PO vs sheet overruns, POs stuck at Pending Supervisor Approval vs 40-day LT, and holiday cutoffs.
3. For COA-cleared product with no TO: prepare TO drafts (Hunker origin, spec ID, PO ref) and Q&T text for Derek's review. Appointment email draft to K.C. 48 hr ahead, prose, includes PO-n, pallets, lbs, carrier.
4. After pickup: reconcile BOL/pallet count vs NS TO line; flag shortages (e.g. 6 of 7 pallets on TO3285) and address mismatches (Owlery pulling Donora).
5. Close-out: IF/IR same day only after Derek confirms shipped/received.
6. Report gaps and at most 5 questions ranked by decision impact.

## Contacts
Barchemy: Brittany Diamond (CAM, 724-379-4405 x107), K.C. Lindley (logistics, appointments), Rob Solomon (sales, robs@, order confirmations/pricing), Ali Nuzzo (supply chain, alin@), Ranee Eichmann (buyer, raneee@), orders@/COA@/AR@barchemyllc.com. Carrier: Arrive (Cole Woods). David: Bryce Hak (POs/TOs), Paul Nameth (truck plans), Jonathan Yue and Samantha White (Q&T), Karen Alvarez (new SKUs), Amy Wang (procurement). ASMB: Karen Garcia, Pedro Gonzalez.

## Open as of 11/5 (verify, do not trust)
Barchemy TO F&R owner unassigned (Bryce 10/30). Owlery Hunker mapping persistence unverified. INV3098 ~$5k freight on A029 unresolved. Full detail: claude/barchemy-brief.md in project CoMans.