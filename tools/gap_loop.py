#!/usr/bin/env python3
"""Gap loop: find every reference the repo needs that it does not hold yet.

Run from the repo root:  python3 tools/gap_loop.py            (human summary)
                         python3 tools/gap_loop.py --json     (machine list, for the resolve loop)
Exit 0 = nothing missing. Exit 1 = gaps remain (listed with where to fetch each one).

It scans CLAUDE.md, every .claude/skills/*/*.md and every tasks/*.md for:
  - project docs   claude/... or context/...   -> must exist under pre/<path>
  - skills         /skill-name or Skill `name` -> must exist under .claude/skills/<name>
  - artifacts      claude.ai/artifact/<id> or a 36-char slug -> listed in pre/artifacts.json
  - secrets        API keys or tokens pasted in text -> must move to an env var
Nothing here guesses content: it only says what is missing and where it lives.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = re.compile(r'(?<![.\w])((?:claude|context)/[A-Za-z0-9_./-]+\.(?:md|py|json|html|js|css|txt|xlsx))')
SKILL = re.compile(r'(?:^|[\s(`"])/([a-z][a-z0-9-]{2,40})\b|[Ss]kill[s]? `([a-z][a-z0-9-]{2,40})`')
ART = re.compile(r'claude\.ai/(?:code/)?artifact/([A-Za-z0-9]{20,24})|\b([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\b')
SECRET = re.compile(r'eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}|sk-[A-Za-z0-9]{20,}|xox[bp]-[A-Za-z0-9-]{10,}')
# which claude.ai Project holds which doc prefix (first match wins)
SOURCES = [  # best guess of the home project; if the doc is not there, RESOLVE.md tries the others
          ('claude/super_highway/', 'Super Highway project'),
           ('claude/unis-engine/', 'Warehousing project'), ('context/', 'Warehousing project'),
           ('claude/', 'PRE project')]
NOT_OURS = {'unis-dn-rn-creator', 'if-ir-reports', 'paul-to-process', 'unis-multi-po-rn-split', 'xlsx', 'docx',
            'pdf', 'pptx', 'docs', 'chrome-browser', 'built-in-browser', 'computer-use', 'artifact-emulator',
            'deep-research', 'google-workspace', 'skill-creator', 'morning', 'import-memory', 'video-making'}
# every skill name on Derek's claude.ai account (12/15); a /word that is not one of these is not a skill
ALL_SKILLS = NOT_OURS | {'asmb-inbound-receipts', 'asmb-outbound', 'assemblers', 'barchemy-workflow', 'bmc-workflow',
    'carrier-invoice-audit', 'commercial-invoice', 'fei', 'freight-partnerships', 'hershey', 'idaho-workflow', 'idealog',
    'inventory-lookup-gdrive', 'logistics-ways-of-working', 'mountaintop-workflow', 'pre', 'pre-run', 'procurement-roles',
    'production-readiness-dashboard', 'production-run-email', 'repack-loop', 'rfp', 'run-readiness', 'summit', 'tandem',
    'to-netsuite-uploader', 'to-process', 'turkey-hill', 'unis', 'unis-inbound-receipts',
    'warehouse-inventory-movement-forecasting', 'workboard', 'yaya-workflow', 'warehouse-inbound-forecast'}


def files():
    out = [os.path.join(ROOT, 'CLAUDE.md')]
    for base in ('.claude/skills', 'tasks', 'pre'):  # pre/ too: each fetched doc can name more docs, so the loop is recursive
        for dp, _, fs in os.walk(os.path.join(ROOT, base)):
            out += [os.path.join(dp, f) for f in fs if f.endswith(('.md', '.py', '.js', '.html'))]
    return [f for f in out if os.path.exists(f)]


def main():
    have_skills = set(os.listdir(os.path.join(ROOT, '.claude/skills')))
    arts_path = os.path.join(ROOT, 'pre/artifacts.json')
    known_arts = set(json.load(open(arts_path))) if os.path.exists(arts_path) else set()
    gaps = {}

    def add(kind, key, where, src, how):
        g = gaps.setdefault((kind, key), {'kind': kind, 'ref': key, 'source': src, 'fetch': how, 'needed_by': set()})
        g['needed_by'].add(os.path.relpath(where, ROOT))

    for f in files():
        t = open(f, encoding='utf8', errors='replace').read()
        for p in set(DOC.findall(t)):
            p = p.rstrip('.')
            if '<' in p or '*' in p:
                continue  # a pattern like claude/owlery_live/<date>.json is written, not read
            if not os.path.exists(os.path.join(ROOT, 'pre', p)):
                src = next(s for pre, s in SOURCES if p.startswith(pre))
                add('doc', p, f, src, f'project_read {p} in the {src}; save the result by script to pre/{p} (never retype)')
        for a, b in SKILL.findall(t):
            n = a or b
            if n not in ALL_SKILLS or n in have_skills:
                continue
            if n in NOT_OURS:
                add('skill-not-owned', n, f, 'claude.ai account (shared or built-in)',
                    'leave on the account; it loads in cloud and terminal sessions. Decide with Derek whether to copy it')
            else:
                add('skill', n, f, 'claude.ai account', f'copy the synced folder ~/.claude/skills/synced/*/{n} into .claude/skills/{n}')
        for a, b in ART.findall(t):
            k = a or b
            if k not in known_arts:
                add('artifact', k, f, 'claude.ai artifacts', 'get_artifact to confirm it exists and who it is shared with; add it to pre/artifacts.json')
        if SECRET.search(t):
            add('secret', os.path.relpath(f, ROOT), f, 'pasted in text',
                'move the value to the cloud environment variables, replace it with $NAME in the file, and rotate the key')

    out = sorted(({**g, 'needed_by': sorted(g['needed_by'])} for g in gaps.values()), key=lambda g: (g['kind'], g['source'], g['ref']))
    if '--json' in sys.argv:
        print(json.dumps(out, indent=1))
    else:
        by = {}
        for g in out:
            by.setdefault((g['kind'], g['source']), []).append(g)
        for (k, s), gs in by.items():
            print(f'\n{k} from {s}: {len(gs)}')
            for g in gs:
                print(f"  {g['ref']}   <- {', '.join(g['needed_by'][:3])}{' …' if len(g['needed_by']) > 3 else ''}")
        print(f'\nTOTAL GAPS: {len(out)}' if out else '\nNO GAPS: repo is self-contained')
    sys.exit(1 if out else 0)


if __name__ == '__main__':
    main()
