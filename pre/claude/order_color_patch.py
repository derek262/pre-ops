"""Chuck's notes via Derek 12/9: (1) Summary tab returns to the global view; (2) runs ordered by build date,
then co-man, then name, everywhere (table, view picker, trucks); trucks inside a day ordered by delivery
location, then run build date, then TO; (3) run colour = co-man colour. Idempotent.
usage: python3 order_color_patch.py in.html out.html"""
import sys
s=open(sys.argv[1]).read()
if '/* ORDER:start' in s:
    print('already patched');open(sys.argv[2],'w').write(s);sys.exit()
def rep(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a[:80]);s=s.replace(a,b)
rep("const allRunKeys=()=>Object.keys(RULES.runs);",
"""/* ORDER:start (Chuck via Derek 12/9: runs by build date, then co-man, then name; colour by co-man) */
const runBuildK=k=>((typeof S!=='undefined'&&S.ovr&&S.ovr.build&&S.ovr.build[k])||(RULES.runs[k]||{}).build||'9999-12-31');
const runOrd=(a,b)=>runBuildK(a).localeCompare(runBuildK(b))||String((RULES.runs[a]||{}).coman||'').localeCompare(String((RULES.runs[b]||{}).coman||''))||a.localeCompare(b);
const COMAN_COL={ASMB:'#0D2C71',TH:'#1F8A8A',HERSHEY:'#6B4FBB',IDM:'#48A8EE',TANDEM:'#B0468B',MTB:'#C27C0E',BMC:'#5E7288'};
/* ORDER:end */
const allRunKeys=()=>Object.keys(RULES.runs).sort(runOrd);""")
rep("const runCol=k=>{const i=activeKeys().indexOf(k);return i<0?'#9AA9B8':RCOL[i%RCOL.length]};",
"const runCol=k=>{const c=(RULES.runs[k]||{}).coman;if(c&&COMAN_COL[c])return COMAN_COL[c];const i=activeKeys().indexOf(k);return i<0?'#9AA9B8':RCOL[i%RCOL.length]};")
rep("else if(a==='tab'){S.tab=v;S.sel=null;S.scrollTo='sec-top';location.hash=v}",
"else if(a==='tab'){S.tab=v;S.sel=null;S.scrollTo='sec-top';if(v==='summary')S.mode='global';location.hash=v}")
rep("const cs=items.filter(i=>i.d===d);",
"const cs=items.filter(i=>i.d===d).sort((x,y)=>destName(x.dest||'').localeCompare(destName(y.dest||''))||runBuildK(x.k).localeCompare(runBuildK(y.k))||String((x.r&&x.r.to)||(x.x&&x.x.id)||'').localeCompare(String((y.r&&y.r.to)||(y.x&&y.x.id)||'')));")
open(sys.argv[2],'w').write(s);print('patched')
