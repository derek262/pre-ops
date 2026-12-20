#!/usr/bin/env python3
"""Refresh the Production Readiness Dashboard data blocks in place.

Usage:
  python3 refresh_dashboard.py --html Production_Readiness_Dashboard_v4.html \
      --csv All-loads-YYYY-MM-DD.csv --asof YYYY-MM-DD \
      --headers headers.json --lines lines.json --docs docs.json \
      --runmap runmap.json [--plan plan_totals.json] --out OUT.html [--fragment OUT_fragment.html]

Inputs (JSON arrays of NetSuite SuiteQL rows, the "data" field of the connector result):
  headers: tranid,status,trandate,memo          (TrnfrOrd)
  lines:   tranid,item_name,quantity,quantityshiprecv
  docs:    tranid,type,trandate,createddate,from_to   (ItemShip/ItemRcpt, from_to = 'Transfer Order #TOnnnn')
runmap.json: {"runs":{"RUN KEY":{"memo_re":"regex","coman":"ASMB","build":"YYYY-MM-DD","dropDead":"YYYY-MM-DD"}},"keep_tags":true}
plan_totals.json (optional): {"RUN KEY":{"Ingredient name":qty,...}}  (ingredient totals from Paul's plan)
Only the data blocks change: SNAP, NS, NSD, NSASOF, BASE.req, RULES.runs. The engine and views are untouched.
"""
import argparse,json,re,csv,io,collections
ap=argparse.ArgumentParser()
for a in ['html','csv','asof','headers','lines','docs','runmap','out']:ap.add_argument('--'+a,required=True)
ap.add_argument('--plan');ap.add_argument('--ship');ap.add_argument('--fragment')
A=ap.parse_args()
TOKEY=r'(?:TO\d+|TH PO #\d{6}(?:-[A-Z]+)?|PO # 14\d{4}(?:-\d)?)'   # + Hershey TOs named by Hershey PO (added 12/3 for HS 12/7)   # TO numbers, plus Turkey Hill TOs whose number is the THPO (added 12/2 for LT5099/LT5100)
html=open(A.html,encoding='utf-8').read()
def blk(txt,name):
    key='const '+name+' = ';i=txt.index(key)+len(key);o,n=json.JSONDecoder().raw_decode(txt[i:]);return o,i,n
def swap(txt,name,val):
    _,i,n=blk(txt,name);return txt[:i]+json.dumps(val,ensure_ascii=False)+txt[i+n:]
oldNS=blk(html,'NS')[0]
hdr={h['tranid']:h for h in json.load(open(A.headers)) if re.fullmatch(TOKEY,h['tranid'])}
lines=json.load(open(A.lines));docs=json.load(open(A.docs))
RM=json.load(open(A.runmap));runs=RM['runs']
csvtxt=open(A.csv,encoding='utf-8-sig').read()
def iso(s):
    s=s or '';m=re.search(r'(\d{4})-(\d{2})-(\d{2})',s)
    if m:return m[0]
    m=re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})',s);return f'{m[3]}-{int(m[1]):02d}-{int(m[2]):02d}' if m else None
OW={}
def _row(r):
    # supports the legacy All-loads CSV and the new 6am PO/TO Shipment Report (col L = Actual Delivery)
    if 'Order Reference Numbers' in r:
        refs=' '.join([r.get('Order Number') or '',r.get('Order Reference Numbers') or ''])
        st=(r.get('Load Status') or '').strip();ad=iso(r.get('Actual Delivery'))
        pu=iso(r.get('Actual Pickup')) or iso(r.get('Scheduled Pickup'));dr=ad or iso(r.get('Scheduled Delivery'))
        auto=bool(ad and st.lower()=='open')           # Actual Delivery filled while load still Open -> Delivered
        if auto:st='Delivered'
        return refs,dict(status=st,pu=pu,dr=dr,ad=ad,auto=auto)
    refs=r['Reference #s'];dr=iso(r['Dropoff Date #2']) or iso(r['Dropoff Date #1'])
    return refs,dict(status=r['Status'],pu=iso(r['Pickup Date #1']),dr=dr,ad=None,auto=False)
for r in csv.DictReader(io.StringIO(csvtxt)):
    refs,d=_row(r)
    for to in set(re.findall(r'\b'+TOKEY,refs)):OW[to]=d
SH=json.load(open(A.ship)) if A.ship else {}   # {TO:{unis:{status,shipped,dn},summit:{shipped,qty}}}
STAT={'B':'PF','D':'PR','E':'PR','F':'PR','G':'RC','H':'CL'}
NS={}
for to,h in hdr.items():
    m=h.get('memo') or '';tag=None
    if RM.get('keep_tags',True) and oldNS.get(to,{}).get('r'):tag=oldNS[to]['r']
    if not tag and not m.upper().startswith('CLOSED'):
        for k,v in runs.items():
            if v.get('memo_re') and re.search(v['memo_re'],m):tag=k;break
    NS[to]={'s':STAT.get(h['status'],h['status'])}
    if tag:NS[to]['r']=tag
for to,v in oldNS.items():
    if to not in NS:NS[to]=v
agg=collections.defaultdict(lambda:collections.defaultdict(lambda:{'o':0,'r':0,'f':0}))
for l in lines:
    n=re.sub(r'\s*\(Parent\)$','',l['item_name'] or '?');a=agg[l['tranid']][n];q,sr=l['quantity'],l['quantityshiprecv'] or 0
    if q>0:a['o']+=q;a['r']+=sr
    else:a['f']=max(a['f'],sr)
dd=collections.defaultdict(dict)
for d in docs:
    m=re.search(r'Transfer Order #('+TOKEY+')',d.get('from_to') or '')
    if m:dd[m[1]][d['tranid']]=(d['type'],iso(d['trandate']),iso(d.get('createddate') or d['trandate']))
NSD={}
for to,v in NS.items():
    if v.get('r') not in runs or to not in hdr:continue
    ol=OW.get(to,{});ls=[[n,round(a['o'],4)] for n,a in agg[to].items()]
    ifs=[[k,x[1],x[2]] for k,x in dd[to].items() if x[0]=='ItemShip'];irs=[[k,x[1],x[2]] for k,x in dd[to].items() if x[0]=='ItemRcpt']
    ship=ol.get('pu') or (ifs[0][1] if ifs else None);drop=ol.get('dr')   # trandate fallback applied AFTER warehouse signals
    wh=SH.get(to) or {}
    # earliest date between Owlery and the WMS reports (UNIS, Summit, Nulogy/ASMB)
    sh_c=[x for x in (ship,((wh.get('unis') or {}).get('shipped')),((wh.get('summit') or {}).get('shipped')),((wh.get('nulogy') or {}).get('out'))) if x]
    ship=min(sh_c) if sh_c else iso(hdr[to]['trandate'])
    drop=drop or ship
    dl_c=[x for x in (ol.get('dr') if ol.get('status') in ('Delivered','Invoiced') else None,((wh.get('nulogy') or {}).get('in'))) if x]
    owl=min(dl_c) if dl_c else None
    drop=owl or drop
    memo=hdr[to].get('memo') or ''
    ddl=None
    wk=runs[v['r']].get('week_dd')   # optional {"11/23":"YYYY-MM-DD","default":"YYYY-MM-DD"}
    if wk:ddl=wk['11/23'] if wk.get('11/23') and '11/23' in memo.split('|')[0] else wk.get('default')
    oq=sum(a['o'] for a in agg[to].values());rq=sum(a['r'] for a in agg[to].values());fq=sum(a['f'] for a in agg[to].values())
    NSD[to]={'dd':ddl,'s':hdr[to]['status'],'ship':ship,'drop':drop,'owl':owl,'lines':ls,'ifs':ifs,'irs':irs,'rf':bool(ifs and irs),
             'nd':bool(not ol.get('pu') and not ifs),'ad':ol.get('ad'),'auto':bool(ol.get('auto')),'wh':SH.get(to) or None,'oq':round(oq,3),'fq':round(fq,3),'rq':round(rq,3)}
html=swap(html,'NS',NS);html=swap(html,'NSD',NSD)
html=re.sub(r'const NSASOF = "[^"]*"','const NSASOF = "pulled '+str(int(A.asof[5:7]))+'/'+str(int(A.asof[8:10]))+'"',html)
snap=blk(html,'SNAP')[0];snap.update({'name':A.csv.split('/')[-1],'today':A.asof,'csv':csvtxt});html=swap(html,'SNAP',snap)
B=blk(html,'BASE')[0]
if A.plan:
    B.setdefault('req',{}).update(json.load(open(A.plan)));B['meta']['reqSrc']='Ingredient totals from the loaded production plan. Posted TOs may be re-trucked, so truck-level comparison is not assumed.'
    html=swap(html,'BASE',B)
# register new runs in RULES.runs
for k,v in runs.items():
    if "'"+k+"':" not in html and '"'+k+'":' not in html:
        meta=','.join(f"{a}:'{v[a]}'" for a in ('coman','build','dropDead') if v.get(a))
        html=html.replace("  runs: {\n","  runs: {\n    '"+k+"':{"+meta+"},\n",1)
    else:
        for a in ('dropDead','build'):
            pass
open(A.out,'w',encoding='utf-8').write(html)
if A.fragment:
    t=re.search(r'<title>.*?</title>',html,re.S).group(0);m=re.search(r'<meta name="claude:viewport-fit-sides"[^>]*>',html).group(0)
    st=re.search(r'<style>.*?</style>',html,re.S).group(0);body=re.search(r'<body>(.*)</body>',html,re.S).group(1)
    open(A.fragment,'w',encoding='utf-8').write(t+'\n'+m+'\n'+st+'\n'+body.strip()+'\n')
print('NS',len(NS),'NSD',len(NSD),'runs',sorted({v.get('r') for v in NS.values() if v.get('r') in runs}))
