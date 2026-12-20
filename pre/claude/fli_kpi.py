#!/usr/bin/env python3
"""FLI weekly KPI post (Derek 12/7). Builds the #fli-team message for LAST week (Mon-Fri).

usage: python3 fli_kpi.py dashboard.html nslag.json MONDAY_YYYY-MM-DD > message.md
  dashboard.html = live Inventory Movement Dashboard (index.html)
  nslag.json     = the `data` array of the SuiteQL in claude/fli_weekly_kpi.md (rows flow, lag, n)
  MONDAY         = Monday of the week being reported (last week)
Prints the Slack message. Exit 2 if a section has no data (message still printed with NA).
"""
import json, sys, math, datetime as dt
from playwright.sync_api import sync_playwright

html, nsf, mon = sys.argv[1], sys.argv[2], sys.argv[3]
m0 = dt.date.fromisoformat(mon); fri = m0 + dt.timedelta(days=4)
lo, hi = m0.isoformat(), fri.isoformat()
md = lambda d: f"{d.month}/{d.day}"

# ---- NetSuite: everything posted last week, business-day lag (Chuck's formula) ----
rows = json.load(open(nsf))
N = sum(r['n'] for r in rows)
def q(p):
    h = sorted((r['lag'], r['n']) for r in rows); need = max(1, math.ceil(p * N)); c = 0
    for l, n in h:
        c += n
        if c >= need: return l
ot = sum(r['n'] for r in rows if r['lag'] <= 2)

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    pg.goto('file://' + __import__('os').path.abspath(html)); pg.wait_for_timeout(1200)
    D = pg.evaluate('''([lo,hi])=>{const M=S.M,LM=toLoadMap(M),out=[];
      for(const k of allRunKeys())for(const to of tosOf([k])){const s=toState(M,to,LM),dt=dlvDate(s)||null,b=BASE.to[to]||{},Dc=(EXT.docs||{})[to]||{};
        out.push({k,to,ship:s.d.ship||null,picked:!!s.picked,dlv:dt,sla:dropDead(k)?ddOf(k,s.d):null,plan:b.drop||b.ship||null,
          bol:Dc.bol?Dc.bol.s:0,pl:Dc.pl?Dc.pl.s:0,rec:Dc.rec?Dc.rec.s:0,ns:(NSD[to]||{}).s||null,ir:!!((NSD[to]||{}).ird)})}
      return out}''', [lo, hi])
    b.close()

inw = lambda d: d is not None and lo <= d <= hi
# Runs vs SLA: delivered last week, plus SLA date last week and still not delivered
sla_set = [x for x in D if x['sla'] and (inw(x['dlv']) or (inw(x['sla']) and not x['dlv']))]
sla_ok = [x for x in sla_set if x['dlv'] and x['dlv'] <= x['sla']]
sla_late = [x for x in sla_set if x not in sla_ok]
# Runs vs our plan: delivered last week, plus plan date last week and still not delivered
pl_set = [x for x in D if x['plan'] and (inw(x['dlv']) or (inw(x['plan']) and not x['dlv']))]
pl_ok = [x for x in pl_set if x['dlv'] and x['dlv'] <= x['plan']]
pl_late = [x for x in pl_set if x not in pl_ok]
# Docs: picked up last week -> BOL + packing list filed; delivered last week -> receipt filed
pk = [x for x in D if x['picked'] and inw(x['ship'])]
pk_ok = [x for x in pk if x['bol'] and x['pl']]
pk_shipper = [x for x in pk_ok if x['bol'] == 1 or x['pl'] == 1]
dv = [x for x in D if inw(x['dlv'])]
dv_ok = [x for x in dv if x['rec']]
no_ir = [x for x in dv if x['ns'] not in ('RC', 'CL', 'G', 'H') and not x['ir']]

pct = lambda a, b: f"**{round(100*a/b)}%**" if b else "NA"
def names(xs, n=3): return ", ".join(x['to'] for x in xs[:n]) + (f" +{len(xs)-n} more" if len(xs) > n else "")
def miss(xs, key):
    return "; ".join(f"{x['to']} ({x['k'].split(' ')[0]}) {('landed ' + md(dt.date.fromisoformat(x['dlv']))) if x['dlv'] else 'not delivered'} vs {md(dt.date.fromisoformat(x[key]))}" for x in xs[:3]) + (f" +{len(xs)-3} more" if len(xs) > 3 else "")

ns_so = (f"Median {q(.5)} days, P90 {q(.9)}." if N else "No raw material IFs or IRs posted.") + (f" Delivered with no IR yet: {names(no_ir)}." if no_ir else "")
sla_so = ("No misses." if not sla_late else "Missed: " + miss(sla_late, 'sla') + ".")
pl_so = ("All on plan." if not pl_late else "Late to plan: " + miss(pl_late, 'plan') + ".")
miss_docs = [x for x in pk if x not in pk_ok]
dc_so = (f"{len(pk_shipper)} of {len(pk_ok)} filed by the shipper, the rest from co-man receipt scans." if pk_ok else "") + (f" Missing: {names(miss_docs)}." if miss_docs else "") + (f" Receipts: {len(dv_ok)} of {len(dv)}." if dv else "")

msg = f"""**FLI KPIs · last week ({m0.strftime('%a')} {md(m0)} – {fri.strftime('%a')} {md(fri)})** · [Inventory Movement Dashboard](https://claude.ai/artifact/BTHXaTha2T4wqWrq4ZaaLB)

| KPI | Last week | So what |
|---|---|---|
| **NetSuite:** RM IF/IR posted within 2 business days | {pct(ot, N)} of {N} posted | {ns_so.strip()} |
| **Runs:** trucks delivered by the co-man SLA | {pct(len(sla_ok), len(sla_set))} ({len(sla_ok)} of {len(sla_set)}) | {sla_so} |
| **Runs:** trucks delivered by our own plan | {pct(len(pl_ok), len(pl_set))} ({len(pl_ok)} of {len(pl_set)}) | {pl_so} |
| **Docs:** BOL + packing list in the NS Super Highway | {pct(len(pk_ok), len(pk))} ({len(pk_ok)} of {len(pk)} picked up) | {dc_so.strip() or 'No trucks picked up.'} |"""
print(msg)
sys.exit(2 if not (N and sla_set and pk) else 0)
