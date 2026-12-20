#!/usr/bin/env python3
"""Ship signals for the IMD daily refresh: carry the previous ship json forward and overlay today's warehouse signals,
the way the claude.ai refresh does (pre/claude/dashboard_daily_refresh.md, learnings 12/4 #4, 12/14 #3):
  1. start from state/ship_state/ship_<last date before today>.json (carried forward; nothing is dropped);
  2. run pre/claude/ship_signals.py (unchanged) once per UNIS nightly workbook in date order (each holds only the prior
     day's Daily Shipping Report), with the latest Summit InventoryHistory and the ASMB receipt map (asmbrec) on the last;
  3. overlay per TO and per source key: the new entry replaces the old one, except a UNIS entry the old json already has
     as SHIPPED for the same DN (the earlier shipment stays).
asmbrec = previous asmbrec ∪ today's REC# emails (shared.adapters.asmbrec_from_threads), earliest date per TO.

  python3 apps/inventory-movement-v1/ship_merge.py --prev ship_prev.json --asmbrec-prev asmbrec_prev.json
      --unis u1.json [u2.json ...] --summit s.json [--threads gmail_threads.json --tos tranids.txt] --out-ship X --out-asmbrec Y
Inputs are the Drive read_file_content JSON wrappers ({fileContent}); ship_signals.py reads them directly."""
import argparse, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from shared import adapters
SIG = os.path.join(ROOT, 'pre/claude/ship_signals.py')


def overlay(old, new):
    out = {k: dict(v) for k, v in old.items()}
    for to, src in new.items():
        cur = out.setdefault(to, {})
        for key, val in src.items():
            o = cur.get(key)
            if key == 'unis' and o and o.get('status') == 'SHIPPED' and o.get('dn') == val.get('dn') and val.get('status') != 'SHIPPED':
                continue
            cur[key] = val
    return out


def signals(tmp, **kw):
    out = os.path.join(tmp, 'sig.json')
    args = [sys.executable, '-I', SIG, '--out', out]
    for k, v in kw.items():
        if v: args += ['--' + k, v]
    subprocess.run(args, check=True, capture_output=True, text=True)
    return json.load(open(out))


def main(a):
    ship = json.load(open(a.prev)) if a.prev else {}
    rec = json.load(open(a.asmbrec_prev)) if a.asmbrec_prev else {}
    if a.threads:
        tos = set(open(a.tos).read().split()) if a.tos else None
        for to, d in adapters.asmbrec_from_threads(json.load(open(a.threads)), tos).items():
            rec[to] = min(d, rec.get(to) or d)
    with tempfile.TemporaryDirectory() as tmp:
        rp = os.path.join(tmp, 'asmbrec.json'); json.dump(rec, open(rp, 'w'))
        unis = a.unis or [None]
        for i, u in enumerate(unis):
            last = i == len(unis) - 1
            ship = overlay(ship, signals(tmp, unis=u, summit=a.summit if last else None,
                                         asmbrec=rp if last else None, nulogy=a.nulogy if last else None))
    json.dump(ship, open(a.out_ship, 'w'), indent=1)
    json.dump(dict(sorted(rec.items(), key=lambda kv: kv[1], reverse=True)), open(a.out_asmbrec, 'w'), indent=1)
    print(json.dumps({'ship_tos': len(ship), 'asmbrec_tos': len(rec)}))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--prev'); ap.add_argument('--asmbrec-prev'); ap.add_argument('--unis', nargs='*'); ap.add_argument('--summit')
    ap.add_argument('--nulogy'); ap.add_argument('--threads'); ap.add_argument('--tos')
    ap.add_argument('--out-ship', required=True); ap.add_argument('--out-asmbrec', required=True)
    main(ap.parse_args())
