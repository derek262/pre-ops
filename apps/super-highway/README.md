# Super Highway (`super-highway`)

Generated from apps/apps.json by tools/gen_readmes.py. Edit apps.json, not this file.

- Live artifact: https://claude.ai/artifact/EdbHQ7qRAdzcRkshiEeb8a (slug `6e62b4ae-5b61-49b2-a490-8d2aff0e3eb7`, shared: org)

## Source files
- `apps/super-highway/index.html`
- `apps/super-highway/shw.json`
- `pre/claude/super_highway/*.py`
- `pre/claude/super_highway/template.html`
- `pre/claude/super_highway/index_head.html`
- `pre/claude/super_highway/*.json`
- `pre/claude/super_highway/RUNBOOK.md`
- `pre/claude/super_highway/RUNBOOK_doc_check.md`

## Data pulls (shared/, never a private copy)
- `ns.to_headers`
- `ns.to_lines`
- `ns.ifir_docs`
- `owlery.shipment_csv`
- `drive.unis_nightly`
- `drive.freight_index`
- `gmail.summit_history`

## How it is built
```
see tasks/super-highway-board-refresh.md steps 3-6 (build.py, doc_check.py, ns_truth.py, wms_qty.py, apply_checks.py from pre/claude/super_highway/)
```

## Guard (mandatory before every publish)
```
python3 tools/shw_guard.py out/shw/index.html out/shw/shw.json
```

## Publish
Mode `patch` only; files: index.html, shw.json. Never mode replace. The publish gate hook (.claude/hooks/publish_gate.py) blocks any publish without a passing guard record.

## Scheduled task
`tasks/super-highway-board-refresh.md`
