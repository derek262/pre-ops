#!/usr/bin/env python3
"""Fail if any app or ported task keeps its own pull. Every SuiteQL / saved search / connector query lives in
shared/sources.json + shared/queries/ only. Scans apps/ (build code, not the published pages' text), tasks/*.md
(ported prompts; tasks/claudeai/ is the verbatim archive and is skipped) and tools/.  Exit 1 = a private pull exists."""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAT = re.compile(r'\bSELECT\b[^;]{0,400}?\bFROM\s+(transaction|transactionline|item|inventorynumber|previoustransactionlink|nexttransactionlinelink)\b|customsearch_[a-z0-9_]+', re.I | re.S)
ALLOW = {'tools/lint_pulls.py'}
hits = []
for base in ('apps', 'tasks', 'tools'):
    for dp, dns, fs in os.walk(os.path.join(ROOT, base)):
        if 'claudeai' in dp.split(os.sep):
            continue
        for f in fs:
            p = os.path.relpath(os.path.join(dp, f), ROOT)
            if p in ALLOW or f.endswith(('.html', '.json')) or '/x/' in p:
                continue
            t = open(os.path.join(ROOT, p), encoding='utf8', errors='replace').read()
            for m in PAT.finditer(t):
                hits.append((p, t[:m.start()].count('\n') + 1, m.group(0)[:70].replace('\n', ' ')))
for h in hits:
    print('private pull: %s:%d  %s' % h)
print(f'lint_pulls: {len(hits)} private pulls')
sys.exit(1 if hits else 0)
