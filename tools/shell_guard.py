#!/usr/bin/env python3
"""Guard for the PRE Ops shell (apps/shell/index.html), or with --page a basic page check for a page that is its own source.
Shell: every app in apps/apps.json has a tab embedding its live slug; runtime contract present; no srcdoc iframes; title + claude:search."""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[1:]
page = a[a.index('--page') + 1] if '--page' in a else a[0]
s = open(page, encoding='utf8').read()
bad = []
if not s.lstrip().lower().startswith('<!doctype html') and '--page' not in a: bad.append('not a full HTML document')
if 'srcdoc' in s: bad.append('iframe srcdoc (breaks outside review)')
if '<title>' not in s: bad.append('no <title>')
if '--page' not in a:
    if 'name="claude:search"' not in s: bad.append('no claude:search meta')
    if not re.search(r'use\??\.?\(\s*["\']embed["\']', s): bad.append('no embed runtime call')
    apps = json.load(open(os.path.join(ROOT, 'apps/apps.json')))['apps']
    for k, v in apps.items():
        if v['slug'] not in s: bad.append(f'tab missing for {k} ({v["slug"]})')
        if v['tab'] not in s: bad.append(f'tab label missing: {v["tab"]}')
for b in bad: print('FAIL', b)
print('shell guard OK' if not bad else f'shell guard: {len(bad)} failures')
sys.exit(1 if bad else 0)
