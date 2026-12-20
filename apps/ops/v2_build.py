#!/usr/bin/env python3
"""PRE Ops = Inventory Movement v2, exactly as Derek had it (Derek 12/20), refreshed and extended.

1. Join the verified v2 copy (dashboards/inventory-movement-v2, byte-identical to the live v2).
2. Refresh its data: copy today's blocks from the guarded IMD v1 build (same feeds, same shapes),
   plus the run registry (RULES.runs). v2-only feeds (UNISFC, CAL, GENEVA, LAGX, DOCX, NSX) stay as v2 has them.
3. Add PRE Ops features on top of v2's page code (apps/ops/v2/*.js|css), each at a fixed anchor.
4. Split back to index.html + data/*.json with v2's registry, and copy v2's lg/, sh/, x/, build/.
Usage: python3 apps/ops/v2_build.py --v1 out/imd-v1/index.html --out out/ops
"""
import argparse, json, os, re, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
V2 = os.path.join(ROOT, 'dashboards/inventory-movement-v2')
HERE = os.path.join(ROOT, 'apps/ops/v2')
FROM_V1 = ['NS', 'NSASOF', 'NSD', 'DOCK', 'TRK', 'OWLAPI', 'SNAP', 'BASE', 'EXT', 'MAILEV', 'RMLAG', 'OWNERS_TBL']


def block(s, name):
    m = re.search(r'(?<![\w$.])(?:const|let|var)\s+' + name + r'\s*=\s*(?=[\[{"])', s)
    if not m: raise SystemExit(f'block {name} not found')
    _, end = json.JSONDecoder().raw_decode(s, m.end())
    return m.end(), end


def js_obj_end(s, i):  # s[i] == '{'; skip strings, template strings and comments
    depth, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in '"\'`':
            q = c; i += 1
            while s[i] != q: i += 2 if s[i] == '\\' else 1
        elif s.startswith('//', i): i = s.index('\n', i)
        elif s.startswith('/*', i): i = s.index('*/', i) + 1
        elif c == '{': depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0: return i + 1
        i += 1
    raise SystemExit('unbalanced object')


def runs_span(s):
    r = s.index('const RULES'); i = s.index('runs:', r); i = s.index('{', i)
    return i, js_obj_end(s, i)


def patch(s, anchor, new, where='before'):
    if s.count(anchor) != 1: raise SystemExit(f'anchor not unique/found: {anchor[:60]}')
    return s.replace(anchor, new + anchor if where == 'before' else anchor + new)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--v1', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--work', default=os.path.join(ROOT, 'out/ops-work')); a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True); joined = os.path.join(a.work, 'joined.html')
    subprocess.run([sys.executable, os.path.join(ROOT, 'tools/imd_join.py'), V2, joined], check=True)
    s, v1 = open(joined).read(), open(a.v1).read()
    for n in FROM_V1:  # back to front is not needed: each replace re-finds its block
        i, j = block(s, n); p, q = block(v1, n); s = s[:i] + v1[p:q] + s[j:]
    i, j = runs_span(s); p, q = runs_span(v1); s = s[:i] + v1[p:q] + s[j:]
    # features on top of v2
    css = open(os.path.join(HERE, 'timeline.css')).read()
    k = s.index('</style>', s.index('--royal:'))
    s = s[:k] + css + s[k:]
    s = patch(s, '/* GKPI:start', open(os.path.join(HERE, 'timeline.js')).read() + '\n')
    s = patch(s, "h+=`<h2>${S.mode==='global'?'Production runs':esc(S.run)}</h2>`;", "if(S.mode==='global')h+=runTimeline(M,RS);\n  ")
    s = patch(s, "  h+=gKpis(M);", "  h+=runTimeline(M,allRunKeys().filter(k=>{const b=buildOf(k);return b&&b>=add(M.T,-7)}).map(k=>({k})));\n")
    open(joined, 'w').write(s)
    if os.path.exists(a.out): shutil.rmtree(a.out)
    subprocess.run([sys.executable, os.path.join(ROOT, 'tools/imd_split.py'), joined, a.out, '--registry', os.path.join(V2, 'data/_registry.json')], check=True)
    for d in ('lg', 'sh', 'x', 'build'):
        shutil.copytree(os.path.join(V2, d), os.path.join(a.out, d), dirs_exist_ok=True)
    files = sorted(os.path.relpath(os.path.join(dp, f), a.out) for dp, _, fs in os.walk(a.out) for f in fs)
    open(os.path.join(a.out, 'files.txt'), 'w').write('\n'.join(f for f in files if f != 'files.txt') + '\n')
    print(json.dumps({'out': a.out, 'files': len(files), 'refreshed': FROM_V1 + ['RULES.runs']}))


if __name__ == '__main__':
    main()
