# Truck Execution Board patch (Derek 12/7): Accept anyway on failing checks, "Why you can't approve yet" list in the approve card, Undo on accepted checks and answered rulings.
# Usage: python3 board_patch_accept_anyway.py in.html out.html  (anchors match the reference build and the ANJ/ONT exit boards)
import sys
def patch(s, lane_word):
    def sub(a,b):
        nonlocal s
        assert s.count(a)==1,(s.count(a),a[:80]);s=s.replace(a,b)
    sub('function add(id,st,label,detail,fixes){out.push({id:t.id+":"+id,st:st,label:label,detail:detail,fixes:fixes||[]}',
     'function add(id,st,label,detail,fixes){fixes=fixes||[];var k="ovr:"+t.id+":"+id;if(st!=="ok"&&ovrOk(id)){if(S.ack[k]){st="ok";detail+=" Accepted anyway by you.";fixes=[{l:"Undo accept",f:function(){delete S.ack[k];changed("Check restored: "+t.id+" "+label);}}];}else fixes=fixes.concat([{l:"Accept anyway",f:function(){S.ack[k]=label;changed(t.id+" "+label+" accepted anyway");}}]);}out.push({id:t.id+":"+id,st:st,label:label,detail:detail,fixes:fixes}')
    sub('function checks(t){','/* every failing check except pickup day and frozen-on-dry can be accepted anyway and undone (Derek 12/7) */\nfunction ovrOk(id){return id!=="sched"&&id!=="temp";}\nfunction overrides(){return Object.keys(S.ack).filter(function(k){return k.indexOf("ovr:")===0;});}\nfunction checks(t){')
    sub('var o={a:S.assign,p:S.placed,','var o={ov:overrides().sort(),ak:Object.keys(S.ack).filter(function(k){return k.indexOf("f-")===0;}).sort(),a:S.assign,p:S.placed,')
    sub("h+='<div class=\"rl\"><div class=\"rq\"><span class=\"chip '+(ok?'ok':'warn')+'\">'+(ok?'Answered':'Needs you')+'</span> '+qx+'</div><div class=\"rc\">'+ctl+'</div></div>';",
     "if(ok)ctl+=' '+bt('Undo',function(){undoRuling(r);},'ghost');h+='<div class=\"rl\"><div class=\"rq\"><span class=\"chip '+(ok?'ok':'warn')+'\">'+(ok?'Answered':'Needs you')+'</span> '+qx+'</div><div class=\"rc\">'+ctl+'</div></div>';")
    sub('function answered(r){','function undoRuling(r){if(r.k==="opt"){delete S.rulings[r.id];if(r.id==="mix")delete S.inputs.mix;}else delete S.ack["f-"+r.k];changed("Ruling reopened");}\nfunction answered(r){')
    sub('<div class="sub" id="postnote"></div></div><button class="btn" id="post">Approve plan (Gate G1)</button><button class="btn ghost" id="revoke" hidden>Revoke</button></div>',
     '<div class="sub" id="postnote"></div></div><button class="btn" id="post">Approve plan (Gate G1)</button><button class="btn ghost" id="revoke" hidden>Revoke</button></div><div id="blk"></div>')
    sub('document.getElementById("postnote").textContent=','document.getElementById("blk").innerHTML=blkHtml(tr,appr);\n  document.getElementById("postnote").textContent=')
    sub('function render(){','''/* approve card: why approval is blocked, with each blocker's actions; accepted checks listed with Undo (Derek 12/7) */
function blkHtml(tr,appr){var rows=[];
  tr.forEach(function(t){if(!S.placed[t.id]){rows.push({w:t.id,why:"No pickup day yet.",fx:[{l:"Place on best day",f:function(){suggest(t.id);}}]});return;}
    checks(t).forEach(function(c){if(c.st!=="ok")rows.push({w:t.id,why:c.label+": "+c.detail,fx:c.fixes});});});
  var nc=needCheck();if(!nc.ok)rows.push({w:"Need check",why:nc.detail,fx:[]});
  if(tr.length&&tr.every(function(t){return S.placed[t.id];}))RL.forEach(function(r){if(!answered(r))rows.push({w:"Ruling",why:r.q,fx:[]});});
  var ov=overrides(),h="";
  if(rows.length&&!appr)h+='<h3 style="margin:8px 0 4px">Why you can\\'t approve yet ('+rows.length+')</h3><ul class="chk grp">'+rows.map(function(x){return '<li><span class="'+(x.w==="Ruling"?"w":"f")+'">'+esc(x.w)+'</span><span class="ct">'+esc(x.why)+'</span><span class="acts">'+x.fx.map(function(f){return bt(f.l,f.f);}).join("")+'</span></li>';}).join("")+'</ul>';
  if(ov.length)h+='<h3 style="margin:8px 0 4px">Checks you accepted anyway ('+ov.length+')</h3><ul class="chk grp">'+ov.map(function(k){var q=k.split(":"),tk=tOf(q[1]),lb=typeof S.ack[k]==="string"?S.ack[k]:q.slice(2).join(":");return '<li><span class="w">'+esc(q[1])+'</span><span class="ct">'+esc(lb)+(tk&&deliv(tk)?' · arrives '+lab(deliv(tk)):'')+'</span><span class="acts">'+bt("Undo",function(){delete S.ack[k];changed("Check restored");})+'</span></li>';}).join("")+'</ul>'+(ov.length>1?bt("Undo all accepted checks",function(){ov.forEach(function(k){delete S.ack[k];});changed("All accepted checks restored");},"ghost"):"");
  return h;}
function render(){''')
    sub('(notReady?notReady+" truck(s) still to date or fix above. ":"")','(notReady?notReady+" truck(s) need a pickup day, a fix or Accept anyway (listed below). ":"")')
    return s
if __name__=="__main__":
    s=open(sys.argv[1]).read();open(sys.argv[2],'w').write(patch(s,None));print("ok")
