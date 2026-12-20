"""Guard checks for the warehouses module (run by tools/ops_guard.py).
Parity with the old pages on the same data:
  - the UNIS forecast block is byte-for-byte the IMD v2 data/UNISFC.json (and the IMD v1 window.UNISFC it came from);
  - every weekly total = booked + ordered + estimated, cost = freight out + freight in + UNIS fees (UNIS month view weeks);
  - the drill-down rows ("what's in each number") add up to each weekly part, so every number has its POs/TOs behind it;
  - storage bills = pallets on hand x $10.50 (UNIS storage dataset rule);
  - the dock plan events are the IMD v1 model (feed runs v1 buildModel), every event points at a load, every day >= as-of;
  - Warehouse actuals: restricted to what IMD v2 can see (Owlery CSV dates, no NetSuite dock pallet fallback), the module's
    counting rule gives exactly v2's own whMoves (run in the feed on the same model) for every owned warehouse and period.
"""
import collections, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def check(out, D):
    bad = []
    p = os.path.join(out, 'data', 'warehouses.json')
    if not os.path.exists(p): return ['data/warehouses.json missing']
    W = json.load(open(p))
    for k in ('T', 'rules', 'loads', 'ev', 'done', 'fc'):
        if k not in W: bad.append('missing ' + k)
    if bad: return bad
    T = W['T']
    if T != D['asof']: bad.append(f"dock model as-of {T} != data as-of {D['asof']}")
    n = len(W['loads'])
    for e in W['ev']:
        if not (0 <= e[3] < n): bad.append('event points at no load: ' + str(e)); break
        if e[2] != 'OVERDUE' and e[2] < T: bad.append('event before as-of: ' + str(e)); break
        if e[1] not in ('in', 'out'): bad.append('bad direction: ' + str(e)); break
    if not W['ev']: bad.append('dock plan has no events')
    ids = {w['id'] for w in W['rules']['wh']}
    if not {'ASMB', 'UNIS'} <= ids: bad.append('RULES.wh lost ASMB/UNIS')
    if W['rules']['capDir'].get('ASMB') != {'in': 8, 'out': 8} or W['rules']['capDir'].get('UNIS') != {'out': 3}:
        bad.append('dock caps differ from Derek 12/3 (ASMB 8/8, UNIS out 3): ' + json.dumps(W['rules']['capDir']))
    fc = W['fc']
    if not fc: return bad + ['no UNIS forecast']
    v2 = json.load(open(os.path.join(ROOT, 'dashboards/inventory-movement-v2/data/UNISFC.json')))
    same = {k: v for k, v in fc.items() if k not in ('asof_iso', 'src')}
    if same != v2: bad.append('UNIS forecast differs from IMD v2 data/UNISFC.json')
    if not fc.get('asof_iso'): bad.append('forecast as-of not readable: ' + str(fc.get('asof')))
    for w in fc['weeks']:
        for d in ('in', 'out'):
            if abs(w[d + '_booked'] + w[d + '_planned'] + w[d + '_likely'] - w[d + '_total']) > 1: bad.append(f"{w['week']} {d}: parts != total")
        if abs(w['freight_out'] + w['freight_in'] + w['unis'] - w['cost_total']) > 1: bad.append(f"{w['week']}: cost parts != total")
    mp = {'Booked': 'booked', 'Ordered': 'planned', 'Estimated': 'likely', 'Freight out': 'freight_out', 'Freight in': 'freight_in', 'UNIS fees': 'unis'}
    s = collections.defaultdict(float); cols = fc['why']['cols']
    for r in fc['why']['rows']:
        R = dict(zip(cols, r)); s[(R['week'], R['dir'], R['part'])] += (R['cost'] if R['dir'] == 'cost' else R['plt']) or 0
    weeks = {w['week']: w for w in fc['weeks']}
    for (wk, d, part), v in s.items():
        if wk not in weeks: continue
        key = (d + '_' + mp[part]) if d in ('in', 'out') else mp[part]
        if abs(weeks[wk][key] - v) > 1: bad.append(f'why rows {wk} {d} {part} = {v:.1f}, week says {weeks[wk][key]}')
    for w in weeks.values():
        for d, parts in (('in', ('Booked', 'Ordered', 'Estimated')), ('out', ('Booked', 'Ordered', 'Estimated'))):
            for part in parts:
                if w[d + '_' + mp[part]] > 0.5 and (w['week'], d, part) not in s: bad.append(f"{w['week']} {d} {part}: number with nothing behind it")
    bad += v2_actuals(W)
    for r in fc['storage']:
        if abs(r['pallets'] * 10.5 - r['bill']) > 1: bad.append(f"storage {r['month']}: {r['pallets']} x $10.50 != {r['bill']}")
    return bad


def v2_actuals(W):
    ref = W.get('v2act')
    if not W.get('v2'): return ['IMD v2 definitions (catOf, RULES.wh, whMoves) not found in the v2 page']
    if not ref: return ['v2 whMoves reference not computed']
    L, T, own = W['loads'], W['T'], W['owned']
    if not all(L[i].get('cat') for i in W['done']): return ['loads without an IMD v2 category']
    rx = [(w['id'], re.compile(w['re'], re.I)) for w in W['rules']['wh']]
    def whof(n):
        n = str(n or '').split(',')[0].strip()
        return next((i for i, r in rx if r.search(n)), None)
    import datetime as dt
    d0 = dt.date.fromisoformat(T); m0 = d0.replace(day=1); lm1 = m0 - dt.timedelta(days=1)
    q0 = d0.replace(month=(d0.month - 1) // 3 * 3 + 1, day=1)
    rng = {'mtd': (m0.isoformat(), T), 'lm': (lm1.replace(day=1).isoformat(), lm1.isoformat()), 'qtd': (q0.isoformat(), T), 'ytd': (d0.replace(month=1, day=1).isoformat(), T)}
    bad = []
    for p, (a, b) in rng.items():
        per = {}
        for i in W['done']:
            x = L[i]
            if x.get('dsrc'): continue          # dates filled from the Owlery API (v2 cannot read those dates)
            pl = x.get('palx') or x.get('pal') or 0
            if x['status'] == 'Delivered' and x['dd'] and a <= x['dd'] <= b and x['dest'] in own:
                y = per.setdefault(x['dest'], [0] * 8); y[0] += 1; y[1] += pl; y[2] += 0 if pl else 1
                if x.get('ontime') is not None: y[7] += 1; y[6] += 1 if x['ontime'] else 0
            if x['status'] in ('Delivered', 'In Progress') and x['pd'] and a <= x['pd'] <= b and whof(x['from']) in own:
                y = per.setdefault(whof(x['from']), [0] * 8); y[3] += 1; y[4] += pl; y[5] += 0 if pl else 1
        r = {w: [y[k] for k in ('inL', 'inP', 'inNA', 'outL', 'outP', 'outNA', 'onT', 'onN')] for w, y in ref.get(p, {}).items()}
        if per != r: bad.append(f'warehouse actuals {p} differ from IMD v2 whMoves: {per} vs {r}')
    return bad
