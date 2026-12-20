import re,sys
exec(open('patch_aa.py').read().split('if __name__')[0])
s=open('asmb_old.html').read()
def sub(a,b,cnt=1):
    global s
    assert s.count(a)==cnt,(s.count(a),a[:90]); s=s.replace(a,b)
# CSS for extra origins
sub('.stophd.o-Murphy{border-left-color:#8e6b3a}\n</style>','.stophd.o-Murphy{border-left-color:#8e6b3a}\n.tk.o-Assemblers,.opill.o-Assemblers{background:#5856d6;color:#fff}.stophd.o-Assemblers{border-left-color:#5856d6}\n</style>')
# header tokens
a=s[s.index('<header'):s.index('</header>')]
eb=re.search(r'<div class="eyebrow">.*?</div>',a).group(0); sb=re.search(r'<div class="sub">.*?</div>',a).group(0)
sub(eb,'<div class="eyebrow" id="eyeb"></div>'); sub(sb,'<div class="sub" id="asof"></div>')
sub('<span>Freight transit to Assemblers, calendar days:</span><label>UNIS <select id="tr_UNIS"></select></label><label>Summit <select id="tr_Summit"></select></label><label>Murphy <select id="tr_Murphy"></select></label>','<span id="trlab"></span><span id="trctl" style="display:contents"></span>')
# data block -> placeholder
i=s.index('/* ---------- run config'); j=s.index('var DEFAULTS='); j=s.index('\n',j)+1
s=s[:i]+'/*@@DATA@@*/\n'+s[j:]
# PROD/pick window, co-man receiving calendar
sub('var PROD=RUNS.reduce(function(a,r){return r.prod>a?r.prod:a;},"");','var PROD=RUNS.reduce(function(a,r){var e=r.pickTo&&r.pickTo>r.prod?r.pickTo:r.prod;return e>a?e:a;},"");')
sub('function prodT(t){var s=null;runsOf(t).forEach(function(r){if(!s||r.prod<s)s=r.prod;});return s||PROD;}','function prodT(t){var s=null;runsOf(t).forEach(function(r){var e=r.pickTo||r.prod;if(!s||e<s)s=e;});return s||PROD;}')
sub('function arrive(d,t){var x=iso(new Date(d2(d).getTime()+trOf(t)*864e5));while(!isBiz(x))x=nxt(x);return x;}','function arrive(d,t){var x=iso(new Date(d2(d).getTime()+trOf(t)*864e5));while(!isBiz(x)||CM_CLOSED.indexOf(x)>-1)x=nxt(x);return x;}')
# generic dock maps
sub('function exOut(o,d){return o==="UNIS"?(UNIS_OUT[d]||0):o==="Summit"?(SUM_OUT[d]||0):0;}','function exOut(o,d){return (OUT[o]&&OUT[o][d])||0;}')
sub('u=loadCount("UNIS",s)+(UNIS_OUT[s]||0)','u=loadCount("UNIS",s)+exOut("UNIS",s)')
sub('''  pickLane("UNIS pickups","limit "+lim,"UNIS",UNIS_OUT,UNIS_OUT_DET);
  h+='<div class="ll"><b>UNIS receiving</b>POs and TOs in</div>';
  DAYS.forEach(function(s){var n=UNIS_IN_PO[s]||0;h+='<div class="cell"><span class="n">'+n+' in</span></div>';});
  if(LINES.some(function(l){return l.origin==="Summit";}))pickLane("Summit pickups","limit "+lim,"Summit",SUM_OUT,SUM_OUT_DET);
  if(LINES.some(function(l){return l.origin==="Murphy";}))pickLane("Murphy pickups","Epogee TO","Murphy",null,null);''',
'''  Object.keys(ORG).forEach(function(o){if(!LINES.some(function(l){return l.origin===o;}))return;
    if(ORG[o].vendor){pickLane(o+" pickups",ORG[o].vendor,o,null,null);return;}
    pickLane(esc(ORG[o].name)+" pickups","limit "+lim,o,OUT[o]||{},OUT_DET[o]||{});
    if(o==="UNIS"){h+='<div class="ll"><b>UNIS receiving</b>POs and TOs in</div>';DAYS.forEach(function(s){var n=UNIS_IN_PO[s]||0;h+='<div class="cell"><span class="n">'+n+' in</span>'+(UNIS_IN_DET[s]?'<div class="ex">'+esc(UNIS_IN_DET[s])+'</div>':'')+'</div>';});}});''')
sub('''h+='<div class="ll"><b>'+COMAN.name+' deliveries</b>cap '+cap+'</div>';
  DAYS.forEach(function(s){var ex=CM_IN[s]||0,c=arrCount(s)+ex,cls=(c>cap?" over":"");''','''h+='<div class="ll"><b>'+COMAN.name+' deliveries</b>cap '+cap+'</div>';
  DAYS.forEach(function(s){var ex=CM_IN[s]||0,c=arrCount(s)+ex,cls=CM_CLOSED.indexOf(s)>-1?" closed":(c>cap?" over":"");''')
# notice text, target labels
sub('" (ASMB wants 48 to 72 hours appointment notice; "','" ("+COMAN.notice+"; "')
sub('"Ingredients 2 weeks before production",after?"Arrives "+lab(dl)+", after "+tgr.id+"\'s 2-week mark "+lab(tg)','(tgr.tgtName||"Ingredients 2 weeks before production"),after?"Arrives "+lab(dl)+", after "+tgr.id+"\'s "+tgr.tgtLab+" "+lab(tg)')
sub(':"Arrives by "+tgr.id+"\'s 2-week mark "+lab(tg)+"."',':"Arrives by "+tgr.id+"\'s "+tgr.tgtLab+" "+lab(tg)+"."')
sub("' · 2-week mark '+lab(r.tgt)+': '","' · '+esc(r.tgtLab)+' '+lab(r.tgt)+': '")
# rulings from data
i=s.index('var RL=['); j=s.index('function answered(r){'); s=s[:i]+'var RL=RLDATA;\n'+s[j:]
# legs: rel, ext, memo via data functions + PO per truck
sub('rel=g.runs.map(function(r){return r.id;}).join("/");','rel=g.runs.map(function(r){return r.rel||r.id;}).filter(function(x,i,a){return a.indexOf(x)===i;}).join("/");')
sub('var dext=EXT_PRE+digits(pr.id)+"-"+t.id+(multi?"-"+o.toUpperCase():""),ext=P.ext||dext;','var po=poOf(t),dext=EXTF(pr,t,o,i,ss.length,po),ext=P.ext||dext;')
sub('var dmemo=rel+" | "+t.id+" | "+COMAN.short+" "+o+" to "+COMAN.short+(multi?" | stop "+(i+1)+" of "+ss.length:"");','var dmemo=MEMOF(rel,t,o,i,ss.length,po,g);')
sub('function destOk(dest,ls){','function poOf(t){return ((S.post[t.id+"|*"]||{}).po)||"";}\nfunction destOk(dest,ls){')
sub("""'<h3 style="margin-top:10px">Post (edit before approval)</h3><div class="grp">'+""","""'<h3 style="margin-top:10px">Post (edit before approval)</h3><div class="grp">'+(POF&&!t.vendor&&!held(t)?'<div class="fl" style="grid-template-columns:1fr"><div class="postf"><label>'+esc(POF.label)+'<input data-post="'+t.id+'|*|po" value="'+esc(poOf(t))+'" placeholder="'+esc(POF.pending)+'"></label></div></div>':'')+""")
# mixed pallets (positions count one per 3 mixed lines when mixed pallets are allowed)
sub('function metrics(t){var ls=truckLines(t),pal=0,net=0,gross=0;ls.forEach(function(l){pal+=l.pal;net+=l.net;gross+=lgross(l);});return{pal:pal,net:net,gross:gross,n:ls.length};}',
    'function mixOn(){return MIXRULE&&S.rulings.mix!=="no";}\nfunction metrics(t){var ls=truckLines(t),pal=0,net=0,gross=0,mx=0;ls.forEach(function(l){if(l.mix&&mixOn())mx++;else pal+=l.pal;net+=l.net;gross+=lgross(l);});pal+=Math.ceil(mx/MIXPER);return{pal:pal,net:net,gross:gross,n:ls.length};}')
# go text
sub('L.push(g.ext+" "+g.o+" to ASMB, pickup "','L.push(g.ext+" "+g.o+" to "+COMAN.short+", pickup "')
sub('"GO: approved ASMB 12/21 + 12/28 plan "','"GO: approved "+TITLE+" plan "')
# init header text and transit controls
sub('/* ---------- persistence ---------- */','''/* ---------- header and transit controls from config ---------- */
(function(){document.getElementById("eyeb").textContent=TITLE;document.getElementById("asof").textContent=ASOF_LINE;
  document.getElementById("trlab").textContent="Freight transit to "+COMAN.name+", calendar days:";
  var c=document.getElementById("trctl"),h="";Object.keys(ORG).forEach(function(o){if(LINES.some(function(l){return l.origin===o;}))h+='<label>'+esc(o)+' <select id="tr_'+o+'"></select></label>';});c.innerHTML=h;})();
/* ---------- persistence ---------- */''')
sub("'. Nothing posts from here; Claude sends the request in #material-movements.</div>'","'. Nothing posts from this board.</div>'")
# placement (Derek 12/16): recommended day = first open pickup day on or after the earliest pickup (and stock ready) that fits the dock limits; Place all goes nearest production run first, then stacks
a=s[s.index('function bestDay(t){'):s.index('function checks(t){')]
s=s.replace(a,'function fitsCap(t,d){var dl=arrive(d,t);if((d2(dl)-d2(d))/864e5>trOf(t)+4)return false;for(var i=0;i<stops(t).length;i++){var o=stops(t)[i];if(loadCount(o,d,t.id)+1+exOut(o,d)>inp("stack"))return false;}return arrCount(dl,t.id)+1+(CM_IN[dl]||0)<=inp("cap");}\nfunction bestDay(t){var rd=truckReady(t)||TODAY,lo=inp("earliest")>rd?inp("earliest"):rd;\n  for(var i=0;i<DAYS.length;i++){var d=DAYS[i];if(pickable(d,t)&&d>=lo&&fitsCap(t,d))return d;}\n  return null;}\n\n')
sub('function suggestAll(){S.placed={};trucks().slice().sort(function(a,b){return slaT(a)<slaT(b)?-1:slaT(a)>slaT(b)?1:0;})','function kitOrder(){var pf=function(t){var x=null;runsOf(t).forEach(function(r){if(!x||r.prod<x)x=r.prod;});return x||PROD;},left=trucks().slice(),out=[],have={};\n  while(left.length){var tier=left.filter(function(t){return pf(t)===left.reduce(function(m,x){var v=pf(x);return v<m?v:m;},"9");});var ms=tier.reduce(function(m,x){var v=slaT(x);return v<m?v:m;},"9");tier=tier.filter(function(t){return slaT(t)===ms;});\n    var best=null,bs=-1;tier.forEach(function(t){var n=0,seen={};truckLines(t).forEach(function(l){if(!have[l.spec+"|"+(runById(l.run).rel||l.run)]&&!seen[l.spec]){seen[l.spec]=1;n++;}});if(n>bs||(n===bs&&truckLines(t).length>truckLines(best).length)||(n===bs&&truckLines(t).length===truckLines(best).length&&t.id<best.id)){best=t;bs=n;}});\n    truckLines(best).forEach(function(l){have[l.spec+"|"+(runById(l.run).rel||l.run)]=1;});out.push(best);left.splice(left.indexOf(best),1);}\n  return out;}\nfunction suggestAll(){S.placed={};kitOrder()')
s=patch(s,None)
# multi-stop ext/memo convention from to-netsuite-uploader (MS-STOPn) is set by EXTF/MEMOF in the data block
open('engine_generic.html','w').write(s); print('ok',len(s))
