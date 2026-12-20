#!/usr/bin/env python3
"""Build apps/shell/index.html: one page, one tab per app in apps/apps.json, each tab a live embed of that app's
artifact (the guarded publish target), loaded the first time its tab opens. No data lives in the shell.
  python3 tools/build_shell.py   then   python3 tools/publish_gate.py shell apps/shell"""
import html, json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = json.load(open(os.path.join(ROOT, 'apps/apps.json')))['apps']
ORDER = ['inventory-movement-v1', 'inventory-movement-v2', 'super-highway', 'unis-month-view', 'unis-this-week',
         'warehouse-forecast', 'closeout-tracker', 'work-board']
assert set(ORDER) == set(A), 'apps.json and the shell tab order disagree'
hid = lambda k: re.sub(r'[^a-z0-9-]', '', k.replace('inventory-movement', 'imd'))
tabs = ''.join(f'<button role="tab" id="t-{hid(k)}" aria-controls="p-{hid(k)}" data-k="{hid(k)}">{html.escape(A[k]["tab"])}</button>' for k in ORDER)
panels = ''.join(
    f'<section role="tabpanel" id="p-{hid(k)}" aria-labelledby="t-{hid(k)}" hidden data-slug="{A[k]["slug"]}">'
    f'<div class="emb" title="{html.escape(A[k]["tab"])}"><a href="{A[k]["url"]}">Open {html.escape(A[k]["tab"])}</a></div></section>' for k in ORDER)
page = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PRE Ops</title>
<meta name="claude:search" content="One page with a tab for each logistics dashboard: inventory movement, Super Highway paperwork, UNIS month and week views, warehouse forecast, TO close-out tracker and the work board. Each tab shows the live dashboard itself. Also called the ops shell or dashboard hub.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Libre+Caslon+Text&family=Inter:wght@400;600&display=swap">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#fff,#0d1416);--ink:light-dark(#14161a,#e8eef0);--teal:light-dark(#0b5d63,#5fb7bd);--rule:light-dark(#d9dcdf,#26343a)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 Inter,system-ui,sans-serif;overflow-x:clip}}
header{{padding:20px 16px 0;max-width:1440px;margin:auto}}
h1{{font:400 clamp(32px,4vw,44px)/1.05 "Libre Caslon Text",Georgia,serif;margin:0 0 4px}}
p.sub{{margin:0 0 14px;color:color-mix(in srgb,var(--ink) 70%,transparent);font-size:15px}}
nav{{display:flex;gap:4px;overflow-x:auto;border-bottom:1px solid var(--rule);scroll-snap-type:x mandatory}}
nav button{{flex:none;scroll-snap-align:start;font:600 15px Inter,sans-serif;color:inherit;background:none;border:0;border-bottom:3px solid transparent;padding:12px 14px;min-height:44px;cursor:pointer}}
nav button[aria-selected=true]{{border-bottom-color:var(--teal);color:var(--teal)}}
nav button:focus-visible{{outline:2px solid var(--teal);outline-offset:-2px}}
main{{max-width:1440px;margin:auto;padding:12px 16px 24px}}
.emb{{height:calc(100vh - 150px);min-height:520px}}
.emb a{{color:var(--teal)}}
</style></head><body>
<header><h1>PRE Ops</h1><p class="sub">Every logistics dashboard in one place. Each tab is the live dashboard, published from the pre-ops repo after its guard passed.</p>
<nav role="tablist" aria-label="Dashboards">{tabs}</nav></header>
<main>{panels}</main>
<script type="module">
{{
const tabs=[...document.querySelectorAll('[role=tab]')], done=new Set();
let embed=null;
try{{embed=await window.claude?.use?.("embed")}}catch(e){{embed=null}}
async function show(k){{
  if(!tabs.some(t=>t.dataset.k===k))k=tabs[0].dataset.k;
  for(const t of tabs){{const on=t.dataset.k===k;t.setAttribute('aria-selected',on);t.tabIndex=on?0:-1;document.getElementById('p-'+t.dataset.k).hidden=!on}}
  if(location.hash!=='#'+k)history.replaceState(null,'','#'+k);
  try{{localStorage.setItem('preops-tab',k)}}catch(e){{}}
  const p=document.getElementById('p-'+k);
  if(embed?.render&&!done.has(k)){{done.add(k);try{{await embed.render(p.querySelector('.emb'),{{server:"Artifacts",tool:"render_artifact",input:{{slug:p.dataset.slug}},theme:undefined}})}}catch(e){{}}}}
}}
for(const t of tabs){{t.addEventListener('click',()=>show(t.dataset.k));t.addEventListener('keydown',e=>{{const i=tabs.indexOf(t),n=e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0;if(n){{const x=tabs[(i+n+tabs.length)%tabs.length];x.focus();show(x.dataset.k)}}}})}}
addEventListener('hashchange',()=>show(location.hash.slice(1)));
let start=location.hash.slice(1);try{{start=start||localStorage.getItem('preops-tab')||''}}catch(e){{}}
show(start);
}}
</script></body></html>
'''
open(os.path.join(ROOT, 'apps/shell/index.html'), 'w').write(page)
print('apps/shell/index.html', len(page), 'bytes,', len(ORDER), 'tabs')
