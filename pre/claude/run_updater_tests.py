#!/usr/bin/env python3
"""Regression tests for run_updater.py v2 (v1 DM parent + baseline shapes, Derek 12/7). Run: python3 run_updater_tests.py  -> ALL PASS"""
import json, subprocess, sys, copy, os, tempfile

RUN = "LT9999 · 12/21"
BASE_NSD = {
 "TO1": {"ship": "2026-12-07", "drop": "2026-12-07", "lines": [["Collagen", 30000], ["Ace K", 110]], "ifs": [], "irs": [], "owl": None, "ad": None, "wh": {"unis": {"status": "PLANNED", "shipped": None}}, "oq": 30110, "fq": 0},
 "TO2": {"ship": "2026-12-09", "drop": "2026-12-09", "lines": [["Gold - Red Velvet Wrappers V1", 957600], ["Glycerin", 8400]], "ifs": [], "irs": [], "owl": None, "ad": None, "wh": None, "oq": 966000, "fq": 0},
}
BASE_NS = {"TO1": {"s": "PF", "r": RUN}, "TO2": {"s": "PF", "r": RUN}}
BASE_EXT = {"to": {"TO1": {"origin": "UNIS", "pal": 20}, "TO2": {"origin": "UNIS", "pal": 10}}, "shared": {}, "split": {}, "extra": []}
RUN_LINK = "https://claude.ai/artifact/BTHXaTha2T4wqWrq4ZaaLB#run-lt9999-12-21"


def html(nsd, ns=BASE_NS, ext=BASE_EXT, build="2026-12-21", sla="2026-12-15"):
    return ("<script>\nconst RULES = {\n  runs: {\n    '%s':{coman:'ASMB',build:'%s',dropDead:'%s'}\n  },\n  pages:{}\n};\n"
            "const NS = %s;\nconst EXT = %s;\nconst NSD = %s;\nconst PLANNED = [];\n</script>\n") % (
        RUN, build, sla, json.dumps(ns), json.dumps(ext), json.dumps(nsd))


def run(h, reg, today):
    d = tempfile.mkdtemp()
    open(f"{d}/h.html", "w").write(h)
    json.dump(reg, open(f"{d}/r.json", "w"))
    p = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "run_updater.py"),
                        "--html", f"{d}/h.html", "--registry", f"{d}/r.json", "--today", today,
                        "--refresh-date", today, "--out", f"{d}/o.json"], capture_output=True, text=True)
    if p.returncode:
        return {"fail": p.stdout + p.stderr}
    return json.load(open(f"{d}/o.json"))["actions"][0]


def after(act, reg, today):
    reg = copy.deepcopy(reg)
    reg["runs"].setdefault(RUN, {"accepted": []})
    reg["runs"][RUN].update(last=act["snapshot"], last_posted_refresh=today, shadow_thread_ts="1.1")
    return reg


REG0 = {"mode": "shadow", "runs": {RUN: {"accepted": [], "shadow_thread_ts": "1.1"}}}
res = []


def check(name, cond):
    res.append((name, bool(cond)))


a0 = run(html(BASE_NSD), REG0, "2026-12-04")
check("1 baseline posted first (v1 DM shape)", a0.get("post") and a0["kind"] == "plan"
      and a0["text"].startswith("**Baseline Fri 12/4** | **On plan** | 17 days to build | 2 trucks: 2 not picked up\nTrucks:")
      and "• TO1: not picked up | pickup Mon 12/7 | drop Mon 12/7" in a0["text"])
check("2 baseline lists every truck, no material table", a0["text"].count("\n• ") == 2 and "| Truck |" not in a0["text"])
R1 = after(a0, REG0, "2026-12-04")
a = run(html(BASE_NSD), R1, "2026-12-07")
check("3 quiet day = one On track line", a["post"] and a["text"].count("\n") == 0 and "On track" in a["text"])
n = copy.deepcopy(BASE_NSD); n["TO1"]["wh"]["unis"]["status"] = "PICKED"
a = run(html(n), R1, "2026-12-07")
check("4 warehouse status change is not news", a["kind"] == "on_track")
a = run(html(BASE_NSD), R1, "2026-12-05")
check("5 weekend with no events posts nothing", a["post"] is False)
n = copy.deepcopy(BASE_NSD); n["TO1"]["wh"]["unis"].update(status="SHIPPED", shipped="2026-12-07")
a = run(html(n), R1, "2026-12-07")
check("6 picked up", "• Picked up: TO1 left UNIS Mon 12/7" in a["text"])
n = copy.deepcopy(BASE_NSD); n["TO1"]["owl"] = "2026-12-07"
a = run(html(n), R1, "2026-12-07")
check("7 delivered", "• Delivered: TO1 Mon 12/7" in a["text"] and "1 of 2 delivered" in a["text"])
n = copy.deepcopy(BASE_NSD); n["TO2"]["drop"] = "2026-12-10"
a = run(html(n), R1, "2026-12-07")
check("8 delay when delivery moves later", "• Delayed: TO2 now delivers Thu 12/10 (was Wed 12/9)" in a["text"])
n = copy.deepcopy(BASE_NSD); n["TO2"]["lines"] = [["Glycerin", 8400]]
a = run(html(n), R1, "2026-12-07")
check("9 material removed from a truck", "• Off the truck: TO2: Gold - Red Velvet Wrappers V1 957,600 ea removed" in a["text"])
n = copy.deepcopy(BASE_NSD); n["TO1"]["lines"] = [["Collagen", 20000], ["Ace K", 110]]
a = run(html(n), R1, "2026-12-07")
check("10 material cut on a truck", "Collagen 30,000 lb → 20,000 lb" in a["text"])
n = copy.deepcopy(BASE_NSD); n["TO1"].update(ifs=[["IF1", "2026-12-07"]], fq=25000)
a = run(html(n), R1, "2026-12-07")
check("11 shipped short", "TO1 shipped short" in a["text"])
a = run(html(BASE_NSD), R1, "2026-12-08")
check("12 not picked up after its day = delayed", "• Delayed: TO1 was due Mon 12/7, not picked up yet" in a["text"] and "At risk" in a["text"])
R2 = after(a, R1, "2026-12-08")
a = run(html(BASE_NSD), R2, "2026-12-09")
check("13 overdue posted once, then a short Still open line", "Delayed" not in a["text"] and "Still open: TO1" in a["text"])
n = copy.deepcopy(BASE_NSD); n["TO1"]["wh"]["unis"].update(status="SHIPPED", shipped="2026-12-07")
a = run(html(n), R1, "2026-12-08")
check("14 picked up but delivery data 1 day behind is not a delay", "Delayed" not in a["text"])
n = copy.deepcopy(BASE_NSD); n["TO2"]["drop"] = "2026-12-22"
a = run(html(n), R1, "2026-12-07")
check("15 lands after build", "Late for build" in a["text"] and "Lands after build: TO2" in a["text"] and a.get("broadcast"))
a = run(html(BASE_NSD), R1, "2026-12-23")
check("16 wrap-up at build + 2", a["kind"] == "wrap" and a.get("close"))
a = run(html(BASE_NSD), {"mode": "shadow", "runs": {}}, "2026-12-22")
check("17 no plan post for a run already building", a["post"] is False)
a = run(html(BASE_NSD), {"mode": "shadow", "runs": {}}, "2026-12-04")
check("18 new run: thread starter + baseline reply", a["needs_thread"] and a["new_thread"] and a["baseline_text"] == a["text"])
BASE_NS2 = {"TO1": {"s": "PF", "r": RUN, "e": "Jonathan Yue"}, "TO2": {"s": "PF", "r": RUN, "e": "Jonathan Yue"}}
a = run(html(BASE_NSD, ns=BASE_NS2), REG0, "2026-12-04")
check("19 baseline tags owner + RM planner", a["text"].endswith("cc <@U0B7EHQ5DMK> <@U0C3EG9TNV7>"))
R3 = after(a, REG0, "2026-12-04")
a = run(html(BASE_NSD, ns=BASE_NS2), R3, "2026-12-07")
check("20 quiet On track line has no tags", "<@" not in a["text"])
n = copy.deepcopy(BASE_NSD); n["TO2"]["drop"] = "2026-12-10"
a = run(html(n, ns=BASE_NS2), R3, "2026-12-07")
check("21 delay post tags", "cc <@U0B7EHQ5DMK>" in a["text"])
n = copy.deepcopy(BASE_NSD); n["TO1"]["owl"] = "2026-12-07"
a = run(html(n, ns=BASE_NS2), R3, "2026-12-07")
check("22 delivery alone does not tag", "<@" not in a["text"])
REGT = copy.deepcopy(R3); REGT["runs"][RUN]["tags"] = ["U1", "U2", "U3", "U4"]
n = copy.deepcopy(BASE_NSD); n["TO2"]["drop"] = "2026-12-10"
a = run(html(n, ns=BASE_NS2), REGT, "2026-12-07")
check("23 never more than 3 tags", a["text"].count("<@") == 3)
REGL = copy.deepcopy(R3); REGL["runs"][RUN].pop("shadow_thread_ts"); REGL["mode"] = "live"
a = run(html(BASE_NSD, ns=BASE_NS2), REGL, "2026-12-07")
check("24 first live post in the channel is the baseline", a["kind"] == "plan" and a["needs_thread"])
# 12/7 Derek: parent in the v1 DM shape, relevant people cc'd in the parent, dashboard linked to THIS run (20:31)
check("25 parent is the v1 DM shape with cc and the run's Dashboard link",
      a["parent"] == "**LT9999 | ASMB | Build Mon 12/21 | SLA Tue 12/15**\nRun thread for material moving to ASMB. Updates post here when something changes. "
      "[Dashboard](" + RUN_LINK + ")\ncc <@U0B7EHQ5DMK> <@U0C3EG9TNV7>")
n = copy.deepcopy(BASE_NSD); n["TO1"]["owl"] = "2026-12-07"
a = run(html(n, ns=BASE_NS2), REGL, "2026-12-08")
check("26 mid-run baseline: delivered first, counts by state, link before cc",
      "2 trucks: 1 delivered, 1 not picked up" in a["text"] and "• TO1: delivered Mon 12/7" in a["text"]
      and a["text"].index("• TO1") < a["text"].index("• TO2") and "\n[Dashboard](" in a["text"] and a["text"].endswith("cc <@U0B7EHQ5DMK> <@U0C3EG9TNV7>"))
REGA = copy.deepcopy(REG0); REGA["runs"][RUN]["accepted"] = ["TO2"]
n = copy.deepcopy(BASE_NSD); n["TO2"]["drop"] = "2026-12-22"
a = run(html(n), REGA, "2026-12-04")
check("27 accepted late truck marked, still On plan", "(lands after build, accepted)" in a["text"] and "**On plan**" in a["text"])
n = copy.deepcopy(BASE_NSD); n["TO2"]["lines"] = [["Frozen - Vanilla Lid", 59000], ["Frozen - Vanilla Pint", 57000], ["Heat Seals", 69000]]
R4 = after(run(html(n), REG0, "2026-12-04"), REG0, "2026-12-04")
n2 = copy.deepcopy(n); n2["TO2"]["lines"] = [["Frozen - Vanilla Lid", 59000], ["Frozen - Vanilla Pint", 57000]]
a = run(html(n2), R4, "2026-12-07")
check("28 lids, pints and heat seals in ea", "Heat Seals 69,000 ea removed" in a["text"])
# 12/7 20:31 Derek: every dashboard link in a run thread opens that run, never the global view
a = run(html(BASE_NSD), REG0, "2026-12-04")
check("29 baseline and parent link to the run's own view",
      "[Dashboard](" + RUN_LINK + ")" in a["text"] and "[Dashboard](" + RUN_LINK + ")" in a["parent"]
      and a.get("link") == RUN_LINK and "[Dashboard](https://claude.ai/artifact/BTHXaTha2T4wqWrq4ZaaLB)" not in a["text"] + a["parent"])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_updater as ru
check("30 run slugs match the dashboard rule",
      ru.run_slug("LT5136/LT5137 · 12/28") == "lt5136-lt5137-12-28" and ru.run_slug("HS 12/7") == "hs-12-7"
      and ru.run_slug("Nellson ONT · 12/14") == "nellson-ont-12-14" and ru.run_slug("IDM 12/14") == "idm-12-14")
# monitor 12/8 (queued 12/7): a baseline posted after a truck's delivery day flags it, so a mid-run plan is not stale
a = run(html(BASE_NSD), REGL, "2026-12-08")
check("31 baseline marks a truck past its delivery day as overdue",
      "• TO1: not picked up | pickup Mon 12/7 | drop Mon 12/7 (overdue)" in a["text"]
      and "• TO2: not picked up | pickup Wed 12/9 | drop Wed 12/9\n" in a["text"] and a["text"].count("(overdue)") == 1)
n = copy.deepcopy(BASE_NSD); n["TO1"]["wh"]["unis"].update(status="SHIPPED", shipped="2026-12-07")
a1 = run(html(n), REGL, "2026-12-08")
a2 = run(html(n), REGL, "2026-12-09")
check("32 picked-up truck is overdue only 2 business days after its delivery day",
      "(overdue)" not in a1["text"] and "• TO1: left UNIS Mon 12/7 | drop Mon 12/7 (overdue)" in a2["text"])
# monitor 12/8: threads started by hand (ANJ exit, Nellson ONT) store the thread under "thread_key" and carry plan_posted;
# the script must continue them, never start a second thread or re-post the plan
REGH = {"mode": "live", "runs": {RUN: {"accepted": [], "thread_key": "9.9", "plan_posted": "2026-12-07", "last_posted_refresh": "2026-12-07"}}}
a = run(html(BASE_NSD), REGH, "2026-12-08")
check("33 hand-started thread: no second thread starter, no second plan",
      a.get("thread_ts") == "9.9" and not a["needs_thread"] and a["post"] is False and "snapshot" in a)
RH2 = copy.deepcopy(REGH); RH2["runs"][RUN].update(last=a["snapshot"], last_posted_refresh="2026-12-08")
n = copy.deepcopy(BASE_NSD); n["TO2"]["wh"] = {"unis": {"status": "SHIPPED", "shipped": "2026-12-09"}}
a = run(html(n), RH2, "2026-12-09")
check("34 hand-started thread then gets daily events", a["post"] and a.get("thread_ts") == "9.9" and "• Picked up: TO2 left UNIS Wed 12/9" in a["text"])
# monitor 12/16: the ANJ exit wrap-up said "Not delivered: TO3587, TO3589" and Paul had to ask whether they were in transit;
# each open truck now carries its due date (and "in transit" when a pickup signal exists)
n = copy.deepcopy(BASE_NSD); n["TO2"]["wh"] = {"unis": {"status": "SHIPPED", "shipped": "2026-12-09"}}
a = run(html(n), R1, "2026-12-23")
check("35 wrap-up lists each open truck with its due date",
      a["kind"] == "wrap" and a["text"].endswith("Not delivered: TO1 (due Mon 12/7), TO2 (in transit, due Wed 12/9)"))
for name, ok in res:
    print(("PASS " if ok else "FAIL ") + name)
print("ALL PASS" if all(ok for _, ok in res) else f"{sum(not ok for _, ok in res)} FAILED")
