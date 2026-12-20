"""Build docs for the dashboard from the NetSuite Super Highway "Super Highway - Freight Docs Index" sheet
(Drive 1UXEXT72EgUqDlOn8-nZHilE62y5A0e-b7fFwbkTqaBM). Same rules as claude/docs_from_index.py (EXT.docs);
this copy feeds DOCX (every truck on the Shipments view).
usage: python3 docs_from_index.py <index.csv> <keys.json> <out.json>"""
import csv, json, re, sys
idx, keysf, outf = sys.argv[1:4]
keys = json.load(open(keysf)); KS = set(keys)
R = list(csv.DictReader(open(idx, encoding='utf-8')))
tok = re.compile(r'(?<![A-Za-z0-9])(TO\d{3,5}|LT\d{4}(?:-\d+)?)(?![0-9-])')
def owners(r):
    hit = [k for k in tok.findall(r['attachment']) if k in KS]
    if hit: return hit
    tos = {r['to']} | {x.strip() for x in re.split(r'[;,]', r['all_tos'])}
    hit = [k for k in tos if k in KS]
    if hit: return hit
    return [k for k in tok.findall(r['ref'] or '') if k in KS]
KIND = {'BOL': ('bol', 1), 'Packing list': ('pl', 1), 'Receipt': ('rec', 1), 'POD': ('rec', 1)}  # Owlery unsigned tender copies never count (Derek 12/7)
def receipt_scan(r):
    return r['kind'] == 'Receipt' and r['sender'].endswith('@assemblers.com') and r['attachment'].startswith('Scanned_from_a_Lexmark')
out = {}
for r in R:
    if r['to'] in KS and r['to_folder']:
        out.setdefault(r['to'], {})['f'] = r['to_folder']
for r in R:
    k = KIND.get(r['kind'])
    if not k or not r['drive_url'] or re.search(r'invoice', r['subject'], re.I) and r['kind'] == 'POD' and not r['to']:
        continue
    slot, signed = k
    slots = [(slot, signed)] + ([('bol', 2), ('pl', 2)] if receipt_scan(r) else [])
    for key in owners(r):
        for slot, signed in slots:
            o = out.setdefault(key, {}); cur = o.get(slot)
            rank = (signed == 1, r['attachment'].lower().endswith('.pdf'), r['email_date'])
            if not cur or rank > cur['_r']:
                o[slot] = {'u': r['drive_url'], 'n': r['attachment'], 'd': r['email_date'][:10], 's': signed, '_r': rank}
for o in out.values():
    for v in o.values():
        if isinstance(v, dict): v.pop('_r', None)
json.dump(out, open(outf, 'w'), separators=(',', ':'))
from collections import Counter
c = Counter(); [c.update(k for k in o if k != 'f') for o in out.values()]
print(len(keys), 'keys,', len(out), 'with something filed,', dict(c))
