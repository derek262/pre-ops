# Scripts — reference

All scripts live in `_SCRIPTS/`. `config.json` in the same folder holds
shared settings (truck caps, location name mapping, output paths, the Owlery
API key) — edit that, never hardcode values into the scripts.

## truck_optimizer.py (v4.1) — build truck loads

```
python truck_optimizer.py                           # prompts for prod number
python truck_optimizer.py myfile.xlsx                # auto-prompts if no --prod
python truck_optimizer.py myfile.xlsx --prod 1771    # fully automated, no prompts
python truck_optimizer.py myfile.xlsx --prod 1771 --to-location "Assemblers"
python truck_optimizer.py myfile.xlsx --validate-only
```

Reads the inventory Excel file, loads the master spec from `_REFERENCE/
Important Spec details.xlsx`, and builds loads with dual-constraint Best Fit
Decreasing: weight + pallet positions + cube together, dry (44k lb/30 pallet)
vs. reefer (43.5k lb/26 pallet), with temperature segregation and the
FL<->ASMB / DSW<->ONT mixing exceptions baked in.

Outputs to `PRODUCTION_RUNS/{prod_id}/`:
- `TL-LT-{prod}-{facility}-{seq}.xlsx` — per-warehouse packing list
- `TL-LT-{prod}-ALL.xlsx` — combined all-facility sheet
- `TransferOrder_{prod}_template.csv` — TO template (review only, not the
  actual NetSuite deliverable — see Phase 2 of SKILL.md)
- `validation_report_{prod}.txt` — pre-flight data quality report

**Known issue to watch for:** roughly a third of SKUs are missing clean
pallet dimensions in the master spec, and some existing dims are recorded in
cm/m rather than inches. If the optimizer reads a metric dimension as if it
were inches, cube blows up and produces far more trucks than the weight/
pallet math would justify (symptoms: 15-20 trucks where 4-5 would be
expected). Sanity-check: compare cube utilization against weight utilization
on a couple of trucks — if cube looks saturated while weight is nowhere near
44k/43.5k on a dense-ingredient run, suspect a unit-parsing bug in that SKU's
dims rather than trusting the truck count.

## packing_list_validator.py (v1) — BOL vs. order gate

```
python packing_list_validator.py \
   --ordered NetSuite_TransferOrder_1854.csv \
   --packing-list "S0498603.pdf" \
   --master-spec "Important Spec details.xlsx" \
   --warehouse DSW --external-id TL-LT-1854-DSW-002 \
   --out validation_TL-LT-1854-DSW-002.xlsx
```

Compares what a warehouse *actually* shipped (the BOL/packing list) against
what was *ordered* (the run's NetSuite upload CSV), line by line, and flags:

- **SHORT / OVER / MATCH** — for lb items, compared on weight: received
  gross vs. ordered net, with a tare allowance (`--tare-allow`, default 12%)
  since a packing list reports gross pallet weight, not net or pack count.
  For eaches items, compared directly on count.
- **MISSING** — ordered but not on the packing list.
- **EXTRA** — on the packing list but not ordered.

Pallet count is shown as corroboration alongside the weight comparison, not
as the primary pass/fail basis. Requires `pdftotext` (poppler-utils) for PDF
parsing.

Pass `--external-id` per shipment — one packing list = one truck/PO. PDF
auto-detection of the external ID is best-effort; some PDFs split the ID
across lines, so pass it explicitly if detection looks wrong.

Currently handles digital/text PDFs cleanly (validated on DSW). Scanned BOLs
(e.g. Nellson) need OCR first — that's on the improvement backlog, not yet
automated in this script.

## Inbound packing-list audit (lighter-weight, no script yet)

For a simple inbound totals check rather than a full order-vs-received gate:
packs x weight-per-unit (pulled from the master spec) rolled up into a totals
table. This is a manual/Claude-assisted step, not `packing_list_validator.py`
— use it when the ask is "how much came in" rather than "does this match
what we ordered."

## owlery_status.py — truck tracking

```
python owlery_status.py --prod 1771               # status for all trucks
python owlery_status.py --prod 1771 --overdue     # overdue trucks only
python owlery_status.py --prod 1771 --alerts      # generate delivery alert drafts
python owlery_status.py --prod 1771 --save        # save report to file
python owlery_status.py --test-connection         # verify API key works
```

Uses Owlery's `/api/ext/v1/loads/search` to pull live status for every truck
in a production run by document reference number. API key lives in
`config.json` under `owlery.api_key`.

## sync_reference_data.py — refresh local snapshots

```
python sync_reference_data.py            # sync both Item Master + POT
python sync_reference_data.py --master   # only Item Master
python sync_reference_data.py --pot      # only POT
python sync_reference_data.py --check    # report cache age + auth status, do nothing
```

Pulls the live Google Sheets (Item Master, POT) into local xlsx snapshots
under `_REFERENCE/`. These snapshots are a fallback only — prefer reading the
live sheets directly per Phase 0 of SKILL.md. Uses Derek's own Google OAuth;
first run opens a browser login, then the token is cached.
