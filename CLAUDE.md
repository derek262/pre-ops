# pre-ops: Derek Schmaeling's logistics operations (David Protein)

One source of truth for skills, PRE docs and scripts, scheduled-task prompts and dashboards. If something is not in this repo, it is not the current version. Run `python3 tools/gap_loop.py` before changing anything; exit 1 means the repo is incomplete.

## Lanes (Derek 12/20)
- claude.ai chat: interactive lanes (/tandem, /th, TO creation, ASMB receipts, email drafts, lookups).
- claude.ai or Chrome tasks: anything needing Derek's signed-in browser (WISE, e-Vista, Super Highway document pull and push).
- Claude Code (this repo): scheduled and heavy work (dashboard refresh, warehouse forecast, close-out, short-watch, state files, guard checks, publishing).
- Nothing is edited in claude.ai if it exists in the repo. Skills load from .claude/skills only.

## Layout
- `.claude/skills/<name>/`: Derek's own skills (33). After cutover, these replace the claude.ai account copies. Turn the account copies off then, so only one version loads.
- `pre/claude/...`, `pre/context/...`: the claude.ai project docs, same paths they had in the projects.
- `tasks/<slug>.md`: each scheduled task's prompt. The scheduled task itself only says "Run tasks/<slug>.md".
- `state/`: files the tasks write between runs (run registry, outreach.json, last_daily_refresh, owlery_live). This is data, never logic. Tasks commit only here.
- `tools/`: gap_loop.py (finds missing references), plus dashboard split/join/guard tools.

## Standing rules (Derek; these win over any older text in a skill)
- Lead with the answer. No recap of steps. Extras get one line at most.
- Never count anything as shipped or received unless NetSuite shows it (IF/IR) or Derek says so. Open POs and ETAs are risk, not coverage.
- NetSuite only through the MCP connector, never the browser.
- Never send email or post outside Derek's DM without his explicit yes. Draft first. The Super Highway follow-ups are the one approved exception.
- Emails are written as flowing prose, with no bullets or headers.
- In spreadsheets, every derived value is a live formula. Derek's hardcoded rules are highlighted.
- On SOP lanes (TO creation, BMC, Turkey Hill, ASMB receipts), act on the SOP and flag assumptions in one line.
- When steps are for Derek to do himself, give a short numbered list of the next actions only.
- A comment Derek gives once is a standing rule. Write it into the skill that owns it, in the same session, as a commit.
- Copy files and data by script. Never retype a doc, a prompt or a JSON block.
