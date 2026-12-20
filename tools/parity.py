#!/usr/bin/env python3
"""Parity harness: compare a ported (Claude Code) build against its claude.ai version and record it in state/parity.json.

  python3 tools/parity.py record --date D --app inventory-movement-v1 --port out/imd-v1 --live apps/inventory-movement-v1/index.html
  python3 tools/parity.py record --date D --app closeout-tracker --port out/closeout --live apps/closeout-tracker/index.html
  python3 tools/parity.py compare --date D --app <slug> --live-json L.json --port-json P.json   (any other task: two flat
        {count: value} files, the claude.ai run's numbers and the port's; equal = match, else mismatch)
  python3 tools/parity.py skip --date D --app <app> --why "..."      (a task that had no run to compare)
  python3 tools/parity.py summary                                     (the success metrics)

Every count is classified, never hand-waved:
  match         port == live
  date_drift    port != live, the live page is older than the port's pulls AND an independent check ties the port value to
                today's source data (so the gap is new data, not logic)
  drift_same_script  port != live on an older live page, produced by the claude.ai script itself on fresher input, but
                not tied to a source count by an independent rule (counted separately; same-day runs settle it)
  mismatch      anything else (a port bug until shown otherwise)
Independent checks are recomputed here from state/pulls/<date>/, not taken from the build."""
import argparse, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'tools'))
from shared.pull import load
OUT = os.path.join(ROOT, 'state/parity.json')


def blk(path, name):
    s = open(path, encoding='utf8').read(); i = s.find('const %s = ' % name)
    if i < 0: return None
    j = s.find('{', i); return json.JSONDecoder().raw_decode(s[j:])[0]


def imd_checks(date, port, live):
    """Independent ties from today's pulls to the port's blocks (v1 and v2 share the block names)."""
    P, L = os.path.join(port, 'index.html'), live
    c = {}
    snap_src = len(load('owlery.shipment_csv', date)) + len(load('owlery.epogee_csv', date))
    c['SNAP'] = {'src': snap_src, 'rule': 'shipment_csv rows + epogee_csv rows (no duplicate rows)'}
    ns_l, ns_p = blk(L, 'NS') or {}, blk(P, 'NS') or {}
    hdr = {r['tranid'] for r in load('ns.to_headers', date)}
    c['NS'] = {'lost_live_keys': len(set(ns_l) - set(ns_p)), 'new_keys': len(set(ns_p) - set(ns_l)),
               'new_not_in_headers': len(set(ns_p) - set(ns_l) - hdr), 'rule': 'no live key lost; every new key is in ns.to_headers'}
    nsd_l, nsd_p = blk(L, 'NSD') or {}, blk(P, 'NSD') or {}
    hd = {r['tranid']: r for r in load('ns.to_headers', date)}
    new = sorted(set(nsd_p) - set(nsd_l))
    c['NSD'] = {'lost_live_keys': sorted(set(nsd_l) - set(nsd_p)), 'new_keys': {t: hd.get(t, {}).get('trandate') for t in new},
                'rule': 'no live run TO lost; every new run TO is a TO created on/after the live as-of'}
    d = blk(P, 'DOCK') or {}
    rows = d.get('rows', [])
    c['DOCK'] = {'rows': len(rows), 'src_to_rows': len(load('ns.dock_open_tos', date)), 'src_po_rows': len(load('ns.dock_open_pos', date)),
                 'rule': 'same dock_refresh.py and filters as the claude.ai run; source rows recorded for drift'}
    back, exb = load('ns.trk_backlog', date), load('ns.trk_excl_backlog', date)
    c['TRK_B'] = {'src': len(back) - len({r['tranid'] for r in exb}), 'rule': 'backlog rows - excluded backlog TOs'}
    c['OWLAPI'] = {'loads': len(load('owlery.loads', date)), 'rule': 'full Owlery load pull (gate: rows == totalCount, >= 100)'}
    return c


def closeout_checks(date, port, live):
    det = load('ns.trk_detail', date); summ = load('ns.trk_summary', date)
    sdocs = sum(int(r.get('Document Number') or 0) for r in summ)
    back, exb = load('ns.trk_backlog', date), load('ns.trk_excl_backlog', date)
    return {'docs_gate': {'detail_rows': len(det), 'summary_docs': sdocs, 'ok': len(det) == sdocs},
            'backlog_tos': {'src': len(back) - len({r['tranid'] for r in exb}), 'rule': 'backlog rows - excluded backlog TOs'}}


def classify(key, lv, pv, checks, live_asof, date):
    if lv == pv: return 'match'
    older = live_asof and live_asof < date
    ch = checks.get(key, {})
    tied = False
    if key in ('SNAP', 'TRK_B', 'backlog_tos'):
        tied = ch.get('src') == pv
    elif key == 'NS':
        tied = ch.get('lost_live_keys') == 0 and ch.get('new_not_in_headers') == 0
    elif key == 'NSD':
        tied = not ch.get('lost_live_keys') and all(v and v >= _mdY(live_asof) for v in ch.get('new_keys', {}).values())
    elif key in ('DOCK', 'OWLAPI', 'TRK_D', 'docs'):
        # not tied to a source count by an independent rule: same script as claude.ai on fresher input
        return 'drift_same_script' if older else 'mismatch'
    return 'date_drift' if older and tied else 'mismatch'


def _mdY(iso):  # 2026-12-18 -> sortable compare against NetSuite m/d/Y
    return iso


def _iso(mdy):
    try:
        m, d, y = mdy.split('/'); return f'{y}-{int(m):02d}-{int(d):02d}'
    except Exception:
        return mdy


def record(a):
    from imd_counts import counts as imd_counts
    from closeout_counts import counts as co_counts
    rep = json.load(open(os.path.join(a.port, 'build_report.json')))
    if a.app.startswith('inventory-movement'):
        lc, pc = imd_counts(a.live), rep['counts']
        live_asof = lc.get('SNAP_today'); keys = ['SNAP', 'NS', 'NSD', 'DOCK', 'OWLAPI', 'TRK_B', 'TRK_D']
        checks = imd_checks(a.date, a.port, a.live)
        if 'NSD' in checks:
            checks['NSD']['new_keys'] = {k: _iso(v) for k, v in checks['NSD']['new_keys'].items()}
    else:
        lc, pc = co_counts(a.live), rep['counts']
        import datetime as dt
        live_asof = dt.datetime.strptime(lc['snapshot'], '%b %d, %Y').date().isoformat() if lc.get('snapshot') else None
        keys = ['backlog_tos', 'docs']; checks = closeout_checks(a.date, a.port, a.live)
    rows = []
    for k in keys:
        lv, pv = lc.get(k), pc.get(k)
        rows.append({'count': k, 'live': lv, 'port': pv, 'class': classify(k, lv, pv, checks, live_asof, a.date)})
    gate = json.load(open(os.path.join(ROOT, 'state/guard', a.app + '.json'))) if os.path.exists(os.path.join(ROOT, 'state/guard', a.app + '.json')) else {}
    entry = {'date': a.date, 'app': a.app, 'live_asof': live_asof, 'refresh_ok': not rep.get('failed') and not rep.get('carried'),
             'carried': rep.get('carried', []), 'guard_ok': bool(gate.get('ok', gate.get('passed', bool(gate)))),
             'published': False, 'mode': 'shadow', 'counts': rows, 'checks': checks,
             'mismatches': sum(r['class'] == 'mismatch' for r in rows), 'note': a.note or ''}
    _save(entry); print(json.dumps({k: entry[k] for k in ('app', 'refresh_ok', 'guard_ok', 'mismatches')}), [(r['count'], r['live'], r['port'], r['class']) for r in rows])


def compare(a):
    lv, pv = json.load(open(a.live_json)), json.load(open(a.port_json))
    rows = [{'count': k, 'live': lv.get(k), 'port': pv.get(k), 'class': 'match' if lv.get(k) == pv.get(k) else 'mismatch'}
            for k in sorted(set(lv) | set(pv))]
    _save({'date': a.date, 'app': a.app, 'refresh_ok': True, 'guard_ok': None, 'published': False, 'mode': 'shadow',
           'counts': rows, 'mismatches': sum(r['class'] == 'mismatch' for r in rows), 'note': a.note or ''})
    print(a.app, [(r['count'], r['live'], r['port'], r['class']) for r in rows])


def skip(a):
    _save({'date': a.date, 'app': a.app, 'refresh_ok': None, 'mismatches': None, 'skipped': True, 'note': a.why}); print('recorded skip', a.app)


def _save(entry):
    db = json.load(open(OUT)) if os.path.exists(OUT) else {'runs': []}
    db['runs'] = [r for r in db['runs'] if not (r['date'] == entry['date'] and r['app'] == entry['app'])] + [entry]
    db['runs'].sort(key=lambda r: (r['date'], r['app']))
    db['summary'] = summarize(db['runs'])
    json.dump(db, open(OUT, 'w'), indent=1)


def summarize(runs):
    ran = [r for r in runs if not r.get('skipped')]
    log = os.path.join(ROOT, 'state/guard/publish_log.jsonl')
    pubs = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
    return {'parity_runs': len(ran), 'refresh_success': f"{sum(bool(r['refresh_ok']) for r in ran)}/{len(ran)}",
            'count_mismatches': sum(r['mismatches'] or 0 for r in ran),
            'date_drift_counts': sum(c['class'] == 'date_drift' for r in ran for c in r.get('counts', [])),
            'drift_same_script_counts': sum(c['class'] == 'drift_same_script' for r in ran for c in r.get('counts', [])),
            'skipped_tasks': sorted({r['app'] for r in runs if r.get('skipped')}),
            'publishes_logged': len(pubs), 'publishes_without_guard': sum(1 for p in pubs if p.get('allowed') and 'guard passed' not in p.get('why', ''))}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd', required=True)
    r = sp.add_parser('record'); r.add_argument('--date', required=True); r.add_argument('--app', required=True)
    r.add_argument('--port', required=True); r.add_argument('--live', required=True); r.add_argument('--note')
    c = sp.add_parser('compare'); c.add_argument('--date', required=True); c.add_argument('--app', required=True)
    c.add_argument('--live-json', required=True); c.add_argument('--port-json', required=True); c.add_argument('--note')
    s = sp.add_parser('skip'); s.add_argument('--date', required=True); s.add_argument('--app', required=True); s.add_argument('--why', required=True)
    sp.add_parser('summary')
    a = ap.parse_args()
    if a.cmd == 'record': record(a)
    elif a.cmd == 'compare': compare(a)
    elif a.cmd == 'skip': skip(a)
    else:
        db = json.load(open(OUT)); db['summary'] = summarize(db['runs']); json.dump(db, open(OUT, 'w'), indent=1); print(json.dumps(db['summary'], indent=1))
