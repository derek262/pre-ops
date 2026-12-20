# Warehouse Forecast (`warehouse-forecast`)

Generated from apps/apps.json by tools/gen_readmes.py. Edit apps.json, not this file.

- Live artifact: https://claude.ai/artifact/HFo12daycBFzBVkbX6nDMN (slug `83a2faea-d624-46d9-90b0-b38334181165`, shared: users)
- Note: Warehouses-tab module preview; the same module is patched into IMD v1 by wh_forecast_patch.py. Engine docs still missing from the repo: claude/unis-engine/* except engine.py (see HANDOFF.md).

## Source files
- `pre/claude/unis-engine/engine.py`
- `pre/claude/wh_forecast_patch.py`
- `.claude/skills/warehouse-inventory-movement-forecasting/SKILL.md`
- `pre/context/UNIS-Forecast-Model-v2.md`

## Data pulls (shared/, never a private copy)
- `ns.unis_open_pos_tos`
- `owlery.shipment_csv`
- `drive.unis_nightly`
- `vasari.run_outs`

## How it is built
```
python3 build_module.py <dataset_dir> <code_dir> <out_dir> "<Mon d, yyyy>" (build_module.py not yet in repo)
```

## Guard (mandatory before every publish)
```
python3 pre/claude/dashboard_guard.py <IMD v1 out.html> --files files.txt (module is written into IMD v1) + Playwright checks in the task
```

## Publish
Mode `patch` only; files: index.html. Never mode replace. The publish gate hook (.claude/hooks/publish_gate.py) blocks any publish without a passing guard record.

## Scheduled task
`tasks/warehouse-forecast-email-drafts.md`
