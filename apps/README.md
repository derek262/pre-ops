# apps/

One folder per dashboard app. `apps.json` is the registry (tab name, live artifact, sources, pulls, build, guard, publish mode, task, parity keys); each app's README.md is generated from it by `tools/gen_readmes.py`.

| App | Folder | Task |
|---|---|---|
| Inventory Movement v1 | apps/inventory-movement-v1 | tasks/pre-dashboard-daily-refresh-cloud.md |
| Inventory Movement v2 | dashboards/inventory-movement-v2 (verified, not moved) | none yet |
| Super Highway | apps/super-highway | tasks/super-highway-board-refresh.md |
| UNIS Month View | apps/unis-month-view | tasks/warehouse-forecast-email-drafts.md |
| UNIS This Week | apps/unis-this-week | tasks/warehouse-forecast-email-drafts.md |
| Warehouse Forecast | apps/warehouse-forecast | tasks/warehouse-forecast-email-drafts.md |
| Close-Out Tracker | apps/closeout-tracker | tasks/netsuite-closeout.md |
| Work Board | apps/work-board | none (chat lane) |
| Shell (one tab per app) | apps/shell | built by tools/build_shell.py |
