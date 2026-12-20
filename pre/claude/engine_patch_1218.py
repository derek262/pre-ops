#!/usr/bin/env python3
"""Board engine patch, Derek 12/18 (Inventory Movement Dashboard, Logistics tab boards).
Usage: python3 engine_patch_1218.py engine_in.html engine_out.html
Idempotent guard: stops if the marker ENG1218 is already present.
 1 Accept a short and still post (post without the short line, or post with it = build anyway); hold stays an option
 2 SLA miss within 2 calendar days is auto-accepted
 3 Descriptive short / on-PO / to-fix tags
 4 Docks-by-day grid runs full screen width
 5 Approve card checklist and Need check items jump to the slot to confirm
 6 Plain wording on the dock, tomode and TO-header rulings
 7 Epogee ITOs (Murphy trucks) post from the board through the epogee-ito skill
"""
import sys
src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf8").read()
assert "ENG1218" not in s, "already patched"

def sub(a, b, cnt=1):
    global s
    n = s.count(a)
    assert n == cnt, (n, a[:120])
    s = s.replace(a, b)

# ---------- CSS ----------
sub(".tk.o-Assemblers,.opill.o-Assemblers{background:#5856d6;color:#fff}.stophd.o-Assemblers{border-left-color:#5856d6}\n</style>",
    ".tk.o-Assemblers,.opill.o-Assemblers{background:#5856d6;color:#fff}.stophd.o-Assemblers{border-left-color:#5856d6}\n"
    "/* ENG1218 */\nhtml,body{overflow-x:clip}\n"
    ".card.dock{width:calc(100vw - 24px);max-width:none;margin-left:calc(50% - 50vw + 12px)}\n"
    ".chip.cw{white-space:normal;line-height:1.3;border-radius:10px}\n"
    ".pick b.near{color:var(--warn)}\n"
    "[data-go]{cursor:pointer}.chk li[data-go]:hover,.rl[data-go]:hover{background:var(--accent-soft)}\n"
    "a.golink{color:var(--accent);font-weight:600;cursor:pointer;text-decoration:none}\n"
    ".flash{animation:flash 1.8s ease-out}@keyframes flash{0%{box-shadow:inset 0 0 0 3px var(--accent);background:var(--accent-soft)}100%{box-shadow:inset 0 0 0 0 transparent}}\n"
    ".ito{display:inline-block;font-size:11px;font-weight:700;border-radius:6px;padding:1px 7px;background:#8e6b3a;color:#fff;margin-left:6px}\n"
    "</style>")

# ---------- state ----------
sub('var S={assign:{},placed:{},extra:[],rulings:{},ack:{},inputs:{},approval:null,multi:{},ttype:{},post:{},hold:{},splits:[]};',
    'var S={assign:{},placed:{},extra:[],rulings:{},ack:{},inputs:{},approval:null,multi:{},ttype:{},post:{},hold:{},splits:[],short:{}};\n'
    'var SLAGR=2;/* Derek 12/18: a delivery up to 2 calendar days after the SLA is accepted automatically */\n'
    'function shortOf(l){return (S.short||{})[l.id]||null;}\n'
    'function slaDays(t,dl){return Math.round((d2(dl)-d2(slaT(t)))/864e5);}\n'
    'function slaOver(t,dl){return slaDays(t,dl)>SLAGR;}')
sub('var KEYS=["assign","placed","extra","rulings","ack","inputs","approval","multi","ttype","post","hold","splits"];',
    'var KEYS=["assign","placed","extra","rulings","ack","inputs","approval","multi","ttype","post","hold","splits","short"];')
sub('if(!S.splits)S.splits=[];rebuild();', 'if(!S.splits)S.splits=[];if(!S.short)S.short={};rebuild();')
sub('h:S.hold,r:S.rulings,s:S.splits};var s=JSON.stringify(o)', 'h:S.hold,r:S.rulings,s:S.splits};if(S.short&&Object.keys(S.short).length)o.sh=S.short;/* only when used, so older approvals keep their hash */var s=JSON.stringify(o)')

# truck readiness ignores lines you chose to ship short
sub('function truckReady(t){var m=TODAY,none=false;truckLines(t).forEach(function(l){var r=lineReady(l);',
    'function truckReady(t){var m=TODAY,none=false;truckLines(t).forEach(function(l){if(shortOf(l)&&lineSt(l)==="none")return;var r=lineReady(l);')

# ---------- legs: lines left off a TO do not post; Epogee ITO legs ----------
sub('function legs(t){var ss=stops(t),ls=truckLines(t),out=[],perRun=S.rulings.tomode==="run";',
    'function legs(t){var ss=stops(t),ls=truckLines(t).filter(function(l){return shortOf(l)!=="off";}),out=[],perRun=S.rulings.tomode==="run";')
sub('var dmemo=MEMOF(rel,t,o,i,ss.length,po,g);var memo=P.memo||dmemo;\n      out.push({vendor:t.vendor||null,',
    'var dmemo=t.vendor?itoMemo(rel,pr,t,po):MEMOF(rel,t,o,i,ss.length,po,g);var memo=P.memo||dmemo;\n      out.push({ito:!!t.vendor,vendor:t.vendor||null,')
sub('function poOf(t){return ((S.post[t.id+"|*"]||{}).po)||"";}',
    'function poOf(t){return ((S.post[t.id+"|*"]||{}).po)||"";}\n'
    '/* Epogee ITO memo per the epogee-ito skill: [co-man PO] | LT#### (<co-man> <run M/D>) | MURPHY-0n | Epogee ITO Murphy to <co-man> */\n'
    'function itoMemo(rel,pr,t,po){var pre=POF?(/tandem/i.test(COMAN.name)?"Tandem PO ":/turkey/i.test(COMAN.name)?"THPO ":"PO ")+(po||POF.pending)+" | ":"";return pre+rel+" ("+COMAN.short+" "+sh(pr.prod)+") | "+t.id+" | Epogee ITO Murphy to "+COMAN.short;}')

# ---------- checks ----------
sub('function ovrOk(id){return id!=="sched"&&id!=="temp";}',
    'function ovrOk(id){return id!=="sched"&&id!=="temp"&&id!=="short";}')
old_stock = '''    if(none.length)add("stock","fail","Stock vs pickup",none.map(function(l){return l.id+" "+fmt(l.qty)+" "+l.uom+": "+fmt(l.oh||0)+" available at "+l.origin+" and no dated PO covers it"+(l.past?" (past ETA: "+l.past+")":"");}).join("; ")+".",[{l:"Hold this truck (no TO posts)",f:function(){S.hold[t.id]=1;changed(t.id+" held");}}]);
    else if(onpo.length&&p&&p<rd)'''
new_stock = '''    var opn=none.filter(function(l){return !shortOf(l);}),acc=none.filter(function(l){return shortOf(l);});
    if(opn.length){var nm=opn.map(function(l){return l.spec;}).join(", ");
      add("short","fail","Short",opn.map(shortTxt).join("; ")+".",[{l:"Post without "+nm+" (ship short)",f:function(){opn.forEach(function(l){S.short[l.id]="off";});changed(nm+" left off "+t.id+"; the rest posts");}},{l:"Post with "+nm+" on the TO (build anyway)",f:function(){opn.forEach(function(l){S.short[l.id]="on";});changed(nm+" stays on "+t.id+"; posts as planned");}},{l:"Hold "+t.id+" (no TO posts)",f:function(){S.hold[t.id]=1;changed(t.id+" held");}}]);}
    else if(acc.length)add("short","ok","Short",acc.map(function(l){return l.spec+" "+fmt(l.qty)+" "+l.uom+(shortOf(l)==="off"?" is left off the TO":" stays on the TO (build anyway)");}).join("; ")+". Your call: the rest posts, and the short watch follows up on "+(acc.map(function(l){return (l.allpo||[]).join(" + ");}).filter(Boolean).join(", ")||"the missing stock")+".",[{l:"Undo short call",f:function(){acc.forEach(function(l){delete S.short[l.id];});changed("Short call undone for "+t.id);}}]);
    if(opn.length){}
    else if(onpo.length&&p&&p<rd)'''
sub(old_stock, new_stock)
sub('''    else add("stock","ok","Stock vs pickup",onpo.length?"PO risk accepted; ready "+lab(rd)+".":(t.vendor?"Epogee ships from its own stock.":"Every line is available at "+stops(t).join(" and ")+" now ("+STOCK_ASOF+")."));}''',
    '''    else add("stock","ok","Stock vs pickup",onpo.length?"PO risk accepted; ready "+lab(rd)+".":(t.vendor?"Epogee ships from its own stock.":(acc.length?"Everything else is available at "+stops(t).join(" and ")+" now ("+STOCK_ASOF+").":"Every line is available at "+stops(t).join(" and ")+" now ("+STOCK_ASOF+").")));}''')
# SLA with 2-day grace
sub('''  var late=dl>sla,np=needPick(sla,t);
  add("sla",late?"fail":"ok","SLA deliver-by",lab(dl)+" arrival vs "+sr.id+" deliver-by "+lab(sla)+(sr.slaOk||S.ack["f-sla"]?"":" (ASSUMED)")+". "+(late?"Late.":"On time by "+Math.round((d2(sla)-d2(dl))/864e5)+" calendar days."),late&&np?[{l:"Move to "+lab(np),f:function(){S.placed[t.id]=np;changed("Moved");}}]:[]);''',
    '''  var ld=slaDays(t,dl),late=ld>SLAGR,np=needPick(sla,t);
  add("sla",late?"fail":"ok","SLA deliver-by",lab(dl)+" arrival vs "+sr.id+" deliver-by "+lab(sla)+(sr.slaOk||S.ack["f-sla"]?"":" (ASSUMED)")+". "+(late?"Late by "+ld+" calendar days.":(ld>0?ld+" day"+(ld===1?"":"s")+" after the SLA: accepted automatically (within "+SLAGR+" days).":"On time by "+(-ld)+" calendar days.")),late&&np?[{l:"Move to "+lab(np),f:function(){S.placed[t.id]=np;changed("Moved");}}]:[]);''')
# short line text helper next to checks
sub('function tstate(t){', '''function shortTxt(l){return l.spec+" "+l.name+" "+fmt(l.qty)+" "+l.uom+": "+fmt(l.oh||0)+" at "+l.origin+(l.past?"; relies on PO "+l.past:((l.allpo&&l.allpo.length)?"; relies on PO "+l.allpo.join(" + ")+" (no ready date)":"; no PO covers it"));}
function tstate(t){''')

# ---------- tags ----------
sub('function stockChip(t){if(held(t))return chip("na","held");var s=truckLines(t).map(lineSt);return s.indexOf("none")>-1?chip("bad","short"):s.indexOf("po")>-1?chip("warn","on PO"):chip("ok",t.vendor?"Epogee":"on hand");}',
    '''function poTag(l){var p=(l.allpo&&l.allpo.length?l.allpo:linePOs(l))||[];if(!p.length)return "no PO";return "PO "+p.join("+")+(l.past?" overdue":(lineReady(l)&&lineReady(l)!==TODAY?" ready "+sh(lineReady(l)):""));}
function stockChip(t){if(held(t))return chip("na cw","Held: no TO posts");var ls=truckLines(t),sl=ls.filter(function(l){return lineSt(l)==="none";}),pl=ls.filter(function(l){return lineSt(l)==="po";});
  if(sl.length){var op=sl.filter(function(l){return !shortOf(l);});return chip((op.length?"bad":"warn")+" cw",(op.length?"Short: ":"Ships short: ")+sl.map(function(l){return l.spec+" ("+poTag(l)+")";}).join(", "));}
  if(pl.length)return chip("warn cw","On PO: "+pl.map(function(l){return l.spec+" ("+poTag(l)+")";}).join(", "));
  return chip("ok",t.vendor?"Epogee stock":"On hand");}''')
sub('''chip("bad","short"+((l.allpo&&l.allpo.length)?" · relies on "+esc(l.allpo.join(" + ")):" · no PO"));}''',
    '''(shortOf(l)?chip("warn cw",shortOf(l)==="off"?"Ships short · left off the TO":"Ships short · stays on the TO"):chip("bad cw","Short · "+fmt(l.oh||0)+" at "+esc(l.origin)+" · "+(l.past?"relies on PO "+esc(l.past):((l.allpo&&l.allpo.length)?"relies on PO "+esc(l.allpo.join(" + ")):"no PO covers it"))));}''')
sub("""'<div>'+(nfix?chip("bad",nfix+" to fix"):chip("ok","ready"))+'</div></div>'""",
    """'<div>'+fixChip(ck)+'</div></div>'""")
sub('function badge(r){', '''function fixChip(ck){var f=ck.filter(function(x){return x.st==="fail";}).map(function(x){return x.label;}),w=ck.filter(function(x){return x.st==="warn";}).map(function(x){return x.label;});
  if(!f.length&&!w.length)return chip("ok","Ready");return chip((f.length?"bad":"warn")+" cw",(f.length?"Fix: "+f.join(", "):"")+(f.length&&w.length?" · ":"")+(w.length?"Check: "+w.join(", "):""));}
function badge(r){''')
# wider last column for the descriptive fix tag
sub('.top{grid-template-columns:30px 92px minmax(110px,1fr) 142px 142px 104px 150px 170px 84px}',
    '.top{grid-template-columns:26px 84px minmax(100px,1fr) 118px 128px 150px 116px 128px 140px;gap:10px 12px}')
# deliver colour: near = within grace
sub(''''<div class="pick">Deliver<b class="'+(d?(d>sla?"late":"good"):"")+'">''',
    ''''<div class="pick">Deliver<b class="'+(d?(slaOver(t,d)?"late":(d>sla?"near":"good")):"")+'">''')
sub('''(x===best?" (recommended)":(x<inp("earliest")?" (rush)":(dd>sla?" (late)":"")))''',
    '''(x===best?" (recommended)":(x<inp("earliest")?" (rush)":(slaOver(t,dd)?" (late)":(dd>sla?" (within 2 days of SLA)":""))))''')
sub('c.classList.add(arrive(c.dataset.day,o)>slaT(o)||!pickable(c.dataset.day,o)?"late":"good");',
    'c.classList.add(slaOver(o,arrive(c.dataset.day,o))||!pickable(c.dataset.day,o)?"late":"good");')
# hero and KPI count a truck as late only beyond the grace
sub('var d=deliv(t);if(!d)un++;else{if(d>sla)late++;else ok++;',
    'var d=deliv(t);if(!d)un++;else{if((d2(d)-d2(sla))/864e5>SLAGR)late++;else ok++;')
sub('tr.forEach(function(t){var m=metrics(t);pal+=m.pal;gr+=m.gross;var d=deliv(t);if(d&&d>slaT(t))late++;',
    'tr.forEach(function(t){var m=metrics(t);pal+=m.pal;gr+=m.gross;var d=deliv(t);if(d&&slaOver(t,d))late++;')
sub('"trucks delivering after their SLA"', '"trucks more than 2 days after their SLA"')

# ---------- Need check: accepted shorts pass; items carry a jump target ----------
sub('''function needCheck(){var bad=[],sum={},po=0,hl=[];''', '''function needCheck(){var bad=[],sum={},po=0,hl=[],shc=0,go=[];''')
sub('''if(!t){bad.push(l.id+" not loaded");return;}''', '''if(!t){bad.push(l.id+" not loaded");go.push(null);return;}''')
sub('''if(Math.ceil(l.packs/l.ppp-1e-9)!==l.pal)bad.push(l.id+" pallets "+l.pal+" vs "+Math.ceil(l.packs/l.ppp-1e-9)+" from packs");''',
    '''if(Math.ceil(l.packs/l.ppp-1e-9)!==l.pal){bad.push(l.id+" pallets "+l.pal+" vs "+Math.ceil(l.packs/l.ppp-1e-9)+" from packs");go.push("ln:"+l.id);}''')
sub('''var s=lineSt(l);if(s==="none")bad.push(l.id+" has no stock or dated PO");else if(s==="po")po++;});''',
    '''var s=lineSt(l);if(s==="none"){if(shortOf(l))shc++;else{bad.push(l.id+" is short ("+poTag(l)+")");go.push("ln:"+l.id);}}else if(s==="po")po++;});''')
sub('''Object.keys(PLAN).forEach(function(k){if(Math.abs((sum[k]||0)-PLAN[k])>0.6)bad.push(k.replace("|"," ")+" loaded "+fmt(sum[k]||0)+" vs plan "+fmt(PLAN[k]));});
  Object.keys(sum).forEach(function(k){if(PLAN[k]===undefined)bad.push(k.replace("|"," ")+" is not in the plan");});''',
    '''Object.keys(PLAN).forEach(function(k){if(Math.abs((sum[k]||0)-PLAN[k])>0.6){bad.push(k.replace("|"," ")+" loaded "+fmt(sum[k]||0)+" vs plan "+fmt(PLAN[k]));go.push(null);}});
  Object.keys(sum).forEach(function(k){if(PLAN[k]===undefined){bad.push(k.replace("|"," ")+" is not in the plan");go.push(null);}});''')
sub('''return{ok:!bad.length,detail:bad.length?bad.join("; "):''', '''return{ok:!bad.length,items:bad.map(function(b,i){return {t:b,go:go[i]||null};}),detail:bad.length?bad.join("; "):''')
sub('''+(hl.length?hl.join(", ")+" held; ":"")+"the rest available now.''', '''+(hl.length?hl.join(", ")+" held; ":"")+(shc?shc+" short by your call; ":"")+"the rest available now.''')

# ---------- Confirm before posting: plain wording, jump targets ----------
sub('''var nc=needCheck();h+='<div class="rl"><div class="rq"><span class="chip '+(nc.ok?'ok':'bad')+'">'+(nc.ok?'Confirmed':'Denied')+'</span> <b>Need check</b> '+esc(nc.detail)+'</div><div class="rc"></div></div>';''',
    '''var nc=needCheck();h+='<div class="rl" data-rl="need"><div class="rq"><span class="chip '+(nc.ok?'ok':'bad')+'">'+(nc.ok?'Confirmed':'Denied')+'</span> <b>Need check</b> '+(nc.ok?esc(nc.detail):nc.items.map(function(x){return x.go?'<a class="golink" data-go="'+esc(x.go)+'">'+esc(x.t)+'</a>':esc(x.t);}).join("; "))+'</div><div class="rc"></div></div>';''')
sub('''RL.forEach(function(r){var ok=answered(r),ctl="",qx=esc(r.q);''',
    '''RL.forEach(function(r){var ok=answered(r),ctl="",qx=esc(r.q);
    if(r.k==="dock"){var og=Object.keys(ORG).filter(function(o){return !ORG[o].vendor&&LINES.some(function(l){return l.origin===o;});});qx="How many trucks a day can each dock take? No pickup limit is on file for "+esc(og.join(" or "))+", so the plan uses "+inp("stack")+" pickups a day from each. "+esc(COMAN.name)+" takes "+inp("cap")+" deliveries a day. Change a number if a warehouse tells you different, then confirm.";}''')
sub('''ctl='<span class="inl">Per origin <input type="number" min="1" max="12" id="stkin" value="'+inp("stack")+'" aria-label="Pickups per origin per day"> Into '+COMAN.short+' <input''',
    '''ctl='<span class="inl">Pickups a day per origin <input type="number" min="1" max="12" id="stkin" value="'+inp("stack")+'" aria-label="Pickups per origin per day"> Deliveries a day into '+COMAN.short+' <input''')
sub('''    else ctl=r.o.map(function(o){var on=S.rulings[r.id]===o[0];return bt((on?"Chosen: ":"")+o[1]+(r.id==="r5"?ownTxt(o[0]):""),''',
    '''    else ctl=r.o.map(function(o){var on=S.rulings[r.id]===o[0],lb=r.id==="tomode"?(o[0]==="run"?"Two TOs, one per run (default)":"One TO, each line tagged with its run"):o[1];return bt((on?"Chosen: ":"")+lb+(r.id==="r5"?ownTxt(o[0]):""),''')
sub('''qx=mx.length?esc(mx.map(function(t){return t.id+" carries "+runsOf(t).map(function(x){return x.id;}).join(" + ");}).join("; "))+". Post each as one TO with every line tagged spec | run (as TO5160), or one TO per run?":"No truck carries two runs now. Pick the default for if one does.";}''',
    '''qx=mx.length?mx.map(function(t){return '<a class="golink" data-go="card:'+esc(t.id)+'">'+esc(t.id)+'</a> carries two production runs ('+esc(runsOf(t).map(function(x){return x.id;}).join(" and "))+')';}).join("; ")+". How should "+(mx.length>1?"they":"it")+" post?":"No truck carries two runs right now. If one does, how should it post?";}''')
sub('''if(r.id==="r5"){var rt=runTOs(),have=OWNERS.asof!==null;qx+=' This plan posts '+rt+' TO'+(rt===1?'':'s')+'. '+(have?'Open TOs per person ('+esc(OWNERS.asof)+'): '+r.o.map(function(o){var v=OWNERS.open[o[0]];return esc(o[0])+' '+(v==null?'0':v)+' now, '+((v||0)+rt)+' with this plan';}).join('; ')+'.':'Open-TO counts per person load from the Production Readiness Dashboard on its next refresh.');}''',
    '''if(r.id==="r5"){var rt=runTOs();qx='Whose name goes on the TO header? This plan adds '+rt+' TO'+(rt===1?'':'s')+(OWNERS.asof!==null?' (open TOs per person from '+esc(OWNERS.asof)+').':'.');}''')
sub('''function ownTxt(nm){var v=OWNERS.open[nm];return v==null?"":" · "+v+" open";}''',
    '''function ownTxt(nm){var v=OWNERS.open[nm];if(v==null)return "";var rt=runTOs();return " · "+v+" open, "+(v+rt)+" after";}''')
sub('''h+='<div class="rl"><div class="rq"><span class="chip '+(ok?'ok':'warn')+'">'+(ok?'Answered':'Needs you')+'</span> '+qx+'</div><div class="rc">'+ctl+'</div></div>';});''',
    '''h+='<div class="rl" data-rl="'+esc(r.id)+'"><div class="rq"><span class="chip '+(ok?'ok':'warn')+'">'+(ok?'Answered':'Needs you')+'</span> '+qx+'</div><div class="rc">'+ctl+'</div></div>';});''')

# ---------- truck checks carry an anchor ----------
sub('''ck.map(function(x){return '<li><span class="'+(x.st==="ok"?"p":x.st==="warn"?"w":"f")+'">''',
    '''ck.map(function(x){return '<li data-ck="'+esc(x.id)+'"><span class="'+(x.st==="ok"?"p":x.st==="warn"?"w":"f")+'">''')

# ---------- approve card: each blocker jumps to its slot ----------
sub('''  tr.forEach(function(t){if(!S.placed[t.id]){rows.push({w:t.id,why:"No pickup day yet.",fx:[{l:"Place on best day",f:function(){suggest(t.id);}}]});return;}
    checks(t).forEach(function(c){if(c.st!=="ok")rows.push({w:t.id,why:c.label+": "+c.detail,fx:c.fixes});});});
  var nc=needCheck();if(!nc.ok)rows.push({w:"Need check",why:nc.detail,fx:[]});
  if(tr.length&&tr.every(function(t){return S.placed[t.id];}))RL.forEach(function(r){if(!answered(r))rows.push({w:"Ruling",why:r.q,fx:[]});});''',
    '''  tr.forEach(function(t){if(!S.placed[t.id]){rows.push({w:t.id,why:"No pickup day yet.",fx:[{l:"Place on best day",f:function(){suggest(t.id);}}],go:"card:"+t.id});return;}
    checks(t).forEach(function(c){if(c.st!=="ok")rows.push({w:t.id,why:c.label+": "+c.detail,fx:c.fixes,go:"ck:"+c.id});});});
  var nc=needCheck();if(!nc.ok)rows.push({w:"Need check",why:nc.detail,fx:[],go:"rl:need"});
  if(tr.length&&tr.every(function(t){return S.placed[t.id];}))RL.forEach(function(r){if(!answered(r))rows.push({w:"Ruling",why:rulShort(r),fx:[],go:"rl:"+r.id});});''')
sub('''rows.map(function(x){return '<li><span class="'+(x.w==="Ruling"?"w":"f")+'">''',
    '''rows.map(function(x){return '<li'+(x.go?' data-go="'+esc(x.go)+'" title="Go to it"':'')+'><span class="'+(x.w==="Ruling"?"w":"f")+'">''')
sub('function blkHtml(tr,appr){', '''function rulShort(r){if(r.k==="dock")return "Confirm the daily dock limits.";if(r.k==="sla")return "Confirm the deliver-by dates.";if(r.k==="tr")return "Confirm transit days.";if(r.id==="tomode")return "Pick how a truck carrying two runs posts.";if(r.id==="r5")return "Pick whose name goes on the TO header.";return r.q;}
function blkHtml(tr,appr){''')
# jump helper + click handler
sub('''/* ---------- events ---------- */''', '''/* ---------- jump to the slot to confirm (Derek 12/18) ---------- */
function goTo(g){var k=g.slice(0,g.indexOf(":")),v=g.slice(g.indexOf(":")+1),sel=null;
  if(k==="ck"||k==="card"){var tid=k==="ck"?v.split(":")[0]:v;open[tid]=true;render();sel=k==="ck"?'[data-ck="'+v+'"]':'[data-card="'+tid+'"]';}
  else if(k==="ln"){var tk=S.assign[v];if(tk){open[tk]=true;render();}sel='[data-ln="'+v+'"]';}
  else if(k==="rl"){sel='[data-rl="'+v+'"]';if(!document.querySelector(sel))sel="#rul";}
  var el=sel&&document.querySelector(sel);if(!el)return;el.scrollIntoView({behavior:"smooth",block:"center"});el.classList.remove("flash");void el.offsetWidth;el.classList.add("flash");}
/* ---------- events ---------- */''')
sub('''  var mo=e.target.closest("[data-mover]");if(mo){mover=mo.dataset.mover||null;render();return;}''',
    '''  var mo=e.target.closest("[data-mover]");if(mo){mover=mo.dataset.mover||null;render();return;}
  var gg=e.target.closest("[data-go]");if(gg&&!e.target.closest("button,select,input")){e.preventDefault();goTo(gg.dataset.go);return;}''')

# ---------- Epogee ITOs post through the skill ----------
sub('''function runTOs(){var c=0;trucks().forEach(function(t){if(!t.vendor&&!held(t))c+=legs(t).length;});return c;}''',
    '''function runTOs(){var c=0;trucks().forEach(function(t){if(!t.vendor&&!held(t))c+=legs(t).length;});return c;}
function runITOs(){var c=0;trucks().forEach(function(t){if(t.vendor&&!held(t))c+=legs(t).length;});return c;}''')
sub("(t.vendor?' · Epogee TO':'')", "(t.vendor?' · <b>Epogee ITO</b>':'')")
sub('''(POF&&!t.vendor&&!held(t)?''', '''(POF&&!held(t)?''')
sub('''(g.vendor?'<div class="sub">'+esc(g.vendor)+'. Nothing posts from this board.</div>':held(t)?''',
    '''(g.vendor?'<div class="sub">Epogee ITO (Epogee to David Protein). On approval Claude builds it with the epogee-ito skill: Make Copy of the last Epogee ITO to '+esc(COMAN.short)+', then patches the external ID and memo below.</div><div class="postf"><label>External ID<input data-post="'+g.k+'|ext" value="'+esc(g.ext)+'"></label><label>ITO memo<input data-post="'+g.k+'|memo" value="'+esc(g.memo)+'"></label></div>':held(t)?''')
sub('''if(ORG[o].vendor){pickLane(o+" pickups",ORG[o].vendor,o,null,null);return;}''',
    '''if(ORG[o].vendor){pickLane(o+" pickups","Epogee ITO",o,null,null);return;}''')
sub('''return "<tr><td class='mono'>"+esc(g.ext)+"</td>''', '''return "<tr><td class='mono'>"+esc(g.ext)+(g.ito?"<span class='ito'>Epogee ITO</span>":"")+"</td>''')
sub('''esc(g.vendor?"Epogee creates this TO":g.memo)''', '''esc(g.memo)''')
sub('''var nPost=legAll.filter(function(g){return !g.vendor;}).length;''',
    '''var nPost=legAll.filter(function(g){return !g.vendor;}).length,nIto=legAll.filter(function(g){return g.vendor;}).length,postTxt=nPost+" TO"+(nPost===1?"":"s")+(nIto?" and "+nIto+" Epogee ITO"+(nIto===1?"":"s"):"");''')
sub('''"Approved "+S.approval.at.slice(0,16).replace("T"," ")+" UTC. Claude posts the "+nPost+" TOs. Any change to the plan cancels the approval."''',
    '''"Approved "+S.approval.at.slice(0,16).replace("T"," ")+" UTC. Claude posts the "+postTxt+". Any change to the plan cancels the approval."''')
sub('''"Everything is clear. Approve sends your go to Claude, which posts the "+nPost+" TOs in NetSuite right away and moves to the UNIS DN step."''',
    '''"Everything is clear. Approve sends your go to Claude, which posts the "+postTxt+" in NetSuite right away and moves to the UNIS DN step."''')
sub('''function goText(){var L=[];trucks().forEach(function(t){if(held(t))return;legs(t).forEach(function(g){if(!g.vendor)L.push(g.ext+" "+g.o+" to "+COMAN.short+", pickup "+(g.pk||"?")+", drop "+(g.dr||"?")+", "+g.lines.length+" lines, related "+g.rel);});});
  var emp=S.rulings.r5||"Samantha White";return ("GO: approved "+TITLE+" plan "+S.approval.hash+" at "+S.approval.at+". Post these "+L.length+" TOs in NetSuite now (employee "+emp+" "+(EMP[emp]||"")+"), then run the next phases. "+L.join("; ")).slice(0,3900);}''',
    '''function goText(){var L=[],I=[],SH=[];trucks().forEach(function(t){if(held(t))return;legs(t).forEach(function(g){var x=g.ext+" "+g.o+" to "+COMAN.short+", pickup "+(g.pk||"?")+", drop "+(g.dr||"?")+", "+g.lines.length+" lines, related "+g.rel;if(g.vendor){var q=0;g.lines.forEach(function(l){q+=l.packs;});I.push(g.ext+" Murphy to "+COMAN.short+", "+q+" totes, pickup "+(g.pk||"?")+", drop "+(g.dr||"?")+", memo "+g.memo);}else L.push(x);});
    truckLines(t).forEach(function(l){if(shortOf(l)&&lineSt(l)==="none")SH.push(l.id+" on "+t.id+(shortOf(l)==="off"?" left off the TO":" stays on the TO")+(l.allpo&&l.allpo.length?" (relies on "+l.allpo.join(" + ")+")":""));});});
  var emp=S.rulings.r5||"Samantha White";return ("GO: approved "+TITLE+" plan "+S.approval.hash+" at "+S.approval.at+". Post these "+L.length+" TOs in NetSuite now (employee "+emp+" "+(EMP[emp]||"")+"), skipping any whose external ID already exists in NetSuite, then run the next phases. "+L.join("; ")+(I.length?". Then build these "+I.length+" Epogee ITOs with the epogee-ito skill: "+I.join("; "):"")+(SH.length?". Ships short by Derek's call (add to the short watch): "+SH.join("; "):"")).slice(0,3900);}''')
s = s.replace("<!-- ENG1218 -->", "")
open(out, "w", encoding="utf8").write(s)
print("ok", len(s))
