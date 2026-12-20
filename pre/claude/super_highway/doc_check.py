"""Super Highway document check: is the document filed under a TO really that load, and do its amounts agree with NetSuite?

Usage:
  python3 doc_check.py --shw shw.json --queue-out queue.json          (list every Drive-filed document per TO; OCR these)
  python3 doc_check.py --queue queue.json --truth ns_truth.json --txt <ocr_txt_dir> --out doc_checks.json [--csv doc_checks.csv]

queue.json  : [{to, fid, name, kind, slots, loc, origin, dest, drive, date}]  (every Drive-filed document per TO, from shw.json)
ns_truth.json: ns_truth.py output (per TO: items with ordered / IF / IR quantity, lot numbers, IF/IR numbers)
txt dir     : ocr_docs.py output (<fid>.txt, first line = TEXT | OCR | XLSX | SKIP | ERROR)

Checks per (TO, document):
  1. Load identity. TO numbers printed on the document (OCR-tolerant). Filed TO present = match.
     Only other known TOs present = WRONG LOAD.
  2. Lot identity. NetSuite lot numbers (IF/IR inventory detail) found in the text. Lots that belong to a
     different TO only = WRONG LOAD signal.
  3. Amounts. For each NetSuite item, numbers printed near its lot / item name (same or next line) are compared
     with the NetSuite quantity (TO ordered, IF shipped, IR received; the closest one counts). Variance = |doc - NS| / NS.
     Units are not converted: a document that only shows cases or pallets for a pound-based item has no number
     near the NS figure, which is reported as "amount not found", not as a variance.

Verdict (thresholds in THRESH):
  BAD     wrong load (other TO / other TO's lots, filed TO absent), or an anchored amount off by more than THRESH['bad']
  REVIEW  amount off by more than THRESH['pass'], no TO and no lot found (identity unproven), or unreadable
  PASS    filed TO or lot found, and every amount that could be read is within THRESH['pass']
"""
import argparse, collections, csv, json, os, re

THRESH = {'pass': 0.02, 'bad': 0.10}   # 2% clean, over 10% = bad document
MIN_QTY = 5                             # NS quantities below this are too small to match reliably

OCR_DIGIT = str.maketrans({'O': '0', 'o': '0', 'Q': '0', 'D': '0', 'S': '5', 's': '5', 'I': '1', 'l': '1', 'i': '1',
                           '|': '1', 'B': '8', 'Z': '2', 'z': '2', 'G': '6'})


def plain(s):
    return re.sub(r'[^0-9A-Z]', '', s.upper())


def norm_code(s):
    """Normalise a code for OCR-tolerant comparison: uppercase, alphanumerics only, confusable letters -> digits."""
    return re.sub(r'[^0-9A-Z]', '', s.upper()).translate(OCR_DIGIT)


def find_tos(text, known):
    """TO numbers on the page. Accepts OCR noise like 'TOS289', 'T0 5289', 'TO# 5289'."""
    found = set()
    for m in re.finditer(r'\bT\s*[O0o]\s*[#:\-]?\s*([0-9OoSsIlB|]{4,8})\b', text):
        num = m.group(1).translate(OCR_DIGIT)
        if num.isdigit():
            found.add('TO' + num)
    # bare numbers that equal a known TO's digits, when the doc writes "Transfer Order 3470" / "PO TO-3470"
    for m in re.finditer(r'(?:transfer\s*order|order\s*#?|ref(?:erence)?\.?\s*#?|po\s*#?)\s*[:#]?\s*([0-9]{4,8})', text, re.I):
        if 'TO' + m.group(1) in known:
            found.add('TO' + m.group(1))
    # "T" read as "7": "TO5148" -> "705148"
    for m in re.finditer(r'\b7[0O]([0-9]{4,8})\b', text):
        if 'TO' + m.group(1) in known:
            found.add('TO' + m.group(1))
    return found


CONFUSABLE = {frozenset(p) for p in ('89', '83', '86', '80', '56', '58', '17', '49', '06', '09', '35')}


def one_off(a, b):
    """Same length, exactly one digit differs, and that pair is one OCR commonly confuses (8/9, 5/6, 1/7 ...)."""
    if len(a) != len(b):
        return False
    diff = [(x, y) for x, y in zip(a, b) if x != y]
    return len(diff) == 1 and frozenset(diff[0]) in CONFUSABLE


ITEM_CODE = re.compile(r'BULK\s*-\s*1(?:32|50)\s*-\s*(?:CD|FB|PBC|CB|CR|BB|RV|CNC|SPB|PB)\b', re.I)
NUM = re.compile(r'(?<![\w.])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?![\w])')


def numbers(line):
    out = []
    for m in NUM.finditer(line):
        try:
            v = float(m.group(1).replace(',', ''))
        except ValueError:
            continue
        if v >= 1:
            out.append(v)
    return out


UOM = {'Pound': 'lb', 'Eaches': 'ea'}
UNIT_RX = [('kg', r'(kg|kgs|kilos?|kilograms?)'), ('lb', r'(lb|lbs|ib|ibs|1b|1bs|pounds?|#)'), ('cs', r'(cs|cases?|ctns?|cartons?|mc)'), ('plt', r'(plts?|pallets?|skids?)'),
           ('pkg', r'(packs?|pcs|pieces|totes?|bags?|drums?|pails?|boxes|bx)'), ('ea', r'(ea|each|eaches|units?|pc)')]
TOTAL = re.compile(r'total|said to contain|net\s*w|gross\s*w|qty\s*shipped|qty\s*received|received\s*qty', re.I)


def numbers_tagged(line):
    """[(value, unit or None)] for each number on the line; unit = the word right after the number."""
    out = []
    for m in NUM.finditer(line):
        try:
            v = float(m.group(1).replace(',', ''))
        except ValueError:
            continue
        if v < 1:
            continue
        after = line[m.end():m.end() + 8].lower()
        if re.match(r'\s*-\s*[a-z]', after) or re.match(r'\s*/\s*\d', after) or line[max(0, m.start() - 1):m.start()] in ('-', '/'):
            continue                      # item codes ("21474 - David Protein ...") and dates, not quantities
        unit = None
        for u, rx in UNIT_RX:
            mm = re.match(r'\s{0,2}' + rx + r'\b', after)
            if mm:
                unit = u
                break
        if unit:
            tail = line[m.end() + mm.end():m.end() + mm.end() + 8].lower()
            if re.match(r'\s*(/|per\b|bx\b|box\b|bag\b|case\b|ctn\b)', tail):
                continue                  # pack spec: "500 EA / CASE", "25LB BX"
        if unit == 'kg':
            v, unit = round(v * 2.20462, 2), 'lb'   # NetSuite counts pounds
        out.append((v, unit))
    return out


STOP = {'parent', 'bulk', 'with', 'the', 'and', 'liquid', 'powder', 'case', 'cases', 'each', 'eaches', 'lbs', 'gold',
        'cartons', 'carton', 'wrapper', 'wrappers', 'flavor', 'type', 'v26001', 'double', 'concentrated'}


def name_tokens(name, others=()):
    toks = [t for t in re.findall(r'[A-Za-z0-9]{4,}', name) if t.lower() not in STOP]
    other = {t.lower() for o in others for t in re.findall(r'[A-Za-z0-9]{4,}', o)}
    uniq = [t for t in toks if t.lower() not in other]
    return (uniq or toks)[:3]


MON = {m: i for i, m in enumerate(['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec'], 1)}


def receipt_date(text):
    """The receiver's received date printed on a receipt (Sam's SOP: IR date = date received into the receiver's inventory).
    ASMB 'Date of Receipt: 2026-Dec-17'; BMC 'Purchase Receipt Date: 12/14/2026'; Summit RC header 'DATE NUMBER' then '12.15.26 RC-'."""
    import datetime as dt
    def mk(y, m, d):
        try:
            y = int(y); y = y + 2000 if y < 100 else y
            return dt.date(y, int(m), int(d)).isoformat()
        except Exception:
            return None
    m = re.search(r'Date of Receipt\W{0,3}(\d{4})-([A-Za-z]{3})-(\d{1,2})', text)
    if m and m.group(2).lower() in MON:
        return mk(m.group(1), MON[m.group(2).lower()], m.group(3))
    m = re.search(r'(?:Purchase\s+)?Receipt\s+Date\W{0,3}(\d{1,2})/(\d{1,2})/(\d{2,4})', text, re.I)
    if m:
        return mk(m.group(3), m.group(1), m.group(2))
    m = re.search(r'(\d{1,2})\.(\d{1,2})\.(\d{2})\s+RC-?\s?\d', text)
    if m:
        return mk(m.group(3), m.group(1), m.group(2))
    m = re.search(r'(?:Received|Receipt)\s*(?:Date|On)?\W{0,3}(\d{1,2})/(\d{1,2})/(\d{2,4})', text, re.I)
    if m:
        return mk(m.group(3), m.group(1), m.group(2))
    return None


def check(doc, truth, text, lot_owner, known):
    to = doc['to']
    t = truth.get(to) or {'items': {}, 'lots': {}}
    how, _, body = text.partition('\n')
    res = {k: doc.get(k) for k in ('to', 'fid', 'name', 'kind', 'slots', 'loc', 'drive', 'date')}
    res['read'] = how
    res['flags'] = []
    res['amounts_checked'] = 0
    if how in ('SKIP', 'ERROR') or len(''.join(body.split())) < 40:
        res.update(verdict='REVIEW', reason='Unreadable: no text could be read from the file', tos_found=[],
                   lots_found=[], lines=[], worst=None)
        res['flags'].append('unreadable')
        return res

    flat = norm_code(body)
    lines = body.splitlines()

    # 1. load identity
    tos = find_tos(body, known)
    other_tos = sorted(x for x in tos if x != to and x in known)
    res['tos_found'] = sorted(tos)

    # 2. lot identity
    lots_here = [l for l in t['lots'] if len(norm_code(l)) >= 4 and norm_code(l) in flat]
    res['lots_found'] = lots_here
    foreign_lots = collections.defaultdict(list)
    for lot, owners in lot_owner.items():
        if to in owners or len(norm_code(lot)) < 5:
            continue
        if norm_code(lot) in flat:
            for o in owners:
                foreign_lots[o].append(lot)

    # 3. amounts
    nlines = [norm_code(l) for l in lines]
    plines = [plain(l) for l in lines]
    tagged = [numbers_tagged(l) for l in lines]
    single = len([1 for q in t['items'].values() if max(q.get('ordered') or 0, q.get('IF') or 0, q.get('IR') or 0) >= MIN_QTY]) == 1
    out_lines, worst, weak = [], None, None
    for item, q in t['items'].items():
        refs = {k: v for k, v in (('TO ordered', q.get('ordered')), ('IF shipped', q.get('IF')),
                                  ('IR received', q.get('IR'))) if v and v >= MIN_QTY}
        if not refs:
            continue
        want = UOM.get(q.get('uom'))
        ok = lambda u: u is None or u == want or (want == 'ea' and u == 'pkg')   # "1176 packs" of an eaches item
        item_lots = {norm_code(l): v for l, v in (q.get('lots') or {}).items() if len(norm_code(l)) >= 4}
        toks = [plain(x) for x in name_tokens(item, [o for o in t['items'] if o != item])]
        anchors = [i for i, (nl, pl) in enumerate(zip(nlines, plines)) if any(k and k in pl for k in toks) or any(l in nl for l in item_lots)]
        readings = []                      # (value, how, explicit_unit)
        near = collections.defaultdict(set)
        for i in anchors:
            for j in range(max(0, i - 2), min(len(lines), i + 2)):   # table cells wrap: look 2 lines up, 1 down
                if True:
                    for v, u in tagged[j]:
                        if ok(u):
                            # only the item's own line and the next can accuse; the wider window only confirms
                            near[(v, u == want and i <= j <= i + 1)].add(j)
        # a figure repeated on several item lines is a per-pallet / per-line amount: it can confirm, never accuse
        labelled = [v for (v, ex), js in near.items() if ex for _ in js]
        parts = len(labelled) > 1
        readings += [(v, 'next to item' if len(js) == 1 else 'per-line figure', ex and len(js) == 1 and not parts) for (v, ex), js in near.items()]
        if parts:
            readings.append((sum(labelled), 'sum of labelled lines', False))   # parts may be incomplete: confirm only
        # per-lot: number closest to each lot's NS quantity on that lot's line(s), summed over the item's lots
        lot_hits = []
        for l, lq in item_lots.items():
            ls = [i for i, nl in enumerate(nlines) if l in nl]
            vals = [(v, u) for i in ls for j in (i, i + 1) if j < len(lines) for v, u in tagged[j] if ok(u)]
            if vals:
                lot_hits.append(min(vals, key=lambda x: abs(x[0] - lq)))
        if lot_hits and len(lot_hits) == len(item_lots) and len(item_lots) > 1:
            readings.append((sum(v for v, _ in lot_hits), 'sum of lot lines', all(u == want for _, u in lot_hits)))
        # one-item loads: totals lines and any number printed with the NS unit
        if single:
            for i, l in enumerate(lines):
                if TOTAL.search(l):
                    readings += [(v, 'total line', u == want) for v, u in tagged[i] if ok(u)]
                readings += [(v, 'with unit', False) for v, u in tagged[i] if want and u == want]
        row = {'item': item, 'uom': q.get('uom'), 'ns': {k: round(v, 2) for k, v in refs.items()}, 'anchored': bool(anchors)}
        # Evidence rule: any reading can CONFIRM an amount (within the pass band). Only a single figure printed with the
        # NetSuite unit next to the item (e.g. "29,925 lb", "18480 eaches") can raise REVIEW or BAD; unlabelled numbers
        # that do not match are reported as "not comparable", never as a variance (OCR tables are too noisy for that).
        def pick(rs):
            b = None
            for v, how_, explicit in rs:
                for k, r in refs.items():
                    var = abs(v - r) / r
                    if b is None or var < b[0]:
                        b = (var, v, k, how_, explicit)
            return b
        # the NetSuite figure printed anywhere on the document (any line, compatible unit) confirms the amount
        readings += [(v, 'printed on the document', False) for tg in tagged for v, u in tg if ok(u) or (want == 'ea' and u == 'cs')]
        best = pick(readings)
        strong = pick([x for x in readings if x[2]])
        if best and best[0] <= THRESH['pass']:
            row.update(doc_qty=best[1], vs=best[2], variance=round(best[0], 4), how=best[3], evidence='confirmed')
        elif strong:
            row.update(doc_qty=strong[1], vs=strong[2], variance=round(strong[0], 4), how=strong[3], evidence='labelled')
            worst = max(worst or 0, strong[0])
        elif best:
            row['note'] = 'NetSuite amount not printed on the document in %s (likely counted in cases / pallets)' % (q.get('uom') or 'NS unit')
        else:
            row['note'] = 'amount not found on document'
        out_lines.append(row)
    res['lines'] = out_lines
    res['worst'] = None if worst is None and weak is None else round(max(worst or 0, weak or 0), 4)

    # verdict
    filed_seen = to in tos
    if not filed_seen and other_tos:
        res['flags'].append('other TO: ' + ', '.join(other_tos))
    fl = {o: l for o, l in foreign_lots.items() if o != to}
    if fl and not lots_here:
        res['flags'].append('lots of ' + ', '.join(sorted(fl)))
    # TO numbers printed on the document are authoritative; lots only prove identity when the document names no TO
    # (one lot is often split across several TOs, so a shared lot cannot overrule a printed TO number)
    identity = filed_seen or (bool(lots_here) and not other_tos)
    near = [x for x in other_tos if one_off(x, to)] if how == 'OCR' else []   # born-digital text has no misreads
    if not filed_seen and other_tos and len(near) == len(other_tos):
        res.update(verdict='REVIEW', reason='Document shows %s, one character off %s: OCR misread or wrong load, check by eye' % (', '.join(near), to))
    elif not filed_seen and other_tos:
        res.update(verdict='BAD', reason='Wrong load: document names %s, not %s' % (', '.join(other_tos), to)
                   + (' (shares lot %s, which is split across loads)' % ', '.join(lots_here[:2]) if lots_here else ''))
    elif not identity and fl and len(fl) <= 2:
        res.update(verdict='BAD', reason='Wrong load: lot numbers on the document belong to %s, none to %s' % (', '.join(sorted(fl)), to))
    elif worst is not None and worst > THRESH['bad'] and len([x for x in tos if x in known]) <= 1:
        bad = max((r for r in out_lines if r.get('evidence') == 'labelled'), key=lambda r: r['variance'])
        res.update(verdict='BAD', reason='Amount variance %.0f%% on %s: document %s vs NetSuite %s %s' % (
            bad['variance'] * 100, bad['item'], fmt(bad['doc_qty']), bad['vs'], fmt(bad['ns'][bad['vs']])))
    elif max(worst or 0, weak or 0) > THRESH['pass']:
        bad = max((r for r in out_lines if 'variance' in r), key=lambda r: r['variance'])
        res.update(verdict='REVIEW', reason='Amount variance %.1f%% on %s: document %s vs NetSuite %s %s%s' % (
            bad['variance'] * 100, bad['item'], fmt(bad['doc_qty']), bad['vs'], fmt(bad['ns'][bad['vs']]),
            ''))
    elif not identity:
        res.update(verdict='REVIEW', reason='Identity not proven: no TO number or NetSuite lot found on the document')
    else:
        how_id = 'TO number' if filed_seen else 'lot ' + ', '.join(lots_here[:3])
        n_ok = sum(1 for r in out_lines if r.get('evidence') == 'confirmed')
        if n_ok and doc.get('_receipt_sheet') and n_ok < len(out_lines):
            # Derek 12/18 (TO3594): a receipt sheet that shows only some TO lines = those lines did not arrive
            miss = [r['item'] for r in out_lines if r.get('evidence') != 'confirmed']
            res.update(verdict='REVIEW', reason='Receipt sheet shows %d of %d TO lines; not on it: %s' % (n_ok, len(out_lines), ', '.join(miss[:6])))
        elif n_ok:
            res.update(verdict='PASS', reason='Matched by %s; %d of %d NetSuite item amounts compared, all within %d%%' % (
                how_id, n_ok, len(out_lines), THRESH['pass'] * 100))
        else:
            res.update(verdict='PASS', reason='Matched by %s; amounts not comparable (document counts in other units or none printed)' % how_id)
    res['amounts_checked'] = sum(1 for r in out_lines if r.get('evidence') == 'confirmed')
    if 'Receipt' in (doc.get('slots') or []):
        res['doc_date'] = receipt_date(body)
    # bulk / FG lot codes printed on the document (ASMB/BMC P-lots, Summit BM lots): the IF lot per Sam's lane files
    res['lots_printed'] = sorted(set(re.findall(r'\b(P\d{5}|BM\d{4,})\b', body)))
    # Item check (Sam's 12/4 and 12/8 exceptions were wrong items, not wrong amounts): an item code printed on the
    # document that is not on the TO. Limited to printed NetSuite codes (BULK-…) until more item codes are mapped.
    on_to = {i.upper() for i in t['items']}
    printed = {re.sub(r'\s', '', m).upper() for m in ITEM_CODE.findall(body)}
    extra = sorted(c for c in printed if c not in on_to)
    if extra and any(i.startswith('BULK') for i in on_to):
        res['item_extra'] = extra
        if res['verdict'] == 'PASS':
            res.update(verdict='REVIEW', reason='Item check: document lists %s, which is not on %s (TO has %s)' % (
                ', '.join(extra), to, ', '.join(sorted(i for i in on_to if i.startswith('BULK')))))
    return res


def fmt(x):
    return ('{:,.2f}'.format(x)).rstrip('0').rstrip('.')


def make_queue(shw):
    """Every (TO, Drive file) on a docset slot, with the slots it fills."""
    m = {}
    for ds in shw['docsets']:
        for s in ds['slots']:
            doc = s.get('doc')
            if not (s.get('have') and doc and doc.get('drive')):
                continue
            f = re.search(r'/d/([^/?]+)', doc['drive'])
            if not f:
                continue
            k = (ds['to'], f.group(1))
            if k in m:
                m[k]['slots'].append(s['slot'])
            else:
                m[k] = dict(to=ds['to'], fid=f.group(1), slots=[s['slot']], loc=s['loc'], origin=ds['origin'], dest=ds['dest'],
                            name=doc['name'], kind=doc['kind'], src=doc.get('src'), date=doc.get('date'), drive=doc['drive'])
    return list(m.values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--shw')
    ap.add_argument('--queue-out')
    ap.add_argument('--queue')
    ap.add_argument('--truth')
    ap.add_argument('--txt')
    ap.add_argument('--out')
    ap.add_argument('--csv')
    ap.add_argument('--pass-pct', type=float)
    ap.add_argument('--bad-pct', type=float)
    a = ap.parse_args()
    if a.shw:
        q = make_queue(json.load(open(a.shw)))
        json.dump(q, open(a.queue_out, 'w'), indent=0)
        print(len(q), 'documents,', len({x['fid'] for x in q}), 'files,', len({x['to'] for x in q}), 'TOs')
        return
    if a.pass_pct is not None:
        THRESH['pass'] = a.pass_pct / 100
    if a.bad_pct is not None:
        THRESH['bad'] = a.bad_pct / 100
    queue = json.load(open(a.queue))
    truth = json.load(open(a.truth))
    known = set(truth)
    lot_owner = collections.defaultdict(set)
    for to, t in truth.items():
        for lot in t['lots']:
            lot_owner[lot].add(to)
    out = []
    for doc in queue:
        p = os.path.join(a.txt, doc['fid'] + '.txt')
        text = open(p).read() if os.path.exists(p) else 'SKIP\n'
        # Derek 12/18 (TO3594): an ASMB receipt PDF carries the Receipt Sheet (what arrived) and then the Receive Order
        # Sheet (what was expected = the TO). Read amounts from the Receipt Sheet only, or every TO line "matches".
        if 'Receipt' in (doc.get('slots') or []):
            cut = re.split(r'(?im)^.{0,6}Receive Order Sheet', text, maxsplit=1)
            if len(cut) == 2 and re.search(r'Receipt Sheet', cut[0], re.I):
                text = cut[0]
                doc = dict(doc, _receipt_sheet=True)
        out.append(check(doc, truth, text, lot_owner, known))
    order = {'BAD': 0, 'REVIEW': 1, 'PASS': 2}
    out.sort(key=lambda r: (order[r['verdict']], r['to']))
    summary = collections.Counter(r['verdict'] for r in out)
    json.dump({'thresholds': THRESH, 'summary': summary, 'checks': out}, open(a.out, 'w'), indent=1)
    if a.csv:
        with open(a.csv, 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['verdict', 'TO', 'slot', 'document', 'reason', 'TOs on doc', 'lots on doc', 'worst variance', 'read', 'drive'])
            for r in out:
                w.writerow([r['verdict'], r['to'], '/'.join(r['slots'] or []), r['name'], r['reason'],
                            ' '.join(r['tos_found']), ' '.join(r['lots_found']),
                            '' if r['worst'] is None else '%.1f%%' % (r['worst'] * 100), r['read'], r['drive']])
    print(dict(summary))


if __name__ == '__main__':
    main()
