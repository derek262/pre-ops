"""PRE Ops feed: superhighway (Super Highway TO paperwork inside the one surface).

Reads the Super Highway board output (apps/super-highway/shw.json, the verified page's own data file; it keeps its
as-of, 12/18 on the 12/20 build) and the newer outreach state (state/super_highway/outreach.json, written by the
follow-up task). If a pull `shw.board` is ever registered in shared/sources.json and saved for the day, it wins.

Queue items use the old page's rule, applied with its defaults (last 30 days, RoadTex hidden): a required document is
"missing" when it is not on file and at least 1 business day (24 business hours, team 12/18) has passed since the truck
moved (cls() in apps/super-highway/index.html). One item per TO, like the old missing board. A document the check
marked BAD is a queue item too. Nothing here says shipped or received: those stay NetSuite's.
"""
import html as H, json, os, re


def _load(ctx, rel):
    p = os.path.join(ctx['root'], rel)
    return json.load(open(p, encoding='utf8')) if os.path.exists(p) else None


def _strip(v):
    """Drop None values (the copied page code treats missing and null alike) to keep the feed small."""
    if isinstance(v, dict): return {k: _strip(x) for k, x in v.items() if x is not None and k != '_h'}
    if isinstance(v, list): return [_strip(x) for x in v]
    return v


def _rules(page):
    """The old page's 'Sources and rules' text (viewSrc), copied by script: [{'title', 'items': [{'h', 't'}]}]."""
    i = page.find('function viewSrc(){'); j = page.find('\nfunction render(){', i)
    if i < 0 or j < 0: return []
    src = page[i:j]
    out = []
    for title, body in re.findall(r'<h2>([^<]+)</h2><ul class="rules small">(.*?)</ul>', src, re.S):
        items = []
        for li in re.findall(r'<li>(.*?)</li>', body, re.S):
            li = re.sub(r'\$\{D\.windowDays\|\|30\}', '30', li)
            li = re.sub(r"\$\{esc\(\(S\.owlery\|\|\{\}\)\.label\|\|''\)\}", '{owlery}', li)
            m = re.match(r'\s*<b>([^<]+)</b>\s*(.*)', li, re.S)
            h, t = (m.group(1).rstrip(':'), m.group(2)) if m else (None, li)
            items.append({'h': h, 't': H.unescape(re.sub(r'<[^>]+>', '', t)).strip()})
        out.append({'title': title, 'items': items})
    return out


def _consts(page):
    """Rule constants, read from the page text (never retyped)."""
    def grab(pat):
        m = re.search(pat, page); return m.group(1) if m else None
    return {'slots': json.loads(grab(r"const SLOTS = (\[[^\]]*\])").replace("'", '"')),
            'slotsNote': grab(r"const SLOTS = \[[^\]]*\];\s*// (.*)"),
            'alwaysCc': json.loads(grab(r"const ALWAYS_CC = (\[[^\]]*\])").replace("'", '"')),
            'notSite': grab(r"const NOTSITE=/(.*?)/i;"),
            'notSiteNote': grab(r"const NOTSITE=/.*?/i; /\* (.*?) \*/"),
            'sla': grab(r"// SLA: ([^\n]*)"),
            'archive': ' '.join(re.findall(r"^// ((?:Archive|A closed).*)$", page, re.M)),
            'readyRule': grab(r"^// (ready = [^\n]*)"),
            'draftRule': grab(r"// (Derek 12/7: one button per site[^\n]*)"),
            'exceptionRule': grab(r"// (Exception email in Sam's structure[^\n]*)")}


def build(ctx):
    root, date = ctx['root'], ctx['date']
    shw, src = None, 'apps/super-highway/shw.json'
    try:
        shw = ctx['pull'].load('shw.board', date); src = 'pull shw.board'
    except Exception:
        shw = None
    if not isinstance(shw, dict) or not shw.get('docsets'):
        shw, src = None, 'apps/super-highway/shw.json'
    if not shw:
        shw = _load(ctx, 'apps/super-highway/shw.json')
    if not shw:
        return {'data': {'missing': 'Super Highway board data (shw.json) not pulled yet'}, 'queue': [], 'sources': {'Super Highway': None}}
    page = open(os.path.join(root, 'apps/super-highway/index.html'), encoding='utf8').read()
    outreach, oasof = shw.get('outreach') or {}, shw['asof']
    newer = _load(ctx, 'state/super_highway/outreach.json')
    if newer and newer.get('sites'):
        outreach = newer
        oasof = max([v.get('last_touch') or '' for v in newer['sites'].values()] + [shw['asof']])
    drafts = _load(ctx, 'state/super_highway/drafts.json') or shw.get('drafts') or {}
    keep = ('asof', 'windowDays', 'docsets', 'upcoming', 'siteCodes', 'folders', 'docLog', 'driveFolder', 'src', 'docCheck', 'nsAsof')
    data = {k: _strip(shw.get(k)) for k in keep}
    data.update({'outreach': outreach, 'outreachAsof': oasof, 'drafts': drafts, 'from': src,
                 'rules': _rules(page), 'consts': _consts(page)})

    # queue: the old page's rule with its defaults (window 30 days, scope lanes only)
    tos, T = ctx['tos'], ctx['T']
    asof = shw['asof']
    import datetime as dt
    A = dt.date.fromisoformat(asof)
    in_win = lambda x: not x.get('due') or (A - dt.date.fromisoformat(x['due'][:10])).days <= 30
    sites = outreach.get('sites') or {}
    code = lambda loc: (shw.get('siteCodes') or {}).get(loc) or re.sub(r'[^A-Z]', '', loc.upper())
    md = lambda v: f"{int(v[5:7])}/{int(v[8:10])}" if v and len(v) >= 10 else ''
    slug = lambda s: re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', str(s).lower()))
    Q = []
    for t in shw.get('docsets') or []:
        if not t.get('scope'): continue
        miss = [x for x in t['slots'] if x.get('required') and in_win(x) and not x.get('have') and (x.get('open') or 0) >= 1]
        known = t['to'] in tos
        base = {'kind': 'to', 'obj': t['to']} if known else {'kind': 'other', 'obj': t['to'], 'go': 'shto-' + slug(t['to'])}
        if miss:
            o = max(x.get('open') or 0 for x in miss)
            x0 = sorted(miss, key=lambda x: -(x.get('open') or 0))[0]
            locs = sorted({x['loc'] for x in miss})
            asks = []
            for loc in locs:
                s = sites.get(code(loc)) or {}
                req = {(r.get('to'), (r.get('doc') or '').upper()) for r in s.get('requested') or []}
                mine = [x for x in miss if x['loc'] == loc]
                if s.get('open') and s.get('thread_id') and all((t['to'], x['slot'].upper()) in req for x in mine):
                    f = max((s.get('touches') or 1) - 1, 0)
                    asks.append(f"Requested in the {loc} thread" + (f" (sent {md(s.get('first_sent'))})" if s.get('first_sent') else '') + (f", {f} follow-up{'s' if f != 1 else ''}" if f else '')
                                + ('; follow-ups stopped, decide next step' if f >= 3 else ''))
                elif s.get('open') and s.get('thread_id'):
                    asks.append(f'Add it to the open {loc} thread (follow-up draft on the site)')
                elif s.get('to'):
                    asks.append(f'Request it from {loc} (draft on the site)')
                else:
                    asks.append(f'No {loc} contact on file: find one, then request')
            what = ' + '.join(x['slot'].lower() for x in miss)
            Q.append({**base, 'group': 'paperwork', 'sev': min(64, 50 + o),
                      'title': f"{t['to']}: {what} missing, {o} bd",
                      'why': f"Expected from {', '.join(locs)} · truck {'left' if x0.get('event') == 'departed' else 'arrived'} {md(x0.get('due'))} ({x0.get('dueSrc', '')}) · paperwork as of {md(asof)}",
                      'act': '; '.join(asks)})
        bad = [f for f in (t.get('recon') or {}).get('flags', []) if f.get('v') == 'BAD']
        if bad:
            f = bad[0]
            Q.append({**base, 'group': 'paperwork', 'sev': 58, 'title': f"{t['to']}: bad {f.get('slot', 'document').lower()} on file",
                      'why': f"{f.get('doc', '')}: {f.get('why', '')}"[:220], 'act': 'Open the TO and send the site the correction draft'})
    return {'data': data, 'queue': Q, 'sources': {'Super Highway': asof}}
