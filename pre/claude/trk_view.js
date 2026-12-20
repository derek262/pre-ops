/* ===== TO close-out tracker (network-wide, global view only). Mirrors the TO Close-Out Tracker layout and logic; data = TRK block, refreshed daily from NetSuite by trk_refresh.py. ===== */
function trkHTML(){
  const B=TRK.B,D=TRK.D,r1=x=>x==null?'NA':(Math.round(x*10)/10);
  const IF=D.filter(r=>r[0]==='IF'),IR=D.filter(r=>r[0]==='IR');
  const pct=(v,q)=>{v=v.slice().sort((a,b)=>a-b);if(!v.length)return 0;const k=(v.length-1)*q,f=Math.floor(k),c=Math.min(f+1,v.length-1);return v[f]+(v[c]-v[f])*(k-f)};
  const st=L=>{const b=L.map(r=>r[4]),n=b.length;if(!n)return{n:0,w2:0,sd:0,p20:0,med:0,avg:0,p80:0,p90:0};return{n,w2:b.filter(v=>v<=2).length/n*100,sd:b.filter(v=>v===0).length/n*100,p20:pct(b,.2),med:pct(b,.5),avg:b.reduce((s,x)=>s+x,0)/n,p80:pct(b,.8),p90:pct(b,.9)}};
  const SA=st(D),SF=st(IF),SR=st(IR),w=x=>Math.round(x);
  const card=(t,v,s,c)=>`<div class="hl static"><div class="row"><span>${t}</span>${c?pill(c,c==='good'?'On target':c==='watch'?'Watch':'Off target'):''}</div><div class="val">${v}</div><div class="sup">${s}</div></div>`;
  const kp=`<div class="hls" style="grid-template-columns:repeat(4,minmax(0,1fr))">`+
    card('Posted within 2 business days',w(SA.w2)+'<small>%</small>',`Headline · IF ${w(SF.w2)}% · IR ${w(SR.w2)}% · target 80%`,SA.w2>=80?'good':'bad')+
    card('Posted same day',w(SA.sd)+'<small>%</small>',`Goal · IF ${w(SF.sd)}% · IR ${w(SR.sd)}%`,SA.sd>=80?'good':'bad')+
    card('Median lag',r1(SA.med)+'<small> d</small>',`IF ${r1(SF.med)} · IR ${r1(SR.med)} · avg ${r1(SA.avg)}`)+
    card('P90 lag',r1(SA.p90)+'<small> d</small>',`IF ${r1(SF.p90)} · IR ${r1(SR.p90)} · target 5 or less`,SA.p90<=5?'good':'bad')+`</div>`;
  const trow=(l,s)=>`<tr><td>${l}</td><td class="num">${s.n}</td><td class="num">${w(s.w2)}%</td><td class="num">${w(s.sd)}%</td><td class="num">${r1(s.p20)}</td><td class="num">${r1(s.med)}</td><td class="num">${r1(s.avg)}</td><td class="num">${r1(s.p80)}</td><td class="num">${r1(s.p90)}</td></tr>`;
  const tbl=`<div class="scroll"><table><thead><tr><th>Type</th><th class="num">Volume</th><th class="num">&le; 2 days</th><th class="num">Same day</th><th class="num">P20</th><th class="num">Median</th><th class="num">Avg</th><th class="num">P80</th><th class="num">P90</th></tr></thead><tbody>${trow('All',SA)}${trow('TO IF',SF)}${trow('TO IR',SR)}</tbody></table></div>`;
  const bars=(rows,max,warnFrom)=>rows.map(([t,n],i)=>`<div style="display:grid;grid-template-columns:76px 1fr 38px;gap:10px;align-items:center;margin:6px 0"><span class="sub" style="margin:0">${t}</span><div style="background:var(--tint);height:18px;border-radius:3px;overflow:hidden"><div style="height:100%;width:${max?(n/max*100).toFixed(1):0}%;background:${i>=warnFrom?'var(--watch)':'var(--sky)'}"></div></div><b style="text-align:right">${n}</b></div>`).join('');
  // weekly share within 2 business days, by week the record was posted
  const pdt=s=>{const m=s.split(' ')[0].split('/');return new Date(+m[2],+m[0]-1,+m[1])};
  const mon=d=>{const x=new Date(d);x.setDate(x.getDate()-((x.getDay()+6)%7));return x};
  const wk={};for(const r of D){const k=mon(pdt(r[3])).getTime();(wk[k]=wk[k]||[]).push(r)}
  const wks=Object.keys(wk).map(Number).sort((a,b)=>a-b);
  const asofD=TRK.asofISO?mon(new Date(TRK.asofISO+'T12:00:00')).getTime():mon(new Date()).getTime();
  const wrows=wks.map(k=>{const s=st(wk[k]),d=new Date(k);return `<div style="display:grid;grid-template-columns:100px 1fr 40px 64px;gap:10px;align-items:center;margin:6px 0"><span class="sub" style="margin:0">Wk of ${d.getMonth()+1}/${d.getDate()}${k>=asofD?' *':''}</span><div style="background:var(--tint);height:18px;border-radius:3px;overflow:hidden"><div style="height:100%;width:${s.w2.toFixed(1)}%;background:var(--watch)"></div></div><b style="text-align:right">${w(s.w2)}%</b><span class="sub" style="margin:0;text-align:right">${s.n} docs</span></div>`}).join('');
  const bk=[['0 days',r=>r===0],['1 day',r=>r===1],['2 days',r=>r===2],['3–5 days',r=>r>=3&&r<=5],['6–10 days',r=>r>=6&&r<=10],['11+ days',r=>r>=11]].map(([t,f])=>[t,D.filter(x=>f(x[4])).length]);
  const bl=[['Today',r=>r===0],['1–2 days',r=>r>=1&&r<=2],['3–5 days',r=>r>=3&&r<=5],['6–10 days',r=>r>=6&&r<=10],['11+ days',r=>r>=11]].map(([t,f])=>[t,B.filter(x=>f(x[2])).length]);
  const old=B.slice().sort((a,b)=>b[2]-a[2]).slice(0,4).map(x=>`<span style="border:1px solid var(--rule);border-radius:4px;padding:3px 9px;font-size:13px;background:var(--panel)">${esc(x[0])} <b style="color:var(--watch)">${x[2]} d</b></span>`).join(' ');
  const over5=B.filter(x=>x[2]>5).length,over2=B.filter(x=>x[2]>2).length;
  // batch entry: the day with the most documents created
  const cd={};for(const r of D){const k=r[3].split(' ')[0];cd[k]=(cd[k]||0)+1}
  const big=Object.keys(cd).sort((a,b)=>cd[b]-cd[a])[0],BL=D.filter(r=>r[3].split(' ')[0]===big),EX=D.filter(r=>r[3].split(' ')[0]!==big);
  const bg=big.split('/').slice(0,2).join('/'),bw2=BL.filter(r=>r[4]<=2).length,exw2=st(EX).w2;
  return `<h2>NetSuite execution, all transfer orders</h2><p class="sub">The TO Close-Out Tracker, built into this view and pulled live from NetSuite each morning with the tracker's exact logic. Network-wide: ${D.length} IFs and IRs on Owlery-delivered TOs, ${TRK.range}; RealCold, ColdTrack and RoadTex TOs excluded. Lag is business days (Mon to Fri, holidays not excluded) from the actual move date to the day the NetSuite record was created, the RM Posting Lag KPI formula. A weekend move posted Monday counts as 0. Headline is the share within 2 business days; same day is the goal. As of ${TRK.asof}.</p>`+
  `<p><b>${w(SA.w2)}% of TO fulfillments and receipts are posted within 2 business days; same day is ${w(SA.sd)}%.</b> Median lag is ${r1(SA.med)} business days and P90 is ${r1(SA.p90)}. Open receipts: ${B.length} delivered TOs have no IR yet.</p>`+kp+
  `<h3>Lag statistics by movement type, business days</h3>${tbl}`+
  `<h3>Share posted within 2 business days, by week posted</h3>${wrows}<p class="sub">* Current week, in progress. Records not yet posted are not counted, so recent weeks can look better than they finish.</p>`+
  `<div class="hls two"><div><h3>Business days from move to post, all ${D.length} documents</h3>${bars(bk,Math.max(...bk.map(x=>x[1])),3)}</div><div><h3>Delivered, not received: ${B.length} TOs by days waiting</h3>${bars(bl,Math.max(...bl.map(x=>x[1])),2)}<div style="margin-top:10px">${old}</div></div></div>`+
  `<div class="hls two"><div><h3>What is driving it</h3><ul><li>Batch entry. ${bg} alone had ${BL.length} documents posted, ${bw2} of them within 2 business days. Excluding that day, ${w(exw2)}% were within 2 days across ${EX.length} documents.</li><li>${over2} of ${B.length} delivered TOs have waited more than 2 days for a receipt, and ${over5} more than 5.</li><li>The oldest open TOs often look like records that need closing out rather than freight still moving.</li></ul></div><div><h3>Why it matters</h3><ul><li>NetSuite inventory trails what is physically on the dock, which affects planning and production readiness.</li><li>Open receipts keep stock showing as in transit after it has arrived.</li></ul></div></div>`+
  `<h3>Targets (proposed, not agreed)</h3><div class="hls">`+card('80% or more within 2 business days',w(SA.w2)+'<small>%</small>',`Same day stays the goal (now ${w(SA.sd)}%)`,SA.w2>=80?'good':'bad')+card('P90 of 5 business days or less',r1(SA.p90)+'<small> d</small>','IF and IR combined',SA.p90<=5?'good':'bad')+card('No delivered TO waiting more than 5 days',over5+'<small> waiting</small>',`${over2} of ${B.length} have waited more than 2 days`,over5===0?'good':'bad')+`</div>`;
}
