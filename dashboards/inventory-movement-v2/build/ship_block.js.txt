/* SHIP:start (Derek 12/9 17:44: global view = Shipments. Categories Production runs, FG to fulfillment centers,
   FG to retail, Purchase orders, each with Live | Archived and the same Summary / Trucks / Warehouses / Scorecard tabs.
   All shipments: Summary = NetSuite execution (Chuck's IF/IR Posting Lag dashboard, all four areas) + category cards;
   Trucks = only problem loads; Warehouses = logistics cost forecast; Scorecard = on time by category) */
const CATS=[['all','All shipments'],['pr','Production runs'],['fc','FG to fulfillment centers'],['rt','FG to retail'],['po','Purchase orders']];
const CATSHORT={all:'All',pr:'Production runs',fc:'FG to FCs',rt:'FG to retail',po:'POs',ot:'Other'};
/* FC = Chuck's FG transfer-location list (NetSuite ids 17,21,71,176,18,19,20,29,24,159,143,82,47,45); co-man = his manufacturer list */
const FC_RE=/^(real ?cold|coldtrack|summit cold|bolke miller|envision|core x|road ?tex)/i;
const CM_RE=/^(assemblers|nellson|les aliments|coolabs|tandem|turkey hill|mountaintop|hershey|bridgetown)/i;
const RT_RE=/^(costco|walmart|sam'?s club|target|kroger|unfi|kehe|whole foods|wegmans|publix|h-?e-?b|albertsons|safeway|meijer|sprouts|amazon)/i;
function catOf(L){
  if(!L)return 'ot';
  if(L.ext==='PO')return 'po';
  if(RULES.runs[L.run]||(L.tos||[]).some(t=>NS[t]&&NS[t].r&&RULES.runs[NS[t].r]))return 'pr';
  const fr=String((L.p0||{}).loc||''),to=String((L.dN||{}).loc||'');
  /* FG to retail: no feed yet (Derek 12/9 18:15: keep it empty until retail SO loads are piped in). Returns/RMAs/demos fall to Other. */
  if(!(L.tos||[]).length&&/\bLT\d{4}/.test(L.refs||''))return 'po';
  if(FC_RE.test(to)&&!/bolke/i.test(to)&&(CM_RE.test(fr)||FC_RE.test(fr)))return 'fc';   /* co-man to FC and FC to FC; BMC gets intermediate goods, not FG (Derek 12/9) */
  return 'ot';
}
/* one name per site (Owlery spells the same FC several ways) */
const CANON=[[/lockhart/i,'RealCold Lockhart'],[/east hanover|real ?cold.*\bnj\b/i,'RealCold East Hanover (NJ)'],[/clearfield/i,'RealCold Clearfield'],[/denton/i,'RealCold Denton'],[/colton/i,'RealCold Colton'],[/ormond/i,'RealCold Ormond Beach'],[/coldtrack.*(\bin\b|indy|indianapolis)/i,'ColdTrack Indy'],[/edison/i,'ColdTrack Edison'],[/^summit cold/i,'Summit Cold'],[/bolke/i,'Bolke Miller (BMC)'],[/road ?tex/i,'Roadtex'],[/^core x/i,'Core X'],[/^envision/i,'Envision Cold'],[/^unis/i,'UNIS Chicago'],[/^assemblers/i,'Assemblers'],[/nellson.*ontario/i,'Nellson Ontario'],[/les aliments|nellson.*anjou/i,'Nellson Anjou'],[/^coolabs/i,'Coolabs']];
const canon=n=>{n=String(n||'').trim();for(const [re,v] of CANON)if(re.test(n))return v;return n};
/* NetSuite per TO: NSX (lines, IF/IR docs, status for every TO on a load) first, else the run NS block.
   Status letters: B pending fulfillment, D/E/F pending receipt, G received, H closed */
const NSXT=t=>(typeof NSX!=='undefined'&&NSX.to&&NSX.to[t])||null;
function toStat(t){const x=NSXT(t);if(x&&x.s)return x.s;const n=NS[t];return n?({PF:'B',PR:'F',RC:'G',CL:'H'})[n.s]||null:null}
const tDone=t=>['G','H'].includes(toStat(t));
const loadLive=L=>L.status!=='Delivered'||(L.tos||[]).some(t=>toStat(t)&&!tDone(t));   /* delivered stays live while a TO still owes an IF or IR */
const postedAll=L=>L.status==='Delivered'&&(!(L.tos||[]).length||(L.tos||[]).every(t=>tDone(t)||!toStat(t)));
function palOf(L){let p=0,k=false;for(const t of (L.tos||[])){const x=NSXT(t);if(x)for(const l of x.l)if(l[4]){p+=l[4];k=true}}if(k)return p;const t=(L.tos||[]).find(x=>EXT.to[x]&&EXT.to[x].pal);return t?+EXT.to[t].pal:(+L.pal||0)}
const poNo=L=>((L.refs||'').match(/\bLT\d{4}(?:-\d+)?/)||[L.id])[0];
const grpOf=(L,c)=>canon((L.dN||{}).loc)||'No destination';   /* FCs and POs both by delivery location (Derek 12/9) */
const grpSub=(L,c)=>'from '+canon((L.p0||{}).loc);
function catLoads(M,c,life){
  const T=M.T;return M.loads.filter(L=>catOf(L)===c&&!/^NB-/.test(L.id)&&(life==='arch'?!loadLive(L):loadLive(L))&&(!S.grp||grpOf(L,c)===S.grp));
}
function lstate(L,T){
  if(L.status==='Delivered')return 'delivered';
  if(L.nb)return 'nb';
  if(L.cls==='stale'||L.overdue||(L.dN.d&&L.dN.d<T))return 'late';
  if(L.cls==='transit'||L.status==='In Progress')return 'transit';
  return 'planned';
}
const LST={delivered:['Delivered','ok'],transit:['In transit','idle'],planned:['Planned','idle'],nb:['Not booked','bad'],late:['Late or stale','bad']};
function nsOwed(L){const t=(L.tos||[]).filter(x=>toStat(x)&&!tDone(x));if(!t.length)return null;const pf=t.some(x=>toStat(x)==='B');
  if(L.status==='Delivered')return pf?'IF and IR to post':'IR to post';return L.status==='In Progress'&&pf?'IF to post':null}
function nsOwedTxt(L,T){const o=nsOwed(L);if(!o)return '';const d=/IR/.test(o)?L.dN.d:L.p0.d;return o+(d&&d<=T?' · '+bdCount(d,T)+'d':'')}
function shipBar(M){
  const c=S.cat||'all';
  const life=c==='all'?'':`<div class="seg" role="group" aria-label="Live or archived" style="margin:0"><button class="${S.life==='arch'?'':'on'}" data-act="life" data-v="live">Live</button><button class="${S.life==='arch'?'on':''}" data-act="life" data-v="arch">Archived</button></div>`;
  const dl=c==='all'?`<button data-act="dlcsv" title="Every truck in the Shipment Tracker layout, with category and on time">Download trucks CSV</button>`:'';
  return `<div class="shipbar"><span class="shiph">Shipments</span><div class="bar" role="group" aria-label="Shipment category" style="margin:0">${CATS.map(([k,l])=>`<button class="${c===k?'on':''}" data-act="cat" data-v="${k}">${l}</button>`).join('')}</div>${life}${dl}</div>`;
}
function grpSelect(M){
  const c=S.cat;const g={};for(const L of M.loads){if(catOf(L)!==c||/^NB-/.test(L.id))continue;if(S.life==='arch'?loadLive(L):!loadLive(L))continue;const k=grpOf(L,c);g[k]=(g[k]||0)+1}
  const ks=Object.keys(g).sort();const lab=c==='po'?'delivery locations':c==='rt'?'retail customers':'fulfillment centers';
  return `<select class="view" id="grpsel" data-act="grp" aria-label="Filter"><option value="">All ${lab} (${ks.length})</option>${ks.map(k=>`<option value="${esc(k)}" ${S.grp===k?'selected':''}>${esc(k)} · ${g[k]}</option>`).join('')}</select>`;
}
/* ---------- one category (not Production runs) ---------- */
function catEmpty(c){return c==='rt'?`<div class="empty">Nothing ${S.life==='arch'?'archived':'live'} here. Retail loads in Owlery today are only SO returns, RMAs and demo shipments; outbound retail sales orders need their own feed (piping to build). NetSuite SO fulfillment timing is on All shipments › Summary › Retail fulfillment.</div>`:`<div class="empty">Nothing ${S.life==='arch'?'archived':'live'} here.</div>`}
function catSummary(M,c){
  const T=M.T,Ls=catLoads(M,c,S.life||'live');if(!Ls.length&&!S.grp)return catEmpty(c);
  const cnt={delivered:0,transit:0,planned:0,nb:0,late:0};for(const L of Ls)cnt[lstate(L,T)]++;
  const wk=add(T,7),next7=Ls.filter(L=>L.status!=='Delivered'&&L.dN.d&&L.dN.d>=T&&L.dN.d<=wk).length,owed=Ls.filter(nsOwed).length;
  const card=(t,v,d,cls)=>`<div class="hl static"><div class="row"><span>${t}</span></div><div class="val ${cls||''}">${v}</div><div class="sup">${d}</div></div>`;
  /* Derek 12/9 20:27: one tile (delivering today) and a status bar of open loads only */
  const open=Ls.filter(L=>L.status!=='Delivered'),oc={delivered:0,transit:0,planned:0,nb:0,late:0};for(const L of open)oc[lstate(L,T)]++;
  const today=Ls.filter(L=>L.dN.d===T),tdel=today.filter(L=>L.status==='Delivered').length;
  let h=`<div class="hls two">`+(S.life==='arch'?card('Delivered last 7 days',Ls.filter(L=>L.dN.d&&L.dN.d>=add(T,-7)).length,fmt(add(T,-7))+' to '+fmt(T)):card('Delivering today',today.length,today.length?`${tdel} delivered so far · ${today.length-tdel} to go`:'Nothing scheduled to deliver today'))+
    (S.life==='arch'?'':`<div class="hl static"><div class="row"><span>Open loads</span><span>${open.length} not delivered</span></div><div style="margin:14px 0 8px">${open.length?stk(oc):'<span class="sub">No open loads</span>'}</div>${open.length?stkLegend(oc):''}</div>`)+`</div>`;
  const G={};for(const L of Ls){const k=grpOf(L,c);(G[k]=G[k]||{k,L:[],sub:grpSub(L,c)}).L.push(L)}
  const rows=Object.values(G).map(g=>{const cc={delivered:0,transit:0,planned:0,nb:0,late:0};for(const L of g.L)if(S.life==='arch'||L.status!=='Delivered')cc[lstate(L,T)]++;
    const op=g.L.filter(L=>L.status!=='Delivered'&&L.dN.d).map(L=>L.dN.d).sort(),nx=op.find(d=>d>=T)||op[0]||null,last=g.L.map(L=>L.dN.d).filter(Boolean).sort().slice(-1)[0]||null;
    const st=cc.late?['bad',cc.late+' late or stale']:cc.nb?['watch',cc.nb+' not booked']:(cc.delivered===g.L.length?['good','Delivered']:['good','On track']);
    return {...g,cc,nx,last,st}}).sort((a,b)=>(a.nx||a.last||'9').localeCompare(b.nx||b.last||'9')||a.k.localeCompare(b.k));
  const gl=c==='po'?'Delivery location':c==='rt'?'Customer':'Fulfillment center';
  h+=`<h2>${CATS.find(x=>x[0]===c)[1]}${S.grp?' · '+esc(S.grp):''}</h2><p class="sub">Click a row to filter to it.</p><div class="scroll"><table><thead><tr><th>${gl}</th><th>${c==='po'?'Vendors':'From'}</th><th class="num">Loads</th><th>${S.life==='arch'?'Last delivery':'Next delivery'}</th><th class="ctr" style="min-width:200px">Truck status</th><th class="ctr">Status</th></tr></thead><tbody>`+
    rows.map(r=>`<tr class="click" data-act="grpc" data-v="${esc(r.k)}"><td><b>${esc(r.k)}</b></td><td>${esc([...new Set(r.L.map(L=>canon((L.p0||{}).loc)))].join(', '))}</td><td class="num">${c==='po'?new Set(r.L.map(poNo)).size+' PO'+(new Set(r.L.map(poNo)).size>1?'s':'')+' · ':''}${r.L.length}</td><td>${S.life==='arch'?(r.last?fmtL(r.last):'—'):(r.nx?(r.nx<T?'<span class="t-bad">overdue since '+fmt(r.nx)+'</span>':fmtL(r.nx)):'—')}</td><td class="ctr"><div class="tsl">${stk(r.cc)}<span class="sub">${S.life==='arch'?r.L.length+' delivered':r.L.filter(L=>L.status!=='Delivered').length+' open'}</span></div></td><td class="ctr">${pill(r.st[0],r.st[1])}</td></tr>`).join('')+`</tbody></table></div>`;
  return h;
}
function catCard(L,T,c,showCat){
  const st=lstate(L,T),[lab,cls]=LST[st],tos=(L.tos||[]).filter(Boolean),id=tos.length?tos.join(' + '):(c==='po'?poNo(L):L.id);
  const b=brkOf(tos.length?tos:[poNo(L)],L.ext?null:L),ow=nsOwed(L);
  const pu=L.p0.d?(L.status==='Delivered'||L.status==='In Progress'?'picked up ':'pickup ')+fmtL(L.p0.d):'pickup not set',dl=L.dN.d?(L.status==='Delivered'?'delivered ':'delivers ')+fmtL(L.dN.d):'delivery not set';
  return `<div class="tc s-${cls}"><span class="t1"><span class="to">${esc(id)}</span><span class="org">${esc(canon(L.p0.loc)||'?')} → ${esc(canon(L.dN.loc)||'?')}${showCat?' · '+esc(CATSHORT[catOf(L)]):''}</span></span><span class="t2">${esc(lab)}</span><span class="t3">${esc(pu)} · ${esc(dl)}</span><span class="t3">Broker: ${b?`<b>${esc(b.b)}</b>`:'<b class="na" title="No broker in Owlery yet">NA</b>'}${L.pal?' · '+L.pal+' plt':''}${L.ext?' · '+(L.ext==='PO'?'open PO by ETA, not a booked truck':'NetSuite TO, no Owlery load'):''}</span>${tos.length?owlLine(tos[0])+gvLine(tos[0]):''}</div>`;   /* docs and NetSuite live on All shipments > Trucks (Derek 12/9 20:27) */
}
function catTrucks(M,c){
  const T=M.T,Ls=catLoads(M,c,S.life||'live');if(!Ls.length)return catEmpty(c);
  const cut=add(T,-7),old=[],by={};for(const L of Ls){const d=L.dN.d||L.p0.d||'none';if(S.life!=='arch'&&d!=='none'&&d<cut&&L.status!=='Delivered'){old.push(L);continue}(by[d]=by[d]||[]).push(L)}
  const days=Object.keys(by).sort((a,b)=>a==='none'?1:b==='none'?-1:(S.life==='arch'?b.localeCompare(a):a.localeCompare(b)));
  let h=`<h2 id="sec-trucks" style="margin-top:20px">Trucks by day${S.grp?' · '+esc(S.grp):''}</h2><p class="sub">${Ls.length} ${S.life==='arch'?'archived':'live'} loads, by delivery day${S.life==='arch'?' (newest first)':''}. Broker and dates from the Owlery API; NetSuite from the TO.</p><div class="tl">`;
  if(old.length)h+=`<details class="oldb"><summary><b>${old.length} load${old.length>1?'s':''} dated over a week ago, still open in Owlery</b> · close or update them in Owlery</summary><div class="chips" style="margin:10px 0">${old.sort((a,b)=>String(a.dN.d||a.p0.d).localeCompare(String(b.dN.d||b.p0.d))).map(L=>catCard(L,T,c)).join('')}</div></details>`;
  h+=days.map(d=>{const cs=by[d].sort((a,b)=>String(a.dN.loc).localeCompare(String(b.dN.loc))||String(a.id).localeCompare(String(b.id)));
    if(d==='none')return `<div class="day"><div class="dlabel"><span class="dd" style="font-size:16px">No date</span></div><div class="chips">${cs.map(L=>catCard(L,T,c)).join('')}</div></div>`;
    return `<div class="day"><div class="dlabel"><span class="dw">${DOW[dow(d)]}${d===T?' · today':''}</span><span class="dd">${fmt(d)}</span><span class="prod">${cs.length} truck${cs.length>1?'s':''}</span></div><div class="chips">${cs.map(L=>catCard(L,T,c)).join('')}</div></div>`}).join('')+`</div>`;
  return h;
}
function catCells(M,c){const out={};for(const [w,byd] of Object.entries(M.cells)){out[w]={};for(const [d,x] of Object.entries(byd))out[w][d]={in:x.in.filter(L=>catOf(L)===c),out:x.out.filter(L=>catOf(L)===c)}}return out}
const FC_DOCKS=['SUMMIT','RCL','RCC','RCNJ','CT','CTE','ROADTEX','COREX','ENV'];
/* rate cards for owned warehouses. UNIS: the rates the forecast already uses (derived from its drivers). Others: to load. */
function unisRates(){const D=(window.UNISFC||{}).drivers||[];if(!D.length)return null;const sm=k=>D.reduce((a,x)=>a+(+x[k]||0),0);
  const ip=sm('in_plt'),op=sm('out_plt'),id=sm('in_deliv'),oo=sm('out_orders');if(!ip||!op)return null;
  return {src:'UNIS rate card as used in the logistics forecast',recv:sm('recv')/ip,store:sm('store')/ip,pick:sm('pick')/op,ordIn:id?sm('ord_in')/id:0,ordOut:oo?sm('ord_out')/oo:0}}
const RATECARD={UNIS:unisRates};
const WHP=[['mtd','Month to date'],['lm','Last month'],['qtd','Quarter to date'],['ytd','Year to date']];
function whRange(T,p){const m0=T.slice(0,7)+'-01';if(p==='lm'){const a=add(m0,-1).slice(0,7)+'-01';return [a,add(m0,-1)]}
  if(p==='qtd'){const m=+T.slice(5,7),q=String(Math.floor((m-1)/3)*3+1).padStart(2,'0');return [T.slice(0,4)+'-'+q+'-01',T]}
  if(p==='ytd')return [T.slice(0,4)+'-01-01',T];return [m0,T]}
const WHPV={mtd:'last month',lm:'month before',qtd:'last quarter'};
function whPrev(T,p){const m0=T.slice(0,7)+'-01';if(p==='mtd')return whRange(T,'lm');if(p==='lm'){const e=add(add(m0,-1).slice(0,7)+'-01',-1);return [e.slice(0,7)+'-01',e]}
  if(p==='qtd'){const q0=whRange(T,'qtd')[0],e=add(q0,-1);return [whRange(e,'qtd')[0],e]}return null}
/* movement at owned warehouses in a date range, optionally one category */
function whMoves(M,c,a,b,only){
  const OWN=['UNIS',...OWNED.map(x=>x[0])],per={};
  const z=()=>({inL:0,inP:0,inNA:0,outL:0,outP:0,outNA:0,onT:0,onN:0});
  for(const L of M.loads){if(/^NB-/.test(L.id)||(c&&catOf(L)!==c))continue;const pl=palOf(L);
    if(L.status==='Delivered'&&L.dN.d&&L.dN.d>=a&&L.dN.d<=b){const w=whOf(L.dN.loc);if(w&&(only?w===only:OWN.includes(w))){const y=per[w]=per[w]||z();y.inL++;if(pl)y.inP+=pl;else y.inNA++;
      const t0=(L.tos||[])[0]||poNo(L),oa=t0&&typeof OWLAPI!=='undefined'&&OWLAPI.loads[t0];if(oa&&oa.dr.sch&&oa.dr.act){y.onN++;if(String(oa.dr.act).slice(0,10)<=String(oa.dr.sch).slice(0,10))y.onT++}}}
    if((L.status==='Delivered'||L.status==='In Progress')&&L.p0.d&&L.p0.d>=a&&L.p0.d<=b){const w=whOf(L.p0.loc);if(w&&(only?w===only:OWN.includes(w))){const y=per[w]=per[w]||z();y.outL++;if(pl)y.outP+=pl;else y.outNA++}}}
  return per;
}
function whCost(w,y){const f=RATECARD[w],r=f&&f();if(!r)return null;return {r,partial:!!(y.inNA||y.outNA),v:y.inP*(r.recv+r.store)+y.inL*r.ordIn+y.outP*r.pick+y.outL*r.ordOut}}
function whActuals(M,c){
  const T=M.T,p=S.whp||'mtd',[a,b]=whRange(T,p),per=whMoves(M,c,a,b),OWN=['UNIS',...OWNED.map(x=>x[0])],ws=Object.keys(per).sort((x,y)=>OWN.indexOf(x)-OWN.indexOf(y));
  const first=M.loads.map(L=>L.status==='Delivered'&&L.dN.d).filter(Boolean).sort()[0];
  const pl=(n,na0)=>!n&&na0?na(na0+' load(s) with no pallet count in the data yet'):`${n.toLocaleString('en-US')}${na0?` <span class="sub" title="${na0} load(s) with no pallet count">+${na0} NA</span>`:''}`;
  const side=`<div class="wha-side" role="group" aria-label="Period">${WHP.map(([k,l])=>`<button class="${p===k?'on':''}" data-act="whp" data-v="${k}">${l}</button>`).join('')}</div>`;
  let t;
  if(!ws.length)t=`<div class="empty">No ${esc(CATSHORT[c])} loads moved through an owned warehouse (UNIS, Summit, the FCs) ${fmt(a)} to ${fmt(b)}.</div>`;
  else{t=`<div class="scroll"><table><thead><tr><th>Warehouse</th><th class="num">Inbound loads</th><th class="num">Pallets in</th><th class="num">Outbound loads</th><th class="num">Pallets out</th><th class="num">Inbound on time</th><th class="num">Handling cost</th><th>Rate card</th></tr></thead><tbody>`+
    ws.map(w=>{const y=per[w],k=whCost(w,y),r=k&&k.r;return `<tr><td><button class="lnk" data-act="whkpi" data-v="${w}"><b>${esc(whLabel(w))}</b></button></td><td class="num">${y.inL}</td><td class="num">${pl(y.inP,y.inNA)}</td><td class="num">${y.outL}</td><td class="num">${pl(y.outP,y.outNA)}</td><td class="num">${y.onN?Math.round(100*y.onT/y.onN)+'%':na('No scheduled vs actual delivery dates')}</td><td class="num">${k?'$'+Math.round(k.v).toLocaleString('en-US')+(k.partial?' <span class="sub" title="Loads with no pallet count are left out">+ NA</span>':''):na('No rate card loaded for this warehouse yet')}</td><td>${r?`<span class="sub" title="${esc(r.src)}">$${r.recv.toFixed(2)} receive · $${r.store.toFixed(2)} storage · $${r.pick.toFixed(2)} pick · $${r.ordIn.toFixed(0)}/$${r.ordOut.toFixed(0)} order</span>`:'<span class="sub">to load</span>'}</td></tr>`}).join('')+`</tbody></table></div>`}
  return `<h2 id="sec-wha" style="margin-top:24px">Warehouse actuals · ${esc(CATSHORT[c])}</h2><p class="sub">${fmt(a)} to ${fmt(b)}. Delivered inbounds and picked-up outbounds at owned warehouses, priced on each warehouse's rate card (receive + first storage per pallet in, pick per pallet out, order fee per load). Pallets from the NetSuite TO lines.${first&&first>a?` Owlery history in the dashboard starts ${fmt(first)}, so earlier weeks are not counted.`:''}</p><div class="wha">${side}<div>${t}</div></div>`;
}
/* click a warehouse on the dock plan: its KPIs (Derek 12/9 20:27) */
function whKpiHTML(M,w){
  const T=M.T,c=['fc','po','rt'].includes(S.cat)?S.cat:null,P=S.whp||'mtd',PL=(WHP.find(x=>x[0]===P)||WHP[0])[1],m=whRange(T,P),l=whPrev(T,P),A=whMoves(M,c,m[0],m[1],w)[w]||{inL:0,inP:0,inNA:0,outL:0,outP:0,outNA:0,onT:0,onN:0},B=(l&&whMoves(M,c,l[0],l[1],w)[w])||{inL:0,inP:0,inNA:0,outL:0,outP:0,outNA:0,onT:0,onN:0};
  const PV=l&&(B.inL+B.outL)?WHPV[P]:null;   /* no comparison when the earlier period has no loads in the data */
  const cells=M.cells[w]||{},nx=M.days.reduce((a,d)=>{const x=cells[d];if(x){a.i+=x.in.length;a.o+=x.out.length;if(isHeavy(w,d))a.h++}return a},{i:0,o:0,h:0});
  let owe=0;for(const L of M.loads){const o=nsOwed(L);if(!o)continue;if(/IR/.test(o)&&whOf(L.dN.loc)===w)owe++;else if(/IF/.test(o)&&whOf(L.p0.loc)===w)owe++}
  const kA=whCost(w,A),kB=whCost(w,B),t=thr(w);
  const card=(h,v,sub,cls)=>`<div class="hl static"><div class="row"><span>${h}</span></div><div class="val ${cls||''}">${v}</div><div class="sup">${sub}</div></div>`;
  const pct=y=>y.onN?Math.round(100*y.onT/y.onN)+'<small>%</small>':na('No scheduled vs actual delivery dates');
  return `<div class="whkpi"><div class="row" style="display:flex;justify-content:space-between;align-items:center"><h3 style="margin:0">${esc(whLabel(w))} · KPIs${c?' · '+esc(CATSHORT[c]):''}</h3><button data-act="whkpi" data-v="">Close</button></div>
  <div class="seg" role="group" aria-label="Period" style="margin:8px 0 4px">${WHP.map(([k,lb])=>`<button class="${P===k?'on':''}" data-act="whp" data-v="${k}">${lb}</button>`).join('')}</div>
  <div class="hls" style="grid-template-columns:repeat(auto-fit,minmax(170px,1fr))">`+
   card('Inbound · '+PL,A.inL+'<small> loads</small>',`${A.inP?A.inP.toLocaleString('en-US')+' pallets':'pallets NA'}${PV?' · '+PV+' '+B.inL:''}`)+
   card('Outbound · '+PL,A.outL+'<small> loads</small>',`${A.outP?A.outP.toLocaleString('en-US')+' pallets':'pallets NA'}${PV?' · '+PV+' '+B.outL:''}`)+
   card('Inbound on time · '+PL,pct(A),`${PV?PV+' '+(B.onN?Math.round(100*B.onT/B.onN)+'%':'NA')+' · ':''}vs Owlery scheduled date`)+
   card('Handling cost · '+PL,kA?'$'+Math.round(kA.v).toLocaleString('en-US'):na('No rate card loaded for this warehouse yet'),kA?(PV&&kB?PV+' $'+Math.round(kB.v).toLocaleString('en-US')+' · ':'')+'receive, first storage, pick, order fees':'rate card to load')+
   card('Next '+RULES.window+' days',(nx.i+nx.o)+'<small> loads</small>',`↓${nx.i} ↑${nx.o} · ${nx.h} heavy day${nx.h===1?'':'s'} · ${t.dir?'cap '+capTxt(t.dir):(t.cap?'cap '+t.t:'no cap set')}`,nx.h?'t-watch':'')+
   card('NetSuite to post',owe,'IFs for loads leaving, IRs for loads delivered here',owe?'t-watch':'')+`</div></div>`;
}
function catWarehouses(M,c){
  const keep=S.M.cells,cc=catCells(M,c),M2=Object.assign({},M,{cells:cc});
  const used=Object.keys(cc).filter(w=>Object.values(cc[w]).some(x=>x.in.length+x.out.length));
  S.M.cells=cc;S.whOnly=[...new Set([...used,...(c==='fc'?FC_DOCKS:[])])];
  const note=c==='fc'?' Co-man docks the FG leaves from, then every fulfillment center dock. FC inbound from POs is not in yet (piping).':c==='po'?' Every dock a PO delivers to.':'';
  try{return `<h2 id="sec-wh">Dock plan · ${esc(CATSHORT[c])}</h2><p class="sub">${esc(CATS.find(x=>x[0]===c)[1])} loads only, next ${RULES.window} days.${note} Click a warehouse for its KPIs.</p>`+gridV(M2,{key:'',active:[]})+`<div id="detail">${detailV(M2)}</div>`}finally{S.M.cells=keep;S.whOnly=null}
}
/* on time vs Owlery's scheduled delivery, from the Owlery report rows (scheduled date can move when a load is rescheduled) */
function csvRows(){
  if(S._csvR)return S._csvR;const rows=parseCSV(String((SNAP&&SNAP.csv)||'').replace(/^﻿/,''));const H=rows[0]||[],ix=n=>H.indexOf(n),out=[];
  if(ix('Order Number')<0)return S._csvR=out;
  for(const r of rows.slice(1)){const g=n=>String(r[ix(n)]||'').trim();if(!g('Order Number'))continue;
    const o=g('Order Number'),tos=/^TO\d+$/.test(o)?[o]:[],L={id:g('Load Number'),refs:o+' '+g('Order Reference Numbers'),tos,run:(NS[o]||{}).r||'',p0:{loc:locName(g('Pickup Location'))},dN:{loc:locName(g('Delivery Location'))},ext:g('Order Type')==='PO'?'PO':null};
    out.push({o,L,cat:catOf(L),sd:g('Scheduled Delivery').slice(0,10),ad:g('Actual Delivery').slice(0,10),st:g('Load Status')})}
  return S._csvR=out;
}
function otdBy(c,from,to){const R=csvRows().filter(x=>(c==='all'?x.cat!=='ot':x.cat===c)&&x.ad&&x.sd&&x.ad>=from&&x.ad<=to);const ok=R.filter(x=>x.ad<=x.sd).length;return {n:R.length,ok,late:R.length-ok,pct:R.length?Math.round(100*ok/R.length):null,R}}
function catScorecard(M,c){
  const T=M.T,m0=T.slice(0,7)+'-01',pm=add(m0,-1).slice(0,7),from90=add(T,-90);
  const a=otdBy(c,from90,T),b=otdBy(c,pm+'-01',add(m0,-1)),d=otdBy(c,m0,T);
  const card=(t,v,s,cls)=>`<div class="hl static"><div class="row"><span>${t}</span></div><div class="val ${cls||''}">${v}</div><div class="sup">${s}</div></div>`;
  let h=`<h2 style="margin-top:20px">On-time delivery · ${esc(CATSHORT[c])}</h2><p class="sub">Delivered on or before Owlery's scheduled delivery date. This is on time (OTD), not OTIF: in full needs shipped vs received quantities per load, which only Production runs have today.</p><div class="hls" style="grid-template-columns:repeat(auto-fit,minmax(180px,1fr))">`+
    card('Last 90 days',a.pct==null?na('No delivered loads with both dates'):a.pct+'<small>%</small>',`${a.ok} of ${a.n} on time`,a.pct!=null&&a.pct<90?'t-watch':'')+
    card(new Date(pm+'-15').toLocaleDateString('en-US',{month:'long'}),b.pct==null?na('No delivered loads'):b.pct+'<small>%</small>',`${b.ok} of ${b.n} on time`)+
    card('This month so far',d.pct==null?na('No delivered loads yet'):d.pct+'<small>%</small>',`${d.ok} of ${d.n} on time`)+`</div>`;
  const late=a.R.filter(x=>x.ad>x.sd).sort((x,y)=>y.ad.localeCompare(x.ad)).slice(0,25);
  if(late.length)h+=`<h3>Late deliveries, last 90 days</h3><div class="scroll"><table><thead><tr><th>Order</th><th>Load</th><th>Route</th><th>Scheduled</th><th>Delivered</th><th class="num">Days late</th></tr></thead><tbody>`+late.map(x=>`<tr><td>${esc(x.o)}</td><td>${esc(x.L.id)}</td><td>${esc(x.L.p0.loc)} → ${esc(x.L.dN.loc)}</td><td>${fmt(x.sd)}</td><td>${fmt(x.ad)}</td><td class="num t-bad">${dn(x.ad)-dn(x.sd)}</td></tr>`).join('')+`</tbody></table></div>`;
  return h+`<p class="sub" style="margin-top:8px">Source: Owlery daily report rows as of ${esc((SNAP&&SNAP.today)||'')}. When a carrier reschedules, Owlery overwrites the scheduled date, so a rescheduled load can read on time. A first-scheduled baseline per load is part of the piping still to build.</p>`;
}
/* ---------- All shipments ---------- */
const LAGCFG={
  rm:{t:'Raw material logistics',R:()=>RMLAG},
  fg:{t:'Finished good logistics',R:()=>LAGX.fg,FL:['All','TO IF','TO IR'],all:'All finished goods',short:'All FG',noun:{All:'finished-good IFs and IRs (co-man to FC)','TO IF':'finished-good TO item fulfillments','TO IR':'finished-good TO item receipts'},def:'TO item fulfillments and receipts on finished-good transfer orders from the manufacturers into the fulfillment centers (Chuck\'s FG location lists), from 8/1/2026.',site:'Lanes (manufacturer > FC), last 90 days'},
  mfg:{t:'Manufacturing',R:()=>LAGX.mfg,FL:['All','PO IR'],all:'All outsourced PO receipts',short:'All mfg',noun:{All:'outsourced PO item receipts at the manufacturers','PO IR':'outsourced PO item receipts'},def:'Item receipts on Outsourced Purchase Orders (form 644) at the finished-good manufacturers, from 8/1/2026.',site:'Manufacturers, last 90 days'},
  so:{t:'Retail fulfillment',R:()=>LAGX.so,FL:['All','SO IF'],all:'All SO fulfillments',short:'All SO',noun:{All:'sales-order item fulfillments','SO IF':'sales-order item fulfillments'},def:'Sales order item fulfillments, from 8/1/2026; HallPass sites excluded.',site:'Ship-from sites, last 90 days'}};
function nsExecHTML(){/* All shipments > Scorecard (Derek 12/9 18:15) */
  const k=S.lagx||'rm',seg=`<div class="seg" role="group" aria-label="NetSuite area" style="margin:6px 0 2px">${Object.entries(LAGCFG).map(([x,v])=>`<button class="${k===x?'on':''}" data-act="lagx" data-v="${x}">${v.t}</button>`).join('')}</div>`;
  if(k==='rm')return `<h2 id="sec-nsx" style="margin-top:20px">NetSuite execution</h2>${seg}`+rmLagHTML().replace(/<h2 style="margin-top:20px">NetSuite execution · Raw material logistics<\/h2>/,'');
  return `<h2 id="sec-nsx" style="margin-top:20px">NetSuite execution</h2>${seg}`+lagHTML(k);
}
function allSummary(M){
  const T=M.T;const cs=['pr','fc','rt','po'].map(c=>{const Ls=M.loads.filter(L=>catOf(L)===c&&!/^NB-/.test(L.id)&&loadLive(L));const cc={delivered:0,transit:0,planned:0,nb:0,late:0};for(const L of Ls)cc[lstate(L,T)]++;return {c,Ls,cc,iss:issuesOf(M).filter(x=>x.c===c).length}});
  let h=`<div class="hls" style="grid-template-columns:repeat(auto-fit,minmax(220px,1fr))">`+cs.map(x=>`<div class="hl click" data-act="catt" data-v="${x.c}" title="Open ${esc(CATS.find(y=>y[0]===x.c)[1])} trucks"><div class="row"><span>${esc(CATS.find(y=>y[0]===x.c)[1])}</span><span>${x.Ls.length} live</span></div><div class="val ${x.iss?'t-bad':''}">${x.iss}<small> ${x.iss===1?'issue':'issues'}</small></div><div style="margin:10px 0 6px">${x.Ls.length?stk(x.cc):'<span class="sub">'+(x.c==='rt'?'No retail feed yet':'Nothing live')+'</span>'}</div></div>`).join('')+`</div>`;
  const ot=M.loads.filter(L=>catOf(L)==='ot'&&!/^NB-/.test(L.id)&&loadLive(L)).length;
  if(ot)h+=`<p class="sub">${ot} live load${ot>1?'s':''} fit no category: raw-material moves not tied to a run, samples and events. They show in Trucks issues only.</p>`;
  return h;
}
function issuesOf(M){
  if(S._iss&&S._iss.M===M)return S._iss.v;const T=M.T,out=[];
  for(const L of M.loads){if(/^NB-/.test(L.id))continue;const c=catOf(L);
    if(L.status!=='Delivered'){
      if(L.runObj&&L.slack!=null&&L.slack<0)out.push({L,c,k:'build',t:'Lands after build',a:'Move up the delivery or confirm with the co-man'});
      else if(c==='pr'&&L.landing&&typeof dropDead==='function'&&dropDead(L.run)&&L.landing>dropDead(L.run))out.push({L,c,k:'sla',t:'Lands after the co-man SLA',a:'Pull the delivery in or tell the co-man'});
      else if(L.overdue||(L.dN.d&&L.dN.d<T&&L.status==='In Progress'))out.push({L,c,k:'late',t:'Past delivery date',a:'Confirm delivery or chase the carrier'});
      else if(L.cls==='stale'&&L.p0.d&&L.p0.d<add(T,-7))out.push({L,c,k:'owl',t:'Owlery not updated: pickup over a week ago',a:'Close or update the load in Owlery'});
      else if(L.cls==='stale')out.push({L,c,k:'stale',t:'Pickup passed, not picked up',a:'Chase the carrier or rebook'});
      if(L.nb&&L.p0.d&&L.p0.d<=add(T,3))out.push({L,c,k:'nb',t:'Not booked, pickup within 3 days',a:'Book it in Owlery'});
      if((L.issue||[]).length&&!L.ext)out.push({L,c,k:'data',t:L.issue.join(', '),a:'Add the missing date in Owlery'});
    }
    const ow=nsOwed(L);if(ow&&L.status==='Delivered'&&L.dN.d&&bdCount(L.dN.d,T)>2)out.push({L,c,k:'ns',t:ow+' over 2 business days',a:'Post it in NetSuite'});
  }
  const o={build:0,sla:0.5,late:1,stale:2,nb:3,ns:4,owl:5,data:6};out.sort((a,b)=>o[a.k]-o[b.k]||String(a.L.dN.d||'').localeCompare(String(b.L.dN.d||'')));
  S._iss={M,v:out};return out;
}
/* Global trucks: same columns as the FG Shipment Tracker workbook, plus Category and On time (Derek 12/9 18:15) */
const TRK_COLS=['Category','Status','TO #','PO','SKU','Description','Shipper','COO','Receiver','COD','Broker','Truck Type','BOL #','Pickup Date','Pickup Appt','Delivery Date','Delivery Appt','Qty (Cases)','Units per Case','Qty (Units)','Cases per Pallet','Qty (Pallets)','Freight Cost ($)','IF #','IR #','BOL','Packing list','Receipt','IF','IR','On time','Notes'];
const LINE_COLS=['Category','Status','TO #','PO','SKU','Spec','Shipper','Receiver','Broker','Pickup Date','Delivery Date','Qty ordered','Qty received','Qty (Cases)','Qty (Pallets)','IF #','IR #','On time'];
const CI=n=>TRK_COLS.indexOf(n);
function trkStatus(L){if(L.status==='Delivered')return postedAll(L)?'Closed':'Delivered';if(L.status==='In Progress')return 'Departed';if(L.nb)return 'Quoted';return brkOf((L.tos||[]).length?L.tos:[poNo(L)],L.ext?null:L)?'Booked':'Coordinated'}
/* SHW:start NetSuite Superhighway inside the dashboard (Derek 12/9 23:28). The TO Paperwork Board artifact (EdbHQ7qRAdzcRkshiEeb8a)
   stays the backend: it collects, files and checks every packing list, receipt sheet and BOL and publishes shw.json. The daily refresh
   copies that file here as sh/shw.json; this is the only screen people use. Superhighway rules (Derek 12/9 23:28, all three):
   packing list + receipt are required, BOL is shown but not counted; a document is past due after 1 business day; its lanes only
   (RealCold, ColdTrack, Core X, First Logistics, Hershey outbound are not tracked; RoadTex hidden) until those lanes are built.
   Push approvals live in this page's db (pushes/<TO>, editors only); Claude posts approved pushes to NetSuite and marks them pushed. */
let SHW=null;
const SH={err:'',push:{},sub:false,open:new Set(),ed:{},q:'',win:'30',loc:'all',slot:'all',set:'missing'};
function shwLoad(){
  if(SHW||S._shwL)return;S._shwL=1;
  fetch('sh/shw.json').then(r=>{if(!r.ok)throw new Error('HTTP '+r.status);return r.json()})
    .then(j=>{SHW=j;SHW.by={};for(const t of j.docsets||[])SHW.by[t.to]=t;SHW.up={};for(const u of j.upcoming||[])SHW.up[u.to]=u;S._iss=null;if(S.M)render()})
    .catch(()=>{SH.err='Superhighway paperwork did not load. Refresh the page to try again.';if(S.M)render()});
}
function shPushSub(){
  if(SH.sub||!MAN.db)return;SH.sub=true;
  try{MAN.db.collection('pushes').onSnapshot(s=>{const m={};for(const d of s.docs){const v=d.data();if(v&&v.status!=='cancelled')m[d.id]=v}SH.push=m;if(S.M)render()},()=>{})}catch(e){}
}
const shSet=t=>(SHW&&SHW.by[t])||null;
const shInWin=x=>!x.due||(Date.parse(SHW.asof)-Date.parse(x.due))/864e5<=+SH.win;
const shSlots=t=>t.slots.filter(x=>x.required&&shInWin(x));
const shBol=t=>t.slots.find(x=>x.slot==='BOL');
const shPortal=x=>x.have&&x.doc&&(x.doc.wise||x.doc.evista)&&!x.doc.drive;
const shCls=x=>!x.have?((x.open||0)<=1?'notdue':'missing'):(shPortal(x)||x.lag==null)?'nodate':x.lag<=1?'ontime':'late';
const shWhere=d=>d.wms?'WMS export':d.folder?'TO folder':d.drive?'Drive':d.wise?'WISE':d.evista?'e-Vista':/mail\.google/.test(d.url||'')?'Email':'Report';
const shR=t=>t.recon||{ns:{if:[],ir:[],closed:false},lines:[],flags:[],need:{if:false,ir:false},done:false};
const shPush=to=>SH.push[to]||null;
const shDone=t=>shR(t).done||(shPush(t.to)||{}).status==='pushed';
const shFlagged=t=>shR(t).flags.some(f=>f.v!=='PASS');
const shNum=v=>/^[\d,.]+/.test(v||'');
const shReady=t=>{const r=shR(t);if(shDone(t)||shFlagged(t)||!r.lines.length)return false;
  const a=r.need.if&&r.lines.every(l=>shNum(l.pl)||shNum(l.bol)||shNum(l.wms_out)),b=r.need.ir&&r.lines.every(l=>shNum(l.rc)||shNum(l.wms_in));return a||b};
const shAll=()=>!SHW?[]:(SHW.docsets||[]).filter(t=>t.scope).flatMap(t=>shSlots(t).map(x=>Object.assign({},x,{t})));
/* one truck: worst state of its TOs for a document */
function shTruck(r,sl){
  if(!r.tos.length)return {st:'na',why:'Not a TO: the Superhighway tracks transfer orders'};
  if(!SHW)return {st:SH.err?'na':'load',why:SH.err};
  let best=null;
  for(const to of r.tos){const t=shSet(to);if(!t)continue;
    if(!t.scope)return {st:'na',why:'Lane not tracked by the Superhighway yet'};
    const x=t.slots.find(s=>s.slot===sl);if(!x)continue;
    const ck=x.have&&x.doc&&x.doc.check?x.doc.check.v:'',rk=x.have?(ck==='BAD'?3:ck==='REVIEW'?1:0):shCls(x)==='missing'?4:2;
    if(!best||rk>best.rk)best={x,rk}}
  if(best)return best.x.have?{st:'ok',x:best.x}:{st:shCls(best.x)==='missing'?'reach':'due',x:best.x};
  const u=r.tos.map(t=>SHW.up[t]).find(Boolean);
  if(u&&!u.scope)return {st:'na',why:'Lane not tracked by the Superhighway yet'};
  if(!u&&r.L.status==='Delivered'&&r.dd&&r.dd>=add(SHW.asof,-(+SHW.windowDays||30)))return {st:'na',why:'Lane not tracked by the Superhighway yet'};   /* delivered in its window but not in it = excluded lane */
  return {st:'nyd',why:u?'Not delivered yet: the Superhighway starts the clock at delivery':'Not in the Superhighway window (delivered in the last 30 days, or booked)'};
}
function shCell(s){
  if(s.st==='load')return '<span class="mute" title="Loading the Superhighway">…</span>';
  if(s.st==='na')return `<span class="mute" title="${esc(s.why||'')}">n/a</span>`;
  if(s.st==='nyd')return `<span class="mute" title="${esc(s.why||'Not due yet')}">·</span>`;
  const x=s.x;
  if(s.st==='ok'){const d=x.doc||{},u=d.drive||d.url,ck=d.check&&d.check.v,c=ck==='BAD'?'t-bad':ck==='REVIEW'?'t-watch':'t-good';
    return `<a class="doc ${c}" href="${esc(u)}" target="_blank" rel="noopener" title="${esc(d.name||'')} · ${esc(shWhere(d))}${d.src?' · '+esc(d.src):''}${ck?' · check '+esc(ck)+(d.check.why?': '+esc(d.check.why):''):''}">${ck==='BAD'?'✗':ck==='REVIEW'?'?':'✓'}</a>`}
  if(s.st==='reach')return `<b class="t-bad" title="Missing ${x.open} business days since the truck ${x.event==='departed'?'left':'arrived'} ${x.due?fmt(x.due):''}. Expected from ${esc(x.loc)}: request it (Paperwork view)">${x.open}d</b>`;
  return `<span class="t-watch" title="Due ${x.due?fmt(x.due):''}, expected from ${esc(x.loc)}">due</span>`;
}
const shCSV=s=>s.st==='ok'?'Yes'+(s.x.doc&&s.x.doc.check&&s.x.doc.check.v!=='PASS'?' ('+s.x.doc.check.v+')':''):s.st==='reach'?'Missing '+s.x.open+'d · request':s.st==='due'?'Due':s.st==='na'?'n/a':s.st==='load'?'':'Not due';
/* site requests (Derek 12/7): one Gmail draft per site for its missing documents; never names another partner */
const shCode=loc=>((SHW&&SHW.siteCodes)||{})[loc]||String(loc).toUpperCase().replace(/[^A-Z]/g,'');
const shSite=loc=>(((SHW&&SHW.outreach)||{}).sites||{})[shCode(loc)]||null;
const SH_CC=['logistics@davidprotein.com'];
const shGmail=o=>'https://mail.google.com/mail/?'+Object.entries(Object.assign({view:'cm',fs:'1'},o)).map(([k,v])=>k+'='+encodeURIComponent(v)).join('&');
function shDraftUrl(loc){
  const M=shAll().filter(x=>x.loc===loc&&!x.have&&shCls(x)==='missing').sort((a,b)=>(b.open||0)-(a.open||0));if(!M.length)return null;
  const o=shSite(loc)||{},to=o.to||[],cc=(o.cc||[]).filter(x=>!SH_CC.includes(x)).concat(SH_CC);
  const pl=M.filter(x=>x.slot==='Packing list').length,rc=M.length-pl;
  const what=[pl?`${pl} packing list${pl>1?'s':''}`:'',rc?`${rc} receipt sheet${rc>1?'s':''}`:''].filter(Boolean).join(' and ');
  const lines=M.map(x=>`${x.t.to}: ${x.slot==='Packing list'?'packing list or signed BOL, truck left your site':'signed receipt sheet, truck arrived at your site'} ${x.due?fmt(x.due):''}`).join('\n');
  return shGmail({to:to.join(','),cc:cc.join(','),su:`DP DOCS | ACTION NEEDED | ${shCode(loc)} | ${M.length} document${M.length>1?'s':''}`,body:`Hi team,\n\nWe are missing ${what} from your site:\n\n${lines}\n\nCould you send those over when you get a chance?\n\nThank you,`});
}
function shReq(loc){const o=shSite(loc);
  if(o&&o.open&&o.thread_id)return `<a class="lnk2" href="https://mail.google.com/mail/#all/${esc(o.thread_id)}" target="_blank" rel="noopener">Thread</a> <span class="sub">${o.first_sent?fmt(o.first_sent):''}${o.touches>1?' · '+(o.touches-1)+' follow-up'+(o.touches>2?'s':''):''}</span>`;
  const u=shDraftUrl(loc);return u?`<a class="btnlink" href="${esc(u)}" target="_blank" rel="noopener">Draft request</a>${o&&o.to&&o.to.length?'':' <span class="sub">no contact on file</span>'}`:'<span class="mute">·</span>'}
function shExcUrl(t,f){   /* exception email (Sam's structure, Derek 12/9) */
  const slot=(f.slot||'').split('/')[0],s=t.slots.find(x=>x.slot===slot)||{},o=shSite(s.loc||'')||{},wrong=/^Wrong load/.test(f.why||'');
  const docw=slot==='Receipt'?'receipt sheet':'packing list',when=(s.event==='departed'||slot!=='Receipt')?'left':'arrived at';
  const shipped=shR(t).lines.map(l=>`${l.item}: ${l.pl||l.bol||l.if||l.to}`).join('\n');
  return shGmail({to:(o.to||[]).join(','),cc:(o.cc||[]).filter(x=>!SH_CC.includes(x)).concat(SH_CC).join(','),
    su:wrong?`DP DOCS | ${shCode(s.loc||'')} | ${t.to} ${docw}`:`Discrepancy on ${t.to} ${docw} (David Protein)`,
    body:wrong?`Hi team,\n\nThe ${docw} we have for ${t.to} shows a different TO. Could you send the ${docw} for ${t.to}, truck ${when} your site ${s.due?fmt(s.due):''}?\n\nThank you,`
      :`Hi team,\n\nI'm reconciling ${t.to} and the ${docw} doesn't line up with what shipped. Before we correct anything, I need to find out whether the product is different or whether it was keyed wrong.\n\nShipped:\n${shipped}\n\nOn the ${docw}: ${f.why}\n\nCould your team check the pallet tags and case labels and send photos? If the labels match what shipped, please correct the ${docw} and send the corrected copy on this email.\n\nThank you,`});
}
const shVal=v=>!v?'<span class="mute">·</span>':/^(n\/c|not read)$/.test(v)?`<span class="mute">${esc(v)}</span>`:v==='wrong doc'?'<b class="t-bad">wrong doc</b>':esc(v);
const shRec=(l,k,dr)=>{const v=l[k],wv=l['wms_'+dr];if(shNum(v)||!wv)return shVal(v);const w=(l.wsrc||{})[dr]||{};
  return `<span title="${esc(w.src||'')} ${w.date?esc(fmt(w.date)):''}${w.raw?' · '+esc(w.raw):''}${(w.lots||[]).length?' · lots '+esc(w.lots.join(', ')):''}">${shVal(wv)}</span><div class="sub" style="font-size:10px">WMS export</div>`};
function shDocLink(x){const d=x.doc,u=d.drive||d.url,ck=d.check;
  return `<div class="shdl"><span class="shw">${esc(shWhere(d))}</span><a href="${esc(u)}" target="_blank" rel="noopener">${esc(d.name)}</a>${ck?`<span class="shck ${esc(ck.v)}" title="${esc(ck.why||'')}">${ck.v==='PASS'?'Checked':ck.v==='BAD'?'Bad document':'Review'}</span>`:''}<div class="sub">${esc(d.src||'')}${x.lag==null?'':x.lag===0?' · same day':' · '+x.lag+' bd after the truck moved'}${d.folder?` · <a href="${esc(d.folder)}" target="_blank" rel="noopener">TO folder</a>`:''}</div></div>`}
function shMiss(x){return `<div><b class="t-bad">Missing</b><div class="sub">${x.open==null?'No move date':`${x.open} bd since the truck ${x.event==='departed'?'left':'arrived'} ${x.due?fmt(x.due):''} (${esc(String(x.dueSrc||'').toLowerCase())})`}</div><div class="sub">Expected from <b>${esc(x.loc)}</b></div></div>`}
/* the Superhighway's TO detail: document check, NetSuite vs paperwork, push approval */
function shDetail(t){
  const r=shR(t),p=shPush(t.to);
  const flags=r.flags.length?r.flags.map(f=>`<div class="sub" style="margin:3px 0"><b class="${f.v==='PASS'?'t-good':f.v==='BAD'?'t-bad':'t-watch'}">${f.v==='PASS'?'Passed':f.v==='BAD'?'Bad document':'Review'}</b> · ${esc(f.slot)} · ${f.drive?`<a href="${esc(f.drive)}" target="_blank" rel="noopener">${esc(f.doc)}</a>`:esc(f.doc)} · ${esc(f.why)}${f.v!=='PASS'&&f.kind!=='wms'?` · <a href="${esc(shExcUrl(t,f))}" target="_blank" rel="noopener">Draft email to the site</a>`:''}</div>`).join(''):'<div class="sub">No document read yet.</div>';
  const b=shBol(t),docs=t.slots.map(x=>`<div style="margin:4px 0"><b class="sub">${esc(x.slot)}${x.required?'':' (shown, not counted)'}</b>${x.have?shDocLink(x):(x.slot==='BOL'?'<div class="sub">None filed</div>':shMiss(x))}</div>`).join('');
  const lines=r.lines.map((l,i)=>`<tr><td><b>${esc(l.item)}</b></td><td class="num ns">${shVal(l.to)}</td><td class="num ns">${shVal(l.if)}</td><td class="num ns">${shVal(l.ir)}</td><td class="num">${shRec(l,'pl','out')}</td><td class="num">${shVal(l.bol)}</td><td class="num">${shRec(l,'rc','in')}</td><td><input class="shpv" data-k="${esc(t.to)}|${i}" value="${esc(SH.ed[t.to+'|'+i]??l.push)}" aria-label="Quantity to push for ${esc(l.item)}" title="From ${esc(l.psrc||'NetSuite')}" ${MAN.can?'':'disabled'}>${/^WMS/.test(l.psrc||'')?'<div class="sub" style="font-size:10px">WMS export</div>':''}</td></tr>`).join('');
  const kinds=[r.need.if?'IF':null,r.need.ir?'IR':null].filter(Boolean);
  const btns=!MAN.db?'<span class="sub">Approving a push needs the page opened in Claude.</span>'
    :!MAN.can?'<span class="sub">Only editors of this page can approve a push.</span>'
    :p&&p.status==='approved'?`<span class="sub t-watch">Approved ${p.at?fmt(p.at.slice(0,10)):''}: ${esc((p.kinds||[]).join(' + '))}. Not in NetSuite yet.</span> <button data-sh="cancel" data-v="${esc(t.to)}">Cancel</button>`
    :p&&p.status==='pushed'?`<span class="sub t-good">Pushed ${esc(fmt(String(p.pushedAt||p.at||'').slice(0,10)))}${p.result?': '+esc(p.result):''}</span>`
    :(kinds.length?[`<button class="on" data-sh="push" data-v="${esc(t.to)}" data-k="${kinds.join('+')}">Approve for NetSuite: create ${kinds.join(' + ')}</button>`]:[])
      .concat(r.ns.if.length||r.ns.ir.length?[`<button data-sh="push" data-v="${esc(t.to)}" data-k="UPDATE">Approve for NetSuite: update ${esc([...r.ns.if,...r.ns.ir].join(', '))}</button>`]:[]).join(' ')||'<span class="sub">Nothing to post.</span>';
  return `<div class="shdet"><div class="shdh"><b>${esc(t.to)}</b> · ${esc(t.origin)} → ${esc(t.dest)}${t.delivered?' · delivered '+fmt(t.delivered):''} · NetSuite ${shNs(t)}</div>
    <div class="shg"><div><div class="shgl">Documents</div>${docs}</div><div><div class="shgl">Document check</div>${flags}</div></div>
    <div class="shgl" style="margin-top:8px">NetSuite vs paperwork</div><div class="scroll"><table class="recon"><thead><tr><th>Item</th><th class="num ns">NS TO</th><th class="num ns">NS IF</th><th class="num ns">NS IR</th><th class="num">Shipping record</th><th class="num">BOL</th><th class="num">Receiving record</th><th>Push</th></tr></thead><tbody>${lines||'<tr><td colspan="8" class="sub">No NetSuite lines in this build.</td></tr>'}</tbody></table></div>
    <div class="bar" style="margin-top:8px">${btns}</div></div>`;
}
function shNs(t){const n=shR(t).ns;if(n.closed&&!n.if.length)return '<span class="sub">closed</span>';
  return `${n.if.length?`<span class="t-good">${esc(n.if.join(', '))}</span>`:'<span class="t-bad">no IF</span>'} · ${n.ir.length?`<span class="t-good">${esc(n.ir.join(', '))}</span>`:'<span class="t-bad">no IR</span>'}`}
function shPushTxt(t){const p=shPush(t.to);
  if(p&&p.status==='pushed')return '<span class="t-good">Pushed</span>';if(p&&p.status==='approved')return '<span class="t-watch">Approved, not posted</span>';
  if(shDone(t))return '<span class="sub">Done</span>';if(shReady(t))return '<span class="t-good">Ready to push</span>';if(shFlagged(t))return '<span class="t-bad">Check flags</span>';return '<span class="sub">Waiting on documents</span>'}
async function shApprove(to,kinds){
  const t=shSet(to);if(!t||!MAN.db||!MAN.can)return;
  const lines=shR(t).lines.map((l,i)=>({item:l.item,qty:String(SH.ed[to+'|'+i]??l.push)}));
  const doc={to,kinds:kinds==='UPDATE'?['UPDATE']:kinds.split('+'),lines,at:new Date().toISOString(),status:'approved',nsIF:shR(t).ns.if,nsIR:shR(t).ns.ir,src:'dashboard'};
  try{const u=await window.claude.use('user');doc.by=u?await u.id():null}catch(e){}
  try{await MAN.db.collection('pushes').doc(to).set(typeof lgCopy==='function'?lgCopy(doc):doc);SH.push[to]=doc;SH.err=''}catch(e){SH.err='The approval was not saved. Try again.'}
  render();
}
async function shCancel(to){if(!MAN.db||!MAN.can)return;try{await MAN.db.collection('pushes').doc(to).update(typeof lgCopy==='function'?lgCopy({status:'cancelled'}):{status:'cancelled'});delete SH.push[to]}catch(e){SH.err='The cancel was not saved. Try again.'}render()}
/* Paperwork view (All shipments > Trucks > Paperwork): the Superhighway's tiles, missing board and documents by TO */
function shTiles(){
  const fx=x=>(SH.loc==='all'||x.loc===SH.loc)&&(SH.slot==='all'||x.slot===SH.slot);
  const A=shAll().filter(fx),have=A.filter(x=>x.have),pd=A.filter(x=>shCls(x)==='missing'),on=A.filter(x=>shCls(x)==='ontime').length,timed=A.filter(x=>['ontime','late','missing'].includes(shCls(x))).length;
  const T=(SHW.docsets||[]).filter(t=>t.scope&&shSlots(t).some(fx)),done=T.filter(t=>shSlots(t).filter(fx).every(x=>x.have));
  const card=(k,v,s)=>`<div class="hl static"><div class="row"><span>${k}</span></div><div class="val">${v}</div><div class="sup">${s}</div></div>`;
  return `<div class="hls" style="grid-template-columns:repeat(auto-fit,minmax(190px,1fr))">`+
    card('Completeness',A.length?Math.round(100*have.length/A.length)+'<small>%</small>':na('Nothing due'),`${have.length} of ${A.length} documents on file`)+
    card('On time',timed?Math.round(100*on/timed)+'<small>%</small>':na('Nothing timed'),`${on} of ${timed} within 1 business day of the truck moving`)+
    card('Missing, past due',`<span class="${pd.length?'t-bad':''}">${pd.length}</span>`,pd.length?`oldest ${Math.max(...pd.map(x=>x.open||0))} business days`:'none')+
    card('Complete TO sets',T.length?Math.round(100*done.length/T.length)+'<small>%</small>':na('No TOs'),`${done.length} of ${T.length} delivered TOs with both documents`)+`</div>`;
}
const shHay=t=>t._h??=[t.to,t.origin,t.dest,t.delivered,...t.slots.flatMap(x=>[x.slot,x.loc,x.doc&&x.doc.name,x.doc&&x.doc.src])].filter(Boolean).join(' ').toLowerCase();
const shQ=h=>!SH.q||SH.q.toLowerCase().split(/\s+/).filter(Boolean).every(w=>h.includes(w));
function shPaperwork(){
  if(!SHW)return SH.err?`<div class="empty">${esc(SH.err)}</div>`:'<div class="empty">Loading the Superhighway…</div>';
  const opt=(v,l,cur)=>`<option value="${esc(v)}" ${cur===v?'selected':''}>${esc(l)}</option>`;
  const locs=[...new Set(shAll().map(x=>x.loc))].sort();
  let h=shTiles()+`<div class="bar" style="margin:12px 0 4px;gap:8px">
    <select data-sh="set" aria-label="Show">${opt('missing','Missing paperwork, by site',SH.set)}${opt('open','Documents by TO: open work',SH.set)}${opt('ready','Ready to push to NetSuite',SH.set)}${opt('flagged','Flagged documents',SH.set)}${opt('incomplete','Incomplete sets',SH.set)}${opt('all','Every TO, including done',SH.set)}</select>
    <select data-sh="win" aria-label="Window">${opt('7','Delivered in the last 7 days',SH.win)}${opt('30','Last 30 days',SH.win)}</select>
    <select data-sh="loc" aria-label="Site">${opt('all','All sites',SH.loc)}${locs.map(l=>opt(l,l,SH.loc)).join('')}</select>
    <select data-sh="slot" aria-label="Document">${opt('all','Packing lists and receipts',SH.slot)}${opt('Packing list','Packing lists only',SH.slot)}${opt('Receipt','Receipts only',SH.slot)}</select></div>`;
  const sm=x=>(SH.loc==='all'||x.loc===SH.loc)&&(SH.slot==='all'||x.slot===SH.slot);
  if(SH.set==='missing'){
    const M=shAll().filter(x=>!x.have&&sm(x)&&shQ(shHay(x.t)));
    if(!M.length)return h+'<div class="empty">Nothing missing for these filters.</div>';
    const by={};for(const x of M)(by[x.loc]=by[x.loc]||[]).push(x);
    h+=`<div class="trk-w"><table class="trk trk-p shm"><thead><tr><th>TO</th><th>Lane</th><th>Missing</th><th class="num">Bd since truck moved</th><th>Moved</th><th>On file for this TO</th><th>Request</th></tr></thead><tbody>`;
    for(const l of Object.keys(by).sort((a,b)=>by[b].length-by[a].length)){
      const g={};for(const x of by[l])(g[x.t.to]=g[x.t.to]||{t:x.t,xs:[]}).xs.push(x);
      const G=Object.values(g).sort((a,b)=>Math.max(...b.xs.map(x=>x.open||0))-Math.max(...a.xs.map(x=>x.open||0)));
      h+=`<tr class="shgrp"><td colspan="5"><b>${esc(l)}</b> · ${by[l].length} document${by[l].length>1?'s':''} on ${G.length} TO${G.length>1?'s':''}</td><td colspan="2" style="text-align:right">${shReq(l)}</td></tr>`;
      for(const {t,xs} of G){const o=Math.max(...xs.map(x=>x.open||0)),x=xs[0],dr=(SHW.drafts||{})[t.to];
        const others=shSlots(t).filter(s=>s.have).map(s=>`<a href="${esc(s.doc.drive||s.doc.url)}" target="_blank" rel="noopener">${esc(s.slot)}</a>`).join(' · ')||'<span class="sub">None</span>';
        h+=`<tr><td><button class="lnk" data-sh="open" data-v="${esc(t.to)}">${esc(t.to)} ${SH.open.has(t.to)?'▴':'▾'}</button></td><td>${esc(t.origin)} → ${esc(t.dest)}</td><td><b class="${o>5?'t-bad':o>1?'t-watch':'sub'}">${xs.map(x=>esc(x.slot)).join(' + ')}</b></td><td class="num">${x.open==null?na('No move date'):o}</td><td>${x.due?fmt(x.due):''} <span class="sub">${esc(x.dueSrc||'')}</span></td><td>${others}</td><td>${dr?`<a href="${esc(dr.url)}" target="_blank" rel="noopener">Gmail draft</a>`:'<span class="sub">·</span>'}</td></tr>`+
          (SH.open.has(t.to)?`<tr class="shdr"><td colspan="7">${shDetail(t)}</td></tr>`:'')}}
    return h+'</tbody></table></div>';
  }
  const keep=t=>SH.set==='all'||(SH.set==='open'&&!shDone(t))||(SH.set==='ready'&&shReady(t))||(SH.set==='flagged'&&shFlagged(t))||(SH.set==='incomplete'&&!shSlots(t).every(x=>x.have));
  const T=(SHW.docsets||[]).filter(t=>t.scope&&shSlots(t).some(sm)&&keep(t)&&shQ(shHay(t))).sort((a,b)=>String(b.delivered||'').localeCompare(String(a.delivered||'')));
  const cell=(t,sl)=>{const x=shSlots(t).find(s=>s.slot===sl);if(!x)return `<span class="sub">${sl==='Packing list'?'Not tracked for this origin':'Not due'}</span>`;return x.have?shDocLink(x):shMiss(x)};
  h+=`<p class="sub">${T.length} TOs${SH.set==='open'?' · done in NetSuite hidden':''}</p><div class="trk-w"><table class="trk trk-p shm"><thead><tr><th>TO</th><th>Lane</th><th>Delivered</th><th>Shipping record</th><th>Receiving record</th><th>NetSuite and next step</th></tr></thead><tbody>`+
    T.slice(0,500).map(t=>`<tr><td><button class="lnk" data-sh="open" data-v="${esc(t.to)}">${esc(t.to)} ${SH.open.has(t.to)?'▴':'▾'}</button></td><td>${esc(t.origin)} → ${esc(t.dest)}</td><td>${t.delivered?fmt(t.delivered):''}</td><td>${cell(t,'Packing list')}</td><td>${cell(t,'Receipt')}</td><td>${shNs(t)}<div>${shPushTxt(t)}</div></td></tr>`+(SH.open.has(t.to)?`<tr class="shdr"><td colspan="6">${shDetail(t)}</td></tr>`:'')).join('')+'</tbody></table></div>';
  return h;
}
/* All shipments > Scorecard: paperwork completeness and timing by site (the Superhighway's Completeness and timing tab) */
function shBySite(){
  if(!SHW)return SH.err?'':`<h2 style="margin-top:24px">Paperwork by site</h2><div class="empty">Loading the Superhighway…</div>`;
  const NOT=/^(RM Palmer|\d+ .*Rd|Unknown)/,K=['ontime','late','missing','nodate','notdue'];
  const roll=L=>{const o={n:L.length};for(const k of K)o[k]=L.filter(x=>shCls(x)===k).length;o.have=o.ontime+o.late+o.nodate;o.timed=o.ontime+o.late+o.missing;const lg=L.filter(x=>['ontime','late'].includes(shCls(x))).map(x=>x.lag);o.avg=lg.length?lg.reduce((a,b)=>a+b,0)/lg.length:null;return o};
  const S0=shAll().filter(x=>!NOT.test(x.loc)),locs=[...new Set(S0.map(x=>x.loc))];
  const R=locs.map(l=>({l,...roll(S0.filter(x=>x.loc===l)),pl:roll(S0.filter(x=>x.loc===l&&x.slot==='Packing list')),rc:roll(S0.filter(x=>x.loc===l&&x.slot==='Receipt'))})).sort((a,b)=>b.missing-a.missing||b.n-a.n),A=roll(S0);
  const pc=(a,b)=>b?Math.round(100*a/b):null,tone=(v,g,o)=>v==null?'':v>=g?'t-good':v>=o?'t-watch':'t-bad';
  const pcc=(v,g,o,s)=>v==null?'<span class="mute">·</span>':`<b class="${tone(v,g,o)}">${v}%</b>${s?` <span class="sub">${s}</span>`:''}`;
  const avg=v=>v==null?'<span class="mute">·</span>':v<0.05?'0.0':v.toFixed(1),sp=r=>!r.n?'<span class="mute">·</span>':`${r.have}/${r.n}${r.missing?` <b class="t-bad">−${r.missing}</b>`:''}`;
  return `<h2 style="margin-top:24px">Paperwork by site</h2><p class="sub">NetSuite Superhighway, last ${esc(SH.win)} days: every delivered TO needs its packing list from the origin and its receipt sheet from the destination. On time = on file within 1 business day of the truck moving. As of ${esc(SHW.asof)}.</p>
    <div class="scroll"><table><thead><tr><th>Site</th><th class="num">Missing</th><th class="num">Avg bd</th><th class="num">Complete</th><th class="num">On time</th><th class="num">Packing lists</th><th class="num">Receipt sheets</th><th>Request</th></tr></thead><tbody>
    <tr><td><b>All sites</b></td><td class="num">${A.missing}</td><td class="num">${avg(A.avg)}</td><td class="num">${pcc(pc(A.have,A.n),90,60,A.have+'/'+A.n)}</td><td class="num">${pcc(pc(A.ontime,A.timed),80,50,A.ontime+'/'+A.timed)}</td><td></td><td></td><td></td></tr>`+
    R.map(r=>`<tr><td><button class="lnk" data-sh="site" data-v="${esc(r.l)}">${esc(r.l)}</button></td><td class="num">${r.missing?`<b class="t-bad">${r.missing}</b>`:'<span class="mute">0</span>'}</td><td class="num">${avg(r.avg)}</td><td class="num">${pcc(pc(r.have,r.n),90,60)}</td><td class="num">${pcc(pc(r.ontime,r.timed),80,50)}</td><td class="num">${sp(r.pl)}</td><td class="num">${sp(r.rc)}</td><td>${r.missing?shReq(r.l):'<span class="mute">·</span>'}</td></tr>`).join('')+`</tbody></table></div>
    <details style="margin-top:10px"><summary class="sub">Where the paperwork comes from, and the rules</summary><ul class="sub">
    <li>Freight inbox: the collector files every partner packing list, receipt sheet, POD and BOL into a Drive folder per TO. UNIS WISE and Summit e-Vista paperwork are linked from the portals; the UNIS nightly and Summit inventory history WMS exports fill in shipped and received quantities when the paperwork cannot be pulled.</li>
    <li>Every delivered TO needs its packing list (origin) and receipt sheet or POD (destination). A signed non-Owlery BOL counts as the packing list; Owlery's own pre-move BOL and packing list never count. Turkey Hill outbound is not tracked.</li>
    <li>Past due after 1 business day from the truck moving (WMS date first, else Owlery actual). Lanes not tracked yet: RealCold, ColdTrack, Core X, First Logistics, Hershey outbound; RoadTex hidden.</li>
    <li>Document check: each filed document is read against its NetSuite TO (TO printed on it, lots, quantity per item, item codes). Bad = another TO, or a quantity in NetSuite's unit off by more than 10%; Review = 2 to 10% off, an item not on the TO, or nothing readable.</li>
    <li>Push to NetSuite: open a TO, check or edit the quantities, approve (editors only). Nothing posts until Claude runs the push, which creates or updates the IF / IR and marks it pushed.</li>
    <li>Backend: ${SHW.folders?Object.entries(SHW.folders).map(([k,u])=>`<a href="${esc(u)}" target="_blank" rel="noopener">${esc(k)}</a>`).join(' · '):''}${SHW.docLog?` · <a href="${esc(SHW.docLog)}" target="_blank" rel="noopener">Document log</a>`:''}</li></ul></details>`;
}
document.addEventListener('click',e=>{const b=e.target.closest('[data-sh]');if(!b||b.tagName==='SELECT')return;const k=b.dataset.sh,v=b.dataset.v;
  if(k==='open'){SH.open.has(v)?SH.open.delete(v):SH.open.add(v);render()}
  else if(k==='push')shApprove(v,b.dataset.k);
  else if(k==='cancel')shCancel(v);
  else if(k==='site'){SH.loc=v;SH.set='missing';S.tl='pw';S.tab='trucks';render();window.scrollTo(0,0)}});
document.addEventListener('change',e=>{const b=e.target.closest&&e.target.closest('select[data-sh]');if(!b)return;SH[b.dataset.sh]=b.value;render()});
document.addEventListener('input',e=>{const t=e.target;if(t.classList&&t.classList.contains('shpv')){SH.ed[t.dataset.k]=t.value;return}
  if(t.id==='shq'){SH.q=t.value;const p=t.selectionStart;render();const n=document.getElementById('shq');if(n){n.focus();try{n.setSelectionRange(p,p)}catch(e){}}}});
/* SHW:end */

/* Close-out documents per truck: BOL, packing list, receipt from the NetSuite Superhighway (SHW block), IF and IR from NetSuite (NSX).
   Superhighway rules (Derek 12/9 23:28): packing list + receipt counted, BOL shown only; past due after 1 business day. */
const REACH=1;
const DOCS=[['bol','BOL','BOL'],['pl','Packing list','PL'],['rec','Receipt','Rcpt'],['if','IF','IF'],['ir','IR','IR']];
function docState(r,T){
  const L=r.L,tos=r.tos,picked=L.status==='Delivered'||L.status==='In Progress'||!!(r.fs&&r.fs.length),deliv=L.status==='Delivered';
  const b=shTruck(r,'BOL');
  const out={bol:b.st==='reach'||b.st==='due'?{st:'nyd',why:'No BOL filed (shown, not counted: the packing list is the shipping record)'}:b,pl:shTruck(r,'Packing list'),rec:shTruck(r,'Receipt')};
  for(const sl of ['if','ir']){let done=null,na=!tos.length;const dd=sl==='if'?(picked?r.pd:null):(deliv?r.dd:null);
    if(!na&&sl==='if'&&r.fs.length)done={t:r.fs.map(x=>x[0]).join(' ')};
    if(!na&&sl==='ir'&&r.rs.length)done={t:r.rs.map(x=>x[0]).join(' '),part:!tos.every(x=>tDone(x)||!toStat(x))};
    const late=!done&&!na&&dd&&dd<=T?bdCount(dd,T):null;
    out[sl]={ns:1,done,due:dd,late,st:done?(done.part?'part':'ok'):na?'na':dd==null?'nyd':late>REACH?'reach':'due'}}
  return out}
const docCSV=x=>x.ns?(x.st==='ok'?x.done.t:x.st==='part'?x.done.t+' (part)':x.st==='na'?'n/a':x.st==='nyd'?'Not due':x.st==='reach'?'Missing '+x.late+'d':'Due'):shCSV(x);
function docCell(x){
  if(!x.ns)return shCell(x);
  if(x.st==='ok'||x.st==='part')return `<span class="t-good" title="${esc(x.done.t)}">✓${x.st==='part'?'<span class="sub"> part</span>':''}</span>`;
  if(x.st==='na')return '<span class="mute" title="Not a TO">n/a</span>';
  if(x.st==='nyd')return '<span class="mute" title="Not due yet">·</span>';
  if(x.st==='reach')return `<b class="t-bad" title="Due ${fmt(x.due)}, ${x.late} business days ago: post it in NetSuite">${x.late}d</b>`;
  return `<span class="t-watch" title="Due ${fmt(x.due)}">due</span>`}
function docsTxt(tos){const DD=tos.map(t=>(EXT.docs||{})[t]).filter(Boolean);const has=k=>DD.some(x=>x[k]);return tos.length?['BOL','PL','Receipt'].map((l,i)=>l+(has(['bol','pl','rec'][i])?' ✓':' —')).join(' · '):''}
/* Global trucks = every truck still open in NetSuite (Derek 12/9 20:27): once the IF and IR are posted it drops off here
   and lives only in its category's Trucks. NetSuite superhighway (IF/IR to post, docs) is merged in. */
function trkRows(M){
  const T=M.T,I=issuesOf(M),iss=new Map();for(const x of I){const a=iss.get(x.L)||[];a.push(x.t);iss.set(x.L,a)}
  const sp=v=>v?[String(v).slice(0,10),String(v).length>10?String(v).slice(11,16):'']:['',''];
  const out=[];
  for(const L of M.loads){if(/^NB-/.test(L.id)||postedAll(L))continue;
    const c=catOf(L),tos=(L.tos||[]).filter(Boolean),t0=tos[0],oa=t0&&typeof OWLAPI!=='undefined'&&OWLAPI.loads[t0],e=(t0&&EXT.to[t0])||{},b=brkOf(tos.length?tos:[poNo(L)],L.ext?null:L);
    const [pd,pt]=oa?sp(oa.pu.act||oa.pu.sch):[L.p0.d||'',L.p0.t||''],[dd,dt]=oa?sp(oa.dr.act||oa.dr.sch):[L.dN.d||'',L.dN.t||''];
    const sch=oa?String(oa.dr.sch||'').slice(0,10):'',act=oa?String(oa.dr.act||'').slice(0,10):(L.status==='Delivered'?(L.dN.d||''):'');
    const ot=act&&sch?(act<=sch?'On time':'Late '+(dn(act)-dn(sch))+'d'):(!act&&(sch||L.dN.d)&&(sch||L.dN.d)<T?'Late':'');
    const po=(String(L.run||'').match(/^LT\d{4}/)||[])[0]||((L.refs||'').match(/\bLT\d{4}(?:-\d+)?\b/)||[])[0]||((L.refs||'').match(/PO #\s*\d+/)||[])[0]||'';
    const ln=tos.flatMap(t=>(NSXT(t)||{l:[]}).l.map(l=>[t,...l])),fs=tos.flatMap(t=>(NSXT(t)||{f:[]}).f),rs=tos.flatMap(t=>(NSXT(t)||{r:[]}).r);
    const cs=ln.reduce((a,l)=>a+(l[6]||0),0)||e.cs||'',pal=palOf(L)?Math.round(palOf(L)*10)/10:'',sku=ln.length===1?ln[0][1]:ln.length?ln.length+' items':'';
    const row={L,c,ln,ot,po,b,pd,pt,dd,dt,fs,rs,tos,nsx:nsOwedTxt(L,T),v:null};row.ds=docState(row,T);
    row.scr=(iss.get(L)||[]).filter((x,i)=>!/to post over/.test(x)).join('; ');
    const req=['pl','rec'].filter(k=>row.ds[k].st==='reach').map(k=>(k==='pl'?'packing list':'receipt')+' from '+row.ds[k].x.loc),notes=(iss.get(L)||[]).concat(req.length?['Request '+req.join(', ')+' (past due)']:[]);
    if(req.length)row.scr=[row.scr,'Request '+req.join(', ')].filter(Boolean).join('; ');
    row.v=[CATSHORT[c],trkStatus(L),tos.join(' + ')||(c==='po'?'':L.id),po,sku,'',canon(L.p0.loc),'',canon(L.dN.loc),'',b?b.b:'','','',pd,pt,dd,dt,cs,'','','',pal,'',fs.map(x=>x[0]).join(' '),rs.map(x=>x[0]).join(' '),...DOCS.map(([k])=>docCSV(row.ds[k])),ot,notes.join('; ')];
    out.push(row)}
  const grp=r=>r.L.status==='Delivered'?0:((r.dd||'')<add(T,-7)?2:1);   /* delivered with IF/IR to post first, then upcoming, then stale */
  out.sort((a,b)=>grp(a)-grp(b)||String(a.dd||'9').localeCompare(String(b.dd||'9'))||String(a.v[0]).localeCompare(String(b.v[0])));
  return out;
}
function lineRows(R){const out=[];for(const r of R){if(!r.ln.length){out.push({r,v:[r.v[0],r.v[1],r.v[2],r.po,'','',r.v[6],r.v[8],r.v[10],r.pd,r.dd,'','','',r.v[21],r.v[23],r.v[24],r.ot]});continue}
  for(const l of r.ln)out.push({r,v:[r.v[0],r.v[1],l[0],r.po,l[1]||'',l[2]||'',r.v[6],r.v[8],r.v[10],r.pd,r.dd,l[3]==null?'':l[3],l[4]==null?'':l[4],l[6]==null?'':l[6],l[5]==null?'':l[5],r.v[23],r.v[24],r.ot]})}return out}
function trkCSV(M){const q=v=>{v=v==null?'':String(v);return /[",\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v};
  let R=trkRows(M);if(S.tv==='iss')R=R.filter(r=>r.v[CI('Notes')]);const line=S.tl==='line',cols=line?LINE_COLS:TRK_COLS,rows=line?lineRows(R).map(x=>x.v):R.map(r=>r.v);
  const txt='\ufeff'+[cols,...rows].map(a=>a.map(q).join(',')).join('\r\n');
  const fn='Shipments_'+(line?'line_items_':'trucks_')+M.T+'.csv';
  (async()=>{let dl=null;try{dl=window.claude&&window.claude.use?await window.claude.use('downloads'):null}catch(e){}
    if(dl){try{await dl.save({filename:fn,data:txt})}catch(e){}return}
    const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([txt],{type:'text/csv;charset=utf-8'}));a.download=fn;document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},500)})()}
function allTrucks(M){
  shwLoad();shPushSub();
  const T=M.T,R0=trkRows(M),nI=R0.filter(r=>r.v[CI('Notes')]).length,pw=S.tl==='pw',line=S.tl==='line',hq=r=>r._q??=(r.v.join(' ')+' '+r.tos.map(t=>{const d=shSet(t);return d?shHay(d):''}).join(' ')).toLowerCase(),R=(S.tv==='iss'?R0.filter(r=>r.v[CI('Notes')]):R0).filter(r=>shQ(hq(r)));
  const owe=R0.filter(r=>r.nsx).length,nReach=R0.filter(r=>r.ds.pl.st==='reach'||r.ds.rec.st==='reach').length;
  const rc=st=>st==='Delivered'||st==='Closed'?'trk-ok':'';
  const late=r=>{const st=r.v[1];if(!['Quoted','Coordinated','Booked','Departed'].includes(st))return '';const d=st==='Departed'?r.dd:r.pd;if(!d||d>=T)return '';return dn(T)-dn(d)>1?'trk-l2':'trk-l1'};
  const num=new Set(['Qty (Cases)','Qty (Pallets)','Qty ordered','Qty received']);
  const seg=(act,cur,opts)=>`<div class="seg" role="group" style="margin:0">${opts.map(([v,l])=>`<button class="${cur===v?'on':''}" data-act="${act}" data-v="${v}">${l}</button>`).join('')}</div>`;
  const dt=(d,tm)=>d?fmt(d)+(tm&&tm!=='00:00'?' <span class="sub">'+esc(tm)+'</span>':''):'';
  const cat=r=>`<button class="lnk" data-act="catt" data-v="${r.c==='ot'?'all':r.c}">${esc(CATSHORT[r.c])}</button>`;
  const ot=v=>v?`<span class="${/^Late/.test(v)?'t-bad':'t-good'}">${esc(v)}</span>`:'';
  /* screen columns: [header, cell(row), class]; the CSV keeps every tracker column */
  const C=line?[['Category',x=>cat(x.r)],['Status',x=>esc(x.v[1])],['TO #',x=>esc(x.v[2])],['PO',x=>esc(x.v[3])],['SKU',x=>esc(x.v[4])],['Spec',x=>esc(x.v[5])],['Shipper',x=>esc(x.v[6])],['Receiver',x=>esc(x.v[7])],['Broker',x=>esc(x.v[8])],['Pickup',x=>dt(x.v[9])],['Delivery',x=>dt(x.v[10])],['Qty ordered',x=>esc(x.v[11]),'num'],['Qty received',x=>esc(x.v[12]),'num'],['Cases',x=>esc(x.v[13]),'num'],['Pallets',x=>esc(x.v[14]),'num'],['IF #',x=>esc(x.v[15])],['IR #',x=>esc(x.v[16])],['On time',x=>ot(x.v[17])]]
   :[['Category',x=>cat(x.r)],['Status',x=>esc(x.v[1])],['TO #',x=>x.r.tos.some(shSet)?`<button class="lnk" data-sh="open" data-v="${esc(x.r.tos.join('|'))}" title="Paperwork, document check and NetSuite push">${esc(x.v[2])} ${SH.open.has(x.r.tos.join('|'))?'▴':'▾'}</button>`:esc(x.v[2])],['PO',x=>esc(x.v[3])],['SKU',x=>esc(x.v[4])],['Shipper',x=>esc(x.v[6])],['Receiver',x=>esc(x.v[8])],['Broker',x=>esc(x.v[10])],['Pickup',x=>dt(x.r.pd,x.r.pt)],['Delivery',x=>dt(x.r.dd,x.r.dt)],['Cases',x=>esc(x.v[CI('Qty (Cases)')]),'num'],['Pallets',x=>esc(x.v[CI('Qty (Pallets)')]),'num'],
     ...DOCS.map(([k,l,s])=>[l,x=>docCell(x.r.ds[k]),'dc',s]),['On time',x=>ot(x.r.ot),'dc'],['Notes',x=>esc(x.r.scr),'trk-n']];   /* screen notes skip what the document columns already show; the CSV keeps the full note */
  const rows=line?lineRows(R):R.map(r=>({r,v:r.v}));
  let h=`<h2 style="margin-top:20px">Open trucks · ${R0.length}</h2><div class="bar" style="margin:6px 0 4px;align-items:center;gap:10px">${seg('tl',pw?'pw':line?'line':'truck',[['truck','Trucks'],['line','Line items'],['pw','Paperwork']])}${pw?'':seg('tv',S.tv==='iss'?'iss':'all',[['all','All '+R0.length],['iss','Issues only '+nI]])}<input id="shq" type="search" placeholder="Search TO, site, document" value="${esc(SH.q)}" autocomplete="off" aria-label="Search">${pw?'':'<button data-act="dlcsv">Download CSV</button>'}</div>${SH.err?`<p class="manmsg">${esc(SH.err)}</p>`:''}`;
  if(pw)return h+`<p class="sub">NetSuite Superhighway paperwork (as of ${SHW?esc(SHW.asof):'…'}): missing documents by site with a request draft per site, documents by TO with the document check and NetSuite push. Completeness by site is on Scorecard.</p>`+shPaperwork();
  h+=
    `<p class="sub">Every truck still open in NetSuite, across all categories: ${owe} with an IF or IR to post, ${SHW?nReach+' with a packing list or receipt past due':'paperwork loading…'}. Once the IF and IR are posted a truck drops off this list and stays in its category's Trucks. Paperwork from the NetSuite Superhighway (packing list and receipt counted, BOL shown; its lanes only), IF and IR from NetSuite. ✓ on file (? review, ✗ bad document) · <span class="t-watch">due</span> · <b class="t-bad">Nd</b> past due, request it · <span class="mute">·</span> not due · n/a lane not tracked yet. Click a TO for its paperwork and NetSuite push. The CSV keeps every FG Shipment Tracker column.</p>`+
    `<div class="trk-w"><table class="trk trk-p"><thead><tr>${C.map(c=>`<th class="${c[2]==='num'?'num':c[2]==='dc'?'dc':''}"${c[3]?` title="${esc(c[0])}"`:''}>${esc(c[3]||c[0])}</th>`).join('')}</tr></thead><tbody>`+
    rows.map(x=>{const k=x.r.tos.join('|');return `<tr class="${rc(x.r.v[1])||late(x.r)}">${C.map(c=>`<td class="${c[2]||''}">${c[1](x)}</td>`).join('')}</tr>`+(!line&&SH.open.has(k)?`<tr class="shdr"><td colspan="${C.length}">${x.r.tos.map(shSet).filter(Boolean).map(shDetail).join('')}</td></tr>`:'')}).join('')+`</tbody></table></div>`;
  requestAnimationFrame(()=>{const tp=document.querySelector('.top');if(tp)document.documentElement.style.setProperty('--toph',Math.round(tp.getBoundingClientRect().height)+'px')});
  return h;
}
function allTrucksIssues(M){
  const I=issuesOf(M);if(!I.length)return `<h2 style="margin-top:20px">Truck issues</h2><div class="empty">No load issues across any category.</div>`;
  const by={};for(const x of I)(by[x.t]=by[x.t]||[]).push(x);
  let h=`<h2 style="margin-top:20px">Truck issues · ${I.length}</h2><p class="sub">Only loads with a problem, across every category. Open a category for every truck.</p>`;
  for(const [t,xs] of Object.entries(by)){h+=`<h3>${esc(t)} · ${xs.length}</h3><div class="scroll"><table><thead><tr><th>Truck</th><th>Category</th><th>Route</th><th>Pickup</th><th>Delivery</th><th>Broker</th><th>Do</th></tr></thead><tbody>`+
    xs.map(x=>{const L=x.L,tos=(L.tos||[]).filter(Boolean),b=brkOf(tos.length?tos:[poNo(L)],L.ext?null:L);return `<tr><td><b>${esc(tos.length?tos.join(' + '):(x.c==='po'?poNo(L):L.id))}</b>${L.run&&RULES.runs[L.run]?' <span class="sub">'+esc(L.run.split(' ')[0])+'</span>':''}</td><td><button class="lnk" data-act="cat" data-v="${x.c==='ot'?'all':x.c}">${esc(CATSHORT[x.c])}</button></td><td>${esc(canon(L.p0.loc)||'?')} → ${esc(canon(L.dN.loc)||'?')}</td><td>${L.p0.d?fmt(L.p0.d):'—'}</td><td>${L.dN.d?fmt(L.dN.d):'—'}</td><td>${b?esc(b.b):'<span class="mute">NA</span>'}</td><td>${esc(x.a)}</td></tr>`}).join('')+`</tbody></table></div>`}
  return h;
}
/* Logistics forecast picker: Global (nets every warehouse forecast, same month-view format), UNIS, then the other owned
   warehouses (Summit and the FCs) as their forecast pipelines are built (Derek 12/9 19:07) */
const OWNED=[['SUMMIT','Summit Cold'],['RCL','RealCold Lockhart'],['RCC','RealCold Clearfield'],['RCNJ','RealCold East Hanover (NJ)'],['CT','ColdTrack Indy'],['CTE','ColdTrack Edison'],['ROADTEX','Roadtex'],['COREX','Core X'],['ENV','Envision Cold']];
const WHFC={UNIS:()=>window.UNISFC};   /* add a warehouse here when its forecast data exists (same shape as UNISFC) */
const FCKEY=['w','month','bucket','id','week'];
function netMerge(a,b){
  if(a==null)return JSON.parse(JSON.stringify(b));if(b==null)return a;
  if(typeof a==='number'&&typeof b==='number')return a+b;
  if(Array.isArray(a)&&Array.isArray(b)){const k=FCKEY.find(x=>a.length&&a[0]&&typeof a[0]==='object'&&!Array.isArray(a[0])&&x in a[0]);if(!k)return a.concat(b);
    const out=a.map(x=>JSON.parse(JSON.stringify(x)));for(const y of b){const i=out.findIndex(x=>x[k]===y[k]);if(i<0)out.push(JSON.parse(JSON.stringify(y)));else out[i]=netMerge(out[i],y)}return out}
  if(typeof a==='object'&&typeof b==='object'){const o=Object.assign({},a);for(const k of Object.keys(b))o[k]=k in a?netMerge(a[k],b[k]):b[k];return o}
  return a;
}
function globalFC(){
  if(typeof unisMonthSection!=='function')return '';
  const parts=Object.entries(WHFC).map(([k,f])=>[k,f()]).filter(x=>x[1]&&x[1].weeks);if(!parts.length)return `<div class="empty">No warehouse forecast loaded yet.</div>`;
  const net=parts.slice(1).reduce((a,x)=>netMerge(a,x[1]),JSON.parse(JSON.stringify(parts[0][1])));
  const keep=window.UNISFC;let h='';window.UNISFC=net;try{h=unisMonthSection()}finally{window.UNISFC=keep}
  h=h.replace(/<h2 id="sec-unis-month">[^<]*<\/h2>/,'').replace(/UNIS Joliet/g,'every owned warehouse').replace(/UNIS · month view/g,'Global · month view');
  const lab=k=>k==='UNIS'?'UNIS Chicago':(OWNED.find(x=>x[0]===k)||[k,k])[1],inN=parts.map(x=>lab(x[0])),outN=OWNED.filter(x=>!WHFC[x[0]]).map(x=>x[1]);
  return `<p class="sub">Global nets every warehouse forecast in the same format. Netted now: <b>${esc(inN.join(', '))}</b>. Not in yet (forecast pipeline to build): ${esc(outN.join(', '))}.</p>`+h;
}
(function(){if(typeof FCWH==='undefined')return;const U=FCWH.UNIS;for(const k of Object.keys(FCWH))delete FCWH[k];
  FCWH.GLOBAL={label:'Global · all owned warehouses',html:globalFC};if(U)FCWH.UNIS=U;
  for(const [id,l] of OWNED)FCWH[id]={label:l,html:()=>`<div class="empty"><b>${esc(l)}</b>: no forecast yet. It shows here in the same month-view format, and nets into Global, once its pipeline (rate card plus volume by week) is built.</div>`};})();
if(!S.fcWh)S.fcWh='GLOBAL';
function allWarehouses(M){
  return (typeof forecastHTML==='function'?forecastHTML(M):'')||`<h2 id="sec-fc">Logistics forecast</h2><div class="empty">No forecast loaded.</div>`;
}
function allScorecard(M,keys){
  const T=M.T,from90=add(T,-90);
  const rows=['pr','fc','rt','po'].map(c=>({c,a:otdBy(c,from90,T)}));
  shwLoad();shPushSub();
  let h=nsExecHTML()+shBySite()+`<h2 style="margin-top:24px">On time by category</h2><p class="sub">Last 90 days. On time = delivered on or before Owlery's scheduled delivery date. Production runs also carry OTIF to the co-man SLA on their own Scorecard.</p><div class="scroll"><table><thead><tr><th>Category</th><th class="num">Delivered loads</th><th class="num">On time</th><th class="num">Late</th><th class="num">On-time %</th></tr></thead><tbody>`+
    rows.map(r=>`<tr class="click" data-act="cat" data-v="${r.c}"><td><b>${esc(CATS.find(x=>x[0]===r.c)[1])}</b></td><td class="num">${r.a.n}</td><td class="num">${r.a.ok}</td><td class="num ${r.a.late?'t-bad':''}">${r.a.late}</td><td class="num">${r.a.pct==null?(r.c==='rt'?na('No retail feed yet'):na('No delivered loads')):r.a.pct+'%'}</td></tr>`).join('')+`</tbody></table></div>`;
  const P=otifProd(M,keys);
  h+=`<h3>Production runs · OTIF to SLA (live runs)</h3><p class="sub">${P.n?`${P.ok} of ${P.n} trucks delivered by the run's SLA${P.otif!=null?`, ${Math.round(P.otif*100)}% on time and in full`:' (in full needs receipts for every truck)'}.`:na('No delivered production-run trucks yet')}</p>`;
  return h+runLogHTML(M);
}
/* NetSuite lag section for FG / Manufacturing / Retail: same layout as the raw-material one */
/* LAGFN */
/* SHIP:end */
