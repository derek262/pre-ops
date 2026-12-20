# Inventory Movement v1 (`inventory-movement-v1`)

Generated from apps/apps.json by tools/gen_readmes.py. Edit apps.json, not this file.

- Live artifact: https://claude.ai/artifact/BTHXaTha2T4wqWrq4ZaaLB (slug `54a6e8ec-ac9e-474f-8393-5625537fb384`, shared: org)

## Source files
- `apps/inventory-movement-v1/index.html`
- `apps/inventory-movement-v1/lg/engine-exit.html`
- `apps/inventory-movement-v1/x/*.json`
- `apps/inventory-movement-v1/build/*.py.txt`
- `pre/claude/refresh_dashboard.py`
- `pre/claude/ship_signals.py`
- `pre/claude/trk_refresh.py`
- `pre/claude/dock_refresh.py`
- `pre/claude/docs_from_index.py`
- `pre/claude/wh_forecast_patch.py`
- `pre/claude/snap_add_epogee.py`
- `pre/claude/owlery_api_apply.py`
- `pre/claude/runmap.json`
- `pre/claude/ship_state/`

## Data pulls (shared/, never a private copy)
- `ns.to_headers`
- `ns.to_lines`
- `ns.ifir_docs`
- `ns.dock_open_tos`
- `ns.dock_open_pos`
- `ns.trk_backlog`
- `ns.trk_detail`
- `ns.trk_summary`
- `ns.trk_excl_ids`
- `owlery.shipment_csv`
- `owlery.epogee_csv`
- `owlery.loads`
- `drive.unis_nightly`
- `drive.summit_history`
- `drive.freight_index`
- `gmail.asmb_receipts`

## How it is built
```
python3 apps/inventory-movement-v1/build.py --date <YYYY-MM-DD> --base <fresh read dir> --out out/imd-v1
```

## Guard (mandatory before every publish)
```
python3 pre/claude/dashboard_guard.py out/imd-v1/index.html --files out/imd-v1/files.txt  (v1's own guard; identical to the live build/dashboard_guard.py.txt. tools/dashboard_guard.py is the v2 split-page guard and fails on v1 by design until the Shipments merge)
```

## Publish
Mode `patch` only; files: index.html. Never mode replace. The publish gate hook (.claude/hooks/publish_gate.py) blocks any publish without a passing guard record.

## Scheduled task
`tasks/pre-dashboard-daily-refresh-cloud.md`
