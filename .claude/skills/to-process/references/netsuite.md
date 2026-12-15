# NetSuite Transfer Order creation — reference

Read this before creating any TO. The pattern below is what makes TO creation
succeed on the first try instead of needing a manual NetSuite-UI fix
afterward.

## Method

Create Transfer Orders directly via the connector: `ns_createRecord`,
recordType `transferOrder`. The deliverable is posted TOs in NetSuite — not
a CSV. A review spreadsheet is fine as an interim check, but "done" means the
TOs exist and are in "Pending Fulfillment" status in NetSuite, ready for
Derek to approve/fulfill.

## Header fields

| Field | Value |
|---|---|
| `customForm` | `{id: 628}` — "David Protein - Transfer Order" |
| `subsidiary` | `{id: 4}` |
| `location` | `{id: <source>}` — the FROM location |
| `transferLocation` | `{id: <destination>}` — the TO location |
| `employee` | `{id: 971}` — Derek |
| `tranDate` | **must be ISO `YYYY-MM-DD`.** `M/D/YYYY` returns HTTP 400. |
| `memo` | free text |
| `externalId` | the TO / truck-doc ID: `TL-LT-{Production#}` |

## Line fields

```
item.items: [
  {
    item: { id: <internalId> },
    quantity: <qty>,
    custcol_ccc_spec_id: <SpecID>
  },
  ...
]
```

RM lines default to base UOM (pounds), so `units` can usually be omitted for
those. Created status is "Pending Fulfillment."

## Set Spec ID at creation — do not try to patch it in afterward

`custcol_ccc_parent_id` auto-sources from the item. `custcol_ccc_spec_id`
does **not** — you must set it explicitly inside the `item.items[...]` array
on the create call. Two failure modes if you try to fix it later instead:

- A plain update that's missing a line key **appends a duplicate line**
  rather than editing the existing one — this connector has no
  delete-line capability, so a duplicate has to be voided by hand.
- Editing **line 2 or later** fails outright: NetSuite then demands "Parent
  Name" / "Amount", fields the UI normally auto-sources but the connector
  update path does not. Only the NetSuite UI or browser automation can patch
  line 2+ after the fact.

So the entire value of getting this right is front-loaded into the create
call — there is no cheap way to fix a missing Spec ID after the fact.

## The "(Parent)" item-mapping rule

Raw-ingredient items are keyed by descriptive name, not by Spec ID. Every
specific variant of an ingredient item is marked `[DO NOT USE]` except one —
the active, transactable **"(Parent)"** record. To find it:

```sql
SELECT * FROM item WHERE externalid = '<PMcode>' AND isinactive = 'F'
```

...then pick the record whose name/type indicates it's the "(Parent)" item.
The Spec ID for that ingredient is the *inactive* spec record's `externalid`,
which also shows up as `custitem16` on the active "(Parent)" item — use
either as a cross-check.

## Location internal IDs

| Facility | NS location ID |
|---|---|
| First Logistics | 44 |
| Assemblers | 1 |
| DSW | 25 |
| Envision Cold | 47 |
| Summit Cold | 24 |
| Nellson-Anjou | 32 |
| Nellson-Ontario | 2 / 39 |
| Mount Franklin Foods | 36 |
| Bolke Miller (BMC-3) | 45 (BMC lane only — see bmc-workflow skill) |

ALG (Long Grove Confectionary) and Barchemy also source items but their NS
location IDs are still TBD — confirm before using either as a `location` or
`transferLocation`.

## Upload / fulfill / receive policy

**Required on every TO line:** Date of Entry, Parent Name, Parent ID, Spec
Name, Spec ID, Qty, External ID, Pick-Up Date, Drop-Off Date, From Location,
To Location.

- **Two different IDs, don't conflate them:** External ID = the TO/truck-doc
  ID (`TL-LT-{Production#}`, header level). Spec ID = the ingredient line
  identifier (`custcol_ccc_spec_id`, line level).
- **Qty** = what you want ordered. If what physically loads differs, change
  the order qty on that line to match the actual loaded amount — don't leave
  the TO qty as the original ask once you know better.
- **Dates**: fulfill and receive on the *actual* dates the shipment left /
  arrived. Backdate the transaction if you're entering it after the fact.
- **Sequence**: post the TO *before* any Inventory Adjustment touches the
  same material — posting after causes owned inventory to double-count or
  scrub out. Receiving an RM TO gates Manufacturing's ability to build FG;
  receiving an FG TO gates Fulfillment's ability to ship.

## UOM rule

- **Packaging** (wrappers, cartons — the "Gold - ..." items, 4-CT/12-CT) →
  **eaches** (`unitstype` 6).
- **Raw materials / ingredients** (Maltitol, Acid Casein, flavors, chunks,
  peanut crisp, etc.) → **pounds** (`unitstype` 2).

Never sum eaches and pounds together in a total. A packaging line at, say,
1.5M eaches is plausible — but re-verify any single line that looks like an
order-of-magnitude outlier before trusting it.

## SuiteQL quirks

- No `FETCH FIRST` support — use `ROWNUM <= N` instead.
- To verify TO lines landed correctly, query `transactionline`: a TO
  generates one +order line plus offsetting -inventory lines. Filter
  `quantity > 0` to isolate the order-qty lines you actually care about.
