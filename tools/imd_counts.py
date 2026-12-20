#!/usr/bin/env python3
"""Parity counts for an Inventory Movement Dashboard page (single file or split folder).
  python3 tools/imd_counts.py <index.html or split dir>   -> JSON {SNAP, NS, NSD, DOCK, OWLAPI, TRK_B, TRK_D, asof...}"""
import json, os, sys, csv, io, subprocess, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def page(p):
    if os.path.isdir(p):
        out = tempfile.mktemp(suffix='.html')
        subprocess.check_call([sys.executable, os.path.join(ROOT, 'tools/imd_join.py'), p, out], stdout=subprocess.DEVNULL)
        p = out
    return open(p, encoding='utf8').read()

def blk(s, name):
    for key in ('const %s = ' % name, 'const %s=' % name):
        i = s.find(key)
        if i >= 0:
            return json.JSONDecoder().raw_decode(s[i + len(key):])[0]

def counts(p):
    s = page(p)
    snap, dock, owl, trk = blk(s, 'SNAP') or {}, blk(s, 'DOCK') or {}, blk(s, 'OWLAPI') or {}, blk(s, 'TRK') or {}
    rows = list(csv.DictReader(io.StringIO(snap.get('csv', ''))))
    return {'SNAP': len(rows), 'SNAP_today': snap.get('today'), 'NS': len(blk(s, 'NS') or {}), 'NSD': len(blk(s, 'NSD') or {}),
            'NSASOF': blk(s, 'NSASOF'), 'DOCK': len(dock.get('rows', [])), 'DOCK_asof': dock.get('asof'),
            'OWLAPI': len(owl.get('loads', {})), 'TRK_B': len(trk.get('B', [])), 'TRK_D': len(trk.get('D', [])), 'TRK_asof': trk.get('asofISO')}

if __name__ == '__main__':
    print(json.dumps(counts(sys.argv[1]), indent=1))
