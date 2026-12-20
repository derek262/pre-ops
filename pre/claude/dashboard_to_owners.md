# Production Readiness Dashboard: who has which TOs (TO header employee)

Purpose: Derek allocates a run's TOs by bandwidth. The Truck Execution Board's "TO header employee" ruling reads open-TO counts per person from this view.

Add to the daily refresh (claude/dashboard_daily_refresh.md, step 1, NetSuite pull):
1. Add the TO header employee to the existing TO header SuiteQL: `BUILTIN.DF(t.employee) AS emp` (employee internal id too: Samantha White 54996, Derek 971). Store it in the NS lookup as `e` next to `s` (status) and `r` (run tag).
2. Open TO = status PF (pending fulfillment) or PR (pending receipt); RC and CL are not open. Count per `e`, and split by run tag `r` (LT5135, LT5179, IDM 12/14, untagged).
3. Dashboard: a "TO owners" table in the NetSuite section: person, open TOs, PF, PR, by run, oldest open TO age. Sorted by open count. Footnote the as-of date.
4. Board data block: write `OWNERS={asof:"<date>",open:{"Samantha White":N,"Derek":N,...}}` into the run's board (data block only). The ruling then shows "now" and "with this run" per person; add any other TO owners found to the ruling's options.

Status 12/1: board side is built and shows a pending note until OWNERS is filled. The NetSuite connector was not available in this session, so the dashboard has no employee field yet and no counts were pulled.
