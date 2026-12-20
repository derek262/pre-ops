#!/usr/bin/env python3
"""Warehouses tab + Backend tab Editors only (Derek 12/8): Capacity table gone (caps live on Rules), and under the dock plan a
"Warehouse forecast" section: a warehouse picker (only UNIS today, more as forecasts are built) and, for the
picked warehouse, its month hero cards (last month actual, this month and next month forecast: pallets in,
pallets out, cost) followed by the rest of its month view (week schedule, predicted vs actual, storage).
UNIS = the UNIS month view artifact (HFo12daycBFzBVkbX6nDMN): its CSS, UNISFC data and renderer are copied in.

  python3 wh_forecast_patch.py <dashboard.html> <saved month view index.html> <out.html>

Run on EVERY dashboard refresh with a fresh save of the month view artifact (read_file paths ["index.html"]):
that is how Derek's edits and weekly updates to the month view reach the dashboard. Idempotent; works on a
dashboard that has none of this yet, the 12/8 seq 89 version (7-week table), or this version.
Section heading is "Logistics forecast" (Derek 12/9: not really a warehouse forecast, it is built from freight).
To add a warehouse later: add an entry to FCWH (key -> label + render function) inside the FORECAST block."""
import re, sys

src, umw_src, out = sys.argv[1:4]
s = open(src, encoding='utf8').read()
u = open(umw_src, encoding='utf8').read()

def rep(old, new, must=True):
    global s
    if old not in s:
        if must: sys.exit('NOT FOUND: ' + old[:90])
        return
    s = s.replace(old, new, 1)

# ---------- 1. CSS: month view CSS (from the artifact) + picker CSS, between markers ----------
st = u[u.find('<style>') + 7:u.find('</style>')]
ucss = st[st.find('/* UNIS month view'):].replace('\\n', '\n')
fcss = """
/* Warehouse forecast picker (Derek 12/8) */
.fcw-bar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:6px 0 2px}
.fcw-bar label{font-weight:600}
.fcw-bar select{font:inherit;padding:6px 10px;border:1px solid var(--rule);border-radius:8px;background:var(--bg);color:var(--ink);min-height:36px}
"""
css = '/* UMWCSS:start */\n' + ucss + fcss + '/* UMWCSS:end */\n'
if '/* UMWCSS:start */' in s:
    a = s.find('/* UMWCSS:start */'); b = s.find('/* UMWCSS:end */\n') + len('/* UMWCSS:end */\n')
    s = s[:a] + css + s[b:]
elif '/* UNIS month view' in s:  # seq 89 layout, no markers
    a = s.find('\n/* UNIS month view'); b = s.find('.fc-back{margin:4px 0 2px}\n') + len('.fc-back{margin:4px 0 2px}\n')
    s = s[:a] + '\n' + css + s[b:]
else:
    i = s.find('</style>', 1000)
    s = s[:i] + '\n' + css + s[i:]

# ---------- 2. UNISFC data + month view renderer (always re-copied) ----------
scripts = re.findall(r'<script>(.*?)</script>', u, re.S)
data = next(x for x in scripts if 'UNISFC:start' in x)
rend = next(x for x in scripts if 'window.unisMonthSection' in x)
blk = '<script>/* UMW:start (UNIS month view: UNISFC data + renderer, copied from artifact HFo12daycBFzBVkbX6nDMN) */\n' + data + '\n</script><script>' + rend + '\n/* UMW:end */</script>\n'
if '/* UMW:start' in s:
    a = s.find('<script>/* UMW:start'); b = s.find('/* UMW:end */</script>') + len('/* UMW:end */</script>\n')
    s = s[:a] + blk + s[b:]
else:
    i = s.find('<script>', s.find('</style>', 1000))
    s = s[:i] + blk + s[i:]

# ---------- 3. Warehouses tab ----------
a = s.find('function capacityHTML(M){'); b = s.find('function warehousesTab(M,keys){')
if a >= 0:
    s = s[:a] + s[b:]
FC = r"""/* FORECAST:start (Warehouses tab, Derek 12/8: pick a warehouse, see its month hero cards and month view) */
const FCWH={UNIS:{label:'UNIS Chicago',html:()=>typeof unisMonthSection==='function'?unisMonthSection().replace(/<h2 id="sec-unis-month">[^<]*<\/h2>/,''):''}};
function forecastHTML(M){
  if(S.mode!=='global')return '';  /* Derek 12/8 01:26: forecast shows in the global view only */
  const keys=Object.keys(FCWH).filter(k=>FCWH[k].html());
  if(!keys.length)return '';
  const k=keys.includes(S.fcWh)?S.fcWh:keys[0];
  return `<h2 id="sec-fc">Logistics forecast</h2><div class="fcw-bar"><label for="fcwh">Warehouse</label><select id="fcwh" data-act="fcwh" aria-label="Forecast warehouse">${keys.map(x=>`<option value="${x}" ${x===k?'selected':''}>${esc(FCWH[x].label)}</option>`).join('')}</select></div>`+FCWH[k].html();
}
/* FORECAST:end */
"""
if '/* FORECAST:start' in s:
    a = s.find('/* FORECAST:start'); b = s.find('/* FORECAST:end */') + len('/* FORECAST:end */\n')
    s = s[:a] + FC + s[b:]
else:
    i = s.find('function warehousesTab(M,keys){')
    s = s[:i] + FC + s[i:]
s = re.sub(r"return scopeBar\(M\)\+whSection\(M,R\)\+[^;\n]*;", "return scopeBar(M)+whSection(M,R)+forecastHTML(M);", s, count=1)

# seq 89 leftovers: Month view button in the dock grid, old click actions
rep("""${w.id==='UNIS'&&typeof unisMonthSection==='function'?` <button class="fc-umw" data-act="umw" data-v="open" title="Pallets, cost and forecast by month">Month view ›</button>`:''}""", "", must=False)
rep("\n  else if(a==='umw'){S.umw=v==='open';S.scrollTo=S.umw?'sec-unis-month':'sec-fc'}\n  else if(a==='fcm'){S.fcM=v}\n  else if(a==='fcsel'){S.fcSel=S.fcSel===v?null:v;if(S.fcSel)S.scrollTo='fcdetail'}", "", must=False)

# picker: a select, handled on change; clicks on it must not re-render
for inp in ('fcwh', 'capd'):  # selects/inputs: handled on change, a click must not re-render (it stole focus)
    if not re.search(r"const INPUTS=\[[^\]]*'" + inp + "'", s):
        s = re.sub(r"(const INPUTS=\[)", r"\1'" + inp + "',", s, count=1)
if "a==='fcwh'" not in s:
    rep("else if(a==='showwh'){S.ovr.show[v]=t.checked;save()}",
        "else if(a==='showwh'){S.ovr.show[v]=t.checked;save()}\n  else if(a==='fcwh'){S.fcWh=t.value;render();return}")

# ---------- 4. Rules: dock caps in / out live here ----------
if '<th>Cap in (loads a day)</th>' not in s:
    rep("<th>Warehouse</th><th>Shown</th><th>Total cap (optional, loads a day)</th>",
        "<th>Warehouse</th><th>Shown</th><th>Cap in (loads a day)</th><th>Cap out (loads a day)</th><th>Total cap (optional, loads a day)</th>")
    rep("""aria-label="Show ${esc(w.label)}"></td>
    <td><input type="number" min="0" class="set" placeholder="auto\"""",
        """aria-label="Show ${esc(w.label)}"></td>
    ${['in','out'].map(k=>{const dc=dirCap(w.id)||{};return `<td><input type="number" min="0" class="set" placeholder="not set" value="${dc[k]!=null?dc[k]:''}" data-act="capd" data-v="${w.id}|${k}" aria-label="${k==='in'?'Inbound':'Outbound'} cap ${esc(w.label)}" style="width:90px"></td>`}).join('')}
    <td><input type="number" min="0" class="set" placeholder="auto\"""")
    rep("<p class=\"sub\">Outside freight uses a dock but is not in Owlery. It is added to every weekday and to the average.</p>",
        "<p class=\"sub\">Cap in and Cap out are the dock limits the Warehouses tab reads: the dock plan flags a day over them. Blank = no cap. Outside freight uses a dock but is not in Owlery. It is added to every weekday and to the average.</p>")
else:
    s = s.replace(" and the forecast flags a week over them (cap × weekdays)", "")

# ---------- 5. Backend tab: Editors only, like Logistics (Derek 12/8 01:14) ----------
if "t[0]==='clean'&&!LG.can" not in s:
    rep("&&!(t[0]==='logistics'&&!LG.can))", "&&!(t[0]==='clean'&&!LG.can)&&!(t[0]==='logistics'&&!LG.can))")
    rep("if(S.tab==='logistics'&&LG.checked&&!LG.can)S.tab='summary';",
        "if(S.tab==='logistics'&&LG.checked&&!LG.can)S.tab='summary';if(S.tab==='clean'&&LG.checked&&!LG.can)S.tab='summary';")
    rep("else if(S.tab==='clean')h=cleanTab(M,C);", """else if(S.tab==='clean')h=LG.can?cleanTab(M,C):`<p class="sub">${LG.checked?'Backend is for Editors only.':'Checking access…'}</p>`;""")

open(out, 'w', encoding='utf8').write(s)
print('ok', len(s))
