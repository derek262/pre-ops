"""Checks for the `backend` module (run by tools/ops_guard.py).

Parity: the clean-up list, rule tables and audit tables must equal what the old IMD v1 page's own render functions
produced on the same day's data (cleanTab/rulesTab/auditTab, captured by feeds/backend.py), and the plain-words queue
rules must still match apps/ops/build.py.
"""
import collections, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def _tbl(blocks, h):
    for b in blocks or []:
        if b.get('h') == h:
            for i in b.get('items', []):
                if i.get('t') == 'table': return i
    return None


def check(out, D):
    bad = []
    p = os.path.join(out, 'data', 'backend.json')
    if not os.path.exists(p): return ['data/backend.json missing']
    F = json.load(open(p)); O = F.get('old') or {}
    if O.get('fail'): return ['old page logic did not run: ' + str(O['fail'])[:300]]
    if O.get('errs'): bad.append('old page raised errors while running its logic: ' + '; '.join(O['errs'])[:300])
    C = O.get('cleanup') or []
    # 1. clean-up list = old cleanTab table (same rows, same order, same why/action)
    t = _tbl(O.get('cleanTab'), 'TMS clean-up')
    if not t: bad.append('old cleanTab table not captured')
    else:
        if len(t['rows']) != len(C): bad.append(f"clean-up rows {len(C)} != old Backend tab {len(t['rows'])}")
        for r, c in zip(t['rows'], C):
            if r[0] != c['id'] or r[6] != c['why'] or r[7] != c['act']:
                bad.append(f"clean-up row differs from old page: {c['id']} vs {r[0]}"); break
    chips = ' '.join(i.get('text', '') for b in O.get('cleanTab') or [] if b.get('h') == 'TMS clean-up' for i in b['items'] if i['t'] == 'p')
    for act, n in collections.Counter(c['act'] for c in C).items():
        if f'{n} · {act}' not in chips: bad.append(f'clean-up count for "{act}" ({n}) not on the old page')
    if O.get('csv', '').count('\n') != len(C): bad.append('CSV rows != clean-up rows')
    # 2. rules and audit tables present with the old page's rows
    want = {('rulesTab', 'What the status labels mean'): 3, ('rulesTab', "How a truck's dates and status are decided"): 8,
            ('rulesTab', 'Where the data comes from'): len((json.load(open(p)).get('extFeeds') or [])),
            ('rulesTab', 'Run registry'): len(O.get('runs') or []), ('rulesTab', 'Warehouses'): len(O.get('wh') or []),
            ('auditTab', 'Data sources'): 8, ('auditTab', 'Column meanings (Trucks tab)'): 5, ('auditTab', 'Rules the dashboard follows'): 8,
            ("auditTab", "Alignment with Chuck's NetSuite posting-lag logic"): 7}
    for (src, h), n in want.items():
        t = _tbl(O.get(src), h)
        if not t: bad.append(f'old {src} section missing: {h}')
        elif len(t['rows']) != n: bad.append(f'old {src} "{h}": {len(t["rows"])} rows, expected {n}')
    if not O.get('consts', {}).get('minHeavy'): bad.append('heavy-day rule not captured')
    # 2b. date repair (same as the scorecard): the clean-up must not change, and the run log keeps every finished run
    raw = O.get('raw') or {}
    if raw.get('cleanup') is not None and raw['cleanup'] != [c['id'] + '|' + c['act'] for c in C]:
        bad.append('clean-up list changes when the cut NetSuite dates are repaired; check which one is right')
    lg, lg0 = _tbl(O.get('runLog'), 'Run log'), _tbl(raw.get('runLog'), 'Run log')
    if lg and lg0 and [r[0] for r in lg['rows']] != [r[0] for r in lg0['rows']]: bad.append('run log lists different runs after the date repair')
    sc = os.path.join(out, 'data', 'scorecard.json')
    if lg and os.path.exists(sc):  # when the scorecard is in the same build, the finished-run numbers must agree with it
        S_ = json.load(open(sc)); RL = {k: v for k, v in (S_.get('runs') or {}).items()}
        for r in lg['rows']:
            m = re.search(r'\((\d+) of (\d+)\)', r[4] or '')
            x = RL.get(r[0]) or {}
            rl = x.get('runlog')
            if m and rl and (int(m.group(1)), int(m.group(2))) != (rl.get('ok'), rl.get('n')): bad.append(f'run log {r[0]} {m.group(0)} != scorecard run log {rl.get("ok")} of {rl.get("n")}')
    # 3. PRE Ops queue rules in plain words still match build.py (anchors from feeds/backend.py)
    import importlib.util
    spec = importlib.util.spec_from_file_location('bk_feed', os.path.join(ROOT, 'apps/ops/feeds/backend.py')); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    src = open(os.path.join(ROOT, 'apps/ops/build.py'), encoding='utf8').read() + open(os.path.join(ROOT, 'apps/ops/index.html'), encoding='utf8').read()
    for name, _, anchor in m.APP_RULES:
        if anchor and anchor not in src: bad.append(f'queue rule "{name}" no longer matches build.py; update APP_RULES')
    # 4. freshness covers every pull in shared/sources.json
    ids = set(json.load(open(os.path.join(ROOT, 'shared/sources.json')))['pulls'])
    if ids != {x['id'] for x in F.get('pulls', [])}: bad.append('freshness table does not list every shared pull')
    if not F.get('comments'): bad.append("Derek's comments log not read")
    if not F.get('changes'): bad.append('no design-change markers read from the old page')
    return bad
