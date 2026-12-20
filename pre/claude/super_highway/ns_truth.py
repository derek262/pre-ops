"""Build ns_truth.json: per TO, NetSuite items/quantities (TO, IF, IR) and lot numbers.
Usage: python3 ns_truth.py shw.json ns_uom.json ns_ifir_p0.json [ns_ifir_p1.json ...] > ns_truth.json
ns_uom.json    = raw SuiteQL result with columns itemid, uom (TO line units; see RUNBOOK)
ns_ifir_*.json = raw SuiteQL results of the IF/IR + inventoryassignment query (see RUNBOOK)."""
import json, re, sys, collections
shw = json.load(open(sys.argv[1]))
truth = {}
for r in shw['rows']:
    truth[r['to']] = {'origin': r.get('origin'), 'dest': r.get('dest'),
                      'items': {i['name']: {'ordered': i.get('ordered') or 0, 'IF': 0.0, 'IR': 0.0} for i in r.get('items') or []},
                      'lots': {}, 'IF': [], 'IR': []}
uom = {}
for r in json.load(open(sys.argv[2]))['data']:
    uom[r['itemid'].replace(' (Parent)', '')] = r.get('uom')
rows = []
for p in sys.argv[3:]:
    rows += json.load(open(p))['data']
seen = set()
for x in rows:
    to = (x['from_to'] or '').replace('Transfer Order #', '')
    t = truth.setdefault(to, {'origin': None, 'dest': None, 'items': {}, 'lots': {}, 'IF': [], 'IR': []})
    kind = 'IF' if x['type'] == 'ItemShip' else 'IR'
    if x['tranid'] not in t[kind]:
        t[kind].append(x['tranid'])
    item = x['itemid'].replace(' (Parent)', '')
    if x.get('lot'):
        t['lots'][x['lot']] = max(t['lots'].get(x['lot'], 0), abs(x.get('lotqty') or 0))
        il = t['items'].setdefault(item, {'ordered': 0, 'IF': 0.0, 'IR': 0.0}).setdefault('lots', {})
        il[x['lot']] = max(il.get(x['lot'], 0), abs(x.get('lotqty') or 0))
    q = x['quantity'] or 0
    key = (x['tranid'], item, q)
    if q > 0 and key not in seen:
        seen.add(key)
        it = t['items'].setdefault(item, {'ordered': 0, 'IF': 0.0, 'IR': 0.0})
        it[kind] += q
# shw item names may carry no "(Parent)"; merge IF/IR onto matching names
for to, t in truth.items():
    for name in list(t['items']):
        base = name.replace(' (Parent)', '')
        if base != name and base in t['items']:
            for k in ('IF', 'IR'):
                t['items'][name][k] += t['items'][base][k]
            t['items'][name].setdefault('lots', {}).update(t['items'][base].get('lots', {}))
            del t['items'][base]
    for name, it in t['items'].items():
        it['uom'] = uom.get(name.replace(' (Parent)', '')) or (
            'Eaches' if re.match(r'(Gold|BULK|DP-|Frozen|EPG|Heat Seals)', name) else 'Pound')   # NS 12/9: packaging/FG = Eaches, ingredients = Pound
json.dump(truth, sys.stdout, indent=1)
