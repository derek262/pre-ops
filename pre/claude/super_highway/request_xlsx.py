"""Paperwork request workbook per site, Truck List style (one band per TO). Usage: python3 request_xlsx.py <shw.json> <owlery.csv> <outdir>"""
import json, sys, re, datetime as dt, collections
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
D = json.load(open(sys.argv[1])); ow = pd.read_csv(sys.argv[2], dtype=str).set_index("Order Number"); out = sys.argv[3]
CODE = {"ASMB": "ASMB", "BMC": "BMC", "Summit": "SUMMIT", "UNIS": "UNIS", "Tandem": "TANDEM", "Barchemy": "BARCHEMY", "Long Grove": "LONGGROVE",
        "Nellson ONT": "NELLSON-ONT", "Nellson ANJ": "NELLSON-ANJ", "DSW": "DSW", "Envision": "ENVISION", "Bridgetown (TN)": "BRIDGETOWN",
        "SANY": "SANY", "Idaho Milk": "IDAHOMILK", "Mountaintop": "MTB"}
SKIP = {"RM Palmer - David Protein", "3767 Hecktown Rd, Easton, PA 18045, US", "Unknown"}
d = lambda s: dt.date.fromisoformat(str(s)[:10]) if s and str(s) != "nan" else None
fmt = lambda x: f"{x:%a %-m/%-d}" if x else "not recorded"
NAVY, AMBER, GREY = "0D2C71", "FFE7A8", "F4F6F9"
thin = Side(style="thin", color="DDE3EA"); box = Border(left=thin, right=thin, top=thin, bottom=thin)
miss = collections.defaultdict(list)
for t in D["docsets"]:
    if not t["scope"]:
        continue
    for s in t["slots"]:
        if s["required"] and not s["have"] and s["loc"] not in SKIP:
            miss[s["loc"]].append((t, s))
summary = {}
for loc, rows in miss.items():
    code = CODE.get(loc, loc.upper().replace(' ', ''))
    wb = Workbook(); ws = wb.active; ws.title = "Missing Documents"
    # Derek 12/7: never show another partner's name to a partner. Rows say only the TO, what we need, and when the truck moved at THEIR site.
    hdr = ["TO #", "Document we need", "Truck at your site", "Business days open"]
    widths = [12, 30, 30, 12]
    for i, w in enumerate(widths, 1): ws.column_dimensions[get_column_letter(i)].width = w
    ws["A1"] = f"David Protein: paperwork needed from {loc}"; ws["A1"].font = Font(bold=True, size=14, color=NAVY)
    r = 4
    for c, h in enumerate(hdr, 1):
        x = ws.cell(r, c, h); x.font = Font(bold=True, color="FFFFFF"); x.fill = PatternFill("solid", fgColor=NAVY); x.border = box
    first = r + 1
    for t, s in sorted(rows, key=lambda z: z[1]["due"] or ""):
        r += 1
        pl = s["slot"] == "Packing list"
        moved = d(s["due"])
        vals = [t["to"], "Packing list or signed BOL" if pl else "Signed receipt sheet or POD",
                (f"Left your site {fmt(moved)}" if pl else f"Arrived at your site {fmt(moved)}"), s["open"]]
        for c, v in enumerate(vals, 1):
            x = ws.cell(r, c, v); x.border = box
        ws.cell(r, 1).font = Font(bold=True)
    last = r
    ws.freeze_panes = "A5"
    s2 = wb.create_sheet("Summary")
    s2.column_dimensions["A"].width = 40; s2.column_dimensions["B"].width = 14
    s2["A1"] = f"{loc}: documents outstanding"; s2["A1"].font = Font(bold=True, size=13, color=NAVY)
    lines = [("Packing lists or signed BOLs", f'=COUNTIF(\'Missing Documents\'!B{first}:B{last},"Packing list*")'),
             ("Signed receipt sheets or PODs", f'=COUNTIF(\'Missing Documents\'!B{first}:B{last},"Signed receipt*")'),
             ("Total documents", "=B3+B4"),
             ("Oldest, business days open", f"=MAX('Missing Documents'!D{first}:D{last})")]
    for i, (a, b) in enumerate(lines, 3):
        s2.cell(i, 1, a); s2.cell(i, 2, b).font = Font(bold=(i == 5))
    fn = f"{out}/DP_Paperwork_Request_{code}_{D['asof']}.xlsx"
    wb.save(fn)
    summary[loc] = {"file": fn, "code": code, "n": len(rows), "tos": sorted({t["to"] for t, _ in rows}), "pl": sum(1 for _, s in rows if s["slot"] == "Packing list"),
                    "rc": sum(1 for _, s in rows if s["slot"] == "Receipt"), "oldest": max((s["open"] or 0) for _, s in rows)}
json.dump(summary, open(f"{out}/summary.json", "w"), indent=1)
print(json.dumps({k: (v["n"], v["pl"], v["rc"], v["oldest"]) for k, v in summary.items()}))
