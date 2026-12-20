#!/usr/bin/env python3
"""Refresh the TRK block of the Production Readiness Dashboard from raw NetSuite saved-search output,
using the EXACT logic of the TO Close-Out Tracker (artifact JRChwgLCDPT9gByvusRX6p, build/gen.py):
 - drop TOs delivering to RealCold / ColdTrack / RoadTex (excl_ids.txt matched to detail 'Created From'; excl_backlog.txt for backlog)
 - lag = business days (Mon-Fri) from Actual move date to Date Created, same formula as the RM Posting Lag KPI
 - backlog sorted by Days waiting desc
Usage: trk_refresh.py --html dash.html --detail detail.json --backlog backlog.json [--excl-ids excl_ids.txt] [--excl-backlog excl_backlog.txt] --out dash.html
"""
import argparse,json,os,re,datetime as dt
ap=argparse.ArgumentParser()
for a in ('html','detail','backlog','out'):ap.add_argument('--'+a,required=True)
ap.add_argument('--excl-ids',default='excl_ids.txt');ap.add_argument('--excl-backlog',default='excl_backlog.txt');ap.add_argument('--asof')
A=ap.parse_args()
rd=lambda p:open(p).read() if os.path.exists(p) else ''
EX=set(int(x) for x in rd(A.excl_ids).replace('\n','').split(',') if x.strip())
EB=set(x.strip() for x in rd(A.excl_backlog).split('\n') if x.strip())
B=json.load(open(A.backlog));D=json.load(open(A.detail))
D=[x for x in D if int(x['Created From']) not in EX];B=[x for x in B if x['Document Number'] not in EB]
B.sort(key=lambda x:-int(x['Days waiting']))
pd=lambda s:(lambda m:dt.date(int(m[2]),int(m[0]),int(m[1])))(s.split(' ')[0].split('/'))
def bdays(c,m):
    mc=c-dt.timedelta(days=c.weekday());mt=m-dt.timedelta(days=m.weekday())
    return max(0,(mc-mt).days*5//7+min((c-mc).days,5)-min((m-mt).days,5))
R=[]
for x in D:
    mv=pd(x['Actual move date']);cr=pd(x['Date Created'])
    R.append((cr,x['Date Created'],['IF' if x['Type']=='ItemShip' else 'IR',x['Document Number'],x['Actual move date'],x['Date Created'],bdays(cr,mv)]))
R.sort(key=lambda t:(t[0],t[1]),reverse=True)
dj=[t[2] for t in R]
bj=[[x['Document Number'],x['Owlery Delivered Date'].split(' ')[0],int(x['Days waiting'])] for x in B]
cr=sorted(t[0] for t in R);today=dt.date.fromisoformat(A.asof) if A.asof else dt.date.today()
TRK={"B":bj,"D":dj,"asofISO":today.isoformat(),"asof":today.strftime('%b ')+str(today.day)+today.strftime(', %Y'),"range":f"logged {cr[0].month}/{cr[0].day} to {cr[-1].month}/{cr[-1].day}"}
h=open(A.html,encoding='utf-8').read()
k='const TRK = ';i=h.index(k)+len(k);_,n=json.JSONDecoder().raw_decode(h[i:])
h=h[:i]+json.dumps(TRK,ensure_ascii=False,separators=(',',':'))+h[i+n:]
h=h.replace('network-wide, calendar-day lag','network-wide, business-day lag, tracker logic')
open(A.out,'w',encoding='utf-8').write(h)
print('TRK B',len(bj),'D',len(dj),TRK['range'],TRK['asof'])
