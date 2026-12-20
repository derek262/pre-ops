"""Broker on every load (Derek 12/8): truck cards (regular + vendor), dock day detail, Contents route.
Source order: Owlery API (OWLAPI carrier) > Owlery CSV load broker > Geneva email > UNIS report carrier (labelled) > NA.
Idempotent. usage: python3 broker_patch.py in.html out.html"""
import sys
s=open(sys.argv[1]).read()
if 'function brkOf(' in s:
    print('already patched');open(sys.argv[2],'w').write(s);sys.exit()
H=r'''/* BROKER:start (Derek 12/8: broker on every load, Owlery API first) */
const BRK_SHORT={'Total Quality Logistics LLC':'TQL','Rxo Capacity Solutions LLC':'RXO','Molo Solutions LLC':'Molo','Geneva Transport LLC':'Geneva Transport','Rwb Trucking LLC':'RWB Trucking','Echo Global Logistics Inc':'Echo'};
function brkShort(v){v=String(v||'').trim();return BRK_SHORT[v]||v.replace(/,?\s+(LLC|Inc\.?)$/i,'')}
function brkWhy(tos,L){for(const t of tos){const e=EXT.to[t]||{};if(e.origin==='UNIS'&&e.dn)return t+': not booked in Owlery and WISE '+e.dn+' has no carrier yet';
    if(L&&L.id&&SNAP&&SNAP.epogee&&String(SNAP.csv||'').includes(t+',')&&!(typeof OWLAPI!=='undefined'&&OWLAPI.loads[t]))return t+': booked in the Epogee Owlery account (load '+L.id+'); that export has no broker'}
  return 'No Owlery load, Geneva email or UNIS carrier for '+(tos.join(', ')||'this load')}
function brkOf(tos,L){tos=(tos||[]).filter(Boolean);
  for(const t of tos){const oa=(typeof OWLAPI!=='undefined'&&OWLAPI.loads[t])||null;if(oa&&oa.carrier)return {b:brkShort(oa.carrier),src:'Owlery API '+(OWLAPI.asof||'')}}
  if(L&&L.broker)return {b:brkShort(L.broker),src:'Owlery load '+(L.id||'')};
  for(const t of tos){if(typeof GENEVA!=='undefined'&&GENEVA.loads[t])return {b:'Geneva Transport',src:'Geneva status email'}}
  for(const t of tos){const q=(EXT.osr||{})[t];if(q&&q.carrier)return {b:q.carrier+' (UNIS report)',src:'UNIS Outbound Schedule Report; no Owlery load'}}
  for(const t of tos){const w=NSD[t]&&NSD[t].wh&&NSD[t].wh.unis;if(w&&w.carrier)return {b:w.carrier+' (WISE)',src:'WISE DN carrier; no Owlery load'}}
  return null}
function brkLine(tos,L){const x=brkOf(tos,L);return `<span class="t3">Broker: ${x?`<b title="${esc(x.src)}">${esc(x.b)}</b>`:`<b class="na" title="${esc(brkWhy(tos.filter(Boolean),L))}">NA</b>`}</span>`}
/* BROKER:end */
'''
i=s.index('function owlLine(to)');s=s[:i]+H+s[i:]
# regular card: broker line before owlLine
a='${owlLine(r.to)}${gvLine(r.to)}'
assert s.count(a)==1;s=s.replace(a,'${brkLine([r.to,...(r.fw||[])],L)}'+a)
# owlLine: drop duplicate carrier
a="${oa.carrier?' · '+esc(oa.carrier.replace(/ (LLC|Inc\\.?|Logistics LLC)$/,'')):''}"
assert s.count(a)==1,s.count(a);s=s.replace(a,'')
# route line in Contents
a="+(q&&q.carrier?' · '+esc(q.carrier):'')"
assert s.count(a)==1;s=s.replace(a,"+(()=>{const x=brkOf([r.to,...(r.fw||[])],L);return x?' · '+esc(x.b):''})()")
# vendor/extra card
a='${docsLine([x.id],false,x.st[1]===\'good\')}'
assert s.count(a)==1;s=s.replace(a,'${brkLine([x.id],null)}'+a)
# dock day detail: Broker column
a='<th>Route</th><th class="num">Before build</th>'
assert s.count(a)==1;s=s.replace(a,'<th>Route</th><th>Broker</th><th class="num">Before build</th>')
a="(NetSuite TO, no Owlery load)</span>':''}</td>"
assert s.count(a)==1;s=s.replace(a,a+"<td>${(()=>{const b=L.ext==='PO'?null:brkOf(L.tos,L.ext?null:L);return b?`<span title=\"${esc(b.src)}\">${esc(b.b)}</span>`:(L.ext==='PO'?'<span class=\"sub\">PO</span>':'<span class=\"na\" title=\"No broker in Owlery or UNIS report\">NA</span>')})()}</td>")
open(sys.argv[2],'w').write(s);print('patched')
