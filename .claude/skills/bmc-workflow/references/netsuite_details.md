# NetSuite Transfer Order Details (BMC lane)

Read this before making any `ns_createRecord` / `ns_updateRecord` calls for a BMC run.

## Connector field structure

`ns_createRecord`, recordType `transferOrder`.

**Header fields:**
- `customForm` = `{id: "628"}` ("David Protein - Transfer Order")
- `subsidiary` = `{id: "4"}` (David Protein)
- `location` = `{id}` — the **source / FROM** location
- `transferLocation` = `{id}` — the **destination / TO** location
- `employee` = `{id: "971"}` (Derek Schmaeling)
- `tranDate` — **ISO `YYYY-MM-DD` only.** `M/D/YYYY` returns HTTP 400
  (`INVALID_VALUE: Unable to parse value ... from the LocalDate field (trandate)`).
- `memo` — free text; put exact pickup/drop-off appointment times here since the
  custom date field below doesn't persist.
- `externalId` — the run's external ID, e.g. `REUP-JULYREPACK1-ASMB-BMC-003`.

**Line fields:**
```
item: {
  items: [
    { item: { id: "<itemInternalId>" }, quantity: <qty>, custcol_ccc_spec_id: "<SpecID>" }
  ]
}
```
- Units default to the item's base UOM, so `units` can usually be omitted (BMC items
  are eaches; confirm unitstype if a new item is introduced).
- Created status = "Pending Fulfillment" — Derek approves/fulfills manually in NS
  afterward.

## Location internal IDs (full list, not just BMC lane)

| Location | Internal ID |
|---|---|
| First Logistics (FL) | 44 |
| Assemblers (ASMB) | 1 |
| DSW Distribution Centers | 25 |
| Envision Cold (El Paso) | 47 |
| Summit Cold | 24 |
| Nellson-Anjou (ANJ) | 32 |
| Nellson-Ontario (ONT) | 2 or 39 |
| Mount Franklin Foods (MFF) | 36 |
| Bolke Miller (BMC-3) | 45 |

ALG (Long Grove Confectionary) and Barchemy also source items but their NS location
IDs are still TBD — confirm before using either as a location on a TO.

## BMC item reference

- `DP-GD-CD-EA` — internal id **1729**, recordType `lotnumberedassemblyitem` (NOT
  `inventoryitem` — that recordType returns HTTP 400 for this item), base UOM = Each
  (unitstype 6, units id 18 on `transactionline`).
- `DP-GD-PBC-EA` — same pattern as CD; look up internal id per run if not already
  cached.
- `DP-GD-CDxPBCVP12` — outbound repacked variety-pack carton SKU (12-count mixed
  CD+PBC), eaches at carton level.

## Critical rule: set Spec ID at creation time

`custcol_ccc_parent_id` auto-sources from the item. `custcol_ccc_spec_id` does **not**
— it must be set explicitly inside the `item.items[…]` array on the *create* call.

Do not try to add or fix it by editing lines afterward:
- A plain update that's missing a line key **appends a duplicate line** (the connector
  has no delete-line capability).
- Editing **line 2+** fails — NetSuite then demands "Parent Name"/"Amount", which are
  only auto-sourced by the UI. Only the NS UI or browser automation can fix line 2+
  after the fact.

So get every line right in the create call the first time.

## Voiding / correcting a bad batch

The connector has **no delete-record capability**. If a batch of TOs was built on
wrong inventory (this has happened — see the July Repack 2 correction), the fix is:
1. Derek manually voids each bad TO in the NetSuite UI.
2. The corrected batch gets a **new, collision-free external ID prefix** (e.g. append
   a letter suffix: `REUP-JULYREPACK2B-...`) rather than reusing the original prefix,
   since the old un-voided external IDs are still sitting in NetSuite and would
   collide.

## SuiteQL notes

- No `FETCH FIRST` — use `ROWNUM<=N` instead.
- Verify posted lines on `transactionline`: a TO yields one +order line plus offsetting
  −inventory lines; filter `quantity>0` to isolate the order qty.
- Use `WHERE externalid='<PMcode>' AND isinactive='F'` to find raw-ingredient active
  items if this lane ever needs to source raw material (BMC's own items above are
  finished goods and don't need this lookup).
