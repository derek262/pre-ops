# UNIS Month View (`unis-month-view`)

Generated from apps/apps.json by tools/gen_readmes.py. Edit apps.json, not this file.

- Live artifact: https://claude.ai/artifact/J5Z7GbsRy94mWoPFC5vA8U (slug `8a4e1e9e-d112-4e84-be6a-5a353a7beadd`, shared: users)
- Note: Data-type artifact: the page comes from the type; content is the datasets collection (db) pointing at uploaded JSON blobs. Repo holds the page export and dataset docs.

## Source files
- `apps/unis-month-view/index.html`
- `apps/unis-month-view/datasets/*.json`
- `pre/claude/unis-engine/engine.py`
- `pre/context/UNIS-Forecast-Model-v2.md`

## Data pulls (shared/, never a private copy)
- `ns.unis_open_pos_tos`
- `owlery.shipment_csv`
- `drive.unis_nightly`
- `vasari.run_outs`

## How it is built
```
tasks/warehouse-forecast-email-drafts.md STEP 3-4 (engine.py, export.py, why.py)
```

## Guard (mandatory before every publish)
```
python3 tools/dataset_guard.py <dataset dir>
```

## Publish
Mode `datasets` only; files: datasets via db_write. Never mode replace. The publish gate hook (.claude/hooks/publish_gate.py) blocks any publish without a passing guard record.

## Scheduled task
`tasks/warehouse-forecast-email-drafts.md`
