"""PRE Ops module `warehouses` (apps/ops/MODULES.md): the warehouse object.

Builds data/warehouses.json:
  - dock: the IMD v1 dock-plan model for the build date, computed by the IMD v1 code itself. The v1 functions
    (buildModel, owlRows, parseCSV, plannedRow, brkOf ... ) and data blocks (RULES, NS, DOCK, OWLAPI, SNAP, PLANNED, EXT,
    NSD, GENEVA) are cut out of the refreshed IMD v1 page by name and run in node, so the loads, events, slack and
    priorities are the verified v1 numbers, not a re-typed copy. Caps and the heavy-day rule are applied in the
    browser (the capacity calculator is per viewer); RULES.capDir / minHeavy / relMult are Derek's shared defaults.
  - fc: the UNIS logistics forecast (window.UNISFC block of the IMD v1 page, identical to IMD v2 data/UNISFC.json),
    shown with its own as-of (Dec 7), never as today's.
  - pastPO: open POs past their ETA, not received, per dock (same rule as pre/claude/dock_refresh.py, imported).
  - actuals: v2 'Warehouse actuals' inputs: delivered inbound / picked-up outbound loads at each dock (Owlery),
    with pallets and the on-time flag; costed in the browser with the UNIS rate card derived from UNISFC.drivers.
Queue items are made in the browser (mods/warehouses.js queue()): they follow each viewer's capacity calculator and
the shared 'handled' marks, so they cannot be fixed at build time.
"""
import datetime as dt, importlib.util, json, os, re, subprocess, tempfile

NODE = r"""
const fs = require('fs'), vm = require('vm');
const [htmlPath, T, v2Path] = process.argv.slice(2);
const html = fs.readFileSync(htmlPath, 'utf8');
const v2 = v2Path && fs.existsSync(v2Path) ? fs.readFileSync(v2Path, 'utf8') : '';
const v2main = [...v2.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]).find(s => s.includes('function catOf(')) || '';
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
const main = scripts.find(s => s.includes('function buildModel(')) || '';
const all = scripts.join('\n;\n');
// cut one top-level definition by name: start at its line, grow line by line until it compiles
function cut(src, name) {
  // a definition may sit after a marker comment on the same line (e.g. '/* GENEVA:start */const GENEVA = ...')
  const re = new RegExp('(^|\\n)(/\\*[^\\n]*?\\*/\\s*)?((const|let|function)\\s+' + name.replace(/\$/g, '\\$') + '\\b)', 'g');
  const m = re.exec(src); if (!m) return null;
  const start = m.index + m[0].length - m[3].length; let end = src.indexOf('\n', start);
  for (let k = 0; k < 4000 && end > 0; k++) {
    const t = src.slice(start, end);
    try { new vm.Script(t); return t; } catch (e) { end = src.indexOf('\n', end + 1); }
  }
  const t = src.slice(start); try { new vm.Script(t); return t; } catch (e) { return null; }
}
const NAMES = ['pad','fromDn','dn','add','dow','iso','tmOf','locName','isProd','whOf','RULES','NS','NSD','DOCK','EXT','OWLAPI','GENEVA','SNAP','PLANNED',
  'parseCSV','plannedRow','owlRows','buildOf','buildModel','BRK_SHORT','brkShort','brkWhy','brkOf'];
let code = "const S={ovr:{cap:{},capDir:{},build:{},show:{},outside:{},minHeavy:null,relMult:null},whOff:0};\n";
const missing = [];
for (const n of NAMES) { const t = cut(main, n) || cut(all, n); if (t) code += t + '\n'; else missing.push(n); }
// IMD v2 (newer page): its dock list (adds ColdTrack Edison, RealCold NJ, Roadtex, Core X, Envision; v1's docks unchanged) and its
// shipment categories (catOf: production runs, FG to FCs, POs, other) and PO number (poNo), cut out of the v2 page by name
const V2 = {};
for (const n of ['FC_RE', 'CM_RE', 'catOf', 'poNo', 'FC_DOCKS', 'OWNED', 'RULES']) V2[n] = v2main ? cut(v2main, n) : null;
if (V2.RULES) code += 'const RULES_V2 = (() => { ' + V2.RULES + '; return RULES; })();\nRULES.wh = RULES_V2.wh;\n';
for (const n of ['FC_RE', 'CM_RE', 'catOf', 'poNo', 'FC_DOCKS', 'OWNED']) if (V2[n]) code += V2[n] + '\n';
const v2ok = !!(V2.RULES && V2.catOf && V2.FC_RE && V2.CM_RE && V2.poNo);
// v2 Warehouse actuals run as written (whMoves/palOf/whRange) on this model, kept as the parity reference (checks/warehouses.py)
const V2A = v2ok ? ['NSXT', 'palOf', 'whRange', 'whMoves'].map(n => cut(v2main, n)) : [];
if (V2A.length && V2A.every(Boolean)) code += V2A.join('\n') + '\n';
code += `
const M = buildModel(SNAP.csv || '', ${JSON.stringify(T)});
const idx = new Map(); const loads = [];
const keep = L => { if (idx.has(L)) return idx.get(L); const b = (L.ext === 'PO') ? null : brkOf(L.tos, L.ext ? null : L);
  const R = L.runObj || null;
  loads.push({id: L.id, tos: L.tos || [], run: L.run, ext: L.ext || null, status: L.status, cls: L.cls, pal: L.pal || 0, lb: L.lb || 0,
    from: (L.p0 || {}).loc || null, to: (L.dN || {}).loc || null, pd: (L.p0 || {}).d || null, dd: (L.dN || {}).d || null,
    landing: L.landing || null, dest: whOf((L.dN || {}).loc), coman: R ? R.coman || null : null, prod: R ? !!R.prod : false,
    flow: R ? R.flow || 'in' : 'in', build: R ? R.build || null : null, slack: L.slack, prio: L.prio, nb: !!L.nb, tag: L.tag || null,
    overdue: !!L.overdue, issue: L.issue || [], cat: ${v2ok ? 'catOf(L)' : 'null'}, po: ${v2ok ? 'poNo(L)' : 'null'}, brk: b ? b.b : null, brkSrc: b ? b.src : (L.ext === 'PO' ? null : brkWhy((L.tos || []).filter(Boolean), L.ext ? null : L))});
  idx.set(L, loads.length - 1); return loads.length - 1; };
const ev = M.ev.map(e => [e.wh, e.dir, e.day, keep(e.L)]);
// delivered / picked-up loads (v2 Warehouse actuals reads M.loads): keep the ones touching a tracked dock
const done = [];
for (const L of M.loads) { if (/^NB-/.test(L.id)) continue;
  const dw = whOf((L.dN || {}).loc), pw = whOf((L.p0 || {}).loc); if (!dw && !pw) continue;
  if (L.status === 'Delivered' || L.status === 'In Progress') done.push(keep(L)); }
// warehouses each run touches (v1 gridV run mode: every pickup and drop of the run's active loads)
const v2act = {};
if (typeof whMoves === 'function') for (const p of ['mtd', 'lm', 'qtd', 'ytd']) { const [a, b] = whRange(M.T, p); v2act[p] = whMoves(M, null, a, b); }
const touch = {};
for (const R of Object.values(M.runs)) { const s = new Set(); for (const L of R.active || []) for (const q of L.pu.concat(L.dr)) { const w = whOf(q.loc); if (w) s.add(w); } touch[R.key] = [...s]; }
process.stdout.write(JSON.stringify({missing: ${JSON.stringify(missing)}, T: M.T, days: M.days, loads, ev, done, touch, v2act, v2: ${v2ok},
  fcDocks: ${v2ok && V2.FC_DOCKS ? 'FC_DOCKS' : '[]'}, owned: ${v2ok && V2.OWNED ? "['UNIS', ...OWNED.map(x => x[0])]" : "['UNIS']"},
  rules: {minHeavy: RULES.minHeavy, relMult: RULES.relMult, window: RULES.window, cap: RULES.cap, capDir: RULES.capDir,
          wh: RULES.wh.map(w => ({id: w.id, label: w.label, show: w.show, re: w.re.source})),
          runs: Object.fromEntries(Object.entries(RULES.runs).map(([k, v]) => [k, {coman: v.coman, build: v.build, flow: v.flow || 'in'}]))},
  tosMissing: M.tosMissing, owlAsof: (typeof OWLAPI !== 'undefined' && OWLAPI.asof) || null, snapToday: SNAP.today || null}));
`;
try { vm.runInNewContext(code, {console, Date, Math, JSON, RegExp, Object, Array, Set, Map, String, Number, Boolean, process, localStorage: {getItem: () => null, setItem() {}}}); }
catch (e) { process.stdout.write(JSON.stringify({error: String(e && e.stack || e), missing})); }
"""


def v1_model(html_path, T, v2_path=''):
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f:
        f.write(NODE); js = f.name
    try:
        r = subprocess.run(['node', js, html_path, T, v2_path], capture_output=True, text=True, timeout=120)
    finally:
        os.unlink(js)
    if r.returncode != 0 or not r.stdout:
        raise RuntimeError('v1 dock model (node) failed: ' + (r.stderr or '')[-800:])
    out = json.loads(r.stdout)
    if out.get('error'): raise RuntimeError('v1 dock model: ' + out['error'][:800])
    if out.get('missing'): raise RuntimeError('v1 dock model: definitions not found in the IMD v1 page: ' + ', '.join(out['missing']))
    return out


def unisfc(html):
    i = html.find('window.UNISFC=')
    if i < 0: return None
    return json.JSONDecoder().raw_decode(html, i + len('window.UNISFC='))[0]


def fc_asof(s):
    try: return dt.datetime.strptime(s, '%b %d, %Y').date().isoformat()
    except Exception: return None


def build(ctx):
    T, root, html = ctx['date'], ctx['root'], ctx['html']
    M = v1_model(os.path.join(ctx['imd'], 'index.html'), T, os.path.join(ctx['v2'], 'index.html'))

    # UNIS forecast: refreshed IMD v1 page first (prefer its data blocks), v2 data file as the fallback; same numbers (checked)
    fc = unisfc(html)
    v2f = os.path.join(ctx['v2'], 'data', 'UNISFC.json')
    fc_src = 'IMD v1 window.UNISFC (refreshed page)'
    if fc is None and os.path.exists(v2f):
        fc = json.load(open(v2f)); fc_src = 'IMD v2 data/UNISFC.json'
    if fc:
        fc['asof_iso'] = fc_asof(fc.get('asof', '')); fc['src'] = fc_src

    # open POs past their ETA and not received, per dock (dock_refresh.py rule: wh(loc), skip POs named on an open TO)
    spec = importlib.util.spec_from_file_location('dock_refresh', os.path.join(root, 'pre/claude/dock_refresh.py'))
    dr = importlib.util.module_from_spec(spec); spec.loader.exec_module(dr)
    pastPO, po_asof = {}, None
    try:
        TO = ctx['pull'].load('ns.dock_open_tos', T); PO = ctx['pull'].load('ns.dock_open_pos', T); po_asof = T
        memo = ' | '.join((t.get('tranid') or '') + ' ' + (t.get('memo') or '') for t in TO)
        for p in PO:
            w = dr.wh(p['loc'])
            if not w or re.search(r'\b' + re.escape(p['tranid']) + r'\b', memo): continue
            d = dr.iso(p['eta'])
            if d and d < T:
                pastPO.setdefault(w, []).append({'id': p['tranid'], 'vendor': p.get('vendor'), 'loc': p.get('loc'), 'eta': d,
                                                 'lines': p.get('nlines'), 'qty': p.get('open_qty'), 'days': (ctx['T'] - dt.date.fromisoformat(d)).days})
        for w in pastPO: pastPO[w].sort(key=lambda r: r['eta'])
    except Exception:
        pastPO = None  # pull not saved for this date: the page says "not pulled yet"

    # on-time flag for delivered loads (v2 whMoves: Owlery API dropoff actual <= scheduled, by the load's first TO or PO number)
    own = ctx['B'].get('OWLAPI', {}).get('loads', {}); ext_to = ctx['B'].get('EXT', {}).get('to', {}) or {}
    dock_pal = {r['id']: r.get('pal') or 0 for r in ctx['B'].get('DOCK', {}).get('rows', []) if r.get('src') == 'TO'}
    by_load = {}
    for o, a in own.items():
        if a.get('load'): by_load.setdefault(a['load'], a)
    def owl_d(v):  # build.py owl_date: 'Dec 10, 2026, 14:00 EST' -> '2026-12-10' (ISO strings pass through)
        if not v: return None
        if re.match(r'\d{4}-\d{2}-\d{2}', str(v)): return str(v)[:10]
        try: return dt.datetime.strptime(' '.join(str(v).replace(',', '').split()[:3]), '%b %d %Y').date().isoformat()
        except ValueError: return None
    for L in M['loads']:
        # v1 owlRows only reads ISO dates, so loads that came from the Owlery API alone have no dates in the v1 model; they
        # never reach the dock grid (delivered), but Warehouse actuals needs them: fill from the same OWLAPI record
        a = by_load.get(L['id'])
        if a and (not L['pd'] or not L['dd']):
            pu, drr = a.get('pu') or {}, a.get('dr') or {}
            if not L['pd'] and owl_d(pu.get('act') or pu.get('sch')): L['pd'] = owl_d(pu.get('act') or pu.get('sch')); L['dsrc'] = 'Owlery API'
            if not L['dd'] and owl_d(drr.get('act') or drr.get('sch')): L['dd'] = owl_d(drr.get('act') or drr.get('sch')); L['dsrc'] = 'Owlery API'
        # pallets: the Owlery items text first (v1), else the NetSuite TO pallet count from the dock pull (same as the core site view)
        if not L['pal']:
            pn = sum(dock_pal.get(t, 0) for t in L['tos'])
            if pn: L['paln'] = pn
        t0 = (L['tos'] or [None])[0] or L.get('po') or L['id']   # v2 whMoves: first TO, else poNo(L) (LT number from the Owlery refs)
        oa = own.get(t0) or {}
        drp = oa.get('dr') or {}
        if drp.get('sch') and drp.get('act'):
            L['ontime'] = str(drp['act'])[:10] <= str(drp['sch'])[:10]
        # v2 palOf after NetSuite line pallets (NSX, not in the 12/20 blocks): EXT.to pallets, else the Owlery item pallets
        xp = next((ext_to[t]['pal'] for t in L['tos'] if (ext_to.get(t) or {}).get('pal')), None)
        if xp: L['palx'] = xp

    data = {'asof': T, 'owl_asof': M.get('owlAsof'), 'dock_asof': ctx['B'].get('DOCK', {}).get('asof'), 'T': M['T'], 'rules': M['rules'],
            'loads': M['loads'], 'ev': M['ev'], 'done': M['done'], 'tosMissing': M['tosMissing'], 'touch': M['touch'], 'v2act': M.get('v2act'),
            'v2': M['v2'], 'fcDocks': M['fcDocks'], 'owned': M['owned'], 'dock_pastPO': ctx['B'].get('DOCK', {}).get('pastPO'),
            'pastPO': pastPO, 'po_asof': po_asof, 'fc': fc}

    fca = fc.get('asof_iso') if fc else None
    sources = {'Warehouse forecast (UNIS)': fca} if fca else {}
    return {'data': data, 'queue': [], 'sources': sources}
