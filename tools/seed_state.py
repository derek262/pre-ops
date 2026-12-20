#!/usr/bin/env python3
"""Seed state/ from the carried-forward files in pre/claude/ (copy by script, once; afterwards the tasks own state/).
Writes state/STATE_MAP.json: which pre/ file each state file came from. Never overwrites an existing state file."""
import glob, json, os, re, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = {}
def cp(src, dst):
    s, d = os.path.join(ROOT, src), os.path.join(ROOT, dst)
    if not os.path.exists(s): return
    os.makedirs(os.path.dirname(d), exist_ok=True)
    if not os.path.exists(d): shutil.copy2(s, d)
    M[dst] = src
for f in sorted(glob.glob(os.path.join(ROOT, 'pre/claude/ship_state/*.json'))):
    cp(os.path.relpath(f, ROOT), 'state/ship_state/' + os.path.basename(f))
for f in sorted(glob.glob(os.path.join(ROOT, 'pre/claude/owlery_live/*.json'))):
    cp(os.path.relpath(f, ROOT), 'state/owlery_live/' + os.path.basename(f))
cp('pre/claude/short_watch_state.json', 'state/short_watch_state.json')
cp('pre/claude/runmap.json', 'state/runmap.json')
for n in ('outreach', 'docs', 'email_docs', 'doc_matches', 'doc_checks', 'drafts', 'sources', 'evista_docs', 'wise_files', 'wise_inbound'):
    cp(f'pre/claude/super_highway/{n}.json', f'state/super_highway/{n}.json')
# last_daily_refresh / last_result: lifted verbatim from the doc's own lines (no retyping)
doc = open(os.path.join(ROOT, 'pre/claude/dashboard_daily_refresh.md'), encoding='utf8').read().splitlines()
ldr = next(l for l in doc if l.startswith('last_daily_refresh:'))
lres = next(l for l in doc if l.startswith('last_result'))
p = os.path.join(ROOT, 'state/last_daily_refresh.json')
if not os.path.exists(p):
    json.dump({'last_daily_refresh': ldr.split(':', 1)[1].strip(), 'date': re.search(r'\d{4}-\d{2}-\d{2}', ldr).group(0),
               'last_result': lres, 'source': 'pre/claude/dashboard_daily_refresh.md', 'writer': 'claude.ai (pre-cutover)'}, open(p, 'w'), indent=1)
M['state/last_daily_refresh.json'] = 'pre/claude/dashboard_daily_refresh.md (last_daily_refresh / last_result lines)'
json.dump(M, open(os.path.join(ROOT, 'state/STATE_MAP.json'), 'w'), indent=1, sort_keys=True)
print(len(M), 'state files seeded')
