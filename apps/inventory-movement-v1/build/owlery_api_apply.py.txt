"""Apply Owlery API loads (owlery_api_<date>.csv, 6am-report column order) to the dashboard:
OWLAPI block (per order: load, status, carrier, pickup/delivery scheduled + actual), NSD ship/drop/owl,
and vendor extra trucks (EXT.extra pu/dr/drT/fixed status). usage: python3 owlery_api_apply.py in.html api.csv asof out.html"""
import csv, json, re, sys
src, apif, asof, out = sys.argv[1:5]
s = open(src).read()
def blk(name):
    m = re.search(r'const ' + name + r' = ', s); o, e = json.JSONDecoder().raw_decode(s[m.end():]); return o, m.end(), m.end() + e
rows = [r for r in csv.reader(open(apif)) if r]
A = {}
for r in rows:
    k, _, refs, car, load, st, pl, ps, pa, dl, ds, da = (r + [''] * 12)[:12]
    A[k] = {'load': load, 'status': st, 'carrier': car, 'pu': {'loc': pl, 'sch': ps, 'act': pa}, 'dr': {'loc': dl, 'sch': ds, 'act': da}}
d = lambda v: v[:10] if v else None
NSD, a, b = blk('NSD')
for k, x in A.items():
    n = NSD.get(k)
    if not n: continue
    n['ship'] = d(x['pu']['act']) or d(x['pu']['sch']) or n['ship']
    if x['dr']['act']:
        n['drop'] = n['owl'] = d(x['dr']['act'])
    elif x['dr']['sch']:
        n['drop'] = d(x['dr']['sch'])
s = s[:a] + json.dumps(NSD) + s[b:]
EXT, a, b = blk('EXT')
for e in EXT.get('extra', []):
    x = A.get(e['id'])
    if not x: continue
    e['pu'] = d(x['pu']['act']) or d(x['pu']['sch']) or e['pu']
    e['dr'] = d(x['dr']['act']) or d(x['dr']['sch']) or e['dr']
    t = (x['dr']['sch'] or '')[11:16]
    if t: e['drT'] = t
    if x['status'] in ('Delivered', 'Invoiced'): e['fixed'] = ['Delivered', 'good']
    elif x['status'] == 'InProgress' or x['pu']['act']: e['fixed'] = ['In transit', 'sky']
    else: e.pop('fixed', None)
s = s[:a] + json.dumps(EXT) + s[b:]
blob = 'const OWLAPI = ' + json.dumps({'asof': asof, 'loads': A}) + ';\n'
if 'const OWLAPI = ' in s:
    i = s.index('const OWLAPI = '); j = s.index(';\n', i) + 2; s = s[:i] + blob + s[j:]
else:
    i = s.index('const NSD = '); s = s[:i] + blob + s[i:]
open(out, 'w').write(s)
print(len(A), 'orders applied')
