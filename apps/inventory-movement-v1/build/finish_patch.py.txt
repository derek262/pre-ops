"""Derek 12/9 17:31: (1) a run archives when it is FINISHED (has TOs, no active loads, every TO received or closed in
NetSuite), not 5 business days after build; finished runs leave every global view and sit in the view picker
under "Finished runs", where they open on their truck tiles; (2) Summary runs table, tight rows: one line per run, the bar with "N of M" beside it, so everything lines up on the bar.
Apply after run_archive_patch.py. Idempotent. usage: python3 finish_patch.py in.html out.html"""
import sys
s=open(sys.argv[1]).read()
if '/* FINISH:start' in s:
    print('already patched');open(sys.argv[2],'w').write(s);sys.exit()
def rep(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a[:90]);s=s.replace(a,b)
i=s.index('/* a run is archived 5 business days after its build date');j=s.index('\n',s.index('const archivedK=',i))
s=s[:i]+"""/* FINISH:start (Derek 12/9 17:31: finished runs archive. Finished = has TOs, no active loads, every TO received or closed in NetSuite) */
const runFinished=k=>{const t=tosOf([k]);if(!t.length)return false;const M=(typeof S!=='undefined'&&S.M)||null;if(!M)return false;
  return !(M.runs[k]&&M.runs[k].active.length)&&t.every(to=>{const c=nsCode((NSD[to]||{}).s);return c==='RC'||c==='CL'})};
const archivedK=k=>RUNLOG.runs.some(x=>x.k===k)||runFinished(k);
/* FINISH:end */"""+s[j:]
# picker: one Finished group = archived runs
rep("const act=regAll.filter(k=>runActive(M,k)),fin=regAll.filter(k=>!runActive(M,k));","const act=regAll,fin=[];")
rep("""${arc.length?`<optgroup label="Archived runs">""","""${arc.length?`<optgroup label="Finished runs">""")
rep("""`<p class="sub">Archived run: moved to the Run log 5 business days after its build. Its trucks as they finished.</p>`""","""`<p class="sub">Finished run: every TO received or closed in NetSuite. Its trucks as they finished.</p>`""")
rep("""<p class="sub">Finished runs move here 5 business days after their build date. None yet.</p>""","""<p class="sub">Runs move here once finished: every truck delivered and every TO received or closed in NetSuite. None yet.</p>""")
rep("""<p class="sub">Finished runs, removed from the other views 5 business days after build.</p>""","""<p class="sub">Finished runs (every truck delivered, every TO received or closed in NetSuite), removed from the other views. Click one to see its trucks.</p>""")
# bar = centre line of the row
rep('<td class="ctr">${stk(TSf.by[r.k])}<div class="sub">${TSf.by[r.k].delivered} of ${Object.values(TSf.by[r.k]).reduce((a,b)=>a+b,0)} delivered</div></td>',
    '<td class="ctr"><div class="tsl">${stk(TSf.by[r.k])}<span class="sub">${TSf.by[r.k].delivered} of ${Object.values(TSf.by[r.k]).reduce((a,b)=>a+b,0)}</span></div></td>')
rep('.ctr{text-align:center}','.ctr{text-align:center}.tsl{display:flex;align-items:center;gap:8px;justify-content:center}.tsl .stk{flex:1;margin:0}.tsl .sub{white-space:nowrap;min-width:44px;text-align:left}')
open(sys.argv[2],'w').write(s);print('patched')
