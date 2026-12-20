-- id: dock_open_tos
-- source: pre/claude/dock_plan.md (copied by shared/extract_queries.py; edit the source, not this file)
SELECT t.tranid, t.status, t.shipdate AS ship_d, t.custbody5 AS drop_d,
  (SELECT MAX(BUILTIN.DF(h.location)) FROM transactionline h WHERE h.transaction=t.id AND h.mainline='T') AS from_loc,
  (SELECT MAX(BUILTIN.DF(l.location)) FROM transactionline l WHERE l.transaction=t.id AND l.mainline='F' AND l.quantity>0) AS to_loc,
  (SELECT SUM(TO_NUMBER(NVL(l.custcol_ccc_of_pallets,'0'))) FROM transactionline l WHERE l.transaction=t.id AND l.mainline='F' AND l.quantity>0) AS pal,
  t.memo, RPAD('x',200,'x') AS pad
FROM transaction t
WHERE t.type='TrnfrOrd' AND t.status IN ('B','D','E','F')
  AND t.trandate >= TO_DATE('{today-100}','YYYY-MM-DD')
