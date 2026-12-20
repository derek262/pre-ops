#!/usr/bin/env python3
"""TO owners for the IMD (pre/claude/dashboard_to_owners.md; dashboard_daily_refresh.md step 1a; learnings 12/4 #5, 12/11 #6):
  - merge e (TO header employee, BUILTIN.DF(t.employee)) into NS for every NS key the header pull covers;
  - rebuild OWNERS_TBL from the same header pull: open = status B (PF) or D/E/F (PR); only TO<n>, 'TH PO' and 'PO #'
    tranids with an employee; run tag = first word of NS r before '/' (else 'untagged'); oldest = days since trandate.
Built from the fresh header pull, not from NS (NS carries older keys whose status is not refreshed).
If the header pull is missing, nothing is written and OWNERS_TBL keeps its as-of (never invented counts).

  python3 apps/inventory-movement-v1/owners.py <dash.html> <headers.json> <YYYY-MM-DD> <out.html>"""
import collections, datetime as dt, json, re, sys

OPEN = {'B': 'pf', 'D': 'pr', 'E': 'pr', 'F': 'pr'}
KEEP = re.compile(r'^(TO\d+|TH PO|PO #)')


def block(s, name):
    i = s.find('const %s = ' % name); j = s.find('{', i)
    obj, n = json.JSONDecoder().raw_decode(s[j:]); return obj, j, j + n


def mdy(v):
    m, d, y = v.split('/'); return dt.date(int(y), int(m), int(d))


def main(src, hp, date, out):
    s = open(src, encoding='utf8').read(); H = json.load(open(hp)); H = H['data'] if isinstance(H, dict) else H; asof = dt.date.fromisoformat(date)
    ns, a, b = block(s, 'NS')
    for r in H:
        if r.get('emp') and r['tranid'] in ns:
            ns[r['tranid']]['e'] = r['emp']
    s = s[:a] + json.dumps(ns) + s[b:]
    rows = collections.defaultdict(lambda: {'open': 0, 'pf': 0, 'pr': 0, 'runs': collections.Counter(), 'oldest': 0})
    for r in H:
        k = OPEN.get(r.get('status')); t = r['tranid']
        if not k or not r.get('emp') or not KEEP.match(t):
            continue
        x = rows[r['emp']]; x['open'] += 1; x[k] += 1
        tag = (ns.get(t, {}).get('r') or '').split('/')[0].split()
        x['runs'][tag[0] if tag else 'untagged'] += 1
        x['oldest'] = max(x['oldest'], (asof - mdy(r['trandate'])).days)
    tbl = {'asof': date, 'total': sum(x['open'] for x in rows.values()),
           'rows': [{'p': p, 'open': x['open'], 'pf': x['pf'], 'pr': x['pr'], 'runs': dict(x['runs']), 'oldest': x['oldest']}
                    for p, x in sorted(rows.items(), key=lambda kv: (-kv[1]['open'], kv[0]))]}
    _, a, b = block(s, 'OWNERS_TBL')
    s = s[:a] + json.dumps(tbl) + s[b:]
    open(out, 'w', encoding='utf8').write(s)
    print('OWNERS_TBL', tbl['total'], 'open TOs,', len(tbl['rows']), 'people; NS e on', sum('e' in v for v in ns.values()), 'keys')


if __name__ == '__main__':
    main(*sys.argv[1:5])
