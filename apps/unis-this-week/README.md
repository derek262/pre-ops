# UNIS This Week (`unis-this-week`)

Generated from apps/apps.json by tools/gen_readmes.py. Edit apps.json, not this file.

- Live artifact: https://claude.ai/artifact/QG175VbZxBKmrgvgkrX7vH (slug `bc5a6909-c1a4-4314-9853-d052ffe3ceca`, shared: owner)
- Note: Data-type artifact (same as UNIS Month View).

## Source files
- `apps/unis-this-week/index.html`
- `apps/unis-this-week/datasets/*.json`

## Data pulls (shared/, never a private copy)
- `ns.unis_open_pos_tos`
- `owlery.shipment_csv`
- `drive.unis_nightly`

## How it is built
```
tasks/warehouse-forecast-email-drafts.md STEP 4
```

## Guard (mandatory before every publish)
```
python3 tools/dataset_guard.py <dataset dir>
```

## Publish
Mode `datasets` only; files: datasets via db_write. Never mode replace. The publish gate hook (.claude/hooks/publish_gate.py) blocks any publish without a passing guard record.

## Scheduled task
`tasks/warehouse-forecast-email-drafts.md`
