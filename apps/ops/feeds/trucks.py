"""PRE Ops module `trucks`: every truck of the IMD v1 Trucks tab and every load of the IMD v2 "Truck issues" list, as data
on the TO object, run, overview and the work queue (apps/ops/MODULES.md).

The logic is the old pages' verified code, ported function by function (names kept, each with its JS original named):
  IMD v1 (out/imd-v1/index.html): owlRows/buildModel, toState, truckRows, rowStateSrc, srcKindOf, upgradeSt, bookFix,
  owlStatus, unisDN, unisLine, mailOf, brkOf, xRow, destsOfItem/fromOfItem/routeOf, and the Trucks tab card (lvl, why).
  IMD v2 (dashboards/inventory-movement-v2/index.html): issuesOf (Trucks = only problem loads), catOf, nsOwed.
Data blocks are read from the refreshed IMD v1 page by script (never retyped). Two inputs in the 12/20 refresh are in a
format the old page cannot read (NSD ship/drop/owl cut to 10 characters, "Dec 21, 20"; Owlery API times as
"Dec 21, 2026, 09:00 CST"); they are normalized here (norm_*), and checks/trucks.py runs the old page itself on the same
normalized inputs to prove the numbers match. Manual status overrides are shared state (OPS.store) applied in the browser.
"""
import datetime as dt, json, re

MON = {m: i + 1 for i, m in enumerate(['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'])}


# ---------- reading the old page's blocks by script ----------
def js_literal(txt):
    """JS object/array literal (unquoted keys, single-quoted strings) -> Python, by a small tokenizer (no eval)."""
    out, i, n = [], 0, len(txt)
    while i < n:
        c = txt[i]
        if c in '"\'':
            j, buf = i + 1, []
            while txt[j] != c:
                if txt[j] == '\\': buf.append(txt[j:j + 2]); j += 2; continue
                buf.append(txt[j]); j += 1
            s = ''.join(buf)
            out.append(json.dumps(json.loads('"' + s.replace('"', '\\"').replace("\\'", "'") + '"') if c == "'" else json.loads('"' + s + '"')))
            i = j + 1
        elif re.match(r'[A-Za-z_$]', c):
            m = re.match(r'[A-Za-z_$][\w$]*', txt[i:]); w = m.group(0); k = i + len(w)
            while k < n and txt[k] in ' \t\n': k += 1
            out.append(json.dumps(w) if k < n and txt[k] == ':' else {'true': 'true', 'false': 'false', 'null': 'null'}.get(w, json.dumps(w)))
            i += len(w)
        else:
            out.append(c); i += 1
    s = re.sub(r',\s*([}\]])', r'\1', ''.join(out))
    return json.loads(s)


def block(html, name, js=False):
    for pre in ('const %s = ' % name, 'const %s=' % name):
        i = html.find(pre)
        if i >= 0: break
    else:
        return None
    i += len(pre)
    if not js:
        return json.JSONDecoder().raw_decode(html, i)[0]
    depth, j, q = 0, i, None
    while True:  # find the end of the literal, skipping strings
        c = html[j]
        if q:
            if c == '\\': j += 1
            elif c == q: q = None
        elif c in '"\'': q = c
        elif c in '{[': depth += 1
        elif c in '}]':
            depth -= 1
            if depth == 0: break
        j += 1
    return js_literal(html[i:j + 1])


def rules(html):
    """RULES.wh (regexes) and RULES.runs (every field), read from the page text."""
    i = html.find('const RULES = '); e = html.find('\n};', i); t = html[i:e]
    wh = [{'id': m[0], 'label': m[1], 're': re.compile(m[2], re.I)} for m in
          re.findall(r"\{id:'([^']+)',\s*label:'([^']+)',\s*re:/(.+?)/i", t)]
    k = t.find('runs:'); r = t[k:t.find('\n  }', k)]
    runs = {m[0]: js_literal(m[1]) for m in re.findall(r"'([^']+)'\s*:\s*(\{[^}]*\})", r)}
    goal = js_literal(re.search(r'goal:\s*(\{[^}]*\})', t).group(1))
    return {'wh': wh, 'runs': runs, 'goal': goal}


# ---------- dates ----------
def d10(v):
    return str(v)[:10] if v else None


def norm_trunc(v, T):
    """'2026-12-21' as is; 'Dec 21, 20' / 'Dec 9, 202' (cut to 10 characters by the 12/20 refresh) -> the year within one
    year of the as-of date that starts with the digits left (nearest wins). None when it cannot be read."""
    if not v: return None
    v = str(v)
    if re.match(r'\d{4}-\d{2}-\d{2}', v): return v[:10]
    m = re.match(r'([A-Z][a-z]{2})\s+(\d{1,2}),?\s*(\d{0,4})', v)
    if not m or m.group(1) not in MON: return None
    best = None
    for y in (T.year - 1, T.year, T.year + 1):
        if not str(y).startswith(m.group(3)): continue
        try: d = dt.date(y, MON[m.group(1)], int(m.group(2)))
        except ValueError: continue
        if best is None or abs((d - T).days) < abs((best - T).days): best = d
    return best.isoformat() if best else None


def norm_owl(v):
    """Owlery API 'Dec 21, 2026, 09:00 CST' -> '2026-12-21T09:00' (local time as written); 'Dec 21, 2026 CST' -> '2026-12-21'."""
    if not v: return v
    if re.match(r'\d{4}-\d{2}-\d{2}', v): return v
    m = re.match(r'([A-Z][a-z]{2})\s+(\d{1,2}),\s*(\d{4})(?:,\s*(\d{1,2}):(\d{2}))?', v)
    if not m or m.group(1) not in MON: return None
    s = '%s-%02d-%02d' % (m.group(3), MON[m.group(1)], int(m.group(2)))
    return s + ('T%02d:%s' % (int(m.group(4)), m.group(5)) if m.group(4) else '')


def normalize(ctx):
    """The inputs both this port and the old page (in the parity check) read: NSD with readable dates, Owlery API in ISO."""
    T = ctx['T']; B = ctx['B']; tos = ctx['tos']
    NSD = json.loads(json.dumps(B['NSD']))
    for t, d in NSD.items():
        c = tos.get(t, {})
        d['ship'] = c.get('ship') or norm_trunc(d.get('ship'), T)
        d['drop'] = c.get('drop') or norm_trunc(d.get('drop'), T)
        d['owl'] = norm_trunc(d.get('owl'), T)
    OA = json.loads(json.dumps(B['OWLAPI']))
    for t, l in OA['loads'].items():
        for s in ('pu', 'dr'):
            for k in ('sch', 'act'):
                if (l.get(s) or {}).get(k): l[s][k] = norm_owl(l[s][k])
    EXTRA = json.loads(json.dumps(B['EXT'].get('extra', [])))
    for x in EXTRA:
        x['pu'] = norm_trunc(x.get('pu'), T); x['dr'] = norm_trunc(x.get('dr'), T)
        x['drT'] = x['drT'] if re.match(r'^\d{1,2}:\d{2}$', str(x.get('drT') or '')) else None
    return {'NSD': NSD, 'OWLAPI': OA, 'extra': EXTRA}


def dn(i): return dt.date.fromisoformat(i[:10]).toordinal()


def add(i, n): return dt.date.fromordinal(dn(i) + n).isoformat()


def bdCount(a, b):
    n, x, y = 0, dt.date.fromisoformat(a[:10]), dt.date.fromisoformat(b[:10])
    while x < y:
        x += dt.timedelta(days=1)
        if x.weekday() < 5: n += 1
    return n


def fmt(i): return '%d/%d' % (int(i[5:7]), int(i[8:10])) if i else '—'


# ---------- IMD v1 model (buildModel / owlRows), JS original in out/imd-v1/index.html ----------
def iso_mdy(s):
    m = re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})', s or '')
    return '%s-%02d-%02d' % (m.group(3), int(m.group(1)), int(m.group(2))) if m else None


def tmOf(s):
    m = re.search(r',\s*(\d{1,2}):(\d{2})', s or '')
    return m.group(1).zfill(2) + ':' + m.group(2) if m and not (m.group(1) == '00' and m.group(2) == '00') else None


def locName(s): return (s or '').split(',')[0].strip()


def parseCSV(t):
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


class Model:
    def __init__(self, ctx, N):
        h = ctx['html']; B = ctx['B']
        self.T = ctx['date']; self.R = rules(h); self.NS = B['NS']; self.NSD = N['NSD']; self.OWLAPI = N['OWLAPI']; self.EXT = B['EXT']
        self.EXTRA = N['extra']
        self.SNAP = block(h, 'SNAP') or {}; self.PLANNED = block(h, 'PLANNED', js=True) or []
        self.GENEVA = block(h, 'GENEVA') or {'loads': {}}; self.MAILEV = block(h, 'MAILEV') or {'to': {}}
        self.TNOTE = block(h, 'TNOTE') or {'to': {}}; self.LOAD_VOID = block(h, 'LOAD_VOID') or {}
        self.TRUCK_FROM = block(h, 'TRUCK_FROM', js=True) or {}; self.BRK_SHORT = block(h, 'BRK_SHORT', js=True) or {}
        self.RUNLOG = block(h, 'RUNLOG', js=True) or {'runs': []}; self.CONAME = block(h, 'CONAME', js=True) or {}
        self.build()

    # RULES helpers
    def whOf(self, name):
        n = locName(name)
        for w in self.R['wh']:
            if w['re'].search(n): return w['id']
        return None

    def run(self, k): return self.R['runs'].get(k) or {}
    def buildOf(self, k): return self.run(k).get('build')

    def dropDead(self, k):
        m = self.run(k)
        if m.get('dropDead'): return m['dropDead']
        if m.get('goal'): return self.R['goal']['drop']
        b = self.buildOf(k)
        return add(b, -self.EXT.get('slaFallbackDays', 2)) if b else None

    @staticmethod
    def isProd(k): return bool(re.match(r'^LT\d|^ONT 11|^Tandem|^REUP', k))

    def isExitRun(self, k): return self.run(k).get('kind') == 'clearout' or bool(re.search(r'\bexit\b|clear.?out', str(k or ''), re.I))

    def owlRows(self, rows):
        H0 = rows[0] if rows else []
        if 'Load Number' not in H0: return rows
        ix = H0.index
        H = ['Load', 'Reference #s', 'Status', 'Exception', 'Mode', 'Equipment', 'Brokers', 'Tags', 'Items', 'Pickup Location #1', 'Pickup Date #1', 'Dropoff Location #1', 'Dropoff Date #1']

        def f(s):
            m = re.match(r'^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}):(\d{2}))?', s or '')
            return ('%d/%d/%s' % (int(m.group(2)), int(m.group(3)), m.group(1)) + (', %s:%s' % (m.group(4), m.group(5)) if m.group(4) else '')) if m else ''
        st = lambda s: {'InProgress': 'In Progress', 'Ordered': 'Open'}.get(s, s)
        L = {}
        for r in rows[1:]:
            g = lambda n: (r[ix(n)] if ix(n) < len(r) else '').strip()
            i = g('Load Number')
            if not i: continue
            x = L.setdefault(i, {'id': i, 'refs': [], 'status': st(g('Load Status')), 'pl': g('Pickup Location'), 'pd': g('Actual Pickup') or g('Scheduled Pickup'),
                                 'dl': g('Delivery Location'), 'dd': g('Actual Delivery') or g('Scheduled Delivery'), 'broker': g('Trading Partner')})
            x['refs'].append(g('Order Number'))
            if g('Order Reference Numbers'): x['refs'].append(g('Order Reference Numbers'))
            if g('Actual Delivery'): x['act'] = 1
        for o, a in self.OWLAPI.get('loads', {}).items():
            if not a.get('load') or a.get('status') == 'Cancelled': continue
            x = L.setdefault(a['load'], {'id': a['load'], 'refs': [], 'broker': ''})
            if o not in x['refs']: x['refs'].append(o)
            x['status'] = st(a['status']); x['broker'] = a.get('carrier') or x.get('broker')
            if a.get('pu'): x['pl'] = a['pu'].get('loc') or x.get('pl'); x['pd'] = a['pu'].get('act') or a['pu'].get('sch') or x.get('pd')
            if a.get('dr'):
                x['dl'] = a['dr'].get('loc') or x.get('dl'); x['dd'] = a['dr'].get('act') or a['dr'].get('sch') or x.get('dd')
                if a['dr'].get('act'): x['act'] = 1
        for x in L.values():
            if x.get('act') and x.get('status') not in ('Cancelled', 'Invoiced'): x['status'] = 'Delivered'
        return [H] + [[x['id'], ' | '.join(x['refs']), x.get('status') or '', 'No', 'FTL', '', x.get('broker') or '', '', '', x.get('pl') or '', f(x.get('pd')), x.get('dl') or '', f(x.get('dd'))] for x in L.values()]

    def build(self):
        T, NS = self.T, self.NS
        rows = self.owlRows(parseCSV((self.SNAP.get('csv') or '').lstrip('\ufeff')))
        H = rows[0] if rows else []
        if H:
            ri = H.index('Reference #s'); refTxt = ' | '.join((r[ri] if ri < len(r) else '') for r in rows[1:])
            for p in self.PLANNED:
                ns = NS.get(p['id'])
                if ns and ns.get('s') in ('RC', 'CL'): continue
                if re.search(r'\b' + re.escape(p['id']) + r'\b', refTxt): continue
                r = [''] * len(H)
                def put(n, v):
                    if n in H: r[H.index(n)] = v
                put('Load', 'NB-' + p['id']); put('Reference #s', p['ref'] + (' RUN:' + p['run'] if p.get('run') else '')); put('Exception', 'No'); put('Status', 'Open')
                put('Tags', 'NOT BOOKED;' + p['tag']); put('Mode', 'FTL'); put('Pickup Date #1', p['pu']); put('Pickup Location #1', p['from']); put('Dropoff Date #1', p['dr'])
                put('Dropoff Location #1', p['to']); put('Items', 'Product, %s pallets, %s lb' % (p.get('plt'), '{:,}'.format(p['lb']).rstrip('0').rstrip('.') if isinstance(p['lb'], float) else '{:,}'.format(p['lb'])) if p.get('plt') or p.get('lb') else '')
                rows.append(r)
        loads = []
        for r in rows[1:]:
            g = lambda n: (r[H.index(n)] if n in H and H.index(n) < len(r) else '').strip()
            if not g('Load') or g('Status') == 'Cancelled': continue
            L = {'id': g('Load'), 'refs': g('Reference #s'), 'status': {'Invoiced': 'Delivered', 'Dispatched': 'In Progress', 'Ordered': 'Open'}.get(g('Status'), g('Status')),
                 'broker': g('Brokers'), 'tags': g('Tags'), 'items': g('Items'), 'pu': [], 'dr': []}
            for k in ('1', '2'):
                if g('Pickup Location #' + k) or g('Pickup Date #' + k): L['pu'].append({'d': iso_mdy(g('Pickup Date #' + k)), 't': tmOf(g('Pickup Date #' + k)), 'loc': locName(g('Pickup Location #' + k))})
                if g('Dropoff Location #' + k) or g('Dropoff Date #' + k): L['dr'].append({'d': iso_mdy(g('Dropoff Date #' + k)), 't': tmOf(g('Dropoff Date #' + k)), 'loc': locName(g('Dropoff Location #' + k))})
            L['pal'] = sum(int(m[0].replace(',', '')) for m in re.findall(r'(\d[\d,]*)\s+pallets?,\s+([\d,]+)\s+lb', L['items'], re.I))
            L['tos'] = list(dict.fromkeys(re.findall(r'\bTO\d+\b|TH PO #\d{6}(?:-[A-Z]+)?', L['refs'])))
            L['ns'] = [NS[t] for t in L['tos'] if t in NS]
            L['nsDone'] = bool(L['ns']) and len(L['ns']) == len(L['tos']) and all(x.get('s') in ('RC', 'CL') for x in L['ns'])
            L['nsMoving'] = any(x.get('s') == 'PR' for x in L['ns'])
            lt = list(dict.fromkeys(['LT' + m for m in re.findall(r'\bLT(\d{4})\b', L['refs'])] + ['LT' + m for m in re.findall(r'TL-LT-(\d{4})', L['refs'])]))
            rm = re.search(r'RUN:(.+)$', L['refs']); L['nb'] = 'NOT BOOKED' in L['tags']
            run = rm.group(1).strip() if rm else None
            if not run: run = next((x['r'] for x in L['ns'] if x.get('r') and x['r'] in self.R['runs']), None)
            if not run and lt: run = lt[0]
            if not run: run = next((x['r'] for x in L['ns'] if x.get('r')), None)
            if not run: run = 'Unlinked TO' if L['tos'] else ('Customer orders' if re.search(r'\bSO\d+', L['refs']) else 'Unlinked')
            L['run'] = run; L['p0'] = L['pu'][0] if L['pu'] else {}; L['dN'] = L['dr'][-1] if L['dr'] else {}
            p0d = L['p0'].get('d')
            L['cls'] = ('delivered' if L['status'] == 'Delivered' else 'nsdone' if L['nsDone'] else 'transit' if L['status'] == 'In Progress'
                        else 'lag' if L['nsMoving'] else 'stale' if p0d and p0d < T else 'planned')
            loads.append(L)
        runs = {}
        for L in loads:
            if L['cls'] == 'delivered': continue
            runs.setdefault(L['run'], {'key': L['run'], 'prod': self.isProd(L['run']), 'loads': []})['loads'].append(L)
        for R in runs.values():
            meta = self.run(R['key']); R['flow'] = meta.get('flow') or 'in'; R['build'] = self.buildOf(R['key'])
            co = meta.get('coman')
            if not co:
                c = {}
                for L in R['loads']:
                    for q in L['dr']:
                        w = self.whOf(q['loc'])
                        if w: c[w] = c.get(w, 0) + 1
                co = sorted(c.items(), key=lambda x: -x[1])[0][0] if c else None
            R['coman'] = co; R['active'] = [L for L in R['loads'] if L['cls'] in ('planned', 'transit', 'lag')]
        for L in loads:
            L['runObj'] = runs.get(L['run']); L['slack'] = None; L['landing'] = None; L['issue'] = []
            R = L['runObj']
            if not R: continue
            dest = self.whOf(L['dN'].get('loc'))
            if L['cls'] in ('planned', 'transit', 'lag'):
                if not L['dr'] or not L['dN'].get('d'): L['issue'].append('No drop date')
                if not L['pu'] or not L['p0'].get('d'): L['issue'].append('No pickup date')
                if L['cls'] == 'planned':
                    for q in L['dr']:
                        if q['d'] and q['d'] < T: L['issue'].append('Drop date before today')
                else:
                    for q in L['dr']:
                        if q['d'] and self.whOf(q['loc']) and q['d'] < T: L['overdue'] = True
                if L['dN'].get('d'): L['landing'] = T if L['dN']['d'] < T else L['dN']['d']
                if R['prod'] and R['build'] and R['flow'] != 'out' and dest and dest == R['coman'] and L['landing']:
                    L['slack'] = dn(R['build']) - dn(L['landing'])
        self.loads, self.runs = loads, runs
        self.LM = {}
        for L in loads:
            for t in L['tos']: self.LM[t] = L

    # ---------- run scope (regKeys / scopeKeys in global mode) ----------
    def tosOf(self, keys): return [t for t in self.NSD if (self.NS.get(t) or {}).get('r') in keys]

    def archived(self, k):
        if any(x.get('k') == k for x in self.RUNLOG.get('runs', [])): return True
        t = self.tosOf([k])
        if not t: return False
        return not (self.runs.get(k) and self.runs[k]['active']) and all(nsCode((self.NSD.get(x) or {}).get('s')) in ('RC', 'CL') for x in t)

    def runKeys(self):
        allk = sorted(self.R['runs'], key=lambda k: (self.buildOf(k) or '9999-12-31', self.run(k).get('coman') or '', k))
        reg = [k for k in allk if not self.archived(k)]
        return reg, [k for k in reg if (self.runs.get(k) and self.runs[k]['active']) or self.tosOf([k])]


def nsCode(s): return {'B': 'PF', 'D': 'PR', 'E': 'PR', 'F': 'PR', 'G': 'RC', 'H': 'CL'}.get(s, s)


def bizLag(tran, made):
    """Business-day lag (IMD v1 bizLag, Chuck's ISO-week formula, weekends excluded)."""
    t, c = dt.date.fromisoformat(str(tran)[:10]), dt.date.fromisoformat(str(made)[:10])
    tw, cw = t.toordinal() - t.weekday(), c.toordinal() - c.weekday()
    return max(0, (cw - tw) * 5 / 7 + min(c.toordinal() - cw, 5) - min(t.toordinal() - tw, 5))


def asExpected(d):
    """IMD v1 asExpected(s) -> [class, text]: shipped and received against ordered, from the NetSuite quantities."""
    if d.get('oq') is None or d.get('fq') is None: return ['na', 'Needs shipped and received quantities from the NetSuite refresh']
    if not d.get('ifs'): return ['na', 'No IF posted yet, so the shipped quantity cannot be compared']
    oq, fq, rq = d['oq'], d['fq'], d.get('rq')
    sh = abs(fq - oq) < .5; rc = None if rq is None else abs(rq - (fq or 0)) < .5
    if sh and rc: return ['good', 'Shipped and received as expected']
    if sh and rc is None: return ['idle', 'Shipped as expected, not received']
    return ['watch', ('' if sh else 'Shipped ' + ('short' if fq < oq else 'over')) + ('. ' if not sh and rc is False else '') + (('Received ' + ('short' if rq < fq else 'over')) if rc is False else '')]


MK = {'Delivered': 'delivered', 'In transit': 'transit', 'Overdue': 'transit', 'Stale pickup': 'planned', 'Not booked': 'planned', 'Planned': 'planned'}
MLAB = {'planned': 'Planned', 'transit': 'In transit', 'delivered': 'Delivered'}
MCLS = {'planned': 'idle', 'transit': 'sky', 'delivered': 'good'}


class Trucks:
    """The IMD v1 Trucks tab (trucksTab) for every live run, with no manual overrides (they are applied in the browser)."""

    def __init__(self, M):
        self.M = M

    def toState(self, to):
        M = self.M; d = M.NSD[to]; L = M.LM.get(to); T = M.T; code = nsCode(d.get('s')); done = code in ('RC', 'CL')
        owlPast = bool(d.get('owl')) and dn(d['owl']) <= dn(T)
        w = d.get('wh') or {}
        whS = bool(((w.get('unis') or {}).get('shipped') or (w.get('summit') or {}).get('shipped') or (w.get('nulogy') or {}).get('out')) and d.get('ship') and dn(d['ship']) <= dn(T))
        oa = M.OWLAPI['loads'].get(to); oaDone = bool(oa) and (oa.get('status') in ('Delivered', 'Invoiced') or bool(oa['dr'].get('act')))
        gv = M.GENEVA['loads'].get(to); gvDone = bool(gv) and (gv.get('status') == 'Delivered' or bool((gv.get('dr') or {}).get('act')))
        picked = bool(L and L['status'] in ('In Progress', 'Delivered')) or owlPast or whS or bool(oa and (oa.get('status') == 'InProgress' or oaDone or oa['pu'].get('act'))) or bool(gv and (gvDone or (gv.get('pu') or {}).get('act')))
        dropped = bool(L and L['status'] == 'Delivered') or owlPast or oaDone or gvDone
        pickD = ((gv or {}).get('pu') or {}).get('act', '')[:10] or d.get('ship')
        dropD = d.get('owl') or ((gv or {}).get('dr') or {}).get('act', '')[:10] or (L and L['dN'].get('d')) or d.get('drop') or d.get('ship')
        ifs, irs = d.get('ifs') or [], d.get('irs') or []
        needIF = not done and picked and not ifs; needIR = not done and dropped and not irs
        wIF = max(0, dn(T) - dn(pickD)) if needIF and pickD else 0
        wIR = max(0, dn(T) - dn(dropD)) if needIR and dropD else 0
        return {'to': to, 'd': d, 'L': L, 'code': code, 'done': done, 'picked': picked, 'dropped': dropped, 'srcPicked': picked, 'srcDropped': dropped,
                'needIF': needIF, 'needIR': needIR, 'wIF': wIF, 'wIR': wIR, 'pickD': pickD, 'dropD': dropD}

    def rows(self, keys):
        M = self.M; rides = M.EXT.get('rides') or {}; out = []
        for k in keys:
            R = M.runs.get(k)
            for L in (R['loads'] if R else []) + [L for L in M.loads if L['run'] == k and L['cls'] == 'delivered']:
                if L['id'] in M.LOAD_VOID: continue
                to = next((t for t in L['tos'] if t in M.NSD), None)
                out.append({'k': k, 'L': L, 'to': to, 's': self.toState(to) if to else None, 'id': ' + '.join(L['tos']) if L['tos'] else L['id'], 'fw': []})
            for to in M.tosOf([k]):
                if to in M.LM or to in rides: continue
                fw = [x for x in rides if rides[x] == to]
                out.append({'k': k, 'L': None, 'to': to, 's': self.toState(to), 'id': ' + '.join([to] + fw), 'fw': fw})
        return out

    def rowStateSrc(self, r):
        L, s = r['L'], r['s']; g = self.M.GENEVA['loads'].get(r['to'])
        if g and not (L and L['cls'] in ('nsdone', 'delivered')):
            if g.get('status') == 'Delivered' or (g.get('dr') or {}).get('act'): return ['Delivered', 'good']
            if (g.get('pu') or {}).get('act'): return ['In transit', 'sky']
        if L:
            return (['Not booked', 'watch'] if L['nb'] else ['Delivered', 'good'] if L['cls'] in ('nsdone', 'delivered') else ['Overdue', 'bad'] if L.get('overdue')
                    else ['Stale pickup', 'watch'] if L['cls'] == 'stale' else ['In transit', 'sky'] if L['cls'] in ('transit', 'lag') else ['Planned', 'idle'])
        return ['Delivered', 'good'] if s['done'] or s['dropped'] else ['In transit', 'sky'] if s['picked'] else ['Planned', 'idle']

    def srcKind(self, r):
        if r['L']: return MK.get(self.rowStateSrc(r)[0], 'planned')
        s = r['s']; return 'delivered' if s['done'] or s['srcDropped'] else 'transit' if s['srcPicked'] else 'planned'

    def isUnisOrigin(self, r):
        L = r['L']
        if L and L['pu'] and re.match(r'^UNIS', L['pu'][0].get('loc') or '', re.I): return True
        return bool(r['to'] and (self.M.EXT.get('to') or {}).get(r['to'], {}).get('origin') == 'UNIS')

    def mailOf(self, tos):
        for t in tos:
            m = self.M.MAILEV['to'].get(t)
            if m: return m
        return None

    def owlStatus(self, to):
        M = self.M; oa = M.OWLAPI['loads'].get(to)
        if oa and oa.get('status') == 'Open': return ['Booked · ' + re.sub(r' (LLC|Inc\.?)$', '', oa.get('carrier') or 'carrier TBD'), 'idle']
        oo = M.EXT.get('owlOrd')
        if oo is None: return None
        o = oo.get(to)
        if not o: return ['Not in Owlery', 'watch']
        g = [x for x in o.get('groups', []) if x != 'Other']
        for k, lab, c in [['Completed', 'Owlery: Completed (delivered)', 'good'], ['In Progress', 'Owlery: In progress', 'sky'], ['Tendered', 'Owlery: Tendered, waiting for a carrier', 'idle'],
                          ['Planned', 'Owlery: Planned (load booked)', 'idle'], ['Quoted', 'Owlery: Quoted, not tendered', 'watch']]:
            if k in g: return [lab, c]
        if 'Other' in o.get('groups', []): return ['Owlery: load cancelled, no active load', 'bad']
        return ['Owlery: Unplanned (no quote or load)', 'watch']

    def unisDN(self, r):
        M = self.M; tos = [t for t in [r['to']] + r['fw'] if t]; E = M.EXT.get('to') or {}
        for x in tos:
            y = ((M.NSD.get(x) or {}).get('wh') or {}).get('unis')
            if y and y.get('status'):
                e = E.get(x) or {}
                return {'dn': y.get('dn') or e.get('dn'), 'status': str(e.get('dnStatus') or y['status']), 'shipped': y.get('shipped'), 'to': x}
        ux = next((x for x in tos if (E.get(x) or {}).get('origin') == 'UNIS'), None)
        if not ux: return {'status': '', 'to': r['to'], 'dn': None, 'shipped': None} if self.isUnisOrigin(r) else None
        e = E[ux]; return {'dn': e.get('dn'), 'status': str(e.get('dnStatus') or ''), 'to': ux, 'shipped': None}

    def unisLine(self, r, cur):
        """-> [css class '', 'watch' or 'bad', text, dn] or None"""
        u = self.unisDN(r)
        if not u: return None
        T = self.M.T; moved = bool(re.match(r'^(Delivered|In transit)', cur or ''))
        st = re.sub(r'\s+', '_', u['status'].upper()); ship = (self.M.NSD.get(u['to']) or {}).get('ship')
        bd = (bdCount(T, ship) if ship >= T else -bdCount(ship, T)) if ship else None
        o = lambda c, t: [c, t, u.get('dn')]
        low = lambda x: x.lower().replace('_', ' ')
        if re.search(r'COMMIT.?FAIL', st): return o('bad', 'Commit failed')
        if moved and 'SHIP' not in st and not u.get('shipped'): return o('', ((low(st) if st else 'status unknown') if u.get('dn') else 'no DN') + ', WISE not updated')
        if st == 'SHORT_SHIPPED': return o('watch', 'Short shipped' + (' ' + fmt(u['shipped']) if u.get('shipped') else ''))
        if st == 'SHIPPED' or u.get('shipped'): return o('', 'shipped' + (' ' + fmt(u['shipped']) if u.get('shipped') else ''))
        if re.search(r'PICKED|LOAD|PACK|STAG', st): return o('', low(st))
        if not u.get('dn') and not st: return o('watch', 'No DN yet, ships ' + fmt(ship)) if bd is not None and bd <= 3 else o('', 'no DN yet')
        if st == 'IMPORTED': return o('watch', 'Still Imported, not committed') if bd is not None and bd <= 2 else o('', 'imported')
        if re.search(r'PLANNED|COMMITTED|PICKING|OPEN', st):
            if bd is not None and bd < 0: return o('watch', 'Not shipped, was due ' + fmt(ship))
            if bd == 0 and st != 'PICKING': return o('watch', 'Still ' + st[0] + st[1:].lower() + ' on ship day, not picked')
            return o('', st.lower())
        return o('', low(st))

    def upgradeSt(self, r, s):
        if s[1] == 'good': return s
        NSD = self.M.NSD; tos = [t for t in [r['to']] + r['fw'] if t]; m = self.mailOf(tos)
        wh = lambda t: (NSD.get(t) or {}).get('wh') or {}
        if any((wh(t).get('nulogy') or {}).get('in') for t in tos) or (m and m['kind'] == 'delivered'): return ['Delivered', 'good']
        if any((wh(t).get('unis') or {}).get('shipped') or (wh(t).get('summit') or {}).get('shipped') or (wh(t).get('nulogy') or {}).get('out') for t in tos) or (m and m['kind'] == 'enroute'):
            return ['In transit', 'sky']
        return s

    def bookFix(self, r, st):
        if not re.match(r'^(Not booked|No Owlery load found)', st[0]): return st
        tos = [t for t in [r['to']] + r['fw'] if t]; m = self.mailOf(tos); u = self.unisDN(r); us = (u or {}).get('status', '').upper()
        if m or re.search(r'PICK|LOAD|PACK|STAG', us): return ['Booked', 'idle']
        ship = (self.M.NSD.get(r['to']) or {}).get('ship') if r['to'] else None; T = self.M.T
        bd = (bdCount(T, ship) if ship >= T else -1) if ship else None
        return ['No load found', 'watch'] if bd is not None and bd <= 3 else ['No load data', 'idle']

    def brkOf(self, tos, L):
        M = self.M; short = lambda v: M.BRK_SHORT.get(str(v or '').strip()) or re.sub(r',?\s+(LLC|Inc\.?)$', '', str(v or '').strip(), flags=re.I)
        tos = [t for t in tos if t]
        for t in tos:
            oa = M.OWLAPI['loads'].get(t)
            if oa and oa.get('carrier'): return {'b': short(oa['carrier']), 'src': 'Owlery API ' + str(M.OWLAPI.get('asof') or '')}
        if L and L.get('broker'): return {'b': short(L['broker']), 'src': 'Owlery load ' + L['id']}
        for t in tos:
            if t in M.GENEVA['loads']: return {'b': 'Geneva Transport', 'src': 'Geneva status email'}
        for t in tos:
            q = (M.EXT.get('osr') or {}).get(t)
            if q and q.get('carrier'): return {'b': q['carrier'] + ' (UNIS report)', 'src': 'UNIS Outbound Schedule Report; no Owlery load'}
        for t in tos:
            w = ((M.NSD.get(t) or {}).get('wh') or {}).get('unis') or {}
            if w.get('carrier'): return {'b': w['carrier'] + ' (WISE)', 'src': 'WISE DN carrier; no Owlery load'}
        return None

    @staticmethod
    def ft(v):
        v = str(v) if v else ''
        return (fmt(v[:10]) + (' ' + v[11:16] if len(v) > 10 else '')) if v else ''

    def keyDates(self, r, tos, L):
        """IMD v1 keyDate(i, stat) parts: kdD for a delivered card (Owlery API / Geneva drop actual, else delivOf: the earliest
        arrival signal), kdP when in transit (pickup actual), kdS when planned (Owlery pickup scheduled, else NetSuite ship).
        Also where and when it picks up and drops (for the site closure flags)."""
        M = self.M; t = r['to']; oa = M.OWLAPI['loads'].get(t) if t else None; g = M.GENEVA['loads'].get(t) if t else None
        sig = []
        for x in tos:
            a = M.OWLAPI['loads'].get(x); gg = M.GENEVA['loads'].get(x); d = M.NSD.get(x)
            if a and (a.get('dr') or {}).get('act'): sig.append(a['dr']['act'])
            if gg and (gg.get('dr') or {}).get('act'): sig.append(gg['dr']['act'])
            m = M.MAILEV['to'].get(x)
            if m and m.get('kind') == 'delivered': sig.append(m['d'] + 'T' + (m.get('t') or '00:00'))
            if d:
                n = (d.get('wh') or {}).get('nulogy') or {}
                if n.get('in'): sig.append(n['in'])
                if d.get('ad'): sig.append(d['ad'])
                for y in d.get('irs') or []: sig.append(y[1] or y[2])
        if L and L['status'] == 'Delivered' and L['dN'].get('d'): sig.append(L['dN']['d'])
        dl = sorted(str(v)[:10] for v in sig if v)
        kdD = self.ft((oa and (oa.get('dr') or {}).get('act')) or (g and (g.get('dr') or {}).get('act')) or (dl[0] if dl else None))
        kdP = self.ft((oa and (oa.get('pu') or {}).get('act')) or (g and (g.get('pu') or {}).get('act')))
        kdS = self.ft((oa and (oa.get('pu') or {}).get('sch')) or (t and (M.NSD.get(t) or {}).get('ship')))
        frm, dests = self.route(r)
        puD = ((oa and ((oa.get('pu') or {}).get('act') or (oa.get('pu') or {}).get('sch'))) or (L and L['p0'].get('d')) or (t and (M.NSD.get(t) or {}).get('ship')) or None)
        return {'kdD': kdD, 'kdP': kdP, 'kdS': kdS, 'puLoc': (L and L['p0'].get('loc')) or ((oa or {}).get('pu') or {}).get('loc') or frm,
                'puD': str(puD)[:10] if puD else None, 'drLoc': (L and L['dN'].get('loc')) or ((oa or {}).get('dr') or {}).get('loc') or (self.destName(dests[-1]) if dests else None)}

    def nsRows(self, allk):
        """IMD v1 nsSection inputs (trackAll over every run's TOs: toState without the manual status, asExpected) and
        lagStats (same-day IF / IR logging) per run. The browser applies the manual status (toState) and draws the table."""
        M = self.M; rows, lag = [], {}
        for k in allk:
            c = lag.setdefault(k, {'IF': [0, 0], 'IR': [0, 0]})
            for to in M.tosOf([k]):
                s = self.toState(to); d = s['d']
                rows.append({'to': to, 'run': k, 'done': s['done'], 'pk': s['srcPicked'], 'dp': s['srcDropped'], 'pickD': s['pickD'], 'dropD': s['dropD'],
                             'IF': (d.get('ifs') or [[None, None]])[0][:2], 'IR': (d.get('irs') or [[None, None]])[0][:2], 'ax': asExpected(d)})
                for f in d.get('ifs') or []:
                    if f[1] and f[2]: c['IF'][0] += 1; c['IF'][1] += bizLag(f[1], f[2]) == 0
                for y in d.get('irs') or []:
                    mv = y[1] or d.get('owl')
                    if mv and y[2]: c['IR'][0] += 1; c['IR'][1] += bizLag(mv, y[2]) == 0
        return rows, lag

    # where it goes (destsOfItem / fromOfItem / routeOf), for display
    def destKey(self, txt):
        n = locName(str(txt or '')).strip()
        if not n: return None
        w = self.M.whOf(n)
        if w: return w
        for rx, k in [(r'^summit', 'SUMMIT'), (r'turkey hill', 'TH'), (r'idaho milk', 'IDM'), (r'hershey', 'HERSHEY'), (r'^asmb$', 'ASMB')]:
            if re.search(rx, n, re.I): return k
        return n

    def destName(self, k):
        if k in self.M.CONAME: return self.M.CONAME[k]
        w = next((w for w in self.M.R['wh'] if w['id'] == k), None)
        return (w['label'] if w else k) or 'Unknown'

    def route(self, r):
        M = self.M; L = r['L']; E = M.EXT.get('to') or {}; co = self.M.run(r['k']).get('coman')
        o = []
        if L:
            o = [self.destKey(q['loc']) for q in L['dr'] if self.destKey(q['loc'])]
        if not o:
            o = [(L and self.destKey(L['dN'].get('loc'))) or co or 'ASMB'] + [M.run((M.NS.get(x) or {}).get('r')).get('coman') for x in r['fw'] if M.run((M.NS.get(x) or {}).get('r')).get('coman')]
        dests = list(dict.fromkeys([x for x in o if x]))
        frm = None
        if L and L['pu']:
            a = [self.destName(self.destKey(q['loc'])) for q in L['pu'] if self.destKey(q['loc'])]
            frm = ' + '.join(dict.fromkeys(a)) if a else None
        if not frm:
            e = E.get(r['to']) or {}
            k = (e.get('origin') and self.destKey(e['origin'])) or self.destKey(M.TRUCK_FROM.get(r['to']))
            if k:
                f = [self.destName(self.destKey((E.get(x) or {}).get('origin') or M.TRUCK_FROM.get(x))) for x in r['fw'] if (E.get(x) or {}).get('origin') or M.TRUCK_FROM.get(x)]
                frm = ' + '.join(dict.fromkeys([self.destName(k)] + f))
        return frm, dests

    def items(self):
        M = self.M; T = M.T; reg, keys = M.runKeys(); sh = M.EXT.get('shared') or {}
        allk = list(dict.fromkeys(keys + reg + list(M.R['runs'])))   # old run mode (S.mode 'run') shows any run, a finished one too
        rows = self.rows(allk)
        out = []
        for r in rows:
            live = r['k'] in keys or bool(r['k'] in reg and r['to'] and any(x in keys for x in sh.get(r['to'], [])))   # old global trucksTab scope
            s, L = r['s'], r['L']; uni = self.isUnisOrigin(r); q = (M.EXT.get('osr') or {}).get(r['to']) if r['to'] else None
            now = L['dN'].get('d') if L else (s['dropD'] if s and not s['d'].get('nd') else None)
            d = q['appt'] if uni and q and q.get('appt') else (now or ((M.NSD.get(r['to']) or {}).get('drop') if r['to'] else None))
            d = d[:10] if d else 'none'
            src = self.rowStateSrc(r) if (L or s) else ['Planned', 'idle']
            st = (['Picked at UNIS (no NetSuite IF yet)', 'sky'] if q and q.get('status') == 'PICKED' and src[0] == 'Planned'
                  else (self.owlStatus(r['to']) or ['No Owlery load found', 'watch']) if not L and src[0] == 'Planned' else src)
            st = self.bookFix(r, self.upgradeSt(r, st))
            exit_ = M.isExitRun(r['k']); b = None if exit_ else M.buildOf(r['k']); sl = None if exit_ else M.dropDead(r['k'])
            og = (M.EXT.get('orig') or {}).get(r['to']) if r['to'] else None
            tos = [t for t in [r['to']] + r['fw'] if t]
            frm, dests = self.route(r)
            mev = self.mailOf(tos)
            nt = M.TNOTE['to'].get(r['to']) if r['to'] else None
            u = self.unisDN(r)
            ship = (M.NSD.get(u['to']) or {}).get('ship') if u else None
            stNote = None
            if not L and src[0] == 'Planned' and st[0] not in ('Planned',) and not M.OWLAPI['loads'].get(r['to']):
                stNote = 'Owlery order list as of %s; the Owlery API pull of %s has no load for this TO' % (M.EXT.get('owlAsof'), M.OWLAPI.get('asof'))
            item = {'kind': 'r', 'id': re.sub(r'^NB-', '', str(r['id'])), 'to': r['to'], 'tos': list(dict.fromkeys(((L or {}).get('tos') or []) + tos)), 'fw': r['fw'], 'k': r['k'], 'runs': sh.get(r['to']) or [r['k']], 'stNote': stNote,
                    'load': L and {'id': L['id'], 'status': L['status'], 'cls': L['cls'], 'nb': L['nb'], 'from': L['p0'].get('loc'), 'to': L['dN'].get('loc'),
                                   'pu': L['p0'].get('d'), 'dr': L['dN'].get('d'), 'overdue': bool(L.get('overdue')), 'slack': L['slack']},
                    'd': d, 'src': src, 'srcKind': self.srcKind(r) if (L or s) else 'planned', 'stSrc': st, 'done': bool(s and s['done']),
                    'b': b, 'sl': sl, 'og': og, 'exit': exit_, 'from': frm, 'dests': dests,
                    'u': u and {'dn': u.get('dn'), 'status': u['status'], 'shipped': u.get('shipped'), 'ship': ship,
                                'bd': (bdCount(T, ship) if ship >= T else -bdCount(ship, T)) if ship else None},
                    'mail': mev, 'note': nt, 'brk': self.brkOf(tos, L),
                    'ns': s and {'needIF': s['needIF'], 'needIR': s['needIR'], 'wIF': s['wIF'], 'wIR': s['wIR'], 'pickD': s['pickD'], 'dropD': s['dropD'],
                                 'IF': (s['d'].get('ifs') or [[None, None]])[0][:2], 'IR': (s['d'].get('irs') or [[None, None]])[0][:2]},
                    'pal': sum(((M.EXT.get('to') or {}).get(t) or {}).get('pal') or 0 for t in tos) or None,
                    'lb': sum(((M.EXT.get('to') or {}).get(t) or {}).get('lb') or 0 for t in tos) or None, 'live': live}
            if item['ns']: item['ns'].update({'pk': s['srcPicked'], 'dp': s['srcDropped']})
            item.update(self.keyDates(r, tos, L))
            item.update(classify(item, None))
            out.append(item)
        for x in [x for x in M.EXTRA if x.get('run') in allk]:
            exit_ = M.isExitRun(x['run']); b = None if exit_ else M.buildOf(x['run']); sl = None if exit_ else M.dropDead(x['run'])
            st = x.get('fixed') or ['Planned', 'idle']
            if not x.get('fixed'):
                if b and x.get('dr') and x['dr'] > b: st = ['Late vs build', 'bad', 'lands %s, after the %s build' % (fmt(x['dr']), fmt(b))]
                elif sl and x.get('dr') and x['dr'] > sl: st = ['Past SLA', 'watch', 'lands %s, after the %s SLA' % (fmt(x['dr']), fmt(sl))]
            item = {'kind': 'x', 'id': x['id'], 'to': x['id'], 'tos': [x['id']], 'fw': [], 'k': x['run'], 'runs': [x['run']], 'd': x.get('dr') or 'none', 'stSrc': st[:2],
                    'xwhy': st[2] if len(st) > 2 else None, 'srcKind': MK.get(st[0], 'planned'), 'route': x.get('route'), 'qty': x.get('qty'), 'pu': x.get('pu'), 'drT': x.get('drT'),
                    'lines': x.get('lines'), 'nsTxt': x.get('ns'), 'brk': self.brkOf([x['id']], None), 'b': b, 'sl': sl, 'exit': exit_, 'live': x['run'] in keys,
                    'kdD': self.ft(max([v for v in [(((M.OWLAPI['loads'].get(x['id']) or {}).get('dr') or {}).get('act')), (((M.GENEVA['loads'].get(x['id']) or {}).get('dr') or {}).get('act'))] if v] or [None])),
                    'puLoc': (str(x.get('route') or '').split('→')[0]).strip() or None, 'puD': x.get('pu'), 'drLoc': (str(x.get('route') or '').split('→')[-1]).strip() or None}
            item.update(classify(item, None))
            out.append(item)
        return keys, out


def classify(i, man):
    """The Trucks tab card: status, border level (bad act today, watch, ok delivered, idle on track) and the Action line.
    Same function as classify() in mods/trucks.js (that one applies a manual status; checks/trucks.py keeps them equal)."""
    if i['kind'] == 'x':
        st = i['stSrc']; mx = man if man and man != i['srcKind'] else None
        lvl = 'ok' if (mx == 'delivered' if mx else st[1] == 'good') else 'bad' if st[1] == 'bad' else 'watch' if st[1] == 'watch' else 'idle'
        return {'st': [MLAB[mx], MCLS[mx]] if mx else st, 'lvl': lvl, 'why': i.get('xwhy'), 'man': mx}
    mo = man if man and not i['done'] and man != i['srcKind'] else None
    st = ([MLAB[mo], MCLS[mo]] if i.get('load') else None) if mo else None
    if mo and not st:  # no Owlery load: the manual status moves the NetSuite-side state (toState), label follows it
        st = {'delivered': ['Delivered', 'good'], 'transit': ['In transit', 'sky'], 'planned': ['Planned', 'idle']}[mo]
    st = st or i['stSrc']
    d = i['d']; after = bool(i['b'] and d != 'none' and d > i['b']); pastsl = bool(not after and i['sl'] and d != 'none' and d > i['sl'])
    dly = bool(i.get('og') and d != 'none' and d > i['og']); dlyF = dly and not i['exit']
    nt = i.get('note'); hd = bool(nt and nt.get('k') == 'ok')
    ul = unis_line(i.get('u'), st[0])
    if ul and hd and ul[0] == 'watch': ul = ['', ul[1], ul[2]]
    uR = bool(ul and ul[0] == 'bad'); uO = bool(ul and ul[0] == 'watch')
    mev = i.get('mail')
    lvl = ('watch' if mev and mev.get('kind') == 'conflict' else 'ok' if st[1] == 'good' else 'bad' if (after or uR or st[1] == 'bad')
           else 'watch' if (pastsl or dlyF or uO or st[1] == 'watch') else 'idle')
    deliv = st[1] == 'good'; shortU = bool(ul and ul[1].startswith('Short shipped'))
    why = (None if nt else 'Ask UNIS to recommit the DN' if uR else 'Move the drop or the build date' if after and not deliv
           else 'Confirm delivery with the receiver' if mev and mev.get('kind') == 'conflict' else 'Confirm the load is booked in Owlery' if st[0] == 'No load found'
           else 'Confirm what was short and whether it was replaced' if shortU else 'Nudge UNIS to pick the DN' if uO and not deliv
           else 'Confirm the pickup and ETA with the carrier' if re.match(r'^(Stale pickup|Overdue)', st[0])
           else ('Pull the pickup in, or confirm the later date still works for the run' if st[0].startswith('Planned') else 'Get an ETA from the carrier') if (pastsl or dlyF) and not deliv else None)
    return {'st': st, 'lvl': lvl, 'why': why, 'after': after, 'pastsl': pastsl, 'dly': dly, 'ul': ul, 'man': mo}


def unis_line(u, cur):
    """unisLine on the precomputed DN facts (same as unis() in mods/trucks.js)."""
    if not u: return None
    moved = bool(re.match(r'^(Delivered|In transit)', cur or '')); st = re.sub(r'\s+', '_', (u.get('status') or '').upper()); bd = u.get('bd'); ship = u.get('ship')
    low = lambda x: x.lower().replace('_', ' ')
    if re.search(r'COMMIT.?FAIL', st): return ['bad', 'Commit failed', u.get('dn')]
    if moved and 'SHIP' not in st and not u.get('shipped'): return ['', ((low(st) if st else 'status unknown') if u.get('dn') else 'no DN') + ', WISE not updated', u.get('dn')]
    if st == 'SHORT_SHIPPED': return ['watch', 'Short shipped' + (' ' + fmt(u['shipped']) if u.get('shipped') else ''), u.get('dn')]
    if st == 'SHIPPED' or u.get('shipped'): return ['', 'shipped' + (' ' + fmt(u['shipped']) if u.get('shipped') else ''), u.get('dn')]
    if re.search(r'PICKED|LOAD|PACK|STAG', st): return ['', low(st), u.get('dn')]
    if not u.get('dn') and not st: return ['watch', 'No DN yet, ships ' + fmt(ship), None] if bd is not None and bd <= 3 else ['', 'no DN yet', None]
    if st == 'IMPORTED': return ['watch', 'Still Imported, not committed', u.get('dn')] if bd is not None and bd <= 2 else ['', 'imported', u.get('dn')]
    if re.search(r'PLANNED|COMMITTED|PICKING|OPEN', st):
        if bd is not None and bd < 0: return ['watch', 'Not shipped, was due ' + fmt(ship), u.get('dn')]
        if bd == 0 and st != 'PICKING': return ['watch', 'Still ' + st[0] + st[1:].lower() + ' on ship day, not picked', u.get('dn')]
        return ['', st.lower(), u.get('dn')]
    return ['', low(st), u.get('dn')]


# ---------- IMD v2 issuesOf (Trucks = only problem loads), JS original in dashboards/inventory-movement-v2/index.html ----------
FC_RE = re.compile(r'^(real ?cold|coldtrack|summit cold|bolke miller|envision|core x|road ?tex)', re.I)
CM_RE = re.compile(r'^(assemblers|nellson|les aliments|coolabs|tandem|turkey hill|mountaintop|hershey|bridgetown)', re.I)
CATS = {'pr': 'Production runs', 'fc': 'FG to fulfillment centers', 'rt': 'FG to retail', 'po': 'Purchase orders', 'ot': 'Other'}


def toStat(M, t): return {'PF': 'B', 'PR': 'F', 'RC': 'G', 'CL': 'H'}.get((M.NS.get(t) or {}).get('s'))


def tDone(M, t): return toStat(M, t) in ('G', 'H')


def catOf(M, L):
    if M.R['runs'].get(L['run']) or any((M.NS.get(t) or {}).get('r') in M.R['runs'] for t in L['tos']): return 'pr'
    fr, to = str(L['p0'].get('loc') or ''), str(L['dN'].get('loc') or '')
    if not L['tos'] and re.search(r'\bLT\d{4}', L['refs']): return 'po'
    if FC_RE.search(to) and not re.search('bolke', to, re.I) and (CM_RE.search(fr) or FC_RE.search(fr)): return 'fc'
    return 'ot'


def nsOwed(M, L):
    t = [x for x in L['tos'] if toStat(M, x) and not tDone(M, x)]
    if not t: return None
    pf = any(toStat(M, x) == 'B' for x in t)
    if L['status'] == 'Delivered': return 'IF and IR to post' if pf else 'IR to post'
    return 'IF to post' if L['status'] == 'In Progress' and pf else None


def issuesOf(M):
    T = M.T; out = []
    catOf_ = lambda L: catOf(M, L); nsOwed_ = lambda L: nsOwed(M, L)
    for L in M.loads:
        if L['id'].startswith('NB-'): continue
        c = catOf_(L); p0d, dNd = L['p0'].get('d'), L['dN'].get('d')
        add_ = lambda k, t, a: out.append({'L': L, 'c': c, 'k': k, 't': t, 'a': a})
        if L['status'] != 'Delivered':
            dd = M.dropDead(L['run']) if c == 'pr' else None
            if L['runObj'] and L['slack'] is not None and L['slack'] < 0: add_('build', 'Lands after build', 'Move up the delivery or confirm with the co-man')
            elif c == 'pr' and L['landing'] and dd and L['landing'] > dd: add_('sla', 'Lands after the co-man SLA', 'Pull the delivery in or tell the co-man')
            elif L.get('overdue') or (dNd and dNd < T and L['status'] == 'In Progress'): add_('late', 'Past delivery date', 'Confirm delivery or chase the carrier')
            elif L['cls'] == 'stale' and p0d and p0d < add(T, -7): add_('owl', 'Owlery not updated: pickup over a week ago', 'Close or update the load in Owlery')
            elif L['cls'] == 'stale': add_('stale', 'Pickup passed, not picked up', 'Chase the carrier or rebook')
            if L['nb'] and p0d and p0d <= add(T, 3): add_('nb', 'Not booked, pickup within 3 days', 'Book it in Owlery')
            if L['issue']: add_('data', ', '.join(L['issue']), 'Add the missing date in Owlery')
        ow = nsOwed_(L)
        if ow and L['status'] == 'Delivered' and dNd and bdCount(dNd, T) > 2: add_('ns', ow + ' over 2 business days', 'Post it in NetSuite')
    o = {'build': 0, 'sla': 0.5, 'late': 1, 'stale': 2, 'nb': 3, 'ns': 4, 'owl': 5, 'data': 6}
    out.sort(key=lambda x: (o[x['k']], str(x['L']['dN'].get('d') or '')))
    return out


# ---------- IMD v2 Global trucks (GTRK: trkRows, trkStatus, docState for IF/IR, lstate, poNo), JS original in the v2 page ----------
def lstate(L, T):
    if L['status'] == 'Delivered': return 'delivered'
    if L['nb']: return 'nb'
    if L['cls'] == 'stale' or L.get('overdue') or (L['dN'].get('d') and L['dN']['d'] < T): return 'late'
    if L['cls'] == 'transit' or L['status'] == 'In Progress': return 'transit'
    return 'planned'


def openTrucks(M, TR, iss, CT):
    """v2 trkRows on the 12/20 model: every Owlery load still open in NetSuite (postedAll false), with its category, tracker
    status, PO / run, lane, broker, pickup and delivery (Owlery API first), on time, IF / IR state and the issue notes.
    Paperwork columns (BOL, packing list, receipt) are the Super Highway's and live on the TO."""
    T = M.T; by = {}
    for x in iss: by.setdefault(id(x['L']), []).append(x['t'])
    sp = lambda v: [str(v)[:10], str(v)[11:16] if len(str(v)) > 10 else ''] if v else ['', '']
    out = []
    for L in M.loads:
        if L['id'].startswith('NB-'): continue
        tos = [t for t in L['tos'] if t]
        posted = L['status'] == 'Delivered' and (not tos or all(tDone(M, t) or not toStat(M, t) for t in tos))
        if posted: continue
        c = catOf(M, L); t0 = tos[0] if tos else None; oa = M.OWLAPI['loads'].get(t0) if t0 else None; e = (M.EXT.get('to') or {}).get(t0) or {}
        po = (re.match(r'^LT\d{4}', str(L['run'] or '')) or re.search(r'\bLT\d{4}(?:-\d+)?\b', L['refs'] or '') or re.search(r'PO #\s*\d+', L['refs'] or ''))
        po = po.group(0) if po else ''
        pn = re.search(r'\bLT\d{4}(?:-\d+)?', L['refs'] or ''); b = TR.brkOf(tos if tos else [pn.group(0) if pn else L['id']], L)   # v2 poNo
        pd, pt = sp((oa['pu'].get('act') or oa['pu'].get('sch')) if oa else None) if oa else [L['p0'].get('d') or '', L['p0'].get('t') or '']
        dd, dt_ = sp((oa['dr'].get('act') or oa['dr'].get('sch')) if oa else None) if oa else [L['dN'].get('d') or '', L['dN'].get('t') or '']
        sch = str(oa['dr'].get('sch') or '')[:10] if oa else ''; act = str(oa['dr'].get('act') or '')[:10] if oa else (L['dN'].get('d') or '' if L['status'] == 'Delivered' else '')
        ref = sch or L['dN'].get('d')
        ot = ('On time' if act <= sch else 'Late %dd' % (dn(act) - dn(sch))) if act and sch else ('Late' if not act and ref and ref < T else '')
        # IF / IR numbers: today's NetSuite docs on the core TO record (every TO), else the run NSD block (v2 read NSX, as of 12/9)
        docs = lambda t, ty: [d_['id'] for d_ in (CT.get(t) or {}).get('docs') or [] if d_.get('type') == ty] or [f[0] for f in ((M.NSD.get(t) or {}).get(ty.lower() + 's') or [])]
        fs = [x for t in tos for x in docs(t, 'IF')]; rs = [x for t in tos for x in docs(t, 'IR')]
        picked = L['status'] in ('Delivered', 'In Progress') or bool(fs); deliv = L['status'] == 'Delivered'
        ds = {}
        for sl in ('if', 'ir'):
            na = not tos; d_ = (pd if picked else None) if sl == 'if' else (dd if deliv else None)
            done = None
            if not na and sl == 'if' and fs: done = {'t': ' '.join(fs)}
            if not na and sl == 'ir' and rs: done = {'t': ' '.join(rs), 'part': not all(tDone(M, x) or not toStat(M, x) for x in tos)}
            late = bdCount(d_, T) if (not done and not na and d_ and d_ <= T) else None
            ds[sl] = {'done': done['t'] if done else None, 'due': d_ or None, 'late': late,
                      'st': ('part' if done.get('part') else 'ok') if done else 'na' if na else 'nyd' if not d_ else 'reach' if late > 1 else 'due'}
        ow = nsOwed(M, L)
        nsx = (ow + ((' · %dd' % bdCount(L['dN']['d'] if 'IR' in ow else L['p0']['d'], T)) if ((L['dN'].get('d') if 'IR' in ow else L['p0'].get('d')) or '9') <= T else '')) if ow else ''
        st = ('Closed' if posted else 'Delivered') if L['status'] == 'Delivered' else 'Departed' if L['status'] == 'In Progress' else 'Quoted' if L['nb'] else ('Booked' if b else 'Coordinated')
        pal = e.get('pal') or L.get('pal') or ''
        out.append({'load': L['id'], 'tos': tos, 'c': c, 'st': st, 'ls': lstate(L, T), 'po': po, 'from': L['p0'].get('loc') or '', 'to': L['dN'].get('loc') or '',
                    'brk': b, 'pd': pd, 'pt': pt, 'dd': dd, 'dt': dt_, 'ot': ot, 'pal': pal, 'cs': e.get('cs') or '', 'fs': fs, 'rs': rs, 'ds': ds, 'nsx': nsx,
                    'iss': [x for x in by.get(id(L), []) if 'to post over' not in x], 'status': L['status'], 'run': L['run'] if L['run'] in M.R['runs'] else None,
                    'dn0': L['dN'].get('d'), 'pd0': L['p0'].get('d')})
    grp = lambda r: 0 if r['status'] == 'Delivered' else (2 if (r['dd'] or '') < add(T, -7) else 1)
    CS = {'pr': 'Production runs', 'fc': 'FG to FCs', 'rt': 'FG to retail', 'po': 'POs', 'ot': 'Other'}
    out.sort(key=lambda r: (grp(r), r['dd'] or '9', CS[r['c']]))
    return out


def regex_list(v2html, name):
    """[pattern, name] pairs of a v2 `const NAME=[[/re/i,'Name'],...]` list, copied by script (patterns used with the i flag)."""
    m = re.search(r'\nconst ' + name + r'=\[(.*?)\];\n', v2html, re.S)
    return [[p, n] for p, n in re.findall(r"\[/(.+?)/i,'([^']+)'\]", m.group(1))] if m else []


ISSUE_SEV = {'build': 80, 'sla': 72, 'late': 68, 'stale': 62, 'nb': 66, 'ns': 56, 'owl': 48, 'data': 46}


def build(ctx):
    T = ctx['date']; B = ctx['B']; tos = ctx['tos']
    N = normalize(ctx); M = Model(ctx, N); TR = Trucks(M)
    keys, items = TR.items()
    iss = issuesOf(M)
    nsrows, lag = TR.nsRows(list(dict.fromkeys(keys + list(M.R['runs']))))
    import os
    v2dir = ctx.get('v2') or ''
    v2html = open(os.path.join(v2dir, 'index.html'), encoding='utf8').read() if v2dir and os.path.exists(os.path.join(v2dir, 'index.html')) else ''
    try: CAL = json.load(open(os.path.join(v2dir, 'data', 'CAL.json'), encoding='utf8'))
    except Exception: CAL = None
    cal = CAL and {'asof': CAL.get('asof'), 'src': CAL.get('src'), 'site_re': regex_list(v2html, 'CALSITE'),
                   'days': [{k: x.get(k) for k in ('site', 'holiday', 'date', 'status', 'hours', 'notes')} for x in CAL.get('days', [])
                            if x.get('status') != 'Normal' and add(T, -14) <= x.get('date', '') <= add(T, 90)]}
    opn = openTrucks(M, TR, iss, tos)
    issues = [{'load': x['L']['id'], 'tos': x['L']['tos'], 'c': x['c'], 'k': x['k'], 't': x['t'], 'a': x['a'], 'run': x['L']['run'], 'status': x['L']['status'],
               'from': x['L']['p0'].get('loc'), 'to': x['L']['dN'].get('loc'), 'pu': x['L']['p0'].get('d'), 'dr': x['L']['dN'].get('d'),
               'brk': TR.brkOf(x['L']['tos'], x['L'])} for x in iss]
    # every TO: the truck it rides on, who rides with it, split, shared runs, dock timing, mail events
    rides = B['EXT'].get('rides') or {}; split = B['EXT'].get('split') or {}; shared = B['EXT'].get('shared') or {}
    dock = {}
    for r in B['DOCK']['rows']:
        dock.setdefault(r['id'], []).append({k: r.get(k) for k in ('dir', 'd', 'wh', 'pal', 'frm', 'to', 'st', 'src')})
    loads_by_to = {}
    for L in M.loads:
        for t in L['tos']:
            loads_by_to[t] = {'id': L['id'], 'status': L['status'], 'broker': L['broker'], 'tos': L['tos'], 'refs': L['refs'],
                              'pu': [dict(p) for p in L['pu']], 'dr': [dict(p) for p in L['dr']], 'cls': L['cls']}
    gv = M.GENEVA['loads']
    per = {}
    for t in set(tos) | set(rides) | set(split) | set(shared) | set(M.MAILEV['to']) | set(gv):
        if t not in tos: continue
        e = {}
        if t in rides: e['on'] = rides[t]
        w = [x for x in rides if rides[x] == t]
        if w: e['with'] = w
        if t in split: e['split'] = split[t]
        if t in shared: e['shared'] = shared[t]
        if t in M.MAILEV['to']: e['mail'] = M.MAILEV['to'][t]
        if t in gv: e['geneva'] = gv[t]
        if e: per[t] = e
    for t in tos:
        x = per.setdefault(t, {})
        if t in dock: x['dock'] = dock[t]
        if t in loads_by_to: x['load'] = loads_by_to[t]
        br = TR.brkOf([t], M.LM.get(t))
        if br: x['brk'] = br
        if not x: del per[t]
    # queue: problem trucks are drawn in the browser (they depend on manual statuses); v2 issues for loads with no truck card
    dname = {k: TR.destName(k).split(' (')[0] for i in items for k in i.get('dests') or []}
    live = [i for i in items if i.get('live')]
    data = {'asof': T, 'keys': keys, 'items': items, 'issues': issues, 'to': per, 'cats': CATS, 'dname': dname,
            'nsrows': nsrows, 'lag': lag, 'cal': cal, 'open': opn, 'canon': regex_list(v2html, 'CANON'),
            'builds': {k: M.buildOf(k) for k in M.R['runs']}, 'coman': {k: M.run(k).get('coman') for k in M.R['runs']}, 'exit': [k for k in M.R['runs'] if M.isExitRun(k)],
            'tnote': M.TNOTE, 'void': M.LOAD_VOID, 'blocked': [b for b in B['EXT'].get('blocked', []) if b.get('run') in keys],
            'short': [m for m in B['EXT'].get('mat', []) if (m.get('avail') or 0) < (m.get('need') or 0)], 'srcINV': B['EXT'].get('srcINV'),
            'src': {'Owlery API': M.OWLAPI.get('asof'), 'Owlery 6am CSV': next((f.get('asof') for f in B['EXT'].get('feeds', []) if 'Owlery 6am' in f.get('n', '')), None),
                    'Owlery email threads': M.MAILEV.get('asof'), 'Geneva emails': M.GENEVA.get('asof'), 'UNIS schedule report': '2026-12-02' if B['EXT'].get('osr') else None,
                    'Owlery orders (owlOrd)': B['EXT'].get('owlAsof'), 'EXT (DN, origin, rides, split)': B['EXT'].get('asof'), 'Handled notes': M.TNOTE.get('asof')},
            'counts': {'cards': len(live), 'all_runs_cards': len(items), 'bad': sum(i['lvl'] == 'bad' for i in live), 'watch': sum(i['lvl'] == 'watch' for i in live),
                       'ok': sum(i['lvl'] == 'ok' for i in live), 'idle': sum(i['lvl'] == 'idle' for i in live), 'open_trucks': len(opn),
                       'issues': len(issues), 'issues_by_k': {k: sum(1 for x in issues if x['k'] == k) for k in ISSUE_SEV}}}
    return {'data': data, 'queue': [], 'sources': {'Owlery emails': (M.MAILEV.get('asof') or '')[:10] or None, 'Site closures': (CAL or {}).get('asof')}}
