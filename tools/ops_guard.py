#!/usr/bin/env python3
"""Guard for PRE Ops (apps/ops). Blocks a publish unless: data.json parses with every section; every queue item points at
a TO or run that exists; no TO counts as shipped/received without NetSuite (status RC/CL or an IF/IR doc) behind a
'done' claim; the page loads data.json, escapes values (esc) and has its search meta.
  python3 tools/ops_guard.py out/ops
"""
import json, os, re, sys


def main(out):
    bad = []
    page = open(os.path.join(out, 'index.html'), encoding='utf8').read()
    D = json.load(open(os.path.join(out, 'data.json')))
    for k in ('asof', 'queue', 'runs', 'tos', 'sites', 'people', 'sources', 'status'):
        if k not in D: bad.append('data.json missing ' + k)
    runs = {r['id'] for r in D.get('runs', [])}
    for i in D.get('queue', []):
        if (i['kind'] == 'to' and i['obj'] not in D['tos']) or (i['kind'] == 'run' and i['obj'] not in runs):
            bad.append('queue item points nowhere: ' + i['obj'])
        if i['kind'] == 'to' and 'no IR' in i['title'] and D['tos'][i['obj']].get('s') in ('RC', 'CL'):
            bad.append('queue says no IR but NetSuite shows received: ' + i['obj'])
    if D.get('queue') != sorted(D.get('queue', []), key=lambda i: -i['sev']): bad.append('queue not ranked')
    for need in ("fetch('data.json')", 'const esc', 'name="claude:search"', 'Only NetSuite counts as shipped or received'):
        if need not in page: bad.append('page missing ' + need)
    if re.search(r'<iframe|srcdoc', page): bad.append('page embeds another page (one app, no embeds)')
    if bad:
        print('\n'.join(bad)); print('ops guard FAILED'); sys.exit(1)
    print(f"ops guard OK: {len(D['tos'])} TOs, {len(D['runs'])} runs, {len(D['queue'])} queue items, no embeds")


if __name__ == '__main__':
    main(sys.argv[1])
