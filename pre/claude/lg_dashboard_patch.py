#!/usr/bin/env python3
"""Add the Editors-only Logistics tab (Truck Execution Boards) to the Material Movement Dashboard.
Usage: python3 lg_dashboard_patch.py in.html out.html
Idempotent: stops if the LG block is already present. Every anchor must match exactly once, else it
stops without writing (no silent partial patch)."""
import sys

CSS = r"""
/* Logistics tab: Truck Execution Boards, Editors only */
#lg{margin-top:12px}
.lgbar{display:flex;gap:8px 14px;align-items:center;flex-wrap:wrap;margin:6px 0 10px}
.lgbar .seg{margin:0;flex-wrap:wrap;gap:6px}.lgbar .seg button{border-radius:1000px!important;border-left:1px solid var(--rule)!important}
.lgbar .seg button.on{border-color:var(--royal)!important}.lgbar .seg button.done{color:var(--mute)}
.lglock{font-size:12px;color:var(--mute);display:inline-flex;gap:6px;align-items:center}
.lglock i{width:8px;height:8px;border-radius:50%;background:var(--good);display:inline-block}
#lgf iframe{display:block;width:100%;border:1px solid var(--rule);border-radius:8px;background:var(--bg)}
#lgf iframe[hidden]{display:none}
"""

JS = r"""
/* ===== LG:start  LOGISTICS TAB (Truck Execution Boards, Editors only) =====
   Who sees it: people who can edit this dashboard (Editors and the owner). Viewers never get the tab.
   Lock: each board ships as x/<file>.json, AES-256-GCM ciphertext. The key and the run list sit in db
   doc lg/index, and db rule "lg" needs Editor to read or write, so a Viewer who fetches a file gets
   ciphertext only. Board state lives at db lg/<run>/<board path> (same rule).
   Boards run unchanged in a same-origin frame; window.claude.use('db') inside a board is mapped to
   lg/<run>/..., and use('comments') returns null (comments here would be visible to every viewer).
   Pack or update a board: claude/lg_pack.py, then publish its x/ file and merge lg/index. */
const LG={can:false,checked:false,db:null,idx:null,err:'',key:null,run:null,frames:{},seeded:{}};
function lgB64(s){const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return u}
async function lgKey(){if(LG.key)return LG.key;LG.key=await crypto.subtle.importKey('raw',lgB64(LG.idx.key),'AES-GCM',false,['decrypt']);return LG.key}
async function lgOpen(r){
  const res=await fetch(r.file,{cache:'no-store'});if(!res.ok)throw new Error('file '+res.status);
  const o=await res.json();
  const pt=await crypto.subtle.decrypt({name:'AES-GCM',iv:lgB64(o.iv),additionalData:new TextEncoder().encode(r.id)},await lgKey(),lgB64(o.ct));
  const ds=new Blob([pt]).stream().pipeThrough(new DecompressionStream('gzip'));
  return JSON.parse(await new Response(ds).text());
}
/* board data is built in the frame's realm; copy it into this page's realm before db sees it */
const lgCopy=v=>v==null?v:JSON.parse(JSON.stringify(v));
function lgDoc(run,p,seed){
  const ref=LG.db.doc('lg/'+run+'/'+p),sk=run+'|'+p;
  const fake=()=>({exists:true,id:p.split('/').pop(),data:()=>seed});
  return {
    get:()=>ref.get().then(sn=>(!sn.exists&&seed)?fake():sn),
    set:(d,o)=>o===undefined?ref.set(lgCopy(d)):ref.set(lgCopy(d),lgCopy(o)),update:d=>ref.update(lgCopy(d)),delete:()=>ref.delete(),
    onSnapshot:(cb,er)=>ref.onSnapshot(sn=>{
      if(!sn.exists&&seed){if(!LG.seeded[sk]){LG.seeded[sk]=1;ref.set(seed).catch(()=>{LG.seeded[sk]=0})}cb(fake());return}
      cb(sn)},er)
  };
}
window.__lgUse=(run,name)=>{
  if(name!=='db'||!LG.db||!LG.can)return Promise.resolve(null);
  const f=LG.frames[run],seed=(f&&f.seed)||{};
  return Promise.resolve({doc:p=>lgDoc(run,p,seed[p]),collection:p=>LG.db.collection('lg/'+run+'/'+p)});
};
function lgTheme(){const t=document.documentElement.getAttribute('data-theme');for(const k in LG.frames){const fr=LG.frames[k].el;try{const d=fr.contentDocument;if(d&&d.documentElement){if(t)d.documentElement.setAttribute('data-theme',t);else d.documentElement.removeAttribute('data-theme')}}catch(e){}}}
new MutationObserver(lgTheme).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
function lgSize(){const f=document.getElementById('lgf');if(!f||!f.offsetParent)return;const top=f.getBoundingClientRect().top;const h=Math.max(420,window.innerHeight-Math.max(0,top)-12);for(const k in LG.frames)LG.frames[k].el.style.height=h+'px'}
addEventListener('resize',lgSize);
function lgToday(){const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')}
function lgRuns(){const r=(LG.idx&&LG.idx.runs)||[];const T=lgToday();return r.slice().sort((a,b)=>((a.build<T)-(b.build<T))||String(a.build).localeCompare(String(b.build))||String(a.title).localeCompare(String(b.title)))}
async function lgMount(r){
  const host=document.getElementById('lgf');if(!host)return;
  if(!LG.frames[r.id]){
    const el=document.createElement('iframe');el.title='Truck Execution Board · '+r.title;el.hidden=true;
    LG.frames[r.id]={el,seed:{},state:'loading'};host.appendChild(el);lgSize();
    try{
      const d=await lgOpen(r);LG.frames[r.id].seed=d.seed||{};
      const t=document.documentElement.getAttribute('data-theme');
      const shim='<script>window.claude={use:function(n){return parent.__lgUse('+JSON.stringify(r.id)+',n)}};'+(t?'document.documentElement.setAttribute("data-theme",'+JSON.stringify(t)+');':'')+'<\/script>';
      const h=d.html,i=h.search(/<head[^>]*>/i);
      el.addEventListener('load',()=>{lgTheme()});
      el.srcdoc=i<0?shim+h:h.slice(0,i)+h.slice(i).replace(/<head[^>]*>/i,m=>m+shim);
      LG.frames[r.id].state='ok';
    }catch(e){LG.frames[r.id].state='err';LG.err='This board could not be opened ('+(e&&e.message||'error')+'). Reload the page; if it persists, ask Claude to re-pack it.'}
  }
  for(const k in LG.frames)LG.frames[k].el.hidden=(k!==r.id);
  lgSize();
}
function lgDraw(){
  const box=document.getElementById('lg');if(!box||S.tab!=='logistics')return;
  if(!LG.checked){box.querySelector('.lgmsg')||(box.innerHTML='<p class="sub lgmsg">Checking access…</p>');return}
  const runs=lgRuns();
  if(!LG.idx||!runs.length){box.innerHTML='<p class="sub lgmsg">'+esc(LG.err||'No Truck Execution Boards yet.')+'</p>';return}
  if(!LG.run||!runs.some(r=>r.id===LG.run))LG.run=runs[0].id;
  const T=lgToday();
  let bar=box.querySelector('.lgbar');
  if(!bar){box.innerHTML='<div class="lgbar"><div class="seg" id="lgseg"></div><span class="lglock"><i></i>Logistics only · Editors of this dashboard</span></div><p class="manmsg" id="lgerr" hidden></p><div id="lgf"></div>';bar=box.querySelector('.lgbar')}
  box.querySelector('#lgseg').innerHTML=runs.map(r=>'<button data-act="lgrun" data-v="'+esc(r.id)+'" class="'+(r.id===LG.run?'on':'')+(r.build<T?' done':'')+'" title="Build '+esc(r.build||'')+'">'+esc(r.title)+'</button>').join('');
  const er=box.querySelector('#lgerr');er.hidden=!LG.err;er.textContent=LG.err||'';
  const r=runs.find(x=>x.id===LG.run);if(r)lgMount(r);
}
function lgInit(){
  if(!LG.db||!LG.can){LG.checked=true;if(S.M)render();return}
  const tm=setTimeout(()=>{LG.checked=true;LG.err='Boards did not load. Reload the page.';lgDraw()},10000);
  LG.db.doc('lg/index').onSnapshot(sn=>{clearTimeout(tm);LG.checked=true;
    if(!sn.exists){LG.idx=null;LG.err=''}else{const d=sn.data();if(LG.idx&&d.key!==LG.idx.key){LG.key=null}LG.idx=d;LG.err=''}
    if(S.M)render()},
    ()=>{clearTimeout(tm);LG.checked=true;LG.can=false;LG.idx=null;if(S.M)render()});
}
document.addEventListener('click',e=>{const b=e.target.closest('[data-act="lgrun"]');if(!b)return;LG.run=b.dataset.v;LG.err='';lgDraw()});
/* ===== LG:end ===== */
"""

def sub(s, old, new, count=1):
    n = s.count(old)
    if n != count:
        sys.exit(f"anchor found {n} times (want {count}): {old[:90]!r}")
    return s.replace(old, new)

def main(src, dst):
    s = open(src, encoding="utf8").read()
    if "LG:start" in s:
        sys.exit("Logistics tab already present; nothing to do")
    # 1 styles
    s = sub(s, "table.tt td,table.tt th{white-space:nowrap;", CSS.strip() + "\ntable.tt td,table.tt th{white-space:nowrap;")
    # 2 persistent host outside #view (render() rewrites #view; boards keep their frames)
    s = sub(s, '<div id="view"></div>', '<div id="view"></div>\n  <div id="lg" hidden></div>')
    # 3 tab list
    s = sub(s, "['scorecard','Scorecard'],['rules','Rules']", "['scorecard','Scorecard'],['logistics','Logistics'],['rules','Rules']")
    # 4 tab bar: Logistics only for Editors
    s = sub(s, "$('#tabs').innerHTML=TABS.filter(t=>!(t[0]==='materials'&&S.mode==='global'))",
               "if(S.tab==='logistics'&&LG.checked&&!LG.can)S.tab='summary';\n  $('#tabs').innerHTML=TABS.filter(t=>!(t[0]==='materials'&&S.mode==='global')&&!(t[0]==='logistics'&&!LG.can))")
    # 5 view switch
    s = sub(s, "else if(S.tab==='clean')h=cleanTab(M,C);else h=summaryTab(M,keys);\n  $('#view').innerHTML=h;",
               "else if(S.tab==='clean')h=cleanTab(M,C);else if(S.tab==='logistics')h='';else h=summaryTab(M,keys);\n  $('#view').innerHTML=h;\n  $('#view').hidden=S.tab==='logistics';$('#lg').hidden=S.tab!=='logistics';if(S.tab==='logistics')lgDraw();")
    # 6 module + access check (reuses the dashboard's existing user/db handles)
    s = sub(s, "function setMan(v){", JS.strip() + "\nfunction setMan(v){")
    s = sub(s, "  const db=await C.use('db');if(!db){if(S.M)render();return}\n  MAN.db=db;",
               "  LG.can=MAN.can;\n  const db=await C.use('db');if(!db){LG.checked=true;if(S.M)render();return}\n  MAN.db=db;LG.db=db;lgInit();")
    s = sub(s, "const C=window.claude;if(!C||!C.use)return;", "const C=window.claude;if(!C||!C.use){LG.checked=true;if(S.M)render();return}")
    open(dst, "w", encoding="utf8").write(s)
    print("patched ->", dst, len(s), "bytes")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
