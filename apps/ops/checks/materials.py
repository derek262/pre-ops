"""Parity check for the `materials` module (run by tools/ops_guard.py).

Runs the OLD page's own JavaScript (IMD v1 out/imd-v1/index.html, the same day's refreshed build the ops build read) in a
headless browser and compares, for every run in RULES.runs and every ingredient: planned/ordered target, received, in
transit, pending, the five status flags; plus the run list the old page still shows (regKeys), the unverified TO count,
"Ingredients off plan" (matDev), and the raw-material posting lag headline for each type (rmLagHTML).
Also checks that IMD v2 runs byte-identical coverage code (so v1 parity is v2 parity; v2 data is older, ~12/9).
"""
import json, math, os, re, subprocess, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

REF = r"""
const { chromium } = require('playwright'); const http = require('http'), fs = require('fs'), path = require('path');
const [page, out, manJson] = process.argv.slice(2); const MANS = JSON.parse(manJson);
const types = {'.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json'};
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0].split('#')[0]); const p = path.join(out, u === '/' ? 'index.html' : u);
  fs.readFile(p, (e, b) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, {'content-type': types[path.extname(p)] || 'application/octet-stream'}); r.end(b); } }); });
srv.listen(0, async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport: {width: 1400, height: 900}}); const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.route(/^https?:/, r => r.abort());
  await p.goto('file://' + page);
  await p.waitForFunction(() => typeof S !== 'undefined' && S.M, null, {timeout: 30000});
  const res = await p.evaluate((MANS) => { const o = {};
    const tbl = el => el ? [...el.querySelectorAll('tbody tr')].map(tr => [...tr.children].map(td => td.innerText.trim())) : null;
    const cov = () => { const r = {}; for (const k of Object.keys(RULES.runs)) { const X = materials(S.M, [k]);
      r[k] = {anyPlan: X.anyPlan, unver: X.unver, list: X.list.map(r => ({n: r.n, ord: r.ord, rcv: r.rcv, trn: r.trn, pen: r.pen, target: r.target, flags: r.flags}))}; } return r; };
    o.runs = cov();
    for (const k of Object.keys(RULES.runs)) { const D = matDev(S.M, [k]); Object.assign(o.runs[k], {off: D.off.length, offTotal: D.total, top: D.off.slice(0, 3).map(x => x[0])}); }
    const G = matDev(S.M, scopeKeys(S.M)); o.global = {off: G.off.length, total: G.total, top: G.off.slice(0, 3).map(x => x[0]), scope: scopeKeys(S.M)};
    o.held = {}; S.mode = 'run';
    for (const k of Object.keys(RULES.runs)) { S.run = k; S.tab = 'trucks'; render(); const h = document.getElementById('sec-blocked');
      let n = h && h.nextElementSibling; while (n && !n.querySelector('table') && n.tagName !== 'H2') n = n.nextElementSibling;
      o.held[k] = n && n.querySelector('table') ? tbl(n.querySelector('table')).map(r => r[0]) : []; }
    S.mode = 'global'; S.tab = 'scorecard'; o.lag = {};
    for (const f of ['All', 'TO IF', 'TO IR', 'PO IR']) { S.rmF = f; render(); const v = document.getElementById('view'), tabs = {};
      for (const h of v.querySelectorAll('h3')) { let n = h.nextElementSibling; while (n && !n.querySelector('table') && n.tagName !== 'H3') n = n.nextElementSibling;
        if (n && n.querySelector('table')) tabs[h.innerText.trim().split(/[ ,]/)[0]] = tbl(n.querySelector('table')); }
      const t = rmLagHTML().replace(/<[^>]+>/g, ''); const m = /In (\w+ \d{4}), (\d+)% of .*? Median (\d+) business days/.exec(t);
      o.lag[f] = {head: m ? [m[1], +m[2], +m[3]] : null, months: tabs.Lag || null, sites: tabs.Sites || null,
        kp: [...v.querySelectorAll('.hls .hl')].slice(0, 6).map(x => x.innerText.replace(/\s+/g, ' ').trim())}; }
    o.reg = regKeys(); o.man = Object.keys(MAN.ov).length;
    MAN.ov = Object.fromEntries(MANS.map(([t, st]) => [t, {st}])); o.manRuns = cov(); MAN.ov = {};
    return o; }, MANS);
  // PRE Ops page: the module's coverage with the same manual truck statuses set through the trucks store
  const port = srv.address().port, q = await b.newPage({viewport: {width: 1400, height: 900}});
  q.on('pageerror', e => errs.push('ops: ' + e.message));
  await q.goto(`http://localhost:${port}/`); await q.waitForFunction(() => !document.getElementById('prog') && window.__materials, null, {timeout: 20000});
  res.ops = await q.evaluate(async (MANS) => { const T = OPS.store('trucks'), key = t => 'st_' + String(t).replace(/[^A-Za-z0-9]+/g, '_'), r = {};
    const pick = () => { const o = {}; for (const k of Object.keys(OPS.feed('materials').runs)) o[k] = window.__materials.cov(k).list.map(x => ({n: x.n, rcv: x.rcv, trn: x.trn, pen: x.pen, flags: x.flags})); return o; };
    r.none = pick(); for (const [t, st] of MANS) await T.set(key(t), st); r.man = pick(); for (const [t] of MANS) await T.set(key(t), null);
    return r; }, MANS);
  console.log(JSON.stringify({res, errs})); await b.close(); srv.close();
});
"""


def reference(page, out_dir, mans):
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f:
        f.write(REF); js = f.name
    env = dict(os.environ)
    try:
        env['NODE_PATH'] = subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip() + (':' + env['NODE_PATH'] if env.get('NODE_PATH') else '')
    except Exception: pass
    r = subprocess.run(['node', js, os.path.abspath(page), os.path.abspath(out_dir), json.dumps(mans)], capture_output=True, text=True, timeout=300, env=env)
    os.unlink(js)
    return json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {'error': r.stderr[-500:]}


def _mans(F):
    """Manual truck statuses to try on both pages: a pending TO set to in transit, an in-transit TO set back to planned, a
    received TO set to planned (NetSuite must win) and an unverified (closed, no IR) TO set to delivered."""
    seen, want, out = set(), {'pen': 'transit', 'trn': 'planned', 'rcv': 'planned', 'unv': 'delivered'}, []
    for k in F['reg'] + [k for k in F['runs'] if k not in F['reg']]:
        for r in F['runs'][k]['list']:
            for t, q, st in r['tos']:
                if st in want and t not in seen and not any(x[0] == t for x in out) and sum(1 for x in out if x[2] == st) < (2 if st == 'pen' else 1):
                    out.append([t, want[st], st])
                seen.add(t)
    pens = [x for x in out if x[2] == 'pen']
    if len(pens) > 1: pens[1][1] = 'delivered'  # delivered also counts as picked up (in transit), never as received
    return [[t, s] for t, s, _ in out]


def check(out_dir, data):
    bad = []
    p = os.path.join(out_dir, 'data', 'materials.json')
    if not os.path.exists(p): return ['data/materials.json missing']
    F = json.load(open(p))
    page = os.path.join(ROOT, F['src']['imd'], 'index.html') if not os.path.isabs(F['src']['imd']) else os.path.join(F['src']['imd'], 'index.html')
    # v2 runs the same code
    seg = lambda h, a, b: h[h.find(a):h.find(b, h.find(a))]
    v1 = open(page, encoding='utf8').read(); v2 = open(os.path.join(ROOT, 'dashboards/inventory-movement-v2/index.html'), encoding='utf8').read()
    for a, b in (('/* ===== Raw material coverage ===== */', '/* ===== Trucks and NetSuite status'), ('function toState(', 'function trackAll'), ('function matSection', '/* Trucks tab:'),
                 ('function matDev(', 'function deviationHTML'), ('function deviationHTML(', 'function runLogHTML'), ('function rmLagHTML(', 'function trkHTML')):
        if seg(v1, a, b) != seg(v2, a, b): bad.append(f'IMD v2 code differs from v1 at {a[:30]}: parity against v1 no longer covers v2')
    mans = _mans(F)
    R = reference(page, out_dir, mans)
    if 'error' in R or R.get('errs'): return bad + ['old page reference did not run: ' + str(R.get('error') or R.get('errs'))[:300]]
    R = R['res']
    if R['reg'] != F['reg']: bad.append(f"run list differs from the old page: {R['reg']} vs {F['reg']}")
    if R['global']['scope'] != F['scope']: bad.append(f"runs in the global view differ: {R['global']['scope']} vs {F['scope']}")
    near = lambda a, b: abs((a or 0) - (b or 0)) < 0.01
    n = 0
    for k, X in R['runs'].items():
        mine = F['runs'].get(k)
        if not mine: bad.append(f'run {k} missing'); continue
        if X['anyPlan'] != mine['anyPlan']: bad.append(f'{k}: anyPlan differs')
        if X['unver'] != len(mine['unver']): bad.append(f"{k}: unverified TOs {X['unver']} vs {len(mine['unver'])}")
        if X['off'] != len(mine['off']) or X['offTotal'] != mine['offTotal']: bad.append(f"{k}: ingredients off plan {X['off']} of {X['offTotal']} vs {len(mine['off'])} of {mine['offTotal']}")
        if X['top'] != [x[0] for x in mine['off'][:3]]: bad.append(f"{k}: top ingredients off plan {X['top']} vs {[x[0] for x in mine['off'][:3]]}")
        M = {r['n']: r for r in mine['list']}
        if set(M) != {r['n'] for r in X['list']}: bad.append(f'{k}: ingredient list differs: {sorted(set(M) ^ {r["n"] for r in X["list"]})[:5]}')
        if [r['n'] for r in X['list']] != [r['n'] for r in mine['list']]: bad.append(f'{k}: ingredient order differs from the old page')
        for r in X['list']:
            m = M.get(r['n'])
            if not m: continue
            n += 1
            for f in ('target', 'ord', 'rcv', 'trn', 'pen'):
                if not near(r[f], m[f]): bad.append(f"{k} / {r['n']}: {f} {r[f]} vs {m[f]}")
            if r['flags'] != m['flags']: bad.append(f"{k} / {r['n']}: flags {r['flags']} vs {m['flags']}")
        # held up by material: the rows the old Trucks tab shows for this run (EXT.blocked for the run, then UNIS short items)
        mine_h = [b['id'] for b in F['held']['blocked'] if b['run'] == k] + ['UNIS trucks carrying ' + m['code'] for m in F['held']['short']]
        if R['held'][k] != mine_h: bad.append(f"{k}: held up by material rows {R['held'][k]} vs {mine_h}")
    # global Scorecard "Ingredients off plan" (matDev over scopeKeys)
    off = sorted([o for k in F['scope'] for o in F['runs'][k]['offRaw']], key=lambda x: -abs(x[1]))
    tot = sum(F['runs'][k]['offTotal'] for k in F['scope'])
    G = R['global']
    if [G['off'], G['total'], G['top']] != [len(off), tot, [x[0] for x in off[:3]]]: bad.append(f"global ingredients off plan: old {G['off']} of {G['total']} {G['top']}, ops {len(off)} of {tot} {[x[0] for x in off[:3]]}")
    # manual truck status: the old toState MAN rule vs the module's cov() on the PRE Ops page with the trucks store set
    ops = R.get('ops') or {}
    for k, L in (ops.get('none') or {}).items():
        if [(x['n'], round(x['rcv'], 2), round(x['trn'], 2), round(x['pen'], 2)) for x in L] != [(x['n'], round(x['rcv'], 2), round(x['trn'], 2), round(x['pen'], 2)) for x in F['runs'][k]['list']]:
            bad.append(f'{k}: page coverage without manual statuses differs from the feed')
    moved = 0
    for k, X in R['manRuns'].items():
        mine = {x['n']: x for x in (ops.get('man') or {}).get(k, [])}
        if [r['n'] for r in X['list']] != list(mine): bad.append(f'{k}: with manual statuses, ingredient order differs from the old page'); continue
        for r in X['list']:
            m = mine[r['n']]
            for f in ('rcv', 'trn', 'pen'):
                if not near(r[f], m[f]): bad.append(f"{k} / {r['n']} with manual statuses {mans}: {f} old {r[f]} vs ops {m[f]}")
            if r['flags'] != m['flags']: bad.append(f"{k} / {r['n']} with manual statuses: flags differ")
            o = next(x for x in R['runs'][k]['list'] if x['n'] == r['n'])
            moved += not near(o['trn'], r['trn'])
    if mans and not moved: bad.append(f'manual truck statuses {mans} moved nothing on the old page: pick TOs that test the rule')
    if F.get('lag'):
        import calendar
        L, st = F['lag'], F['lag']['stats']
        mL = lambda m: calendar.month_name[int(m[5:])] + ' ' + m[:4]
        sg = lambda v, d1=False: 'NA' if v is None else ('+' if v > 0 else '') + (f'{v:.1f}' if d1 else str(v))
        jr = lambda x: math.floor(x + .5)
        for f, v in R['lag'].items():
            ms = [m for m in L['months'] if m < L['cur'] and (m + '|' + f) in st]
            if not v['head'] or not ms: continue
            c, pv = st[ms[-1] + '|' + f], (st[ms[-2] + '|' + f] if len(ms) > 1 else None)
            if [mL(c['m']), c['ot'], c['med']] != v['head']: bad.append(f"RM posting lag {f}: old page {v['head']}, ops {[c['m'], c['ot'], c['med']]}")
            mt = []
            for m in L['months']:
                s = st.get(m + '|' + f)
                if not s: continue
                mt.append([mL(m) + ' in progress, not scored', str(s['n'])] + ['–'] * 7 if m == L['cur'] else
                          [mL(m) + (' provisional' if s['prov'] else ''), str(s['n']), f"{s['ot']}%", f"{s['sd']}%", str(s['p20']), str(s['med']), f"{s['avg']:.1f}", str(s['p80']), str(s['p90'])])
            if mt != v['months']: bad.append(f'RM posting lag {f}: month table differs from the old page')
            key = None if f == 'All' else f
            sr = sorted([x for x in L['sites'] if x['n'] >= 5 and (not key or key in x['f'])], key=lambda x: -(x['f'][key][0] if key else x['n']))
            pc = lambda a: f"{jr(100 * a[1] / a[0])}%" if a else '–'
            if [[x['s'], str(x['n']), f"{x['n'] / (90 / 7):.1f}", f"{jr(100 * x['ot'] / x['n'])}%", pc(x['f'].get('TO IF')), pc(x['f'].get('TO IR')), pc(x['f'].get('PO IR'))] for x in sr] != v['sites']:
                bad.append(f'RM posting lag {f}: sites table differs from the old page')
            if pv:
                pm = calendar.month_name[int(pv['m'][5:])]
                exp = [f"Volume {c['n']:,} {sg(c['n'] - pv['n'])} from {pm}'s {pv['n']:,}", f"Within 2 business days {c['ot']}% {sg(c['ot'] - pv['ot'])} pts from {pm}",
                       f"Same day {c['sd']}% {sg(c['sd'] - pv['sd'])} pts from {pm}", f"Median lag {c['med']} d {sg(c['med'] - pv['med'])} from {pm}",
                       f"Average lag {c['avg']:.1f} d {sg(jr((c['avg'] - pv['avg']) * 10) / 10, True)} from {pm}", f"P90 lag {c['p90']} d {sg(c['p90'] - pv['p90'])} from {pm}"]
                if exp != v['kp']: bad.append(f'RM posting lag {f}: tiles differ: old {v["kp"]} vs ops {exp}')
    if not n: bad.append('no ingredient compared')
    return bad
