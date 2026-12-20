#!/usr/bin/env python3
"""Guard for the TO Close-Out Tracker page: template fully filled, backlog and docs present, no NaN.
  python3 tools/closeout_guard.py index.html"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from closeout_counts import counts
s = open(sys.argv[1], encoding='utf8').read(); bad = []
if '@@' in s: bad.append('unfilled template placeholder')
if 'NaN' in s.replace('NaN-', ''): bad.append('NaN in page')
c = counts(sys.argv[1])
if c['docs'] < 100: bad.append(f"only {c['docs']} IF/IR docs (partial pull?)")
if c['backlog_tos'] < 1: bad.append('empty backlog')
for b in bad: print('FAIL', b)
print('closeout guard OK', c if not bad else ''); sys.exit(1 if bad else 0)
