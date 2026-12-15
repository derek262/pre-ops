---
name: "unis-inbound-receipts"
description: "Reconciles a UNIS (WISE) receiving export against open inbound NetSuite Transfer Orders at UNIS Chicago and edits them to actuals so each TO can be fulfilled and received in one pass. Use for UNIS inbound receipts, modeled on asmb-inbound-receipts."
---

# UNIS inbound receipts to TO prep

Modeled on `asmb-inbound-receipts`. UNIS Chicago (NetSuite location id 152, called Joliet in WISE) records what it physically received on receiving numbers (RN) in WISE. This skill reconciles those receipts against David Protein's open inbound Transfer Orders in NetSuite, edits each TO to match the actual receipt, and hands back an ordered click list so Derek can Fulfill and Receive without touching quantities, dates or inventory detail.

Mandate: NetSuite is the source of truth for what David owns. A TO left wrong is phantom inventory. RM receipts gate Manufacturing; FG receipts gate Fulfillment.

## Scope
TO inbound to UNIS only (destination 152). Do not use for:
- Supplier POs received at UNIS (LT numbers): Procurement's IR.
- UNIS outbound (DNs): `unis-dn-rn-creator`.
- Other warehouses or ASMB: `asmb-inbound-receipts`.
- Creating new TOs: `to-netsuite-uploader`.

## Inputs
The WISE Inbound Inquiry item-level report (flat layout), one row per receipt line. Known columns from the UNIS DN/RN skill: Receipt # (RN), Status, PO # (Purchase Order No.), Ref.#, Item ID, Description (starts with the Spec ID), Expected Qty, Expected Weight, plus the received quantity and weight columns. Confirm the exact received-column headers on the first run and write them into this skill. Read it from a user export, or through the user's logged-in WISE tab with the read-only report calls described in `unis-dn-rn-creator` (never print tokens, never use write endpoints). UOM is cases (CS). One case equals one pack.

## Procedure
1. Freshness: compare the report's received dates to today. A file that ends before the TOs shipped explains most missing receipts. Say so first.
2. Build the spine from NetSuite, never from the export: open inbound TOs with `transferlocation = 152` and status not G or H (same query shape as `asmb-inbound-receipts`, with 152). Always set pageSize. Lines come back in triplets; the positive row carries the destination; quantityshiprecv on the middle negative row is fulfilled, on the positive row is received.
3. Aggregate the export: sum received cases per RN, per Spec ID (first token of Description) and lot. Rows are per receipt line; sum, never dedupe. Combined receipts carry several orders in one Purchase Order No. (for example "LT4986 & LT4767"); split on the ampersand and match each token. Normalize by stripping spaces and hyphens.
4. Match: the RN Purchase Order No. equals the TO number for TO inbound, so it is a usable join key here, but still verify by Spec ID and quantity. A mismatch is a flag, not a silent reassignment.
5. Convert units: NetSuite lb = cases x pack size from the VIA record the TO line points to (custcol_ccc_spec), not the weight WISE stores (some WISE case weights are placeholders, for example collagen PT5435 at pallet weight). Eaches lines use eaches per pack. Show both the unrounded value and the figure used.
6. Validate at the source location: confirm each lot or inventory number exists at the TO's From location and that quantityavailable (not quantityonhand) covers the write, same SQL as `asmb-inbound-receipts` step 5.
7. Preview and get sign-off, always: per TO, per line, current quantity to proposed quantity, date changes, spec changes, every anomaly. Use a multiple-choice question for genuine forks. Never write before explicit confirmation.
8. Write, using the same NetSuite mechanics as `asmb-inbound-receipts`: edit the TO to the actual received quantity (up or down); on unshipped TOs set shipDate and custbody5 to the receipt date, on partly shipped TOs only custbody5; write custcol_ccc_spec and let the spec ID derive, never hand-type it; the inventory-detail recipe (line quantity, inventoryDetail quantity and assignment quantity all equal in one payload); line is transactionline.id of the first row of the triplet; a quantity change takes two passes with pass 1 omitting inventoryDetail; SuiteQL assignment id equals REST internalId plus 1; ordered quantity cannot go below quantity fulfilled. Put risky edits in their own call. Issue ns_getRecord calls one at a time.
9. Verify every write by re-reading line quantity and assignment quantity. A line with a null assignment is not ready. Re-run the sweep immediately before telling Derek he is clear to click.
10. Deliver `UNIS_IF-IR_Click_List_<YYYY-MM-DD>.md` in the outputs folder, ordered by receipt date.

## UNIS specifics
- UNIS count in NetSuite (location 152) is the count; the WISE aging export only adds spec attribution and FEFO buckets.
- UOM trap: CS is one pack, PT is one pallet, EA is undefined. An undefined unit blocks that line, not the whole warehouse; state the pounds it hides.
- Twin items in WISE: the entry with stock wins; say which was used.
- Known weight placeholders in WISE (FC2077, FC2107, FC2078, PT5435): report as warnings, never as failed checks.
- Open RN recheck: flag any live RN whose PO is now closed, fully received, renamed, or no longer receiving at 152 (cancel only RNs Derek names).

## Output template
1. Ready to Fulfill and Receive, numbered by receipt date: TO, internal id, lane, receipt date, lines with quantity and lot. Bold anything that changed.
2. Partial: which lines to fulfill and which to leave.
3. What changed and why: cut, raised, spec substitutions with evidence, dates corrected.
4. Blocked: one short section per TO with the number and the fix.
5. Open TOs with no receipt in the export, separating real gaps from in transit.
6. Systemic items to fix upstream.
State plainly whether Derek is clear to click, and which line to leave alone on a partial TO.

Known limits: the WISE received-column headers and the RN export layout are unverified here; confirm them on the first run and update this file.