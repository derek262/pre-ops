# Truck List Excel: standard format for every truck email

Set by Derek 12/1. Owner: skill /production-run-email (Truck List workbook section). /pre-run and the co-man skills call it; each co-man skill holds only its 'Truck List fields' line (name, truck ref pattern, Item # and PO # source). Every email that talks trucks (co-man inbound notice, schedule updates, changes, daily run email when trucks move) attaches this workbook. No other truck Excel layout is used.

- Reference file (layout source of truth): project file `David_Tandem - 2026.11.23 Production Truck List 2026.11.12_v2 David.xlsx`
- Builder (no drift): project doc `claude/truck_list_build.py`. Copy it, fill the run JSON, run it. Change only the data, never the styling. Round-trip of the reference through the builder matches it cell for cell (values, fills, bold, number formats).

## Sheet 1: Truck List
- A1 `CONFIDENTIAL` (bold). B3 `Truck List – <Co-man> (<M/D> Production)` (bold 12). B5 `Materials Needed` (bold).
- Row 6 header, navy 1F3864, white bold, centered: Item Description | PM ID | Spec ID | Supplier Item Code | `<Co-man> Item #` | Quantity | UOM | Packs | Pallets | `<Co-man> PO #` | Notes.
- One block per truck, in delivery order:
  - Band row (grey D9D9D9, bold): `<Origin (City, ST)> → <Co-man>   |   <truck ref>   |   <Dry van or Reefer>   |   Pickup <Dow M/D>   |   Proposed delivery <Dow M/D>`.
  - Truck ref: per the co-man skill (Tandem: `TND-<MMDD>-<ORIGIN>-NN`, e.g. TND-1123-UNIS-01). Multi-stop: each stop gets its own block, ref `<truck ref> (second stop)`.
  - Vendor-direct (vendor ships on its own PO): origin `<Vendor> (vendor PO, direct)`, ref `<Vendor> PO LT####`, no Pickup segment.
  - Lines: plan description, plan PM id and spec id, supplier item code, co-man item #, quantity (#,##0), UOM (lb or ea), packs, pallets (from the NetSuite TO line), co-man PO #, notes.
  - Total row (F2F2F2): `Total` and pallets as a live `=SUM()` of the block. Lb and ea are never summed.
- Highlights: co-man PO # column amber FFF2CC (input from the co-man); yellow FFFF00 on any field changed since the last send or needing co-man attention (e.g. a spec or supplier code swap).
- Notes: only what the co-man needs (date moves, quantity changes, direct-ship swaps). No status, broker, DN, SLA or risk commentary.
- Aptos Narrow 10, thin bottom rule BFBFBF on lines, no gridlines, header frozen.

## Sheet 2: Totals by Item
- Same banner, title `Totals by Item – <Co-man> (<M/D> Production)`.
- Header: Item Description | `<Co-man> Item #` | Spec ID | Supplier Item Code | Quantity | UOM | Deliveries | `<Co-man> PO #`.
- One row per spec + UOM; lb items first, then ea, each alphabetical. Quantity is a live `SUMIFS` on Truck List by spec and UOM. Deliveries and PO # list every delivery date and PO for that item (written by the builder from the truck blocks, since the dates live in the band text).

## Sources per field
Lines and pallets/packs from the posted NetSuite TOs (or the approved board plan before posting); co-man item # and PO # per the co-man skill's Truck List fields; vendor-direct lines from the vendor PO. Equipment: ask Derek once if not on the board.
