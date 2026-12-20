"""Scorecard parity check (run by tools/ops_guard.py). Runs the old pages' own functions in a headless browser and
compares them with the numbers PRE Ops shows, on the same data:
  - IMD v1 (out/imd-v1, same day): otifProd, otifLog, lagStats per run, archived runs, live scope, brkOf, TRK tiles and
    the raw-material posting-lag headline (rmLagHTML), after reading back the dates the refresh cut short (see the feed).
  - IMD v2 (dashboards/inventory-movement-v2, its own data and as-of): lagHTML for FG / manufacturing / retail and
    otdBy for every shipment category, against this module's ported functions run on the v2 data.
"""
import datetime as dt, importlib.util, json, os, re, subprocess, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

NODE = r"""
const { chromium } = require('playwright'); const http = require('http'), fs = require('fs'), path = require('path');
const [v1, v2dir, repJson] = process.argv.slice(2); const REP = JSON.parse(repJson);
const types = {'.html':'text/html','.js':'text/javascript','.json':'application/json'};
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]); const p = path.join(v2dir, u === '/' ? 'index.html' : u);
  fs.readFile(p, (e, b) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, {'content-type': types[path.extname(p)] || 'application/octet-stream'}); r.end(b); } }); });
const RUNQ = `(REP) => {
  const per = M => Object.fromEntries(allRunKeys().map(k => [k, {p: otifProd(M, [k]), l: otifLog(M, [k]), g: lagStats([k]).both, n: tosOf([k]).length, arch: archivedK(k),
    late: planLoaded(k) ? variance(M, [k]).late.length : null, added: planLoaded(k) ? variance(M, [k]).added.length : null, off: matPlan(k) ? matDev(M, [k]).off.length : null}]));
  const raw = {per: per(S.M), scope: scopeKeys(S.M)};
  for (const [t, fx] of Object.entries(REP)) for (const [f, was, now] of fx) { const d = NSD[t]; if (!now) continue;
    if (f === 'owl' || f === 'dd' || f === 'ship' || f === 'drop') { if (d[f] === was) d[f] = now; }
    else { const L = f.startsWith('IF') ? d.ifs : d.irs, i = f.endsWith('move') ? 1 : 2; for (const x of L) if (x[i] === was) x[i] = now; } }
  S.M = buildModel(SNAP.csv, S.today); const M = S.M, LM = toLoadMap(M);
  const brk = {}; for (const t of Object.keys(NSD)) { const x = brkOf([t], LM[t]); if (x) brk[t] = x.b; }
  const rm = {}; for (const f of ['All', 'TO IF', 'TO IR', 'PO IR']) { S.rmF = f; const h = rmLagHTML(); const m = /In <b>([^<]+)<\\/b>, <b>(\\d+)%<\\/b>[^]*?Median (\\d+) business days/.exec(h); rm[f] = m ? [m[1], +m[2], +m[3]] : null; }
  const D = TRK.D, B = TRK.B;
  const ext = {}; for (const k of allRunKeys()) { const V = variance(M, [k]), Tk = trackAll(M, [k]);
    ext[k] = {des: Object.fromEntries(V.des.map(r => [r.to, r.des])), noTO: V.noTO.map(l => l.id), done: Tk.done.length, ok: Tk.ok.length,
      ifDo: Tk.ifDo.map(x => [x.to, x.wIF]), irDo: Tk.irDo.map(x => [x.to, x.wIR])}; }
  const sc = scopeKeys(M), pk = sc.filter(planLoaded), NV = variance(M, pk), m0 = M.T.slice(0, 7) + '-01';
  const mtdK = allRunKeys().filter(k => { const b = runBuildK(k); return b >= m0 && b <= M.T; });
  const net = {P: otifProd(M, sc), L: otifLog(M, sc), late: NV.late.length, n: NV.n, added: NV.added.length + NV.noTO.length, des: NV.des.length, X: matDev(M, sc), mtdK, mtd: otifProd(M, mtdK)};
  return {T: M.T, raw, fixed: {per: per(M), scope: scopeKeys(M)}, ext, net, brk, rm, trk: {n: D.length, w2: D.filter(r => r[4] <= 2).length, sd: D.filter(r => r[4] === 0).length, b: B.length, o5: B.filter(x => x[2] > 5).length}};
}`;
const V2Q = `() => {
  const M = S.M, T = M.T, out = {T, lag: {}, otd: {}, runs: Object.keys(RULES.runs), NS: Object.fromEntries(Object.entries(NS).map(([k, v]) => [k, {r: v.r}])), csv: SNAP.csv};
  for (const k of ['fg', 'mfg', 'so']) { out.lag[k] = {}; for (const f of LAGCFG[k].FL) { S.lagF = Object.assign(S.lagF || {}, {[k]: f}); const h = lagHTML(k);
    const m = /In <b>([^<]+)<\\/b>, <b>(\\d+)%<\\/b>[^]*?Median (\\d+) business days/.exec(h); out.lag[k][f] = m ? [m[1], +m[2], +m[3]] : null; } }
  const m0 = T.slice(0, 7) + '-01', pm = add(m0, -1).slice(0, 7);
  for (const c of ['pr', 'fc', 'rt', 'po', 'all']) { const f = x => ({n: x.n, ok: x.ok, late: x.late, pct: x.pct});
    out.otd[c] = {d90: f(otdBy(c, add(T, -90), T)), pm: f(otdBy(c, pm + '-01', add(m0, -1))), mtd: f(otdBy(c, m0, T))}; }
  out.live = {}; for (const c of ['pr', 'fc', 'rt', 'po', 'ot']) out.live[c] = M.loads.filter(L => catOf(L) === c && !/^NB-/.test(L.id) && loadLive(L)).map(L => [L.id, lstate(L, T)]);
  out.OWL = OWLAPI.loads; out.NSs = Object.fromEntries(Object.entries(NS).map(([k, v]) => [k, {s: v.s}]));
  return out;
}`;
srv.listen(0, async () => {
  const b = await chromium.launch(), res = {errs: []};
  try {
    const p = await b.newPage(); p.on('pageerror', e => res.errs.push('v1: ' + e.message)); await p.route(/^https?:\/\//, r => r.abort());
    await p.goto('file://' + v1); await p.waitForFunction(() => typeof S !== 'undefined' && S.M, null, {timeout: 20000});
    res.v1 = await p.evaluate(eval(RUNQ), REP);
  } catch (e) { res.errs.push('v1 run: ' + e.message); }
  try {
    const p = await b.newPage(); p.on('pageerror', e => res.errs.push('v2: ' + e.message)); await p.route(/fonts\.|claude\.ai/, r => r.abort());
    await p.goto(`http://localhost:${srv.address().port}/index.html`); await p.waitForFunction(() => typeof S !== 'undefined' && S.M && typeof lagHTML === 'function', null, {timeout: 30000});
    res.v2 = await p.evaluate(eval(V2Q));
  } catch (e) { res.errs.push('v2 run: ' + e.message); }
  await b.close(); srv.close(); console.log(JSON.stringify(res));
});
"""


def feedmod():
    spec = importlib.util.spec_from_file_location('scf', os.path.join(ROOT, 'apps/ops/feeds/scorecard.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def otif(F, k, T):
    """the module's otif() (mods/scorecard.js), with no SLA override"""
    R = F['runs'][k]; o = dict(ok=0, late=0, pend=0, nodate=0, fk=0, ps=0)
    for x in R['trucks']:
        dd = x['dd'] or R['sla']
        if not dd: continue
        if x['dlv']: v = 'ok' if x['dlv'] <= dd else 'late'
        elif T > dd: v = 'late'
        else: v = 'nodate' if (x['dropped'] or x['done']) else 'pend'
        o[v] += 1
        if v in ('ok', 'late') and x['oq'] is not None and x['rq'] is not None:
            o['fk'] += 1; o['ps'] += v == 'ok' and x['full'] == 'ok'
    return o


def run_old(F):
    v1 = os.path.join(ROOT, 'out/imd-v1/index.html')
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f:
        f.write(NODE); js = f.name
    try:
        r = subprocess.run(['node', js, v1, os.path.join(ROOT, 'dashboards/inventory-movement-v2'), json.dumps(F['repaired'])],
                           capture_output=True, text=True, timeout=300)
    finally:
        os.unlink(js)
    return json.loads(r.stdout.strip().splitlines()[-1])


def check(out_dir, data):
    bad = []
    F = json.load(open(os.path.join(out_dir, 'data', 'scorecard.json')))
    if not F: return ['no scorecard data']
    T = data['asof']
    # data sanity: every TO the filters and carriers point at exists; every run the scorecard scores is a core run
    core_runs = {r['id'] for r in data['runs']}
    for k in F['runs']:
        if k not in core_runs: bad.append('scored run not in the core: ' + k)
    for c, v in F['carriers'].items():
        for t, k in v['tos']:
            if t not in data['tos']: bad.append(f'carrier {c} points at unknown TO {t}')
    if set(F['tocat']) != set(data['tos']): bad.append('shipment category missing for some TOs')
    for k, R in F['runs'].items():
        for x in R['trucks']:
            if x['dlv'] and not re.match(r'^\d{4}-\d{2}-\d{2}$', x['dlv']): bad.append(f'{x["to"]}: delivery date not ISO: {x["dlv"]}')
    try:
        res = run_old(F)
    except Exception as e:
        return bad + ['old-page parity did not run: %r' % e]
    bad += res.get('errs', [])
    v1 = res.get('v1'); fm = feedmod()
    if v1 and v1['T'] == T:
        fx = v1['fixed']
        if sorted(fx['scope']) != sorted(F['live']): bad.append(f"live runs differ from IMD v1 scopeKeys: {fx['scope']} vs {F['live']}")
        for k, o in fx['per'].items():
            if k not in F['runs']: bad.append('IMD v1 run missing here: ' + k); continue
            m = otif(F, k, T)
            for a, b in (('ok', 'ok'), ('late', 'late'), ('pend', 'pend'), ('nodate', 'nodate')):
                if o['p'][a] != m[b]: bad.append(f"{k}: otifProd {a} {o['p'][a]} vs {m[b]} here")
            if o['p']['otif'] is not None and (m['ok'] + m['late']) and abs(o['p']['otif'] - m['ps'] / (m['ok'] + m['late'])) > 1e-9: bad.append(f'{k}: OTIF differs')
            if o['arch'] != F['runs'][k]['archived']: bad.append(f"{k}: archived {o['arch']} in IMD v1, {F['runs'][k]['archived']} here")
            lags = [l[4] for x in F['runs'][k]['trucks'] for l in x['lags']]
            if o['g']['n'] != len(lags) or (lags and (o['g']['same'] != lags.count(0) or abs(o['g']['avg'] - sum(lags) / len(lags)) > 1e-9)):
                bad.append(f"{k}: lagStats {o['g']} vs {len(lags)} docs here")
            R = F['runs'][k]
            if R['plan']:
                lo = dict(ok=0, late=0, pend=0)
                for x in R['trucks']:
                    if not x['plan']: continue
                    lo['ok' if x['dlv'] and x['dlv'] <= x['plan'] else 'late' if x['dlv'] or T > x['plan'] else 'pend'] += 1
                if (o['l']['ok'], o['l']['late'], o['l']['pend']) != (lo['ok'], lo['late'], lo['pend']): bad.append(f"{k}: otifLog {o['l']} vs {lo}")
                late = sum(1 for x in R['trucks'] if x['plan'] and x['cur'] and x['cur'] > x['plan'])
                if o['late'] != late or o['added'] != sum(1 for x in R['trucks'] if not x['plan']): bad.append(f"{k}: variance late/added {o['late']}/{o['added']} vs {late}")
            if o['off'] is not None and o['off'] != len(R['off']): bad.append(f"{k}: ingredients off plan {o['off']} in IMD v1, {len(R['off'])} here")
        for t, b in v1['brk'].items():
            mine = next((x['carrier'] for R in F['runs'].values() for x in R['trucks'] if x['to'] == t), None)
            if mine is None or feedmod().carrier_key(re.sub(r' \((WISE|UNIS report)\)$', '', b)) != mine: bad.append(f'{t}: carrier {b} in IMD v1, {mine} here')
        # load design (variance des), Owlery loads with no TO, IF/IR to do (trackAll, no manual status) per run
        n0 = lambda x: f'{round(x):,}'
        for k, e in v1['ext'].items():
            R = F['runs'].get(k)
            if not R: continue
            mine = {x['to']: [d[1] + ' removed' if d[0] == 'removed' else f'{d[1]} {n0(d[2])} → {n0(d[3])}' if d[0] == 'chg' else f'{d[1]} added ({n0(d[2])})' if d[0] == 'added' else 'closed in NetSuite with no IF or IR' for d in x['des']]
                    for x in R['trucks'] if x['plan'] and x['des']}
            if mine != e['des']: bad.append(f'{k}: load design changes differ: IMD v1 {e["des"]} vs {mine}')
            if sorted(R['noTO']) != sorted(e['noTO']): bad.append(f'{k}: Owlery loads with no TO {e["noTO"]} vs {R["noTO"]}')
            ifd, ird, dn_, ok = [], [], 0, 0
            for x in R['trucks']:
                nIF = not x['done'] and x['picked'] and not x['hasIF']; nIR = not x['done'] and x['dropped'] and not x['hasIR']
                if x['done']: dn_ += 1
                elif not nIF and not nIR: ok += 1
                if nIF: ifd.append([x['to'], max(0, fm.dn(T) - fm.dn(x['pickD'])) if x['pickD'] else 0])
                if nIR: ird.append([x['to'], max(0, fm.dn(T) - fm.dn(x['cur'])) if x['cur'] else 0])
            if (dn_, ok, sorted(ifd), sorted(ird)) != (e['done'], e['ok'], sorted(e['ifDo']), sorted(e['irDo'])):
                bad.append(f"{k}: trackAll done/ok/IF/IR {e['done']}/{e['ok']}/{e['ifDo']}/{e['irDo']} vs {dn_}/{ok}/{ifd}/{ird}")
        # network tiles over live runs (old global Scorecard otifCard + deviationHTML) and OTIF month to date (gKpis)
        nt = v1['net']; agg = dict(ok=0, late=0, pend=0, fk=0, ps=0)
        for k in F['live']:
            o = otif(F, k, T)
            for a in ('ok', 'late', 'pend', 'fk', 'ps'): agg[a] += o[a]
        if (nt['P']['ok'], nt['P']['late'], nt['P']['pend']) != (agg['ok'], agg['late'], agg['pend']): bad.append(f"network OTIF {nt['P']} vs {agg}")
        lg = dict(ok=0, late=0, pend=0); lat = n = add = des = 0; off = tot = 0
        for k in F['live']:
            R = F['runs'][k]
            if R['plan']:
                for x in R['trucks']:
                    if not x['plan']: add += 1; continue
                    n += 1; lat += bool(x['cur'] and x['cur'] > x['plan']); des += bool(x['des'])
                    lg['ok' if x['dlv'] and x['dlv'] <= x['plan'] else 'late' if x['dlv'] or T > x['plan'] else 'pend'] += 1
                add += len(R['noTO'])
            if R['hasReq']: off += len(R['off']); tot += R['offTotal']
        if (nt['L']['ok'], nt['L']['late'], nt['L']['pend']) != (lg['ok'], lg['late'], lg['pend']): bad.append(f"network logistics plan {nt['L']} vs {lg}")
        if (nt['late'], nt['n'], nt['added'], nt['des']) != (lat, n, add, des): bad.append(f"network deviation {nt['late']}/{nt['n']}/{nt['added']}/{nt['des']} vs {lat}/{n}/{add}/{des}")
        if (len(nt['X']['off']), nt['X']['total']) != (off, tot): bad.append(f"network ingredients off {len(nt['X']['off'])} of {nt['X']['total']} vs {off} of {tot}")
        if sorted(nt['mtdK']) != sorted(F['mtdRuns']): bad.append(f"runs built this month {nt['mtdK']} vs {F['mtdRuns']}")
        mt = dict(ok=0, late=0)
        for k in F['mtdRuns']:
            o = otif(F, k, T); mt['ok'] += o['ok']; mt['late'] += o['late']
        if (nt['mtd']['ok'], nt['mtd']['late']) != (mt['ok'], mt['late']): bad.append(f"OTIF month to date {nt['mtd']} vs {mt}")
        tk = v1['trk']; D = F['trk']['D']
        if (tk['n'], tk['w2'], tk['sd'], tk['b']) != (len(D), sum(1 for r in D if r[4] <= 2), sum(1 for r in D if r[4] == 0), len(F['trk']['B'])): bad.append('close-out tracker tiles differ')
        fm = feedmod()
        for f, hv in v1['rm'].items():
            c, _ = fm.last_full(F['lag']['rm'], f)
            if (hv is None) != (c is None) or (c and (hv[1], hv[2]) != (c['ot'], c['med'])): bad.append(f'RM lag {f}: IMD v1 {hv} vs {c and (c["ot"], c["med"])}')
    elif v1:
        pass  # IMD v1 build is another day: nothing to compare on the same data
    v2 = res.get('v2')
    if v2:
        fm = feedmod(); LX = json.load(open(os.path.join(ROOT, 'dashboards/inventory-movement-v2/data/LAGX.json')))
        for a, fl in v2['lag'].items():
            A = fm.lag_area(LX[a])
            for f, hv in fl.items():
                c, _ = fm.last_full(A, f)
                if (hv is None) != (c is None) or (c and (hv[1], hv[2]) != (c['ot'], c['med'])): bad.append(f'{a} lag {f}: IMD v2 {hv} vs {c and (c["ot"], c["med"])}')
        runs = {k: 1 for k in v2['runs']}; rows = fm.csv_rows({'csv': v2['csv']}, runs, v2['NS'])
        T2 = dt.date.fromisoformat(v2['T']); m0 = v2['T'][:7] + '-01'; pme = dt.date.fromisoformat(m0) - dt.timedelta(days=1)
        for c, o in v2['otd'].items():
            mine = {'d90': fm.otd_by(rows, c, (T2 - dt.timedelta(days=90)).isoformat(), v2['T']), 'pm': fm.otd_by(rows, c, pme.isoformat()[:7] + '-01', pme.isoformat()), 'mtd': fm.otd_by(rows, c, m0, v2['T'])}
            for w in ('d90', 'pm', 'mtd'):
                if o[w] != mine[w]: bad.append(f'OTD {c} {w}: IMD v2 {o[w]} vs {mine[w]}')
        # v2 allSummary: live loads per category and their state, on v2's own data
        nsm = {t: {**(v2['NS'].get(t) or {}), **v} for t, v in v2['NSs'].items()}
        ls = fm.live_summary(fm.owl_loads({'csv': v2['csv']}, v2['OWL']), nsm, runs, v2['T'])
        for c, ids in v2['live'].items():
            mine = sorted(map(tuple, (ls.get(c) or {}).get('ids', [])))
            if sorted(map(tuple, ids)) != mine: bad.append(f'live loads {c}: IMD v2 {len(ids)} vs {len(mine)} here')
    else:
        bad.append('IMD v2 page did not run for the parity check')
    return bad
