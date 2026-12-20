-- id: ifir_docs
-- source: .claude/skills/production-readiness-dashboard/SKILL.md (copied by shared/extract_queries.py; edit the source, not this file)
SELECT DISTINCT t.tranid, t.type, t.trandate, t.createddate, BUILTIN.DF(tl.createdfrom) AS from_to FROM transaction t JOIN transactionline tl ON tl.transaction = t.id WHERE t.type IN ('ItemShip','ItemRcpt') AND tl.mainline = 'F' AND tl.itemtype IS NOT NULL AND BUILTIN.DF(tl.createdfrom) LIKE 'Transfer Order #TO%' AND t.trandate >= TO_DATE('{today-21}','YYYY-MM-DD')
