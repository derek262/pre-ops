-- id: trk_excl_ids
-- source: pre/claude/dashboard_daily_refresh.md (copied by shared/extract_queries.py; edit the source, not this file)
SELECT t.id FROM transaction t WHERE t.type='TrnfrOrd' AND t.id >= {minid} AND (LOWER(BUILTIN.DF(t.transferlocation)) LIKE '%realcold%' OR LOWER(BUILTIN.DF(t.transferlocation)) LIKE '%coldtrack%' OR LOWER(BUILTIN.DF(t.transferlocation)) LIKE '%roadtex%')
