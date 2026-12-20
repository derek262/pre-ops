#!/usr/bin/env python3
"""Guard for the TO Paperwork Board (Super Highway): index.html is head + template + closing tags, shw.json parses with
rows and an asof, and the page still fetches shw.json.  python3 tools/shw_guard.py index.html shw.json"""
import json, sys
s = open(sys.argv[1], encoding='utf8').read(); bad = []
try:
    j = json.load(open(sys.argv[2])); n = len(j.get('rows', []))
    if n < 50: bad.append(f'shw.json has {n} rows (partial?)')
    if not j.get('asof'): bad.append('shw.json has no asof')
except Exception as e:
    bad.append(f'shw.json: {e}')
if "fetch('shw.json')" not in s: bad.append('page no longer loads shw.json')
if not s.rstrip().endswith('</html>'): bad.append('page not closed')
for b in bad: print('FAIL', b)
print('shw guard OK' if not bad else f'shw guard: {len(bad)} failures'); sys.exit(1 if bad else 0)
