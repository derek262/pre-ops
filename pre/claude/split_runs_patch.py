#!/usr/bin/env python3
"""Dashboard patch, Derek 12/18: a dropped coverage plan builds one board per production run.
Each "To <destination>" column (and each run, if the plan has a Run / LT / Production column) becomes its own
board and its own entry in the Logistics "Open a board" menu; a run with lines from several origins is split per origin
(the exit-move template is single-origin). Nothing else in the LG / HOME blocks changes.
Usage: python3 split_runs_patch.py in.html out.html   (stops if the marker RUNSPLIT1218 is present)"""
import sys
src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf8").read()
assert "RUNSPLIT1218" not in s, "already patched"
def sub(a, b, cnt=1):
    global s
    n = s.count(a); assert n == cnt, (n, a[:100]); s = s.replace(a, b)

# parse a run column when the plan has one
sub("""recv:String(g('receiver id')||''),uom:String(g('uom')||'lb').toLowerCase(),qpp:num(g('qty / pack'))||1,ppp:num(g('packs / pallet'))||0,note:String(g('note')||'')};""",
    """recv:String(g('receiver id')||''),uom:String(g('uom')||'lb').toLowerCase(),qpp:num(g('qty / pack'))||1,ppp:num(g('packs / pallet'))||0,note:String(g('note')||''),
          run:String(g('run')||g('lt')||g('lt #')||g('production run')||g('prod run')||g('lot')||'').trim()};""")

# buildBoards: one board per destination + run (+ origin)
sub("""  const safeTok=v=>String(v).replace(/[\\\\'"<>`$\\n\\r]/g,' ');""",
    """  /* RUNSPLIT1218 (Derek 12/18): a plan build is broken up by production run, never one board for the whole plan */
  function buildBoards(plan,opts){opts=opts||{};const groups={};
    for(const l of plan.lines){const k=l.dest+'|'+(l.run||'')+'|'+l.origin;(groups[k]=groups[k]||[]).push(l)}
    const keys=Object.keys(groups),multiO={};keys.forEach(k=>{const p=k.split('|');const rk=p[0]+'|'+p[1];multiO[rk]=(multiO[rk]||0)+1});
    const md=x=>(+x.slice(5,7))+'/'+(+x.slice(8,10)),base=(plan.date||opts.today||ymd(new Date())).replace(/-/g,'').slice(4);
    return keys.map((k,i)=>{const [d,run,o]=k.split('|'),ls=groups[k],per=(opts.per||{})[k]||{};
      const sub={...plan,origins:[o],dests:{[d]:plan.dests[d]},lines:ls,holds:plan.holds.filter(h=>h.dest===d&&(h.run||'')===run)};
      const nm=(run?run+' · ':'')+plan.dests[d]+(multiO[d+'|'+run]>1?' from '+o:'')+' · '+md(plan.date||opts.today||ymd(new Date()));
      const id=(d+(run?'-'+run:'')+'-'+(multiO[d+'|'+run]>1?o.replace(/[^A-Za-z]/g,'').slice(0,5)+'-':'')+base).toLowerCase().replace(/[^a-z0-9-]/g,'');
      const b=buildBoard(sub,Object.assign({},opts,{runName:per.runName||nm,deliverBy:per.deliverBy||opts.deliverBy,id}));b.key=k;return b})}
  const safeTok=v=>String(v).replace(/[\\\\'"<>`$\\n\\r]/g,' ');""")
sub("return {readXlsx,parsePlan,buildBoard,assembleBoard};", "return {readXlsx,parsePlan,buildBoard,buildBoards,assembleBoard};")

# HOME: preview and create a list of boards
sub("const HOME={plan:null,board:null,err:'',busy:false,file:'',ver:0};", "const HOME={plan:null,board:null,boards:[],err:'',busy:false,file:'',ver:0};")
sub("HOME.err='';HOME.plan=null;HOME.board=null;HOME.file=f.name;LG.run=null;", "HOME.err='';HOME.plan=null;HOME.board=null;HOME.boards=[];HOME.file=f.name;LG.run=null;")
sub("function homePreview(opts){try{HOME.board=LGB.buildBoard(HOME.plan,Object.assign({owners:homeOwners()},opts||{}));HOME.err=''}catch(e){HOME.board=null;HOME.err=(e&&e.message)||'The board could not be built.'}}",
    "function homePreview(opts){try{HOME.boards=LGB.buildBoards(HOME.plan,Object.assign({owners:homeOwners()},opts||{}));HOME.board=HOME.boards[0]||null;HOME.err=''}catch(e){HOME.board=null;HOME.boards=[];HOME.err=(e&&e.message)||'The board could not be built.'}}")
sub("""  if(!HOME.board||HOME.busy||!LG.db)return;HOME.busy=true;HOME.err='';homeRedraw();
  try{
    const runs=((LG.idx&&LG.idx.runs)||[]).slice();let id=HOME.board.id,i=2;while(runs.some(r=>r.id===id)||id==='index')id=HOME.board.id+'-'+(i++);
    const b=HOME.board;
    await LG.db.doc('lg/'+id+'/meta/src').set(lgCopy({v:1,engine:'exit',data:b.data,tokens:b.tokens,file:HOME.file,at:new Date().toISOString()}));
    runs.push({id,title:b.title,build:b.build,src:'db',engine:'exit',file:HOME.file});
    await LG.db.doc('lg/index').update({runs:lgCopy(runs)});
    HOME.plan=null;HOME.board=null;HOME.busy=false;HOME.ver++;LG.run=id;lgDraw();""",
    """  if(!HOME.boards.length||HOME.busy||!LG.db)return;HOME.busy=true;HOME.err='';homeRedraw();
  try{
    const runs=((LG.idx&&LG.idx.runs)||[]).slice();let first=null;
    for(const b of HOME.boards){let id=b.id,i=2;while(runs.some(r=>r.id===id)||id==='index')id=b.id+'-'+(i++);
      await LG.db.doc('lg/'+id+'/meta/src').set(lgCopy({v:1,engine:'exit',data:b.data,tokens:b.tokens,file:HOME.file,at:new Date().toISOString()}));
      runs.push({id,title:b.title,build:b.build,src:'db',engine:'exit',file:HOME.file});if(!first)first=id;}
    await LG.db.doc('lg/index').update({runs:lgCopy(runs)});
    HOME.plan=null;HOME.board=null;HOME.boards=[];HOME.busy=false;HOME.ver++;LG.run=first;lgDraw();""")
sub("""  const B=HOME.board;
  if(B){const s=B.summary;
    h+=`<div class="hprev"><div class="facts"><b>${esc(HOME.file)}</b></div>
      <div class="facts"><span>From <b>${esc(s.origin)}</b> to <b>${esc(s.dests.join(' and '))}</b></span><span><b>${s.lines}</b> lines</span><span><b>${s.pallets}</b> plan pallets</span><span><b>${s.lb.toLocaleString('en-US')}</b> lb</span><span><b>${s.trucks}</b> trucks proposed</span>${s.holds?`<span><b>${s.holds}</b> held (section B, not on trucks)</span>`:''}${s.split?`<span><b>${s.split}</b> lines split across trucks</span>`:''}</div>
      <label>Run name <input type="text" id="hname" value="${esc(B.title)}"></label>
      <label>Deliver by <input type="date" id="hdby" value="${esc(B.build)}"></label>
      <div class="bar"><button class="go" data-act="hcreate" ${HOME.busy?'disabled':''}>${HOME.busy?'Building…':'Create board'}</button><button data-act="hclear">Cancel</button></div>
      <p class="sub">Next: place trucks on pickup days, answer the open questions, approve. Nothing posts to NetSuite from the board.</p></div>`;}""",
    """  const BS=HOME.boards||[];
  if(BS.length){const n=BS.length;
    h+=`<div class="hprev"><div class="facts"><b>${esc(HOME.file)}</b><span>${n} production run${n===1?'':'s'}, one board each</span></div>`+BS.map((B,i)=>{const s=B.summary;return `<div class="hprev" style="margin-top:8px">
      <div class="facts"><span>From <b>${esc(s.origin)}</b> to <b>${esc(s.dests.join(' and '))}</b></span><span><b>${s.lines}</b> lines</span><span><b>${s.pallets}</b> plan pallets</span><span><b>${s.lb.toLocaleString('en-US')}</b> lb</span><span><b>${s.trucks}</b> trucks proposed</span>${s.holds?`<span><b>${s.holds}</b> held (section B, not on trucks)</span>`:''}${s.split?`<span><b>${s.split}</b> lines split across trucks</span>`:''}</div>
      <label>Run name <input type="text" id="hname${i}" data-hk="${esc(B.key)}" value="${esc(B.title)}"></label>
      <label>Deliver by <input type="date" id="hdby${i}" value="${esc(B.build)}"></label></div>`}).join('')+`
      <div class="bar"><button class="go" data-act="hcreate" ${HOME.busy?'disabled':''}>${HOME.busy?'Building…':(n===1?'Create board':'Create '+n+' boards')}</button><button data-act="hclear">Cancel</button></div>
      <p class="sub">Next: place trucks on pickup days, answer the open questions, approve. Nothing posts to NetSuite from the board.</p></div>`;}""")
sub("""  if(a==='hcreate'){const n=document.getElementById('hname'),d=document.getElementById('hdby');homePreview({runName:n&&n.value.trim()||undefined,deliverBy:d&&d.value||undefined});if(HOME.board)homeCreate();else homeRedraw()}
  else if(a==='hclear'){HOME.plan=null;HOME.board=null;HOME.err='';homeRedraw()}""",
    """  if(a==='hcreate'){const per={};(HOME.boards||[]).forEach((B,i)=>{const n=document.getElementById('hname'+i),d=document.getElementById('hdby'+i);per[B.key]={runName:n&&n.value.trim()||undefined,deliverBy:d&&d.value||undefined}});homePreview({per});if(HOME.boards.length)homeCreate();else homeRedraw()}
  else if(a==='hclear'){HOME.plan=null;HOME.board=null;HOME.boards=[];HOME.err='';homeRedraw()}""")
open(out, "w", encoding="utf8").write(s); print("ok", len(s))
