#!/usr/bin/env python3
"""Write apps/<app>/README.md from apps/apps.json (never by hand). Run after any change to apps.json.
  python3 tools/gen_readmes.py          write
  python3 tools/gen_readmes.py --check  exit 1 if any README is out of date
"""
import json, os, sys, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = json.load(open(os.path.join(ROOT, 'apps/apps.json')))['apps']

def render(k, a):
    L = [f"# {a['tab']} (`{k}`)", "", "Generated from apps/apps.json by tools/gen_readmes.py. Edit apps.json, not this file.", ""]
    L += [f"- Live artifact: {a['url']} (slug `{a['slug']}`, shared: {a['read']})"]
    if a['dir'] != f'apps/{k}':
        L += [f"- Source folder: `{a['dir']}` (verified copy, not moved)"]
    if a.get('note'):
        L += [f"- Note: {a['note']}"]
    L += ["", "## Source files"]
    for s in a['sources']:
        n = len(glob.glob(os.path.join(ROOT, s))) if any(c in s for c in '*') else (1 if os.path.exists(os.path.join(ROOT, s)) else 0)
        L += [f"- `{s}`" + ("" if n else "  (MISSING from repo)")]
    L += ["", "## Data pulls (shared/, never a private copy)"]
    L += [f"- `{p}`" for p in a['pulls']] or ["- none"]
    L += ["", "## How it is built", f"```\n{a['build']}\n```", "", "## Guard (mandatory before every publish)", f"```\n{a['guard']}\n```",
          "", f"## Publish\nMode `{a['publish']['mode']}` only; files: {', '.join(a['publish']['files']) or 'datasets via db_write'}. Never mode replace. The publish gate hook (.claude/hooks/publish_gate.py) blocks any publish without a passing guard record.",
          "", f"## Scheduled task\n{('`' + a['task'] + '`') if a['task'] else 'none'}", ""]
    return "\n".join(L)

bad = 0
for k, a in A.items():
    p = os.path.join(ROOT, 'apps', k, 'README.md')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    txt = render(k, a)
    if '--check' in sys.argv:
        if not os.path.exists(p) or open(p).read() != txt:
            print('stale', p); bad = 1
    else:
        open(p, 'w').write(txt)
sys.exit(bad)
