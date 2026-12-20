#!/usr/bin/env python3
"""PRE Ops (one app, apps/ops/DESIGN.md): join every source into one record per TO, roll runs, sites and people up from
those records, and rank one work queue. Reads the guarded IMD v1 build (its refreshed blocks) and the shared pulls; never
reads a connector itself and never publishes.

  python3 apps/ops/build.py --date 2026-12-20 --imd out/imd-v1 --out out/ops

Rules kept from the standing rules: nothing counts as shipped or received unless NetSuite shows it (status or IF/IR);
a warehouse or Owlery signal without the NetSuite document is a queue item, never coverage.
"""
import argparse, collections, glob, datetime as dt, html as H, json, os, re, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from shared import pull

STATUS = {'PF': 'Pending fulfillment', 'PR': 'Pending receipt', 'RC': 'Received', 'CL': 'Closed', 'A': 'Pending approval'}


def blocks(html):
    dec = json.JSONDecoder(); out = {}
    for n in ('NS', 'NSD', 'DOCK', 'TRK', 'OWLAPI', 'OWNERS_TBL', 'EXT', 'BASE'):
        i = html.find('const %s = ' % n)
        if i >= 0:
            out[n] = dec.raw_decode(html, i + len('const %s = ' % n))[0]
    i = html.find('const RULES = '); k = html.find('runs:', i); e = html.find('\n  }', k)
    out['RUNS'] = {m[0]: {'coman': m[1], 'build': m[2], 'dropDead': m[3]} for m in re.findall(
        r"'([^']+)'\s*:\s*\{coman:'([^']*)',build:'([^']*)',dropDead:'([^']*)'\}", html[k:e])}
    return out


def mdy(v):
    if not v: return None
    m, d, y = v.split(' ')[0].split('/'); return dt.date(int(y), int(m), int(d)).isoformat()


def iso(v):
    """ISO date from '2026-12-18', '12/18/2026' or 'Dec 16, 2026'; None when it cannot be read (never guessed)."""
    if not v or not isinstance(v, str): return None
    if re.match(r'\d{4}-\d{2}-\d{2}', v): return v[:10]
    if re.match(r'\d{1,2}/\d{1,2}/\d{4}', v): return mdy(v)
    return owl_date(v)


def owl_date(v):
    """'Dec 10, 2026, 14:00 EST' -> '2026-12-10'"""
    if not v: return None
    if re.match(r'\d{4}-\d{2}-\d{2}', v): return v[:10]  # IMD build now passes Chicago ISO (shared.adapters.ct)
    try: return dt.datetime.strptime(' '.join(v.replace(',', '').split()[:3]), '%b %d %Y').date().isoformat()
    except ValueError: return None


def main(a):
    today = a.date; T = dt.date.fromisoformat(today)
    days = lambda d: (dt.date.fromisoformat(d) - T).days
    html = open(os.path.join(a.imd, 'index.html'), encoding='utf8').read(); B = blocks(html)
    hdr = {r['tranid']: r for r in pull.load('ns.to_headers', today)}
    lines = collections.defaultdict(list)
    for r in pull.load('ns.to_lines', today):
        if r['quantity'] > 0:
            lines[r['tranid']].append([r['item_name'].replace(' (Parent)', ''), r['quantity'], r['quantityshiprecv'] or 0])
    docs = collections.defaultdict(list)
    for r in pull.load('ns.ifir_docs', today):
        m = re.search(r'#(\S+)$', r.get('from_to') or '')
        if m: docs[m.group(1)].append({'id': r['tranid'], 'type': 'IF' if r['type'] == 'ItemShip' else 'IR', 'date': mdy(r['trandate'])})
    shipf = os.path.join(a.imd, f'ship_{today}.json')
    ship = json.load(open(shipf)) if os.path.exists(shipf) else {}
    dock = collections.defaultdict(list)
    for r in B['DOCK']['rows']:
        dock[r['id']].append(r)
    backlog = {r[0]: {'since': mdy(r[1]), 'days': r[2]} for r in B['TRK']['B']}
    loads = B['OWLAPI']['loads']; extdocs = B['EXT'].get('docs', {})

    lane = {r['tranid']: r for r in pull.load('ns.dock_open_tos', today)}  # NetSuite header lane for every open TO
    ids = set(B['NS']) | set(hdr) | set(B['NSD'])
    tos = {}
    for t in ids:
        ns, h, nd = B['NS'].get(t, {}), hdr.get(t, {}), B['NSD'].get(t, {})
        dr = dock.get(t, [])
        out = next((r for r in dr if r['dir'] == 'out'), None); inn = next((r for r in dr if r['dir'] == 'in'), None)
        ld = loads.get(t)
        ln = lane.get(t, {})
        rec = {'id': t, 's': ns.get('s'), 'owner': ns.get('e') or h.get('emp'), 'run': ns.get('r'), 'memo': H.unescape(h['memo']) if h.get('memo') else None,
               'created': mdy(h.get('trandate')), 'from': (out or inn or {}).get('frm') or ln.get('from_loc'), 'to': (out or inn or {}).get('to') or ln.get('to_loc'),
               'pal': (out or inn or {}).get('pal') or ln.get('pal'), 'ship': iso(nd.get('ship')) or iso((out or {}).get('d')) or mdy(ln.get('ship_d')),
               'drop': iso(nd.get('drop')) or iso((inn or {}).get('d')) or mdy(ln.get('drop_d')), 'sites': sorted({r['wh'] for r in dr}),
               'lines': lines.get(t) or [[x[0], x[1], None] for x in nd.get('lines', [])],
               'docs': sorted(docs.get(t, []), key=lambda d: d['date'] or ''), 'wh': ship.get(t) or nd.get('wh') or None,
               'load': ld and {'no': ld.get('load'), 'status': ld.get('status'), 'carrier': ld.get('carrier'),
                               'pu': ld.get('pu'), 'dr': ld.get('dr')},
               'paper': extdocs.get(t), 'closeout': backlog.get(t)}
        tos[t] = {k: v for k, v in rec.items() if v not in (None, [], {})}

    # runs: live RULES.runs, requirement from BASE.req, TOs by run tag (NS r) or BASE.to
    runs = []
    base_to = B['BASE'].get('to', {}); req = B['BASE'].get('req', {}); split = B['EXT'].get('split', {})
    for rid, r in sorted(B['RUNS'].items(), key=lambda kv: kv[1]['build']):
        ts = sorted({t for t, x in tos.items() if x.get('run') == rid} | {t for t, x in base_to.items() if x.get('r') == rid})
        mats = collections.defaultdict(lambda: {'need': 0, 'rc': 0, 'transit': 0, 'open': 0})
        for m, q in req.get(rid, {}).items():
            mats[m]['need'] = q
        for t in ts:
            x = tos.get(t, {}); s = x.get('s')
            sp = split.get(t, {}).get(rid)  # a TO shared by two runs counts only its split share (EXT.split)
            src = [[l[0], l[1], 0] for l in sp] if sp else x.get('lines') or [[l[0], l[1], 0] for l in base_to.get(t, {}).get('lines', [])]
            for item, q, _ in src:
                mats[item]['rc' if s in ('RC', 'CL') else 'transit' if s == 'PR' else 'open'] += q
        runs.append({'id': rid, **r, 'tos': ts, 'mats': [{'m': k, **v} for k, v in sorted(mats.items())],
                     'days': days(r['build']), 'dd_days': days(r['dropDead'])})
    live_runs = {r['id'] for r in runs if r['days'] >= -3}

    # the one queue: every item names the object, why it is here, and the next action
    Q = []
    def q(sev, kind, obj, title, why, act):
        Q.append({'sev': sev, 'kind': kind, 'obj': obj, 'title': title, 'why': why, 'act': act})
    run_of = {t: x['run'] for t, x in tos.items() if x.get('run')}
    for r in runs:
        if r['id'] not in live_runs: continue
        late = [t for t in r['tos'] if tos.get(t, {}).get('s') == 'PF' and tos[t].get('ship') and days(tos[t]['ship']) <= 0]
        if late:  # NetSuite facts only; material math stays informational on the run (no alert from it)
            q(90 - max(r['dd_days'], 0) * 2, 'run', r['id'], f"{r['id']}: {len(late)} TO{'s' if len(late) != 1 else ''} past ship date, not fulfilled",
              f"Builds {r['build']} at {r['coman']} · " + ', '.join(late), 'Open the run and chase each TO')
    for t, x in tos.items():
        s, w, ld = x.get('s'), x.get('wh') or {}, x.get('load') or {}
        boost = 15 if run_of.get(t) in live_runs else 0
        u = w.get('unis') or {}
        if s == 'PF' and u.get('status') == 'SHIPPED':
            q(70 + boost, 'to', t, f'{t}: UNIS shipped, no IF in NetSuite', f"{u.get('dn')} shipped {u.get('shipped') or ''}".strip(), 'Post the item fulfillment')
        if x.get('closeout') and s not in ('RC', 'CL'):  # close-out tracker backlog (verified exclusions kept)
            c = x['closeout']; q(50 + boost + min(c['days'], 30), 'to', t,
                                 f"{t}: delivered {c['days']} days ago, no {'IF/IR' if s == 'PF' else 'IR'} in NetSuite",
                                 f"Owlery delivered {c['since']}" + (f" to {(ld.get('dr') or {}).get('loc')}" if (ld.get('dr') or {}).get('loc') else ''),
                                 'Get the receipt and post the IR')
        if s == 'PF' and x.get('ship') and 0 <= days(x['ship']) <= 5 and not ld:
            q(55 + boost - days(x['ship']) * 2, 'to', t, f"{t}: ships {x['ship'][5:]}, no truck booked",
              f"{x.get('from') or '?'} → {x.get('to') or '?'}" + (f", {x['pal']} pallets" if x.get('pal') else ''), 'Book the load in Owlery')
        pu = ld.get('pu') or {}
        ps = owl_date(pu.get('sch'))
        if s == 'PF' and ld and not x.get('closeout') and not pu.get('act') and ps and -21 <= days(ps) < 0 and ld.get('status') not in ('Delivered', 'Invoiced', 'Cancelled'):
            q(65 + boost, 'to', t, f'{t}: pickup missed', f"Scheduled {pu.get('sch')} at {pu.get('loc')}, no pickup recorded", 'Call the carrier, rebook')
    Q.sort(key=lambda i: -i['sev'])

    sites = collections.defaultdict(lambda: {'in': collections.Counter(), 'out': collections.Counter(), 'rows': []})
    for r in B['DOCK']['rows']:
        S = sites[r['wh']]; S[r['dir']][r['d']] += r.get('pal') or 0; S['rows'].append([r['id'], r['dir'], r['d'], r.get('pal'), r['frm'], r['to'], r['st']])
    sites = {k: {'in': dict(v['in']), 'out': dict(v['out']), 'rows': sorted(v['rows'], key=lambda x: x[2]),
                 'pastPO': B['DOCK'].get('pastPO', {}).get(k, 0)} for k, v in sites.items()}

    people = B['OWNERS_TBL']['rows']
    data = {'asof': today, 'built': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC'), 'status': STATUS,
            'sources': {'NetSuite': today, 'Owlery': B['OWLAPI'].get('asof'), 'UNIS/Summit/ASMB': today if ship else None,
                        'Paperwork': B['EXT'].get('docsAsof'), 'Dock': B['DOCK'].get('asof')},
            'queue': Q, 'runs': runs, 'tos': tos, 'sites': sites, 'people': people}
    os.makedirs(a.out, exist_ok=True)
    # modules (apps/ops/MODULES.md): feeds/<name>.py builds data/<name>.json and may add queue items; mods/<name>.js draws them
    import importlib.util
    ctx = {'date': today, 'T': T, 'B': B, 'html': html, 'imd': a.imd, 'root': ROOT, 'pull': pull, 'tos': tos, 'runs': runs,
           'sites': sites, 'people': people, 'v2': os.path.join(ROOT, 'dashboards/inventory-movement-v2'), 'out': a.out}
    for d in ('data', 'mods'):
        shutil.rmtree(os.path.join(a.out, d), ignore_errors=True); os.makedirs(os.path.join(a.out, d))
    mods, fails = [], []
    for js in sorted(glob.glob(os.path.join(ROOT, 'apps/ops/mods/*.js'))):
        name = os.path.basename(js)[:-3]
        if a.only and name not in a.only.split(','): continue
        feed = os.path.join(ROOT, 'apps/ops/feeds', name + '.py'); has = False
        if os.path.exists(feed):
            try:
                spec = importlib.util.spec_from_file_location('feed_' + name, feed); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
                r = m.build(ctx) or {}
                json.dump(r.get('data'), open(os.path.join(a.out, 'data', name + '.json'), 'w'), separators=(',', ':')); has = True
                for i in r.get('queue', []):
                    i.setdefault('kind', 'to'); data['queue'].append(i)
                data['sources'].update(r.get('sources', {}))
            except Exception as e:  # one feed failing never blocks the others; named in the report and the guard
                import traceback; fails.append({'mod': name, 'error': repr(e), 'trace': traceback.format_exc()[-1500:]})
        shutil.copy(js, os.path.join(a.out, 'mods', name + '.js')); mods.append({'name': name, 'feed': has})
    data['queue'].sort(key=lambda i: -i['sev'])
    data['mods'] = mods; data['feed_failures'] = fails
    json.dump(data, open(os.path.join(a.out, 'data.json'), 'w'), separators=(',', ':'))
    shutil.copy(os.path.join(ROOT, 'apps/ops/index.html'), os.path.join(a.out, 'index.html'))
    print(json.dumps({'mods': [m['name'] for m in mods], 'feed_failures': [f['mod'] for f in fails], 'tos': len(tos), 'runs': len(runs), 'queue': len(Q), 'sites': len(sites), 'people': len(people),
                      'kinds': collections.Counter(i['title'].split(': ')[-1] if i['kind'] == 'to' else 'run' for i in Q)}))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--date', required=True); ap.add_argument('--imd', default='out/imd-v1')
    ap.add_argument('--out', default='out/ops'); ap.add_argument('--only', help='comma list of modules to include (agents test their own)')
    main(ap.parse_args())
