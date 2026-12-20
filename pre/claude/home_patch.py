#!/usr/bin/env python3
"""Logistics tab landing (Editors only): drop Paul's Coverage Plan (.xlsx) and the dashboard builds a Truck Execution
Board in the Logistics tab. Needs the LG block (lg_dashboard_patch.py) and lgbuild.js beside this script.
Usage: python3 home_patch.py in.html out.html"""
import sys, os

CSS = """
/* Home tab: drop a plan, get a board */
.drop2{display:grid;place-items:center;gap:6px;text-align:center;border:2px dashed var(--rule);border-radius:10px;padding:44px 16px;margin-top:16px;cursor:pointer}
.drop2:hover,.drop2.on{border-color:var(--royal);background:var(--tint)}
.drop2 b{font-size:20px}.drop2 .sub{max-width:520px}
.hprev{border:1px solid var(--rule);border-radius:8px;padding:14px 16px;margin-top:14px;display:grid;gap:10px}
.hprev .facts{margin:0}.hprev label{display:flex;gap:8px;align-items:center;font-size:13px}.hprev input[type=text]{font:13px var(--ui);padding:6px 10px;border:1px solid var(--rule);border-radius:4px;min-width:260px;background:var(--bg);color:var(--ink)}
.hprev .go{background:var(--royal);color:var(--bg);border-color:var(--royal);font-weight:600}
#lghome[hidden]{display:none}
"""

LGDRAW = r"""
function lgDraw(){
  const box=document.getElementById('lg');if(!box||S.tab!=='logistics')return;
  if(!LG.checked){box.querySelector('.lgmsg')||(box.innerHTML='<p class="sub lgmsg">Checking access…</p>');return}
  const runs=lgRuns(),T=lgToday();
  if(LG.run&&!runs.some(r=>r.id===LG.run))LG.run=null;
  if(!box.querySelector('#lgtop'))box.innerHTML='<div class="lgbar" id="lgtop"></div><div id="lghome"></div><p class="manmsg" id="lgerr" hidden></p><div id="lgf"></div>';
  const act=runs.filter(r=>!(r.build<T)),past=runs.filter(r=>r.build<T);
  const opt=r=>'<option value="'+esc(r.id)+'"'+(r.id===LG.run?' selected':'')+'>'+esc(r.title)+'</option>';
  box.querySelector('#lgtop').innerHTML=(LG.run?'<button data-act="lgnew">New board from a plan</button>':'')+
    (runs.length?'<label class="lglock" style="font-size:13px;color:var(--ink)">Open a board <select id="lgsel"><option value="">Choose…</option>'+(act.length?'<optgroup label="Active">'+act.map(opt).join('')+'</optgroup>':'')+(past.length?'<optgroup label="Past builds">'+past.map(opt).join('')+'</optgroup>':'')+'</select></label>':'')+
    '<span class="lglock"><i></i>Logistics only · Editors of this dashboard</span>';
  const er=box.querySelector('#lgerr');er.hidden=!LG.err;er.textContent=LG.err||'';
  const hm=box.querySelector('#lghome');hm.hidden=!!LG.run;
  if(!LG.run){if(hm.dataset.v!==String(HOME.ver)){hm.innerHTML=homeBody();hm.dataset.v=String(HOME.ver)}for(const k in LG.frames)LG.frames[k].el.hidden=true;return}
  const r=runs.find(x=>x.id===LG.run);if(r)lgMount(r);
}
"""

HOME_JS = r"""
/* ===== HOME:start  Logistics tab landing (Editors only): drop Paul's Coverage Plan -> Truck Execution Board =====
   The file is read in this browser; nothing leaves it except the board written to db lg/<id>/meta/src
   (Editors-only rule) and its entry in lg/index. Boards built here run on the shared template
   lg/engine-exit.html, so a template fix reaches every board. */
const HOME={plan:null,board:null,err:'',busy:false,file:'',ver:0};
const homeRedraw=()=>{HOME.ver++;lgDraw()};
async function homeFile(f){
  HOME.err='';HOME.plan=null;HOME.board=null;HOME.file=f.name;LG.run=null;
  if(!/\.xlsx$/i.test(f.name)){HOME.err='Drop the plan as an .xlsx file (Excel). '+f.name+' is not one.';homeRedraw();return}
  try{const sh=await LGB.readXlsx(await f.arrayBuffer());HOME.plan=LGB.parsePlan(sh,f.name);homePreview()}
  catch(e){HOME.err=(e&&e.message)||'This file could not be read.'}
  homeRedraw();
}
function homeOwners(){const o={};for(const k in NS){const x=NS[k];if(x&&x.e&&(x.s==='PF'||x.s==='PR'))o[x.e]=(o[x.e]||0)+1}return {asof:NSASOF,open:o}}
function homePreview(opts){try{HOME.board=LGB.buildBoard(HOME.plan,Object.assign({owners:homeOwners()},opts||{}));HOME.err=''}catch(e){HOME.board=null;HOME.err=(e&&e.message)||'The board could not be built.'}}
async function homeCreate(){
  if(!HOME.board||HOME.busy||!LG.db)return;HOME.busy=true;HOME.err='';homeRedraw();
  try{
    const runs=((LG.idx&&LG.idx.runs)||[]).slice();let id=HOME.board.id,i=2;while(runs.some(r=>r.id===id)||id==='index')id=HOME.board.id+'-'+(i++);
    const b=HOME.board;
    await LG.db.doc('lg/'+id+'/meta/src').set(lgCopy({v:1,engine:'exit',data:b.data,tokens:b.tokens,file:HOME.file,at:new Date().toISOString()}));
    runs.push({id,title:b.title,build:b.build,src:'db',engine:'exit',file:HOME.file});
    await LG.db.doc('lg/index').update({runs:lgCopy(runs)});
    HOME.plan=null;HOME.board=null;HOME.busy=false;HOME.ver++;LG.run=id;lgDraw();
  }catch(e){HOME.busy=false;HOME.err='The board was not saved ('+((e&&(e.code||e.message))||'error')+'). Try again.';homeRedraw()}
}
function homeBody(){
  let h=`<label class="drop2" for="hfile"><b>Drop Paul's plan here</b><span class="sub">Coverage Plan (.xlsx), or click to choose the file. A Truck Execution Board is built with trucks ready to place.</span></label><input id="hfile" type="file" accept=".xlsx" hidden>`;
  if(HOME.err)h+=`<p class="manmsg">${esc(HOME.err)}</p>`;
  const B=HOME.board;
  if(B){const s=B.summary;
    h+=`<div class="hprev"><div class="facts"><b>${esc(HOME.file)}</b></div>
      <div class="facts"><span>From <b>${esc(s.origin)}</b> to <b>${esc(s.dests.join(' and '))}</b></span><span><b>${s.lines}</b> lines</span><span><b>${s.pallets}</b> plan pallets</span><span><b>${s.lb.toLocaleString('en-US')}</b> lb</span><span><b>${s.trucks}</b> trucks proposed</span>${s.holds?`<span><b>${s.holds}</b> held (section B, not on trucks)</span>`:''}${s.split?`<span><b>${s.split}</b> lines split across trucks</span>`:''}</div>
      <label>Run name <input type="text" id="hname" value="${esc(B.title)}"></label>
      <label>Deliver by <input type="date" id="hdby" value="${esc(B.build)}"></label>
      <div class="bar"><button class="go" data-act="hcreate" ${HOME.busy?'disabled':''}>${HOME.busy?'Building…':'Create board'}</button><button data-act="hclear">Cancel</button></div>
      <p class="sub">Next: place trucks on pickup days, answer the open questions, approve. Nothing posts to NetSuite from the board.</p></div>`;}
  return h;
}
document.addEventListener('click',e=>{const t=e.target.closest('[data-act]');if(!t)return;const a=t.dataset.act;
  if(a==='hcreate'){const n=document.getElementById('hname'),d=document.getElementById('hdby');homePreview({runName:n&&n.value.trim()||undefined,deliverBy:d&&d.value||undefined});if(HOME.board)homeCreate();else homeRedraw()}
  else if(a==='hclear'){HOME.plan=null;HOME.board=null;HOME.err='';homeRedraw()}
  else if(a==='lgnew'){LG.run=null;LG.err='';homeRedraw()}});
document.addEventListener('change',e=>{const t=e.target;if(!t)return;
  if(t.id==='hfile'&&t.files[0])homeFile(t.files[0]);
  else if(t.id==='lgsel'){LG.run=t.value||null;LG.err='';lgDraw()}});
let LGTPL=null;
async function lgTemplate(name){if(LGTPL&&LGTPL.n===name)return LGTPL.t;const r=await fetch('lg/engine-'+name+'.html',{cache:'no-store'});if(!r.ok)throw new Error('template '+r.status);LGTPL={n:name,t:await r.text()};return LGTPL.t}
/* ===== HOME:end ===== */
"""

def sub(s, old, new, count=1):
    n = s.count(old)
    if n != count:
        sys.exit(f"anchor {n}x (want {count}): {old[:90]!r}")
    return s.replace(old, new)

def main(src, dst):
    s = open(src, encoding="utf8").read()
    if "HOME:start" in s:
        sys.exit("Home tab already present")
    lgb = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lgbuild.js"), encoding="utf8").read()
    lgb = lgb.replace("if(typeof module!=='undefined')module.exports=LGB;", "")
    s = sub(s, "/* Logistics tab: Truck Execution Boards, Editors only */", CSS.strip() + "\n/* Logistics tab: Truck Execution Boards, Editors only */")
    # Logistics tab opens on the drop box; boards are picked from one menu (no row of every run)
    a = s.find("function lgDraw(){"); b = s.find("\nfunction lgInit(){", a)
    if a < 0 or b < 0: sys.exit("lgDraw not found")
    s = s[:a] + LGDRAW.strip() + s[b:]
    # boards built from a dropped plan: template + data from db
    s = sub(s, "async function lgOpen(r){\n",
               "async function lgOpen(r){\n  if(r.src==='db'){const sn=await LG.db.doc('lg/'+r.id+'/meta/src').get();if(!sn.exists)throw new Error('board data missing');const d=sn.data();return {html:LGB.assembleBoard(await lgTemplate(d.engine||'exit'),{data:d.data,tokens:d.tokens}),seed:{}}}\n")
    # a dropped .xlsx goes to Home (Editors); the Owlery CSV keeps its old path
    s = sub(s, "addEventListener('drop',e=>{e.preventDefault();dc=0;$('#drop').classList.remove('on');const f=e.dataTransfer.files[0];if(f)",
               "addEventListener('drop',e=>{e.preventDefault();dc=0;$('#drop').classList.remove('on');const f=e.dataTransfer.files[0];if(f&&/\\.xlsx$/i.test(f.name)&&LG.can){S.tab='logistics';location.hash='logistics';LG.run=null;render();homeFile(f);return}if(f)")
    s = sub(s, '<div class="drop" id="drop">Drop the open-loads CSV</div>', '<div class="drop" id="drop">Drop the plan (.xlsx) or the open-loads CSV</div>')
    s = sub(s, "/* ===== LG:end ===== */", "/* ===== LG:end ===== */\n" + lgb.strip() + "\n" + HOME_JS.strip())
    open(dst, "w", encoding="utf8").write(s)
    print("patched ->", dst, len(s))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
