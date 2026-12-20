// Browser smoke for PRE Ops (v2 design): every tab at 1440 and 400 px, no page errors, no NaN/undefined, no sideways scroll, timeline drawn.
const {chromium} = require('playwright'); const http = require('http'), fs = require('fs'), path = require('path');
const [out, dst] = process.argv.slice(2);
const T = {'.html':'text/html','.js':'text/javascript','.json':'application/json'};
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]); const p = path.join(out, u === '/' ? 'index.html' : u);
  fs.readFile(p, (e, b) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, {'content-type': T[path.extname(p)] || 'application/octet-stream'}); r.end(b); } }); });
srv.listen(0, async () => { const port = srv.address().port, b = await chromium.launch(), bad = [];
  for (const w of [1440, 400]) {
    const p = await b.newPage({viewport: {width: w, height: 1000}, deviceScaleFactor: w === 1440 ? 2 : 1});
    p.on('pageerror', e => bad.push(`${w} pageerror ${e.message}`)); p.on('console', m => { if (m.type() === 'error' && !/favicon|404|Failed to load resource/.test(m.text())) bad.push(`${w} console ${m.text().slice(0, 160)}`); });
    await p.goto(`http://localhost:${port}/`); await p.waitForSelector('.tab', {timeout: 30000}); await p.waitForTimeout(1500);
    if (w === 1440 && dst) await p.screenshot({path: dst + '/v2-summary.png', fullPage: true});
    const tabs = await p.$$eval('.tab', t => t.map(x => x.dataset.v));
    for (const t of tabs) { await p.click(`.tab[data-v="${t}"]`); await p.waitForTimeout(400);
      const r = await p.evaluate(() => ({sw: document.documentElement.scrollWidth - innerWidth, t: document.body.innerText}));
      if (r.sw > 1) bad.push(`${w} ${t} sideways ${r.sw}`); const m = r.t.match(/.{0,30}(undefined|NaN).{0,30}/); if (m) bad.push(`${w} ${t} shows ${m[0]}`); }
    if (w === 1440) { await p.click('.tab[data-v="summary"]'); await p.waitForTimeout(300); const n = await p.$$eval('svg.rtl g.click', g => g.length); if (!n) bad.push('Summary: production runs timeline drew no marks'); console.error('timeline marks', n, 'tabs', tabs.join(',')); }
    await p.close(); }
  console.log(JSON.stringify(bad)); await b.close(); srv.close(); });
