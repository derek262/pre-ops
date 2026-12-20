#!/usr/bin/env python3
"""Checks for PRE Ops module `logistics` (run by tools/ops_guard.py: check(out_dir, data) -> problems).

  - the checklist items per co-man in data/logistics.json are exactly IMD v1's CHK and CONAME (base page and refreshed page);
  - the code blocks copied from IMD v1 into mods/logistics.js (LGB plan parser + board builder, lgB64, the decrypt
    statements of lgOpen) are byte-identical to the refreshed IMD v1 page;
  - the auto tags (TOs / DNs / IF / IR "n of m") equal the old page's own ckAuto() run in node on the same blocks;
  - the board files beside the page are the repo's ciphertext, unchanged, and no key is in the build;
  - every board link points at a run that exists; every run's due dates are in order.

Refresh the copied blocks after an IMD v1 change:  python3 apps/ops/checks/logistics.py --sync
"""
import glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PAGE = os.path.join(ROOT, 'out/imd-v1/index.html')
BASE = os.path.join(ROOT, 'apps/inventory-movement-v1/index.html')
MOD = os.path.join(ROOT, 'apps/ops/mods/logistics.js')
ENGINE = os.path.join(ROOT, 'apps/inventory-movement-v1/lg/engine-exit.html')
# the board engine's maths (no DOM), copied in this order; each one is a top-level function of lg/engine-exit.html
ENG_FUNCS = ('inp d2 iso nxt isOpen rollOpen arrive lab sh fmt pickable nsShort nsCut eff holdOk stockState trucks tOf truckLines tt '
             'stops isMulti mixOn palOf metrics lnet lgross deliv loadCount arrCount planHash stockBad bestDay ovrOk overrides checks '
             'tstate answered needCheck applyRemote').split()


def blocks(html):
    i = html.index('const LGB=(()=>{'); j = html.index('/* ===== HOME:start', i)
    lgb = html[i:j].rstrip('\n')
    i = html.index('function lgB64'); b64 = html[i:html.index('\n', i)]
    i = html.index('async function lgOpen'); s = html.index('const pt=await crypto.subtle.decrypt', i)
    e = html.index("return JSON.parse(await new Response(ds).text());", s) + len("return JSON.parse(await new Response(ds).text());")
    return {'LGB': lgb, 'B64': b64, 'DEC': html[s:e], 'ENG': eng_block()}


def eng_block():
    """The engine's pure functions (each from its 'function name(' at a line start to the end of its last line), plus the
    WD and DAYS lines they use, joined in one block. Byte-identical text; the module runs them on a board's own data."""
    js = open(ENGINE, encoding='utf8').read(); js = js[js.index('<script'):]
    def take(start):
        i = js.index('\n' + start) + 1; e = i
        while True:
            e = js.index('\n', e + 1)
            if js[e + 1] not in ' \t': return js[i:e]
    return '\n'.join([take('var WD='), take('var DAYS=')] + [take('function %s(' % n) for n in ENG_FUNCS])


def in_module(js):
    out = {}
    for k in ('LGB', 'B64', 'DEC', 'ENG'):
        m = re.search(r'/\* COPIED:start %s[^*]*\*/\n(.*?)\n\s*/\* COPIED:end %s \*/' % (k, k), js, re.S)
        out[k] = m.group(1) if m else None
    return out


def sync():
    html = open(PAGE, encoding='utf8').read(); js = open(MOD, encoding='utf8').read(); b = blocks(html)
    for k, v in b.items():
        js, n = re.subn(r'(/\* COPIED:start %s[^*]*\*/\n)(.*?)(\n\s*/\* COPIED:end %s \*/)' % (k, k), lambda m: m.group(1) + v + m.group(3), js, flags=re.S)
        assert n == 1, k
    open(MOD, 'w', encoding='utf8').write(js); print('synced', ', '.join(b))


def feed_mod():
    import importlib.util
    spec = importlib.util.spec_from_file_location('lgfeed', os.path.join(ROOT, 'apps/ops/feeds/logistics.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


CKNODE = r"""
const fs = require('fs'); const [page, runsJson] = process.argv.slice(2); const h = fs.readFileSync(page, 'utf8');
const lit = name => { const i = h.indexOf('const ' + name + ' = ') + ('const ' + name + ' = ').length; let d = 0, q = null, j = i;
  for (;; j++) { const c = h[j]; if (q) { if (c === '\\') j++; else if (c === q) q = null; continue; } if (c === '"') q = c; else if (c === '{' || c === '[') d++; else if (c === '}' || c === ']') { if (--d === 0) break; } }
  return JSON.parse(h.slice(i, j + 1)); };
const NS = lit('NS'), NSD = lit('NSD'), EXT = lit('EXT');
const grab = (s, e) => { const i = h.indexOf(s); return h.slice(i, h.indexOf(e, i)); };
eval(grab('nsCode=s=>', ';\n').replace(/^/, 'var ') + ';');
eval(grab('const tosOf=', '\n').replace('const ', 'var '));
eval(grab('function ckAuto', 'function checklistHTML'));
const out = {}; for (const k of JSON.parse(runsJson)) { out[k] = {}; for (const t of ['tos', 'dn', 'if', 'ir']) { const a = ckAuto(k, t); if (a) out[k][t] = a; } }
console.log(JSON.stringify(out));
"""


def check(out_dir, data):
    bad = []
    html = open(PAGE, encoding='utf8').read(); fm = feed_mod()
    try: L = json.load(open(os.path.join(out_dir, 'data', 'logistics.json')))
    except Exception as e: return [f'data/logistics.json unreadable: {e}']
    # 1. checklist = CHK on the refreshed page and on the base page
    for name, src in (('refreshed IMD v1', html), ('base IMD v1', open(BASE, encoding='utf8').read())):
        chk, con = fm.chk_from(src)
        if chk != L['chk']: bad.append(f'checklist differs from CHK on the {name} page')
        if con != L['coname']: bad.append(f'co-man names differ from CONAME on the {name} page')
    # 2. copied code is byte-identical
    js = open(os.path.join(out_dir, 'mods', 'logistics.js'), encoding='utf8').read()
    want, have = blocks(html), in_module(js)
    for k in want:
        if have[k] != want[k]: bad.append(f'copied block {k} differs from the IMD v1 page / board engine (run checks/logistics.py --sync)')
    # 3. auto tags = the old page's ckAuto() on the same blocks
    if shutil.which('node'):
        with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f: f.write(CKNODE); p = f.name
        try:
            r = subprocess.run(['node', p, PAGE, json.dumps(list(L['runs']))], capture_output=True, text=True, timeout=120)
            old = json.loads(r.stdout.strip().splitlines()[-1])
            for k, v in L['runs'].items():
                for t, a in v['auto'].items():
                    o = old.get(k, {}).get(t)
                    if not o or o['ok'] != a['ok'] or o['t'] != a['t']: bad.append(f'auto tag {k} {t}: PRE Ops "{a["t"]}" vs IMD v1 "{(o or {}).get("t")}"')
                for t in old.get(k, {}):
                    if t not in v['auto'] and any(len(i) > 3 and i[3] == t for g in L['chk'].get(v['coman'], []) for i in g[1]):
                        bad.append(f'auto tag {k} {t} missing')
        except Exception as e: bad.append(f'ckAuto parity did not run: {e!r}')
        finally: os.unlink(p)
    # 4. ciphertext only, unchanged; no key anywhere in the build
    for f in L['files']:
        a, b = os.path.join(out_dir, 'x', f), os.path.join(ROOT, 'apps/inventory-movement-v1/x', f)
        if not os.path.exists(a): bad.append('board file not shipped: x/' + f); continue
        if hashlib.sha256(open(a, 'rb').read()).digest() != hashlib.sha256(open(b, 'rb').read()).digest(): bad.append('board file changed: x/' + f)
        o = json.load(open(a))
        if set(o) != {'v', 'iv', 'ct'}: bad.append('board file is not ciphertext: x/' + f)
    txt = open(os.path.join(out_dir, 'data', 'logistics.json'), encoding='utf8').read()
    if re.search(r'"key"\s*:', txt): bad.append('data/logistics.json carries a key')
    # 5. links and dates
    runs = {r['id'] for r in data.get('runs', [])}
    for b in L['boards']:
        for r in b.get('runs', []):
            if r not in runs: bad.append(f'board {b["id"]} links to missing run {r}')
    for k, v in L['runs'].items():
        d = v.get('due')
        if d and not (d['before'] < d['moving'] < d['ir']): bad.append(f'due dates out of order for {k}')
    return bad


if __name__ == '__main__':
    if '--sync' in sys.argv: sync()
    else:
        out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'out/ops-logistics')
        p = check(out, json.load(open(os.path.join(out, 'data.json')))); print('\n'.join(p) or 'logistics checks OK')
