#!/usr/bin/env python3
"""Guard for PRE Ops (v2 design, Derek 12/20): v2's own dashboard guard on the split page, then a browser smoke.
Usage: python3 tools/ops_v2_guard.py out/ops   (needs out/ops/files.txt from apps/ops/v2_build.py)"""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = sys.argv[1]
r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools/dashboard_guard.py'), os.path.join(out, 'index.html'), '--files', os.path.join(out, 'files.txt')], capture_output=True, text=True)
print((r.stdout + r.stderr).strip())
if r.returncode: sys.exit('v2 guard failed')
s = subprocess.run(['node', os.path.join(ROOT, 'tools/js/ops_v2_smoke.js'), os.path.abspath(out), ''], capture_output=True, text=True, timeout=600)
bad = json.loads((s.stdout.strip().splitlines() or ['["smoke produced no result"]'])[-1])
if s.returncode or bad: sys.exit('browser smoke failed: ' + '; '.join(bad[:10]) + s.stderr[-400:])
print('ops guard OK (v2 design): v2 guard passed, every tab renders at 1440 and 400 px, timeline drawn')
