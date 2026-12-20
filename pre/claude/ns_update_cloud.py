import json,collections,re,sys
from nsload import load
src=sys.argv[1]; out=sys.argv[2]
s=open(src,encoding='utf8').read()
def span(name):
    i=s.index('const %s = '%name)+len('const %s = '%name)
    obj,end=json.JSONDecoder().raw_decode(s[i:]); return obj,i,i+end
def iso(d):
    m,dd,y=d.split('/'); return f"{y}-{int(m):02d}-{int(dd):02d}"
MAP={'B':'PF','D':'PR','E':'PR','F':'PR','G':'RC','H':'CL'}
hdr=load('hdr.txt')['data']; H={r['tranid']:r for r in hdr}
NS,a,b=span('NS')
chg=collections.Counter(); newk=[]
for t,r in H.items():
    st=MAP.get(r['status'])
    if not st: chg['unmapped '+r['status']]+=1; continue
    e=NS.get(t)
    if e is None:
        e={}; NS[t]=e; newk.append(t)
    if e.get('s')!=st: chg['status']+=1; e['s']=st
    if r['emp']: e['e']=r['emp']
# re-order: new keys first (dict order matters little)
NS={**{k:NS[k] for k in newk}, **{k:v for k,v in NS.items() if k not in newk}}
s=s[:a]+json.dumps(NS)+s[b:]
NSD,a,b=span('NSD')
L=collections.defaultdict(lambda: collections.defaultdict(list))
for r in load('lines.txt')['data']:
    L[r['tranid']][r['item']].append((r['quantity'],r['quantityshiprecv'] or 0))
D=collections.defaultdict(lambda:{'ifs':[],'irs':[]})
for r in load('docs.txt')['data']:
    to=r['from_to'].replace('Transfer Order #','')
    D[to]['ifs' if r['type']=='ItemShip' else 'irs'].append([r['tranid'],iso(r['trandate']),iso(r['createddate'])])
rep=[]
for to,v in NSD.items():
    h=H.get(to)
    old=dict(s_=v['s'],ifs=v['ifs'],irs=v['irs'],fq=v['fq'],rq=v['rq'],oq=v['oq'])
    if h: v['s']=h['status']
    if to in L:
        oq=rq=fq=0
        for item,rows in L[to].items():
            pos=[q for q in rows if q[0]>0]; neg=[q for q in rows if q[0]<0]
            oq+=sum(q[0] for q in pos); rq+=sum(q[1] for q in pos)
            fq+=max([abs(q[1]) for q in neg] or [0])
        v['oq'],v['rq'],v['fq']=round(oq,3),round(rq,3),round(fq,3)
    if to in D:
        for k in ('ifs','irs'):
            known={x[0] for x in v[k]}
            for x in sorted(D[to][k]):
                if x[0] not in known: v[k].append(x)
    new=dict(s_=v['s'],ifs=v['ifs'],irs=v['irs'],fq=v['fq'],rq=v['rq'],oq=v['oq'])
    diffs={k:(old[k],new[k]) for k in old if (abs(old[k]-new[k])>0.01 if isinstance(old[k],(int,float)) else old[k]!=new[k])}
    if diffs: rep.append((to,diffs))
s=s[:a]+json.dumps(NSD)+s[b:]
s=re.sub(r'const NSASOF = "[^"]*";','const NSASOF = "pulled 12/15";',s,1)
open(out,'w',encoding='utf8').write(s)
print('NS changes',dict(chg),'new',len(newk), 'total',len(NS))
for t,d in rep: print(t,d)
