"""UNIS forecast engine v3 — Booked / Planned / Likely.
Booked  = a truck or dock appointment exists (Owlery load, Convoy, UNIS RN/DN appointment).
Planned = an order exists in NetSuite with a date, no truck yet. PO dates are moved by how late
          POs really arrived in Oct-Nov (empirical delay curve), not taken at face value.
Likely  = no order yet; estimated from the production run outs and November run-rates.
"""
import pandas as pd, json, math, re, collections
TODAY = pd.Timestamp('2026-12-07')
W = pd.date_range('2026-12-07', periods=8, freq='7D')            # Dec 7 .. Jan 25
WK = lambda d: (pd.Timestamp(d) - pd.Timedelta(days=pd.Timestamp(d).weekday())).normalize()
LBL = lambda w: w.strftime('%b %-d')
RATE = dict(recv=6.25, recv_min=325.0, store=10.50, pick=6.25, order=22.0)
LANE = {'Assemblers': 598.0, 'Long Grove Confectionary': 611.0, 'Turkey Hill (Arkansas)': 1997.0, "Hershey's Ice Cream": 2557.0}
OTHER = dict(plt=102.0, trucks=7.8, cost=2744.0)
PPM = 63.0          # pallets pulled per 1M ASMB bars (this week's TOs for LT5179: 221 plt / 3.51M)
PPT = 24.0          # pallets per ASMB pull truck
F = json.load(open('/home/claude/w/factors.json'))
HOL = {pd.Timestamp('2026-12-21'): 0.8, pd.Timestamp('2026-12-28'): 0.8}   # 4 working days (Dec 25, Jan 1 closed)
hol = lambda w: HOL.get(pd.Timestamp(w), 1.0)

# ---------------- empirical PO delay curve (ERD -> UNIS yard), Oct 26 - Nov 20 cohort --------------
import importlib.util, sys
sys.argv = ['x']
spec = importlib.util.spec_from_file_location('lat', '/home/claude/scripts/lateness_data.py')
lat = importlib.util.module_from_spec(spec); spec.loader.exec_module(lat)
DELAYS, NOT_YET = lat.DELAYS, lat.NOT_YET          # list of day-delays for arrived POs; count still missing
N = len(DELAYS) + NOT_YET
SLIP_DAYS = 28                                       # where we place the "3+ weeks late" share of a future PO

def pallets(item, uom, q):
    it = (item or '').replace(' (Parent)', '')
    if uom == 'Pound' or (uom is None and 'Gold' not in it and 'Frozen' not in it and q < 200000):
        for k, v in F.items():
            if not k.startswith('_') and k.lower() in it.lower(): return q / v['lb_per_plt'], f"{k}: {v['lb_per_plt']:,} lb/plt ({v['n']} receipts)"
        if 'Peanut Flour' in it: return q / 1800, 'Peanut flour 1,800 lb/plt'
        if q < 5000: return max(1, q / 1000), 'small lot ~1,000 lb/plt'
        return q / 1800, 'bulk default 1,800 lb/plt'
    if 'Wrapper' in it: return q / 2200000, 'wrappers 2.2M/plt'
    if '12 CT' in it: return q / 13000, '12ct cartons 13k/plt'
    if '4 CT' in it: return q / 23000, '4ct cartons 23k/plt'
    if any(s in it for s in ('Pint', 'Lid', 'Heat Seal')): return q / 35000, 'pints/lids 35k/plt'
    return q / 20000, 'packaging 20k/plt'

# ---------------- evidence --------------------------------------------------------------------------
wise = pd.read_pickle('/home/claude/w/wise_by_ref.pkl')
arr_plt = collections.Counter(); arr_date = {}
for r in wise.itertuples():
    for part in re.split(r'\s*&\s*', str(r.ref)):
        p = re.sub(r'\s*-\s*(recovery|Extra)$', '', part.strip(), flags=re.I).replace(' - ', '-')
        arr_plt[p] += r.plt / max(1, len(re.split(r'\s*&\s*', str(r.ref)))); arr_date[p] = r.date
owl = pd.read_csv('/home/claude/w/owl/owl1207.csv'); owl = owl[owl['Delivery Location'].str.contains('UNIS', na=False)]
owl['sd'] = pd.to_datetime(owl['Scheduled Delivery'], errors='coerce')
owl_done = set(owl[owl['Load Status'].isin(['Delivered', 'Invoiced'])]['Order Number'])
owl_open = owl[owl['Load Status'].isin(['Open', 'Dispatched', 'In Progress'])].groupby('Order Number').sd.max()
isr = pd.read_excel('/home/claude/w/unis1207/unis.xlsx', 'Inbound Schedule Report')
isr['ap'] = pd.to_datetime(isr.AppointmentDate, errors='coerce'); isr['ref'] = isr.ReferenceNo.astype(str).str.strip()
rn_yard = set(isr[isr.Status == 'IN_PROGRESS'].ref)
rn_appt = isr[isr.Status == 'IMPORTED'].groupby('ref').ap.max()
rn_any = set(isr.ref)
# Convoy (Owlery bot) 12/7 reply for UNIS inbound: ref -> (date, pallets, load)
CONV = {'LT4665': ('12/7', 2, 'L1'), 'LT4762': ('12/7', 2, 'L1'), 'LT5067': ('12/7', 2, 'L1'),
        'LT5110-1': ('12/7', 14, None), 'LT5110-2': ('12/7', 14, None), 'LT5110-3': ('12/7', 14, None), 'LT4721': ('12/7', 20, None),
        'LT4906': ('12/7', 6, 'L2'), 'LT4704': ('12/7', 6, 'L2'), 'LT4774': ('12/7', 6, 'L2'),
        'LT4512-1': ('12/8', 18, None), 'LT4512-2': ('12/8', 18, None), 'LT4512-3': ('12/8', 18, None), 'LT4723': ('12/8', 24, None),
        'LT4510-3': ('12/8', 18, None), 'LT4036': ('12/8', 1, None), 'LT5110-4': ('12/9', 7, None), 'LT4901': ('12/9', 60, None),
        'LT5064': ('12/10', 1, None), 'LT4969': ('12/11', 19, None), 'LT4973': ('12/15', 19, None)}

# ---------------- INBOUND: every open PO line to UNIS ---------------------------------------------
L = pd.DataFrame(json.load(open('/home/claude/w/ns/open_po_lines.json')))
L['q'] = L.qty.astype(float); L['r'] = L.recv.astype(float); L['open'] = L.q - L.r; L['erd'] = pd.to_datetime(L.erd)
L[['plt', 'basis']] = L.apply(lambda x: pd.Series(pallets(x['item'], x.uom, x.open)), axis=1)
P = L.groupby('tranid').agg(vendor=('vendor', 'first'),
    item=('item', lambda s: ' + '.join(sorted({x.replace(' (Parent)', '') for x in s}))),
    erd=('erd', 'min'), plt=('plt', 'sum'), basis=('basis', 'first'), q=('q', 'sum'), r=('r', 'sum'), open=('open', 'sum')).reset_index()
P['short'] = P.item.str.slice(0, 48)

def classify(x):
    t = x.tranid
    base = t
    wise_p = arr_plt.get(t, 0) + sum(v for k, v in arr_plt.items() if k.startswith(t + '-') and not re.match(re.escape(t) + r'-\d+$', t))
    if t in arr_plt or t in owl_done or t in rn_yard:
        return 'Arrived', None, 'At UNIS per WISE/Owlery; IR not posted in NetSuite', 0
    part = sum(v for k, v in arr_plt.items() if re.match(re.escape(t) + r'-\d+$', k))
    plt = max(0, round(x.plt - part)) if part else max(1, round(x.plt))
    if part and plt < 3: return 'Arrived', None, f'Split deliveries at UNIS ({part:.0f} plt); IR not posted', 0
    if x.r > 0 and x.open < 0.25 * x.q: return 'Leftover', None, f'{x.r/x.q:.0%} already received; balance is a short-ship, not a truck', plt
    cands = []
    if t in CONV: cands.append(('Owlery', pd.Timestamp('2026/' + CONV[t][0])))
    if t in owl_open.index and pd.notna(owl_open[t]): cands.append(('Owlery load', owl_open[t].normalize()))
    if t in rn_appt.index and pd.notna(rn_appt[t]): cands.append(('UNIS appointment', rn_appt[t].normalize()))
    fut = [c for c in cands if c[1] >= TODAY]
    if fut:
        s, d = min(fut, key=lambda z: z[1]); return 'Booked', d, s, CONV[t][1] if t in CONV else plt
    missed = ''
    if cands:
        s, d = max(cands, key=lambda z: z[1]); missed = f' · missed its {d:%-m/%-d} slot'
    if pd.isna(x.erd): return 'No date', None, 'No expected date in NetSuite', plt
    if x.erd >= TODAY: return 'Planned', x.erd, 'NetSuite PO date' + (' · UNIS RN made' if t in rn_any else '') + missed, plt
    if x.erd < pd.Timestamp('2026-10-26') and t not in rn_any: return 'Old', x.erd, 'PO date 6+ weeks past, no RN, no truck', plt
    return 'Late', x.erd, f'PO date {x.erd:%-m/%-d} passed' + (' · UNIS RN made' if t in rn_any else '') + missed, plt
P[['state', 'date', 'why', 'plt']] = P.apply(lambda x: pd.Series(classify(x)), axis=1)

# expected pallets by day for each PO
exp_rows = []      # (ref, tier, day, plt, deliveries)
nodate = []
ACTUS_RATE = 151.0   # Actus PO pallets/week into UNIS, WISE Nov 2 - Dec 6 (25, 157, 346, 176, 49)
P['actus'] = P.vendor.eq('Actus Nutrition')
# Actus: we book the freight and Actus ships at its own pace -> FIFO queue at the November run-rate
q = P[P.actus & P.state.isin(['Planned', 'Late', 'Old'])].sort_values(['date', 'tranid'])
booked_actus = {w: P[P.actus & (P.state == 'Booked') & (P.date.map(lambda d: WK(d) if pd.notna(d) else None) == w)].plt.sum() for w in W}
actus_sched = {}
qi = list(q.itertuples()); wi = 0; room = max(0, ACTUS_RATE * hol(W[0]) - booked_actus[W[0]])
for x in qi:
    while wi < len(W) and room < x.plt * 0.5:
        wi += 1; room = max(0, ACTUS_RATE * hol(W[wi]) - booked_actus.get(W[wi], 0)) if wi < len(W) else 0
    if wi >= len(W): actus_sched[x.tranid] = None; continue
    actus_sched[x.tranid] = W[wi]; room -= x.plt
for x in P.itertuples():
    if x.actus and x.state in ('Planned', 'Late', 'Old'):
        w = actus_sched.get(x.tranid)
        if w is None: continue
        exp_rows.append((x.tranid, 'Likely', w + pd.Timedelta(days=2), x.plt, 1.0)); continue
    if x.state == 'Booked':
        exp_rows.append((x.tranid, 'Booked', x.date, x.plt, 1.0))
    elif x.state == 'Planned':
        for d in DELAYS:
            exp_rows.append((x.tranid, 'Planned', max(TODAY, x.date + pd.Timedelta(days=int(d))), x.plt / N, 1 / N))
        exp_rows.append((x.tranid, 'Planned', x.date + pd.Timedelta(days=SLIP_DAYS), x.plt * NOT_YET / N, NOT_YET / N))
    elif x.state == 'Late':
        lag = (TODAY - x.date).days
        rest = [d for d in DELAYS if d > lag]; n = len(rest) + NOT_YET
        for d in rest:
            exp_rows.append((x.tranid, 'Planned', x.date + pd.Timedelta(days=int(d)), x.plt / n, 1 / n))
        nodate.append((x.tranid, x.plt * NOT_YET / n))
E = pd.DataFrame(exp_rows, columns=['ref', 'tier', 'day', 'plt', 'n'])
E['day'] = E.day.map(lambda d: d - pd.Timedelta(days=1) if d.weekday() == 5 else (d + pd.Timedelta(days=1) if d.weekday() == 6 else d))  # UNIS receives Mon-Fri
E['w'] = E.day.map(WK)
E['actus'] = E.ref.map(P.set_index('tranid').actus)
NONACTUS_RATE = 276.0  # non-Actus PO pallets/week into UNIS, WISE Nov 2 - Dec 6 (208, 396, 168, 215, 392)
TOIN_RATE = 51.0       # transfer pallets/week into UNIS, WISE Nov 9 - Dec 6 (38, 42, 39, 84); Nov 2 FL clean-out excluded
TOIN_LOAD = dict(plt=11.7, cost=1238.0)   # FL/Envision/Anjou -> UNIS Owlery loads, 10/30-12/4
PLT_PER_PO = 12.0      # non-Actus pallets per PO delivery, Nov
RAMP = [0, 0.25, 0.5, 0.75, 1, 1, 1, 1]  # share of the run-rate gap that comes from POs/TOs not created yet

# inbound TOs (we pay freight)
TOIN = pd.DataFrame([
    ('TO5237', 'Envision El Paso → UNIS (LTL)', '2026-12-08', 3, 'Booked', 756.80, 'Owlery'),
    ('TO3589', 'Nellson Anjou → UNIS', '2026-12-11', 9, 'Planned', 2917.0, 'NetSuite TO'),
    ('TO3595', 'Nellson Ontario → UNIS', '2026-12-15', 19, 'Booked', 6609.83, 'Owlery'),
    ('TO3596', 'Nellson Ontario → UNIS', '2026-12-18', 21, 'Booked', 6609.83, 'Owlery'),
    ('TO5291', "Hershey's → UNIS (return)", '2026-12-08', 16, 'Planned', 2557.0, 'NetSuite TO · UNIS RN')],
    columns=['ref', 'what', 'day', 'plt', 'tier', 'cost', 'src'])
TOIN['day'] = pd.to_datetime(TOIN.day); TOIN['w'] = TOIN.day.map(WK)

# ---------------- OUTBOUND -------------------------------------------------------------------------
OUTK = pd.DataFrame([
    # ref, dest, day, plt, tier, cost, source
    ('TO5301', 'Assemblers', '2026-12-07', 24, 'Booked', 572.05, 'UNIS DN + Owlery'),
    ('TO5305', 'Assemblers', '2026-12-07', 27, 'Booked', 572.05, 'UNIS DN + Owlery'),
    ('TO5302', 'Assemblers', '2026-12-07', 23, 'Booked', 598.0, 'UNIS DN appt'),
    ('TO5303', 'Assemblers', '2026-12-07', 27, 'Booked', 598.0, 'UNIS DN appt'),
    ('TO3591', 'Long Grove Confectionary', '2026-12-08', 60, 'Booked', 836.05, 'Re-send of TO5175 (rejected); UNIS DN TO5175'),
    ('TH PO #483659', 'Turkey Hill (Arkansas)', '2026-12-08', 24, 'Booked', 2204.87, 'UNIS DN + Owlery'),
    ('TO5304', 'Assemblers', '2026-12-08', 7, 'Booked', 598.0, 'UNIS DN appt'),
    ('PO #148473/148474', "Hershey's Ice Cream", '2026-12-08', 8, 'Planned', 2557.0, 'UNIS DN, no appt'),
    ('TO5176', 'Long Grove Confectionary', '2026-12-09', 60, 'Booked', 602.69, 'UNIS DN + Owlery'),
    ('TO5306', 'Assemblers', '2026-12-09', 24, 'Booked', 500.0, 'Owlery'),
    ('TO5309', 'Assemblers', '2026-12-09', 26, 'Booked', 598.0, 'UNIS DN appt'),
    ('TO5310', 'Assemblers', '2026-12-09', 13, 'Booked', 598.0, 'UNIS DN appt'),
    ('TO5308', 'Assemblers', '2026-12-10', 25, 'Planned', 598.0, 'NetSuite TO'),
    ('TO5307', 'Assemblers', '2026-12-11', 25, 'Booked', 568.99, 'Owlery'),
    ('TO5177', 'Long Grove Confectionary', '2026-12-14', 60, 'Booked', 611.0, 'UNIS DN appt'),
    ('TO5178', 'Long Grove Confectionary', '2026-12-16', 60, 'Booked', 611.0, 'UNIS DN appt'),
    ('TO5179', 'Long Grove Confectionary', '2026-12-21', 60, 'Booked', 611.0, 'UNIS DN appt'),
    ('TO5311', 'Assemblers', '2026-12-22', 4, 'Planned', 598.0, 'NetSuite TO'),
    ('TO5180', 'Long Grove Confectionary', '2026-12-23', 60, 'Booked', 611.0, 'UNIS DN appt'),
    ('TO5181', 'Long Grove Confectionary', '2026-12-28', 60, 'Booked', 611.0, 'UNIS DN appt'),
    ('TO5182', 'Long Grove Confectionary', '2026-12-30', 60, 'Booked', 611.0, 'UNIS DN appt')],
    columns=['ref', 'dest', 'day', 'plt', 'tier', 'cost', 'src'])
OUTK['day'] = pd.to_datetime(OUTK.day); OUTK['w'] = OUTK.day.map(WK)
# Assemblers builds (production run outs, master plan) -> raw material leaves UNIS the week before the build
ASMB = {'2026-12-21': ('LT5180', 1.98), '2026-12-28': ('LT5136', 1.981), '2027-01-04': ('Jan 4 run', 3.24),
        '2027-01-11': ('Jan 11 run', 3.24), '2027-01-18': ('Jan 18 run', 2.869), '2027-01-25': ('Jan 25 run', 3.774),
        '2027-02-01': ('Feb 1 run (suggested)', 3.15)}
LIK = []
for w in W:
    nxt = (w + pd.Timedelta(days=7)).strftime('%Y-%m-%d')
    if nxt in ASMB:
        run, m = ASMB[nxt]; known = OUTK[(OUTK.w == w) & (OUTK.dest == 'Assemblers')].plt.sum()
        p = max(0, m * PPM - known)
        if p: LIK.append((w, 'Assemblers', f'Pull for {run} ({m:.2f}M bars)', p, math.ceil(p / PPT), math.ceil(p / PPT) * LANE['Assemblers']))
    if not ((OUTK.w == w) & OUTK.dest.str.contains('Long Grove')).any():
        LIK.append((w, 'Long Grove Confectionary', 'WPI Crisp, Mon/Wed cadence', 120, 2, 2 * LANE['Long Grove Confectionary']))
    if w > W[0]:
        LIK.append((w, 'Other co-mans', 'Tandem/TH/Hershey/IDM/MTB, Nov avg', OTHER['plt'] * hol(w), OTHER['trucks'] * hol(w), OTHER['trucks'] * hol(w) * OTHER['cost']))
LIK = pd.DataFrame(LIK, columns=['w', 'dest', 'why', 'plt', 'trucks', 'cost'])

# ---------------- weekly roll-up ----------------------------------------------------------------
def handling(in_deliv, out_plt, out_orders):
    # in_deliv: (pallets per delivery, expected number of deliveries); $325 minimum applies to truckloads (10+ plt)
    recv = sum(n * (max(p * RATE['recv'], RATE['recv_min']) if p >= 10 else p * RATE['recv']) for p, n in in_deliv)
    in_plt = sum(p * n for p, n in in_deliv)
    return recv + in_plt * RATE['store'] + out_plt * RATE['pick'] + (sum(n for _, n in in_deliv) + out_orders) * RATE['order']

weeks = []
for w in W:
    e = E[E.w == w]; ti = TOIN[TOIN.w == w]; ok = OUTK[OUTK.w == w]; lk = LIK[LIK.w == w]
    i = list(W).index(w)
    na_known = e[(e.tier != 'Likely') & (e.actus != True)].plt.sum()
    new_po = max(0, NONACTUS_RATE * hol(w) - na_known) * RAMP[i]
    new_to = max(0, TOIN_RATE * hol(w) - ti.plt.sum()) * RAMP[i]
    il = e[e.tier == 'Likely'].plt.sum() + new_po + new_to
    iln = e[e.tier == 'Likely'].n.sum() + new_po / PLT_PER_PO + new_to / TOIN_LOAD['plt']
    ib = e[e.tier == 'Booked'].plt.sum() + ti[ti.tier == 'Booked'].plt.sum()
    ip = e[e.tier == 'Planned'].plt.sum() + ti[ti.tier == 'Planned'].plt.sum()
    ibn = e[e.tier == 'Booked'].n.sum() + (ti.tier == 'Booked').sum()
    ipn = e[e.tier == 'Planned'].n.sum() + (ti.tier == 'Planned').sum()
    ob = ok[ok.tier == 'Booked'].plt.sum(); op = ok[ok.tier == 'Planned'].plt.sum(); ol = lk.plt.sum()
    obn = (ok.tier == 'Booked').sum(); opn = (ok.tier == 'Planned').sum(); oln = lk.trucks.sum()
    deliv = [(r.plt / r.n, r.n) for r in e.itertuples() if r.n > 0] + [(p, 1) for p in ti.plt] + [(PLT_PER_PO, new_po / PLT_PER_PO), (TOIN_LOAD['plt'], new_to / TOIN_LOAD['plt'])]
    fo = ok.cost.sum() + lk.cost.sum(); fi = ti.cost.sum() + new_to / TOIN_LOAD['plt'] * TOIN_LOAD['cost']
    h = handling(deliv, ob + op + ol, obn + opn + oln)
    weeks.append(dict(w=w.strftime('%Y-%m-%d'), week=LBL(w), month=w.strftime('%b %Y'),
        in_booked=round(ib), in_planned=round(ip), in_likely=round(il), in_total=round(ib) + round(ip) + round(il),
        in_deliv_booked=round(ibn), in_deliv_planned=round(ipn, 1), in_deliv_likely=round(iln), in_likely_actus=round(e[e.tier == 'Likely'].plt.sum()), in_likely_newpo=round(new_po), in_likely_newto=round(new_to),
        out_booked=int(ob), out_planned=int(op), out_likely=round(ol), out_total=int(ob) + int(op) + round(ol),
        out_trucks_booked=int(obn), out_trucks_planned=int(opn), out_trucks_likely=round(oln, 1),
        freight_out=round(fo), freight_in=round(fi), unis=round(h), cost_total=round(fo) + round(fi) + round(h)))   # totals = sum of the shown parts, so every drill-down adds up
WEEKS = pd.DataFrame(weeks)
nod_plt = sum(p for _, p in nodate)

if __name__ == '__main__':
    pd.set_option('display.width', 250)
    print('delay curve n', N, 'arrived', len(DELAYS), 'not yet', NOT_YET)
    print(P.groupby('state').agg(POs=('tranid', 'size'), plt=('plt', 'sum')))
    print(WEEKS.to_string())
    print('owed, no date (late POs, 3+ wk slip share):', round(nod_plt))
    print('beyond horizon planned plt', round(E[E.w > W[-1]].plt.sum()))
    a=P[P.actus]; print('Actus open', len(a), round(a.plt.sum()), 'unscheduled in window', sum(1 for v in actus_sched.values() if v is None), round(sum(P.set_index('tranid').plt[k] for k,v in actus_sched.items() if v is None)))
