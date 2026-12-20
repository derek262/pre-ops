"""Shipments rework (Derek 12/9 17:44), built on a private copy first.
usage: python3 ship_patch.py in.html ship_block.js lagx.json out.html [nsx.json] [docx.json]   (publish sh/shw.json beside it, copied from the Superhighway artifact)   (idempotent on /* SHIP:start)"""
import sys,json,re
src,blk,lagf,out=sys.argv[1:5]
s=open(src,encoding='utf8').read()
if '/* SHIP:start' in s:
    print('already patched');open(out,'w').write(s);sys.exit()
B=open(blk,encoding='utf8').read()
def rep(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:100]);s=s.replace(a,b)
# 1. LAGX data after RMLAG
m=re.search(r'const RMLAG = ',s);e=m.end()+json.JSONDecoder().raw_decode(s[m.end():])[1]
j=s.index(';',e)+1
s=s[:j]+'\n/* LAGX:start (Chuck\'s IF/IR Posting Lag dashboard: FG, manufacturing, retail; refreshed with RMLAG) */const LAGX = '+open(lagf).read().strip()+';/* LAGX:end */'+s[j:]
# 1b. NSX: NetSuite lines, IF/IR docs and status for every TO on a load (refreshed with NS)
nsxf=sys.argv[5] if len(sys.argv)>5 else None
if nsxf:
    j=s.index('/* LAGX:end */')+len('/* LAGX:end */')
    s=s[:j]+'\n/* NSX:start (NetSuite TO lines, IF/IR docs, status for every TO on a load) */const NSX = '+open(nsxf).read().strip()+';/* NSX:end */'+s[j:]
# 1c. DOCX (kept for the data split, 15 blocks; no longer read by the page since 12/9 23:28: paperwork comes from sh/shw.json)
docxf=sys.argv[6] if len(sys.argv)>6 else None
j=s.index('/* LAGX:end */')+len('/* LAGX:end */')
s=s[:j]+'\n/* DOCX:start (superhighway Freight Docs Index: signed BOL, packing list, receipt per TO/PO) */const DOCX = '+(open(docxf).read().strip() if docxf else '{}')+';/* DOCX:end */'+s[j:]
# 2. lagHTML generated from rmLagHTML
i=s.index('function rmLagHTML(){');k=s.index('\n}\n',i)+3;f=s[i:k]
g=f.replace('function rmLagHTML(){','function lagHTML(K){const C=LAGCFG[K];',1)
def r(a,b,n=None):
    global g
    c=g.count(a);assert c>=1 and (n is None or c==n),(c,a[:80]);g=g.replace(a,b)
r("const R=RMLAG,F=S.rmF||'All',FL=['All','TO IF','TO IR','PO IR'];","const R=C.R(),F=(S.lagF||{})[K]||'All',FL=C.FL;",1)
r('data-act="rmf" data-v="${f}"','data-act="lagf" data-v="${K}|${f}"',1)
r("'All raw materials'","C.all")
g=re.sub(r"const nounF=\{[^}]*\}\[F\];","const nounF=C.noun[F];",g,count=1)
assert 'const nounF=C.noun[F];' in g
r('<h2 style="margin-top:20px">NetSuite execution · Raw material logistics</h2>','',1)
r('No raw-material IFs or IRs in NetSuite for this type','Nothing in NetSuite for this type',1)
r("'PO IR':'var(--watch)'}","'PO IR':'var(--watch)','SO IF':'var(--sky)'}",1)
r("'All RM'","C.short",1)
r('<h3>Sites, last 90 days</h3>','<h3>${C.site}</h3>',1)
r('<th class="num">TO IF</th><th class="num">TO IR</th><th class="num">PO IR</th>','${FL.slice(1).map(f=>`<th class="num">${f}</th>`).join(\'\')}',1)
r("<td class=\"num\">${pc(x.f['TO IF'])}</td><td class=\"num\">${pc(x.f['TO IR'])}</td><td class=\"num\">${pc(x.f['PO IR'])}</td>","${FL.slice(1).map(f=>`<td class=\"num\">${pc(x.f[f])}</td>`).join('')}",1)
r('TO IF / TO IR / PO IR columns are the share','Type columns are the share',1)
r('TO item fulfillments, TO item receipts and PO item receipts with a Packaging or Raw Material item, from 8/1/2026; HallPass sites excluded.','${C.def}',1)
B=B.replace('/* LAGFN */',g)
# 3. SHIP block before render
rep('function render(){','S.cat=S.cat||\'all\';S.life=S.life||\'live\';\n'+B+'\nfunction render(){')
# 4. layout: ship bar above tabs + CSS
rep('<div class="tabs" id="tabs"></div>','<div id="shipbar"></div><div class="tabs" id="tabs"></div>')
rep('.ctr{text-align:center}','.shipbar{display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;margin:14px 0 4px}.shiph{font-weight:700;font-size:15px;margin-right:2px}.hl.click{cursor:pointer}.ctr{text-align:center}')
# 5. render dispatch
rep("$('#viewbox').innerHTML=RUNTABS.includes(S.tab)?viewSelect(M):'';",
"$('#shipbar').innerHTML=shipBar(M);\n  $('#viewbox').innerHTML=!RUNTABS.includes(S.tab)?'':(S.cat==='pr'?viewSelect(M):(['fc','rt','po'].includes(S.cat)?grpSelect(M):''));")
rep("const keys=scopeKeys(M);let h;\n  if(S.tab==='materials')",
"const keys=(S.cat==='pr'&&S.life==='arch'&&S.mode==='global')?allRunKeys().filter(k=>archivedK(k)&&(M.runs[k]||tosOf([k]).length)):scopeKeys(M);let h;\n  const SC=S.cat||'all',STB=['summary','trucks','warehouses','scorecard'].includes(S.tab);\n  if(SC==='pr'&&S.tab==='warehouses'){const R=M.runs[S.run]||{key:S.run,active:[]};h=scopeBar(M)+whSection(M,R)}   /* runs: dock plan with per-warehouse KPIs (Derek 12/9 21:03: actuals table removed); the forecast is on All shipments */\n  else if(SC!=='pr'&&STB){h=SC==='all'?({summary:allSummary,trucks:allTrucks,warehouses:allWarehouses,scorecard:allScorecard})[S.tab](M,keys):({summary:catSummary,trucks:catTrucks,warehouses:catWarehouses,scorecard:catScorecard})[S.tab](M,SC)}\n  else if(S.tab==='materials')")
# 6. clicks
rep("else if(a==='tab'){","else if(a==='catt'){S.cat=v;S.grp=null;S.mode='global';S.sel=null;S.tab='trucks';S.scrollTo='sec-top'}\n  else if(a==='cat'){S.cat=v;S.grp=null;S.mode='global';S.sel=null;if(!['summary','trucks','warehouses','scorecard'].includes(S.tab))S.tab='summary';S.scrollTo='sec-top'}\n  else if(a==='life'){S.life=v;S.grp=null;S.mode='global';S.sel=null}\n  else if(a==='grpc'){S.grp=v;S.scrollTo='sec-top'}\n  else if(a==='lagx'){S.lagx=v}\n  else if(a==='lagf'){const p=v.split('|');S.lagF=Object.assign({},S.lagF,{[p[0]]:p[1]})}\n  else if(a==='tab'){if(v==='summary')S.grp=null;")
rep("else if(a==='run'){S.run=v;S.mode='run';","else if(a==='run'){S.cat='pr';S.run=v;S.mode='run';")
rep("else if(a==='runarch'){S.run=v;","else if(a==='runarch'){S.cat='pr';S.life='arch';S.run=v;")
rep("const INPUTS=['capd',","const INPUTS=['grp','capd',")
rep("else if(a==='view'){if(t.value==='global'){S.mode='global'}else{S.mode='run';S.run=t.value}S.sel=null}",
"else if(a==='grp'){S.grp=t.value||null;render();return}\n  else if(a==='view'){S.cat='pr';if(t.value==='global'){S.mode='global'}else{S.mode='run';S.run=t.value}S.sel=null}")
rep("S.run=k;S.mode='run';S.tab='summary';S.sel=null;return true}","S.cat='pr';S.run=k;S.mode='run';S.tab='summary';S.sel=null;return true}")
# 7. production runs: Live / Archived in the picker and Summary
rep("""<option value="global" ${cur==='global'?'selected':''}>Global view of production runs</option><optgroup label="Active runs">${act.map(opt).join('')}</optgroup>""",
"""<option value="global" ${cur==='global'?'selected':''}>${S.life==='arch'?'All finished runs':'All live production runs'}</option>${S.life==='arch'?'':`<optgroup label="Active runs">${act.map(opt).join('')}</optgroup>`}""")
rep("""${arc.length?`<optgroup label="Finished runs">""","""${arc.length&&S.life==='arch'?`<optgroup label="Finished runs">""")
rep("const hero1=up&&up.days!=null?","const hero1=(S.cat==='pr'&&S.life==='arch'&&S.mode==='global')?`<div class=\"val\">${keys.length}<small> finished runs</small></div><div class=\"sup\">Every truck delivered and every TO received or closed in NetSuite.</div>`:up&&up.days!=null?")
# 8. Production runs scorecard (global): OTIF for the live runs; NetSuite execution moved to All shipments > Summary
rep("ot+=`<h2>Deviation from plan</h2>`+deviationHTML(M,keys);","ot+=S.mode==='global'?'':`<h2>Deviation from plan</h2>`+deviationHTML(M,keys);")
rep("let h=scopeBar(M)+(S.mode==='global'?'':ot);\n  h+=S.mode==='global'?rmLagHTML():","let h=scopeBar(M)+((S.mode==='global'&&S.cat!=='pr')?'':ot);\n  h+=S.mode==='global'?(S.cat==='pr'?'':rmLagHTML()):")
# 9. FC docks in the warehouse list (hidden unless a category asks for them), gridV honours S.whOnly
rep("{id:'RCL',   label:'RealCold Lockhart',  re:/^RealCold Lockhart/i, show:false},","{id:'RCL',   label:'RealCold Lockhart',  re:/^(RealCold Lockhart|REAL COLD - LOCKHART)/i, show:false},")
rep("{id:'CT',    label:'ColdTrack Indy',     re:/^ColdTrack/i, show:false},","{id:'CTE',   label:'ColdTrack Edison',   re:/^ColdTrack Edison/i, show:false},\n    {id:'CT',    label:'ColdTrack Indy',     re:/^ColdTrack/i, show:false},")
rep("{id:'ANJ',   label:'Nellson Anjou',      re:/^(Les Aliments|Nellson.*Anjou)/i, show:false}\n  ],","{id:'ANJ',   label:'Nellson Anjou',      re:/^(Les Aliments|Nellson.*Anjou)/i, show:false},\n    {id:'RCNJ',  label:'RealCold East Hanover (NJ)', re:/^(Realcold East Hanover|RealCold - NJ)/i, show:false},\n    {id:'ROADTEX',label:'Roadtex',            re:/^Road ?tex/i, show:false},\n    {id:'COREX', label:'Core X',             re:/^Core X/i, show:false},\n    {id:'ENV',   label:'Envision Cold',      re:/^Envision/i, show:false}\n  ],")
rep("let whs=RULES.wh.filter(showWh);","let whs=S.whOnly?RULES.wh.filter(w=>S.whOnly.includes(w.id)):RULES.wh.filter(showWh);")
# 10. Logistics tab only inside Production runs; trucks table CSS; csv + tv clicks
rep("&&!(t[0]==='logistics'&&!LG.can))","&&!(t[0]==='logistics'&&!LG.can)&&!(t[0]==='logistics'&&S.cat!=='pr'))")
rep(".hl.click{cursor:pointer}",".hl.click{cursor:pointer}.trk{font-size:12px;white-space:nowrap}.trk th{background:#1F3864;color:#fff;position:sticky;top:0}.trk tr.trk-ok td{background:#D9EAD2}.trk tr.trk-l1 td{background:#FFF1CC}.trk tr.trk-l2 td{background:#F8CA9C}.trk td.trk-n{white-space:normal;min-width:220px}.trk-x{max-height:70vh}.trk-p{width:100%;white-space:normal;border-collapse:separate;border-spacing:0}.trk-p th{top:var(--toph,0px);z-index:4;font-size:11px;padding:6px 4px;white-space:nowrap}.trk-p td{padding:4px 4px;vertical-align:middle;border-bottom:1px solid var(--line,#e5e7eb)}.trk-p td.dc,.trk-p th.dc{text-align:center;white-space:nowrap}.trk-p td.trk-n{min-width:120px;font-size:11px}.trk-p td.dc,.trk-p th.dc{padding:4px 3px}.trk-p .lnk{padding:0;border:0;background:none;font-size:12px;text-decoration:underline;cursor:pointer;color:inherit}.trk-p a.doc{text-decoration:none;font-weight:700;color:#1a7f37}@media(max-width:1300px){.trk-w{overflow-x:auto}}.shdr>td{background:var(--panel,#f4f6f9)!important;padding:10px 12px!important;white-space:normal}.shdet{margin:4px 0 12px}.shdet+.shdet{border-top:1px solid var(--rule);padding-top:10px}.shdh{margin-bottom:8px}.shg{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.4fr);gap:16px}@media(max-width:800px){.shg{grid-template-columns:1fr}}.shgl{font-size:11px;font-weight:700;letter-spacing:.04em;color:var(--mute);margin-bottom:4px}.shdl{margin:2px 0 6px}.shdl a{word-break:break-word}.shw{display:inline-block;font-size:10px;font-weight:700;color:var(--bg);background:var(--royal,#1F3864);border-radius:3px;padding:0 4px;margin-right:6px}.shck{display:inline-block;font-size:10px;font-weight:700;border:1px solid currentColor;border-radius:3px;padding:0 5px;margin-left:6px;cursor:help}.shck.PASS{color:var(--good,#0b7a53)}.shck.REVIEW{color:var(--watch,#c9740a)}.shck.BAD{color:var(--bad,#c8102e)}table.recon{width:auto;min-width:640px;font-size:12px}table.recon th,table.recon td{padding:4px 8px}table.recon .ns{background:var(--tint,#e8f1fb)}.shpv{width:96px;font:13px inherit;padding:4px 6px;border:1px solid var(--rule);border-radius:4px;background:var(--bg);color:var(--ink)}tr.shgrp td{background:var(--panel,#f4f6f9)!important;padding-top:10px!important}.btnlink{display:inline-block;font-size:12px;font-weight:600;color:#fff;background:var(--royal,#1F3864);border-radius:3px;padding:2px 8px;text-decoration:none;white-space:nowrap}.lnk2{font-weight:600}#shq{flex:1;min-width:200px;max-width:340px;padding:6px 10px;border:1px solid var(--rule);border-radius:4px;background:var(--bg);color:var(--ink);font:13px inherit}.trk-p a.doc.t-bad{color:var(--bad,#c8102e)}.trk-p a.doc.t-watch{color:var(--watch,#c9740a)}[data-theme=dark] .trk tr.trk-ok td,[data-theme=dark] .trk tr.trk-l1 td,[data-theme=dark] .trk tr.trk-l2 td{color:#0a1c2b}")
rep("else if(a==='lagx'){S.lagx=v}","else if(a==='lagx'){S.lagx=v}\n  else if(a==='tv'){S.tv=v}\n  else if(a==='tl'){S.tl=v}\n  else if(a==='whp'){S.whp=v}\n  else if(a==='whkpi'){S.whk=v||null;S.scrollTo=v?'whkpi':null}\n  else if(a==='dlcsv'){trkCSV(S.M);return}")
# 11. truck tiles without docs and NetSuite lines (Derek 12/9 20:27: they live on All shipments > Trucks)
rep("${docline}","")
rep("${nsline}","")
rep("${docsLine([x.id],false,x.st[1]==='good')}","")
# 12. dock plan: warehouse names open their KPIs; actuals period side bar; runs scorecard OTIF once
rep('h+=`<tr><td class="wh"><b>${esc(w.label)}</b>','h+=`<tr><td class="wh"><button class="lnk" data-act="whkpi" data-v="${w.id}" title="KPIs for this warehouse"><b>${esc(w.label)}</b></button>')
rep('let h=`<div class="bar" style="margin:6px 0" role="group" aria-label="Dock plan dates">','let h=(S.whk&&M.cells[S.whk]?`<div id="whkpi">${whKpiHTML(M,S.whk)}</div>`:\'\')+`<div class="bar" style="margin:6px 0" role="group" aria-label="Dock plan dates">')
rep("  if(S.mode==='global')h+=runLogHTML(M)+ot;","  if(S.mode==='global')h+=runLogHTML(M)+(S.cat==='pr'?'':ot);   /* runs: OTIF shows once, at the top (Derek 12/9) */")
rep(".hl.click{cursor:pointer}",".hl.click{cursor:pointer}.wha{display:grid;grid-template-columns:170px 1fr;gap:14px;align-items:start}.wha-side{display:flex;flex-direction:column;gap:6px;position:sticky;top:8px}.wha-side button{text-align:left}.wha-side button.on{background:var(--ink);color:var(--bg)}@media(max-width:640px){.wha{grid-template-columns:1fr}.wha-side{flex-direction:row;flex-wrap:wrap;position:static}}.whkpi{border:1px solid var(--rule);border-radius:12px;padding:12px 14px;margin:8px 0 12px}")
# 11. Production runs Trucks: no "NetSuite: IFs and IRs to post" section (Derek 12/9 21:23; IF/IR to post lives in All shipments > Trucks, NetSuite column)
rep("archiveTable(items)+nsSection(M,keys)+matSection(keys);","archiveTable(items)+matSection(keys);")
rep("NetSuite close-out and material status follow.</p></details>`+nsSection(M,keys)+matSection(keys);","Material status follows.</p></details>`+matSection(keys);")
rep("card('trucks|sec-ns',3,'NetSuite close-out'","card('trucks|sec-trucks',3,'NetSuite close-out'")
open(out,'w',encoding='utf8').write(s);print('patched',len(s))
