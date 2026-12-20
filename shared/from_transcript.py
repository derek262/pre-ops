"""Copy an inline MCP tool result out of the session transcript into a file, so
shared/pull.py save can normalize it. Use when a connector result came back inline
(not saved to tool-results/). Never retype a result.

  python3 shared/from_transcript.py <tool_name> <needle> <out.json> [--nth N]

Picks the Nth most recent (default 1) tool_result of <tool_name> whose matching
tool_use input contains <needle> (e.g. the searchId or query description).
"""
import glob, json, os, sys

def transcript():
    root = os.path.expanduser('~/.claude/projects')
    files = glob.glob(os.path.join(root, '*', '*.jsonl'))
    if not files: sys.exit('no transcript found')
    return max(files, key=os.path.getmtime)

def main(a):
    nth = 1
    if '--nth' in a:
        i = a.index('--nth'); nth = int(a[i + 1]); del a[i:i + 2]
    tool, needle, out = a
    uses, hits = {}, []
    for line in open(transcript()):
        try: d = json.loads(line)
        except ValueError: continue
        c = (d.get('message') or {}).get('content')
        if not isinstance(c, list): continue
        for b in c:
            if b.get('type') == 'tool_use' and b.get('name') == tool and needle in json.dumps(b.get('input')):
                uses[b['id']] = True
            elif b.get('type') == 'tool_result' and b.get('tool_use_id') in uses:
                cc = b.get('content')
                t = cc if isinstance(cc, str) else ''.join(x.get('text', '') for x in cc if isinstance(x, dict))
                hits.append(t)
    if len(hits) < nth: sys.exit(f'{tool} {needle}: {len(hits)} results found')
    t = hits[-nth]
    if 'exceeds maximum allowed tokens' in t:
        sys.exit('result was saved to tool-results; pass that file to pull.py save instead')
    json.loads(t)  # must be JSON
    open(out, 'w').write(t)
    print(f'{tool} {needle} -> {out} ({len(t)} chars)')

if __name__ == '__main__':
    main(sys.argv[1:])
