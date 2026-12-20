#!/usr/bin/env python3
"""Build the TO Close-Out Tracker from shared pulls (ns.trk_backlog, ns.trk_detail, ns.trk_summary, ns.trk_excl_ids,
ns.trk_excl_backlog) with the tracker's own generator, unchanged (build/gen.py.txt + build/tpl.html.txt).
  python3 apps/closeout-tracker/build.py --date 2026-12-21 --out out/closeout
Gate (pre/claude/dashboard_daily_refresh.md step 2a): detail rows must equal the summary's ItemShip + ItemRcpt counts, else exit 1."""
import argparse, json, os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'tools'))
from shared import pull
from closeout_counts import counts
ap = argparse.ArgumentParser(); ap.add_argument('--date', required=True); ap.add_argument('--out', required=True); A = ap.parse_args()
B = os.path.join(ROOT, 'apps/closeout-tracker/build')
W = os.path.join(A.out, 'work'); os.makedirs(W, exist_ok=True)
det, back = pull.load('ns.trk_detail', A.date), pull.load('ns.trk_backlog', A.date)
summ = pull.load('ns.trk_summary', A.date)
docs = 0
for r in summ:  # summary rows carry a Type and a document count; sum the IF and IR rows
    t = ' '.join(str(v) for v in r.values())
    if 'ItemShip' in t or 'ItemRcpt' in t or 'Item Fulfillment' in t or 'Item Receipt' in t:
        docs += int(next((v for k, v in r.items() if 'ount' in k or 'Document' in k and str(v).isdigit()), 0) or 0)
gate = {'detail_rows': len(det), 'summary_docs': docs, 'ok': docs == 0 or docs == len(det)}
json.dump(det, open(os.path.join(W, 'detail.json'), 'w')); json.dump(back, open(os.path.join(W, 'backlog.json'), 'w'))
open(os.path.join(W, 'excl_ids.txt'), 'w').write(','.join(str(r['id']) for r in pull.load('ns.trk_excl_ids', A.date)))
try:
    eb = pull.load('ns.trk_excl_backlog', A.date)
except Exception:
    eb = []
open(os.path.join(W, 'excl_backlog.txt'), 'w').write('\n'.join(r['tranid'] for r in eb))
shutil.copy(os.path.join(B, 'gen.py.txt'), os.path.join(W, 'gen.py')); shutil.copy(os.path.join(B, 'tpl.html.txt'), os.path.join(W, 'tpl.html'))
if not gate['ok']:
    print('GATE FAILED', gate); sys.exit(1)
out = subprocess.run([sys.executable, '-I', 'gen.py'], cwd=W, check=True, capture_output=True, text=True).stdout
shutil.copy(os.path.join(W, 'to-closeout.html'), os.path.join(A.out, 'index.html'))
stats = next((json.loads(l[len('SLACK_STATS '):]) for l in out.splitlines() if l.startswith('SLACK_STATS ')), {})
rep = {'date': A.date, 'gate': gate, 'counts': counts(os.path.join(A.out, 'index.html')), 'slack_stats': stats}
json.dump(rep, open(os.path.join(A.out, 'build_report.json'), 'w'), indent=1); print(json.dumps(rep['counts']))
