#!/usr/bin/env python3
"""PRE run-thread updater v2 (Derek 12/7): co-man operator updates, no spam.

Audience: the operators at each co-man. They get the plan once, then at most ONE
post per run per day. Only four things count as news:
  1. Picked up      truck left its origin (UNIS/Summit shipped signal or NetSuite IF)
  2. Delivered      Owlery actual delivery, co-man receipt, or NetSuite IR
  3. Delayed        planned delivery moved later, or the planned delivery day passed
                    with no delivery (posted once per truck per date)
  4. Off the truck  a material line removed or cut on a truck vs the last post, or a
                    truck shipped short (NetSuite IF qty below TO qty)
A day with none of these gets one short "On track" line (weekdays only), so operators
know the plan still holds without reading a list. Warehouse pick/pack statuses,
NetSuite posting lag (IF/IR) and other internal flags are NOT posted; they stay on the
dashboard.

Thread starter and first post (Derek 12/7, "the ones in my DMs are how I want it"):
the v1 DM shapes. Parent "**<RUN> | <Co-man> | Build <Dow M/D> | SLA <Dow M/D>**",
"Run thread for material moving to <Co-man>. Updates post here when something changes.
[Dashboard]" and cc of the run's tags in the parent. First reply is the Baseline:
"**Baseline <Dow M/D>** | **<On plan | At risk | Late for build>** | N days to build |
N trucks: <counts by state>", then "Trucks:" with one bullet per truck
("TO: <state> | drop <Dow M/D>"), then the Dashboard link, then cc.

Dashboard links open THAT run's view, not the global one (Derek 12/7 20:31):
DASH_URL + "#run-" + run_slug(run key), e.g. #run-lt5180-12-21. The dashboard reads the
hash (applyRunHash) and opens the run's Summary; an unknown or archived run falls back to
the global view.

Reads the Inventory Movement Dashboard HTML (RULES.runs, NS, NSD, EXT) and the
registry; writes the texts to post. It never posts anything itself.

Usage:
  python3 run_updater.py --html dashboard.html --registry registry.json \
      --today YYYY-MM-DD --refresh-date YYYY-MM-DD --out out.json
"""
import argparse, json, re
from datetime import date, timedelta

VERSION = 2
DASH_URL = "https://claude.ai/artifact/BTHXaTha2T4wqWrq4ZaaLB"
COMAN = {"ASMB": "ASMB", "IDM": "Idaho Milk", "TH": "Turkey Hill", "HERSHEY": "HERSHEY"}
ORIGIN = {"UNIS": "UNIS", "Summit": "Summit", "Murphy": "Murphy"}
WD = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
BANNED = re.compile(r"\b(quote|q&t|tender|tendered|convoy)\b|(?<!<)@", re.I)  # only <@Uxxxx> mentions allowed
# Tags (Derek 12/7): at most 3 people per run, only on the parent, the baseline and on posts that need action
# (Delayed, Off the truck, Late for build). Never on quiet On track lines or plain pickups/deliveries.
SLACK_ID = {"Jonathan Yue": "U0B7EHQ5DMK", "Samantha White": "U0C8J8C4WMC"}  # NetSuite TO owner -> Slack
RM_PLANNER = "U0C3EG9TNV7"  # Paul Nameth, Raw Materials Inventory
MAX_TAGS = 3
MOVING = ("PLN", "PICK")  # not yet delivered
CUT_TOL = 0.005           # a line cut by more than 0.5% counts as material off the truck


def run_slug(key):
    """Same rule as the dashboard's runSlug(): lowercase, every run of non [a-z0-9] -> '-', trimmed."""
    return re.sub(r"[^a-z0-9]+", "-", str(key).lower()).strip("-")


def dash_link(key=None):
    """Dashboard link for a run's own view (Derek 12/7: never the global view in a run thread)."""
    return DASH_URL + ("#run-" + run_slug(key) if key else "")


def d(s):
    return date.fromisoformat(str(s)[:10]) if s else None


def fmt(x):
    return f"{WD[x.weekday()]} {x.month}/{x.day}" if x else "NA"


def unit(name):
    n = name.lower()
    if "tote" in n:
        return "totes"
    if n.startswith("gold -") or any(k in n for k in ("wrapper", "carton", "tray", " ct ")):
        return "ea"
    if re.search(r"\b(lids?|pints?|heat seals?)\b", n):  # pint packaging, stocked in Eaches (monitor 12/7)
        return "ea"
    return "lb"


def qty(name, q):
    return f"{q:,.0f} {unit(name)}"


def grab_json(html, name):
    m = re.search(r"const %s = (\{.*?\});\s*\n" % name, html, re.S)
    if not m:
        raise SystemExit(f"FAIL: data block {name} not found in dashboard html")
    return json.loads(m.group(1))


def grab_runs(html):
    m = re.search(r"runs:\s*\{(.*?)\n\s*\},?\s*\n\s*pages", html, re.S)
    if not m:
        raise SystemExit("FAIL: RULES.runs not found in dashboard html")
    runs = {}
    for k, body in re.findall(r"'([^']+)'\s*:\s*\{([^}]*)\}", m.group(1)):
        f = dict(re.findall(r"(\w+)\s*:\s*'([^']*)'", body))
        runs[k] = {"coman": f.get("coman"), "build": f.get("build"), "sla": f.get("dropDead")}
    if not runs:
        raise SystemExit("FAIL: RULES.runs parsed empty")
    return runs


def truck_state(to, ns, nsd, ext):
    """(state, date) with state PLN (not picked up), PICK (picked up), DLV (delivered)."""
    n = nsd.get(to, {})
    s = (ns.get(to) or {}).get("s")
    irs, ifs = n.get("irs") or [], n.get("ifs") or []
    wh = n.get("wh") or {}
    deliv = [x for x in (n.get("ad"), n.get("owl"), (wh.get("nulogy") or {}).get("in")) if x]
    if irs:
        deliv.append(irs[0][1])
    if deliv or s in ("RC", "CL"):
        return "DLV", min(d(x) for x in deliv) if deliv else d(n.get("drop"))
    unis = wh.get("unis") or {}
    st = unis.get("status") or ((ext.get("to") or {}).get(to) or {}).get("dnStatus")
    if ifs:
        return "PICK", d(ifs[0][1])
    if unis.get("shipped") or st == "SHIPPED":
        return "PICK", d(unis.get("shipped"))
    return "PLN", None


def run_lines(to, run_key, nsd, ext):
    split = ((ext.get("split") or {}).get(to) or {}).get(run_key)
    lines = split if split is not None else (nsd.get(to) or {}).get("lines") or []
    out = {}
    for name, q in lines:
        out[name] = round(out.get(name, 0) + float(q), 3)
    return out


def grab_planned_from(html):
    return dict(re.findall(r"\{id:'([^']+)'[^}]*?from:'([^']*)'", html))


def snapshot(run_key, ns, nsd, ext, pfrom=None):
    tos = [t for t, v in ns.items() if v.get("r") == run_key]
    tos += [t for t, rs in (ext.get("shared") or {}).items() if run_key in rs and t not in tos]
    trucks = {}
    for t in sorted(tos):
        n = nsd.get(t) or {}
        st, sd = truck_state(t, ns, nsd, ext)
        x = (ext.get("to") or {}).get(t) or {}
        oq, fq = n.get("oq") or 0, n.get("fq") or 0
        trucks[t] = {"state": st, "when": sd.isoformat() if sd else None,
                     "pickup": n.get("ship"), "drop": n.get("drop"),
                     "from": ORIGIN.get(x.get("origin"), x.get("origin") or (pfrom or {}).get(t, "").replace(" Chicago", "").replace(" Cold", "")),
                     "pal": x.get("pal"), "lines": run_lines(t, run_key, nsd, ext),
                     "short": bool(n.get("ifs")) and oq > 0 and fq < oq * (1 - CUT_TOL),
                     "shared": len((ext.get("shared") or {}).get(t, [])) > 1}
    for x in ext.get("extra") or []:  # vendor loads not in NetSuite
        if x.get("run") == run_key and x["id"] not in trucks:
            trucks[x["id"]] = {"state": "PLN", "when": None, "pickup": x.get("pu"), "drop": x.get("dr"),
                               "from": (x.get("route") or "").split(" →")[0], "pal": None,
                               "lines": {n: q for n, q in (x.get("lines") or [])}, "short": False, "shared": False,
                               "vendor": True}
    return trucks


def plan_status(trucks, meta, today, accepted):
    build, sla = d(meta["build"]), d(meta["sla"])
    open_ = {t: v for t, v in trucks.items() if v["state"] in MOVING}
    late_build = [t for t, v in open_.items() if d(v["drop"]) and d(v["drop"]) > build and t not in accepted]
    late_sla = [t for t, v in open_.items() if d(v["drop"]) and sla and d(v["drop"]) > sla and t not in accepted]
    late = [t for t, v in open_.items() if overdue(v, today)]
    if late_build:
        return "Late for build", late_build
    if late_sla or late:
        return "At risk", sorted(set(late_sla + late))
    return "On track", []


def bdays(a, b):
    n, cur = 0, a
    while cur < b:
        cur += timedelta(days=1)
        if cur.weekday() < 5:
            n += 1
    return n


def overdue(v, today):
    """Real delays only: never picked up after its delivery day, or picked up with no
    delivery recorded 2 business days after it was due (delivery data lags a day)."""
    dr = d(v.get("drop"))
    if not dr or dr >= today:
        return None
    if v["state"] == "PLN":
        return f"was due {fmt(dr)}, not picked up yet"
    if v["state"] == "PICK" and bdays(dr, today) >= 2:
        return f"picked up, due {fmt(dr)}, no delivery recorded yet"
    return None


def run_tags(run_key, ns, reg_tags=None):
    if reg_tags is not None:
        return reg_tags[:MAX_TAGS]
    cnt = {}
    for t, v in ns.items():
        if v.get("r") == run_key and SLACK_ID.get(v.get("e")):
            cnt[SLACK_ID[v["e"]]] = cnt.get(SLACK_ID[v["e"]], 0) + 1
    owners = [u for u, _ in sorted(cnt.items(), key=lambda kv: -kv[1])][:2]
    return (owners + [RM_PLANNER])[:MAX_TAGS]


def cc(tags):
    return ("\ncc " + " ".join(f"<@{u}>" for u in tags)) if tags else ""


def what(lines):
    return ", ".join(f"{n} {qty(n, q)}" for n, q in lines.items())


def parent_text(label, meta, coman, tags, key=None):
    """Thread starter (v1 DM shape, Derek 12/7) with the run's tags cc'd in the parent."""
    return (f"**{label} | {coman} | Build {fmt(d(meta['build']))} | SLA {fmt(d(meta['sla']))}**\n"
            f"Run thread for material moving to {coman}. Updates post here when something changes. "
            f"[Dashboard]({dash_link(key)})" + cc(tags))


STATUS_WORD = {"On track": "On plan", "At risk": "At risk", "Late for build": "Late for build"}


def truck_line(t, v, accepted, build, today=None):
    tag = " (shared)" if v.get("shared") else ""
    if v["state"] == "DLV":
        st = f"delivered {fmt(d(v['when']))}"
    elif v["state"] == "PICK":
        st = f"left {v['from'] or 'origin'}" + (f" {fmt(d(v['when']))}" if v["when"] else "")
    else:
        st = (f"vendor load ({v['from']}), " if v.get("vendor") and v.get("from") else "") + "not picked up"
        if v.get("pickup"):
            st += f" | pickup {fmt(d(v['pickup']))}"
    late = " (lands after build, accepted)" if t in accepted and d(v.get("drop")) and d(v["drop"]) > build else ""
    drop = f" | drop {fmt(d(v['drop']))}" if v.get("drop") and v["state"] != "DLV" else ""
    if drop and today and overdue(v, today):  # monitor 12/8: a mid-run baseline flags trucks past their delivery day
        drop += " (overdue)"
    return f"• {t}{tag}: {st}{drop}{late}"


def plan_text(label, meta, coman, trucks, today, status="On track", why=(), accepted=(), key=None):
    """Baseline (v1 DM shape, Derek 12/7): status line, Trucks: bullets, Dashboard link."""
    build = d(meta["build"])
    n = len(trucks)
    cnt = {"DLV": 0, "PICK": 0, "PLN": 0}
    for v in trucks.values():
        cnt[v["state"]] += 1
    parts = [f"{cnt[k]} {w}" for k, w in (("DLV", "delivered"), ("PICK", "picked up"), ("PLN", "not picked up")) if cnt[k]]
    days = (build - today).days
    out = [f"**Baseline {fmt(today)}** | **{STATUS_WORD[status]}** | {days} days to build | "
           f"{n} truck{'s' if n != 1 else ''}: {', '.join(parts)}", "Trucks:"]
    rows = sorted(trucks.items(), key=lambda kv: ({"DLV": 0, "PICK": 1, "PLN": 2}[kv[1]["state"]], kv[1]["drop"] or "", kv[0]))
    out += [truck_line(t, v, accepted, build, today) for t, v in rows]
    if why:
        out.append(("Lands after build: " if status == "Late for build" else "Open: ")
                   + ", ".join(f"{t} ({fmt(d(trucks[t]['drop']))})" for t in why))
    out += [f"[Dashboard]({dash_link(key)})"]
    return "\n".join(out)


def events(prev, cur, today, accepted):
    ev = []
    pt = prev or {}
    for t, v in sorted(cur.items(), key=lambda kv: (kv[1]["drop"] or "", kv[0])):
        p = pt.get(t)
        if p is None:
            continue  # trucks added to a run are in the next plan post, not news
        if v["state"] == "PICK" and p["state"] == "PLN":
            ev.append(("Picked up", f"{t} left {v['from'] or 'origin'}{(' ' + fmt(d(v['when']))) if v['when'] else ''}, delivers {fmt(d(v['drop']))}"))
        if v["state"] == "DLV" and p["state"] in MOVING:
            on = "" if not v["drop"] or d(v["when"]) <= d(v["drop"]) else f" (planned {fmt(d(v['drop']))})"
            ev.append(("Delivered", f"{t} {fmt(d(v['when']))}{on}"))
        if v["state"] in MOVING:
            od = overdue(v, today)
            if p.get("drop") and v.get("drop") and d(v["drop"]) > d(p["drop"]):
                ev.append(("Delayed", f"{t} now delivers {fmt(d(v['drop']))} (was {fmt(d(p['drop']))})"))
            elif od and p.get("overdue_posted") != v["drop"]:
                ev.append(("Delayed", f"{t} {od}"))
            if od:
                v["overdue_posted"] = v["drop"]
        for name, q in p.get("lines", {}).items():
            nq = v["lines"].get(name, 0)
            if nq < q * (1 - CUT_TOL):
                ev.append(("Off the truck", f"{t}: {name} {qty(name, q)} → {qty(name, nq)}" if nq else f"{t}: {name} {qty(name, q)} removed"))
        if v["short"] and not p.get("short"):
            ev.append(("Off the truck", f"{t} shipped short of the order (check what came off before it lands)"))
    for t in sorted(set(pt) - set(cur)):
        ev.append(("Off the truck", f"{t} is no longer on this run"))
    return ev


def update_text(label, status, why, ev, trucks, today, meta):
    dl = sum(1 for v in trucks.values() if v["state"] == "DLV")
    n = len(trucks)
    nxt = sorted((d(v["drop"]), t) for t, v in trucks.items() if v["state"] in MOVING and v["drop"] and d(v["drop"]) >= today)
    nx = f"next: {nxt[0][1]} {fmt(nxt[0][0])}" if nxt else ("all delivered" if dl == n else "")
    head = f"**{label} {fmt(today)}: {status}** · {dl} of {n} delivered" + (f" · {nx}" if nx else "")
    if not ev and status == "On track":
        return head
    out = [head]
    order = ["Off the truck", "Delayed", "Delivered", "Picked up"]
    for kind in order:
        for k, txt in ev:
            if k == kind:
                out.append(f"• {k}: {txt}")
    if status == "Late for build":
        out.append("Lands after build: " + ", ".join(f"{t} ({fmt(d(trucks[t]['drop']))})" for t in why))
    elif status == "At risk" and not ev:
        out.append("Still open: " + ", ".join(f"{t} ({fmt(d(trucks[t]['drop']))})" for t in why))
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    for a in ("--html", "--registry", "--today", "--refresh-date", "--out"):
        ap.add_argument(a, required=True)
    a = ap.parse_args()
    today = d(a.today)
    if d(a.refresh_date) != today:
        json.dump({"gate": "STALE", "msg": f"dashboard last refreshed {a.refresh_date}, not {a.today}; nothing posted"}, open(a.out, "w"), indent=1)
        print("GATE STALE")
        return
    html = open(a.html, encoding="utf-8").read()
    runs = grab_runs(html)
    ns, ext, nsd = grab_json(html, "NS"), grab_json(html, "EXT"), grab_json(html, "NSD")
    pfrom = grab_planned_from(html)
    reg = json.load(open(a.registry))
    tkey = "thread_ts" if reg.get("mode") == "live" else "shadow_thread_ts"
    out = {"gate": "OK", "version": VERSION, "mode": reg.get("mode", "shadow"), "thread_key": tkey, "actions": []}
    for key, meta in runs.items():
        build = d(meta["build"])
        r = reg["runs"].get(key) or {}
        if r.get("closed"):
            continue
        if today > build + timedelta(days=2) and not r:
            continue
        label = key.split(" ·")[0]
        coman = COMAN.get(meta["coman"], meta["coman"] or "NA")
        acc = set(r.get("accepted", []))
        tags = run_tags(key, ns, r.get("tags"))
        cur = snapshot(key, ns, nsd, ext, pfrom)
        if not cur:
            out["actions"].append({"run": key, "post": False, "reason": "no trucks tagged to this run yet"})
            continue
        status, why = plan_status(cur, meta, today, acc)
        prev = (r.get("last") or {}).get("trucks") if (r.get("last") or {}).get("v") == VERSION else None
        # threads started by hand (ANJ exit, Nellson ONT, 12/7) store the live thread under "thread_key" (monitor 12/8)
        thread = r.get(tkey) or (r.get("thread_key") if tkey == "thread_ts" else None)
        act = {"run": key, "thread_ts": thread, "needs_thread": not thread, "new_thread": key not in reg["runs"],
               "parent": parent_text(label, meta, coman, tags, key), "link": dash_link(key),
               "meta": {**meta, "label": label}}
        if (prev is None or not thread) and today >= build:  # already building: no plan post, start tracking silently
            act.update(post=False, kind="plan", reason="v2 start on/after build: snapshot only")
        elif prev is None and thread and r.get("plan_posted"):  # plan already posted by hand: start tracking silently
            act.update(post=False, kind="plan", reason="plan posted by hand: snapshot only")
        elif prev is None or not thread:  # first v2 run, or first post in this mode's destination: the baseline
            text = plan_text(label, meta, coman, cur, today, status, why, acc, key) + cc(tags)
            act.update(post=True, kind="plan", reason="baseline (v2 start)", text=text)
        elif r.get("last_posted_refresh") == a.refresh_date:
            act.update(post=False, reason="already posted today")
        elif today >= build + timedelta(days=2):
            ev = events(prev, cur, today, acc)
            missing = [t for t, v in cur.items() if v["state"] != "DLV"]
            # monitor 12/16: each open truck carries its due date, and "in transit" when a pickup signal exists
            miss_txt = [t + " (" + ("in transit, " if cur[t]["state"] == "PICK" else "")
                        + (f"due {fmt(d(cur[t]['drop']))}" if cur[t].get("drop") else "no delivery date") + ")"
                        for t in sorted(missing, key=lambda t: (cur[t].get("drop") or "", t))]
            text = f"**{label} wrap-up: {len(cur) - len(missing)} of {len(cur)} trucks delivered**" + (
                ("\nNot delivered: " + ", ".join(miss_txt)) if missing else "")
            act.update(post=True, kind="wrap", reason="wrap-up", text=text, close=True)
        else:
            ev = events(prev, cur, today, acc)
            post = bool(ev) or today.weekday() < 5
            text = update_text(label, status, why, ev, cur, today, meta) if post else None
            if text and (status == "Late for build" or any(k in ("Delayed", "Off the truck") for k, _ in ev)):
                text += cc(tags)
            act.update(post=post, kind="events" if ev else "on_track", reason=f"{len(ev)} events" if ev else ("on track" if post else "weekend, no events"),
                       text=text, broadcast=status == "Late for build" and (r.get("last") or {}).get("status") != "Late for build")
        for fld in ("text", "parent"):
            if act.get(fld) and BANNED.search(act[fld]):
                raise SystemExit(f"FAIL: banned word in post {fld}: {BANNED.search(act[fld]).group(0)}")
        if act["needs_thread"] and act.get("post"):
            act["baseline_text"] = act["text"]  # compat with the post procedure: parent, then this reply
        act["tags"] = tags
        act["snapshot"] = {"v": VERSION, "status": status, "trucks": cur}
        out["actions"].append(act)
    json.dump(out, open(a.out, "w"), indent=1, default=str)
    for x in out["actions"]:
        print(x["run"], "POST" if x["post"] else "skip", x.get("kind", ""), x.get("reason", ""))


if __name__ == "__main__":
    main()
