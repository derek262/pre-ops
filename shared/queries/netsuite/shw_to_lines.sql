-- id: shw_to_lines
-- source: pre/claude/super_highway/RUNBOOK.md (copied by shared/extract_queries.py; edit the source, not this file)
SELECT t.id, t.tranid, t.status, t.trandate, t.memo, BUILTIN.DF(t.transferlocation) AS to_loc, BUILTIN.DF(tl.location) AS line_loc, BUILTIN.DF(tl.item) AS item_name, tl.quantity, tl.quantityshiprecv FROM transaction t JOIN transactionline tl ON tl.transaction = t.id WHERE t.type = 'TrnfrOrd' AND t.trandate >= TO_DATE('08/01/2026','MM/DD/YYYY') AND t.status IN ('B','D','E','F') AND tl.mainline = 'F' AND tl.itemtype IS NOT NULL
