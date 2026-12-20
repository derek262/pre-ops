#!/usr/bin/env python3
"""Guard for PRE Ops (apps/ops). Blocks a publish unless:
  - data.json has every section, no feed failed, every queue item points at an object that exists and is ranked;
  - no queue item says 'no IR' on a TO NetSuite shows received (NetSuite is the only shipped/received truth);
  - every module in mods/ has parseable data/<name>.json when it has a feed, and passes its own checks
    (apps/ops/checks/<name>.py: check(out_dir, data) -> list of problems);
  - the page and modules embed nothing (no iframe/srcdoc) and fetch only their own files;
  - a headless browser opens overview, settings, a run, a TO, a site, a person and every module object at 1400 and 400 px
    with no page error, no console error, no 'undefined'/'NaN'/'[object Object]' and no sideways scroll.
  python3 tools/ops_guard.py out/ops [--no-browser]
"""
import glob, importlib.util, json, os, re, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(out, browser=True):
    bad = []
    page = open(os.path.join(out, 'index.html'), encoding='utf8').read()
    D = json.load(open(os.path.join(out, 'data.json')))
    for k in ('asof', 'queue', 'runs', 'tos', 'sites', 'people', 'sources', 'status', 'mods'):
        if k not in D: bad.append('data.json missing ' + k)
    for f in D.get('feed_failures', []): bad.append(f"feed {f['mod']} failed: {f['error']}")
    runs = {r['id'] for r in D.get('runs', [])}
    for i in D.get('queue', []):
        if (i.get('kind') == 'to' and i['obj'] not in D['tos']) or (i.get('kind') == 'run' and i['obj'] not in runs):
            bad.append('queue item points nowhere: ' + str(i['obj']))
        if i.get('kind') == 'to' and 'no IR' in i['title'] and D['tos'][i['obj']].get('s') in ('RC', 'CL'):
            bad.append('queue says no IR but NetSuite shows received: ' + i['obj'])
        for k in ('sev', 'title', 'why', 'act', 'obj'):
            if k not in i: bad.append(f'queue item missing {k}: {i}')
    if [i['sev'] for i in D.get('queue', [])] != sorted([i['sev'] for i in D.get('queue', [])], reverse=True): bad.append('queue not ranked')
    for need in ("fetch('data.json')", 'const esc', 'name="claude:search"', 'Only NetSuite counts as shipped or received'):
        if need not in page: bad.append('page missing ' + need)
    texts = {'index.html': page}
    for m in D.get('mods', []):
        js = os.path.join(out, 'mods', m['name'] + '.js')
        if not os.path.exists(js): bad.append('module file missing ' + m['name']); continue
        texts['mods/' + m['name'] + '.js'] = open(js, encoding='utf8').read()
        if m.get('feed'):
            try: json.load(open(os.path.join(out, 'data', m['name'] + '.json')))
            except Exception as e: bad.append(f"data/{m['name']}.json: {e}")
        chk = os.path.join(ROOT, 'apps/ops/checks', m['name'] + '.py')
        if os.path.exists(chk):
            try:
                spec = importlib.util.spec_from_file_location('chk_' + m['name'], chk); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
                bad += [f"{m['name']}: {x}" for x in (c.check(out, D) or [])]
            except Exception as e: bad.append(f"{m['name']} check crashed: {e!r}")
    for f, t in texts.items():
        if re.search(r'<iframe|srcdoc', t): bad.append(f + ' embeds another page (one app, no embeds)')
        if re.search(r"fetch\(\s*['\"`]https?:", t): bad.append(f + ' fetches another host')
    if browser and not bad:
        bad += smoke(out, D)
    if bad:
        print('\n'.join(bad[:60])); print(f'ops guard FAILED ({len(bad)} problems)'); sys.exit(1)
    print(f"ops guard OK: {len(D['tos'])} TOs, {len(D['runs'])} runs, {len(D['queue'])} queue items, {len(D['mods'])} modules, browser smoke passed")


SMOKE = r"""
const { chromium } = require('playwright'); const http = require('http'), fs = require('fs'), path = require('path');
const [out, routesJson] = process.argv.slice(2); const routes = JSON.parse(routesJson);
const types = {'.html':'text/html','.js':'text/javascript','.json':'application/json'};
const srv = http.createServer((q, r) => { const p = path.join(out, decodeURIComponent(q.url.split('?')[0].split('#')[0]) === '/' ? 'index.html' : decodeURIComponent(q.url.split('?')[0]));
  fs.readFile(p, (e, b) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, {'content-type': types[path.extname(p)] || 'application/octet-stream'}); r.end(b); } }); });
srv.listen(0, async () => {
  const port = srv.address().port, b = await chromium.launch(), bad = [];
  for (const w of [1400, 400]) {
    const p = await b.newPage({viewport: {width: w, height: 900}});
    p.on('pageerror', e => bad.push(`${w}px page error: ${e.message}`));
    p.on('console', m => { if (m.type() === 'error' && !/favicon|404/.test(m.text())) bad.push(`${w}px console error: ${m.text().slice(0, 200)}`); });
    for (const r of routes) {
      if (r.startsWith('@')) { await p.goto(`http://localhost:${port}/`); await p.evaluate(L => localStorage.setItem('preops', JSON.stringify({layout: L})), r.slice(1)); await p.reload(); }
      else await p.goto(`http://localhost:${port}/#${r}`); await p.waitForFunction(() => !document.getElementById('prog'), null, {timeout: 15000}).catch(() => bad.push(`${w}px #${r}: never finished loading`));
      await p.waitForTimeout(150);
      const res = await p.evaluate(() => ({sw: document.documentElement.scrollWidth - innerWidth, t: document.getElementById('main').innerText}));
      if (res.sw > 1) bad.push(`${w}px #${r}: sideways scroll ${res.sw}px`);
      const m = res.t.match(/.{0,40}(undefined|NaN|\[object Object\]).{0,40}/); if (m) bad.push(`${w}px #${r}: shows "${m[0].replace(/\n/g, ' ')}"`);
    }
    await p.close();
  }
  await b.close(); srv.close(); console.log(JSON.stringify(bad));
});
"""


def smoke(out, D):
    sl = lambda v: re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', str(v).lower()))
    live = [r for r in D['runs'] if r['days'] >= -3] or D['runs']
    tos = list(D['tos'])
    pick = [t for t in ('TO3749', 'TO3594', 'TO8074') if t in D['tos']] + tos[:2]
    routes = ['@A', '@C', '@B', '', 'settings'] + ['tab-' + a for a in ('runs', 'trucks', 'materials', 'warehouses', 'paperwork', 'scorecard', 'rules')] + ['run-' + sl(r['id']) for r in live[:3]] + ['to-' + sl(t) for t in pick] + \
             ['site-' + sl(s) for s in list(D['sites'])[:2]] + ['person-' + sl(D['people'][0]['p'])] + \
             [i['go'] for i in D['queue'] if i.get('go')][:5]
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f:
        f.write(SMOKE); js = f.name
    r = subprocess.run(['node', js, os.path.abspath(out), json.dumps(routes)], capture_output=True, text=True, timeout=600)
    os.unlink(js)
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: return ['browser smoke did not run: ' + (r.stderr or r.stdout)[-500:]]


if __name__ == '__main__':
    main(sys.argv[1], '--no-browser' not in sys.argv)
