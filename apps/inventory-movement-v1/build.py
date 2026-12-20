#!/usr/bin/env python3
"""Build the Inventory Movement Dashboard (v1) from shared pulls. Reads ONLY state/pulls/<date>/ (shared/pull.py) and a
fresh read of the live page; calls the verified scripts in pre/claude/ unchanged. Never publishes (the publish gate does).

  python3 apps/inventory-movement-v1/build.py --date 2026-12-21 --base <fresh index.html> --out out/imd-v1 [--files files.txt]

Each step runs only when every pull it needs passed its row gate; otherwise the block is carried forward from the base
and named in out/imd-v1/build_report.json (never invented). Order follows pre/claude/dashboard_daily_refresh.md.
"""
import argparse, json, os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from shared import pull, adapters

PRE = os.path.join(ROOT, 'pre/claude')
ap = argparse.ArgumentParser()
ap.add_argument('--date', required=True); ap.add_argument('--base', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--files'); ap.add_argument('--runmap', default=os.path.join(PRE, 'runmap.json'))
A = ap.parse_args(); A.out = os.path.abspath(A.out); A.runmap = os.path.abspath(A.runmap)
os.makedirs(A.out, exist_ok=True)
W = os.path.join(A.out, 'work'); os.makedirs(W, exist_ok=True)
cur = os.path.join(W, 'dash.html'); shutil.copy(A.base, cur)
report = {'date': A.date, 'base': os.path.abspath(A.base), 'steps': []}


def have(*ids):
    try:
        for i in ids:
            pull.load(i, A.date)
        return True
    except Exception as e:
        return str(e)


def step(name, needs, fn):
    ok = have(*needs)
    if ok is not True:
        report['steps'].append({'step': name, 'status': 'carried', 'why': ok}); return
    try:
        fn(); report['steps'].append({'step': name, 'status': 'ran'})
    except subprocess.CalledProcessError as e:
        report['steps'].append({'step': name, 'status': 'failed', 'why': str(e)}); report['failed'] = True


def run(*args):
    subprocess.run([sys.executable, '-I', *args], check=True, cwd=W)


def exp(pid, name, how='data'):
    p = os.path.join(W, name); pull.main(['export', pid, p, '--date', A.date, '--as', how]); return p


def snap_and_ns():
    csvp = exp('owlery.shipment_csv', 'owl.csv', 'raw')
    if have('owlery.epogee_csv') is True:  # concatenated into the CSV BEFORE refresh_dashboard.py (run logs 12/14, 12/16)
        ep = exp('owlery.epogee_csv', 'epogee.csv', 'raw')
        a, b = open(csvp, encoding='utf-8-sig').read().splitlines(), open(ep, encoding='utf-8-sig').read().splitlines()
        if a[0] != b[0]: raise SystemExit('Epogee CSV columns differ from the David Protein CSV')
        import csv as _csv, io as _io, re as _re
        def loc(v):
            return 'Murphy' if v.startswith('Murphy Warehouse') else _re.sub(r' \(([^,()]*), ([A-Z]{2})\)', r' (\1 \2)', v)
        seen = set(a[1:]); add = []
        for line in b[1:]:
            if not line or line in seen: continue
            r = next(_csv.reader([line])); r[6] = loc(r[6]); r[9] = loc(r[9])
            buf = _io.StringIO(); _csv.writer(buf, lineterminator='').writerow(r); add.append(buf.getvalue())
        a += add
        open(csvp, 'w', encoding='utf-8').write('\n'.join(a) + '\n')
    rows = lambda pid: pull.load(pid, A.date)
    for pid, f in (('ns.to_headers', 'headers.json'), ('ns.to_lines', 'lines.json'), ('ns.ifir_docs', 'docs.json')):
        json.dump(rows(pid), open(os.path.join(W, f), 'w'))
    # runmap filtered to the live RULES.runs keys (pipeline learning 12/11 #5, 12/4: drop REUP-* and runs not live)
    import re
    h = open(cur, encoding='utf8').read(); i = h.find('const RULES = '); k = h.find('runs:', i); e = h.find('\n  }', k)
    live = set(re.findall(r"^\s*'([^']+)'\s*:\s*\{", h[k:e], re.M))
    rm = json.load(open(A.runmap)); rm['runs'] = {kk: v for kk, v in rm['runs'].items() if kk in live}
    report['runmap_keys'] = sorted(rm['runs']); json.dump(rm, open(os.path.join(W, 'runmap_live.json'), 'w'))
    args = [os.path.join(PRE, 'refresh_dashboard.py'), '--html', cur, '--csv', csvp, '--asof', A.date,
            '--headers', 'headers.json', '--lines', 'lines.json', '--docs', 'docs.json', '--runmap', 'runmap_live.json', '--out', cur]
    if os.path.exists(os.path.join(W, 'ship.json')):
        args += ['--ship', 'ship.json']
    run(*args)


def dock():
    run(os.path.join(PRE, 'dock_refresh.py'), cur, exp('ns.dock_open_tos', 'dock_to.json'), exp('ns.dock_open_pos', 'dock_po.json'), A.date, cur)


def trk():
    det = pull.load('ns.trk_detail', A.date); back = pull.load('ns.trk_backlog', A.date)
    json.dump(det, open(os.path.join(W, 'detail.json'), 'w')); json.dump(back, open(os.path.join(W, 'backlog.json'), 'w'))
    open(os.path.join(W, 'excl_ids.txt'), 'w').write(','.join(str(r['id']) for r in pull.load('ns.trk_excl_ids', A.date)))  # COMMA-separated (learning 12/4 #6)
    ex_b = pull.load('ns.trk_excl_backlog', A.date) if have('ns.trk_excl_backlog') is True else []
    open(os.path.join(W, 'excl_backlog.txt'), 'w').write('\n'.join(r['tranid'] for r in ex_b))
    run(os.path.join(PRE, 'trk_refresh.py'), '--html', cur, '--detail', 'detail.json', '--backlog', 'backlog.json',
        '--excl-ids', 'excl_ids.txt', '--excl-backlog', 'excl_backlog.txt', '--asof', A.date, '--out', cur)


def owlapi():
    rows = adapters.owlery_api_csv(pull.load('owlery.loads', A.date))
    p = os.path.join(W, f'owlery_api_{A.date}.csv'); adapters.write_csv(rows, p)
    run(os.path.join(PRE, 'owlery_api_apply.py'), cur, p, A.date + ' CT', cur)


def ship():
    """Ship signals (dashboard_daily_refresh.md step 3a): carry the last state/ship_state files forward, overlay every UNIS
    nightly since the last run in date order, Summit + asmbrec on the last pass (ship_merge.py; replay 12/17->12/18 = live)."""
    import glob, re
    st = os.path.join(ROOT, 'state/ship_state')
    prev = lambda pat: ([f for f in sorted(glob.glob(os.path.join(st, pat))) if re.search(r'(\d{4}-\d{2}-\d{2})', f).group(1) < A.date] or [None])[-1]
    u = sorted(pull.load('drive.unis_nightly', A.date), key=lambda r: r['title']); ups = []
    for i, r in enumerate(u):
        f = os.path.join(W, f'unis_{i}.json'); json.dump(r, open(f, 'w')); ups.append(f)
    sm = sorted(pull.load('drive.summit_history', A.date), key=lambda r: r['title'])[-1]
    smp = os.path.join(W, 'summit.json'); json.dump(sm, open(smp, 'w'))
    th = os.path.join(W, 'threads.json'); json.dump(pull.load('gmail.asmb_receipts', A.date), open(th, 'w'))
    so, ao = os.path.join(A.out, f'ship_{A.date}.json'), os.path.join(A.out, f'asmbrec_{A.date}.json')
    args = [os.path.join(ROOT, 'apps/inventory-movement-v1/ship_merge.py'), '--unis', *ups, '--summit', smp, '--threads', th,
            '--out-ship', so, '--out-asmbrec', ao]
    for flag, pat in (('--prev', 'ship_*.json'), ('--asmbrec-prev', 'asmbrec_*.json')):
        f = prev(pat)
        if f: args += [flag, f]
    subprocess.run([sys.executable, *args], check=True, cwd=W)
    shutil.copy(so, os.path.join(W, 'ship.json'))
    report['ship_state'] = {'prev': prev('ship_*.json'), 'tos': len(json.load(open(so)))}


def owners():
    p = os.path.join(W, 'headers_owners.json'); json.dump(pull.load('ns.to_headers', A.date), open(p, 'w'))
    run(os.path.join(ROOT, 'apps/inventory-movement-v1/owners.py'), cur, p, A.date, cur)


step('SHIP (ship_merge.py: UNIS nightly, Summit, ASMB REC#)', ['drive.unis_nightly', 'drive.summit_history', 'gmail.asmb_receipts'], ship)
step('SNAP+NS+NSD (refresh_dashboard.py)', ['owlery.shipment_csv', 'ns.to_headers', 'ns.to_lines', 'ns.ifir_docs'], snap_and_ns)
step('DOCK (dock_refresh.py)', ['ns.dock_open_tos', 'ns.dock_open_pos'], dock)
step('TRK (trk_refresh.py)', ['ns.trk_detail', 'ns.trk_backlog', 'ns.trk_excl_ids'], trk)
step('OWLAPI (owlery_api_apply.py via shared.adapters)', ['owlery.loads'], owlapi)
step('OWNERS_TBL + NS e (owners.py)', ['ns.to_headers'], owners)
shutil.copy(cur, os.path.join(A.out, 'index.html'))
if A.files:
    shutil.copy(A.files, os.path.join(A.out, 'files.txt'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from imd_counts import counts
report['counts'] = counts(os.path.join(A.out, 'index.html'))
report['carried'] = [s['step'] for s in report['steps'] if s['status'] != 'ran']
json.dump(report, open(os.path.join(A.out, 'build_report.json'), 'w'), indent=1)
print(json.dumps({k: report[k] for k in ('counts', 'carried')}, indent=1))
sys.exit(2 if report.get('failed') else 0)
