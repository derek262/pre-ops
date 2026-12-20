# PRE Ops (`ops`)

Generated from apps/apps.json by tools/gen_readmes.py. Edit apps.json, not this file.

- Live artifact: https://claude.ai/artifact/3GaicnaMjugnm4963iqM7c (slug `125f3689-b6ee-47be-ad2f-304464ffecdf`, shared: owner)
- Note: Inventory Movement v2's design and page code, exactly (Derek 12/20), refreshed daily from the IMD v1 build, with PRE Ops features added at fixed anchors (apps/ops/v2/). The v3 page (apps/ops/index.html, mods/, feeds/) is a feature library to port from, not what is published.

## Source files
- `apps/ops/v2_build.py`
- `apps/ops/v2/*`
- `dashboards/inventory-movement-v2/**`
- `apps/ops/DESIGN.md`

## Data pulls (shared/, never a private copy)
- `ns.to_headers`
- `ns.to_lines`
- `ns.ifir_docs`

## How it is built
```
python3 apps/ops/v2_build.py --v1 out/imd-v1/index.html --out out/ops (after the IMD v1 build)
```

## Guard (mandatory before every publish)
```
python3 tools/ops_v2_guard.py out/ops
```

## Publish
Mode `patch` only; files: index.html, data/*.json, data/_manifest.json, data/_registry.json, lg/*, sh/*, x/*, build/*. Never mode replace. The publish gate hook (.claude/hooks/publish_gate.py) blocks any publish without a passing guard record.

## Scheduled task
none
