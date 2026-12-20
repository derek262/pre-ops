#!/usr/bin/env python3
"""Build ship signals per TO from (a) UNIS nightly workbook text (Outbound Schedule Report sheet)
and (b) Summit InventoryHistory CSV text. Usage: ship_signals.py --unis unis.txt --summit summit.txt --out ship.json
Inputs are the 'fileContent' text of Drive read_file_content (JSON wrapper accepted)."""
import argparse,json,re,csv,io,collections
ap=argparse.ArgumentParser();ap.add_argument('--unis');ap.add_argument('--summit');ap.add_argument('--nulogy');ap.add_argument('--asmbrec');ap.add_argument('--out',required=True);A=ap.parse_args()
def txt(p):
    t=open(p,encoding='utf-8').read()
    try:t=json.loads(t)['fileContent']
    except Exception:pass
    return t
iso=lambda s:(lambda m:f'{m[3]}-{m[1]}-{m[2]}' if m else None)(re.search(r'(\d{2})[/.](\d{2})[/.](\d{4})',s or ''))
OUT=collections.defaultdict(dict)
if A.unis:
    t=txt(A.unis);i=t.index('Outbound Schedule Report');body=t[i:]
    rows=[l for l in re.split(r'\s(?=Joliet,")|\n',body) if l.startswith('Joliet,')]
    hdr=body.split(' Joliet,')[0].replace('Outbound Schedule Report','').strip().split(',')
    for l in rows:
        v=next(csv.reader([l]));r=dict(zip(hdr,v))
        to=next(iter(re.findall(r'TO\d+',(r.get('ReferenceNo') or '')+' '+(r.get('PONo') or '')+' '+(r.get('OrderNo') or ''))),None)
        if not to:continue
        u=OUT[to].setdefault('unis',{'dn':r.get('OrderNo'),'status':r.get('Status'),'shipped':iso(r.get('ShippedDate')),'cs':0})
        u['cs']+=float(r.get('ShippedQty') or 0)
        if r.get('Status') in('SHIPPED','LOADED','COMPLETE','CLOSED'):u['status']=r['Status']
    # Daily Shipping Report sheet: actual shipments (Status SHIPPED, ShippedDate/Time, cases, pallets, weight)
    if 'Daily Shipping Report' in t:
        a=t.index('Daily Shipping Report');b=t.find('MTD Shipping Report Summary',a);sec=t[a:b if b>0 else None]
        h2=sec.split(' Joliet,')[0].replace('Daily Shipping Report','').strip().split(',')
        for l in [x for x in re.split(r'\s(?=Joliet,")|\n',sec) if x.startswith('Joliet,')]:
            r=dict(zip(h2,next(csv.reader([l]))))
            tos=set(re.findall(r'TO\d+',(r.get('ReferenceNo') or '')+' '+(r.get('PONo') or '')))
            for to in tos:
                u=OUT[to].setdefault('unis',{'dn':r.get('OrderNo'),'status':r.get('Status'),'shipped':None,'cs':0})
                u.update(dn=r.get('OrderNo'),status=r.get('Status'),shipped=iso(r.get('ShippedDate')),at=(r.get('ShippedTime') or '')[-8:-3],carrier=r.get('CarrierID'))
                u['ship_cs']=u.get('ship_cs',0)+float(r.get('Shipped Qty') or 0);u['plt']=r.get('Pallets');u['lb']=r.get('Weight')
if A.summit:
    t=txt(A.summit)
    for r in csv.reader(io.StringIO(t.replace('\\_','_').replace('\\&','&'))):
        if len(r)<22:continue
        if r[11]=='Shipped Order':
            for to in set(re.findall(r'TO\d+',r[18]+' '+r[19])):
                d=OUT[to].setdefault('summit',{'shipped':None,'qty':0})
                d['shipped']=iso(r[12]);d['qty']+=abs(float(r[15] or 0))
if A.nulogy:   # Nulogy (ASMB) Shipment Item Report (out) and Receipt Item Report (in): earliest date per TO
    N=json.load(open(A.nulogy))
    for k,tag in (('out','out'),('in','in')):
        for to,d in N.get(k,{}).items():OUT[to].setdefault('nulogy',{})[tag]=d
if A.asmbrec:   # ASMB 'Linus tech REC# PO#TOxxxx' receipt emails: {"TO5161":"2026-12-01"}; earliest receipt date wins
    for to,d in json.load(open(A.asmbrec)).items():
        n=OUT[to].setdefault('nulogy',{});n['in']=min(x for x in (n.get('in'),d) if x);n['rec']=d
json.dump(OUT,open(A.out,'w'),indent=1);print(len(OUT),'TOs')
