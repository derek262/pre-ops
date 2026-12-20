"""Parity for the `trucks` module: the old pages' own code, run headless on the same day's data, must give the same trucks,
the same card level (act today / watch / delivered / on track), status and Action line, and the same v2 "Truck issues"
(only problem loads) list as data/trucks.json. The old IMD v1 page reads two inputs of the 12/20 refresh wrongly (NSD dates
cut to 10 characters, Owlery API times not ISO); both sides get the same normalized inputs (feeds/trucks.py normalize), so
the comparison is of logic, not of that bug. Also checks the browser classify() (mods/trucks.js) equals the feed's.
"""
import datetime as dt, importlib.util, json, os, re, subprocess, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

OLD = r"""
const { chromium } = require('playwright'); const fs = require('fs');
const [page, patchFile, v2File] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch(), p = await b.newPage({viewport: {width: 1400, height: 900}}), errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + page); await p.waitForTimeout(1500);
  const patch = JSON.parse(fs.readFileSync(patchFile, 'utf8')), v2 = fs.readFileSync(v2File, 'utf8');
  const r = await p.evaluate(([patch, v2]) => {
    for (const [t, d] of Object.entries(patch.NSD)) Object.assign(NSD[t], {ship: d.ship, drop: d.drop, owl: d.owl});
    OWLAPI.loads = patch.OWLAPI.loads; EXT.extra = patch.extra;
    S.M = buildModel(S.csv, S.today || SNAP.today);
    S.tab = 'trucks'; S.mode = 'global'; S.tDest = 'all'; render();
    const cards = [...document.querySelectorAll('.tc')].map(c => ({lvl: (c.className.match(/s-(\w+)/) || [])[1], id: c.querySelector('.to').textContent,
      st: c.querySelector('.t2').childNodes[0].textContent, act: (c.querySelector('.act') || {}).textContent || '', hdl: !!c.querySelector('.hdl'),
      ns: ([...c.children].find(e => /^NetSuite:/.test(e.textContent || '')) || {}).textContent || ''}));
    const nsH = document.getElementById('sec-ns'), nsSub = nsH ? nsH.nextElementSibling.textContent : '';
    const nsTab = nsH && nsH.parentElement.querySelector('#sec-ns ~ .scroll table');
    const ns = nsTab ? [...nsTab.querySelectorAll('tbody tr')].map(r => [...r.children].map(td => td.textContent.trim())) : [];
    const iss = (0, eval)(v2 + ';issuesOf(S.M).map(x => ({id: x.L.id, k: x.k, c: x.c}))');
    const open = (0, eval)(v2 + ';S.M.loads.filter(L => !/^NB-/.test(L.id) && !postedAll(L)).map(L => ({id: L.id, c: catOf(L), st: trkStatus(L)}))');
    return {cards, iss, keys: scopeKeys(S.M), nsSub, ns, open};
  }, [patch, v2]);
  console.log(JSON.stringify({errs, ...r})); await b.close();
})();
"""


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def v2_code():
    """issuesOf and what it calls, copied by script out of the IMD v2 page (catOf, nsOwed, toStat, ...)."""
    s = open(os.path.join(ROOT, 'dashboards/inventory-movement-v2/index.html'), encoding='utf8').read()
    out = []
    for name in ('FC_RE', 'CM_RE', 'NSXT', 'toStat', 'tDone', 'catOf', 'nsOwed', 'issuesOf', 'postedAll', 'poNo', 'trkStatus'):
        m = re.search(r'\n(const|function) ' + name + r'\b', s); i = m.start() + 1
        if m.group(1) == 'const': j = s.index('\n', i); out.append(s[i:j].replace('const ' + name + '=', 'var ' + name + '=', 1)); continue
        else:
            depth, j = 0, s.index('{', i)
            while True:
                depth += {'{': 1, '}': -1}.get(s[j], 0)
                if depth == 0: break
                j += 1
            j += 1
        out.append(s[i:j])
    return '\n'.join(out).replace('S._iss&&S._iss.M===M', 'false').replace('S._iss={M,v:out};', '')


def check(out, D):
    bad = []
    data = json.load(open(os.path.join(out, 'data', 'trucks.json')))
    items = {i['id']: i for i in data['items'] if i.get('live')}   # old global Trucks tab scope; the rest are finished runs (old run mode)
    for i in data['items']:
        for k in ('id', 'k', 'lvl', 'st', 'd'):
            if k not in i: bad.append(f'truck {i.get("id")} missing {k}')
    # 1. the browser classify() == the feed's, with no manual status and with each manual status
    js = os.path.join(out, 'mods', 'trucks.js')
    node = r"""const fs=require('fs');global.window={};const src=fs.readFileSync(process.argv[2],'utf8');const m={exports:{}};new Function('module','window',src)(m,{});
      const F=JSON.parse(fs.readFileSync(process.argv[3],'utf8')),items=F.items;const r={},st={},ns={},tab={};for(const i of items){r[i.id]={};for(const man of [null,'planned','transit','delivered']){const c=m.exports.classify(i,man);r[i.id][man||'none']=[c.st[0],c.lvl,c.why||null]}
        const c=m.exports.classify(i,null);st[i.id]=m.exports.statusCore(i,c,i.d);const n=i.kind==='x'?null:m.exports.nsCalc(i.ns,i.done,null,F.asof);ns[i.id]=n&&n.owed?'NetSuite: '+n.t:''}
      for(const x of F.nsrows.filter(x=>F.keys.includes(x.run))){const c=m.exports.nsCalc(x,x.done,null,F.asof);if((c.needIF||c.needIR)&&!tab[x.to])tab[x.to]=[x.to,x.run,c.needIF&&c.needIR?'IF, then IR':c.needIF?'IF':'IR',c.days,x.ax[0]==='na'?'NA':x.ax[1]]}
      console.log(JSON.stringify({r,st,ns,tab}))"""
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f: f.write(node); nf = f.name
    r = subprocess.run(['node', nf, js, os.path.join(out, 'data', 'trucks.json')], capture_output=True, text=True, timeout=120); os.unlink(nf)
    try:
        J = json.loads(r.stdout.strip().splitlines()[-1]); jsr = J['r']
        feed = _load('feed_trucks_chk', os.path.join(ROOT, 'apps/ops/feeds/trucks.py'))
        for i in data['items']:
            for man in (None, 'planned', 'transit', 'delivered'):
                c = feed.classify(i, man); want = [c['st'][0], c['lvl'], c['why']]
                if jsr[i['id']][man or 'none'] != want: bad.append(f"classify differs JS vs feed for {i['id']} manual={man}: {jsr[i['id']][man or 'none']} vs {want}")
    except Exception as e:
        bad.append('JS classify did not run: ' + repr(e) + ' ' + (r.stderr or '')[-300:])
    # 2. the old IMD v1 Trucks tab and the IMD v2 Truck issues, run on the same normalized inputs
    imd = os.path.join(ROOT, 'out/imd-v1/index.html')
    if not os.path.exists(imd): return bad + ['parity: out/imd-v1/index.html missing, old page not run']
    core = _load('ops_build_chk', os.path.join(ROOT, 'apps/ops/build.py')); feed = _load('feed_trucks_chk2', os.path.join(ROOT, 'apps/ops/feeds/trucks.py'))
    html = open(imd, encoding='utf8').read()
    ctx = {'date': D['asof'], 'T': dt.date.fromisoformat(D['asof']), 'B': core.blocks(html), 'html': html, 'tos': D['tos']}
    N = feed.normalize(ctx)
    with tempfile.TemporaryDirectory() as td:
        pf, vf, jf = (os.path.join(td, x) for x in ('patch.json', 'v2.js', 'old.js'))
        json.dump(N, open(pf, 'w')); open(vf, 'w').write(v2_code()); open(jf, 'w').write(OLD)
        r = subprocess.run(['node', jf, os.path.abspath(imd), pf, vf], capture_output=True, text=True, timeout=300)
    try: old = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: return bad + ['parity: old page did not run: ' + (r.stderr or r.stdout)[-400:]]
    if old['errs']: bad.append('parity: old page errors ' + '; '.join(old['errs'][:3]))
    if old['keys'] != data['keys']: bad.append(f"parity: runs in scope differ {old['keys']} vs {data['keys']}")
    oc = {c['id']: c for c in old['cards']}
    if set(oc) != set(items): bad.append(f'parity: trucks differ, old only {sorted(set(oc) - set(items))}, new only {sorted(set(items) - set(oc))}')
    for k, c in oc.items():
        i = items.get(k)
        if not i: continue
        if c['lvl'] != i['lvl']: bad.append(f"parity {k}: level old {c['lvl']} new {i['lvl']}")
        if not c['st'].startswith(i['st'][0]): bad.append(f"parity {k}: status old '{c['st']}' new '{i['st'][0]}'")
        ow = re.sub(r'^Action:\s*', '', c['act']) or None
        nw = (i.get('note') or {}).get('t') if (i.get('note') or {}).get('k') == 'act' else i['why']
        if not c['hdl'] and ow != nw: bad.append(f"parity {k}: action old '{ow}' new '{nw}'")
        if c['hdl'] != ((i.get('note') or {}).get('k') == 'ok'): bad.append(f'parity {k}: handled flag differs')
        if c['st'].strip() != J['st'].get(k, '').strip(): bad.append(f"parity {k}: status line old '{c['st']}' new '{J['st'].get(k)}'")
        if c['ns'].strip() != J['ns'].get(k, '').strip(): bad.append(f"parity {k}: NetSuite line old '{c['ns']}' new '{J['ns'].get(k)}'")
    # IMD v1 nsSection (NetSuite: IFs and IRs to post) and its same-day logging line
    on = {r[0]: [r[0], r[1], r[2], int(r[4]), r[5]] for r in old['ns']}
    nn = {t: list(x) for t, x in J['tab'].items()}   # old shows NA (reason in its tooltip); new shows the reason
    if set(on) != set(nn): bad.append(f'parity: IF/IR to post differ, old only {sorted(set(on) - set(nn))}, new only {sorted(set(nn) - set(on))}')
    for t in set(on) & set(nn):
        o, n = on[t], nn[t]
        if [o[2], o[3], o[4]] != [n[2], n[3], n[4]]: bad.append(f'parity IF/IR {t}: old {o[2:]} new {n[2:]}')
    L = {'IF': [0, 0], 'IR': [0, 0]}
    for k in data['keys']:
        for t in ('IF', 'IR'): L[t][0] += data['lag'][k][t][0]; L[t][1] += data['lag'][k][t][1]
    f = lambda x: ('%d%%' % round(x[1] / x[0] * 100)) if x[0] else 'NA'
    if f'IF {f(L["IF"])}, IR {f(L["IR"])}' not in old['nsSub']: bad.append(f"parity: same-day logging old '{old['nsSub'][-60:]}' new IF {f(L['IF'])}, IR {f(L['IR'])}")
    # IMD v2 Global trucks: the same open loads (postedAll false), category and tracker status
    oo = sorted((x['id'], x['c'], x['st']) for x in old['open']); no = sorted((x['load'], x['c'], x['st']) for x in data['open'])
    if oo != no: bad.append(f'parity: open trucks differ, old {len(oo)} new {len(no)}; old only {[x for x in oo if x not in no][:4]}, new only {[x for x in no if x not in oo][:4]}')
    oi = sorted((x['id'], x['k'], x['c']) for x in old['iss']); ni = sorted((x['load'], x['k'], x['c']) for x in data['issues'])
    if oi != ni: bad.append(f'parity: v2 truck issues differ, old {len(oi)} new {len(ni)}; old only {[x for x in oi if x not in ni][:5]}, new only {[x for x in ni if x not in oi][:5]}')
    # counts written next to the data so the parity doc can quote them
    lv = lambda L: {k: sum(1 for c in L if c == k) for k in ('bad', 'watch', 'ok', 'idle')}
    json.dump({'old_cards': len(old['cards']), 'old_levels': lv([c['lvl'] for c in old['cards']]), 'new_levels': lv([i['lvl'] for i in items.values()]),
               'old_ifir_rows': len(on), 'new_ifir_rows': len(nn), 'same_day': {'IF': L['IF'], 'IR': L['IR']}, 'old_open': len(oo), 'new_open': len(no),
               'open_by_cat': {c: sum(1 for x in no if x[1] == c) for c in ('pr', 'fc', 'rt', 'po', 'ot')}, 'all_runs_cards': len(data['items']),
               'status_lines_equal': sum(1 for k, c in oc.items() if c['st'].strip() == J['st'].get(k, '').strip()), 'ns_lines_owed': sum(1 for c in oc.values() if c['ns']),
               'old_issues': len(oi), 'new_issues': len(ni), 'old_issue_kinds': {k: sum(1 for x in oi if x[1] == k) for k in sorted({x[1] for x in oi})}},
              open(os.path.join(out, 'data', 'trucks_parity.json'), 'w'))
    return bad
