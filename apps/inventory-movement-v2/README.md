# Inventory Movement v2 (`inventory-movement-v2`)

Generated from apps/apps.json by tools/gen_readmes.py. Edit apps.json, not this file.

- Live artifact: https://claude.ai/artifact/DhjYq2rhSZ5ixdwoAsj8rU (slug `66dda2e6-3a66-4bbc-ad52-e5194eedd601`, shared: owner)
- Source folder: `dashboards/inventory-movement-v2` (verified copy, not moved)
- Note: Verified copy stays in dashboards/inventory-movement-v2 (not moved). Split page: index.html + data/*.json, joined and split by tools/imd_join.py / imd_split.py.

## Source files
- `dashboards/inventory-movement-v2/index.html`
- `dashboards/inventory-movement-v2/data/*.json`
- `dashboards/inventory-movement-v2/build/*.txt`
- `tools/imd_join.py`
- `tools/imd_split.py`

## Data pulls (shared/, never a private copy)
- `ns.to_headers`
- `ns.to_lines`
- `ns.ifir_docs`
- `ns.dock_open_tos`
- `ns.dock_open_pos`
- `owlery.shipment_csv`
- `owlery.loads`
- `drive.freight_index`

## How it is built
```
python3 tools/imd_join.py <fresh read dir> joined.html; apply the v1 data refresh to joined.html; python3 tools/imd_split.py joined.html out/imd-v2 --registry <fresh read dir>/data/_registry.json
```

## Guard (mandatory before every publish)
```
python3 tools/dashboard_guard.py out/imd-v2/index.html --files out/imd-v2/files.txt
```

## Publish
Mode `patch` only; files: data/*.json, data/_manifest.json, index.html (only if page code changed). Never mode replace. The publish gate hook (.claude/hooks/publish_gate.py) blocks any publish without a passing guard record.

## Scheduled task
none
