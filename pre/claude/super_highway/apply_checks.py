"""Merge the document check and the NetSuite line-by-line view into shw.json, after build.py.

Usage: python3 apply_checks.py shw.json doc_checks.json ns_truth.json [--asof YYYY-MM-DD] [--wms wms_qty.json]
  --wms: warehouse Excel exports (wms_qty.py: UNIS nightly xlsx, Summit inventory history csv). Fills `wms` on each
  line and backs the push value when the portal paperwork could not be read (Derek 12/9); a WMS quantity more than
  2% off NetSuite is flagged REVIEW with slot "WMS export".

Per docset (one TO) it adds `recon`:
  ns      {if: [IF ids], ir: [IR ids], closed: bool}
  lines   [{item, uom, to, if, ir, pl, bol, rc, push}]  NetSuite next to what each document says, per item
          (document values only where the check read the amount in a comparable unit; "n/c" = not comparable,
           "not read" = portal document, "" = no document)
  flags   [{v, slot, doc, why}]  every document check result for this TO
  need    {if: bool, ir: bool}  what a push would create
  done    true when IF and IR are posted and no document on the TO is flagged (the page hides these by default)
Every filed document also gets doc.check = {v, why} for its badge.
BAD_IS_MISSING: when True a BAD document no longer fills its slot. Off until Derek decides.
"""
import json, re, sys, collections

BAD_IS_MISSING = False
COL = {'Packing list': 'pl', 'BOL': 'bol', 'Receipt': 'rc'}


def fid(url):
    m = re.search(r'/d/([^/?]+)', url or '')
    return m.group(1) if m else None


def num(x):
    if x is None:
        return ''
    return ('{:,.2f}'.format(x)).rstrip('0').rstrip('.')


def nk(name):
    return re.sub(r'\s*\(parent\)\s*$', '', str(name or ''), flags=re.I).strip().lower()


def nv(v):
    m = re.match(r'^\s*([\d,]+(?:\.\d+)?)', v or '')
    return float(m.group(1).replace(',', '')) if m else None


TIE = 0.001   # "fully ties out": shipped = received within 0.1% (Sam's IF/IR skill: every difference is shown, IA at the receiver)
HIER = 0.02   # WMS vs paperwork tolerance before the paperwork wins (team 12/18)

import datetime as _dt


def _d(s):
    try:
        return _dt.date.fromisoformat(str(s)[:10])
    except Exception:
        return None


def next_bd(d):
    d = d + _dt.timedelta(days=1)
    while d.weekday() >= 5:
        d += _dt.timedelta(days=1)
    return d


def upload_plan(t, r, tr, lines, W, ns_if, ns_ir, rc_date=None, doc_lots=()):
    """What a push would post, per Sam's skill / the TO IF/IR SOP:
    - IF date = when it left the shipper (WMS ship date, else Owlery actual pickup); IR date = the receiver's received date
      (WMS receipt date, else the receiver's own receipt document). A POD / carrier delivered / Owlery Delivered is NOT a receipt.
    - IF at the shipped qty; IR at the IF qty; receiver difference = IA at the receiving location (out if short, in if over),
      IA dated the business day after the received date. Excess: Internal TO Notes. Shipped > TO line: raise the TO line first.
    - Post only lines that tie; <= 3% usually a unit-of-measure misalignment, > 3% a real short/over (discrepancy email draft).
    - Lot: FG / bulk = the lot on the shipper's report (IF), IR uses the IF lots; raw materials = the spec ID."""
    ow = (r or {}).get('owl') or {}
    rc = next((s for s in t['slots'] if s['slot'] == 'Receipt'), {})
    rdoc = (rc.get('doc') or {})
    wout = [w for w in (W.get('out') or {}).values() if w.get('date')]
    win = [w for w in (W.get('in') or {}).values() if w.get('date')]
    if wout:
        ifd, ifs = max(w['date'] for w in wout)[:10], wout[0]['src']
    elif ow.get('actPU'):
        ifd, ifs = str(ow['actPU'])[:10], 'Owlery actual pickup (BOL date)'
    else:
        ifd, ifs = None, None
    ir_doc_ok = bool(win) or (rc.get('have') and rdoc.get('kind') == 'Receipt' and not rdoc.get('wms'))
    if win:
        ird, irs = max(w['date'] for w in win)[:10], win[0]['src']
    elif ir_doc_ok and rc_date:
        ird, irs = rc_date, 'Receiver receipt ' + (rdoc.get('name') or '')
    elif ir_doc_ok:
        ird, irs = None, 'Receiver document ' + (rdoc.get('name') or '') + ': read the received date from it'
    else:
        ird, irs = None, None
    holds, out = [], []
    if rc.get('have') and rdoc.get('kind') == 'POD' and not win:
        holds.append('IR held: only a POD / carrier delivery on file, not the receiver\'s receipt (SOP 5)')
    for l in lines:
        sv, rv, tq = nv(l.get('ship')), nv(l.get('recv')), nv(l.get('to'))
        a = l.get('nsItem') or {}
        raw = not re.match(r'^(BULK|DP-)', str(a.get('id') or l['item']), re.I)
        lots = (l.get('wsrc') or {}).get('out', {}).get('lots') or list(((tr.get('items') or {}).get(l['item']) or {}).get('lots', {}).keys()) or (list(doc_lots) if len(lines) == 1 else [])
        d = {'item': l['item'], 'parent': a.get('parent'), 'spec': a.get('spec'), 'specId': a.get('specId'),
             'to': tq, 'ship': sv, 'shipSrc': l.get('ship_src'), 'recv': rv, 'recvSrc': l.get('recv_src'),
             'lot': (a.get('spec') or '') if raw else ', '.join(lots), 'lotRule': 'spec ID (raw material)' if raw else ('shipper report lot' if lots else 'lot needed')}
        if sv is not None and rv is not None and sv:
            d['delta'] = round((rv - sv) / sv * 100, 2)
        d['ifQty'] = sv
        d['irQty'] = sv if (sv is not None and rv is not None) else None
        acts = []
        if sv is not None and tq is not None and sv > tq * 1.0005:
            acts.append(f"Raise TO line to {num(sv)} (shipped > TO {num(tq)}), check stock at the From location, then IF")
        if d.get('delta'):
            dq = rv - sv
            iad = next_bd(_d(ird)).isoformat() if ird else 'next business day after received'
            acts.append(f"IA {'in' if dq > 0 else 'out'} {num(abs(dq))} at {t['dest']} ({'+' if dq > 0 else ''}{d['delta']}%), dated {iad}; Issuer saves with Lauren")
            if dq > 0:
                acts.append(f"Internal TO Notes: '{(ird or '')[5:].replace('-', '/')}: {t['dest']} rec'd {num(rv)} vs shipped {num(sv)} (+{num(dq)})'")
            acts.append('3% or less: likely unit-of-measure misalignment' if abs(d['delta']) <= 3 else 'Over 3%: real short/over, discrepancy email draft to shipper and receiver')
        if not raw and not lots:
            acts.append('Lot code missing: hold this line (Bryce for co-man output)')
        d['actions'] = acts
        d['post'] = sv is not None and (rv is not None or not ir_doc_ok) and (raw or bool(lots)) and not any(x.startswith('Raise') for x in acts)
        out.append(d)
    if not ifd and not ns_if:
        holds.append('IF date unknown: no shipper report or pickup date')
    if ir_doc_ok and not ird and not ns_ir:
        holds.append('IR date: read the received date from the receiver document before posting')
    ok = bool(out) and all(x['post'] for x in out) and not holds and not any(x.get('delta') for x in out)
    return {'ifDate': ifd, 'ifDateSrc': ifs, 'irDate': ird, 'irDateSrc': irs, 'irDocOk': bool(ir_doc_ok), 'lines': out, 'holds': holds, 'ok': ok,
            'memoIF': 'Per ' + (ifs or 'shipper document'), 'memoIR': 'Per ' + (irs.split(':')[0] if irs else 'receiver document')}



def main():
    shw_p, chk_p, truth_p = sys.argv[1], sys.argv[2], sys.argv[3]
    asof = sys.argv[sys.argv.index('--asof') + 1] if '--asof' in sys.argv else None
    shw, chk, truth = json.load(open(shw_p)), json.load(open(chk_p)), json.load(open(truth_p))
    wms = json.load(open(sys.argv[sys.argv.index('--wms') + 1])) if '--wms' in sys.argv else {}
    # --items: SuiteQL TO lines with item id, display name, parent material ID (custitem_ccc_parent_mat_id) and spec (custcol_ccc_spec)
    ITEMS = {}
    if '--items' in sys.argv:
        import glob as _g
        for f in sorted(_g.glob(sys.argv[sys.argv.index('--items') + 1])):
            for x in json.load(open(f))['data']:
                ITEMS.setdefault((x['tranid'], nk(x['itemid'])), x)
    by = {(c['to'], c['fid']): c for c in chk['checks']}
    by_to = collections.defaultdict(list)
    for c in chk['checks']:
        by_to[c['to']].append(c)
    rows = {r['to']: r for r in shw.get('rows', [])}
    closed = {x['order']: x for x in shw.get('delivered', []) if x.get('closed')}

    for t in shw.get('docsets', []):
        to = t['to']
        # 1. badges on filed documents
        for s in t['slots']:
            d = s.get('doc')
            c = by.get((to, fid((d or {}).get('drive')))) if d else None
            if c:
                d['check'] = {'v': c['verdict'], 'why': c['reason']}
                if BAD_IS_MISSING and c['verdict'] == 'BAD' and s.get('required'):
                    s['have'] = False
        # WMS export fills a missing packing list (shipped from UNIS / Summit) or receipt (received there): Derek 12/9,
        # "still note we have the packing list". Not timed (no send date), linked to the report it came from.
        W = wms.get(to, {})
        for s in t['slots']:
            dr = {'Packing list': 'out', 'Receipt': 'in'}.get(s['slot'])
            ws = list((W.get(dr) or {}).values()) if dr else []
            if ws and not s.get('have'):
                w = max(ws, key=lambda x: x['date'] or '')
                md_ = re.sub(r'^\d{4}-0?(\d+)-0?(\d+).*$', r'\1/\2', str(w['date']))
                s['have'] = True; s['lag'] = None; s['viaWms'] = True
                s['doc'] = {'name': f"{w['src']} {md_} ({'shipped' if dr == 'out' else 'received'})", 'src': 'Excel, used for the NetSuite push',
                            'date': w['date'], 'url': w.get('url'), 'drive': None, 'wms': True}
        t['complete'] = all(x['have'] for x in t['slots'] if x.get('required'))

        # 2. NetSuite per item
        r, tr = rows.get(to), truth.get(to) or {}
        items = collections.OrderedDict()
        if r:
            ns_if = [x['id'] for x in r.get('nsIF', [])]
            ns_ir = [x['id'] for x in r.get('nsIR', [])]
            for i in r.get('items', []):
                items[i['name']] = {'uom': None, 'to': i.get('ordered'), 'if': i.get('shipped'), 'ir': i.get('received')}
        else:
            ns_if, ns_ir = tr.get('IF', []), tr.get('IR', [])
        for name, q in (tr.get('items') or {}).items():
            it = items.setdefault(name, {'uom': None, 'to': q.get('ordered'), 'if': q.get('IF'), 'ir': q.get('IR')})
            it['uom'] = q.get('uom')
            if not r:
                it['if'], it['ir'] = q.get('IF'), q.get('IR')
        unit = lambda u: {'Pound': ' lb', 'Eaches': ''}.get(u or '', '')

        # 3. what each document says, per item
        docs_on = {COL[s['slot']]: s for s in t['slots'] if s['slot'] in COL}
        lines, wflags = [], []
        for name, it in items.items():
            row = {'item': name, 'uom': it['uom'], 'to': num(it['to']) + unit(it['uom']) if it['to'] else '',
                   'if': num(it['if']) + unit(it['uom']) if it['if'] else '', 'ir': num(it['ir']) + unit(it['uom']) if it['ir'] else ''}
            for col, s in docs_on.items():
                if not s.get('have'):
                    row[col] = ''
                    continue
                d = s.get('doc') or {}
                if d.get('wms'):          # the WMS value is shown in this column by the page (wms_out / wms_in)
                    row[col] = ''
                    continue
                c = by.get((to, fid(d.get('drive'))))
                if not c:
                    row[col] = 'not read' if (d.get('wise') or d.get('evista') or not d.get('drive')) else 'n/c'
                    continue
                if c['verdict'] == 'BAD' and c['reason'].startswith('Wrong load'):
                    row[col] = 'wrong doc'
                    continue
                ln = next((l for l in c.get('lines', []) if l['item'] == name), None)
                row[col] = (num(ln['doc_qty']) + unit(it['uom'])) if ln and ln.get('doc_qty') is not None and ln.get('evidence') in ('confirmed', 'labelled') else 'n/c'
            # WMS export (Excel): shipped from / received at UNIS or Summit, in the NetSuite unit when comparable
            W = wms.get(to, {})
            for dr in ('out', 'in'):
                w = (W.get(dr) or {}).get(name)
                if w:
                    row['wms_' + dr] = (num(w['qty']) + unit(it['uom'])) if w.get('qty') is not None else 'n/c'
                    row.setdefault('wsrc', {})[dr] = {'src': w['src'], 'date': w['date'], 'raw': w.get('raw'), 'lots': w.get('lots', [])}
                    ns_q = it['if'] if dr == 'out' and it['if'] else it['ir'] if dr == 'in' and it['ir'] else it['to'] if dr == 'out' else (it['if'] or it['to'])
                    if w.get('qty') is not None and ns_q and abs(w['qty'] - ns_q) / ns_q > 0.02:
                        wflags.append({'v': 'REVIEW', 'slot': 'WMS export', 'doc': f"{w['src']} " + re.sub(r'^\d{4}-0?(\d+)-0?(\d+).*$', r'\1/\2', str(w['date'])),
                                       'why': f"{'Shipped' if dr == 'out' else 'Received'} {num(w['qty'])}{unit(it['uom'])} {name}; NetSuite has {num(ns_q)}{unit(it['uom'])}", 'drive': None, 'kind': 'wms'})
            # Source hierarchy (team 12/18): the WMS report (Paul's daily folder: UNIS nightly, Summit history) over the
            # paperwork; when WMS and paperwork do not tie out (> 2%), the paperwork wins and the line is flagged for a look.
            # The WMS value also guards the OCR: a document read that disagrees with the WMS is not trusted on its own.
            def side(wk, docks, label):
                w = nv(row.get(wk))
                dk = next((k for k in docks if nv(row.get(k)) is not None), None)
                dv = nv(row.get(dk)) if dk else None
                if w is not None and dv is not None and w and abs(w - dv) / w > HIER:
                    wflags.append({'v': 'REVIEW', 'slot': 'WMS vs paperwork', 'doc': {'pl': 'Packing list', 'bol': 'BOL', 'rc': 'Receipt'}[dk],
                                   'why': f"{name}: WMS {label} {num(w)}, {({'pl': 'packing list', 'bol': 'BOL', 'rc': 'receipt'})[dk]} {num(dv)}; paperwork used, check the document read", 'drive': None, 'kind': 'hier'})
                    return dv, {'pl': 'Packing list', 'bol': 'BOL', 'rc': 'Receipt'}[dk]
                if w is not None:
                    return w, 'WMS export (Excel)'
                if dv is not None:
                    return dv, {'pl': 'Packing list', 'bol': 'BOL', 'rc': 'Receipt'}[dk]
                return None, None
            sv, ssrc = side('wms_out', ('pl', 'bol'), 'shipped')
            rv, rsrc = side('wms_in', ('rc',), 'received')
            u = unit(it['uom'])
            row['ship'] = num(sv) + u if sv is not None else ''
            row['ship_src'] = ssrc
            row['recv'] = num(rv) + u if rv is not None else ''
            row['recv_src'] = rsrc
            # push (Sam's IF/IR rules): IF at the shipped qty; IR at the IF qty; a receiver difference is an IA at the receiver
            base = sv if sv is not None else rv
            row['push'] = num(base) if base is not None else num(it['to'] or it['if'] or it['ir'])
            row['psrc'] = (ssrc or rsrc) or 'NetSuite'
            row['tie'] = sv is not None and rv is not None and (abs(rv - sv) <= max(TIE * sv, 0.001))
            if sv is not None and rv is not None and not row['tie']:
                dq = rv - sv
                row['ia'] = f"IA {'in' if dq > 0 else 'out'} {num(abs(dq))}{u} at receiver ({'+' if dq > 0 else '-'}{abs(dq) / sv * 100:.1f}%)"
            a = ITEMS.get((to, nk(name)))
            if a:
                row['nsItem'] = {'id': a.get('itemid'), 'name': a.get('displayname'), 'parent': a.get('parent_id'), 'specId': a.get('spec_id'), 'spec': a.get('spec')}
            lines.append(row)

        flags = [{'v': c['verdict'], 'slot': '/'.join(c.get('slots') or []), 'doc': c['name'], 'why': c['reason'], 'drive': c.get('drive')}
                 for c in by_to.get(to, [])] + wflags
        flagged = any(f['v'] != 'PASS' for f in flags)
        is_closed = (not r) and (bool(ns_ir) or to in closed)
        if r and ns_if and ns_ir:   # open TO: done only once everything ordered is received
            q = r.get('qty') or {}
            is_closed = bool(q.get('ordered')) and (q.get('received') or 0) >= q['ordered'] * 0.999
        # ---- NetSuite upload plan (Sam's if-ir-reports skill + TO IF/IR SOP, 12/15) ----
        rcd = next((c.get('doc_date') for s in t['slots'] if s['slot'] == 'Receipt' and s.get('doc')
                    for c in [by.get((to, fid((s.get('doc') or {}).get('drive'))))] if c), None)
        lots_by = {}
        for s_ in t['slots']:
            if s_.get('doc'):
                c_ = by.get((to, fid((s_.get('doc') or {}).get('drive'))))
                if c_ and c_.get('lots_printed'):
                    lots_by.setdefault('ship' if s_['slot'] != 'Receipt' else 'recv', set()).update(c_['lots_printed'])
        dl = sorted(lots_by.get('ship') or lots_by.get('recv') or [])
        plan = upload_plan(t, r, tr, lines, W, ns_if, ns_ir, rcd, dl)
        if lots_by.get('ship') and lots_by.get('recv') and not (lots_by['ship'] & lots_by['recv']):
            plan['ok'] = False
            plan['holds'].append(f"Lot mismatch: shipper doc {', '.join(sorted(lots_by['ship']))} vs receiver doc {', '.join(sorted(lots_by['recv']))}. "
                                 "IR at the IF lot, then IA lot swap at the receiver (Issuer + Lauren)")
        doc_bad = any(f['v'] != 'PASS' and f.get('kind') != 'wms' for f in flags)
        tieout = bool(lines) and all(l.get('tie') for l in lines) and not doc_bad
        need = {'if': not ns_if and not is_closed, 'ir': not ns_ir and not is_closed}
        t['recon'] = {'ns': {'if': ns_if, 'ir': ns_ir, 'closed': is_closed}, 'lines': lines, 'flags': flags,
                      'need': need, 'done': is_closed and not flagged,
                      # Sam's IF/IR logic: every line shipped = received and no document flagged -> approved without a human look
                      'tieout': tieout and plan['ok'], 'autoApprove': tieout and plan['ok'] and (need['if'] or need['ir']), 'plan': plan}

    slim = []
    for c in chk['checks']:
        slim.append({k: c.get(k) for k in ('verdict', 'to', 'fid', 'name', 'slots', 'loc', 'drive', 'reason')})
    shw['docCheck'] = {'asof': asof or shw.get('asof'), 'thresholds': chk['thresholds'],
                       'summary': dict(collections.Counter(c['verdict'] for c in chk['checks']))}
    json.dump(shw, open(shw_p, 'w'), default=str)
    ds = shw.get('docsets', [])
    print('tie out', sum(1 for t in ds if t['recon'].get('tieout')), 'auto-approve', sum(1 for t in ds if t['recon'].get('autoApprove')))
    print('docsets', len(ds), 'done', sum(1 for t in ds if t['recon']['done']), 'need IF', sum(1 for t in ds if t['recon']['need']['if']),
          'need IR', sum(1 for t in ds if t['recon']['need']['ir']), 'summary', shw['docCheck']['summary'])


if __name__ == '__main__':
    main()
