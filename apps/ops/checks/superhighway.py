"""Guard checks for the superhighway module (run by tools/ops_guard.py).

1. The feed carries the same Super Highway board the old page reads (same as-of, every TO, every slot unchanged).
2. Every line inside the module's SH:copy block is still verbatim in apps/super-highway/index.html.
3. Parity on the same shw.json: the old page's own script (run headless in node) and the module give the same
   per-TO slot status (cls), timing bucket, open business days and completeness, the same four headline tiles, the same
   completeness-and-timing row per site, and the same site request drafts (subject and body).
4. The paperwork queue items are exactly the TOs the old page lists as missing past due (defaults: 30 days, RoadTex hidden),
   plus the TOs with a BAD document.
"""
import json, os, re, subprocess, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

HARNESS = r"""
const vm = require('vm'), fs = require('fs');
const [oldPage, shwFile, modFile, feedFile, dataFile] = process.argv.slice(2);
const html = fs.readFileSync(oldPage, 'utf8');
const script = html.slice(html.indexOf('<script>\nlet D =') + 8, html.lastIndexOf('</script>'));
const sink = () => ({innerHTML: '', textContent: '', value: '', onclick: null, addEventListener() {}, dataset: {}});
const els = {};
const ctxOld = {console, URLSearchParams, encodeURIComponent, Date, Math, JSON, Promise, setTimeout, clearTimeout,
  document: {querySelector: s => (els[s] ??= sink()), addEventListener() {}, documentElement: {dataset: {}}},
  localStorage: {getItem: () => null, setItem() {}}, matchMedia: () => ({matches: false}), fetch: () => new Promise(() => {}), alert() {}};
ctxOld.window = ctxOld; vm.createContext(ctxOld); vm.runInContext(script, ctxOld);
ctxOld.__shw = JSON.parse(fs.readFileSync(shwFile, 'utf8'));
const old = vm.runInContext(`D = __shw; fWin = '30'; fg = false; q = '';
  renderTop();
  const per = {}; for (const t of D.docsets) per[t.to] = {s: slotsOf(t).map(x => [x.slot, cls(x), ageBucket(x), x.open ?? null, x.lag ?? null]), done: slotsOf(t).every(x => x.have), scope: !!t.scope};
  const miss = [...new Set(allSlots().filter(x => cls(x) === 'missing').map(x => x.t.to))].sort();
  const locs = [...new Set(allSlots().map(x => x.loc))];
  const drafts = {}; for (const l of locs) { const u = draftUrl(l); if (u) { const p = new URLSearchParams(u.split('?')[1]); drafts[l] = [p.get('su'), p.get('body')]; } }
  const sets_ = {}; for (const s of ['open','ready','flagged','incomplete','archived','all']) { fSet = s; sets_[s] = +((viewOnfile().match(/(\\d+) TOs/) || [])[1]); }
  fSet = 'ready'; const readyTOs = sets().filter(t => slotsOf(t).length && ready(t)).map(t => t.to).sort();
  fSet = 'open'; const ages = {}; for (const a of ['same','l12','l3','m01','m25','m5']) { fAge = a; ages[a] = +((viewOnfile().match(/(\\d+) TOs/) || [])[1]); } fAge = 'all';
  const locTiles = {}; for (const l of locs) { fLoc = l; renderTop(); const m = document.querySelector('#tiles').innerHTML.replace(/<[^>]+>/g, ' ').match(/(\\d+) of (\\d+) delivered TOs/); locTiles[l] = m ? [+m[1], +m[2]] : null; } fLoc = 'all'; renderTop();
  const pending = +((viewPending().match(/(\\d+) TOs booked/) || [])[1]);
  ({tiles: document.querySelector('#tiles').innerHTML, complete: viewComplete(), per, miss, drafts, sets: sets_, readyTOs, ages, pending, locTiles})`, ctxOld);
// the module, in a stub of the PRE Ops core
let mod = null; const feed = JSON.parse(fs.readFileSync(feedFile, 'utf8')), data = JSON.parse(fs.readFileSync(dataFile, 'utf8'));
const OPS = {register: m => { mod = m; }, feed: () => feed, store: () => ({get: () => undefined, set: async () => {}, all: () => ({}), on() {}, shared: () => false}),
  inScope: () => true, D: data, asof: data.asof, esc: v => String(v ?? ''), fd: v => v, n0: v => String(v), slug: v => String(v).toLowerCase(),
  toLink: t => t, runLink: r => r, siteLink: s => s, personLink: p => p, link: (a, b) => b, nameOf: () => 'Someone', canWrite: async () => false, redraw() {}, SITE: {}};
const ctxNew = {console, URLSearchParams, encodeURIComponent, Date, Math, JSON, Promise, Proxy, setTimeout, clearTimeout,
  localStorage: {getItem: () => null, setItem() {}}, document: {getElementById: () => null}};
ctxNew.window = ctxNew; ctxNew.window.OPS = OPS; vm.createContext(ctxNew); vm.runInContext(fs.readFileSync(modFile, 'utf8'), ctxNew);
const C = mod._calc;
const per = {}; for (const t of feed.docsets) per[t.to] = {s: C.slotsOf(t).map(x => [x.slot, C.cls(x), C.ageBucket(x), x.open ?? null, x.lag ?? null]), done: C.slotsOf(t).every(x => x.have), scope: !!t.scope};
const locs = [...new Set(C.allSlots().map(x => x.loc))];
const drafts = {}; for (const l of locs) { const u = C.draftUrl(l); if (u) { const p = new URLSearchParams(u.split('?')[1]); drafts[l] = [p.get('su'), p.get('body')]; } }
const sr = C.siteRows();
const sets_ = {open: C.listFor('').length, ready: C.listFor('ready').length, flagged: C.listFor('flagged').length, incomplete: C.listFor('incomplete').length, archived: C.listFor('archived').length, all: C.sets().filter(t => C.slotsOf(t).length).length};
const readyTOs = C.listFor('ready').map(t => t.to).sort(), noKinds = Object.fromEntries(old.readyTOs.map(to => [to, C.kindsOf(C.BY[to]).length]));
const locTiles = {}; for (const l of Object.keys(old.locTiles)) { const s = C.siteSets([l]); locTiles[l] = [s.Td.length, s.T.length]; }
const ages = {}; for (const a of ['same','l12','l3','m01','m25','m5']) ages[a] = C.listFor(a).length;
console.log(JSON.stringify({old, neu: {locTiles, sets: sets_, readyTOs, noKinds, ages, pending: C.pendingFor().length, tiles: C.tiles(), per, drafts, rows: sr.rows.map(r => ({l: r.l, missing: r.missing, have: r.have, n: r.n, ontime: r.ontime, timed: r.timed, avg: r.avg, pl: [r.pl.have, r.pl.n, r.pl.missing], rc: [r.rc.have, r.rc.n, r.rc.missing]})), all: sr.all}}));
"""


def strip_tags(h):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h)).strip()


def check(out, data):
    bad = []
    fp = os.path.join(out, 'data', 'superhighway.json')
    if not os.path.exists(fp): return ['data/superhighway.json missing']
    feed = json.load(open(fp))
    shw_path = os.path.join(ROOT, 'apps/super-highway/shw.json')
    shw = json.load(open(shw_path))
    if feed.get('missing'): return ['feed says: ' + feed['missing']]
    if feed.get('asof') != shw.get('asof'): bad.append(f"as-of differs: feed {feed.get('asof')} vs page {shw.get('asof')}")
    if len(feed.get('docsets') or []) != len(shw['docsets']): bad.append('docset count differs from shw.json')
    strip = lambda v: {k: strip(x) for k, x in v.items() if x is not None and k != '_h'} if isinstance(v, dict) else [strip(x) for x in v] if isinstance(v, list) else v
    by = {t['to']: t for t in feed.get('docsets') or []}
    for t in shw['docsets']:
        if strip(t['slots']) != by.get(t['to'], {}).get('slots'): bad.append(t['to'] + ': slots differ from shw.json'); break

    # copied code is still the page's code
    js = open(os.path.join(ROOT, 'apps/ops/mods/superhighway.js'), encoding='utf8').read()
    page = open(os.path.join(ROOT, 'apps/super-highway/index.html'), encoding='utf8').read()
    blk = js[js.find('/* SH:copy begin'):js.find('/* SH:copy end */')]
    plines = set(page.split('\n'))
    n = 0
    for ln in blk.split('\n')[1:]:
        if not ln.strip() or 'wrapper (not copied)' in ln or ln.strip() in ('return {R, A, pc};', '}'): continue
        n += 1
        if ln not in plines: bad.append('copied line drifted from the old page: ' + ln[:90])
    if n < 60: bad.append(f'copy block too short ({n} lines)')

    # parity: old page script vs module on the same shw.json
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f:
        f.write(HARNESS); h = f.name
    try:
        r = subprocess.run(['node', h, os.path.join(ROOT, 'apps/super-highway/index.html'), shw_path, os.path.join(out, 'mods', 'superhighway.js'), fp, os.path.join(out, 'data.json')],
                           capture_output=True, text=True, timeout=120)
        res = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception as e:
        return bad + ['parity harness did not run: ' + repr(e)[:200] + ' ' + (r.stderr[-400:] if 'r' in dir() else '')]
    finally:
        os.unlink(h)
    old, neu = res['old'], res['neu']
    diff = [t for t in old['per'] if old['per'][t] != neu['per'].get(t)]
    if diff: bad.append(f'{len(diff)} TOs differ in slot status/aging/completeness, e.g. {diff[0]}: {old["per"][diff[0]]} vs {neu["per"].get(diff[0])}')
    k = neu['tiles']; tt = strip_tags(old['tiles'])
    want = [f"{k['have']} of {k['n']} documents on file", f"{k['on']} of {k['timed']} received within", f"{k['done']} of {k['T']} delivered TOs",
            f"Missing, past due {k['pd']}"]
    if k['n']: want.append(f"Completeness {round(100 * k['have'] / k['n'])}%")
    for w in want:
        if w not in tt: bad.append(f'tile differs from the old page: wanted "{w}" in "{tt[:300]}"')
    ct = strip_tags(old['complete'])
    for row in neu['rows']:
        pl, rc = row['pl'], row['rc']
        frag = f"{row['l']} {row['missing']}"
        if frag not in ct: bad.append(f"site row differs: {frag}")
        for s, v in (('pl', pl), ('rc', rc)):
            if v[1] and f"{v[0]}/{v[1]}" not in ct: bad.append(f"site {row['l']} {s} {v[0]}/{v[1]} not in the old table")
    a = neu['all']
    if f"All sites {a['missing']}" not in ct: bad.append('All sites missing count differs')
    if a['n'] and f"{a['have']}/{a['n']}" not in ct: bad.append('All sites completeness differs')
    if old['drafts'] != neu['drafts']: bad.append('site request drafts differ: ' + ', '.join(sorted(set(old['drafts']) ^ set(neu['drafts'])) or [l for l in old['drafts'] if old['drafts'][l] != neu['drafts'].get(l)]))

    # Documents by TO views (old fSet / fAge selects) and the pending list: same TO counts as the old page
    for k in ('open', 'flagged', 'incomplete', 'archived', 'all'):
        if old['sets'][k] != neu['sets'][k]: bad.append(f"Documents by TO '{k}': old {old['sets'][k]} TOs vs module {neu['sets'][k]}")
    extra = sorted(set(neu['readyTOs']) - set(old['readyTOs']))
    gone = [t for t in old['readyTOs'] if t not in neu['readyTOs'] and neu['noKinds'].get(t)]
    if extra or gone: bad.append(f"ready to push differs: module adds {extra}, drops {gone} (only TOs NetSuite already has today may drop)")
    for a, v in old['ages'].items():
        if v != neu['ages'][a]: bad.append(f"timing bucket '{a}': old {v} TOs vs module {neu['ages'][a]}")
    lt = [l for l in old['locTiles'] if old['locTiles'][l] != neu['locTiles'].get(l)]
    if lt: bad.append(f"complete TO sets per location differ from the old tiles: {lt[:5]}")
    if len(old['locTiles']) < 10: bad.append('location tiles not compared')
    if old['pending'] != neu['pending']: bad.append(f"booked or in transit: old {old['pending']} vs module {neu['pending']}")

    # queue: missing items = the old page's missing TOs (scope lanes, 30 days); BAD docs queued
    q = [i for i in data.get('queue', []) if i.get('group') == 'paperwork']
    qm = sorted({i['obj'] for i in q if ' missing, ' in i['title']})
    if qm != old['miss']: bad.append(f"paperwork queue differs from the old missing board: {sorted(set(qm) ^ set(old['miss']))[:8]}")
    qb = sorted({i['obj'] for i in q if i['title'].endswith(' on file')})
    wb = sorted({t['to'] for t in shw['docsets'] if t.get('scope') and any(f.get('v') == 'BAD' for f in (t.get('recon') or {}).get('flags', []))})
    if qb != wb: bad.append('BAD document queue items differ from the board flags')
    for i in q:
        if i.get('kind') == 'other' and not i.get('go', '').startswith('shto-'): bad.append('paperwork item without a route: ' + i['obj'])
    return bad
