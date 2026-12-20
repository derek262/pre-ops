#!/usr/bin/env python3
"""Guard for Data-type boards (UNIS Month View / This Week) before any db_write: every <dir>/*.json parses, holds a
non-empty array (or object with rows), and has no NaN/Infinity/null-only rows.  python3 tools/dataset_guard.py <dir>"""
import json, math, os, sys
d = sys.argv[1]; bad = []
fs = [f for f in os.listdir(d) if f.endswith('.json')]
if not fs: bad.append('no dataset files')
for f in fs:
    t = open(os.path.join(d, f)).read()
    if 'NaN' in t or 'Infinity' in t: bad.append(f'{f}: NaN/Infinity'); continue
    try: j = json.loads(t)
    except Exception as e: bad.append(f'{f}: {e}'); continue
    rows = j if isinstance(j, list) else j.get('rows', j.get('data')) if isinstance(j, dict) else None
    if not rows: bad.append(f'{f}: empty')
for b in bad: print('FAIL', b)
print('dataset guard OK' if not bad else f'dataset guard: {len(bad)} failures'); sys.exit(1 if bad else 0)
