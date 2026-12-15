# Resolve loop: fill the repo until nothing is missing

Paste this into a chat inside the claude.ai project named below, with this repo attached or unzipped in the session. Work unattended; ask nothing until step 5.

1. Run `python3 tools/gap_loop.py --json > gaps.json`. Exit 0 = done, go to step 6.
2. For every gap whose `source` is THIS project:
   - `doc`: project_read the path. Save the result to `pre/<path>` by script from the tool output or its saved file. Never retype or summarize a doc. Copy it byte for byte. If the read says the doc does not exist, note it as `not-here` and move on.
   - `artifact`: get_artifact. Add `{"<id>": {"title", "slug", "read", "url"}}` to `pre/artifacts.json`.
   - `secret`: replace the value with `$NAME` in the file and add NAME to `ENV_NEEDED.md`. Never print the value.
3. Scheduled tasks (first pass only): call list_triggers with recurring true and page through every result. Save the raw result by script. For each task, write `tasks/<slug>.md` with the task's name, cron and connectors as a front-matter block, then its prompt copied verbatim by script.
4. Run gap_loop again. Docs you just fetched can name more docs, so the loop is recursive. Repeat steps 2 to 4 until a pass fetches nothing new.
5. Whatever remains is one of these:
   - `not-here`: the doc lives in another project. Write it to `HANDOFF.md` with that project's name, so the next project's chat runs this same file.
   - Not in any project, and not derivable from a skill, an artifact or NetSuite: ask Derek. Send one numbered list. Each item names what is missing, who needs it, and the default if he does not answer.
6. Run `python3 tools/gap_loop.py`. Commit with the message `resolve: <project> pass, <n> docs, <m> gaps left`. Report one line: fetched, still missing, questions for Derek.

Order of projects: PRE project, then Super Highway, then Warehousing, then RFP. Each one runs this same file. The loop is finished when gap_loop prints NO GAPS.
