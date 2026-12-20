-- id: dock_open_pos
-- source: pre/claude/dock_plan.md (copied by shared/extract_queries.py; edit the source, not this file)
SELECT t.tranid, t.status, BUILTIN.DF(t.entity) AS vendor, BUILTIN.DF(tl.location) AS loc, tl.expectedreceiptdate AS eta,
  COUNT(*) AS nlines, SUM(tl.quantity - NVL(tl.quantityshiprecv,0)) AS open_qty, RPAD('x',150,'x') AS pad
FROM transaction t JOIN transactionline tl ON tl.transaction=t.id
WHERE t.type='PurchOrd' AND t.status IN ('B','D','E') AND tl.mainline='F' AND tl.itemtype IS NOT NULL
  AND tl.quantity > NVL(tl.quantityshiprecv,0)
  AND tl.expectedreceiptdate >= TO_DATE('{today-14}','YYYY-MM-DD') AND tl.expectedreceiptdate <= TO_DATE('{today+24}','YYYY-MM-DD')
GROUP BY t.tranid, t.status, BUILTIN.DF(t.entity), BUILTIN.DF(tl.location), tl.expectedreceiptdate
