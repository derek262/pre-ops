#!/usr/bin/env python3
"""Add the Epogee attachment of the Owlery 6am "PO/TO Shipment Report" email to the dashboard's SNAP block
(Derek 12/8: "you are not digesting the Epogee csv file ... TO3487 has been booked and planned but it is showing not
booked"). The email has two CSVs with the same columns: david-protein-po-to-shipments-<date>.csv and
epogee-po-to-shipments-<date>.csv. Epogee-created TOs (Murphy / EPG-S loads such as TO3487) are only in the second.

  python3 snap_add_epogee.py <dashboard.html> <epogee.csv> <out.html>
Appends every Epogee row whose (Order Number, Load Number) is not already in SNAP.csv. Idempotent."""
import csv, io, json, sys
src, ep, out = sys.argv[1:4]
s = open(src, encoding='utf8').read()
i = s.find('const SNAP = '); j = s.find('{', i)
snap, end = json.JSONDecoder().raw_decode(s[j:])
rows = list(csv.reader(io.StringIO(snap['csv'].lstrip('﻿'))))
head, have = rows[0], {(r[0], r[4]) for r in rows[1:] if len(r) > 4}
erows = list(csv.reader(open(ep, encoding='utf-8-sig')))
if erows[0] != head: sys.exit('Epogee CSV columns differ from SNAP: ' + str(erows[0]))
import re
def loc(v):  # the engine splits locations at commas: "Murphy Warehouse (Shakopee, MN)" -> "Murphy" (its NetSuite name)
    if v.startswith('Murphy Warehouse'): return 'Murphy'
    return re.sub(r' \(([^,()]*), ([A-Z]{2})\)', r' (\1 \2)', v)
add = [r for r in erows[1:] if len(r) > 4 and (r[0], r[4]) not in have]
for r in add: r[6] = loc(r[6]); r[9] = loc(r[9])
if add:
    buf = io.StringIO(); w = csv.writer(buf, lineterminator='\n'); w.writerows(add)
    snap['csv'] = snap['csv'].rstrip('\n') + '\n' + buf.getvalue()
    snap['epogee'] = True
s = s[:j] + json.dumps(snap) + s[j + end:]
open(out, 'w', encoding='utf8').write(s)
print('epogee rows added:', len(add), [r[0] for r in add][:12])
