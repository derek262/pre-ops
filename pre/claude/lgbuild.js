/* ===== LGB: build a Truck Execution Board from a dropped Coverage Plan (Paul's file) =====
   readXlsx(ArrayBuffer) -> {name, rows}  (first sheet, cached values; formulas recomputed below)
   parsePlan(sheet, fileName) -> plan {title, date, origin, dests[], lines[], holds[]}
   buildBoard(plan, opts) -> {id, title, data, tokens, summary}
   assembleBoard(template, board) -> full board HTML                                            */
const LGB=(()=>{
  const ORG={"nellson ontario":["ONT","Ontario","Nellson Ontario",4],"nellson anjou":["ANJ","Anjou","Nellson Anjou",4],"les aliments":["ANJ","Anjou","Nellson Anjou",4],
    "unis":["UNIS","UNIS","UNIS Chicago",1],"summit":["SUMMIT","Summit","Summit Cold",1],"murphy":["MURPHY","Murphy","Murphy",1],"assemblers":["ASMB","Assemblers","Assemblers",1],"barchemy":["BARCH","Barchemy","Barchemy",1]};
  const DST={assemblers:["ASMB","Assemblers"],asmb:["ASMB","Assemblers"],unis:["UNIS","UNIS Chicago"],summit:["SUMMIT","Summit Cold"],"bolke miller":["BMC","Bolke Miller"],bmc:["BMC","Bolke Miller"],
    "turkey hill":["TH","Turkey Hill"],"idaho":["IDM","Idaho Milk"],hershey:["HS","Hershey"],tandem:["TANDEM","Tandem Foods"]};
  const CHI=new Set(["ASMB","UNIS","SUMMIT","BMC"]);
  const CAPS={dry:{lb:44000,pos:30},reefer:{lb:43500,pos:26}},TARE=45,TRAYLB=800;
  const CLOSED=["2026-12-24","2026-12-25","2026-12-31","2027-01-01","2027-05-31","2027-07-05","2027-09-06","2027-11-25","2027-11-26","2027-12-24","2027-12-31"];
  const look=(map,name)=>{const n=String(name||'').toLowerCase();for(const k in map)if(n.includes(k))return map[k];return null};

  /* --- xlsx (zip + xml), no library --- */
  async function inflate(bytes){const ds=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate-raw'));return new Uint8Array(await new Response(ds).arrayBuffer())}
  async function unzip(buf){
    const u=new Uint8Array(buf),dv=new DataView(buf),files={};let e=u.length-22;
    while(e>=0&&dv.getUint32(e,true)!==0x06054b50)e--; if(e<0)throw new Error('Not an .xlsx file');
    let n=dv.getUint16(e+10,true),p=dv.getUint32(e+16,true);const td=new TextDecoder();
    for(let i=0;i<n;i++){
      const m=dv.getUint16(p+10,true),csz=dv.getUint32(p+20,true),nl=dv.getUint16(p+28,true),xl=dv.getUint16(p+30,true),cl=dv.getUint16(p+32,true),off=dv.getUint32(p+42,true);
      const name=td.decode(u.subarray(p+46,p+46+nl));p+=46+nl+xl+cl;
      const lnl=dv.getUint16(off+26,true),lxl=dv.getUint16(off+28,true),st=off+30+lnl+lxl,raw=u.subarray(st,st+csz);
      files[name]={m,raw};
    }
    return async name=>{const f=files[name];if(!f)return null;const b=f.m===0?f.raw:await inflate(f.raw);return new TextDecoder().decode(b)};
  }
  const xmlText=s=>s.replace(/&#x([0-9a-f]+);/gi,(m,h)=>String.fromCodePoint(parseInt(h,16))).replace(/&#(\d+);/g,(m,d)=>String.fromCodePoint(+d)).replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&quot;/g,'"').replace(/&apos;/g,"'").replace(/&amp;/g,'&');
  async function readXlsx(buf){
    const get=await unzip(buf);
    const wb=await get('xl/workbook.xml');if(!wb)throw new Error('This file is not an Excel workbook (or it is password-protected)');
    const sh=[...wb.matchAll(/<sheet\b[^>]*?name="([^"]*)"[^>]*?r:id="([^"]*)"/g)];if(!sh.length)throw new Error('No sheets found');
    const rels=await get('xl/_rels/workbook.xml.rels')||'';
    const tgt=(rels.match(new RegExp('Id="'+sh[0][2]+'"[^>]*Target="([^"]+)"'))||rels.match(new RegExp('Target="([^"]+)"[^>]*Id="'+sh[0][2]+'"'))||[])[1]||'worksheets/sheet1.xml';
    const path=tgt.startsWith('/')?tgt.slice(1):'xl/'+tgt.replace(/^\.\//,'');
    const ss=[];const sst=await get('xl/sharedStrings.xml');
    if(sst)for(const m of sst.matchAll(/<si>([\s\S]*?)<\/si>/g))ss.push(xmlText([...m[1].matchAll(/<t[^>]*>([\s\S]*?)<\/t>/g)].map(x=>x[1]).join('')));
    const x=await get(path);if(!x)throw new Error('Sheet not found');
    const rows={};
    for(const c of x.matchAll(/<c\b([^>]*?)(?:\/>|>([\s\S]*?)<\/c>)/g)){
      const at=c[1],body=c[2]||'',r=(at.match(/\br="([A-Z]+)(\d+)"/)||[]);if(!r[1])continue;
      const t=(at.match(/\bt="(\w+)"/)||[])[1],v=(body.match(/<v>([\s\S]*?)<\/v>/)||[])[1];let val=null;
      if(t==='s'&&v!=null)val=ss[+v];else if(t==='inlineStr')val=xmlText([...body.matchAll(/<t[^>]*>([\s\S]*?)<\/t>/g)].map(y=>y[1]).join(''));
      else if(t==='str'||t==='e')val=v==null?null:xmlText(v);else if(t==='b')val=v==='1';else if(v!=null)val=+v;
      if(val===null||val==='')continue;(rows[r[2]]=rows[r[2]]||{})[r[1]]=val;
    }
    return {name:xmlText(sh[0][1]),rows};
  }

  /* --- Coverage Plan --- */
  const num=v=>{if(v==null||v==='')return 0;const n=typeof v==='number'?v:parseFloat(String(v).replace(/,/g,''));return isFinite(n)?n:0};
  const excelDate=v=>{if(typeof v==='number'){const d=new Date(Date.UTC(1899,11,30)+v*864e5);return d.toISOString().slice(0,10)}const m=String(v||'').match(/(\d{4})-(\d{2})-(\d{2})/);return m?m[0]:null};
  function parsePlan(sheet,fileName){
    const R=sheet.rows,rn=Object.keys(R).map(Number).sort((a,b)=>a-b);
    const cellsText=r=>Object.values(R[r]||{}).map(String);
    let title='',date=null;
    for(const r of rn.slice(0,8)){for(const v of Object.values(R[r])){if(!title&&/coverage plan/i.test(String(v))&&String(v).length>15)title=String(v);if(!date)date=excelDate(v)}}
    const heads=rn.filter(r=>{const t=cellsText(r).map(s=>s.trim().toLowerCase());return t.includes('origin')&&t.includes('spec id')});
    if(!heads.length)throw new Error('No table with "Origin" and "Spec ID" columns. Is this Paul\'s Coverage Plan?');
    const lines=[],holds=[],dests={};
    heads.forEach((h,hi)=>{
      let sec='';for(let r=h-1;r>=h-4;r--){const t=cellsText(r).join(' ');if(t){sec=t;break}}
      const hold=/hold|do not book/i.test(sec);
      const col={};for(const [c,v] of Object.entries(R[h]))col[String(v).trim().toLowerCase()]=c;
      const toCols=Object.entries(R[h]).filter(([c,v])=>/^to\s+/i.test(String(v).trim())).map(([c,v])=>{const nm=String(v).trim().replace(/^to\s+/i,'');const d=look(DST,nm)||[nm.replace(/[^A-Za-z0-9]/g,'').toUpperCase().slice(0,6),nm];return {c,code:d[0],name:d[1]}});
      const end=heads[hi+1]||Infinity;
      for(const r of rn.filter(x=>x>h&&x<end)){
        const g=k=>col[k]?R[r][col[k]]:null;
        const origin=g('origin');if(!origin)continue;
        const base={origin:String(origin),spec:g('spec id')?String(g('spec id')).trim():'',name:String(g('spec name')||g('parent name')||''),par:String(g('parent id')||''),
          recv:String(g('receiver id')||''),uom:String(g('uom')||'lb').toLowerCase(),qpp:num(g('qty / pack'))||1,ppp:num(g('packs / pallet'))||0,note:String(g('note')||'')};
        for(const t of toCols){const q=num(R[r][t.c]);if(q>0){dests[t.code]=t.name;(hold?holds:lines).push({...base,dest:t.code,qty:q})}}
      }
    });
    if(!lines.length)throw new Error('No lines to book in section A.');
    const origins=[...new Set(lines.map(l=>l.origin))];
    return {file:fileName,title,date,origins,dests,lines,holds};
  }

  /* --- trucks --- */
  const r2=x=>Math.round(x*100)/100;
  const ymd=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
  const addBiz=(s,n)=>{const d=new Date(s+'T12:00:00');let k=0;while(k<n){d.setDate(d.getDate()+1);const w=d.getDay();if(w&&w<6&&!CLOSED.includes(ymd(d)))k++}return ymd(d)};
  function buildBoard(plan,opts){
    opts=opts||{};
    if(plan.origins.length!==1)throw new Error('This file has '+plan.origins.length+' origins ('+plan.origins.join(', ')+'). Drop one origin per file for now.');
    const on=plan.origins[0],O=look(ORG,on)||[on.replace(/[^A-Za-z]/g,'').toUpperCase().slice(0,5),on,on,2];
    const [OC,OSHORT,OFULL,TRANSIT]=O;
    const dcodes=Object.keys(plan.dests),allChi=dcodes.every(d=>CHI.has(d));
    const TPFX=OC+(allChi?'-CHI-':'-');
    const today=opts.today||ymd(new Date());
    const L=[];const seen={};
    for(const p of plan.lines){
      if(!p.spec)continue;
      const packs=Math.max(1,Math.round(p.qty/p.qpp)),ppp=p.ppp||packs,pal=Math.max(1,Math.ceil(packs/ppp));
      const ea=p.uom!=='lb',net=ea?pal*TRAYLB:p.qty,temp=/^NC/i.test(p.spec)?'reefer':'dry';
      let id=p.spec;if(seen[id])id=p.spec+'-'+p.dest;seen[id]=1;
      const base={id,par:p.par,name:p.name,recv:p.recv,qty:r2(p.qty),uom:p.uom,packs,ppp,pal,net:r2(net),temp,dest:p.dest,ns:r2(p.qty),need:r2(p.qty)};
      if(ea)base.tray=1;
      if(/^EPG/i.test(p.spec))base.epg=1;
      if(!ea&&pal===1&&p.qty<1000)base.mix=1;
      const cap=CAPS[temp],per=net/pal+TARE,maxPal=Math.max(1,Math.min(cap.pos,Math.floor(cap.lb/per)));
      if(pal<=maxPal){L.push(base);continue}
      const parts=Math.ceil(pal/maxPal);let leftPk=packs;
      for(let i=1;i<=parts;i++){const pk=i<parts?maxPal*ppp:leftPk;leftPk-=pk;const f=pk/packs,pp=Math.ceil(pk/ppp);
        L.push({...base,id:base.id+'/'+i,name:base.name+', part '+i+' of '+parts,qty:r2(p.qty*f),packs:pk,pal:pp,net:r2(net*f)})}
    }
    // first-fit decreasing per destination: reefer lines first (frozen never rides dry), then dry lines into any truck with room
    // (dry may ride a reefer); small lines count 1/5 of a position (mixed pallets)
    const trucks=[],assign={};let n=0;
    const pos=l=>l.mix?0.2:l.pal,gw=l=>l.net+(l.mix?0.2:l.pal)*TARE;
    for(const d of dcodes){const mine=[];
      for(const temp of ['reefer','dry']){
        const ls=L.filter(l=>l.dest===d&&l.temp===temp).sort((a,b)=>gw(b)-gw(a));
        for(const l of ls){let t=mine.find(t=>(temp==='dry'||t.type==='reefer')&&t.p+pos(l)<=CAPS[t.type].pos+1e-9&&t.w+gw(l)<=CAPS[t.type].lb);
          if(!t){n++;t={id:TPFX+String(n).padStart(2,'0'),origin:OC,type:temp,title:plan.dests[d]+(temp==='reefer'?' reefer':'')+' load',p:0,w:0,d};mine.push(t);trucks.push(t)}
          t.p+=pos(l);t.w+=gw(l);assign[l.id]=t.id}
      }}
    const fallback={};for(const t of trucks)if(!fallback[t.d])fallback[t.d]=t.id;
    const earliest=addBiz(today,1),ssla=opts.deliverBy||addBiz(earliest,TRANSIT+2);
    const END=addBiz(ssla,5);
    const owners=opts.owners||{asof:null,open:{}};
    const mixN=L.filter(l=>l.mix).length,trayN=L.filter(l=>l.tray).length;
    const dn=dcodes.map(d=>plan.dests[d]);
    const RL=[
      {id:'sla',k:'sla',q:'Deliver-by date. Taken from the drop form ('+(opts.deliverBy?'set by the person who dropped the file':'default: earliest pickup plus transit and 2 days')+'); confirm or change it.'},
      {id:'tr',k:'tr',q:'Transit '+OFULL+' to '+(allChi?'Chicago':dn.join(' and '))+', calendar days, rolled to the next open receiving day. Default '+TRANSIT+' days for this origin; confirm.'},
      {id:'dock',k:'dock',q:'Trucks out of '+OFULL+' per day. No dock cap or appointment data on file for this origin.'}];
    if(trayN)RL.push({id:'tray',k:'tray',q:trayN+' packaging line'+(trayN>1?'s are':' is')+' counted in each, so the plan file has no weight for '+(trayN>1?'them':'it')+'. Weight per pallet assumed '+TRAYLB+' lb; set the real figure.'});
    if(mixN)RL.push({id:'mix',k:'opt',q:mixN+' small line'+(mixN>1?'s':'')+' (one pallet, under 1,000 lb) can ride on mixed pallets built at '+OFULL+'.',o:[['Mixed pallets',OSHORT+' builds mixed pallets'],['Plan pallets','Keep one pallet per line']]});
    const own=Object.entries(owners.open).sort((a,b)=>b[1]-a[1]).slice(0,4).map(e=>[e[0],e[0]]);
    RL.push({id:'r5',k:'opt',q:'TO header employee.',o:own.length?own:[['Derek Schmaeling','Derek Schmaeling']]});
    const md=x=>(+x.slice(5,7))+'/'+(+x.slice(8,10));
    const tt=(plan.title.split(/\s[–-]\s/)[1]||'').replace(/\(.*?\)/g,'').trim();
    const run=(opts.runName||((tt||OSHORT+' move')+' · '+md(plan.date||today))).replace(/[^\w ·/+&().-]/g,'').trim();
    const id=(opts.id||(OC+'-'+(plan.date||today).replace(/-/g,'').slice(4))).toLowerCase().replace(/[^a-z0-9-]/g,'');
    const data={RUNL:run,TODAY:today,END,TARGETP:ssla,ORIGIN:OC,DESTS:dcodes,DNAME:plan.dests,CLOSED,LINES:L,
      BASE_TRUCKS:trucks.map(t=>({id:t.id,origin:t.origin,type:t.type,title:t.title})),USED_IDS:[],ASSIGN:assign,FALLBACK:fallback,CAPS,TARE,OWNERS:owners,
      DOCK_IN:Object.fromEntries(dcodes.map(d=>[d,{}])),DOCK_CAP:dcodes.includes('ASMB')?{ASMB:8}:{},HALF:{},
      DEFAULTS:{ssla,transit:TRANSIT,earliest,stack:3,traylb:TRAYLB,mix:1},RL_GEN:RL,
      NSTXT:'Not checked against NetSuite yet: stock taken from the plan file.',REQTXT:'Deliver by '+md(ssla),
      DESTTXT:allChi?'Chicago':dn.join(' and '),DOCKTXT:'No inbound dock data for this board'};
    const pd=md(plan.date||today);
    const tokens={TITLE:'Truck Execution Board · '+run,EYEBROW:run+' · '+OFULL+' to '+dn.join(' and '),
      SUBLINE:'Built '+md(today)+' from '+(plan.file||'the plan file')+' (plan '+pd+')'+(plan.holds.length?' · section B: '+plan.holds.length+' lines held':'')+' · NetSuite stock not checked',
      ONAME:OSHORT,ONAMEF:OFULL,TPFX,PLANLBL:'plan '+pd+', '+OSHORT+' to '+(allChi?'Chicago':dn.join(' and ')),HOLDTXT:plan.holds.length?plan.holds.length+' held lines not on these trucks.':'Nothing held.'};
    const pal=L.reduce((a,l)=>a+l.pal,0),lb=L.reduce((a,l)=>a+l.net,0);
    return {id,title:run,build:ssla,data,tokens,summary:{origin:OFULL,dests:dn,lines:L.length,holds:plan.holds.length,pallets:pal,lb:Math.round(lb),trucks:trucks.length,mix:mixN,tray:trayN,split:L.filter(l=>/\/\d+$/.test(l.id)).length}};
  }
  const safeTok=v=>String(v).replace(/[\\'"<>`$\n\r]/g,' ');
  function assembleBoard(tpl,b){
    const D=b.data,j=v=>JSON.stringify(v).replace(/</g,'\\u003c');
    const vars=['RUNL','TODAY','END','TARGETP','ORIGIN','DESTS','DNAME','CLOSED','LINES','BASE_TRUCKS','USED_IDS','CAPS','TARE','OWNERS','DOCK_IN','DOCK_CAP','HALF','DEFAULTS','RL_GEN','NSTXT','REQTXT','DESTTXT','DOCKTXT'];
    const block='/* data: built by the dashboard from the dropped plan */\n'+vars.map(k=>'var '+k+'='+j(D[k])+';').join('\n')+
      '\nvar ASSIGN_MAP='+j(D.ASSIGN)+',FALLBACK_MAP='+j(D.FALLBACK)+';\nvar DEFAULT_ASSIGN=function(l){return ASSIGN_MAP[l.id]||FALLBACK_MAP[l.dest]||BASE_TRUCKS[0].id;};';
    let h=tpl.replace('/*@@DATA@@*/',()=>block);
    for(const [k,v] of Object.entries(b.tokens))h=h.split('@@'+k+'@@').join(safeTok(v));
    return h;
  }
  return {readXlsx,parsePlan,buildBoard,assembleBoard};
})();
if(typeof module!=='undefined')module.exports=LGB;
