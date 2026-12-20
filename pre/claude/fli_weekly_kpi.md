# FLI weekly KPI post (#fli-team)

Derek 12/7: post the FLI KPIs for LAST week (Mon-Fri) to #fli-team (C09S5MSJKDJ) every week. Four rows only: NetSuite success, run success to the co-man SLA, run success to our own plan, document success. No "asks" section. No @mentions. Scheduled task "FLI KPIs | Weekly post | Mon 11:23am CT".

## Procedure (unattended)
1. MONDAY = the Monday of last week (America/Chicago). FRIDAY = MONDAY + 4.
2. Base data: read the live Production Readiness Dashboard (artifact slug 54a6e8ec-ac9e-474f-8393-5625537fb384, https://claude.ai/artifact/BTHXaTha2T4wqWrq4ZaaLB) and save its HTML as dashboard.html. If it was not refreshed today (claude/dashboard_daily_refresh.md last_daily_refresh is not today), still post, and add one line under the table: "Dashboard as of <date>."
3. NetSuite (MCP connector only, one query; on "Too Many Requests" wait 20s and retry). Everything raw-material posted last week, Chuck's business-day lag:
```sql
SELECT x.flow, x.lag, COUNT(*) n
FROM (
  SELECT
    CASE WHEN t.type='ItemShip' THEN 'TO IF' WHEN src.type='TrnfrOrd' THEN 'TO IR' ELSE 'PO IR' END flow,
    (SELECT MAX(BUILTIN.DF(l3.location)) FROM transactionline l3
      WHERE l3.transaction=t.id AND l3.mainline='F' AND l3.item IS NOT NULL) loc,
    GREATEST(0, (TRUNC(t.createddate,'IW') - TRUNC(t.trandate,'IW'))*5/7
      + LEAST(TRUNC(t.createddate) - TRUNC(t.createddate,'IW'),5)
      - LEAST(t.trandate - TRUNC(t.trandate,'IW'),5)) lag
  FROM transaction t
  JOIN transactionline tl ON tl.transaction=t.id AND tl.mainline='T'
  JOIN transaction src ON src.id = tl.createdfrom
  WHERE t.type IN ('ItemShip','ItemRcpt') AND src.type IN ('TrnfrOrd','PurchOrd')
    AND t.trandate >= TO_DATE('2026-08-01','YYYY-MM-DD')
    AND t.createddate >= TO_DATE('<MONDAY>','YYYY-MM-DD') AND t.createddate < TO_DATE('<SATURDAY>','YYYY-MM-DD')
    AND EXISTS (SELECT 1 FROM transactionline l2 JOIN item i ON i.id=l2.item
                WHERE l2.transaction=t.id AND i.custitem_ccc_item_category IN (1,2))
) x
WHERE NVL(x.loc,' ') NOT LIKE '%HallPass%'
GROUP BY x.flow, x.lag
ORDER BY 1,2
```
   Write the `data` array to nslag.json BY SCRIPT (never retype). Basis: records posted last week (final, does not change later), not records moved last week (those keep changing as late postings arrive).
4. `python3 fli_kpi.py dashboard.html nslag.json <MONDAY> > msg.md` (script: claude/fli_kpi.py). Exit 2 = a section had no data; post anyway, NA shows.
5. Post msg.md exactly as printed to #fli-team (C09S5MSJKDJ) with slack_send_message. One post per week: before posting, read the channel's last 20 messages and skip if a "FLI KPIs · last week (<same dates>)" post already exists.
6. If NetSuite is down or the dashboard cannot be read, do not post; push Derek "FLI KPI post skipped: <reason>".

## Definitions (what the script computes)
- NetSuite: share of raw-material IFs/IRs created last week posted within 2 business days of the move date (TO IF, TO IR, PO IR; HallPass excluded). Median and P90 business days. "Delivered with no IR yet" = run TOs delivered last week whose NetSuite status is not received/closed.
- Runs vs co-man SLA: run TOs delivered last week, plus TOs whose SLA date was last week and are still not delivered. On time = delivered on or before the run SLA.
- Runs vs our plan: same, against the date committed on the Truck Execution Board (BASE.to drop, else ship).
- Docs: run TOs picked up last week with both BOL and packing list in the NS Super Highway (EXT.docs, from the Freight Docs Index). Shows how many came from the shipper vs a co-man receipt scan, which are missing, and receipts filed for trucks delivered last week.

## First post
Week of 11/30: NetSuite 28% of 194, SLA 92% (11 of 12), plan 54% (7 of 13), docs 69% (11 of 16). Saved as a Slack draft 12/7, not sent by the task.
