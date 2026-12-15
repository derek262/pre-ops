# NetSuite Mechanics — Field Names, Payload Shapes, Gotchas

Everything here was learned by hitting real errors against a live NetSuite account, not
from the API documentation — the metadata catalog (`ns_getRecordTypeMetadata`) doesn't
surface some of what you actually need.

## Item Fulfillment / Item Receipt cannot be created via the connector

Tried four different payload shapes against `ns_createRecord` with `recordType:
itemfulfillment` (createdFrom-only, item lines referencing `orderLine`, explicit item
IDs, a flat array instead of the wrapped collection format) — all failed with either
"You must enter at least one line item for this transaction" or "invalid sublist or
line item operation... static sublist." These record types are **transform-only**: the
only way to create one is the same UI action as clicking Fulfill/Receive on the source
Transfer Order. This is a capability gap in the connector, not a permissions issue —
don't keep trying variations on this, it won't work. The Transfer Order itself, by
contrast, is a normal, fully-editable record via `ns_updateRecord` — that's the whole
basis for this skill's approach.

## Building the TO update payload

```
ns_updateRecord(
  recordType="transferorder",
  recordId="<TO internal id>",
  data={
    "shipDate": "<actual ship date, YYYY-MM-DD>",
    "custbody5": "<dropoff date, YYYY-MM-DD>",
    "item": {
      "items": [
        {
          "line": <line number, 1-indexed as it appears on the TO>,
          "quantity": <corrected quantity — omit this key entirely if there's no variance>,
          "inventoryDetail": {
            "inventoryAssignment": {
              "items": [
                {"receiptInventoryNumber": "<lot number>", "quantity": <qty for that lot>},
                ...
              ]
            }
          }
        },
        ... one object per line being touched
      ]
    }
  }
)
```

Notes:
- Only include `inventoryDetail` at all for lanes where lots get touched (BMC yes,
  Nellson no — see the lane reference files).
- Multiple lots on one line: just add more entries to the `inventoryAssignment.items`
  array; they must sum to that line's total quantity.
- Multiple lines on one TO: include one object per line inside the outer `item.items`
  array in a single call — lines not mentioned are left untouched, so a partial update
  (e.g. only touching the one line that has a real variance, leaving an already-correct
  line alone) is safe and normal.
- `quantity` and `shipDate`/`custbody5` are independent — include whichever subset of
  fields actually needs to change for that TO. Setting `shipDate`/`custbody5` to a
  value that's already correct is harmless (a no-op), so when in doubt, include them —
  it's cheaper than a second round trip if it turns out they were stale.

## `custbody5` = the "Dropoff Date" field

This does not appear anywhere in `ns_getRecordTypeMetadata`'s output under any name
resembling "drop" — the base field title is "Required Delivery Date," but it's been
relabeled on this account's custom Transfer Order form. Found by trial: an update
failed with `"Please enter value(s) for: Dropoff Date"`, and `custbody5` was the field
that resolved it (it already held ship-date-matching values on some existing TOs,
which was the tell). This requirement shows up **inconsistently** — some TOs save fine
without it, others reject the update until it's set — so just include it as a matter of
course on every write rather than waiting for the error.

## Finding the master list of open TOs for a lane

```sql
SELECT id, tranid, status, BUILTIN.DF(status) as status_label, trandate, shipdate
FROM transaction
WHERE type='TrnfrOrd' AND status NOT IN ('G','H') AND transferlocation=<location_id>
ORDER BY trandate
```

Status codes seen in practice on this account's Transfer Orders: `A` = Pending
Approval, `B` = Pending Fulfillment, `C` = Rejected, `D` = Partially Fulfilled, `G` =
Received, `H` = Closed. `BUILTIN.DF(status)` gives the human-readable label if you want
to confirm rather than memorize the codes.

## Checking real-time lot availability

```sql
SELECT il.inventorynumber, ibq.quantityonhand, ibq.quantityavailable
FROM inventorybalance ibq
JOIN inventorynumber il ON il.id = ibq.inventorynumber
WHERE ibq.item = <item_id> AND ibq.location = 1
  AND il.inventorynumber IN (<lot codes>)
```

`location = 1` is Assemblers (the shipping-from location for both lanes covered so
far). Run this immediately before writing, every time — see the lane reference files
for why (inventory here changes in real time, and a lot that was blocked in an earlier
run may or may not still be blocked now).

## Pulling ordered item/quantity for one or more TOs at once

```sql
SELECT t.id, t.tranid, tl.item, BUILTIN.DF(tl.item) as item_name, tl.quantity
FROM transaction t
JOIN transactionline tl ON tl.transaction = t.id
WHERE t.tranid IN (<TO numbers>) AND tl.mainline='F'
```

This tends to return each line 2-3 times (negative offset rows plus the positive
total) — just take the positive `quantity` value per (tranid, item).

## Getting the full TO record (line structure, spec refNames, existing lot assignment)

Use `ns_getRecord(recordType="transferorder", recordId="<internal id>")`. This is the
only reliable way to see a TO's actual line count, each line's `custcol_ccc_spec`
refName text (needed for Nellson's item matching), and whether
`inventoryDetail.inventoryAssignment` is already populated. Don't guess this structure
from the shipment file — always confirm against the real record, since destination
names, item codes, and lot numbers in the file don't always map 1:1 to NetSuite's own
naming.
