"""Scorecard feed (apps/ops/MODULES.md): OTIF to SLA per run, OTIF to the logistics plan, NetSuite posting lag
(per run, the close-out tracker, and Chuck's four areas), on time by shipment category, carriers, and per-owner lag.

Logic is ported line by line from the verified pages (function names in comments):
  IMD v1 out/imd-v1/index.html: otifProd, otifLog, dlvDate, ddOf/dropDead, lagStats/bizLag, variance, archivedK, brkOf,
  scorecardGlobal (TRK tiles), trkHTML, rmLagHTML; IMD v2 dashboards/inventory-movement-v2/index.html: catOf, csvRows,
  otdBy, catScorecard, lagHTML/LAGCFG, gKpis (OTIF month to date), loadLive.
checks/scorecard.py runs the old pages' own functions in a headless browser and compares.

One deliberate change: the 12/20 IMD v1 refresh cut NSD dates to 10 characters ('Dec 8, 202'). The old page compares
those as text, so every such truck reads late. Here they are read back to ISO (month and day kept, year nearest the
as-of date) and every repair is listed on the truck. The check proves the rest is identical by repairing the same
dates inside the old page and comparing again.
"""
import collections, csv, datetime as dt, io, json, math, os, re

MON = {m: i + 1 for i, m in enumerate(['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'])}
NSCODE = {'B': 'PF', 'D': 'PR', 'E': 'PR', 'F': 'PR', 'G': 'RC', 'H': 'CL'}
BRK_SHORT = {'Total Quality Logistics LLC': 'TQL', 'Rxo Capacity Solutions LLC': 'RXO', 'Molo Solutions LLC': 'Molo',
             'Geneva Transport LLC': 'Geneva Transport', 'Rwb Trucking LLC': 'RWB Trucking', 'Echo Global Logistics Inc': 'Echo'}
FC_RE = re.compile(r"^(real ?cold|coldtrack|summit cold|bolke miller|envision|core x|road ?tex)", re.I)
CM_RE = re.compile(r"^(assemblers|nellson|les aliments|coolabs|tandem|turkey hill|mountaintop|hershey|bridgetown)", re.I)
CATS = [['pr', 'Production runs'], ['fc', 'FG to fulfillment centers'], ['rt', 'FG to retail'], ['po', 'Purchase orders'], ['ot', 'Other']]


def jsblock(html, name):
    for pat in ('const %s = ' % name, 'const %s=' % name):
        i = html.find(pat)
        if i >= 0:
            return json.JSONDecoder().raw_decode(html, i + len(pat))[0]
    return None


def runlog(html):
    i = html.find('const RUNLOG={runs:')
    if i < 0: return {'runs': [], 'notes': {}}
    dec = json.JSONDecoder(); runs, e = dec.raw_decode(html, i + len('const RUNLOG={runs:'))
    j = html.find('notes:', e); notes = dec.raw_decode(html, j + 6)[0] if j >= 0 and j - e < 5 else {}
    return {'runs': runs, 'notes': notes}


def fix_date(v, T, field, fixes):
    """ISO date from an NSD value. 'Dec 8, 202' (cut by the refresh) -> month/day kept, year nearest T; noted in fixes."""
    if not v: return None
    v = str(v)
    if re.match(r'^\d{4}-\d{2}-\d{2}', v): return v[:10]
    m = re.match(r'^(\d{1,2})/(\d{1,2})/(\d{4})', v)
    if m: return '%s-%02d-%02d' % (m.group(3), int(m.group(1)), int(m.group(2)))
    m = re.match(r'^([A-Z][a-z]{2})\s+(\d{1,2}),?\s*(\d{0,4})', v)
    if m and m.group(1) in MON:
        mo, d, y = MON[m.group(1)], int(m.group(2)), m.group(3)
        if len(y) == 4: out = dt.date(int(y), mo, d)
        else:
            c = [dt.date(Y, mo, d) for Y in (T.year - 1, T.year, T.year + 1) if str(Y).startswith(y)]
            out = min(c, key=lambda x: abs((x - T).days))
            fixes.append([field, v, out.isoformat()])
        return out.isoformat()
    fixes.append([field, v, None]); return None


def dn(i): return dt.date.fromisoformat(i[:10]).toordinal()


def js_pairs(txt):
    """{All:'x','TO IF':'y'} -> dict; only simple quoted string values (labels copied from the old pages)"""
    return {k: v for k, v in re.findall(r"'?([A-Za-z][\w ]*)'?\s*:\s*'((?:[^'\\]|\\.)*)'", txt or '')}


def old_labels(html, v2html):
    """labels the old pages print, read from their own code at build time (never retyped): co-man names (CONAME),
    posting-lag nouns per document type (v1 rmLagHTML nounF, v2 LAGCFG noun), and RULES.goal (dropDead for goal runs)"""
    out = {'coname': {}, 'noun': {}, 'goal': None}
    m = re.search(r'const CONAME=\{([^}]*)\}', html)
    if m: out['coname'] = js_pairs(m.group(1))
    m = re.search(r'const nounF=\{([^}]*)\}\[F\]', html)
    if m: out['noun']['rm'] = js_pairs(m.group(1))
    for a, body in re.findall(r"\n\s*(fg|mfg|so):\{t:'[^']*'.*?noun:\{([^}]*)\}", v2html or ''):
        out['noun'][a] = js_pairs(body)
    m = re.search(r"goal:\s*\{date:'([^']*)',\s*drop:'([^']*)'\}", html)
    if m: out['goal'] = m.group(2)
    return out


def owl_loads(snap, OWL):
    """owlRows (v1): one record per Owlery load from the CSV (one row per order) plus Owlery API loads the CSV missed"""
    L = collections.OrderedDict()
    st = lambda v: {'InProgress': 'In Progress', 'Ordered': 'Open'}.get(v, v)
    for r in csv.DictReader(io.StringIO((snap.get('csv') or '').lstrip('\ufeff'))):
        g = lambda n: (r.get(n) or '').strip()
        i = g('Load Number')
        if not i: continue
        x = L.setdefault(i, {'id': i, 'refs': [], 'status': st(g('Load Status')), 'pl': g('Pickup Location'), 'pd': g('Actual Pickup') or g('Scheduled Pickup'),
                             'dl': g('Delivery Location'), 'dd': g('Actual Delivery') or g('Scheduled Delivery'), 'act': False})
        x['refs'].append(g('Order Number'))
        if g('Order Reference Numbers'): x['refs'].append(g('Order Reference Numbers'))
        if g('Actual Delivery'): x['act'] = True
    for o, a in OWL.items():
        if not a.get('load') or a.get('status') == 'Cancelled': continue
        x = L.setdefault(a['load'], {'id': a['load'], 'refs': [], 'act': False})
        if o not in x['refs']: x['refs'].append(o)
        x['status'] = st(a.get('status'))
        pu, dr = a.get('pu') or {}, a.get('dr') or {}
        if a.get('pu'): x['pl'] = pu.get('loc') or x.get('pl'); x['pd'] = pu.get('act') or pu.get('sch') or x.get('pd')
        if a.get('dr'):
            x['dl'] = dr.get('loc') or x.get('dl'); x['dd'] = dr.get('act') or dr.get('sch') or x.get('dd')
            if dr.get('act'): x['act'] = True
    out = []
    for x in L.values():
        if x['act'] and x.get('status') not in ('Cancelled', 'Invoiced'): x['status'] = 'Delivered'
        status = {'Invoiced': 'Delivered', 'Dispatched': 'In Progress', 'Ordered': 'Open'}.get(x.get('status'), x.get('status'))
        if status == 'Cancelled': continue
        refs = ' | '.join(x['refs'])
        out.append({'id': x['id'], 'refs': refs, 'status': status, 'tos': list(dict.fromkeys(re.findall(r'\bTO\d+\b|TH PO #\d{6}(?:-[A-Z]+)?', refs))),
                    'from': loc_name(x.get('pl')), 'to': loc_name(x.get('dl')), 'pu': (x.get('pd') or '')[:10] or None, 'dr': (x.get('dd') or '')[:10] or None})
    return out


def biz_lag(tran, made):
    """bizLag: Chuck's business-day lag (Oracle ISO-week trick, weekends excluded)."""
    t, c = dn(tran), dn(made)
    tw = t - dt.date.fromordinal(t).weekday(); cw = c - dt.date.fromordinal(c).weekday()
    return max(0, (cw - tw) * 5 // 7 + min(c - cw, 5) - min(t - tw, 5))


def jround(x):  # Math.round
    return math.floor(x + 0.5)


def lag_area(R):
    """rmLagHTML / lagHTML: monthly stats per flow (nearest-rank percentiles), months, sites over the last 90 days."""
    asof = R['asof']; now = dt.date.fromisoformat(asof[:10])
    def bd_between(a, b):
        c, t = 0, a
        while t <= b:
            if t.weekday() < 5: c += 1
            t += dt.timedelta(days=1)
        return c
    g = collections.OrderedDict()
    for m, f, l, n in R['hist']:
        for k in ('All', f):
            g.setdefault((m, k), []).append((l, n))
    ST = {}
    for (m, f), h in g.items():
        h = sorted(h, key=lambda x: x[0]); N = sum(n for _, n in h)
        def q(p):
            need = max(1, math.ceil(p * N)); c = 0
            for l, n in h:
                c += n
                if c >= need: return l
            return h[-1][0]
        y, mo = map(int, m.split('-'))
        after = dt.date(y + (mo == 12), mo % 12 + 1, 1)
        ST[m + '|' + f] = {'m': m, 'f': f, 'n': N, 'ot': jround(100 * sum(n for l, n in h if l <= 2) / N), 'sd': jround(100 * sum(n for l, n in h if l == 0) / N),
                           'p20': q(.2), 'med': q(.5), 'p80': q(.8), 'p90': q(.9), 'avg': jround(10 * sum(l * n for l, n in h) / N) / 10,
                           'prov': bd_between(after, now) < 10}
    months = sorted({r[0] for r in R['hist']})
    sites = collections.OrderedDict()
    for s, f, n, ot, sd, av in R['site']:
        x = sites.setdefault(s, {'s': s, 'n': 0, 'ot': 0, 'f': {}}); x['n'] += n; x['ot'] += ot; x['f'][f] = [n, ot]
    return {'asof': asof, 'curM': asof[:7], 'months': months, 'ST': ST, 'sites': list(sites.values())}


def last_full(A, F):
    """the tiles read the last closed month (the month in progress reads near 100%)"""
    us = [m for m in A['months'] if m < A['curM'] and (m + '|' + F) in A['ST']]
    return (A['ST'][us[-1] + '|' + F] if us else None), (A['ST'][us[-2] + '|' + F] if len(us) > 1 else None)


def loc_name(s): return (s or '').split(',')[0].strip()


def cat_of(L, runs, NS):
    """catOf (v2). FG to retail has no feed yet (v2 keeps it empty too)."""
    if not L: return 'ot'
    if L.get('ext') == 'PO': return 'po'
    if L.get('run') in runs or any((NS.get(t) or {}).get('r') in runs for t in L.get('tos', [])): return 'pr'
    fr, to = L.get('from') or '', L.get('to') or ''
    if not L.get('tos') and re.search(r'\bLT\d{4}', L.get('refs') or ''): return 'po'
    if FC_RE.search(to) and not re.search('bolke', to, re.I) and (CM_RE.search(fr) or FC_RE.search(fr)): return 'fc'
    return 'ot'


def csv_rows(snap, runs, NS):
    """csvRows (v2): one row per Owlery order line with category, scheduled and actual delivery."""
    out = []
    for r in csv.DictReader(io.StringIO((snap.get('csv') or '').lstrip('\ufeff'))):
        g = lambda n: (r.get(n) or '').strip()
        o = g('Order Number')
        if not o: continue
        tos = [o] if re.match(r'^TO\d+$', o) else []
        L = {'id': g('Load Number'), 'refs': o + ' ' + g('Order Reference Numbers'), 'tos': tos, 'run': (NS.get(o) or {}).get('r') or '',
             'from': loc_name(g('Pickup Location')), 'to': loc_name(g('Delivery Location')), 'ext': 'PO' if g('Order Type') == 'PO' else None}
        out.append({'o': o, 'load': L['id'], 'from': L['from'], 'to': L['to'], 'cat': cat_of(L, runs, NS), 'sd': g('Scheduled Delivery')[:10],
                    'ad': g('Actual Delivery')[:10], 'st': g('Load Status'), 'tp': g('Trading Partner'), 'type': g('Order Type'), 'run': L['run']})
    return out


def otd_by(rows, c, frm, to):
    R = [x for x in rows if (x['cat'] != 'ot' if c == 'all' else x['cat'] == c) and x['ad'] and x['sd'] and frm <= x['ad'] <= to]
    ok = sum(1 for x in R if x['ad'] <= x['sd'])
    return {'n': len(R), 'ok': ok, 'late': len(R) - ok, 'pct': jround(100 * ok / len(R)) if R else None}


def brk_short(v):
    v = str(v or '').strip()
    return BRK_SHORT.get(v) or re.sub(r',?\s+(LLC|Inc\.?)$', '', v, flags=re.I)


def brk_of(t, OWL, GEN, EXT, NSD, core_wh):
    """brkOf (v1/v2): Owlery API carrier, Geneva email, UNIS Outbound Schedule Report, WISE DN carrier."""
    oa = OWL.get(t) or {}
    if oa.get('carrier'): return brk_short(oa['carrier']), 'Owlery API'
    if t in GEN: return 'Geneva Transport', 'Geneva status email'
    q = (EXT.get('osr') or {}).get(t) or {}
    if q.get('carrier'): return q['carrier'], 'UNIS Outbound Schedule Report'
    w = ((NSD.get(t) or {}).get('wh') or {}).get('unis') or (core_wh.get('unis') if core_wh else None) or {}
    if w.get('carrier'): return w['carrier'], 'WISE DN carrier'
    return None, None


def carrier_key(name):
    n = brk_short(re.sub(r'\.$', '', name.strip()))
    n = re.sub(r'\s+INC$', '', n, flags=re.I)
    return n.title() if n.isupper() else n



def live_summary(OL, NS, RUNS, Ti):
    """allSummary (v2): live loads per shipment category by state (lstate on the v1 load class). Live = loadLive."""
    out = {}
    nss = lambda t: {'B': 'PF', 'D': 'PR', 'E': 'PR', 'F': 'PR', 'G': 'RC', 'H': 'CL'}.get((NS.get(t) or {}).get('s'), (NS.get(t) or {}).get('s'))
    for x in OL:
        if x['id'].startswith('NB-'): continue
        rm = re.search(r'RUN:(.+)$', x['refs'])
        c = cat_of({'tos': x['tos'], 'run': rm.group(1).strip() if rm else '', 'refs': x['refs'], 'from': x['from'], 'to': x['to'], 'ext': None}, RUNS, NS)
        tn = [nss(t) for t in x['tos'] if nss(t)]
        if not (x['status'] != 'Delivered' or any(v not in ('RC', 'CL') for v in tn)): continue  # loadLive
        ns_done, ns_moving = bool(tn) and len(tn) == len(x['tos']) and all(v in ('RC', 'CL') for v in tn), 'PR' in tn
        if x['status'] == 'Delivered': stt = 'delivered'
        elif x['status'] != 'In Progress' and not ns_done and not ns_moving and x['pu'] and x['pu'] < Ti: stt = 'late'
        elif x['dr'] and x['dr'] < Ti: stt = 'late'
        elif x['status'] == 'In Progress': stt = 'transit'
        else: stt = 'planned'
        cc = out.setdefault(c, {'n': 0, 'delivered': 0, 'transit': 0, 'planned': 0, 'nb': 0, 'late': 0, 'ids': []})
        cc['n'] += 1; cc[stt] += 1; cc['ids'].append([x['id'], stt])
    return out

def build(ctx):
    T = ctx['T']; Ti = ctx['date']; html = ctx['html']; B = ctx['B']
    NS, NSD, EXT, BASE, OWL = B['NS'], B['NSD'], B['EXT'], B['BASE'], B['OWLAPI']['loads']
    RUNS = B['RUNS']; RL = runlog(html); GEN = (jsblock(html, 'GENEVA') or {}).get('loads', {})
    SNAP = jsblock(html, 'SNAP') or {}; RMLAG = jsblock(html, 'RMLAG'); TRK = B['TRK']
    plans = set((BASE.get('meta') or {}).get('plans') or [])
    try: v2html = open(os.path.join(ctx['v2'], 'index.html'), encoding='utf8').read()
    except Exception: v2html = ''
    LBL = old_labels(html, v2html)
    fbdays = EXT.get('slaFallbackDays') or 0
    tos_core = ctx['tos']

    def drop_dead(k):  # dropDead: RULES dropDead, else build minus EXT.slaFallbackDays (no browser override at build time)
        m = RUNS.get(k) or {}
        if m.get('dropDead'): return m['dropDead'], 'rules'
        if m.get('goal') and LBL['goal']: return LBL['goal'], 'rules'
        if m.get('build'): return (dt.date.fromisoformat(m['build']) - dt.timedelta(days=fbdays)).isoformat(), 'fallback'
        return None, None

    # Owlery loads by TO (owlRows: CSV rows + Owlery API; a load with an actual delivery reads Delivered)
    rows = csv_rows(SNAP, RUNS, NS)
    load_of = {}
    for r in rows:
        if r['o'].startswith('TO'):
            st = {'Invoiced': 'Delivered', 'InProgress': 'In Progress', 'Dispatched': 'In Progress', 'Ordered': 'Open'}.get(r['st'], r['st'])
            if r['ad'] and st not in ('Cancelled',): st = 'Delivered'
            load_of[r['o']] = {'status': st, 'sd': r['sd'] or None, 'ad': r['ad'] or None, 'load': r['load'], 'from': r['from'], 'to': r['to']}
    for t, a in OWL.items():
        if not a.get('load') or a.get('status') == 'Cancelled': continue
        x = load_of.setdefault(t, {'load': a['load']})
        st = {'Invoiced': 'Delivered', 'InProgress': 'In Progress', 'Dispatched': 'In Progress', 'Ordered': 'Open'}.get(a.get('status'), a.get('status'))
        if (a.get('dr') or {}).get('act'): st = 'Delivered'
        x['status'] = st

    trucks_of = collections.defaultdict(list); repaired = {}
    for t, d in NSD.items():
        k = (NS.get(t) or {}).get('r')
        if not k: continue
        fx = []
        owl = fix_date(d.get('owl'), T, 'owl', fx); dd = fix_date(d.get('dd'), T, 'dd', fx)
        ship = fix_date(d.get('ship'), T, 'ship', fx); drop = fix_date(d.get('drop'), T, 'drop', fx)
        ifs = [[f[0], fix_date(f[1], T, 'IF move', fx), fix_date(f[2], T, 'IF made', fx)] for f in d.get('ifs') or []]
        irs = [[f[0], fix_date(f[1], T, 'IR move', fx), fix_date(f[2], T, 'IR made', fx)] for f in d.get('irs') or []]
        code = NSCODE.get(d.get('s'), d.get('s')); done = code in ('RC', 'CL')
        # dlvDate: Owlery delivered date, else (IF and IR both posted) the latest IR date
        if owl: dlv, src = owl, 'Owlery delivered date'
        elif ifs and irs:
            v = sorted(x for x in [r[1] or r[2] for r in irs] if x); dlv, src = (v[-1] if v else None), 'IR date (IF and IR posted)'
        else: dlv, src = None, None
        L = load_of.get(t) or {}; gv = GEN.get(t) or {}; oa = OWL.get(t) or {}
        oa_done = bool(oa) and (oa.get('status') in ('Delivered', 'Invoiced') or bool((oa.get('dr') or {}).get('act')))
        gv_done = bool(gv) and (gv.get('status') == 'Delivered' or bool((gv.get('dr') or {}).get('act')))
        dropped = L.get('status') == 'Delivered' or (bool(owl) and owl <= Ti) or oa_done or gv_done
        b = (BASE.get('to') or {}).get(t)
        cur = owl or ((gv.get('dr') or {}).get('act') or '')[:10] or L.get('ad') or L.get('sd') or drop or ship  # toState dropD
        lags = [['IF', f[0], f[1], f[2], biz_lag(f[1], f[2])] for f in ifs if f[1] and f[2]]
        lags += [['IR', r[0], r[1] or owl, r[2], biz_lag(r[1] or owl, r[2])] for r in irs if (r[1] or owl) and r[2]]
        car, csrc = brk_of(t, OWL, GEN, EXT, NSD, (tos_core.get(t) or {}).get('wh'))
        # variance des (v1): lines changed against the frozen plan, and closed in NetSuite with no IF or IR
        des = []
        if b:
            bm, cm2 = collections.Counter(), collections.Counter()
            for n, q in b.get('lines') or []: bm[n] += q
            for n, q in d.get('lines') or []: cm2[n] += q
            for n in bm:
                if n not in cm2: des.append(['removed', n])
                elif abs(cm2[n] - bm[n]) > 0.5: des.append(['chg', n, bm[n], cm2[n]])
            for n in cm2:
                if n not in bm: des.append(['added', n, cm2[n]])
        if done and code == 'CL' and not d.get('ifs') and not d.get('irs'): des.append(['closed'])
        # toState (v1): picked = Owlery in progress or delivered, Owlery delivered date passed, a warehouse ship signal
        # (UNIS, Summit, Nulogy) on or after the ship date, Owlery API or Geneva pickup; the manual status is applied in the browser
        wh = d.get('wh') or {}
        whS = bool(((wh.get('unis') or {}).get('shipped') or (wh.get('summit') or {}).get('shipped') or (wh.get('nulogy') or {}).get('out')) and ship and ship <= Ti)
        picked = L.get('status') in ('In Progress', 'Delivered') or (bool(owl) and owl <= Ti) or whS or \
            (bool(oa) and (oa.get('status') == 'InProgress' or oa_done or bool((oa.get('pu') or {}).get('act')))) or (bool(gv) and (gv_done or bool((gv.get('pu') or {}).get('act'))))
        pickD = ((gv.get('pu') or {}).get('act') or '')[:10] or ship
        oq, rq = d.get('oq'), d.get('rq')
        trucks_of[k].append({'to': t, 's': code, 'done': done, 'dropped': dropped, 'dlv': dlv, 'dsrc': src, 'dd': dd,
                             'full': None if oq is None or rq is None else ('ok' if rq >= oq - .5 else 'short'), 'oq': oq, 'rq': rq,
                             'plan': (b.get('drop') or b.get('ship')) if b else None, 'cur': cur, 'ship': ship,
                             'carrier': carrier_key(car) if car else None, 'csrc': csrc, 'lags': lags, 'fix': fx,
                             'sd': L.get('sd'), 'ad': L.get('ad'), 'load': L.get('load'), 'des': des,
                             'picked': picked, 'pickD': pickD, 'hasIF': bool(d.get('ifs')), 'hasIR': bool(d.get('irs'))})
        if fx: repaired[t] = fx

    # runs: SLA, archived (archivedK: run log, or every TO received/closed with no load still moving), deviation
    split = EXT.get('split') or {}
    shared = EXT.get('shared') or {}; REQ = BASE.get('req') or {}
    mat_tos = lambda k: [t for t in NSD if ((k in shared[t]) if t in shared else (NS.get(t) or {}).get('r') == k)]  # matTos

    def others(kj, to, n):  # _others
        return sum(x for o in NSD if o != to and o not in shared and (NS.get(o) or {}).get('r') == kj for m, x in NSD[o]['lines'] if m == n)

    def mat_lines(to, k):  # matLines: EXT.split share, else the EXT.shared allocation in run order, else the TO lines
        if split.get(to): return split[to].get(k) or []
        sh = shared.get(to)
        if not sh: return NSD[to]['lines']
        i, out = sh.index(k), []
        for n, q in NSD[to]['lines']:
            rem = q
            for j in range(i):
                rem -= min(rem, max(0, (REQ.get(sh[j]) or {}).get(n, 0) - others(sh[j], to, n)))
            if i < len(sh) - 1:
                rem = min(rem, max(0, (REQ.get(k) or {}).get(n, 0) - others(k, to, n)))
            if rem > .005: out.append([n, rem])
        return out

    OL = owl_loads(SNAP, OWL)
    noto = collections.defaultdict(list)
    for x in OL:
        rm = re.search(r'RUN:(.+)$', x['refs'])
        if x['tos'] or not rm or rm.group(1).strip() not in RUNS: continue
        if x['status'] == 'Delivered' or (x['status'] != 'In Progress' and x['pu'] and x['pu'] < Ti): continue  # delivered / stale
        noto[rm.group(1).strip()].append(x['id'])

    runs_out = {}
    for k, m in RUNS.items():
        tr = sorted(trucks_of.get(k, []), key=lambda x: x['to']); sla, ssrc = drop_dead(k)
        moving = [x['to'] for x in tr if (load_of.get(x['to']) or {}).get('status') in ('Open', 'In Progress', 'Planned', 'Tendered', 'Booked') and not x['done']]
        rlog = next((x for x in RL['runs'] if x['k'] == k), None)
        finished = bool(tr) and all(x['done'] for x in tr) and not moving
        gone = sorted(t for t, b in (BASE.get('to') or {}).items() if b.get('r') == k and t not in NSD)
        req = (BASE.get('req') or {}).get(k)
        off, total = [], 0
        if req:  # matDev: plan quantities vs posted TO lines (EXT.split share for shared TOs, EXT.extra lines)
            cm = collections.Counter()
            for t in mat_tos(k):
                for n, q in mat_lines(t, k): cm[n] += q
            for x in EXT.get('extra') or []:
                if x.get('run') == k:
                    for n, q in x.get('lines') or []: cm[n] += q
            for n in sorted(set(req) | set(cm)):
                total += 1; dlt = cm.get(n, 0) - req.get(n, 0)
                if abs(dlt) > .5: off.append([n, round(dlt, 3)])
            off.sort(key=lambda z: -abs(z[1]))
        runs_out[k] = {'coman': m.get('coman'), 'build': m.get('build'), 'sla': sla, 'slaSrc': ssrc, 'slaNote': (EXT.get('sla') or {}).get(k),
                       'plan': k in plans, 'archived': bool(rlog) or finished, 'runlog': rlog and {**rlog, 'note': rlog.get('note') or RL['notes'].get(k)},
                       'trucks': tr, 'gone': gone, 'noTO': noto.get(k, []), 'off': off, 'offTotal': total, 'hasReq': bool(req)}
    live = [k for k, r in runs_out.items() if not r['archived'] and r['trucks']]
    order = sorted(RUNS, key=lambda k: (RUNS[k].get('build') or '9999', RUNS[k].get('coman') or '', k))

    # close-out tracker (TRK): IF/IR posted within 2 business days, same day, median, P90, weekly, waiting buckets
    D = TRK.get('D') or []; Bk = TRK.get('B') or []
    doc_to = {}
    try:
        for r in ctx['pull'].load('ns.ifir_docs', Ti):
            mm = re.search(r'#(\S+)$', r.get('from_to') or '')
            if mm: doc_to[r['tranid']] = mm.group(1)
        doc_src = 'ns.ifir_docs ' + Ti
    except Exception as e:
        doc_src = 'not pulled yet (ns.ifir_docs %s)' % Ti
    people = collections.defaultdict(lambda: {'docs': [], 'waiting': []})
    for r in D:
        t = doc_to.get(r[1]); own = (tos_core.get(t) or {}).get('owner') if t else None
        if own: people[own]['docs'].append([r[0], r[1], t, r[2], r[3], r[4]])
    for r in Bk:
        own = (tos_core.get(r[0]) or {}).get('owner')
        if own: people[own]['waiting'].append(r)
    unmatched = sum(1 for r in D if not (doc_to.get(r[1]) and (tos_core.get(doc_to[r[1]]) or {}).get('owner')))

    # posting lag, four areas (v2 Summary > NetSuite execution): raw materials from the refreshed v1 page, the rest from v2 LAGX
    lag = {}
    if RMLAG: lag['rm'] = lag_area(RMLAG)
    try:
        LX = json.load(open(os.path.join(ctx['v2'], 'data', 'LAGX.json')))
        for a in ('fg', 'mfg', 'so'):
            if LX.get(a): lag[a] = lag_area(LX[a])
    except Exception:
        pass

    # on time by category (v2 otdBy / catScorecard): last 90 days, last month, this month, late list, loads
    m0 = Ti[:7] + '-01'; pm_end = (dt.date.fromisoformat(m0) - dt.timedelta(days=1)); pm0 = pm_end.isoformat()[:7] + '-01'
    f90 = (T - dt.timedelta(days=90)).isoformat()
    cats = {}
    for c, lab in CATS:
        a = otd_by(rows, c, f90, Ti)
        late = sorted([x for x in rows if x['cat'] == c and x['ad'] and x['sd'] and f90 <= x['ad'] <= Ti and x['ad'] > x['sd']], key=lambda x: x['ad'], reverse=True)[:25]
        loads = [x for x in rows if x['cat'] == c]
        cats[c] = {'label': lab, 'd90': a, 'pm': otd_by(rows, c, pm0, pm_end.isoformat()), 'mtd': otd_by(rows, c, m0, Ti),
                   'late': [[x['o'], x['load'], x['from'], x['to'], x['sd'], x['ad'], dn(x['ad']) - dn(x['sd'])] for x in late],
                   'loads': [[x['o'], x['load'], x['from'], x['to'], x['sd'], x['ad'], x['st'], x['type'], x['tp']] for x in loads]}
    cats['all'] = {'d90': otd_by(rows, 'all', f90, Ti)}
    for c, v in live_summary(OL, NS, RUNS, Ti).items():
        if c in cats: cats[c]['live'] = v

    # shipment category and Live | Archived for every TO in the app (the filters)
    tocat = {}
    csv_cat = {x['o']: x['cat'] for x in rows if x['o'].startswith('TO')}
    for t, x in tos_core.items():
        if t in csv_cat: tocat[t] = csv_cat[t]; continue
        oa = OWL.get(t) or {}
        L = {'tos': [t], 'run': x.get('run') or '', 'refs': t, 'from': loc_name((oa.get('pu') or {}).get('loc') or x.get('from')),
             'to': loc_name((oa.get('dr') or {}).get('loc') or x.get('to'))}
        tocat[t] = cat_of(L, RUNS, NS)

    # carriers: every TO with a carrier, its run SLA verdict and on time to Owlery's scheduled delivery
    carriers = collections.defaultdict(lambda: {'tos': [], 'srcs': collections.Counter()})
    seen = set()
    for k, r in runs_out.items():
        for x in r['trucks']:
            if x['carrier']:
                carriers[x['carrier']]['tos'].append([x['to'], k]); carriers[x['carrier']]['srcs'][x['csrc']] += 1; seen.add(x['to'])
    tocar = {}
    for t, x in tos_core.items():
        car, src = brk_of(t, OWL, GEN, EXT, NSD, x.get('wh'))
        if not car: continue
        tocar[t] = [carrier_key(car), src]
        if t not in seen:
            L = load_of.get(t) or {}
            carriers[carrier_key(car)]['tos'].append([t, None]); carriers[carrier_key(car)]['srcs'][src] += 1
    otd_to = {t: [L.get('sd'), L.get('ad'), L.get('load'), L.get('status'), L.get('from') or loc_name(((OWL.get(t) or {}).get('pu') or {}).get('loc')), L.get('to') or loc_name(((OWL.get(t) or {}).get('dr') or {}).get('loc'))] for t, L in load_of.items() if t in tos_core}

    # OTIF month to date (gKpis): runs built this month
    mtd_runs = [k for k in order if m0 <= (RUNS[k].get('build') or '') <= Ti]

    trk = {'asof': TRK.get('asof'), 'range': TRK.get('range'), 'D': D, 'B': Bk}
    data = {'asof': {'ns': Ti, 'snap': SNAP.get('today'), 'owlapi': B['OWLAPI'].get('asof'), 'trk': TRK.get('asofISO') or TRK.get('asof'),
                     'geneva': (jsblock(html, 'GENEVA') or {}).get('asof'), 'docs': doc_src},
            'order': order, 'live': [k for k in order if k in live], 'mtdRuns': mtd_runs, 'runs': runs_out, 'repaired': repaired,
            'trk': trk, 'people': {p: v for p, v in people.items()}, 'unmatchedDocs': unmatched, 'lag': lag,
            'cats': cats, 'tocat': tocat, 'catNames': CATS, 'carriers': {k: {'tos': v['tos'], 'srcs': dict(v['srcs'])} for k, v in carriers.items()},
            'tocar': tocar, 'otdTo': otd_to, 'coname': LBL['coname'], 'noun': LBL['noun']}

    # queue: late trucks on live runs that NetSuite has not received are already in the core queue (past ship date);
    # here only what the scorecard alone knows: a truck delivered after its SLA on a run still being built, and an owner
    # whose IF/IR are mostly late.
    Q = []
    for k in live:
        r = runs_out[k]
        if not r['sla']: continue
        for x in r['trucks']:
            dd = x['dd'] or r['sla']
            if not x['dlv'] and not x['dropped'] and not x['done'] and dn(Ti) > dn(dd) and (r['build'] or '') >= Ti and x['s'] in ('PF', 'PR'):
                Q.append({'sev': 66, 'kind': 'to', 'obj': x['to'], 'group': 'runs', 'title': f"{x['to']}: past the {k.split(' ')[0]} SLA ({dd[5:]}), not delivered",
                          'why': f"{r['coman']} builds {r['build']}; SLA {dd}" + (f"; carrier {x['carrier']}" if x['carrier'] else ''),
                          'act': 'Confirm the delivery date with the carrier and tell the co-man'})
    src = {'Posting lag (RM)': RMLAG.get('asof') if RMLAG else None}
    if 'fg' in lag: src['Posting lag (FG/mfg/retail, v2)'] = lag['fg']['asof']
    return {'data': data, 'queue': Q, 'sources': src}
