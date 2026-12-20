#!/usr/bin/env python3
"""Geneva Transport status emails -> Inventory Movement Dashboard (Derek 12/8 comment on TO5312: "for loads run by
Geneva, digest the update from email since it happens and Geneva sends an email").
Geneva dispatches through Rose Rocket: notifications@roserocket.com, subject "Update: Order # GNVH-MBID-<n>",
one email per event (picked up, delivered). Body summary has PO # (= TO), Status, Pickup Location/Time,
Delivery Location/Time (CST), Freight ... / <n> Pallet / ....

  python3 geneva_apply.py <dashboard.html> <emails.json> <out.html>
emails.json = [{"date": "<email ISO time>", "body": "<plain text body>"}, ...]  (Gmail get_thread PLAIN_TEXT, every
message). Merges into the GENEVA block (latest email per TO wins; an actual time is never erased) and installs the
engine hooks if missing (idempotent): toState counts a Geneva pickup as picked up and a Geneva delivery as delivered,
like Owlery actuals; truck cards show a "Geneva:" line under the Owlery line."""
import json, re, sys
from datetime import datetime

src, ej, out = sys.argv[1:4]
s = open(src, encoding='utf8').read()
emails = json.load(open(ej))

MON = {m: i for i, m in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'], 1)}
def t(x):  # "Tuesday, Dec 8, 2026 @ 08:39 (CST)" -> "2026-12-08T08:39"
    m = re.search(r'(\w{3}) (\d{1,2}), (\d{4}) @ (\d{2}:\d{2})', x or '')
    return f"{m.group(3)}-{MON[m.group(1)]:02d}-{int(m.group(2)):02d}T{m.group(4)}" if m else None
def fld(b, name):
    m = re.search(r'\*' + re.escape(name) + r'\*?:?\*?\s*([^|\n]*)', b)
    return m.group(1).strip(' *') if m else ''

def parse(b):
    po = fld(b, 'PO #'); order = fld(b, 'Order #:') or fld(b, 'Order #')
    status = fld(b, 'Status:')
    pu = re.search(r'\*Pickup\* Location: (.*?) Time: (.*?)(?: - (.*?))? \|', b)
    dr = re.search(r'\*Delivery\* Location: (.*?) Time: (.*?)(?: - (.*?))? \|', b)
    plt = re.search(r'/ (\d+) (?:Pallet|Skid)', b)
    ev = 'delivered' if 'has been delivered' in b else 'picked up' if 'has been picked up' in b else (status or '').lower()
    if not po: return None
    r = {'order': order.split()[0] if order else '', 'po': po.split()[0], 'event': ev,
         'pu': {'loc': pu.group(1) if pu else '', 't': t(pu.group(2)) if pu else None},
         'dr': {'loc': dr.group(1) if dr else '', 't': t(dr.group(2)) if dr else None, 'ranged': bool(dr and dr.group(3))},
         'plt': int(plt.group(1)) if plt else None}
    return r

m = re.search(r'/\* GENEVA:start \*/const GENEVA = (\{.*?\});/\* GENEVA:end \*/', s, re.S)
G = json.loads(m.group(1)) if m else {'asof': None, 'src': 'Geneva Transport status emails (Rose Rocket)', 'loads': {}}
for e in sorted(emails, key=lambda e: e['date']):
    p = parse(e['body'])
    if not p: continue
    cur = G['loads'].get(p['po'], {'order': p['order'], 'status': None, 'pu': {'loc': '', 'act': None}, 'dr': {'loc': '', 'sch': None, 'act': None}, 'plt': None, 'email': None})
    cur['order'] = p['order'] or cur['order']; cur['plt'] = p['plt'] or cur['plt']
    cur['pu']['loc'] = p['pu']['loc'] or cur['pu']['loc']; cur['dr']['loc'] = p['dr']['loc'] or cur['dr']['loc']
    if p['event'] in ('picked up', 'delivered', 'in-transit') and p['pu']['t']:
        cur['pu']['act'] = p['pu']['t']
    if p['event'] == 'delivered':
        cur['dr']['act'] = p['dr']['t']; cur['status'] = 'Delivered'
    else:
        if p['dr']['t'] and not cur['dr']['act']: cur['dr']['sch'] = p['dr']['t']
        if cur['status'] != 'Delivered': cur['status'] = 'In transit' if cur['pu']['act'] else 'Booked'
    cur['email'] = e['date'][:16]
    G['loads'][p['po']] = cur
G['asof'] = max([G.get('asof') or ''] + [e['date'][:16] for e in emails]) or None
blk = '/* GENEVA:start */const GENEVA = ' + json.dumps(G, separators=(',', ':')) + ';/* GENEVA:end */'
if m:
    s = s[:m.start()] + blk + s[m.end():]
else:
    i = s.find('const OWLAPI = '); j = s.find('{', i)
    _, end = json.JSONDecoder().raw_decode(s[j:]); k = s.find(';', j + end) + 1
    s = s[:k] + '\n' + blk + s[k:]

def rep(old, new):
    global s
    if new in s: return
    if old not in s: sys.exit('NOT FOUND: ' + old[:80])
    s = s.replace(old, new, 1)
# engine hooks
rep("const oa=(typeof OWLAPI!=='undefined'&&OWLAPI.loads[to])||null,oaDone=!!oa&&(oa.status==='Delivered'||oa.status==='Invoiced'||!!oa.dr.act);",
    "const oa=(typeof OWLAPI!=='undefined'&&OWLAPI.loads[to])||null,oaDone=!!oa&&(oa.status==='Delivered'||oa.status==='Invoiced'||!!oa.dr.act);\n  const gv=(typeof GENEVA!=='undefined'&&GENEVA.loads[to])||null,gvDone=!!gv&&(gv.status==='Delivered'||!!gv.dr.act);  /* Geneva status emails (Derek 12/8) */")
rep("||!!(oa&&(oa.status==='InProgress'||oaDone||!!oa.pu.act));",
    "||!!(oa&&(oa.status==='InProgress'||oaDone||!!oa.pu.act))||!!(gv&&(gvDone||!!gv.pu.act));")
rep("let dropped=!!(L&&L.status==='Delivered')||owlPast||oaDone;",
    "let dropped=!!(L&&L.status==='Delivered')||owlPast||oaDone||gvDone;")
rep("const pickD=d.ship,dropD=d.owl||(L&&L.dN.d)||d.drop||d.ship;",
    "const pickD=(gv&&gv.pu.act&&gv.pu.act.slice(0,10))||d.ship,dropD=d.owl||(gv&&gv.dr.act&&gv.dr.act.slice(0,10))||(L&&L.dN.d)||d.drop||d.ship;")
rep("const rowStateSrc=r=>{const L=r.L,s=r.s;\n",
    "const rowStateSrc=r=>{const L=r.L,s=r.s;\n  {const g=(typeof GENEVA!=='undefined'&&GENEVA.loads[r.to])||null;if(g&&!(L&&(L.cls==='nsdone'||L.cls==='delivered'))){if(g.status==='Delivered'||g.dr.act)return ['Delivered','good'];if(g.pu.act)return ['In transit','sky']}}  /* Geneva status emails win over a stale Owlery row */\n")
rep("/* NetSuite Super Highway docs (shipper/receiver documents only;",
    "/* Geneva Transport status emails (Rose Rocket), Derek 12/8 */\nfunction gvLine(to){const g=(typeof GENEVA!=='undefined'&&GENEVA.loads[to])||null;if(!g)return '';\n  const t=v=>v?fmt(v.slice(0,10))+(v.length>10?' '+v.slice(11,16):''):'';\n  const pu=g.pu.act?'picked up '+t(g.pu.act):'',dr=g.dr.act?'delivered '+t(g.dr.act):(g.dr.sch?'delivers '+t(g.dr.sch):'');\n  return `<span class=\"t3\" title=\"Geneva email ${esc(g.order||'')} · ${esc(g.email||'')} CT\">Geneva: <b>${esc(g.status||'')}</b>${pu?' · '+esc(pu):''}${dr?' · '+esc(dr):''}${g.plt?' · '+g.plt+' plt':''}</span>`}\n/* NetSuite Super Highway docs (shipper/receiver documents only;")
n = s.count('${owlLine(r.to)}')
s = s.replace('${owlLine(r.to)}', '${owlLine(r.to)}${gvLine(r.to)}') if '${gvLine(r.to)}' not in s else s
print('cards hooked:', n)
open(out, 'w', encoding='utf8').write(s)
print('GENEVA loads:', {k: (v['status'], v['pu']['act'], v['dr']['act'] or v['dr']['sch']) for k, v in G['loads'].items()})
