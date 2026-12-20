-- id: run_ifir_links
-- source: pre/claude/slack_run_threads_monitor.md (copied by shared/extract_queries.py; edit the source, not this file)
SELECT p.tranid, n.tranid, n.type, n.trandate, n.createddate FROM previoustransactionlink l JOIN transaction p ON p.id=l.previousdoc JOIN transaction n ON n.id=l.nextdoc WHERE p.type='TrnfrOrd' AND p.tranid IN ({tranids}) AND n.type IN ('ItemShip','ItemRcpt')
