# PRE Ops (`ops`)

Generated from apps/apps.json by tools/gen_readmes.py. Edit apps.json, not this file.

- Live artifact: https://claude.ai/artifact/3GaicnaMjugnm4963iqM7c (slug `125f3689-b6ee-47be-ad2f-304464ffecdf`, shared: owner)
- Note: The one app (apps/ops/DESIGN.md): work queue + centre pane + search over one record per TO. Built from the guarded IMD v1 build and the shared pulls.

## Source files
- `apps/ops/index.html`
- `apps/ops/build.py`
- `apps/ops/DESIGN.md`
- `apps/ops/mods/*.js`
- `apps/ops/feeds/*.py`
- `apps/ops/checks/*.py`
- `apps/ops/parity/*.md`

## Data pulls (shared/, never a private copy)
- `ns.to_headers`
- `ns.to_lines`
- `ns.ifir_docs`

## How it is built
```
python3 apps/ops/build.py --date <YYYY-MM-DD> --imd out/imd-v1 --out out/ops (after the IMD v1 build)
```

## Guard (mandatory before every publish)
```
python3 tools/ops_guard.py out/ops
```

## Publish
Mode `patch` only; files: index.html, data.json, data/*.json, mods/*.js, x/*.json. Never mode replace. The publish gate hook (.claude/hooks/publish_gate.py) blocks any publish without a passing guard record.

## Scheduled task
none
