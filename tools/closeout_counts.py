#!/usr/bin/env python3
"""Parity counts for a TO Close-Out Tracker page: backlog TOs (B), IF/IR docs (D) by type, snapshot date.
  python3 tools/closeout_counts.py index.html"""
import json, re, sys
def counts(p):
    s = open(p, encoding='utf8').read()
    i = s.index('var B=') + 6
    B, n = json.JSONDecoder().raw_decode(s[i:])
    j = s.index('D=', i + n) + 2
    D = json.JSONDecoder().raw_decode(s[j:])[0]
    snap = re.search(r'NetSuite snapshot, ([^<]+)<', s)
    return {'backlog_tos': len(B), 'docs': len(D), 'docs_IF': sum(1 for d in D if d[0] == 'IF'), 'docs_IR': sum(1 for d in D if d[0] == 'IR'),
            'snapshot': snap.group(1).strip() if snap else None}
if __name__ == '__main__':
    print(json.dumps(counts(sys.argv[1]), indent=1))
