# Scheduled tasks (index only, prompts NOT yet captured)

list_triggers returns prompts inline only, so they cannot be copied by script. Per the never-retype rule, prompts are not written here. Capture path: export each prompt from the claude.ai scheduled-tasks UI to `tasks/<slug>.md`, or run the resolve loop in a session where list_triggers output can be saved to a file.

| id | name | cron (CT) | enabled |
|---|---|---|---|
| trig_01KnURTvVvUxfoHS4ruzpMA8 | Short watch / PO follow-ups | 10:53 Mon-Fri | yes |
| trig_01GyaXNJFxxCZ8RZSPdeFiHU | Super Highway board refresh + missing-doc search | 06:47 Mon-Fri | yes |
| trig_0124jtBojXcXydL2cWfxjVQW | PRE Dashboard daily refresh (cloud) | 09:35 Mon-Fri | yes |
| trig_01J9zfBh8MdU9frisQnbG2RL | PRE run threads auto-start + noon update | 11:52 Mon-Fri | yes |
| trig_01JmTEjunTC98dYL5hoat4s7 | PRE run threads monitor + self-improve | 12:41 Mon-Fri | yes |
| trig_01L9zkTBeRD3DmJevNxsagw6 | PRE Dashboard not-updated flag | 11:03 Mon-Fri | yes |
| trig_0199iqhMZGfJziNMj6xfVyH4 | Super Highway paperwork follow-ups | 13:37 Mon-Fri | yes |
| trig_01Muwx2yw6QxgrnQjjV1oBFo | FLI KPIs weekly post | Mon 11:23 | no |
| trig_01BV9mbjUsB863sXBz7bcS1p | Owlery daily loads check-in | 13:29 daily | no (device absent) |
| trig_01Uxjw1M8DUcnKk1qHbs8BXB | Super Highway night document pull | 23:13 daily | no (replaced) |


Added from Derek's screenshot of the scheduled-tasks screen (12/20). Times there are ET; the table above is CT. Prompts still not captured.

| name | schedule | project | scope |
|---|---|---|---|
| Super Highway NetSuite push | Manual, fired by TO Paperwork Board approvals | Netsuite | in (posts to NetSuite) |
| Warehouse Inventory Movement Forecasting, email drafts | Mon 7:00 ET | Weekly and monthly forecasting | in |
| NetSuite Close-Out, refresh dashboard + Slack post | Mon 4:57 PM ET | not shown | in (TO Close-Out Tracker) |
| PRE Dashboard daily refresh (old, device-bound) | Weekdays 9:35 CT | PRE | retired, replaced by the cloud task |
| Inbox triage labels, 9:30 and 5pm | Daily | none | Derek's call |
| derek-dashboard-followup-sweep (Code) | every 3 days | none | Derek's call |
| Q1 2027 Bid Desk email intake | Hourly, paused | Freight | out (Q1 freight excluded) |

## Captured 12/20 (prompts in `tasks/<slug>.md`, copied by script from Derek's paste)
warehouse-forecast-email-drafts, super-highway-board-refresh, pre-dashboard-daily-refresh-cloud, short-watch-po-followups, pre-dashboard-not-updated-flag, pre-run-threads-noon-update, super-highway-paperwork-followups, super-highway-netsuite-push. Retired but kept for reference: owlery-daily-loads-checkin, super-highway-night-document-pull, pre-dashboard-daily-refresh-old.

Still not captured: PRE Run threads monitor + self-improve, NetSuite Close-Out (Mon 4:57 PM ET), FLI KPIs weekly post (paused; prompt is in the repo notes only).
