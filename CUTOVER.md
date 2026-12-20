# Cutover checklist: claude.ai → Claude Code

Nothing in claude.ai has been turned off. Every ported task runs in **shadow** mode (`state/cutover.json`). Shadow means it builds, guards and records parity, but publishes, emails, drafts, posts and pushes nothing. A task moves to Claude Code only through the gate below, one task at a time, and its claude.ai task is turned off the same day.

## Where it stands (12/20)

| Task | Port | Parity so far (`state/parity.json`) | Blocker before live |
|---|---|---|---|
| PRE Dashboard daily refresh (IMD v1) | `tasks/pre-dashboard-daily-refresh-cloud.md` | 12/20 shadow: refresh OK, guard OK, 0 mismatches (vs 12/18 live: date drift only) | Ported 12/20: ship signals (`ship_merge.py`, replay 12/17→12/18 = live, 140/140 TOs) and OWNERS_TBL + `e` (`owners.py`). Still carried from the base page: `post_refresh.py` restores (doc missing, gap_loop), RMLAG, GENEVA, EXT.docs, Playwright checks |
| NetSuite Close-Out (tracker) | `tasks/netsuite-closeout.md` | 12/20 shadow: gate 814 = 814, guard OK, 0 mismatches | claude.ai prompt never captured; Slack channel and format unknown (draft to DM until confirmed) |
| PRE Dashboard not-updated flag | `tasks/pre-dashboard-not-updated-flag.md` | none (Sunday) | Needs daily refresh cut over first (reads `state/last_daily_refresh.json`) |
| Short watch / PO follow-ups | `tasks/short-watch-po-followups.md` | none (Sunday) | — |
| PRE run threads noon update | `tasks/pre-run-threads-noon-update.md` | none (Sunday) | Slack posting stays draft-only until Derek's yes |
| Super Highway board refresh | `tasks/super-highway-board-refresh.md` | none (Sunday) | `claude/super_highway/render.py` missing (gap_loop) |
| Super Highway paperwork follow-ups | `tasks/super-highway-paperwork-followups.md` | none (Sunday) | — |
| Warehouse forecast email drafts | `tasks/warehouse-forecast-email-drafts.md` | none (weekly, first run Mon 12/21) | 3 Warehousing docs missing (gap_loop); forecast pallets not yet compared |
| Super Highway NetSuite push, night document pull | not ported (browser lane) | — | Stay in claude.ai/Chrome by design |
| Owlery daily loads check-in, daily refresh (old) | retired | — | — |

## Gate for each task (all must hold)
1. At least 5 weekday shadow runs on the same day as its claude.ai run.
2. `refresh_success` 100% over those runs, and `count_mismatches` 0. `date_drift` is allowed only when tied to source; any `drift_same_script` must disappear on same-day runs.
3. Every publish in `state/guard/publish_log.jsonl` was allowed by a passing guard (0 without guard).
4. Blocker column above is empty.

## Derek's next actions
1. Allow the Claude Code shadow scheduled tasks (creating them needs your approval). Each says "Run tasks/<slug>.md" and fires after its claude.ai twin so parity compares the same day's data. Suggested times:

   | Task | Shadow schedule (claude.ai time + about 40 min) |
   |---|---|
   | daily refresh (+ close-out on Mondays) | `CRON_TZ=America/Chicago 17 10 * * 1-5` |
   | not-updated flag | `CRON_TZ=America/Chicago 43 11 * * 1-5` |
   | short watch | `CRON_TZ=America/Chicago 33 11 * * 1-5` |
   | run threads noon update | `CRON_TZ=America/Chicago 31 12 * * 1-5` |
   | Super Highway board refresh | `CRON_TZ=America/Chicago 27 7 * * 1-5` |
   | Super Highway paperwork follow-ups | `CRON_TZ=America/Chicago 17 14 * * 1-5` |
   | warehouse forecast drafts | `CRON_TZ=America/New_York 41 7 * * 1` |

   Connectors each needs: NetSuite, Owlery MCP, Gmail, Google Drive (+ Slack read for run threads).
2. Fill the 17 gap_loop gaps (`python3 tools/gap_loop.py`): 12 PRE project docs (most important: `claude/post_refresh.py`), 1 Super Highway (`render.py`), 3 Warehousing, 1 skill not owned (`unis-dn-rn-creator`). Export them from the claude.ai projects into `pre/` and commit.
3. Capture the two missing claude.ai prompts: NetSuite Close-Out (Mon 4:57 PM ET) and PRE run threads monitor + self-improve, into `tasks/claudeai/<slug>.md`.

## Cutting over one task (when its gate holds)
1. In `state/cutover.json`, set the task to `{"lane": "code", "mode": "live"}`. Commit to main.
2. The same day, turn the claude.ai scheduled task off (do not delete it; it is the rollback).
3. Next run: confirm it published through the gate (`state/guard/publish_log.jsonl`) and parity still shows 0 mismatches.
4. Rollback: set the mode back to `shadow` and turn the claude.ai task back on.

Order: close-out → daily refresh → not-updated flag → short watch → run threads → Super Highway board → paperwork follow-ups → warehouse forecast.

## Skills (single source)
- Today **33 skills load from two places**: every `.claude/skills/<name>` also loads as a claude.ai account plugin copy.
- After the first task is live and the repo skills have been used for a week, turn off the 33 claude.ai account copies, so only `.claude/skills` loads. Target 0.
- Account skills with no repo copy. Decide import or leave for each: `epogee-ito`, `if-ir-reports`, `milk-customs-clearance-invoice`, `unis-communication-organizer`, `unis-multi-po-rn-split`, `warehouse-invoice-audit`, `unis-dn-rn-creator` (shared, not owned), `paul-to-process` (Paul's).

## Dashboards
- The tab shell was deleted 12/20 (Derek). The one app is PRE Ops (https://claude.ai/artifact/3GaicnaMjugnm4963iqM7c, private to Derek): built by `apps/ops/build.py` after the IMD v1 build, guarded by `tools/ops_guard.py`.
- Every app artifact keeps its slug. Publishing moves to Claude Code per task, patch mode, through `tools/publish_gate.py` + the PreToolUse hook.
- Metrics: `python3 tools/parity.py summary`.
