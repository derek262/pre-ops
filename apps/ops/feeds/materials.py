"""PRE Ops module `materials`: raw material coverage per run, one object per material, and the queue items the old
Raw materials / Held up by material views flag (apps/ops/MODULES.md).

The logic is the IMD v1 page's, line for line (out/imd-v1/index.html: owlRows, buildModel (loads, runs, cls),
toState (picked/done), matTos, _others, matLines, materials, matDev, matSection, regKeys/runFinished, rmLagHTML stats).
IMD v2 runs the same code byte for byte (checks/materials.py diffs it). checks/materials.py runs the old page's own JS
on the same day's file and compares every run x ingredient number with what this feed computed.

Rules kept: received = NetSuite RC/CL with an IR (closed without IR is "unverified", never received); in transit is an
Owlery / warehouse / Geneva pickup signal (risk, not coverage); open TOs and ETAs are risk. Queue items only where the
old page shows a red flag (Not covered, Held up by material, UNIS short), never from new math.
"""
import collections, datetime as dt, json, math, re

jround = lambda x: math.floor(x + .5)  # JS Math.round

DEC = json.JSONDecoder()


def _blk(html, name, pre='const %s = '):
    i = html.find(pre % name)
    if i < 0: return None
    return DEC.raw_decode(html, i + len(pre % name))[0]


def _js_str(html, start, end):
    """Text the old page writes between two markers (copied by script, never retyped)."""
    i = html.find(start)
    if i < 0: return None
    j = html.find(end, i + len(start))
    return re.sub(r'<[^>]+>', '', html[i + len(start):j]).strip() if j > 0 else None


def parse_csv(t):  # parseCSV, same state machine
    rows, row, f, q, i = [], [], '', False, 0
    while i < len(t):
        c = t[i]
        if q:
            if c == '"':
                if i + 1 < len(t) and t[i + 1] == '"': f += '"'; i += 1
                else: q = False
            else: f += c
        elif c == '"': q = True
        elif c == ',': row.append(f); f = ''
        elif c in '\n\r':
            if c == '\r' and i + 1 < len(t) and t[i + 1] == '\n': i += 1
            row.append(f); f = ''
            if len(row) > 1 or row[0] != '': rows.append(row)
            row = []
        else: f += c
        i += 1
    if f != '' or row: row.append(f); rows.append(row)
    return rows


def _js_key_order(d):
    """Object.values order in JS: array-index keys ascending first, then the rest in insertion order."""
    idx = [k for k in d if re.fullmatch(r'0|[1-9]\d*', k) and int(k) < 2 ** 32 - 1]
    return [d[k] for k in sorted(idx, key=int)] + [d[k] for k in d if k not in set(idx)]


def owl_rows(rows, OWLAPI):
    H0 = rows[0] if rows else []
    if 'Load Number' not in H0: return rows
    ix = lambda n: H0.index(n) if n in H0 else -1
    H = ['Load', 'Reference #s', 'Status', 'Exception', 'Mode', 'Equipment', 'Brokers', 'Tags', 'Items', 'Pickup Location #1', 'Pickup Date #1', 'Dropoff Location #1', 'Dropoff Date #1']
    def fmt(s):
        m = re.match(r'^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}):(\d{2}))?', s or '')
        return f"{int(m[2])}/{int(m[3])}/{m[1]}" + (f", {m[4]}:{m[5]}" if m[4] else '') if m else ''
    st = lambda s: {'InProgress': 'In Progress', 'Ordered': 'Open'}.get(s, s)
    L = {}
    for r in rows[1:]:
        g = lambda n: (r[ix(n)] if 0 <= ix(n) < len(r) else '').strip()
        i = g('Load Number')
        if not i: continue
        x = L.setdefault(i, {'id': i, 'refs': [], 'status': st(g('Load Status')), 'pl': g('Pickup Location'), 'pd': g('Actual Pickup') or g('Scheduled Pickup'),
                             'dl': g('Delivery Location'), 'dd': g('Actual Delivery') or g('Scheduled Delivery'), 'broker': g('Trading Partner')})
        x['refs'].append(g('Order Number'))
        if g('Order Reference Numbers'): x['refs'].append(g('Order Reference Numbers'))
        if g('Actual Delivery'): x['act'] = 1
    for o, a in (OWLAPI or {}).get('loads', {}).items():
        if not a.get('load') or a.get('status') == 'Cancelled': continue
        x = L.setdefault(a['load'], {'id': a['load'], 'refs': [], 'broker': ''})
        if o not in x['refs']: x['refs'].append(o)
        x['status'] = st(a.get('status')); x['broker'] = a.get('carrier') or x.get('broker')
        if a.get('pu'): x['pl'] = a['pu'].get('loc') or x.get('pl'); x['pd'] = a['pu'].get('act') or a['pu'].get('sch') or x.get('pd')
        if a.get('dr'):
            x['dl'] = a['dr'].get('loc') or x.get('dl'); x['dd'] = a['dr'].get('act') or a['dr'].get('sch') or x.get('dd')
            if a['dr'].get('act'): x['act'] = 1
    for x in L.values():
        if x.get('act') and x.get('status') not in ('Cancelled', 'Invoiced'): x['status'] = 'Delivered'
    out = [H]
    for x in _js_key_order(L):
        out.append([x['id'], ' | '.join(x['refs']), x.get('status') or '', 'No', 'FTL', '', x.get('broker') or '', '', '', x.get('pl') or '', fmt(x.get('pd')), x.get('dl') or '', fmt(x.get('dd'))])
    return out


def _iso(s):
    m = re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})', s or '')
    return f"{m[3]}-{int(m[1]):02d}-{int(m[2]):02d}" if m else None


def model_loads(csv, T, NS, RULES_RUNS, PLANNED, OWLAPI):
    rows = owl_rows(parse_csv(csv.lstrip('\ufeff')), OWLAPI)
    H = rows[0] if rows else []
    ix = lambda n: H.index(n) if n in H else -1
    if H:
        ref_txt = ' | '.join((r[ix('Reference #s')] if ix('Reference #s') < len(r) else '') for r in rows[1:])
        for p in PLANNED:  # plannedRow: posted in NetSuite, not in Owlery
            ns = NS.get(p['id'])
            if ns and ns.get('s') in ('RC', 'CL'): continue
            if re.search(r'\b' + re.escape(p['id']) + r'\b', ref_txt): continue
            r = [''] * len(H)
            def put(n, v):
                if n in H: r[H.index(n)] = v
            put('Load', 'NB-' + p['id']); put('Reference #s', p['ref'] + (' RUN:' + p['run'] if p.get('run') else '')); put('Exception', 'No'); put('Status', 'Open')
            put('Tags', 'NOT BOOKED;' + p.get('tag', '')); put('Pickup Date #1', p.get('pu', '')); put('Pickup Location #1', p.get('from', ''))
            put('Dropoff Date #1', p.get('dr', '')); put('Dropoff Location #1', p.get('to', ''))
            rows.append(r)
    loads = []
    for r in rows[1:]:
        g = lambda n: (r[ix(n)] if 0 <= ix(n) < len(r) else '').strip()
        if not g('Load') or g('Status') == 'Cancelled': continue
        refs = g('Reference #s')
        L = {'id': g('Load'), 'refs': refs, 'status': {'Invoiced': 'Delivered', 'Dispatched': 'In Progress', 'Ordered': 'Open'}.get(g('Status'), g('Status'))}
        pu = [{'d': _iso(g('Pickup Date #' + k))} for k in '12' if g('Pickup Location #' + k) or g('Pickup Date #' + k)]
        L['tos'] = list(dict.fromkeys(re.findall(r'\bTO\d+\b|TH PO #\d{6}(?:-[A-Z]+)?', refs)))
        ns = [NS[t] for t in L['tos'] if t in NS]
        nsDone = bool(ns) and len(ns) == len(L['tos']) and all(x.get('s') in ('RC', 'CL') for x in ns)
        nsMoving = any(x.get('s') == 'PR' for x in ns)
        lt = list(dict.fromkeys(['LT' + m for m in re.findall(r'\bLT(\d{4})\b', refs)] + ['LT' + m for m in re.findall(r'TL-LT-(\d{4})', refs)]))
        rm = re.search(r'RUN:(.+)$', refs)
        run = rm[1].strip() if rm else None
        if not run: run = next((x['r'] for x in ns if x.get('r') and x['r'] in RULES_RUNS), None)
        if not run and lt: run = lt[0]
        if not run: run = next((x['r'] for x in ns if x.get('r')), None)
        if not run: run = 'Unlinked TO' if L['tos'] else ('Customer orders' if re.search(r'\bSO\d+', refs) else 'Unlinked')
        L['run'] = run
        p0 = (pu[0] if pu else {}).get('d')
        L['cls'] = ('delivered' if L['status'] == 'Delivered' else 'nsdone' if nsDone else 'transit' if L['status'] == 'In Progress'
                    else 'lag' if nsMoving else 'stale' if p0 and p0 < T else 'planned')
        loads.append(L)
    return loads


md = lambda d: f"{int(d[5:7])}/{int(d[8:10])}" if d else ''


def _load(ctx, pid):
    try: return ctx['pull'].load(pid, ctx['date'])
    except Exception: return None


def unis_num(x):
    try: return float(str(x).replace(',', '') or 0)
    except ValueError: return 0.0


def unis_now(ctx, codes):
    """Today's UNIS Current Inventory Report for the given item codes (rows split the way pre/claude/ship_signals.py does)."""
    rows = _load(ctx, 'drive.unis_nightly')
    if not rows: return {'asof': None, 'src': None, 'items': {}}
    f = sorted(rows, key=lambda r: r.get('title') or '')[-1]
    t, title = f.get('fileContent') or '', f.get('title') or ''
    i = t.find('Current Inventory Report CompanyID,')
    m = re.search(r'(\d{4})\.(\d{2})\.(\d{2})_(\d{4})', title)
    out = {'asof': f"{m[1]}-{m[2]}-{m[3]}" if m else None, 'src': title + ', sheet Current Inventory Report', 'items': {}}
    if i < 0: return out
    body = t[i + len('Current Inventory Report '):]
    hdr = next(iter(parse_csv(body.split(' Joliet,')[0])), [])
    ix = {h: n for n, h in enumerate(hdr)}
    need = ('Description', 'Available', 'Allocated', 'Hold', 'Incoming', 'On Hand')
    if not all(h in ix for h in need): return out
    want = set(codes)
    for line in re.split(r'\s(?=Joliet,")', body):
        if not line.startswith('Joliet,'): continue
        r = (parse_csv(line) or [[]])[0]
        if len(r) <= max(ix.values()): continue
        c = r[ix['Description']].split(' - ')[0].strip()
        if c not in want: continue
        x = out['items'].setdefault(c, {'avail': 0, 'alloc': 0, 'hold': 0, 'inc': 0, 'onhand': 0, 'rows': 0})
        for k, h in (('avail', 'Available'), ('alloc', 'Allocated'), ('hold', 'Hold'), ('inc', 'Incoming'), ('onhand', 'On Hand')): x[k] += unis_num(r[ix[h]])
        x['rows'] += 1
    return out


POST = {'A': 'Pending Supervisor Approval', 'B': 'Pending Receipt', 'D': 'Partially Received', 'E': 'Pending Billing/Partially Received'}


def open_pos(ctx, refs):
    rows = _load(ctx, 'ns.dock_open_pos')
    if rows is None: return None
    T = dt.date.fromisoformat(ctx['date'])
    out = {'asof': ctx['date'], 'from': str(T - dt.timedelta(days=14)), 'to': str(T + dt.timedelta(days=24)), 'po': {}}
    for ref in refs:
        m = re.match(r'\s*([A-Z]{1,3}[-\w]*\d)', ref or '')
        if not m: continue
        pid = m[1]
        hit = [r for r in rows if r.get('tranid') == pid]
        out['po'][ref] = {'id': pid, 'lines': [{'st': POST.get(r.get('status'), r.get('status')), 'vendor': r.get('vendor'), 'loc': r.get('loc'),
                                                  'eta': _iso(r.get('eta') or ''), 'open': r.get('open_qty')} for r in hit]}
    return out


NSCODE = {'B': 'PF', 'D': 'PR', 'E': 'PR', 'F': 'PR', 'G': 'RC', 'H': 'CL'}


def build(ctx):
    html, T = ctx['html'], ctx['date']
    B = ctx['B']
    NS, NSD, EXT, BASE, OWLAPI = B['NS'], B['NSD'], B['EXT'], B['BASE'], B['OWLAPI']
    GENEVA = _blk(html, 'GENEVA') or {'loads': {}}
    SNAP = _blk(html, 'SNAP') or {'csv': ''}
    RMLAG = _blk(html, 'RMLAG')
    RUNS = B['RUNS']  # RULES.runs (coman, build, dropDead)
    m = re.search(r'RUNLOG=\{runs:(\[.*?\]),notes:', html)
    RUNLOG = json.loads(m[1]) if m else []
    i = html.find('const PLANNED = ['); j = html.find('];', i)
    PLANNED = [dict(id=a, ref=b, run=c, tag=d, pu=e, **{'from': f}, dr=g, to=h) for a, b, c, d, e, f, g, h in re.findall(
        r'\{id:"([^"]*)",ref:"([^"]*)",run:"([^"]*)",tag:\'([^\']*)\',pu:"([^"]*)",from:"([^"]*)",dr:"([^"]*)",to:\'([^\']*)\'', html[i:j])] if i >= 0 else []
    WH = [(a, b, re.compile(c, re.I)) for a, b, c in re.findall(r"\{id:'([^']+)',\s*label:'([^']+)',\s*re:/(.+?)/i", html[html.find('const RULES = '):html.find('runs: {', html.find('const RULES = '))])]

    loads = model_loads(SNAP.get('csv', ''), T, NS, RUNS, PLANNED, OWLAPI)
    LM = {}
    for L in loads:
        for t in L['tos']: LM[t] = L
    active = collections.defaultdict(int)
    for L in loads:
        if L['cls'] in ('planned', 'transit', 'lag'): active[L['run']] += 1

    shared, split, req, base_to = EXT.get('shared') or {}, EXT.get('split') or {}, BASE.get('req') or {}, BASE.get('to') or {}
    plans = (BASE.get('meta') or {}).get('plans') or []
    nsd_keys = list(NSD)
    tos_of = lambda k: [t for t in nsd_keys if (NS.get(t) or {}).get('r') == k]
    def run_finished(k):
        t = tos_of(k)
        return bool(t) and not active.get(k) and all(NSCODE.get(NSD[x].get('s'), NSD[x].get('s')) in ('RC', 'CL') for x in t)
    archived = lambda k: any(x.get('k') == k for x in RUNLOG) or run_finished(k)
    build_of = lambda k: RUNS[k]['build']
    reg = [k for k in sorted(RUNS, key=lambda k: (build_of(k) or '9999-12-31', RUNS[k].get('coman') or '', k)) if not archived(k)]
    scope = [k for k in reg if active.get(k) or tos_of(k)]

    def to_state(to):
        d = NSD[to]; L = LM.get(to); code = NSCODE.get(d.get('s'), d.get('s')); done = code in ('RC', 'CL')
        owl_past = bool(d.get('owl')) and d['owl'] <= T
        w = d.get('wh') or {}
        whS = bool(w and ((w.get('unis') or {}).get('shipped') or (w.get('summit') or {}).get('shipped') or (w.get('nulogy') or {}).get('out')) and d.get('ship') and d['ship'] <= T)
        oa = (OWLAPI.get('loads') or {}).get(to)
        oaDone = bool(oa) and (oa.get('status') in ('Delivered', 'Invoiced') or bool((oa.get('dr') or {}).get('act')))
        gv = (GENEVA.get('loads') or {}).get(to)
        gvDone = bool(gv) and (gv.get('status') == 'Delivered' or bool((gv.get('dr') or {}).get('act')))
        picked = bool(L and L['status'] in ('In Progress', 'Delivered')) or owl_past or whS or bool(oa and (oa.get('status') == 'InProgress' or oaDone or (oa.get('pu') or {}).get('act'))) \
            or bool(gv and (gvDone or (gv.get('pu') or {}).get('act')))
        sig = ('Owlery load ' + L['id'] + ' ' + L['status']) if L and L['status'] in ('In Progress', 'Delivered') else 'Owlery delivered date' if owl_past else \
            'warehouse ship signal' if whS else 'Owlery pickup' if oa and (oa.get('status') == 'InProgress' or oaDone or (oa.get('pu') or {}).get('act')) else 'Geneva status email' if gv else None
        return {'done': done, 'code': code, 'picked': picked, 'irs': len(d.get('irs') or []), 'sig': sig if picked else None}

    def mat_tos(k):
        return [t for t in nsd_keys if (k in shared[t] if t in shared else (NS.get(t) or {}).get('r') == k)]

    def others(kj, to, n):
        s = 0
        for o in nsd_keys:
            if o != to and o not in shared and (NS.get(o) or {}).get('r') == kj:
                for mm, x in NSD[o]['lines']:
                    if mm == n: s += x
        return s

    def mat_lines(to, k):
        if split and to in split: return split[to].get(k) or []
        sh = shared.get(to)
        if not sh: return NSD[to]['lines']
        i, out = sh.index(k), []
        for n, q in NSD[to]['lines']:
            rem = q
            for j in range(i):
                need = (req.get(sh[j]) or {}).get(n, 0) - others(sh[j], to, n); rem -= min(rem, max(0, need))
            if i < len(sh) - 1:
                need = (req.get(k) or {}).get(n, 0) - others(k, to, n); rem = min(rem, max(0, need))
            if rem > .005: out.append([n, rem])
        return out

    ST = {}
    def materials(k):
        rows, unver, any_plan = {}, [], False
        def row(n):
            if n not in rows: rows[n] = {'n': n, 'ord': 0, 'rcv': 0, 'trn': 0, 'pen': 0, 'req': 0, 'hasReq': False, 'tos': []}
            return rows[n]
        for x in EXT.get('extra') or []:
            if x.get('run') == k:
                for n, q in x['lines']:
                    r = row(n); r['ord'] += q; r['pen'] += q; r['tos'].append([x['id'], q, 'extra'])
        for to in mat_tos(k):
            s = ST.setdefault(to, to_state(to))
            base = base_to[to]['lines'] if (k in plans and k not in req and to in base_to) else None
            received = bool(s['irs'] and s['done']); unverified = s['done'] and not s['irs']
            if unverified: unver.append(to)
            st = 'rcv' if received else 'unv' if unverified else 'trn' if s['picked'] else 'pen'
            for n, q in mat_lines(to, k):
                r = row(n); r['ord'] += q; r['tos'].append([to, q, st])
                if st in ('rcv', 'trn', 'pen'): r[st] += q
            if base:
                any_plan = True
                for n, q in base: r = row(n); r['req'] += q; r['hasReq'] = True
        if k in req:
            any_plan = True
            for n, q in req[k].items(): r = row(n); r['req'] += q; r['hasReq'] = True
        L = list(rows.values())
        for r in L:
            tg = r['req'] if r['hasReq'] else r['ord']
            r['target'] = tg
            r['flags'] = {'full': tg > 0 and r['rcv'] >= tg - .5, 'partial': r['rcv'] > .5 and r['rcv'] < tg - .5, 'transit': r['trn'] > .5,
                          'pending': r['pen'] > .5, 'notcov': (tg - (r['rcv'] + r['trn'] + r['pen']) > .5) if r['hasReq'] else None}
            r['gap'] = max(0, tg - (r['rcv'] + r['trn'] + r['pen'])) if r['hasReq'] else None
        import functools
        def cmp(a, b):
            d = int(a['flags']['full']) - int(b['flags']['full'])
            if d: return d
            d = b['pen'] - a['pen']
            if d: return -1 if d < 0 else 1
            ka, kb = (a['n'].casefold(), a['n']), (b['n'].casefold(), b['n'])  # a.n.localeCompare(b.n); the page re-sorts with localeCompare itself
            return (ka > kb) - (ka < kb)
        L.sort(key=functools.cmp_to_key(cmp))
        # matDev: plan vs quantities on posted TOs (+ extra lines), only for runs with BASE.req
        # matDev, in the old page's own order (plan names first, then names only on TOs/extras), then largest first (stable sort)
        off, total = [], 0
        if k in req:
            cm = {}
            for to in mat_tos(k):
                for n, q in mat_lines(to, k): cm[n] = cm.get(n, 0) + q
            for x in EXT.get('extra') or []:
                if x.get('run') == k:
                    for n, q in x['lines']: cm[n] = cm.get(n, 0) + q
            for n in dict.fromkeys(list(req[k]) + list(cm)):
                total += 1; d = cm.get(n, 0) - req[k].get(n, 0)
                if abs(d) > .5: off.append([n, d])
        return {'list': L, 'unver': unver, 'anyPlan': any_plan, 'offRaw': off, 'off': sorted(off, key=lambda x: -abs(x[1])), 'offTotal': total}

    runs = {}
    for k in RUNS:
        X = materials(k)
        runs[k] = {**X, 'reg': k in reg, 'archived': archived(k), 'plan': k in plans, 'req': k in req, 'tos': mat_tos(k)}

    # every material: runs that need or carry it, and every TO in the network whose lines carry it
    mats = collections.defaultdict(lambda: {'runs': [], 'tos': []})
    for k, X in runs.items():
        for r in X['list']:
            mats[r['n']]['runs'].append(k)
    for t, x in ctx['tos'].items():
        for ln in x.get('lines') or []:
            if ln[0] in mats or ln[0] in {n for d in NSD.values() for n, _ in d['lines']}:
                q = mats[ln[0]]
                if t not in [y[0] for y in q['tos']]: q['tos'].append([t, ln[1], ln[2]])
                else: next(y for y in q['tos'] if y[0] == t)[1] += ln[1]
    for k, X in runs.items():
        for r in X['list']:
            for t, q, st in r['tos']:
                if st == 'extra' and t not in [y[0] for y in mats[r['n']]['tos']]: mats[r['n']]['tos'].append([t, q, None])
    for n, M in mats.items():
        M['tos'].sort(key=lambda y: (ctx['tos'].get(y[0], {}).get('ship') or ctx['tos'].get(y[0], {}).get('created') or '', y[0]), reverse=True)

    held = {'blocked': EXT.get('blocked') or [], 'short': [m for m in EXT.get('mat') or [] if m['avail'] < m['need']], 'stock': EXT.get('mat') or [],
            'src': EXT.get('srcINV'), 'inv_asof': _iso(re.sub(r'(\d{4})\.(\d{2})\.(\d{2})', r'\2/\3/\1', EXT.get('srcINV') or ''))}
    # Newer than the old page: today's UNIS Current Inventory Report (drive.unis_nightly) for the same item codes, shown beside
    # the stock check with its own date (the "needed" side stays the old stock check's, so "short" keeps the old rule and date).
    held['now'] = unis_now(ctx, [m['code'] for m in held['stock']])
    # The filling PO on a held-up row, looked up in NetSuite's open POs (ns.dock_open_pos: ETA window today-14..today+24).
    held['po'] = open_pos(ctx, [b.get('po') for b in held['blocked']])

    # Raw material posting lag (rmLagHTML stats: nearest-rank percentiles, last full month vs the one before)
    lag = None
    if RMLAG:
        asof = dt.date.fromisoformat(RMLAG['asof']); cur = RMLAG['asof'][:7]
        def bd_between(a, b):
            c, t = 0, a
            while t <= b:
                if t.weekday() < 5: c += 1
                t += dt.timedelta(days=1)
            return c
        g = {}
        for mo, f, l, n in RMLAG['hist']:
            for kk in ('All', f): g.setdefault((mo, kk), []).append([l, n])
        stats = {}
        for (mo, f), h in g.items():
            h = sorted(h, key=lambda z: z[0]); N = sum(z[1] for z in h)
            def q(p):
                need = max(1, math.ceil(p * N)); c = 0
                for l, n in h:
                    c += n
                    if c >= need: return l
                return h[-1][0]
            y, mm = map(int, mo.split('-')); end = (dt.date(y + (mm == 12), mm % 12 + 1, 1) - dt.timedelta(days=1))
            stats[mo + '|' + f] = {'m': mo, 'f': f, 'n': N, 'ot': jround(100 * sum(n for l, n in h if l <= 2) / N), 'sd': jround(100 * sum(n for l, n in h if l == 0) / N),
                                   'p20': q(.2), 'med': q(.5), 'p80': q(.8), 'p90': q(.9), 'avg': jround(10 * sum(l * n for l, n in h) / N) / 10,
                                   'prov': bd_between(end + dt.timedelta(days=1), asof) < 10}
        sites = {}
        for s, f, n, ot, sd, av in RMLAG['site']:
            x = sites.setdefault(s, {'s': s, 'n': 0, 'ot': 0, 'f': {}, 'code': next((c for c, _, rx in WH if rx.search(s.split(',')[0].strip())), None)})
            x['n'] += n; x['ot'] += ot; x['f'][f] = [n, ot]
        lag = {'asof': RMLAG['asof'], 'cur': cur, 'months': sorted({r[0] for r in RMLAG['hist']}), 'stats': stats, 'sites': list(sites.values()),
               'def': _js_str(html, '<summary>How the KPI is defined</summary><p class="sub">', ' As of ${'),
               'sitesNote': (lambda t: t and 'Sites with 5 ' + t)(_js_str(html, '<p class="sub">Sites with 5', '</p>'))}

    text = {'notcov': 'What "Not covered" means. ' + (_js_str(html, '<b>What "Not covered" means.</b>', '</div>') or ''),
            'noplan': 'Requirement is the quantity ordered in NetSuite. ' + (_js_str(html, '<b>Requirement is the quantity ordered in NetSuite.</b>', '</div>') or ''),
            'covered': _js_str(html, 'Raw materials</h2><p class="sub">', '</p>'),
            'held': _js_str(html, 'Held up by material</h2><p class="sub">', 'UNIS stock check')}

    # queue: the old page's own red flags, for runs it still shows (regKeys) inside the core's live window
    Tn = dt.date.fromisoformat(T)
    days = lambda d: (dt.date.fromisoformat(d) - Tn).days
    Q = []
    for k in reg:
        R = RUNS[k]; bd, dd = days(R['build']), days(R['dropDead'])
        if bd < -3: continue
        nc = [r for r in runs[k]['list'] if r['flags']['notcov']]
        if nc:
            sev = 55 if bd < 0 else min(88, max(60, 86 - 2 * max(dd, 0)))
            Q.append({'sev': sev, 'kind': 'run', 'obj': k, 'group': 'runs',
                      'title': f"{k}: {len(nc)} ingredient{'s' if len(nc) != 1 else ''} not covered by any TO",
                      'why': '; '.join(f"{r['n']} short {jround(r['gap']):,}" for r in sorted(nc, key=lambda r: -r['gap'])[:3]) + (f", +{len(nc) - 3} more" if len(nc) > 3 else '')
                             + (f" · built {md(R['build'])}" if bd < 0 else f" · drop dead {md(R['dropDead'])}"),
                      'act': 'Open the run coverage: raise a TO for the gap or confirm the plan changed'})
    for b in held['blocked']:
        k = b.get('run')
        if k not in reg: continue  # the old page shows held-up rows only for runs in its run list
        dd = days(RUNS[k]['dropDead'])
        Q.append({'sev': min(88, max(60, 85 - 2 * max(dd, 0))), 'kind': 'run', 'obj': k, 'group': 'runs', 'title': f"{k}: held up by material ({b.get('mat')})",
                  'why': f"{b.get('id')}: {b.get('why')}", 'act': 'Chase the filling PO' + (f" ({b['po']})" if b.get('po') else '') + ' and confirm the truck'})
    for s in held['short']:
        Q.append({'sev': 70, 'kind': 'other', 'obj': s['code'], 'group': 'runs', 'go': 'materials-network', 'title': f"UNIS short: {s['code']} {s['name']}",
                  'why': f"{jround(s['need']):,} cs needed, {jround(s['avail']):,} available at UNIS ({held['src']})", 'act': 'Find the PO that fills demand before the DN'})

    data = {'asof': T, 'runs': runs, 'reg': reg, 'scope': scope, 'mats': mats, 'held': held, 'lag': lag, 'text': text,
            'runmeta': {k: {'build': v['build'], 'dropDead': v['dropDead'], 'coman': v['coman']} for k, v in RUNS.items()},
            'states': {t: {'sig': s['sig'], 'code': s['code']} for t, s in ST.items()},
            'shared': shared, 'split': list(split), 'extra': [{'id': x['id'], 'run': x.get('run'), 'route': x.get('route'), 'ns': x.get('ns')} for x in EXT.get('extra') or []],
            'src': {'imd': ctx['imd'], 'reqSrc': (BASE.get('meta') or {}).get('reqSrc'), 'owl': OWLAPI.get('asof'), 'geneva': GENEVA.get('asof'), 'snap': SNAP.get('today')}}
    src = {'UNIS stock check': held['inv_asof'], 'RM posting lag': lag and lag['asof']}
    if held['now']['asof']: src['UNIS inventory'] = held['now']['asof']
    return {'data': data, 'queue': Q, 'sources': src}
