#!/usr/bin/env python3
"""Regression guard for the Inventory Movement Dashboard. Run it on the exact index.html you are about
to publish, and on the artifact's file list, BEFORE every publish (daily refresh, Owlery check-in,
engine edits, any chat). Exit 0 = safe to publish. Exit 1 = it would undo something Derek approved:
do not publish; re-apply the missing pieces (claude/logistics_tab.md, "Re-apply"; Warehouses: rerun the
12/8 dock patch from claude/dock_refresh.py notes) and run again.

  python3 dashboard_guard.py index.html [--files files.txt] [--remove data/X.json,data/Y.json]
files.txt = one served path per line, from list_files on the live artifact (optional but recommended).
Feed list (Derek 12/9): on a split page the guard reads data/_registry.json beside index.html and fails on
any unregistered data in the page code, a required feed missing, a retired feed still present, or a leftover
data file on the live artifact that is no longer a feed. Leftovers must be passed in --remove AND removed in the
same publish_files call (remove: [...]). Last line on success: "Feed check: passed · N feeds, 0 unregistered, 0 leftover".
Split page (Derek 12/9): index.html is page code + loader and the data sits in data/*.json beside it. The guard
joins them (imd_join.py, same folder) and runs every check on the joined page, then checks the split itself:
every data file present, parses and matches data/_manifest.json, and no data has crept back into the page code.
A single-file (pre-split) page still works as before.
"""
import re, sys

MUST = [
    ("Title is Inventory Movement Dashboard (Derek 12/7 19:37)", "<h1>Inventory Movement Dashboard</h1>"),
    ("Logistics tab block (LG) present (Derek 12/7 19:15)", "/* ===== LG:start"),
    ("Logistics tab block (LG) closed", "/* ===== LG:end ===== */"),
    ("Logistics tab in TABS", "['logistics','Logistics']"),
    ("Plan drop box block (HOME) inside Logistics (Derek 12/7 20:14)", "/* ===== HOME:start"),
    ("Plan reader (LGB) present", "const LGB=(()=>{"),
    ("Logistics opens on the drop box with the Open a board menu", "id=\"lgsel\""),
    ("Global trucks attached to the page, not a scroll window (Derek 12/9 21:46)", "trk-w"),
    ("Logistics shown to Editors only", "&&!(t[0]==='logistics'&&!LG.can)"),
    ("Logistics tab only inside Production runs (Derek 12/9 18:15)", "&&!(t[0]==='logistics'&&S.cat!=='pr')"),
    ("Backend tab shown to Editors only (Derek 12/8 01:14)", "&&!(t[0]==='clean'&&!LG.can)"),
    ("Board writes copied into page realm (else boards say Not saved)", "const lgCopy="),
    ("Run deep links for Slack threads (#run-<run>, Derek 12/7 20:31)", "function applyRunHash(){"),
    ("Summary top row: two cards (Derek 12/7 19:56, row 22)", '<div class="hls two">'),
    ("Summary second row: three numbered cards", "card('trucks|sec-trucks',1,'Production run readiness'"),
    ("Warehouses: every load at the dock (DOCK block, Derek 12/8)", "/* DOCK:start"),
    ("Warehouses: dock caps in and out (Derek 12/8)", "const dirCap=id=>"),
    ("Warehouses: Warehouse forecast picker under the dock plan (Derek 12/8 01:13)", 'data-act="fcwh"'),
    ("Warehouses: UNIS month view (hero month cards) in the forecast (Derek 12/8)", "/* UMW:start"),
    ("Geneva status emails feed truck state and cards (Derek 12/8)", "function gvLine(to)"),
    ("Owlery Epogee CSV merged into SNAP (Derek 12/8: TO3487 showed Not booked). Fix: python3 snap_add_epogee.py <dashboard.html> <epogee-po-to-shipments-DATE.csv from the same Owlery 6am email> <dashboard.html> (claude/snap_add_epogee.py)", '"epogee": true'),
    ("Rules: dock cap in/out inputs live on Rules (Derek 12/8)", "<th>Cap in (loads a day)</th><th>Cap out (loads a day)</th>"),
    ("Broker on every truck card and dock day (Derek 12/8 'use the Owlery API and get the brokers'). Fix: python3 broker_patch.py (claude/broker_patch.py)", "function brkOf(tos,L)"),
    ("Broker column in the dock day detail (Derek 12/8)", "<th>Route</th><th>Broker</th>"),
    ("Archive at the run level only, archived runs open from the view picker and Run log, dock plan pages 14 days, Logistics forecast name (Derek 12/9). Fix: python3 run_archive_patch.py (claude/run_archive_patch.py)", "/* RUNARCH:start"),
    ("Finished runs archive (has TOs, no active loads, every TO received or closed) and sit under Finished runs in the view picker; Summary bar is the row's centre line (Derek 12/9 17:31). Fix: python3 finish_patch.py (claude/finish_patch.py)", "/* FINISH:start"),
    ("Shipments view: All shipments, Production runs, FG to FCs, FG to retail, POs with Live/Archived (Derek 12/9 17:44). Fix: python3 ship_patch.py (claude/ship_patch.py)", "/* SHIP:start"),
    ("NetSuite execution for FG, manufacturing and retail (Chuck's dashboard) in All shipments > Summary", "/* LAGX:start"),
    ("All shipments Trucks = FG Shipment Tracker layout with Category, On time and CSV download (Derek 12/9 18:15)", "const TRK_COLS="),
    ("NetSuite TO lines and IF/IR for every TO on a load (NSX, Derek 12/9 20:27)", "/* NSX:start"),
    ("Global trucks Line items view (Derek 12/9 20:27)", "const LINE_COLS="),
    ("Warehouse KPIs on dock plan click (Derek 12/9 20:27)", "function whKpiHTML("),
    ("NetSuite Superhighway inside the dashboard: paperwork columns, TO detail, push approvals, missing board, by-site scorecard (Derek 12/9 23:28)", "/* SHW:start"),
    ("Paperwork view on global trucks", "['pw','Paperwork']"),
    ("Superhighway rules: past due after 1 business day (Derek 12/9 23:28)", "const REACH=1;"),
    ("Superhighway docs for every truck (DOCX block)", "/* DOCX:start"),
    ("Runs ordered by build date then co-man, coloured by co-man, Summary returns to global (Chuck via Derek 12/9). Fix: python3 order_color_patch.py (claude/order_color_patch.py)", "/* ORDER:start"),
]
MUST_NOT = [
    ("Slim one-line Summary strip (removed 12/7, row 22)", "const it=(go,t,c,val,sup)"),
    ("Separate Home tab (removed 12/7 20:14, row 23)", "['home','Home']"),
    ("Row of every run in Logistics (replaced by the Open a board menu)", 'id="lgseg"'),
    ("Capacity table on the Warehouses tab (removed 12/8: caps live on Rules)", "function capacityHTML("),
    ("Load open-loads CSV button (Derek 12/8 and 12/9: not useful, removed)", "Load open-loads CSV</label>"),
    ("Truck-level Archive toggle on Trucks (Derek 12/9: archive at the run level only)", 'data-v="archive">Archive ('),
    ("7-week forecast table (Derek 12/8 01:10: horrendous, replaced by the warehouse picker)", "Forecast · next"),
]
FILES = ["lg/engine-exit.html", "sh/shw.json"]  # sh/shw.json = NetSuite Superhighway paperwork, copied from the TO Paperwork Board artifact (Derek 12/9 23:28)
XFILES_MIN = 7
SPLIT_PAGE_MAX = 450 * 1024  # page code alone was 292 KB at the 12/9 split
OWLAPI_MIN = 100  # Owlery API pull covers every active load (204 orders on 12/8); a 25-load block means a partial pull


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    s = open(sys.argv[1], encoding="utf8").read()
    bad = []
    split = "<!-- IMD-LOADER:start -->" in s
    feeds_line = ""
    if split:
        import os, json, hashlib
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from imd_join import join, load_dir
        from imd_split import load_registry, feed_problems, literal_span
        d = os.path.dirname(os.path.abspath(sys.argv[1]))
        try:
            reg = load_registry(os.path.join(d, "data", "_registry.json"))
        except (OSError, ValueError, AssertionError) as e:
            print("DO NOT PUBLISH. This version would regress the dashboard:")
            print(f" - FEEDS: data/_registry.json missing or invalid beside index.html ({e}); split with imd_split.py --registry")
            sys.exit(1)
        if len(s.encode("utf8")) > SPLIT_PAGE_MAX:
            bad.append(f"SPLIT: page code is {len(s.encode('utf8')) // 1024} KB (max {SPLIT_PAGE_MAX // 1024}); data has crept back into index.html, move it to data/ with imd_split.py")
        try:
            page, data = load_dir(d)
            man = json.load(open(os.path.join(d, "data", "_manifest.json")))
            for n, t in data.items():
                if man.get("files", {}).get(n) != hashlib.sha256(t.encode("utf8")).hexdigest():
                    bad.append(f"SPLIT: data/{n}.json does not match data/_manifest.json (files from different refreshes)")
            bad += [f"FEEDS: feed {n} is still inside index.html; run imd_split.py so it moves to data/{n}.json"
                    for n, f in reg["feeds"].items() if f["status"] != "retired" and literal_span(page, n)]
            s = join(page, data)
            bad += [f"FEEDS: {p}" for p in feed_problems(s, reg)]
        except (OSError, AssertionError, ValueError) as e:
            print("DO NOT PUBLISH. This version would regress the dashboard:")
            print("\n".join(" - " + b for b in bad + [f"SPLIT: cannot rebuild the page from index.html + data/: {e}"]))
            sys.exit(1)
    bad += [f"MISSING: {why}" for why, pat in MUST if pat not in s]
    bad += [f"PRESENT BUT REMOVED BY DEREK: {why}" for why, pat in MUST_NOT if pat in s]
    m = re.search(r"const OWLAPI = ", s)
    if m:
        import json
        o = json.JSONDecoder().raw_decode(s[m.end():])[0]
        if len(o.get("loads", {})) < OWLAPI_MIN:
            bad.append(f"PARTIAL OWLERY API PULL: only {len(o.get('loads', {}))} orders in OWLAPI (need {OWLAPI_MIN}+); brokers would be missing. Re-pull per claude/owlery_api.md")
    else:
        bad.append("MISSING: OWLAPI block (Owlery API loads and brokers)")
    if "--files" in sys.argv:
        files = [l.strip() for l in open(sys.argv[sys.argv.index("--files") + 1]) if l.strip()]
        bad += [f"MISSING FILE: {f}" for f in FILES if f not in files]
        if split:
            names = re.findall(r'__IMD\["(\w+)"\]', open(sys.argv[1], encoding="utf8").read())
            outfiles = {"data/" + f for f in os.listdir(os.path.join(d, "data"))}
            have = set(files) | outfiles
            bad += [f"MISSING FILE: {f}" for f in ["data/_manifest.json", "data/_registry.json"] + [f"data/{n}.json" for n in names] if f not in have]
            keep = {"data/_manifest.json", "data/_registry.json"} | {f"data/{n}.json" for n in names}
            left = sorted(f for f in files if f.startswith("data/") and f not in keep)
            rm = []
            if "--remove" in sys.argv:
                rm = [x.strip() for x in sys.argv[sys.argv.index("--remove") + 1].split(",") if x.strip()]
            bad += [f"LEFTOVER FILE: {f} is not a feed any more; publish with remove: [\"{f}\"] and pass --remove {f}" for f in left if f not in rm]
            bad += [f"REMOVE REFUSED: {f} is a live feed or not on the artifact; do not remove it" for f in rm if f not in left]
            feeds_line = f"Feed check: passed · {len(names)} feeds, 0 unregistered, 0 leftover" + (f" ({len(rm)} removed this publish)" if rm else "")
        nx = len([f for f in files if re.match(r"x/[0-9a-f]+\.json$", f)])
        if nx < XFILES_MIN:
            bad.append(f"MISSING FILES: only {nx} encrypted boards under x/ (need {XFILES_MIN}+)")
    if bad:
        print("DO NOT PUBLISH. This version would regress the dashboard:")
        print("\n".join(" - " + b for b in bad))
        sys.exit(1)
    print("guard OK: Logistics tab, plan drop box, Summary tiles, brokers and title all as Derek approved" + (" · split page: data files complete and matching" if split else ""))
    if split:
        print(feeds_line or "Feed check: passed (no --files given, leftover files NOT checked)")


if __name__ == "__main__":
    main()
