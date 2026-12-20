#!/usr/bin/env python3
"""Regression guard for the Inventory Movement Dashboard. Run it on the exact index.html you are about
to publish, and on the artifact's file list, BEFORE every publish (daily refresh, Owlery check-in,
engine edits, any chat). Exit 0 = safe to publish. Exit 1 = it would undo something Derek approved:
do not publish; re-apply the missing pieces (claude/logistics_tab.md, "Re-apply"; Warehouses: rerun the
12/8 dock patch from claude/dock_refresh.py notes) and run again.

  python3 dashboard_guard.py index.html [--files files.txt]
files.txt = one served path per line, from list_files on the live artifact (optional but recommended).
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
    ("Logistics shown to Editors only", "&&!(t[0]==='logistics'&&!LG.can))"),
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
FILES = ["lg/engine-exit.html"]
XFILES_MIN = 7
OWLAPI_MIN = 100  # Owlery API pull covers every active load (204 orders on 12/8); a 25-load block means a partial pull


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    s = open(sys.argv[1], encoding="utf8").read()
    bad = [f"MISSING: {why}" for why, pat in MUST if pat not in s]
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
        nx = len([f for f in files if re.match(r"x/[0-9a-f]+\.json$", f)])
        if nx < XFILES_MIN:
            bad.append(f"MISSING FILES: only {nx} encrypted boards under x/ (need {XFILES_MIN}+)")
    if bad:
        print("DO NOT PUBLISH. This version would regress the dashboard:")
        print("\n".join(" - " + b for b in bad))
        sys.exit(1)
    print("guard OK: Logistics tab, plan drop box, Summary tiles, brokers and title all as Derek approved")


if __name__ == "__main__":
    main()
