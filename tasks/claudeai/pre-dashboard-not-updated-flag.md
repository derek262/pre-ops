---
name: PRE Dashboard | Not-updated flag | Weekdays 11:03am CT
schedule: CRON_TZ=America/Chicago 3 11 * * 1-5
status: active
source: scheduled task prompt, pasted by Derek 12/20
---
Watchdog for Derek's (David Protein) Production Readiness Dashboard. Work unattended; no questions. You have no memory of prior chats. Read-only: do not refresh or publish anything.

1. Read the PRE project doc claude/dashboard_daily_refresh.md (Projects tool, project_read) and find `last_daily_refresh`. Also read the artifact https://claude.ai/artifact/BTHXaTha2T4wqWrq4ZaaLB (Artifact tool, action read) and note its last publish/as-of date.
2. Today is a weekday in America/Chicago (check with bash `TZ=America/Chicago date`). Read claude/LT5135_LT5179_run_state.md; if all active runs' build dates have passed, report "no active runs" and stop.
3. If last_daily_refresh is dated today (Chicago) AND the artifact as-of matches today, report "Dashboard updated today" and stop quietly (no push).
4. Otherwise send a push notification (PushNotification tool, load via ToolSearch) titled "Dashboard not updated today": say when it was last updated, what last_result says blocked it if anything (NetSuite disconnected, Owlery CSV missing), and that Derek can run /production-readiness-dashboard to refresh it. Then finish with a one-line report.
Never send emails or Slack messages.
