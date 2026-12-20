"""PRE Ops module `backend`: Rules, Audit and Backend (IMD v1/v2 tabs 'rules', 'audit', 'clean').

The old page's logic is verified, so it is not retyped: a headless browser opens the refreshed IMD v1 build
(ctx['imd']/index.html, same day's data) and runs its own functions (cleanup, rulesTab, auditTab, cleanTab, runLogHTML,
RULES helpers). Their output is saved as data. Everything else is read by script from files already in the repo:
patch markers in the old pages (what changed, who, why), pre/claude/derek_comments_log.md, the IMD build report,
shared/sources.json + state/pulls/<date>/_manifest.json (freshness per pull), the v2 feed registry and as-of dates.
Never calls a connector.
"""
import glob, json, os, re, subprocess, tempfile

NODE = r"""
const { chromium } = require('playwright'); const http = require('http'), fs = require('fs'), path = require('path');
const out = process.argv[2];
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0].split('#')[0]); const p = path.join(out, u === '/' ? 'index.html' : u);
  fs.readFile(p, (e, b) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, {'content-type': p.endsWith('.html') ? 'text/html' : 'application/octet-stream'}); r.end(b); } }); });
srv.listen(0, async () => {
  let b; const errs = [];
  try {
    const port = srv.address().port; b = await chromium.launch(); const p = await b.newPage();
    await p.route(u => !u.href.startsWith('http://localhost'), r => r.abort());
    p.on('pageerror', e => errs.push(e.message));
    await p.goto(`http://localhost:${port}/`); await p.waitForFunction(() => typeof S !== 'undefined' && S.M, null, {timeout: 60000});
    const r = await p.evaluate(() => {
      const txt = el => { const c = el.cloneNode(true); c.querySelectorAll('input').forEach(i => i.replaceWith(document.createTextNode(i.type === 'checkbox' ? (i.checked ? 'yes' : 'no') : (i.value || '')))); return c.textContent.replace(/\s+/g, ' ').trim(); };
      const parse = html => { const d = document.createElement('div'); d.innerHTML = html; const out = []; let cur = {h: '', items: []}; out.push(cur);
        for (const el of d.children) {
          if (/^H[1-4]$/.test(el.tagName)) { cur = {h: txt(el), items: []}; out.push(cur); continue; }
          const tbs = el.tagName === 'TABLE' ? [el] : [...el.querySelectorAll('table')];
          if (tbs.length) { for (const t of tbs) cur.items.push({t: 'table', head: [...t.querySelectorAll('thead th')].map(txt), rows: [...t.querySelectorAll('tbody tr')].map(tr => [...tr.cells].map(txt))}); continue; }
          if (el.tagName === 'PRE') { cur.items.push({t: 'pre', text: el.textContent}); continue; }
          const s = txt(el); if (s) cur.items.push({t: 'p', text: s});
        }
        return out.filter(x => x.h || x.items.length); };
      // The 12/20 refresh cut NSD dates to 10 characters ('Dec 8, 202'); the old page compares them as text, so its run log reads
      // trucks late. Same repair as the scorecard module (month and day kept, year nearest the as-of date), then the model is rebuilt.
      const raw = {cleanup: cleanup(S.M).map(c => c.L.id + '|' + c.act), runLog: parse(runLogHTML(S.M))};
      const MON = {Jan: 1, Feb: 2, Mar: 3, Apr: 4, May: 5, Jun: 6, Jul: 7, Aug: 8, Sep: 9, Oct: 10, Nov: 11, Dec: 12};
      const T0 = S.today, Ty = +T0.slice(0, 4), dnum = i => Date.UTC(+i.slice(0, 4), +i.slice(5, 7) - 1, +i.slice(8, 10)) / 864e5;
      const pad = n => String(n).padStart(2, '0'); let repaired = 0;
      const fixD = v => { if (typeof v !== 'string') return v; const m = /^([A-Z][a-z]{2})\s+(\d{1,2}),?\s*(\d{0,4})/.exec(v); if (!m || !MON[m[1]] || m[3].length === 4) return v;
        const c = [Ty - 1, Ty, Ty + 1].filter(Y => String(Y).startsWith(m[3])).map(Y => Y + '-' + pad(MON[m[1]]) + '-' + pad(+m[2]));
        if (!c.length) return v; repaired++; return c.sort((a, b) => Math.abs(dnum(a) - dnum(T0)) - Math.abs(dnum(b) - dnum(T0)))[0]; };
      for (const d of Object.values(NSD)) { for (const f of ['owl', 'dd', 'ship', 'drop']) if (d[f]) d[f] = fixD(d[f]);
        for (const L of [d.ifs || [], d.irs || []]) for (const x of L) { x[1] = fixD(x[1]); x[2] = fixD(x[2]); } }
      if (repaired) S.M = buildModel(SNAP.csv, S.today);
      const C = cleanup(S.M), M = S.M;
      const dc = id => (typeof dirCap === 'function' && dirCap(id)) || {};
      return {
        sub: (document.getElementById('sub') || {}).textContent || '',
        today: S.today, openLoads: M.loads.filter(L => L.status !== 'Delivered' && !/^NB-/.test(L.id)).length, loads: M.loads.length,
        consts: {TIGHT, NS_LATE, minHeavy: minHeavy(), relMult: relMult(), window: RULES.window, slaFallbackDays: EXT.slaFallbackDays, goal: RULES.goal},
        prio: typeof PRIO !== 'undefined' ? PRIO : null,
        wh: RULES.wh.map(w => ({id: w.id, label: w.label, show: showWh(w), capIn: dc(w.id).in ?? null, capOut: dc(w.id).out ?? null, cap: capOf(w.id), outside: S.ovr.outside[w.id] ?? null, match: String(w.re)})),
        runs: Object.keys(RULES.runs).map(k => ({k, coman: RULES.runs[k].coman, comanLabel: whLabel(RULES.runs[k].coman), build: buildOf(k), sla: dropDead(k), slaNote: slaNote(k), fallback: !!slaIsFallback(k), plan: planLoaded(k) ? 'yes' : matPlan(k) ? 'totals' : 'no'})),
        untagged: RULES.untagged || [],
        rulesTab: parse(rulesTab(M)), auditTab: parse(auditTab(M)), cleanTab: parse(cleanTab(M, C)), runLog: parse(runLogHTML(M)),
        tosMissing: M.tosMissing,
        cleanup: C.map(c => ({id: c.L.id, run: c.L.run, st: c.L.status, tos: c.L.tos || [], ns: c.nsS, why: c.reason, act: c.act, key: c.key,
          pu: c.L.p0.d || null, dr: c.L.dN.d || null, from: c.L.p0.loc || null, to: c.L.dN.loc || null, ext: c.L.ext || null, broker: c.L.broker || null, pal: c.L.pal || null})),
        csv: ['Load,Run,TMS status,Pickup,Drop,From,To,Why,Action'].concat(C.map(c => [c.L.id, c.L.run, c.L.status, c.L.p0.d, c.L.dN.d, c.L.p0.loc, c.L.dN.loc, c.reason, c.act].map(x => '"' + String(x == null ? '' : x).replace(/"/g, '""') + '"').join(','))).join('\n'),
        tnote: typeof TNOTE !== 'undefined' ? TNOTE : null,
        runlog: typeof RUNLOG !== 'undefined' ? RUNLOG : null,
        repaired, raw,
      };
    });
    r.errs = errs; console.log(JSON.stringify(r));
  } catch (e) { console.log(JSON.stringify({fail: String(e && e.message || e), errs})); }
  if (b) await b.close(); srv.close();
});
"""

NOTE_JS = r"""const s = require('fs').readFileSync(process.argv[2], 'utf8'); const i = s.indexOf('const NOTE = {'); const j = s.indexOf('};', i);
console.log(JSON.stringify(i < 0 ? null : Function('return ' + s.slice(i + 'const NOTE = '.length, j + 1))()));"""

# PRE Ops' own queue rules (apps/ops/build.py). The anchors are checked by checks/backend.py: if build.py changes, the
# check fails until this text is updated, so the plain words never drift from the code.
APP_RULES = [
    ('Shipped and received', 'A TO counts as shipped or received only when NetSuite shows it: status Received or Closed, or an IF/IR document. Owlery, UNIS, Summit, ASMB and email signals show progress and raise queue items; they never count as coverage.', 'Only NetSuite counts as shipped or received'),
    ('Live run', 'A run is live from its build date until 3 days after it. Older runs drop out of the queue.', "r['days'] >= -3"),
    ('Run at risk', 'A live run with any TO still pending fulfillment on or after its ship date. Rank 90, minus 2 for each day left before the materials drop-dead date. Material totals on the run are shown for information only and never raise an alert.', "q(90 - max(r['dd_days'], 0) * 2"),
    ('UNIS shipped, no IF', 'UNIS says the DN shipped but the TO is still pending fulfillment in NetSuite: post the item fulfillment. Rank 70.', "q(70 + boost"),
    ('Delivered, no IR', 'The close-out tracker shows the truck delivered and NetSuite has no IR (or no IF/IR) yet. Rank 50 plus one per day waiting, capped at 30 days.', "q(50 + boost + min(c['days'], 30)"),
    ('No truck booked', 'A TO pending fulfillment ships within 5 days and has no Owlery load. Rank 55, minus 2 per day until the ship date.', "q(55 + boost - days(x['ship']) * 2"),
    ('Pickup missed', 'A TO pending fulfillment has a load whose scheduled pickup passed 1 to 21 days ago with no actual pickup, and the load is not delivered, invoiced or cancelled. Rank 65.', "-21 <= days(ps) < 0"),
    ('Feeds a live run', 'Every TO item above ranks 15 higher when the TO feeds a live run.', "boost = 15 if run_of.get(t) in live_runs else 0"),
    ('Shared trucks', 'A TO split between two runs counts only its split share on each run (EXT.split).', "split.get(t, {}).get(rid)"),
    ('TMS clean-up', 'Owlery loads that disagree with NetSuite, and loads dated in the last 30 days that never moved or never closed, are each a queue item (group Other) for editors until someone marks them fixed; older ones are one roll-up item. A load marked fixed that Owlery still shows open on a later refresh comes back.', None),
    ('Stale sources', 'A source more than 3 days old, a pull that failed its row gate, or a module feed that failed to build is a queue item (group Other).', None),
    ('Rank bands', '85 and up: a run is at risk now. 65 to 84: act today. 50 to 64: this week. Under 50: watch.', None),
    ('Stale data', 'Every source carries its as-of date. Anything older than today is shown with its date, never passed off as today.', None),
]

MARK = re.compile(r'/\*\s*([A-Z][A-Z0-9_]+):start\s*\((.*?)\)\s*(?:\*/)?', re.S)
WHO = re.compile(r'^\s*((?:[A-Z][a-z]+)(?: via [A-Z][a-z]+)?) (\d{1,2}/\d{1,2})(?: (\d{1,2}:\d{2}))?:\s*(.*)$', re.S)


def node(script, *args, timeout=180):
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f:
        f.write(script); js = f.name
    try:
        r = subprocess.run(['node', js, *args], capture_output=True, text=True, timeout=timeout)
        return json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {'fail': (r.stderr or 'no output')[-600:]}
    except Exception as e:
        return {'fail': repr(e)}
    finally:
        os.unlink(js)


def changes(path, src):
    """Patch markers in an old page: /* NAME:start (Who m/d hh:mm: why) */ -> one audit row each."""
    if not os.path.exists(path): return []
    out = []
    for name, body in MARK.findall(open(path, encoding='utf8').read()):
        body = ' '.join(body.split())
        m = WHO.match(body)
        out.append({'name': name, 'src': src, 'who': m.group(1) if m else None, 'when': m.group(2) if m else None,
                    'time': m.group(3) if m else None, 'why': m.group(4) if m else body})
    return out


def comments_log(path):
    """pre/claude/derek_comments_log.md: '## Day m/d' sections with '| # | comment | rule | implemented | open |' rows."""
    if not os.path.exists(path): return []
    rows, day = [], None
    for ln in open(path, encoding='utf8'):
        if ln.startswith('## '): day = ln[3:].strip(); continue
        if not ln.startswith('|') or re.match(r'^\|\s*-', ln) or re.match(r'^\|\s*#\s*\|', ln): continue
        c = [x.strip() for x in ln.strip().strip('|').split('|')]
        if len(c) >= 3 and re.match(r'^\d+$', c[0]):
            rows.append({'day': day, 'n': int(c[0]), 'comment': c[1], 'rule': c[2], 'impl': c[3] if len(c) > 3 else '', 'open': c[4] if len(c) > 4 else ''})
    return rows


def pulls(root, date):
    src = json.load(open(os.path.join(root, 'shared/sources.json')))['pulls']
    apps = json.load(open(os.path.join(root, 'apps/apps.json')))['apps']
    used = {}
    for a, v in apps.items():
        for p in v.get('pulls') or []: used.setdefault(p, []).append(v.get('tab') or a)
    days = sorted(os.path.basename(d) for d in glob.glob(os.path.join(root, 'state/pulls/????-??-??')))
    man = {d: json.load(open(os.path.join(root, 'state/pulls', d, '_manifest.json'))) for d in days
           if os.path.exists(os.path.join(root, 'state/pulls', d, '_manifest.json'))}
    out = []
    for pid, s in src.items():
        cur = (man.get(date) or {}).get(pid)
        prev = next(({'date': d, 'rows': man[d][pid].get('rows'), 'at': man[d][pid].get('pulled_at')} for d in reversed(days) if d < date and pid in man.get(d, {})), None)
        out.append({'id': pid, 'system': s.get('system'), 'note': s.get('note') or s.get('status'), 'min': s.get('min_rows'), 'apps': used.get(pid, []),
                    'cur': cur and {'at': cur.get('pulled_at'), 'rows': cur.get('rows'), 'exp': cur.get('expected'), 'gate': cur.get('gate')}, 'prev': prev})
    return out


def v2info(v2):
    reg = json.load(open(os.path.join(v2, 'data/_registry.json'))).get('feeds', {}) if os.path.exists(os.path.join(v2, 'data/_registry.json')) else {}
    man = json.load(open(os.path.join(v2, 'data/_manifest.json'))) if os.path.exists(os.path.join(v2, 'data/_manifest.json')) else {}
    rows = []
    for name, r in reg.items():
        f = os.path.join(v2, 'data', name + '.json'); asof = None
        if os.path.exists(f):
            try:
                d = json.load(open(f))
                if isinstance(d, dict):
                    asof = d.get('asof') or d.get('today') or d.get('docsAsof') or d.get('built')
                elif isinstance(d, str) and re.search(r'\d', d): asof = d
            except Exception: asof = None
        rows.append({'feed': name, 'status': r.get('status'), 'source': r.get('source'), 'asof': str(asof) if asof else None, 'file': os.path.exists(f)})
    return {'build': man.get('build'), 'feeds': rows}


def build(ctx):
    root, date, imd = ctx['root'], ctx['date'], ctx['imd']
    page = os.path.join(imd, 'index.html')
    old = node(NODE, os.path.abspath(imd))
    note = node(NOTE_JS, page, timeout=30)
    report = json.load(open(os.path.join(imd, 'build_report.json'))) if os.path.exists(os.path.join(imd, 'build_report.json')) else None
    ext = ctx['B'].get('EXT', {})
    data = {
        'asof': date,
        'old': old, 'forecastTerms': note if isinstance(note, dict) and 'fail' not in note else None,
        'appRules': [[a, b] for a, b, _ in APP_RULES],
        'changes': changes(page, 'IMD v1') + [c for c in changes(os.path.join(ctx['v2'], 'index.html'), 'IMD v2')],
        'comments': comments_log(os.path.join(root, 'pre/claude/derek_comments_log.md')),
        'report': report, 'extFeeds': ext.get('feeds') or [], 'extAsof': ext.get('asof'), 'docsAsof': ext.get('docsAsof'), 'owlAsof': ext.get('owlAsof'),
        'pulls': pulls(root, date), 'v2': v2info(ctx['v2']),
    }
    # one change per name: a marker in both pages is listed once, with both sources
    seen = {}
    for c in data['changes']:
        k = (c['name'], c['why'])
        if k in seen: seen[k]['src'] += ', ' + c['src']
        else: seen[k] = c
    data['changes'] = list(seen.values())
    src = {}
    if old.get('fail'): src['Rules & backend (IMD v1 logic)'] = None
    return {'data': data, 'queue': [], 'sources': src}
