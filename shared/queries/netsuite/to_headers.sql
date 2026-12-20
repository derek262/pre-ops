-- id: to_headers
-- source: .claude/skills/production-readiness-dashboard/SKILL.md (copied by shared/extract_queries.py; edit the source, not this file)
SELECT t.tranid, t.status, t.trandate, t.memo FROM transaction t WHERE t.type = 'TrnfrOrd' AND t.trandate >= TO_DATE('{today-21}','YYYY-MM-DD')
