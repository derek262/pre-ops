# BMC (Bolke Miller) Lane

Location ID **45**, "Bolke Miller (BMC-3)". These TOs move bulk bars from Assemblers to
BMC for repacking (see `bmc-workflow` for the broader logistics SOP this feeds into —
this file only covers reconciling shipments against TOs that already exist).

## Item structure

Each TO in this lane carries a **single Assembly-type line** — one item, one quantity.
Simple compared to Nellson's multi-line Parent/Spec structure.

## Quantity conversion — case count to NetSuite's native unit

NetSuite transacts these items in eaches (or a case-of-12 unit for some SKUs), but the
file's case-quantity column doesn't automatically match that unit. **Never assume the
factor is embedded in the item code name — verify it empirically** by finding a TO
where the file's summed case quantity divides the TO's ordered quantity evenly, then
use that ratio. Verified factors so far (re-verify if a new item code shows up rather
than assuming these are exhaustive):

| CSV item code | NetSuite item | Factor |
|---|---|---|
| `BULK-132-CD.V26001` | `DP-GD-CD-EA` | ×132 (cases → eaches) |
| `BULK-132-PBC` | `DP-GD-PBC-EA` | ×132 (cases → eaches) |
| `DP-GD-CR-MC6-C12` | `DP-GD-CR-C12` | ×6 (cases → case-of-12 unit) |
| `DP-GD-PS-MC6-C12` | `DP-GD-PS-C12` | ×6 (same pattern) |

**Newer file formats sometimes pre-convert this for you — check the row, don't assume
the whole file behaves one way.** Files with a "Base quantity" + "Base unit of measure"
column pair sometimes report Base quantity already in eaches (use it directly, skip the
factor) — but this has been observed to vary *by item within the same file*: e.g. one
file had `BULK-132-CD.V26001` rows already in eaches while `BULK-132-PBC` rows in the
same file still reported Base quantity in cases (apply the ×132 factor as usual). Always
check the actual "Base unit of measure" value on each row rather than trusting the
column name alone.

## Lot commitment — this lane touches lots, and it's where real problems hide

Unlike Nellson, BMC TOs start with an **empty** `inventoryDetail.inventoryAssignment`
sublist, so this workflow is responsible for populating it. Before committing:

1. Sum the file's case quantity by (TO, item, lot), convert using the factor above.
2. For every lot, check actual on-hand right now (see the SKILL.md step 6 query) — not
   from an earlier session, and not just the TO's aggregate total. A TO's total can
   match perfectly while individual lots are wrong or unavailable; this has caught real
   problems on this lane more than once (a lot the file said should have thousands of
   units actually had 162 on hand; a lot that was plentiful one day was fully depleted
   the next because other fulfillments were happening concurrently).
3. If a lot doesn't reconcile, don't force it by guessing which lot absorbs the gap —
   halt that specific TO and flag it. A blocked TO isn't permanently blocked, though —
   inventory gets replenished; always re-check fresh on a later run rather than assuming
   an old hold still applies.

## Same-day receipt assumption

This lane's shipment file only has an "Actual ship date" column, no separate receipt
event — and BMC receiving has been confirmed as same-day. Use the same date for both
`shipDate` and the `custbody5` "Dropoff Date" field (see `netsuite-mechanics.md`).

## Stale/orphaned TOs

Occasionally a TO sits in Pending Approval for weeks with no shipment activity in any
file — and when you dig into NetSuite's actual inventory, the lot the file references
turns out to already be sitting at BMC (i.e. it already shipped and was received
through some other path, and this TO is just orphaned paperwork). **Don't force-approve
and fulfill a TO like this** — check whether the referenced lot is already at the
destination location before assuming the TO just needs processing. These tend to
resolve themselves (get rejected/closed by someone else) without this workflow needing
to touch them — if a previously-flagged TO has simply disappeared from the open-TO
list on a later run, that's why; no action needed.
