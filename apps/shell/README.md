# Shell: PRE Ops (one tab per app)

- Built by `python3 tools/build_shell.py` from `apps/apps.json` (tab order fixed in the script: IMD v1, IMD v2, Super Highway, UNIS Month View, UNIS This Week, Warehouse Forecast, Close-Out Tracker, Work Board).
- Each tab is a live embed of that app's artifact (the guarded publish target). The shell holds no data, so it can never disagree with an app.
- Guard: `python3 tools/shell_guard.py apps/shell/index.html` (every app has a tab with its slug; embed runtime; no srcdoc).
- Publish: `python3 tools/publish_gate.py shell apps/shell`, then publish_files (patch) with index.html only. The live slug is recorded in state/guard/shell.json after the first publish.
- Viewers see a tab's dashboard only if that dashboard is shared with them (v2, UNIS This Week and Work Board are owner-only today).
- Live: https://claude.ai/artifact/698LqkwdWQZ3MNdqgbjpf1 (slug 29a02b0d-aff5-4104-a56f-d55ae3e85f48, private to Derek until he shares it)
