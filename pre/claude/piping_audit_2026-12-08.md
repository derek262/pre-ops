# Inventory Movement Dashboard: piping audit 12/8

Scope: data plumbing only (feeds, scheduled tasks, publishes), no UI. Checked 12/8 00:10 ET against the live artifact (version 1796693650-4203, index.html 382 KB + lg/engine-exit.html + 7 x/*.json) and the live scheduled-task list. Builds on claude/pre_simplification_review_2026-12-07.md §2 (cuts 1-6); proposals only, nothing changed.

## Urgent: the 9:35 CT refresh task prompt has drifted from the pipeline doc
| Task prompt says | Pipeline doc / Derek says | Effect today |
|---|---|---|
| Step 6b: "mode is shadow: never post to #material-movements" | Live in #material-movements since 12/7 (slack_run_threads.md) | First live channel posts blocked or misrouted |
| Step 6: publish "a fragment cut from the last title to body" | Fresh read + dashboard_guard.py + patch mode (DO NOT REGRESS) | The exact path that undid a change on 12/7 |
| Active runs: LT5135, LT5179, IDM | 8 active runs | Relies on the session reading the doc to override |
| "Production Readiness Dashboard" | Inventory Movement Dashboard (row 21) | Naming drift |
Fix: replace the prompt with a thin pointer ("follow claude/dashboard_daily_refresh.md exactly, incl. DO NOT REGRESS and slack_run_threads.md mode"). Same for the 11:03 watchdog (reads LT5135_LT5179_run_state.md for active runs). Rule: task prompts hold no procedure, only a pointer to the doc.

## Duplicate pulls found
| Data | Pulled by | Keep |
|---|---|---|
| TRK (IF/IR saved searches + exclusions) | Daily refresh (dashboard; renders nowhere since seq 70) and Mon close-out task (tracker artifact) | Mon close-out only |
| Owlery | 6am CSV in refresh, 1:29 API task (full-page publish), SH nightly | API, once, inside the refresh |
| Missing docs | Refresh step 3b (Drive index -> EXT.docs) and SH nightly (shw.json have/required) | shw.json; dashboard reads it |
| NetSuite TO headers/IF/IR | Refresh, SH nightly, monitor, FLI weekly | One snapshot the others read |

## Ranked cuts
| # | Cut | Removes | Tradeoff |
|---|---|---|---|
| 0 | Thin-pointer task prompts | Drift between prompt and doc | None |
| 1 | Drop dashboard TRK | 3 saved searches, 2 SuiteQL, trk_refresh.py, row-count gate, 29 KB | Network lag lives on the tracker only |
| 2 | Docs from shw.json | Step 3b, docs_from_index.py, 2nd definition of missing | Overnight freshness (check shw asof) |
| 3 | Fix trandate fallback + write `e` in refresh_dashboard.py | 3 hand patches per refresh | None |
| 4 | Data out of the HTML (db) | 382 KB full-page publish per refresh/Owlery check, guard per refresh, overwrite risk | One migration |
| 5 | Owlery API only, unattended key | CSV parse, owlRows shim, 1:29 full publish, Chrome dependency | Needs Owlery API key (Jonathan) |
| 6 | Cloud-only refresh scripts | Device dependency for the refresh | WISE/e-Vista/Nulogy still device |
| 7 | Tasks 8 -> 5 | Watchdog (fold into refresh fail-safe), Owlery task (fold into 1:30 light refresh) | — |

## KPIs
| KPI | 12/8 | Target |
|---|---|---|
| Scheduled tasks touching dashboard data | 8 | 5 |
| Device-bound tasks | 3 | 1 (SH nightly: WISE/e-Vista) |
| Full-page publishes per weekday (scheduled) | 2+ | 0 |
| Sources per dataset (Owlery / docs / TRK) | 3 / 2 / 2 | 1 / 1 / 1 |
| Hand patches per refresh | 3 | 0 |
| Task prompts that restate procedure | 2 | 0 |

## Sequence
Today: cut 0. This week: 1, 3, 2. Next: 4, 5, 6, 7.
