"""Co-man Receiving Tracker builder (Derek 12/8, v6: one clean table, co-man types two numbers).

One table, one production run, one block per item:
  Item | Description | UOM | Expected Quantity* | On Trucks | Total Received | QTY Remaining   (one merged cell per item)
  Truck · Delivers | Qty on Truck | Qty Received*                                               (one row per truck)
* = co-man input (amber, unlocked); sheet unprotected, no row shading. Nothing beside or below.
  - Expected Quantity: co-man types it (never prefilled).
  - Qty Received: what came off that truck; blank = not here yet. Less than Qty on Truck -> yellow, and the item's
    Total Received turns yellow. QTY Remaining green at zero.
  - Truck · Delivers turns red when its date has passed and Qty Received is still blank.
  Hidden helper columns L (delivery date) and M (short qty) drive the flags.
Usage: python3 receiving_tracker_build.py run.json out.xlsx RUNKEY   (then xlsx recalc.py, zero errors)
run.json: {co_man, co_man_short, runs:[{key,label}], trucks:[{to, ref, origin, delivery, received:{date}|absent,
  lines:[[desc, cm_item, spec, run, qty, uom, packs, pallets]]}]}
"received" prefills Qty Received only when NetSuite shows the IR in full (never assume).
"""
import json
import sys
from datetime import date

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Protection, Side

FONT = "Aptos Narrow"
NAVY, INPUT, YELLOW, RED_FILL, GREEN = "FF1F3864", "FFFFF2CC", "FFFFFF00", "FFFFC7CE", "FFC6EFCE"
BANDS = ("FFFFFFFF", "FFF2F2F2")
QTY = "#,##0.00"
THIN = Side(style="thin", color="FFBFBFBF")
THICK = Side(style="medium", color="FF8EA9DB")
OPEN = Protection(locked=False)


def fill(rgb):
    return PatternFill("solid", fgColor=rgb)


def f(bold=False, size=10, color=None, italic=False):
    return Font(name=FONT, bold=bold, size=size, color=color, italic=italic)


def build(run, out, rk):
    cm = run["co_man_short"]
    label = next(r["label"] for r in run["runs"] if r["key"] == rk)
    wb = Workbook()
    ws = wb.active
    ws.title = "Receiving"
    ws.sheet_view.showGridLines = False
    ws["B2"] = f"Receiving – {run['co_man']} | {label}"
    ws["B2"].font = f(True, 12)
    ws["B3"] = ("Fill the amber cells: Expected Quantity once per item, Qty Received as each truck lands "
                "(blank until it arrives). Yellow = less came in. Red = truck past its date with nothing received.")
    ws["B3"].font = f(italic=True, color="FF595959")

    cols = ["Item", "Description", "UOM", "Expected Quantity", "On Trucks", "Total Received",
            "QTY Remaining", "Truck · Delivers", "Qty on Truck", "Qty Received"]
    for i, h in enumerate(cols):
        c = ws.cell(5, 2 + i, h)
        c.font, c.fill = f(True, color="FFFFFFFF"), fill(NAVY)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
    ws.row_dimensions[5].height = 30
    for col, w in zip("ABCDEFGHIJKLM", [2, 20, 36, 6, 14, 14, 14, 14, 18, 14, 14, 4, 4]):
        ws.column_dimensions[col].width = w
    for col in "LM":
        ws.column_dimensions[col].hidden = True  # L planned date, M short qty (helpers for the flags)

    trucks, items = [], {}
    for t in run["trucks"]:
        mine = [ln for ln in t["lines"] if ln[3] == rk]
        if not mine:
            continue
        trucks.append(t)
        for ln in mine:
            desc, item, _s, _r, qty, uom = ln[:6]
            it = items.setdefault((item, uom), {"desc": desc, "by_to": {}})
            it["by_to"][t["to"]] = it["by_to"].get(t["to"], 0) + qty
    order = sorted(items.items(), key=lambda kv: (kv[0][1] != "lb", -sum(kv[1]["by_to"].values())))
    tmap = {t["to"]: t for t in trucks}

    first = 6
    last = first + sum(len(v["by_to"]) for _, v in order) - 1

    def item_cells(top, bot):
        """Item-level cells: one cell per item, merged down its truck rows."""
        vals = {6: f"=SUM(J{top}:J{bot})", 7: f"=SUM(K{top}:K{bot})", 8: f'=IF(E{top}="","",E{top}-G{top})'}
        for col, v in vals.items():
            c = ws.cell(top, col, v)
            c.number_format, c.font = QTY, f(bold=True)
        e = ws.cell(top, 5)
        e.number_format, e.font, e.fill, e.protection = QTY, f(bold=True), fill(INPUT), OPEN
        ws.conditional_formatting.add(f"G{top}", FormulaRule(formula=[f"SUM($M${top}:$M${bot})>0.005"],
                                                             fill=fill(YELLOW)))
        ws.conditional_formatting.add(f"H{top}", FormulaRule(
            formula=[f'AND(ISNUMBER($H${top}),ROUND($H${top},2)<=0)'], fill=fill(GREEN)))
        for col in range(2, 9):
            ws.cell(top, col).alignment = Alignment(
                horizontal="left" if col == 3 else "center", vertical="center", wrap_text=True)
            if bot > top:
                ws.merge_cells(start_row=top, start_column=col, end_row=bot, end_column=col)

    r = first
    for n, ((item, uom), it) in enumerate(order):
        tos = [t["to"] for t in trucks if t["to"] in it["by_to"]]
        top = r
        for to in tos:
            t = tmap[to]
            d = date.fromisoformat(t["delivery"])
            if r == top:
                ws.cell(r, 2, item).font = f(bold=True)
                ws.cell(r, 3, it["desc"]).font = f()
                ws.cell(r, 4, uom).font = f()
            ws.cell(r, 9, f"{to}  ·  {d.strftime('%a')} {d.month}/{d.day}").font = f()
            jc = ws.cell(r, 10, it["by_to"][to])
            jc.number_format, jc.font = QTY, f()
            kc = ws.cell(r, 11, it["by_to"][to] if t.get("received") else None)
            kc.number_format, kc.fill, kc.protection, kc.font = QTY, fill(INPUT), OPEN, f()
            ws.cell(r, 12, d)  # hidden: delivery date for the late flag
            ws.cell(r, 13, f'=IF(ISNUMBER(K{r}),MAX(J{r}-K{r},0),0)')  # hidden: short qty
            r += 1
        item_cells(top, r - 1)
        for rr in range(top, r):
            for col in range(2, 12):
                ws.cell(rr, col).border = Border(left=THIN, right=THIN, top=THICK if rr == top else THIN,
                                                 bottom=THICK if rr == last else THIN)

    # row-level flags
    ws.conditional_formatting.add(f"K{first}:K{last}", FormulaRule(
        formula=[f"IF(ISNUMBER(K{first}),ROUND(K{first}-J{first},2)<0,FALSE)"], fill=fill(YELLOW)))
    ws.conditional_formatting.add(f"I{first}:I{last}", FormulaRule(
        formula=[f'AND(ISNUMBER($L{first}),$K{first}="",TODAY()>$L{first})'], fill=fill(RED_FILL),
        font=Font(name=FONT, bold=True, color="FFC00000")))

    ws.freeze_panes = "C6"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "5:5"
    wb.save(out)


if __name__ == "__main__":
    build(json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3])
