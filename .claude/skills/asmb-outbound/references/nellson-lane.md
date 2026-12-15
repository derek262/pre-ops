# Nellson-Anjou Lane

Location ID **32**, "Nellson - Anjou" (Quebec, Canada). These TOs move packaging
(wrappers, cartons) and bulk WIP/ingredient material from Assemblers to Nellson. The
mechanics here are meaningfully different from BMC — don't reuse BMC's factor table or
lot-commitment habit here without rereading this file.

## Item structure

TO lines here carry `custcol_ccc_parent_id` and `custcol_ccc_spec_id` (the same
Parent/Spec structure used in the original Assemblers RM-receiving protocol) rather
than BMC's single simple line — **multiple lines per TO is the norm**, not an edge
case. Read the full TO record before assuming how many lines it has.

## Quantity — use "Base quantity" directly, no factor needed

For this lane, the file's **Base quantity column is already expressed in the item's
native NetSuite unit** — eaches for wrapper/packaging items, pounds for bulk WIP items
like "Completed Peanut Crisp" or "Completed Vanilla Crisp." Just sum Base quantity per
item code per TO line and use it as the corrected line quantity directly. The **Case
quantity column is a different, packaging-specific unit (e.g. "Roll") and is NOT what
NetSuite wants here** — don't accidentally use it the way BMC's case-quantity column
gets used.

## Matching file item codes to the right TO line

The file's item codes and lot codes don't correspond to NetSuite's Parent ID/Spec
ID/lot numbers directly — there's no shared numbering scheme, so don't try to match by
code. What does work: **matching by the spec's `refName` text via flavor abbreviation.**
For example, file item `178WFB-V25202` ("Wrapper FUDGE BROWNIE") matches the TO line
whose `custcol_ccc_spec.refName` is "Gold - Fudge Brownie Wrappers V25202" — FB = Fudge
Brownie. Always confirm the match by actually reading the TO line's spec `refName`
rather than assuming from the file's description text alone; treat the abbreviation as
a strong hint, not ground truth.

## Do not touch lots on this lane

Confirmed directly by Derek: **for Nellson, only edit line quantities — leave
`inventoryDetail.inventoryAssignment` alone entirely.** These TOs already arrive with
lots pre-populated (NetSuite appears to auto-commit lots for these item types at order
creation, unlike BMC's bars which start empty), so there's nothing for this workflow to
fill in on that front. If a quantity correction changes a line's total, don't try to
reconcile the existing lot assignment to match — that's not part of this lane's scope.

## Dropoff date varies — always ask, don't assume a fixed offset

Unlike BMC's same-day assumption, Nellson-Anjou transit time is genuinely variable —
observed anywhere from 1 to 3 days across different shipments on this lane. There's no
reliable fixed rule to fall back on. When a TO needs its `custbody5` "Dropoff Date"
field set (see `netsuite-mechanics.md`) and there's no existing value or clear signal,
ask what the actual or expected delivery date is rather than guessing an offset — "2
days after ship" has been the answer more than once, but don't treat that as a standing
rule without confirming it applies to the specific TO in question.

## Variance tolerance

Same general judgment call as BMC (see SKILL.md step 5), but variances on this lane can
run much larger than BMC's typical "one case" slop — one line came in at 52% over the
ordered quantity (a legitimate consolidated shipment, confirmed after asking) — so lean
toward flagging anything that isn't a small, clearly-rounding-scale difference before
writing it.
