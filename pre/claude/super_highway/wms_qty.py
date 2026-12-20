#!/usr/bin/env python3
"""WMS export fallback for the Super Highway push values (Derek 12/9: when the WISE / e-Vista portal pull
is inconsistent, use the warehouse's own Excel export and say so on the platform).

Usage: wms_qty.py DIR ns_truth.json > wms_qty.json   (optional DIR/urls.json {file name: Drive or Gmail link})
  DIR holds unis_nightly_*.xlsx (UNIS All Nightly Reports, Drive) and summit_invhist_*.csv (Summit e-Vista
  Daily Inventory History, Gmail). Output {TO: {"out"|"in": {ns_item: {"qty", "unit", "lots", "src", "date"}}}}
  "out" = shipped from the WMS site (backs the IF), "in" = received at the WMS site (backs the IR).
  qty is in the NetSuite line unit when comparable: Pound <- weight in lb (UNIS shipping Weight, Summit net lb);
  Eaches/Case <- WMS units only when the WMS unit is EA/CS matching; otherwise qty None and "raw" kept for display.
"""
import sys, glob, os, re, json
import pandas as pd

STOP = set('the and of with for in a an n&a kosher bulk tote double concentrated flavor powder - dp'.split())
def toks(s):
    s = re.sub(r'^[A-Z]{2}\d{4}\s*-\s*', '', str(s or ''))           # drop DP code prefix "PT5457 - "
    return {w for w in re.findall(r'[a-z0-9]+', s.lower().replace('ace-k', 'acek').replace('ace k', 'acek')) if w not in STOP and len(w) > 1}
def code(s):
    m = re.match(r'\s*([A-Z]{2}\d{4})\b', str(s or '')); return m.group(1) if m else None

def match(name, cands):
    """best WMS item for an NS item name by token overlap (needs >= 1 distinctive shared token and best unique)."""
    nt = toks(name); best = []
    for c in cands:
        sc = len(nt & toks(c)) / max(1, len(nt))
        best.append((sc, c))
    best.sort(reverse=True)
    if not best or best[0][0] < 0.5: return None
    if len(best) > 1 and best[1][0] == best[0][0]: return None
    return best[0][1]

def tos_in(ref):
    out = set(re.findall(r'TO\s?(\d{4})', str(ref or '')))
    for m in re.finditer(r'TO(\d{4})((?:/\d{3,4})+)', str(ref or '')):      # TO2910/2912/2913
        for p in m.group(2).strip('/').split('/'):
            out.add(m.group(1)[:4-len(p)] + p)
    return {'TO' + x for x in out}

def num(x):
    try: return float(str(x).replace(',', ''))
    except: return None

def main(d, truth):
    T = json.load(open(truth)); raw = {}
    U = json.load(open(os.path.join(d, 'urls.json'))) if os.path.exists(os.path.join(d, 'urls.json')) else {}     # raw[TO][dir][wms item] = {wt, units, unit, lots, src, date}
    def add(to, dr, item, wt, units, unit, lot, src, date, url=None):
        r = raw.setdefault(to, {}).setdefault(dr, {}).setdefault(item, {'wt': 0.0, 'units': 0.0, 'unit': unit, 'lots': set(), 'src': src, 'date': date, 'url': url})
        r['wt'] += wt or 0; r['units'] += units or 0
        if lot and str(lot) != 'nan': r['lots'].update(x.strip() for x in str(lot).split(','))
        r['date'] = max(r['date'] or '', date or '')
    seen = set()
    for f in sorted(glob.glob(os.path.join(d, 'unis_nightly_*.xlsx'))):
        x = pd.ExcelFile(f)
        s = x.parse('Daily Shipping Report', dtype=str)
        for _, r in s.iterrows():
            key = ('S', r.get('OrderNo'), r.get('ItemID'), r.get('LotNo'), r.get('Shipped Qty'))
            if key in seen: continue
            seen.add(key)
            for to in tos_in(r.get('ReferenceNo')) | tos_in(r.get('PONo')):
                add(to, 'out', r.get('Description') or r.get('ItemID'), num(r.get('Weight')), num(r.get('Shipped Qty')), r.get('UOM'), r.get('LotNo'), 'UNIS WMS export', str(r.get('ShippedDate'))[:10], U.get(os.path.basename(f)))
        for sh in ('MTD Receiving Report', 'Daily Receiving Report'):
            s = x.parse(sh, dtype=str)
            for _, r in s.iterrows():
                key = ('R', r.get('ReceiptNo'), r.get('ItemID'), r.get('LotNo'), r.get('ReceivedQty'))
                if key in seen: continue
                seen.add(key)
                for to in tos_in(r.get('ReferenceNo')) | tos_in(r.get('PONo')):
                    add(to, 'in', r.get('Description') if isinstance(r.get('Description'), str) else r.get('ItemID'), None, num(r.get('ReceivedQty')), r.get('UOM'), r.get('LotNo'), 'UNIS WMS export', str(r.get('ReceivedDate'))[:10], U.get(os.path.basename(f)))
    for f in sorted(glob.glob(os.path.join(d, 'summit_invhist_*.csv')))[-1:]:
        c = pd.read_csv(f, dtype=str)
        c['item'] = c['DESCRIPTION/INVENTORY INFORMATION'].where(c['PRODUCT CODE'].notna()).ffill()
        c = c[c['TRANSACTION TYPE'].isin(['Shipped Order', 'Received', 'Open Receipt'])]
        for _, r in c.iterrows():
            u = re.match(r'(-?[\d.]+)([A-Z]+)', str(r['UNITS']).replace(',', ''))
            dt = str(r['TRANSACTION EFFECTIVE DATE']).strip(); dt = f'{dt[6:]}-{dt[:2]}-{dt[3:5]}' if re.match(r'\d\d\.\d\d\.\d{4}', dt) else dt
            for to in tos_in(r['REFERENCE 1']) | tos_in(r['REFERENCE 2']):
                add(to, 'out' if r['TRANSACTION TYPE'] == 'Shipped Order' else 'in', r['item'],
                    abs(num(r['WGT NET BY LBS']) or 0), abs(float(u.group(1))) if u else None, u.group(2) if u else None,
                    r.get('LEV2_CODE'), 'Summit WMS export', dt, U.get(os.path.basename(f)))
    out = {}
    for to, dirs in raw.items():
        t = T.get(to)
        if not t: continue
        for dr, items in dirs.items():
            for ns_item, it in t['items'].items():
                m = match(ns_item, items.keys())
                if not m: continue
                w = items[m]; uom = it.get('uom') or 'Pound'
                if uom == 'Pound' and w['wt']: q = round(w['wt'], 2)
                elif uom == 'Eaches' and (w['unit'] or '').upper() in ('EA',): q = w['units']
                else: q = None
                out.setdefault(to, {}).setdefault(dr, {})[ns_item] = {
                    'qty': q, 'raw': f"{w['units']:g} {w['unit']}" if w['units'] else None, 'wms_item': m,
                    'lots': sorted(x for x in w['lots'] if x and x != 'nan'), 'src': w['src'], 'date': w['date'], 'url': w.get('url')}
    json.dump(out, sys.stdout, indent=1)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
