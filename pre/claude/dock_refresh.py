#!/usr/bin/env python3
"""Refresh the DOCK block of the Inventory Movement Dashboard (Warehouses tab: every load at the dock).
Derek 12/8: the dock plan counts every load, not only production-run loads.

usage: python3 dock_refresh.py index.html to.json po.json ASOF(YYYY-MM-DD) out.html
  to.json = NetSuite result (tool-results file or plain JSON) of the OPEN TO query in
            claude/dashboard_daily_refresh.md step 3d (tranid, status, ship_d, drop_d, from_loc, to_loc, pal, memo)
  po.json = NetSuite result of the OPEN PO query in step 3d (tranid, status, vendor, loc, eta, nlines)
Rows: TO pending fulfillment -> outbound at its origin dock on the ship date; any open TO -> inbound at its
destination dock on the dropoff date; open PO line group -> inbound at its receiving dock on the ETA (one load
per PO per ETA). POs referenced by an open TO tranid or memo are skipped (the TO is the truck). The engine skips
TOs and POs that already have an Owlery load, and anything dated before the dashboard's as-of date.
"""
import json, re, sys, collections

WH = [('ASMB', r'^Assemblers'), ('UNIS', r'^UNIS'), ('SUMMIT', r'^Summit Cold'), ('BMC', r'^Bolke Miller'),
      ('ONT', r'^(Nellson ONT|Nellson - Ontario)'), ('TANDEM', r'^Tandem')]

def load(p):
    t = open(p).read()
    j = json.loads(t)
    if isinstance(j, list):
        j = json.loads(j[0]['text'])
    return j['data'] if isinstance(j, dict) and 'data' in j else j

def wh(n):
    n = (n or '').split(',')[0].strip()
    for i, r in WH:
        if re.search(r, n, re.I):
            return i
    return None

def iso(s):
    if not s:
        return None
    m, d, y = s.split('/')
    return f"{y}-{int(m):02d}-{int(d):02d}"

def main():
    html, tof, pof, asof, out = sys.argv[1:6]
    TO, PO = load(tof), load(pof)
    rows = []
    memo = ' | '.join((t.get('tranid') or '') + ' ' + (t.get('memo') or '') for t in TO)
    for t in TO:
        f, to = wh(t['from_loc']), wh(t['to_loc'])
        sd, dd = iso(t['ship_d']), iso(t['drop_d'])
        base = dict(id=t['tranid'], src='TO', st=t['status'], frm=t['from_loc'], to=t['to_loc'], pal=t.get('pal') or 0)
        if f and sd and t['status'] == 'B':
            rows.append(dict(base, wh=f, dir='out', d=sd))
        if to and dd:
            rows.append(dict(base, wh=to, dir='in', d=dd))
    past = collections.Counter()
    for p in PO:
        w = wh(p['loc'])
        if not w or re.search(r'\b' + re.escape(p['tranid']) + r'\b', memo):
            continue
        d = iso(p['eta'])
        if d < asof:
            past[w] += 1
            continue
        rows.append(dict(id=p['tranid'], src='PO', st=p['status'], frm=p['vendor'], to=p['loc'], pal=0, wh=w, dir='in', d=d, n=p.get('nlines')))
    seen, keep = set(), []
    for r in rows:
        k = (r['id'], r['wh'], r['dir'], r['d'])
        if r['d'] >= asof and k not in seen:
            seen.add(k)
            keep.append(r)
    dock = {'asof': asof, 'rows': keep, 'pastPO': dict(past)}
    s = open(html, encoding='utf8').read()
    a, b = s.index('/* DOCK:start'), s.index('/* DOCK:end */')
    head = s[a:s.index('*/', a) + 2]
    s = s[:a] + head + '\nconst DOCK = ' + json.dumps(dock, separators=(',', ':')) + ';\n' + s[b:]
    open(out, 'w', encoding='utf8').write(s)
    print(f"DOCK: {len(keep)} rows ({sum(r['src']=='TO' for r in keep)} TO, {sum(r['src']=='PO' for r in keep)} PO); past-ETA POs {dict(past)}")

if __name__ == '__main__':
    main()
