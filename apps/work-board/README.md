# Work Board (`work-board`)

Generated from apps/apps.json by tools/gen_readmes.py. Edit apps.json, not this file.

- Live artifact: https://claude.ai/artifact/2dNdFP3mFW77armVvU3vNJ (slug `0d2d3dc1-c271-492b-9312-ec8dbfd96c67`, shared: owner)
- Note: Interactive board (window.claude storage); edited by the /workboard skill in chat. No scheduled pull.

## Source files
- `apps/work-board/index.html`
- `.claude/skills/workboard/SKILL.md`

## Data pulls (shared/, never a private copy)
- none

## How it is built
```
none (page is the source)
```

## Guard (mandatory before every publish)
```
python3 tools/shell_guard.py --page apps/work-board/index.html
```

## Publish
Mode `patch` only; files: index.html. Never mode replace. The publish gate hook (.claude/hooks/publish_gate.py) blocks any publish without a passing guard record.

## Scheduled task
none
