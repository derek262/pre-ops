"""Build EXT.docs for the Production Readiness Dashboard from the NetSuite Super Highway
"Super Highway - Freight Docs Index" sheet (Drive 1UXEXT72EgUqDlOn8-nZHilE62y5A0e-b7fFwbkTqaBM,
owned by freight@, filed from the freight inbox into Drive).

usage: python3 docs_from_index.py <index.csv> <keys.json> <out.json>
keys.json = list of dashboard TO keys (TO5161, "TH PO #483658-UNIS", "PO # 148473", ...)
out = {key: {"bol": doc, "pl": doc, "rec": doc, "f": folder_url}}, doc = {"u": drive_url, "n": file name,
"d": email date, "s": 1 filed shipper/receiver doc, 2 = inside the ASMB receipt scan}
"""
import csv, json, re, sys

idx, keysf, outf = sys.argv[1:4]
keys = json.load(open(keysf))
R = list(csv.DictReader(open(idx, encoding='utf-8')))
pat = {k: re.compile(re.escape(k) + r'(?![-\w])') for k in keys}

def owners(r):
    att = r['attachment']
    hit = [k for k in keys if pat[k].search(att)]
    if hit:
        return hit
    tos = {r['to']} | {x.strip() for x in re.split(r'[;,]', r['all_tos'])}
    hit = [k for k in keys if k in tos]
    if hit:
        return hit
    ref = r['ref']
    return [k for k in keys if pat[k].search(ref)] if ref else []

KIND = {  # kind -> (slot, signed). Owlery tender copies (Owlery BOL/packing list (unsigned)) are NEVER used:
    # they are our own plan paperwork, not proof of what shipped (Derek 12/7).
    'BOL': ('bol', 1), 'Packing list': ('pl', 1),
    'Receipt': ('rec', 1), 'POD': ('rec', 1),
}
def receipt_scan(r):
    # ASMB REC# emails attach one scan: receipt sheet + signed BOL + shipper packing list + trailer inspection
    return r['kind'] == 'Receipt' and r['sender'].endswith('@assemblers.com') and r['attachment'].startswith('Scanned_from_a_Lexmark')
out = {}
for r in R:  # TO folder from any filed row (Owlery rows included), docs from the KIND rows only
    if r['to'] in keys and r['to_folder']:
        out.setdefault(r['to'], {})['f'] = r['to_folder']
for r in R:
    k = KIND.get(r['kind'])
    if not k or not r['drive_url']:
        continue
    slot, signed = k
    slots = [(slot, signed)] + ([('bol', 2), ('pl', 2)] if receipt_scan(r) else [])
    for key in owners(r):
      for slot, signed in slots:
          o = out.setdefault(key, {})
          doc = {'u': r['drive_url'], 'n': r['attachment'], 'd': r['email_date'], 's': signed}
          cur = o.get(slot)
          pdf = r['attachment'].lower().endswith('.pdf')
          rank = (signed == 1, pdf, r['email_date'])
          if not cur or rank > cur.pop('_r', (cur['s'] == 1, cur['n'].lower().endswith('.pdf'), cur['d'])):
              doc['_r'] = rank
              o[slot] = doc
          else:
              cur['_r'] = (cur['s'] == 1, cur['n'].lower().endswith('.pdf'), cur['d'])
for o in out.values():
    for v in o.values():
        if isinstance(v, dict):
            v.pop('_r', None)
json.dump(out, open(outf, 'w'), separators=(',', ':'))
for k in keys:
    o = out.get(k, {})
    print(k, ' '.join(f"{s}={'filed' if o[s]['s']==1 else 'in-receipt'}" if s in o else f"{s}=-" for s in ('bol', 'pl', 'rec')), 'folder' if 'f' in o else '')
