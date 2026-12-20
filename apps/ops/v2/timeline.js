/* RTL:start Production runs timeline on the Summary page (Derek 12/20). Each run's trucks at their delivery date against drop-dead and build. Uses v2's own truck states (lstate/TS_DEF). */
function runTimeline(M,RS){
  const T=M.T,ks=RS.map(r=>r.k).filter(k=>buildOf(k));if(!ks.length)return '';
  const COL={delivered:'var(--good)',transit:'var(--sky)',planned:'var(--idle)',nb:'var(--watch)',late:'var(--bad)'};
  const lo=add(T,-14);let hi=add(T,21);for(const k of ks)if(buildOf(k)>hi)hi=buildOf(k);if(hi>add(T,60))hi=add(T,60);hi=add(hi,4);
  const W=1000,L0=250,R0=14,rh=40,top=26,H=top+ks.length*rh+6,span=Math.max(1,dn(hi)-dn(lo));
  const x=d=>L0+(W-L0-R0)*Math.min(1,Math.max(0,(dn(d)-dn(lo))/span));
  let g='';for(let d=lo;d<=hi;d=add(d,7)){g+=`<line x1="${x(d)}" x2="${x(d)}" y1="${top-6}" y2="${H}" class="rtl-g"/>`;if(Math.abs(dn(d)-dn(T))>2)g+=`<text x="${x(d)}" y="14" text-anchor="middle" class="rtl-a">${fmt(d)}</text>`}
  const tx=x(T);g+=`<line x1="${tx}" x2="${tx}" y1="${top-6}" y2="${H}" class="rtl-t"/><text x="${tx}" y="14" text-anchor="middle" class="rtl-a rtl-tt">Today</text>`;
  ks.forEach((k,i)=>{
    const y=top+i*rh+rh/2,dd=dropDead(k),b=buildOf(k),Ls=M.loads.filter(L=>L.run===k);
    const early=Ls.filter(L=>{const d=(L.dN&&L.dN.d)||L.landing;return d&&d<lo}).length,late=Ls.filter(L=>{const d=(L.dN&&L.dN.d)||L.landing;return dd&&d&&d>dd&&lstate(L,T)!=='delivered'}).length;
    g+=`<g class="click" data-act="run" data-v="${esc(k)}"><title>${esc(k)}: open the run</title><rect x="0" y="${y-rh/2+2}" width="${L0-8}" height="${rh-4}" fill="transparent"/><circle cx="6" cy="${y-6}" r="5" fill="${runCol(k)}"/><text x="16" y="${y-2}" class="rtl-r">${esc(k.length>26?k.slice(0,25)+'…':k)}</text><text x="16" y="${y+13}" class="rtl-a">${esc(String(CONAME[(RULES.runs[k]||{}).coman]||(RULES.runs[k]||{}).coman||'').replace(/ \(.*\)$/,''))} · ${Ls.length} trucks${early?' ('+early+' before '+fmt(lo)+')':''}${late?' · '+late+' late':''}</text></g><line x1="${L0}" x2="${W-R0}" y1="${y}" y2="${y}" class="rtl-g"/>`;
    if(dd)g+=`<line x1="${x(dd)}" x2="${x(dd)}" y1="${y-14}" y2="${y+14}" class="rtl-dd"><title>Drop-dead ${fmt(dd)}</title></line>`;
    if(b)g+=`<path d="M${x(b)} ${y-8}l8 8-8 8-8-8z" class="rtl-b"><title>${esc(k)} builds ${fmt(b)}</title></path>`;
    const seen={};
    for(const L of Ls){const d=(L.dN&&L.dN.d)||L.landing;if(!d||d<lo)continue;const s=lstate(L,T),px=x(d),c=Math.round(px/7),n=seen[c]=(seen[c]||0)+1,py=y+(n%2?-1:1)*Math.floor(n/2)*7,af=dd&&d>dd&&s!=='delivered';
      g+=`<g class="click" data-act="run" data-v="${esc(k)}"><title>${esc(String(L.id).replace(/^NB-/,''))} · ${esc(LST[s][0])}${(L.tos||[]).length?' · '+esc(L.tos.join(', ')):''}\n${esc((L.p0&&L.p0.loc)||'')} → ${esc((L.dN&&L.dN.loc)||'')} · delivers ${fmt(d)}${af?'\nLands after the drop-dead date':''}</title><circle cx="${px}" cy="${py}" r="11" fill="transparent"/><circle cx="${px}" cy="${py}" r="5.5" fill="${COL[s]}" class="${af?'rtl-late':'rtl-d'}"/></g>`}
  });
  return `<h2>Production runs timeline</h2><p class="sub">Every truck for each run at its delivery date, against the drop-dead date (dashed) and build date (◆). A red ring means the truck lands after drop-dead. Click a run to open it.</p>
  <div class="bar" style="gap:14px;flex-wrap:wrap;margin:6px 0">${TS_DEF.map(d=>`<span class="sub">${dot(d[2])}${d[1]}</span>`).join('')}<span class="sub">◆ build</span><span class="sub">┆ drop-dead</span></div>
  <div class="scroll"><svg class="rtl" viewBox="0 0 ${W} ${H}" style="min-width:760px;width:100%;height:auto;display:block" role="img" aria-label="Production runs timeline">${g}</svg></div>`;
}
/* RTL:end */
