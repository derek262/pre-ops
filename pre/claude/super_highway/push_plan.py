#!/usr/bin/env python3
"""Build NetSuite IF / IR transform payloads for approved Super Highway pushes, per Sam's if-ir-reports skill
(references/netsuite.md, verified 12/15). Nothing here posts: the push run sends each payload with ns_transformRecord,
ONE call at a time, after the checks below, and reads every record back.

Usage: python3 push_plan.py approval.json to_lines.json existing.json [lots.json] > payloads.json
  existing.json : REQUIRED duplicate guard, pulled live right before the run (netsuite.md):
                  SELECT t.id, t.tranid, BUILTIN.DF(t.status) AS status FROM transaction t WHERE t.tranid = '<TO>' AND t.type = 'TrnfrOrd'
                  UNION the IF/IR already on the TO:
                  SELECT DISTINCT l.previousdoc AS tid, l.nextdoc, BUILTIN.DF(l.nextdoc) AS nextname FROM nexttransactionlinelink l WHERE l.previousdoc = <TO id>
                  -> {"status": "...", "docs": ["Item Fulfillment #IF7153", ...]}
  approval.json : the board's db doc pushes/<TO> (db_get), status "approved": {to, kinds, lines[{item, lot, post, ifQty, irQty}],
                  ifDate, irDate, memoIF, memoIR, holds}
  to_lines.json : SuiteQL TO lines (netsuite.md "TO lines" query): tranid, tid, lineid, itemname, quantity, quantityshiprecv, loc
  lots.json     : SuiteQL lots on hand at the From location (netsuite.md "Lots on hand"): lotid, inventorynumber, item, quantityavailable

Rules (do not break):
- Holds on the approval, a line with post=false, a BAD document, a lot on hold, or IF qty > TO line qty -> no payload for that line
  (TO raise needs the Issuer's OK first). Lines not posted are sent with itemReceive false so they stay open.
- IF orderLine = 2nd lineid of each TO triplet (2, 5, 8 ...); IR orderLine = 3rd (3, 6, 9 ...). Never params replace.
- IF: tranDate = ifDate (shipper's outbound date), line qty = inventoryDetail qty = sum of lot assignments (issueInventoryNumber id).
- IR: tranDate = irDate (receiver's received date), qty = IF qty, NO inventoryDetail (the transform prefills the IF lots).
- Before each call: no IF/IR already on the TO for that step (duplicate guard), lot quantityavailable covers the qty.
"""
import json, re, sys
from collections import OrderedDict


def norm(s):
    return re.sub(r'\s*\(parent\)\s*$', '', str(s or ''), flags=re.I).strip().lower()


def main():
    ap = json.load(open(sys.argv[1]))
    rows = json.load(open(sys.argv[2]))['data']
    if len(sys.argv) < 4:
        sys.exit('duplicate guard missing: pass existing.json (live TO status + IF/IR already on the TO)')
    ex = json.load(open(sys.argv[3]))
    lots = json.load(open(sys.argv[4]))['data'] if len(sys.argv) > 4 else []
    have_if = [d for d in ex.get('docs', []) if re.search(r'\bIF\d+|Item Fulfillment', d)]
    have_ir = [d for d in ex.get('docs', []) if re.search(r'\bIR\d+|Item Receipt', d)]
    if re.search(r'Received|Closed|Rejected', ex.get('status') or '', re.I):
        sys.exit(f"{ap['to']} is {ex['status']} in NetSuite: nothing to post")
    out = {'to': ap['to'], 'skipped': [], 'IF': None, 'IR': None}
    if ap.get('status') != 'approved':
        sys.exit('not approved')
    if ap.get('holds'):
        out['skipped'].append({'why': 'holds on the approval', 'holds': ap['holds']})
        print(json.dumps(out, indent=1)); return
    trip = OrderedDict()                     # item -> [lineids] in triplet order
    for r in sorted(rows, key=lambda r: int(r['lineid'])):
        if r['tranid'] != ap['to']:
            continue
        trip.setdefault(norm(r['itemname']), []).append(r)
    by_item = {norm(l['item']): l for l in ap['lines']}
    if_items, ir_items = [], []
    for name, tr in trip.items():
        ids = [int(r['lineid']) for r in tr]
        if len(ids) < 3:
            out['skipped'].append({'item': name, 'why': 'TO line triplet not found'}); continue
        if_line, ir_line = ids[1], ids[2]
        done_if = float(tr[1].get('quantityshiprecv') or 0)    # middle negative row = fulfilled
        done_ir = float(tr[2].get('quantityshiprecv') or 0)    # positive row = received
        to_qty = abs(float(tr[2]['quantity']))
        l = by_item.get(name)
        if not l or not l.get('post'):
            if_items.append({'orderLine': if_line, 'itemReceive': False}); ir_items.append({'orderLine': ir_line, 'itemReceive': False})
            out['skipped'].append({'item': name, 'why': 'not approved to post (left open on the TO)'}); continue
        q = float(str(l['ifQty']).replace(',', '')) if l.get('ifQty') not in (None, '') else None
        if q is None or q > to_qty + 1e-6:
            if_items.append({'orderLine': if_line, 'itemReceive': False}); ir_items.append({'orderLine': ir_line, 'itemReceive': False})
            out['skipped'].append({'item': name, 'why': 'no IF qty' if q is None else f'IF {q} > TO line {to_qty}: raise the TO line first (Issuer OK)'}); continue
        lot_names = [x.strip() for x in str(l.get('lot') or '').split(',') if x.strip()]
        cand = [x for x in lots if norm(x.get('item')) == name and (x['inventorynumber'] in lot_names or not lot_names)]
        if len(cand) != 1 or float(cand[0].get('quantityavailable') or 0) < q:
            out['skipped'].append({'item': name, 'why': f'lot {lot_names or "?"} not uniquely available for {q} at the From location', 'found': cand})
            if_items.append({'orderLine': if_line, 'itemReceive': False}); ir_items.append({'orderLine': ir_line, 'itemReceive': False}); continue
        if done_if > 0:
            if_items.append({'orderLine': if_line, 'itemReceive': False})
            out['skipped'].append({'item': name, 'why': f'already fulfilled in NetSuite ({done_if}): no second IF'})
        else:
            if_items.append({'orderLine': if_line, 'itemReceive': True, 'quantity': q,
                             'inventoryDetail': {'quantity': q, 'inventoryAssignment': {'items': [{'issueInventoryNumber': {'id': str(cand[0]['lotid'])}, 'quantity': q}]}}})
        irq = float(str(l.get('irQty') or q).replace(',', ''))
        if done_ir > 0:
            ir_items.append({'orderLine': ir_line, 'itemReceive': False})
            out['skipped'].append({'item': name, 'why': f'already received in NetSuite ({done_ir}): no second IR'})
        else:
            ir_items.append({'orderLine': ir_line, 'itemReceive': True, 'quantity': irq})
    if 'UPDATE' in ap['kinds']:
        sys.exit('UPDATE approvals are not posted: posted IF/IRs are never edited or re-posted; differences go to an IA at the receiver')
    if 'IF' in ap['kinds'] and have_if:
        out['skipped'].append({'why': 'IF already in NetSuite: ' + ', '.join(have_if)}); ap['kinds'] = [k for k in ap['kinds'] if k != 'IF']
    if 'IR' in ap['kinds'] and have_ir:
        out['skipped'].append({'why': 'IR already in NetSuite: ' + ', '.join(have_ir)}); ap['kinds'] = [k for k in ap['kinds'] if k != 'IR']
    if 'IR' in ap['kinds'] and not have_if and 'IF' not in ap['kinds']:
        out['skipped'].append({'why': 'IR needs an IF first'}); ap['kinds'] = [k for k in ap['kinds'] if k != 'IR']
    if 'IF' in ap['kinds'] and any(i.get('itemReceive') for i in if_items):
        out['IF'] = {'recordType': 'transferorder', 'toType': 'itemfulfillment', 'tranDate': ap['ifDate'], 'memo': ap.get('memoIF'), 'item': {'items': if_items}}
    if 'IR' in ap['kinds'] and any(i.get('itemReceive') for i in ir_items) and ap.get('irDate'):
        out['IR'] = {'recordType': 'transferorder', 'toType': 'itemreceipt', 'tranDate': ap['irDate'], 'memo': ap.get('memoIR'), 'item': {'items': ir_items}}
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
