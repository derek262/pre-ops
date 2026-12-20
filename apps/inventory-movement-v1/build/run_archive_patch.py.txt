"""Derek 12/9 16:45: (1) Summary runs table: Truck status and Status centred; (2) Trucks: no truck-level
archive and no Archive toggle; trucks stay on the board until their RUN is archived (5 business days after
build); an archived run opens from the view picker ("Archived runs") or the Run log and shows its truck tiles;
(3) "Load open-loads CSV" button removed; (4) dock plan calendar pages forward/back 14 days;
(5) "Warehouse forecast" renamed "Logistics forecast". Idempotent. usage: python3 run_archive_patch.py in.html out.html"""
import sys
s=open(sys.argv[1]).read()
if '/* RUNARCH:start' in s:
    print('already patched');open(sys.argv[2],'w').write(s);sys.exit()
def rep(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:90]);s=s.replace(a,b)
# 1 centre
rep('.stk{display:flex;','.ctr{text-align:center}.ctr .stk{margin:0 auto}.stk{display:flex;')
rep('<th style="min-width:200px">Truck status</th><th>Status</th>','<th class="ctr" style="min-width:200px">Truck status</th><th class="ctr">Status</th>')
rep('<td>${stk(TSf.by[r.k])}<div class="sub">','<td class="ctr">${stk(TSf.by[r.k])}<div class="sub">')
rep('<td>${pill(r.cls,r.why)}</td></tr>`).join(\'\')+`</tbody></table></div>`;\n  }else{','<td class="ctr">${pill(r.cls,r.why)}</td></tr>`).join(\'\')+`</tbody></table></div>`;\n  }else{')
# 2 run-level archive only
a0=s.index('  const T0=todayISO(),folded=[];')
a1=s.index("  const d",s.index('const viewBar=`',a0))
s=s[:a0]+"""  /* RUNARCH:start (Derek 12/9: archive at the run level only; no truck-level archive, no Archive toggle) */
  for(const i of items)i.dl=delivOf(i);
  const isArch=false,viewBar=(S.mode==='run'&&archivedK(S.run))?`<p class="sub">Archived run: moved to the Run log 5 business days after its build. Its trucks as they finished.</p>`:'';
  /* RUNARCH:end */
"""+s[a1:]
rep("""const opt=k=>`<option value="${esc(k)}" ${k===cur?'selected':''}>""","""const arc=allRunKeys().filter(k=>archivedK(k)&&(M.runs[k]||tosOf([k]).length)).sort((a,b)=>runBuildK(b).localeCompare(runBuildK(a)));
  const opt=k=>`<option value="${esc(k)}" ${k===cur?'selected':''}>""")
rep("""${fin.length?`<optgroup label="Finished runs">${fin.map(opt).join('')}</optgroup>`:''}</select>`;""","""${fin.length?`<optgroup label="Finished runs">${fin.map(opt).join('')}</optgroup>`:''}${arc.length?`<optgroup label="Archived runs">${arc.map(opt).join('')}</optgroup>`:''}</select>`;""")
rep("""rows.map(r=>`<tr><td><b>${esc(r.k)}</b></td><td>${esc(CONAME[r.coman]||r.coman||'')}</td>""","""rows.map(r=>`<tr class="click" data-act="runarch" data-v="${esc(r.k)}" title="Open this run's trucks"><td><b>${esc(r.k)}</b></td><td>${esc(CONAME[r.coman]||r.coman||'')}</td>""")
rep("else if(a==='global'){S.mode='global';S.sel=null;S.scrollTo='sec-top'}",
"else if(a==='global'){S.mode='global';S.sel=null;S.scrollTo='sec-top'}\n  else if(a==='runarch'){S.run=v;S.mode='run';S.tab='trucks';S.sel=null;S.scrollTo='sec-top';location.hash='trucks'}\n  else if(a==='whoff'){S.whOff=Math.max(0,Math.min(56,(S.whOff||0)+(+v)));S.sel=null;S.M=buildModel(S.csv,S.today)}")
rep("function pickRun(M){\n  const reg=regKeys().filter(k=>M.runs[k]);\n  if(!S.run||!M.runs[S.run])",
"function pickRun(M){\n  const reg=regKeys().filter(k=>M.runs[k]);\n  if(!S.run||(!M.runs[S.run]&&!tosOf([S.run]).length))")
# 3 CSV button
rep('<label class="btn" for="f">Load open-loads CSV</label><input id="f" type="file" accept=".csv,text/csv" hidden>','')
rep("$('#f').onchange=e=>","if($('#f'))$('#f').onchange=e=>")
# 4 calendar paging
rep("const days=[];for(let i=0;i<RULES.window;i++)days.push(add(T,i));","const days=[];for(let i=0;i<RULES.window;i++)days.push(add(T,((typeof S!=='undefined'&&S.whOff)||0)+i));")
rep("else if(a==='tab'){S.tab=v;S.sel=null;","else if(a==='tab'){if(v!=='warehouses'&&S.whOff){S.whOff=0;S.M=buildModel(S.csv,S.today)}S.tab=v;S.sel=null;")
rep("""  let h=`<div class="scroll"><table class="grid">""","""  const off=S.whOff||0;
  let h=`<div class="bar" style="margin:6px 0" role="group" aria-label="Dock plan dates"><button data-act="whoff" data-v="-14" ${off?'':'disabled'}>‹ Previous 14 days</button><span class="sub">${fmtL(days[0])} to ${fmtL(days[days.length-1])}</span><button data-act="whoff" data-v="14" ${off>=56?'disabled':''}>Next 14 days ›</button>${off?'<button data-act="whoff" data-v="-999">Back to today</button>':''}</div>${off>=14?'<p class="sub">Owlery loads are pulled up to 25 days ahead; past that the grid shows NetSuite TOs and open POs only.</p>':''}<div class="scroll"><table class="grid">""")
# 5 rename
rep("""<h2 id="sec-fc">Warehouse forecast</h2>""","""<h2 id="sec-fc">Logistics forecast</h2>""")
open(sys.argv[2],'w').write(s);print('patched')
