# Close-Out Tracker (`closeout-tracker`)

Generated from apps/apps.json by tools/gen_readmes.py. Edit apps.json, not this file.

- Live artifact: https://claude.ai/artifact/JRChwgLCDPT9gByvusRX6p (slug `8d0c6bf6-031a-4cdd-9c5f-bea022e31829`, shared: org)

## Source files
- `apps/closeout-tracker/index.html`
- `apps/closeout-tracker/build/gen.py.txt`
- `apps/closeout-tracker/build/tpl.html.txt`

## Data pulls (shared/, never a private copy)
- `ns.trk_backlog`
- `ns.trk_detail`
- `ns.trk_summary`
- `ns.trk_excl_ids`
- `ns.trk_excl_backlog`

## How it is built
```
python3 apps/closeout-tracker/build.py --date <YYYY-MM-DD> --out out/closeout
```

## Guard (mandatory before every publish)
```
python3 tools/closeout_guard.py out/closeout/index.html
```

## Publish
Mode `patch` only; files: index.html. Never mode replace. The publish gate hook (.claude/hooks/publish_gate.py) blocks any publish without a passing guard record.

## Scheduled task
`tasks/netsuite-closeout.md`
