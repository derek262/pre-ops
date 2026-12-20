"""Turn shared pulls into the exact file shapes the existing (verified) scripts in pre/claude/ read.
Adapters only reshape; they never add data. Every adapter is named for the script it feeds."""
import csv, io, json, re

ORDER = re.compile(r'^(TO\d+|LT\d+(-\d+)?|TH PO #\S+|PO # \d+)$')
HEAD = ['Order Number', 'Order Type', 'Order Reference Numbers', 'Trading Partner', 'Load Number', 'Load Status',
        'Pickup Location', 'Scheduled Pickup', 'Actual Pickup', 'Delivery Location', 'Scheduled Delivery', 'Actual Delivery']
MOVED = {'Delivered', 'Invoiced', 'InProgress'}


def _when(stop, actual=False):
    d = (stop or {}).get('dates') or {}
    if actual:
        a = d.get('actualDates') or {}
        return a.get('endAt') or a.get('startAt') or ''
    for k in ('appointmentDates', 'estimatedDates', 'orderDates'):
        if (d.get(k) or {}).get('startAt'):
            return d[k]['startAt']
    return ''


def owlery_api_csv(loads):
    """owlery.loads (MCP load-search rows) -> owlery_api_<date>.csv rows for owlery_api_apply.py, per pre/claude/owlery_api.md
    'Output rows': one row per order number, Cancelled skipped, duplicates: moved load first, then latest scheduled pickup.
    Trading Partner (broker) is not in load-search; it stays blank here and brokers come from load-by-id (broker_patch.py)."""
    best = {}
    for L in loads:
        if L.get('status') == 'Cancelled':
            continue
        stops = sorted(L.get('stops', []), key=lambda s: s.get('index', 0))
        pu = next((s for s in stops if s.get('type') == 'pickup'), {})
        dr = next((s for s in reversed(stops) if s.get('type') == 'dropoff'), {})
        refs = {r.get('value', '').strip() for s in stops for r in s.get('referenceNumbers', []) or []}
        orders = sorted(r for r in refs if ORDER.match(r))
        fac = lambda s: ((s.get('facilityProfile') or {}).get('name') or '')
        row = [None, None, ';'.join(sorted(refs - set(orders))), '', L.get('loadNumber', ''), L.get('status', ''),
               fac(pu), _when(pu), _when(pu, True), fac(dr), _when(dr), _when(dr, True)]
        for o in orders:
            r = list(row); r[0] = o; r[1] = 'TO' if o.startswith(('TO', 'TH PO', 'PO # ')) else 'PO'
            key = ((L.get('status') in MOVED) or bool(r[8]), r[7])
            if o not in best or key > best[o][0]:
                best[o] = (key, r)
    return [r for _, r in best.values()]


def write_csv(rows, path, head=None):
    with open(path, 'w', newline='', encoding='utf8') as f:
        w = csv.writer(f)
        if head:
            w.writerow(head)
        w.writerows(rows)


def asmbrec_from_threads(threads, tos=None):
    """ASMB receipt emails -> {TO: 'YYYY-MM-DD'} (earliest message date per TO), as the claude.ai refresh builds
    asmbrec: subject 'Linus tech REC#<n> PO#TO<n>'. Only the TO right after 'PO#' counts (so 'TO35891086903' trailing
    text and LT PO receipts are ignored); 'Recall:' messages are skipped; when tos is given, unknown TOs are dropped.
    Dates are the message's America/Chicago date."""
    import re, datetime as dt
    try:
        from zoneinfo import ZoneInfo
        ct = ZoneInfo('America/Chicago')
    except Exception:
        ct = dt.timezone(dt.timedelta(hours=-6))
    if isinstance(threads, dict):
        threads = threads.get('threads', [])
    out = {}
    for t in threads:
        for m in t.get('messages', []):
            subj = m.get('subject') or ''
            if subj.lower().startswith('recall') or 'REC' not in subj.upper():
                continue
            mm = re.search(r'PO\s*#\s*(TO\d+)\b', subj, re.I)
            if not mm:
                continue
            to = mm.group(1).upper()
            if tos is not None and to not in tos:
                continue
            d = dt.datetime.fromisoformat(m['date'].replace('Z', '+00:00')).astimezone(ct).date().isoformat()
            out[to] = min(d, out.get(to) or d)
    return out
