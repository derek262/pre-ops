---
name: "asmb-inbound-receipts"
description: "Reconciles an Assemblers \"Receipt Item\" CSV against open inbound NetSuite Transfer Orders and edits them to actuals — quantity, ship/dropoff dates, spec and lot detail — so each TO can be fulfilled and received in one pass. Use for ASMB inbound receipts, not outbound shipment exports."
---

# ASMB inbound receipts → TO prep

Assemblers (ASMB) exports a **"Receipt Item"** CSV of what they physically received. This skill reconciles that file against David Protein's open inbound Transfer Orders in NetSuite, edits each TO to match the actual receipt, and hands back an ordered click list so Derek can Fulfill and Receive without touching quantities, dates or inventory detail.

**Mandate:** NetSuite is the source of truth. RM receipts gate Manufacturing's ability to build FG; FG receipts gate Fulfillment's ability to ship. A TO left wrong is phantom inventory.

## When to use

Trigger on: an ASMB "Receipt Item" CSV (any numbering — `Receipt Item 14.csv`), "here's the assemblers inbound," "edit my TOs to match," "so I can just IF and IR," "reconcile this receipt file," or a bare question about whether a specific inbound TO is ready to fulfill.

**Do NOT use for:**
- An ASMB **"Shipment Item"** export (material leaving ASMB for BMC or Nellson-Anjou) → `asmb-outbound`
- Building trucks, netting deficits, or creating new TOs → `to-process`, or `bmc-workflow` for the BMC REUP lane
- Posting brand-new TOs → `to-netsuite-uploader`

## Inputs

The CSV columns that matter: `Receipt`, `Receipt status`, `Item code`, `Lot code`, `Base quantity`, `Case quantity`, `Received at`, `Receipt reference 1`, `Receipt reference 2`, `Receive Order expected quantity`.

Rows are **per physical pallet** — identical-looking rows are separate pallets, not duplicates. **Sum, never dedupe.**

## Procedure

### 1. Freshness check

Compare the file's `Received at` range to today. Call out staleness before reconciling anything — a file that ends before the TOs shipped explains most "missing" receipts and is not a gap.

### 2. Build the master list from NetSuite first

Never start from the CSV. Query the open inbound TOs and use that as the spine:

```sql
SELECT t.id, t.tranid, t.status, BUILTIN.DF(t.status) AS statusname, t.trandate
FROM transaction t
WHERE t.type='TrnfrOrd' AND t.transferlocation = 1 AND t.status NOT IN ('G','H')
ORDER BY t.tranid
```

`transferlocation = 1` is Assemblers. `G` = Received, `H` = Closed. Starting from the CSV silently misses every TO that shipped and was never receipted — which is exactly the set worth flagging.

Then pull header dates and lines:

```sql
SELECT t.id, t.tranid, t.trandate, t.shipdate, t.custbody5, t.memo, t.externalid
FROM transaction t WHERE t.id IN (...)

SELECT t.tranid, tl.transaction AS tid, tl.id AS lineid, tl.linesequencenumber AS seq,
       BUILTIN.DF(tl.item) AS itemname, tl.quantity, tl.quantityshiprecv,
       tl.custcol_ccc_spec, BUILTIN.DF(tl.custcol_ccc_spec) AS specname,
       tl.custcol_ccc_spec_id AS specid, BUILTIN.DF(tl.location) AS fromloc
FROM transactionline tl JOIN transaction t ON t.id = tl.transaction
WHERE tl.transaction IN (...) AND tl.mainline='F' AND tl.taxline='F' AND tl.item IS NOT NULL
ORDER BY t.tranid, tl.id
```

Always set `pageSize` — the default caps at 100 rows and silently truncates.

**Lines come back in triplets** (two negative rows + one positive) per real line. The positive row carries the destination location. `quantityshiprecv` on the **middle negative** row = quantity **fulfilled**; on the **positive** row = quantity **received**.

### 3. Aggregate the file

Sum `Base quantity` per TO reference + item code + lot code. Parse both reference columns; split on commas and whitespace; normalize by stripping spaces and hyphens before matching, because some TOs use the load id as the tranid (`TOALG - LT4494`, `TO - LT4348`) and a `TO\d+` regex misses them.

**BULK-144 unit convention:** ASMB's `Base quantity` is eaches (bars); NetSuite transacts these in **cases**. Divide by 144, or just use the CSV's own `Case quantity` column — it matches the NetSuite line quantity directly.

### 4. Match file rows to TO lines

Match on the TO line's **spec refName / item semantics**, not the CSV description. ASMB item codes map to specs, not to NetSuite item names (`365269ESR` and `056` are both Glycerin; `160458` is Omya Collagen; `Huakang` is Maltitol BS1008).

**The receipt reference is not a reliable join key.** ASMB routinely splits one truck's pallets across two TO references. Reconcile against the **source location's own lot balances** — when the case counts match NetSuite's lot balances at the From Location exactly, that settles where the receipt belongs, regardless of the label ASMB put on it. Do this before concluding a TO is short.

### 5. Validate at the source location

For every line about to be assigned, confirm the lot exists **at the TO's From Location**:

```sql
SELECT inv.id AS invnumid, inv.inventorynumber, BUILTIN.DF(inv.item) AS itemname,
       BUILTIN.DF(invloc.location) AS loc, invloc.quantityonhand, invloc.quantityavailable
FROM inventorynumber inv
JOIN inventorynumberlocation invloc ON invloc.inventorynumber = inv.id
WHERE inv.inventorynumber IN (...) AND invloc.location IN (...)
```

This is where most blockers surface. **`quantityavailable`, not `quantityonhand`, is what the write is validated against** — a lot with 220,706 on hand but 26,306 available (the rest committed to other TOs) rejects any assignment above 26,306.

### 6. Preview, then get sign-off — always

Never write before showing a per-TO, per-line preview: current qty → proposed qty, date changes, spec changes, and every anomaly flagged. Get explicit confirmation. This gate is non-negotiable; it exists because hand-typed spec IDs once put a Crisp spec on Collagen lines and escalated.

Use a multiple-choice question for the genuine forks (which spec to substitute, how to handle a line with no receipt, whether to write at all) rather than prose.

### 7. Write

Quantity policy: **edit the TO to the actual received quantity**, up or down. Don't receive a different quantity against an unchanged order.

Date policy: on unshipped TOs set both `shipDate` and `custbody5` (Dropoff) to the file's `Received at` date. On partially or fully shipped TOs set only `custbody5`. Format `YYYY-MM-DD`.

Spec policy: write `custcol_ccc_spec` (the Vendor Item Attribute internal id) and let `custcol_ccc_spec_id` auto-derive. **Never hand-type a spec ID.** Find the valid specs for a parent with:

```sql
SELECT v.id AS viaid, v.name AS specname, BUILTIN.DF(v.custrecord_ccc_vqp_spec) AS specid,
       v.custrecord_ccc_vqp_consumption_priority AS prio, v.isinactive
FROM customrecord_ccc_vendor_quantity_price v
WHERE v.custrecord_ccc_vqp_item = <parent item id>
```

Substituting a spec is allowed **when it sits under the same parent**. Prefer the active VIA with the lowest consumption priority that actually has stock at the source location.

### 8. Verify every write

Success responses on this endpoint are not trustworthy. Re-read from NetSuite and confirm line quantity **and** the assignment sub-quantity:

```sql
SELECT t.tranid, BUILTIN.DF(t.status) AS st, t.shipdate, t.custbody5,
       tl.linesequencenumber AS seq, BUILTIN.DF(tl.item) AS itemname, tl.quantity,
       tl.custcol_ccc_spec_id AS specid, ia.quantity AS assignqty,
       BUILTIN.DF(ia.inventorynumber) AS lot
FROM transactionline tl
JOIN transaction t ON t.id = tl.transaction
LEFT JOIN inventoryassignment ia
  ON ia.transactionline = tl.id AND ia.transaction = tl.transaction
WHERE tl.transaction IN (...) AND tl.mainline='F' AND tl.taxline='F' AND tl.quantity > 0
ORDER BY t.tranid, tl.linesequencenumber, lot
```

A line with a null `assignqty` is not ready to fulfill. Run this sweep again immediately before telling Derek he's clear to click.

### 9. Deliver

Write the click list to `/mnt/user-data/outputs/ASMB_IF-IR_Click_List_<YYYY-MM-DD>.md`, ordered by receipt date. Then append a batch record to the `project_asmb_inbound_receipt_lane` project memory: what was prepped, what was blocked and why, and any new NetSuite mechanics learned.

## NetSuite write mechanics

These are hard-won. Getting any one wrong produces a silent no-op or a misleading error.

**The inventory-detail recipe.** Writing `inventoryAssignment.items[].quantity` alone returns success and does nothing. Send line quantity, `inventoryDetail.quantity` and the assignment quantity **all three in one payload, all equal**:

```json
{"item":{"items":[{"line":4,"quantity":30600,
  "inventoryDetail":{"quantity":30600,
    "inventoryAssignment":{"items":[
      {"internalId":381824,"issueInventoryNumber":{"id":"11798"},"quantity":30600}]}}}]}}
```

**`line` is `transactionline.id`, NOT `linesequencenumber`.** For each real line it is the lineid of the **first** row of its triplet = (positive row's lineid − 2). TOs do not all start at 1 — one TO's two lines were 4 and 7; another's five were 7/13/16/19/22. Read lineid from SuiteQL. A wrong `line` makes REST try to create a new line and fail with `"Please enter a value for Amount."`

**Changing a quantity takes two passes, and pass 1 must omit `inventoryDetail` entirely.** Sending the full payload first fails with `"Please configure the inventory detail for this line."`
- Pass 1: `{"line":N,"quantity":X}` only — header dates can ride along in this call.
- Pass 2: the full recipe above.

No quantity change means one pass is enough.

**SuiteQL `inventoryassignment.id` = REST `internalId` + 1.** Subtract 1 when feeding a SuiteQL-sourced id into `ns_updateRecord`, or read the REST internalId from a full `ns_getRecord`. A wrong internalId gives the same misleading "configure the inventory detail" error.

**Creating vs updating an assignment:** omit `internalId` to create on an empty list; include it to update an existing one. Existing assignments often sit at `quantity: 1` as a placeholder — they must be rewritten to the real quantity.

**Multi-lot lines** (BULK-144 items) take several assignment entries on one line, summing to the line quantity.

**Put risky edits in their own call** — a spec change alone, then quantities, then assignments — so one rejection can't roll back good lines. Untouched lines are preserved; send only what you're changing.

**`ns_getRecord` with `fields=item` returns an empty sublist.** Sublists only come back on a full getRecord. And it throws HTTP 429 if several fire in parallel — issue them one at a time.

**Ordered quantity cannot go below `quantityFulfilled`** — REST rejects with "Transfer orders can not be overfulfilled or overreceived." The IF must be edited down in the UI first.

## Known blocker patterns

Recognize these on sight and report them as systemic, not as one-off line problems.

**Spec not at the source location.** A TO built on a spec that has never been at its From Location. Check all locations for that spec, and check what the source *does* hold on the same parent. If a same-parent substitute exists with stock, propose it with the quantities as evidence. Flag every sibling TO in the same wave carrying the same bad spec — these come in batches of three to five.

**Gen-2 / Gen-3 item split.** Lots land on the legacy `DP-GD-*` item while the TO transacts on the `BULK-144-*` item, so the assignment fails for the difference. Fix is an IA moving the balance onto the BULK item at the source.

**Already receipted, residual only.** A TO shows open but the IF and IR are posted at exactly the file's numbers; it's held open by an ordered-vs-fulfilled gap. Don't put these on the click list — the action is an IF edit in the UI or a close. Quantify the phantom in-transit so it registers.

**Partial IF with a fractional residue.** Ordered 1,600, received 1,600, IF posted 1,035.3755. Needs a second IF/IR in the UI; the fractional figure usually means a UOM conversion artifact worth investigating upstream.

**Float residue.** A TO reads "Partially Fulfilled" with every line fully fulfilled and received, held open by something like 3.67E-5 lb. The action is to close the order, not to click anything.

**Availability cap on a small increase.** When several open TOs commit the same lot, a tiny quantity increase can be rejected for lack of availability. Rather than leave a line half-assigned and stall the IF, revert to the fully assignable quantity and flag the variance — a rounding-scale delta is not worth blocking a truck.

## Output template

The click list leads with what Derek can act on and keeps the reasoning below it:

1. **Ready to Fulfill + Receive** — numbered, ordered by receipt date, one row per TO: tranid, internal id, lane, receipt date, lines with quantity and lot. Bold anything that changed.
2. **Partial** — which lines to fulfill and which to leave at zero.
3. **What changed and why** — quantities cut, quantities raised, spec substitutions with the evidence, dates corrected.
4. **Blocked** — one short section per TO: what's wrong, the number, and the specific fix.
5. **Open TOs with no receipt in the file** — table with ship/dropoff dates, separating real gaps from in-transit.
6. **Systemic items worth fixing upstream.**

State plainly whether he is clear to click. If a TO is partial, say which line to leave alone.