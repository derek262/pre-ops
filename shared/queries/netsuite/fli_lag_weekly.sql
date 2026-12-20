-- id: fli_lag_weekly
-- source: pre/claude/fli_weekly_kpi.md (copied by shared/extract_queries.py; edit the source, not this file)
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
    AND t.createddate >= TO_DATE('{monday}','YYYY-MM-DD') AND t.createddate < TO_DATE('{saturday}','YYYY-MM-DD')
    AND EXISTS (SELECT 1 FROM transactionline l2 JOIN item i ON i.id=l2.item
                WHERE l2.transaction=t.id AND i.custitem_ccc_item_category IN (1,2))
) x
WHERE NVL(x.loc,' ') NOT LIKE '%HallPass%'
GROUP BY x.flow, x.lag
ORDER BY 1,2
