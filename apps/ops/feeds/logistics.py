"""PRE Ops module `logistics` (apps/ops/MODULES.md): the co-man logistics checklist, the plan drop box and the
Truck Execution Boards, all inside the run object and the overview.

Everything here is copied by script from the refreshed IMD v1 page (ctx['html']) or read from the repo, never retyped:
  - CHK / CONAME (the checklist per co-man) are parsed out of the page's own JS literal;
  - the auto tags (TOs / DNs / IF / IR "n of m in NetSuite") follow the page's ckAuto() on the same blocks (NS, NSD, EXT);
  - the board list comes from pre/PRODUCTION_RUNS/*/run_state.json and the moved-boards table in
    pre/claude/logistics_tab.md; the encrypted board files x/*.json are copied as ciphertext (nothing is decrypted here,
    no key is read or stored; the browser asks for the key).
Deadlines (not on the old page): each checklist group gets a due date from the PRE Draft timeline (.claude/skills/pre),
so unticked items past due can become queue items in the browser (ticks are shared state, so the queue is client-side).
"""
import datetime as dt, glob, json, os, re, shutil

OLD_BOARD_URL = 'https://claude.ai/artifact/BTHXaTha2T4wqWrq4ZaaLB#logistics'
FREIGHT_DAYS = 10   # PRE Draft duration, Production Freight Execution (business days, ends on the drop-dead date)
IFIR_DAYS = 2       # PRE Draft duration, NetSuite Transfer IF/IR (starts the business day after the drop-dead date)


def js_literal(src):
    """JSON value from a JS object/array literal that uses single-quoted strings and bare keys (CHK, CONAME)."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c in "'\"":
            q, j, buf = c, i + 1, []
            while src[j] != q:
                if src[j] == '\\':
                    j += 1; buf.append({'n': '\n', 't': '\t'}.get(src[j], src[j]))
                else: buf.append(src[j])
                j += 1
            out.append(json.dumps(''.join(buf))); i = j + 1
        elif c.isalpha() or c == '_':
            j = i
            while j < n and (src[j].isalnum() or src[j] in '_$'): j += 1
            word = src[i:j]; k = j
            while k < n and src[k] in ' \t\r\n': k += 1
            out.append(json.dumps(word) if k < n and src[k] == ':' else word); i = j
        else:
            out.append(c); i += 1
    return json.loads(re.sub(r',(\s*[\]}])', r'\1', ''.join(out)))


def grab(html, start):
    """The literal that follows `start` in the page, up to its matching bracket."""
    i = html.index(start) + len(start); depth = 0; q = None; j = i
    while True:
        c = html[j]
        if q:
            if c == '\\': j += 1
            elif c == q: q = None
        elif c in "'\"`": q = c
        elif c in '{[': depth += 1
        elif c in '}]':
            depth -= 1
            if depth == 0: return html[i:j + 1]
        j += 1


def chk_from(html):
    return js_literal(grab(html, 'const CHK=')), js_literal(grab(html, 'const CONAME='))


def ns_code(s):  # the page's nsCode()
    return {'B': 'PF', 'D': 'PR', 'E': 'PR', 'F': 'PR', 'G': 'RC', 'H': 'CL'}.get(s, s)


def ck_auto(B, k, typ):
    """The page's ckAuto(k, type), same blocks, same wording."""
    NS, NSD, EXT = B['NS'], B['NSD'], B.get('EXT', {})
    ext = EXT.get('to', {}) or {}
    tos = [t for t in NSD if (NS.get(t) or {}).get('r') == k]
    if not tos: return None
    if typ == 'tos': return {'ok': True, 't': f"{len(tos)} TO{'s' if len(tos) > 1 else ''} in NetSuite", 'n': len(tos), 'of': len(tos)}

    def has(to):
        d = NSD.get(to) or {}
        if typ == 'if': return len(d.get('ifs') or []) > 0
        if typ == 'ir': return len(d.get('irs') or []) > 0 or ns_code(d.get('s')) in ('RC', 'CL')
        if typ == 'dn': return bool((ext.get(to) or {}).get('dn'))
        return True
    pool = [t for t in tos if (ext.get(t) or {}).get('origin') == 'UNIS'] if typ == 'dn' else tos
    if not pool: return {'ok': True, 't': 'No UNIS trucks', 'n': 0, 'of': 0}
    n = sum(1 for t in pool if has(t))
    a = {'ok': n == len(pool), 't': f"{n} of {len(pool)} in NetSuite" + (' / WISE' if typ == 'dn' else ''), 'n': n, 'of': len(pool),
         'tos': [t for t in pool if not has(t)]}
    return a


def dn_now(B, k, old):
    """Better than the page where it is cheap: the page reads UNIS DNs from EXT.to (a hand-kept list); today's UNIS nightly
    is also on NSD.wh.unis. Same rule, both sources; shown beside the page's own figure when they differ."""
    NS, NSD, ext = B['NS'], B['NSD'], (B.get('EXT', {}).get('to') or {})
    tos = [t for t in NSD if (NS.get(t) or {}).get('r') == k]
    unis = lambda t: ((NSD.get(t) or {}).get('wh') or {}).get('unis') or {}
    pool = [t for t in tos if (ext.get(t) or {}).get('origin') == 'UNIS' or unis(t)]
    if not pool: return None
    has = lambda t: bool((ext.get(t) or {}).get('dn') or unis(t).get('dn'))
    n = sum(1 for t in pool if has(t))
    now = {'ok': n == len(pool), 't': f"{n} of {len(pool)} in NetSuite / WISE", 'tos': [t for t in pool if not has(t)]}
    return now if (now['ok'], now['t']) != (old['ok'], old['t']) else None


def workday(d, n):
    """Excel WORKDAY(d, n): weekends only (the PRE timeline builder uses no holiday list)."""
    step = 1 if n >= 0 else -1; k = 0
    while k < abs(n):
        d += dt.timedelta(days=step)
        if d.weekday() < 5: k += 1
    return d


def prior_workday(d):
    while d.weekday() >= 5: d -= dt.timedelta(days=1)
    return d


def deadlines(drop_dead):
    """PRE Draft timeline backwards from the drop-dead date: before trucks move = freight execution start;
    trucks moving = drop-dead (freight execution due); the IR item = NetSuite IF/IR due."""
    if not drop_dead: return None
    due = prior_workday(dt.date.fromisoformat(drop_dead))
    start = workday(due, -(FREIGHT_DAYS - 1))
    ifir_start = workday(due, 1); ifir_due = workday(ifir_start, IFIR_DAYS - 1)
    return {'before': start.isoformat(), 'moving': due.isoformat(), 'ir': ifir_due.isoformat()}


def tokens(s):
    return re.findall(r'[a-z0-9]+', str(s).lower())


def board_list(ctx):
    """Boards Derek has: newer ones from run_state.json (id, file, runs, phase, placements, rulings, approval),
    older ones moved 12/7 from the logistics_tab.md table (id and run text; their file is found in the browser with the key)."""
    root, runs = ctx['root'], ctx['runs']
    core = [r['id'] for r in runs]

    def by_lt(names):  # run_state runs: match on the LT number only ('LT5100 (assumed tag)' -> 'LT5100 · 12/28')
        out = []
        for nm in names or []:
            m = re.match(r'\s*(LT\d{4})\b', str(nm), re.I)
            if m: out += [c for c in core if tokens(c)[0] == m.group(1).lower() and c not in out]
        return out

    def by_text(txt):  # moved table: a core run matches when every word of its id is in the table's run text
        have = set(tokens(txt)); return [c for c in core if set(tokens(c)) <= have]

    xdir = os.path.join(root, 'apps/inventory-movement-v1/x')
    files = sorted(os.path.basename(p) for p in glob.glob(os.path.join(xdir, '*.json')))
    boards, used = [], set()
    for f in sorted(glob.glob(os.path.join(root, 'pre/PRODUCTION_RUNS/*/run_state.json'))):
        d = json.load(open(f, encoding='utf8'))
        if not d.get('board_run_id'): continue
        fn = os.path.basename(d.get('board_file') or '')
        used.add(fn)
        boards.append({'id': d['board_run_id'], 'file': fn if fn in files else None, 'title': ' + '.join(d.get('runs') or []) or d['board_run_id'],
                       'coman': d.get('co_man'), 'runs': by_lt(d.get('runs')), 'phase': d.get('phase'),
                       'placements': d.get('placements') or {}, 'rulings': d.get('rulings') or [], 'approval': d.get('approval'),
                       'dates': d.get('production_dates') or {}, 'sla': d.get('sla') or {},
                       'src': os.path.relpath(f, root), 'asof': d.get('last_daily_refresh') if isinstance(d.get('last_daily_refresh'), str) else None})
    md = open(os.path.join(root, 'pre/claude/logistics_tab.md'), encoding='utf8').read()
    sec = md[md.index('## Runs moved 12/7'):]; sec = sec[:sec.index('\n## ', 5)]
    for row in re.findall(r'^\| *([a-z0-9-]+) *\| *([^|]+?) *\| *([^|]*?) *\| *([^|]*?) *\|$', sec, re.M):
        rid, run, legacy, state = row
        if rid == 'id' or set(rid) <= set('-'): continue
        boards.append({'id': rid, 'file': None, 'title': run, 'runs': by_text(run), 'phase': 'Moved 12/7: ' + state,
                       'placements': {}, 'rulings': [], 'approval': None, 'src': 'pre/claude/logistics_tab.md'})
    unmapped = [f for f in files if f not in used]
    return boards, unmapped, files


def build(ctx):
    html, B, T = ctx['html'], ctx['B'], ctx['T']
    chk, coname = chk_from(html)
    runs = ctx['runs']
    per = {}
    for r in runs:
        auto = {}
        for typ in sorted({i[3] for g in chk.get(r['coman'], []) for i in g[1] if len(i) > 3 and i[3]}):
            a = ck_auto(B, r['id'], typ)
            if a and typ == 'dn':
                now = dn_now(B, r['id'], a)
                if now: a['now'] = now
            if a: auto[typ] = a
        per[r['id']] = {'coman': r['coman'], 'auto': auto, 'due': deadlines(r.get('dropDead'))}
    boards, unmapped, files = board_list(ctx)
    # ship the ciphertext beside the page so the browser can fetch it as the old page did (x/<file>.json)
    xo = os.path.join(ctx['out'], 'x'); os.makedirs(xo, exist_ok=True)
    for f in files:
        shutil.copyfile(os.path.join(ctx['root'], 'apps/inventory-movement-v1/x', f), os.path.join(xo, f))
    owners = {}
    for t, x in B['NS'].items():  # the page's homeOwners(): open TOs (PF/PR) per employee, for the board's TO header question
        if x and x.get('e') and x.get('s') in ('PF', 'PR'): owners[x['e']] = owners.get(x['e'], 0) + 1
    m = re.search(r'const NSASOF\s*=\s*"([^"]*)"', html)  # the page's NSASOF, as homeOwners() passes it
    data = {'asof': ctx['date'], 'chk': chk, 'coname': coname, 'runs': per, 'boards': boards, 'unmapped': unmapped, 'files': files,
            'owners': {'asof': m.group(1) if m else ctx['date'], 'open': owners}, 'oldBoardUrl': OLD_BOARD_URL,
            'rule': {'freightDays': FREIGHT_DAYS, 'ifirDays': IFIR_DAYS}}
    return {'data': data, 'queue': [], 'sources': {}}
