#!/usr/bin/env python3
"""Copy every SuiteQL query out of the doc that owns it into shared/queries/netsuite/<id>.sql, by script.
Never edit a .sql by hand: fix the source doc, rerun this.  python3 shared/extract_queries.py [--check]
Placeholders are normalized to {today}, {today-N}, {today+N}, {monday}, {saturday}, {tranids}, {minid}, {to_filter}.
"""
import os, re, sys, hashlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'shared/queries/netsuite')

def fenced(path, n):
    t = open(os.path.join(ROOT, path), encoding='utf8').read()
    return re.findall(r'```sql\n(.*?)```', t, re.S)[n].strip()

def tick(path, anchor):
    """first `SELECT ...` backtick span on the first line containing anchor"""
    for line in open(os.path.join(ROOT, path), encoding='utf8'):
        if anchor in line:
            return re.search(r'`(SELECT [^`]+)`', line).group(1).strip()
    raise SystemExit(f'anchor not found: {anchor} in {path}')

SKILL = '.claude/skills/production-readiness-dashboard/SKILL.md'
SPECS = [  # id, source path, getter
    ('to_headers', SKILL, lambda p: tick(p, 'Headers: `SELECT')),
    ('to_lines', SKILL, lambda p: tick(p, 'Lines: `SELECT')),
    ('ifir_docs', SKILL, lambda p: tick(p, 'IF/IR docs: `SELECT')),
    ('dock_open_tos', 'pre/claude/dock_plan.md', lambda p: fenced(p, 0)),
    ('dock_open_pos', 'pre/claude/dock_plan.md', lambda p: fenced(p, 1)),
    ('po_lines_short_watch', 'pre/claude/short_watch.md', lambda p: tick(p, 'NetSuite (connector): `SELECT')),
    ('fli_lag_weekly', 'pre/claude/fli_weekly_kpi.md', lambda p: fenced(p, 0)),
    ('run_ifir_links', 'pre/claude/slack_run_threads_monitor.md', lambda p: tick(p, 'SuiteQL that works for checks 3/4')),
    ('shw_to_lines', 'pre/claude/super_highway/RUNBOOK.md', lambda p: tick(p, 'SELECT t.id, t.tranid, t.status, t.trandate, t.memo, BUILTIN.DF(t.transferlocation)')),
    ('shw_ifir_docs', 'pre/claude/super_highway/RUNBOOK.md', lambda p: tick(p, '`ns_docs.json`')),
    ('trk_excl_ids', 'pre/claude/dashboard_daily_refresh.md', lambda p: None),  # written from the prose spec below (prose, not a query block)
]
NORM = [
    (r"TO_DATE\('MM/DD/YYYY','MM/DD/YYYY'\)", "TO_DATE('{today-21}','YYYY-MM-DD')"),
    (r"TO_DATE\(\.\.\.\)", "TO_DATE('{today-21}','YYYY-MM-DD')"),
    (r"<today minus (\d+) days>", r"{today-\1}"), (r"<today plus (\d+) days>", r"{today+\1}"),
    (r"<MONDAY>", "{monday}"), (r"<SATURDAY>", "{saturday}"),
    (r"IN \(\.\.\.\)", "IN ({tranids})"), (r"<same TO filter>", "{to_filter}"),
]
# the docs write this one as prose ("SELECT t.id ... OR ... '%coldtrack%' OR ..."), so its full form lives here, quoted from
# pre/claude/dashboard_daily_refresh.md step 2b with the elided OR terms spelled out.
TRK_EXCL = ("SELECT t.id FROM transaction t WHERE t.type='TrnfrOrd' AND t.id >= {minid} AND "
            "(LOWER(BUILTIN.DF(t.transferlocation)) LIKE '%realcold%' OR LOWER(BUILTIN.DF(t.transferlocation)) LIKE '%coldtrack%' "
            "OR LOWER(BUILTIN.DF(t.transferlocation)) LIKE '%roadtex%')")

def build():
    out = {}
    for qid, src, get in SPECS:
        q = TRK_EXCL if qid == 'trk_excl_ids' else get(src)
        for a, b in NORM:
            q = re.sub(a, b, q)
        q = q.replace("<today minus 50 days>", "TO_DATE('{today-50}','YYYY-MM-DD')")
        q = re.sub(r"t\.trandate >= \{today-50\}", "t.trandate >= TO_DATE('{today-50}','YYYY-MM-DD')", q)
        head = f"-- id: {qid}\n-- source: {src} (copied by shared/extract_queries.py; edit the source, not this file)\n"
        out[qid] = head + q + "\n"
    return out

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    bad = 0
    for qid, txt in build().items():
        p = os.path.join(OUT, qid + '.sql')
        if '--check' in sys.argv:
            if not os.path.exists(p) or open(p).read() != txt: print('stale', p); bad = 1
        else:
            open(p, 'w').write(txt)
    if '--check' not in sys.argv: print('wrote', len(build()), 'queries')
    sys.exit(bad)
