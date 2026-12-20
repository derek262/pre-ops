-- id: to_lines
-- source: .claude/skills/production-readiness-dashboard/SKILL.md (copied by shared/extract_queries.py; edit the source, not this file)
SELECT t.tranid, BUILTIN.DF(tl.item) AS item_name, tl.quantity, tl.quantityshiprecv FROM transaction t JOIN transactionline tl ON tl.transaction = t.id WHERE t.type = 'TrnfrOrd' AND {to_filter} AND tl.mainline = 'F' AND tl.itemtype IS NOT NULL
