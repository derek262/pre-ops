# shared/: the one pull layer

Every app reads NetSuite, Owlery, Drive and Gmail data through here. No app keeps its own query or its own copy of a pull; `tools/lint_pulls.py` fails if one does.

- `sources.json`: every pull (id, system, MCP tool, query or arguments, row gate). NetSuite only through the MCP connector (ns_runCustomSuiteQL / ns_runSavedSearch), never the browser.
- `queries/netsuite/*.sql`: SuiteQL text, copied by `extract_queries.py` from the doc that owns it (never hand-edited; `--check` in the tests).
- `pull.py`: `plan` prints the exact tool call; the agent makes it; `save` stores the tool's own result file as `state/pulls/<date>/<id>.json` with a manifest (rows, sha256, gate). `load()` refuses a missing or partial pull. `check --app <app>` gates a build. `export` writes the file shape a legacy script expects.

A pull is fetched once per day and every app that lists it reads the same rows, so IMD v1, v2, Super Highway and the close-out tracker can no longer disagree about NetSuite.
