#!/usr/bin/env python3
"""The one pull layer. Every app reads external data through this file; no app keeps its own query or copy.

The connectors (NetSuite MCP, Owlery MCP, Gmail, Drive) are called by the agent, not by Python. So a pull is three steps:
  1. python3 shared/pull.py plan <id> [--date D] [--set k=v ...]   -> prints the exact tool + arguments to call
  2. call that tool (NetSuite: MCP connector only, one call at a time; Too Many Requests -> wait 45 s, retry)
  3. python3 shared/pull.py save <id> <result file> [--date D] [--page N]
     -> writes state/pulls/<D>/<id>.json (rows) + updates state/pulls/<D>/_manifest.json (rows, sha256, pulled_at, gate)
     The result file is the tool's own output saved to disk (tool-results file, or the JSON the connector returned):
     never retype a result.
Then any app:  from shared.pull import load;  rows = load('ns.to_headers', '2026-12-21')
  python3 shared/pull.py check --app inventory-movement-v1 [--date D]   exit 1 if a pull the app needs is missing or under its row gate
  python3 shared/pull.py export <id> <path> [--date D] [--as data|rows|raw]   file a legacy script expects ({"data":[..]} for nsload)
  python3 shared/pull.py list
"""
import json, os, re, sys, hashlib, datetime as dt, csv, io

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = json.load(open(os.path.join(ROOT, 'shared/sources.json')))['pulls']
QDIR = os.path.join(ROOT, 'shared/queries/netsuite')


def today_ct():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo('America/Chicago')).date().isoformat()
    except Exception:
        return dt.date.today().isoformat()


def pdir(date):
    return os.path.join(ROOT, 'state/pulls', date)


def render(text, date, sets):
    d = dt.date.fromisoformat(date)
    mon = d - dt.timedelta(days=d.weekday() + 7)  # Monday of last week (fli KPI)
    env = {'today': date, 'monday': mon.isoformat(), 'saturday': (mon + dt.timedelta(days=5)).isoformat()}
    env.update(sets)
    def sub(m):
        k = m.group(1)
        mm = re.fullmatch(r'today([+-])(\d+)', k)
        if mm:
            n = int(mm.group(2)) * (1 if mm.group(1) == '+' else -1)
            return (d + dt.timedelta(days=n)).isoformat()
        if k not in env:
            raise SystemExit(f'missing parameter {{{k}}}: pass --set {k}=...')
        return str(env[k])
    return re.sub(r'\{([a-z_]+(?:[+-]\d+)?)\}', sub, text)


def sql_for(pid, date, sets):
    s = SRC[pid]
    if s.get('sql'):
        q = s['sql']
    elif s.get('query'):
        q = '\n'.join(l for l in open(os.path.join(QDIR, s['query'] + '.sql')).read().splitlines() if not l.startswith('--'))
    else:
        raise SystemExit(f'{pid}: no query in the repo yet ({s.get("status", "")})')
    for a, b in s.get('rewrite', {}).items():  # e.g. widen a window to a computed parameter
        q = q.replace(a, b)
    params = dict(s.get('params', {}))
    params.update(sets)
    for k, v in list(params.items()):
        if isinstance(v, str) and v.startswith('<'):
            if k not in sets:
                raise SystemExit(f'{pid}: pass --set {k}=... ({v})')
        q = q.replace('{' + k + '}', render(str(params[k]), date, sets) if not str(params[k]).startswith('<') else str(sets[k]))
    if s.get('add_select'):
        q = re.sub(r'^SELECT ', 'SELECT ' + s['add_select'] + ', ', q.strip(), count=1)
    if s.get('pad'):  # forces a large result into a tool-results file so it is never retyped (pipeline learnings 12/11)
        q = re.sub(r'\sFROM\s', f", RPAD('x',{s['pad']},'x') AS pad FROM ", q, count=1) if 'AS pad' not in q else q
    return render(q, date, sets).strip()


def plan(pid, date, sets):
    s = SRC[pid]
    if s['system'] == 'netsuite' and 'SuiteQL' in s['tool']:
        args = {'sqlQuery': sql_for(pid, date, sets), 'description': f'{pid} {date}'}
        if s.get('paged'):
            args.update(pageSize=1000, pageIndex=0)
        return {'tool': s['tool'], 'args': args, 'then': 'page through numberOfPages; save each page with --page N'}
    args = json.loads(render(json.dumps(s.get('args', {})), date, sets))
    out = {'tool': s['tool'], 'args': args}
    if s.get('attachment'):
        out['attachment'] = render(s['attachment'], date, sets)
    return out


# ---------- normalizing whatever the connector returned ----------
def _rows_from(obj):
    """Find the row list in a connector result: {data:[..]}, {results:[..]}, MCP text wrappers, or a bare list."""
    if isinstance(obj, list):
        if obj and all(isinstance(x, dict) and x.get('type') == 'text' and 'text' in x for x in obj):
            for x in obj:
                r = _rows_from(_maybe_json(x['text']))
                if r is not None:
                    return r
            return None
        return obj
    if isinstance(obj, dict):
        for k in ('data', 'rows', 'results', 'loads', 'items', 'records', 'threads'):
            if isinstance(obj.get(k), list):
                return obj[k]
        if isinstance(obj.get('data'), dict):  # Owlery: {status, data:{totalCount, loads:[..]}}
            r = _rows_from(obj['data'])
            if r is not None:
                return r
        for k in ('content', 'result', 'structuredContent'):
            if k in obj:
                r = _rows_from(obj[k])
                if r is not None:
                    return r
        if 'fileContent' in obj:
            return obj
        if 'text' in obj:
            return _rows_from(_maybe_json(obj['text']))
    return None


def _maybe_json(t):
    try:
        return json.loads(t)
    except Exception:
        return t


def normalize(pid, path):
    s = SRC[pid]
    raw = open(path, 'rb').read()
    fmt = s.get('format', 'json')
    if fmt == 'csv':
        txt = raw.decode('utf-8-sig')
        j = _maybe_json(txt)
        if isinstance(j, dict) and 'fileContent' in j:
            txt = j['fileContent']
        rows = list(csv.DictReader(io.StringIO(txt)))
        return rows, {'raw_text': txt}
    if fmt == 'drive_text':
        j = _maybe_json(raw.decode('utf8'))
        return [j] if isinstance(j, dict) else [{'fileContent': j}], {}
    j = json.loads(raw.decode('utf8'))
    rows = _rows_from(j)
    if rows is None:
        raise SystemExit(f'{pid}: no row list found in {path}')
    jj = j['data'] if isinstance(j, dict) and isinstance(j.get('data'), dict) else j
    meta = {k: jj[k] for k in ('totalResults', 'numberOfPages', 'totalCount') if isinstance(jj, dict) and k in jj}
    rows = [{k: v for k, v in r.items() if k != 'pad'} if isinstance(r, dict) else r for r in rows]
    return rows, meta


def save(pid, path, date, page=None):
    rows, meta = normalize(pid, path)
    os.makedirs(pdir(date), exist_ok=True)
    out = os.path.join(pdir(date), pid + '.json')
    if page and page > 0 and os.path.exists(out):
        rows = json.load(open(out))['rows'] + rows
    rec = {'id': pid, 'date': date, 'pulled_at': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'rows': rows}
    rec.update({k: v for k, v in meta.items() if k != 'raw_text'})
    json.dump(rec, open(out, 'w'), ensure_ascii=False)
    if 'raw_text' in meta:
        open(os.path.join(pdir(date), pid + '.csv'), 'w', encoding='utf8').write(meta['raw_text'])
    man_p = os.path.join(pdir(date), '_manifest.json')
    man = json.load(open(man_p)) if os.path.exists(man_p) else {}
    n = len(rows)
    tot = meta.get('totalResults') or meta.get('totalCount')
    man[pid] = {'rows': n, 'expected': tot, 'sha256': hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(),
                'pulled_at': rec['pulled_at'], 'gate': 'ok' if n >= SRC[pid].get('min_rows', 0) and (tot is None or n >= tot) else 'partial'}
    json.dump(man, open(man_p, 'w'), indent=1, sort_keys=True)
    print(f'{pid}: {n} rows' + (f' of {tot}' if tot else '') + f" -> {os.path.relpath(out, ROOT)} [{man[pid]['gate']}]")
    return man[pid]


def load(pid, date=None, allow_partial=False):
    """Rows for a pull. Raises if missing or partial (an app must never build on a partial pull)."""
    date = date or today_ct()
    p = os.path.join(pdir(date), pid + '.json')
    if not os.path.exists(p):
        raise FileNotFoundError(f'pull {pid} for {date} not saved: run shared/pull.py plan/save')
    man = json.load(open(os.path.join(pdir(date), '_manifest.json')))
    if man.get(pid, {}).get('gate') != 'ok' and not allow_partial:
        raise RuntimeError(f'pull {pid} for {date} is partial: {man.get(pid)}')
    return json.load(open(p))['rows']


def check(app, date):
    apps = json.load(open(os.path.join(ROOT, 'apps/apps.json')))['apps']
    need = apps[app]['pulls'] if app else list(SRC)
    man_p = os.path.join(pdir(date), '_manifest.json')
    man = json.load(open(man_p)) if os.path.exists(man_p) else {}
    bad = [p for p in need if man.get(p, {}).get('gate') != 'ok']
    for p in need:
        print(f"{'ok ' if p not in bad else 'MISSING' if p not in man else 'PARTIAL'} {p} {man.get(p, {}).get('rows', '')}")
    return 1 if bad else 0


def main(a):
    def opt(name, default=None):
        return a[a.index(name) + 1] if name in a else default
    date = opt('--date', today_ct())
    sets = dict(x.split('=', 1) for i, x in enumerate(a) if i and a[i - 1] == '--set')
    cmd = a[0] if a else 'list'
    if cmd == 'list':
        for k, v in SRC.items():
            print(f"{k:24} {v['system']:9} {v.get('query') or v.get('args', {}).get('searchId') or v['tool']}")
    elif cmd == 'plan':
        print(json.dumps(plan(a[1], date, sets), indent=1))
    elif cmd == 'save':
        save(a[1], a[2], date, int(opt('--page', 0)))
    elif cmd == 'check':
        sys.exit(check(opt('--app'), date))
    elif cmd == 'export':
        rows = load(a[1], date, allow_partial='--partial' in a)
        how = opt('--as', 'data')
        if how == 'raw' and os.path.exists(os.path.join(pdir(date), a[1] + '.csv')):
            open(a[2], 'w').write(open(os.path.join(pdir(date), a[1] + '.csv')).read())
        else:
            json.dump({'data': rows} if how == 'data' else rows, open(a[2], 'w'), ensure_ascii=False)
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
