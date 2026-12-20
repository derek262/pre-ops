"""Truck List workbook builder: the standard Excel for every truck email (co-man notices, updates).

Layout source of truth: PRE project file
"David_Tandem - 2026.11.23 Production Truck List 2026.11.12_v2 David.xlsx" (approved by Derek 12/1).
Format doc: claude/truck_list_excel_format.md.
Change only the input JSON per run; never restyle here without Derek's ask.

Usage: python3 truck_list_build.py run.json out.xlsx
Then recalc (xlsx skill recalc.py) and check zero formula errors.

run.json:
{
  "co_man": "Tandem Foods",            # title text
  "co_man_short": "Tandem",            # arrow target + column headers ("Tandem Item #", "Tandem PO #")
  "production": "11/23",               # title "(11/23 Production)"
  "trucks": [                          # in delivery order
    {"origin": "UNIS (Joliet, IL)",    # vendor-direct: "Saica Pack (vendor PO, direct)"
     "ref": "TND-1123-UNIS-01",        # vendor-direct: "Saica PO LT5166"; 2nd stop: "TND-1123-UNIS-09 (second stop)"
     "equipment": "Dry van",           # Dry van | Reefer
     "pickup": "2026-11-16",           # null for vendor-direct (no pickup segment)
     "delivery": "2026-11-17",
     "lines": [{"desc": "...", "pm": "PM4125", "spec": "PT5430", "supplier_code": "...",
                "cm_item": "X08112", "qty": 41891.2, "uom": "lb", "packs": 760, "pallets": 20,
                "po": "2026-00-55920", "note": "", "flag": ["spec", "supplier_code"]}]}
  ]
}
"flag" lists fields to highlight yellow (changed since last send / needs co-man attention).
"""
import json
import sys
from datetime import date

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

FONT = "Aptos Narrow"
NAVY, BAND, TOTAL, INPUT, FLAG = "FF1F3864", "FFD9D9D9", "FFF2F2F2", "FFFFF2CC", "FFFFFF00"
NUM = "#,##0"
RULE = Border(bottom=Side(style="thin", color="FFBFBFBF"))


def fill(rgb):
    return PatternFill("solid", fgColor=rgb)


def f(bold=False, size=10, color=None):
    return Font(name=FONT, bold=bold, size=size, color=color)


def day(s):
    d = date.fromisoformat(s)
    return f"{d.strftime('%a')} {d.month}/{d.day}"


def md(s):
    d = date.fromisoformat(s)
    return f"{d.month}/{d.day}"


def banner(ws, row, title):
    ws["A1"] = "CONFIDENTIAL"
    ws["A1"].font = f(True)
    ws["B3"] = title
    ws["B3"].font = f(True, 12)
    ws.row_dimensions[3].height = 15.75
    ws.sheet_view.showGridLines = False


def header(ws, row, cols):
    for i, h in enumerate(cols):
        c = ws.cell(row, 2 + i, h)
        c.font = f(True, color="FFFFFFFF")
        c.fill = fill(NAVY)
        c.alignment = Alignment(horizontal="center")


def build(run, out):
    cm = run["co_man_short"]
    wb = Workbook()
    ws = wb.active
    ws.title = "Truck List"
    banner(ws, 3, f"Truck List – {run['co_man']} ({run['production']} Production)")
    ws["B5"] = "Materials Needed"
    ws["B5"].font = f(True)
    cols = ["Item Description", "PM ID", "Spec ID", "Supplier Item Code", f"{cm} Item #",
            "Quantity", "UOM", "Packs", "Pallets", f"{cm} PO #", "Notes"]
    header(ws, 6, cols)
    for col, w in zip("ABCDEFGHIJKL", [3, 52, 9, None, 44, 24, 12, 6, 9, 8, 14, 46]):
        if w:
            ws.column_dimensions[col].width = w

    keys = ["desc", "pm", "spec", "supplier_code", "cm_item", "qty", "uom", "packs", "pallets", "po", "note"]
    align = {"pm": "center", "spec": "center", "uom": "center", "qty": "right", "packs": "right", "pallets": "right"}
    r = 7
    for t in run["trucks"]:
        parts = [f"{t['origin']} → {cm}", t["ref"], t["equipment"]]
        if t.get("pickup"):
            parts.append(f"Pickup {day(t['pickup'])}")
        parts.append(f"Proposed delivery {day(t['delivery'])}")
        ws.cell(r, 2, "   |   ".join(parts)).font = f(True)
        for c in range(2, 13):
            ws.cell(r, c).fill = fill(BAND)
        r += 1
        first = r
        for ln in t["lines"]:
            for i, k in enumerate(keys):
                v = ln.get(k)
                c = ws.cell(r, 2 + i, v if v not in ("", None) else None)
                c.font = f()
                c.border = RULE
                if k in align:
                    c.alignment = Alignment(horizontal=align[k])
                if k in ("qty", "packs", "pallets"):
                    c.number_format = NUM
                if k == "po":
                    c.fill = fill(INPUT)
                if k in ln.get("flag", []):
                    c.fill = fill(FLAG)
            r += 1
        ws.cell(r, 2, "Total").font = f(True)
        tot = ws.cell(r, 10, f"=SUM(J{first}:J{r - 1})")  # pallets only; lb and ea never summed
        tot.font = f(True)
        tot.number_format = NUM
        for c in range(2, 13):
            ws.cell(r, c).fill = fill(TOTAL)
        r += 2
    ws.freeze_panes = "B7"

    # Totals by Item: one row per spec + UOM; lb items first, then ea, alphabetical (case-sensitive)
    ts = wb.create_sheet("Totals by Item")
    banner(ts, 3, f"Totals by Item – {run['co_man']} ({run['production']} Production)")
    header(ts, 6, ["Item Description", f"{cm} Item #", "Spec ID", "Supplier Item Code",
                   "Quantity", "UOM", "Deliveries", f"{cm} PO #"])
    for col, w in zip("ABCDEFGHI", [3, 52, 24, 9, 44, 12, 6, 34, 14]):
        ts.column_dimensions[col].width = w
    items = {}
    for t in run["trucks"]:
        for ln in t["lines"]:
            k = (ln["spec"], ln["uom"])
            it = items.setdefault(k, {"ln": ln, "dates": set(), "pos": set(), "flag": set()})
            it["dates"].add(t["delivery"])
            it["pos"].add(ln["po"])
            it["flag"].update(ln.get("flag", []))
    order = sorted(items.items(), key=lambda kv: (kv[0][1] != "lb", kv[1]["ln"]["desc"]))
    r = 7
    for (spec, uom), it in order:
        ln = it["ln"]
        vals = [ln["desc"], ln["cm_item"], spec, ln["supplier_code"],
                f"=SUMIFS('Truck List'!G:G,'Truck List'!D:D,D{r},'Truck List'!H:H,G{r})", uom,
                ", ".join(md(d) for d in sorted(it["dates"])), ", ".join(sorted(it["pos"]))]
        fkeys = ["desc", "cm_item", "spec", "supplier_code", "qty", "uom", None, "po"]
        for i, v in enumerate(vals):
            c = ts.cell(r, 2 + i, v)
            c.font = f()
            c.border = RULE
            if i == 2 or i == 5:
                c.alignment = Alignment(horizontal="center")
            if i == 4:
                c.number_format = NUM
                c.alignment = Alignment(horizontal="right")
            if i == 7:
                c.fill = fill(INPUT)
            if fkeys[i] in it["flag"]:
                c.fill = fill(FLAG)
        r += 1
    ts.freeze_panes = "B7"
    wb.save(out)


if __name__ == "__main__":
    build(json.load(open(sys.argv[1])), sys.argv[2])
