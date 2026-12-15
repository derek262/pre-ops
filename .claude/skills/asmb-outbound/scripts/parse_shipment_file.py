#!/usr/bin/env python3
"""
Normalize an ASMB "Shipment Item" export (CSV or Excel) into one common shape,
regardless of which of the column layouts ASMB happens to have used this time.

Known layouts so far:
  Layout A (older, cumulative CSV):
    Actual ship date, Site name, Ship Order reference number,
    Ship Order Ship to address, Lot code, Item code,
    Default unit of measure, Case quantity

  Layout B (newer, CSV or Excel, delta or full pulls):
    Shipment, Ship Order ID, Actual ship date, Ship to, Item code,
    Item description, Lot code, Base quantity, Base unit of measure,
    Case quantity, Case unit of measure, Ship Order reference number,
    Ship Order Ship to address

If a new file comes in that doesn't match either layout, this script will raise
a clear error naming the columns it found — update COLUMN_ALIASES below rather
than writing a one-off parser, since the next file will probably look similar
to either this new layout or one of the existing ones.

Usage:
    python parse_shipment_file.py <path/to/file.csv|.xlsx> [--to TO123 TO124 ...]

Output: prints a normalized table (one row per TO/item/lot) as JSON to stdout.
Each row has: to_ref (extracted TO number, e.g. "TO751"), raw_reference,
ship_date (YYYY-MM-DD), ship_to, item_code, item_description, lot_code,
base_qty, base_unit, case_qty, case_unit.

If --to is given, only rows matching those TO numbers are included (still
useful to run without --to first, to see the full set of TO references in the
file before deciding what's in scope).
"""

import sys
import re
import json
import csv
import argparse
from datetime import datetime
from pathlib import Path

# Map from a normalized lowercase column name to canonical field name.
# Add new aliases here rather than writing a new parser branch.
COLUMN_ALIASES = {
    "actual ship date": "ship_date_raw",
    "site name": "ship_to",
    "ship to": "ship_to",
    "ship order reference number": "raw_reference",
    "ship order ship to address": "ship_to_address",
    "lot code": "lot_code",
    "item code": "item_code",
    "item description": "item_description",
    "default unit of measure": "case_unit",  # older layout: this IS the case unit
    "case quantity": "case_qty",
    "case unit of measure": "case_unit",
    "base quantity": "base_qty",
    "base unit of measure": "base_unit",
    "shipment": "shipment_id",
    "ship order id": "ship_order_id",
}

TO_PATTERN = re.compile(r"TO\d+(?:-\d+)?")

DATE_FORMATS = [
    "%Y-%b-%d %I:%M %p",  # 2026-Jul-13 01:49 PM
    "%Y-%m-%d %H:%M:%S",
    "%m/%d/%Y",
]


def parse_date(raw):
    if raw is None or raw == "":
        return None
    raw = str(raw).strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    # Excel sometimes hands back a datetime object already (openpyxl with data_only=True)
    return raw


def extract_to_ref(raw_reference):
    if not raw_reference:
        return None
    m = TO_PATTERN.search(str(raw_reference))
    if not m:
        return None
    token = m.group(0)
    # strip numeric truck-split suffixes like TO763-1 -> TO763
    return re.sub(r"-\d+$", "", token)


def normalize_header(header_row):
    mapping = {}
    unrecognized = []
    for idx, col in enumerate(header_row):
        key = str(col).strip().lower()
        if key in COLUMN_ALIASES:
            mapping[idx] = COLUMN_ALIASES[key]
        else:
            unrecognized.append(col)
    return mapping, unrecognized


def read_csv_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = list(reader)
    return header, rows


def read_xlsx_rows(path):
    import openpyxl

    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[wb.sheetnames[0]]
    all_rows = list(ws.iter_rows(values_only=True))
    header = list(all_rows[0])
    rows = [list(r) for r in all_rows[1:]]
    return header, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", help="Path to the ASMB shipment export (.csv or .xlsx)")
    parser.add_argument("--to", nargs="*", default=None, help="Only include these TO numbers (e.g. TO751 TO752)")
    args = parser.parse_args()

    path = Path(args.file)
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        header, raw_rows = read_xlsx_rows(path)
    else:
        header, raw_rows = read_csv_rows(path)

    col_map, unrecognized = normalize_header(header)

    if "raw_reference" not in col_map.values() or "item_code" not in col_map.values():
        print(
            f"ERROR: couldn't find required columns (Ship Order reference number, Item code) "
            f"in this file's header: {header}\n"
            f"Unrecognized columns: {unrecognized}\n"
            f"Update COLUMN_ALIASES in this script to handle this new layout.",
            file=sys.stderr,
        )
        sys.exit(1)

    to_filter = set(args.to) if args.to else None
    output = []
    seen_refs = set()

    for row in raw_rows:
        record = {}
        for idx, field in col_map.items():
            if idx < len(row):
                record[field] = row[idx]

        raw_ref = record.get("raw_reference", "")
        to_ref = extract_to_ref(raw_ref)
        seen_refs.add(to_ref if to_ref else f"(no TO#: {raw_ref!r})")

        if to_ref is None:
            continue  # out of scope: no TO reference at all (e.g. sample shipments)
        if to_filter and to_ref not in to_filter:
            continue

        case_qty = record.get("case_qty")
        base_qty = record.get("base_qty", case_qty)  # older layout has no separate base_qty
        base_unit = record.get("base_unit", record.get("case_unit"))

        output.append({
            "to_ref": to_ref,
            "raw_reference": raw_ref,
            "ship_date": parse_date(record.get("ship_date_raw")),
            "ship_to": record.get("ship_to"),
            "item_code": record.get("item_code"),
            "item_description": record.get("item_description"),
            "lot_code": record.get("lot_code"),
            "base_qty": float(base_qty) if base_qty not in (None, "") else None,
            "base_unit": base_unit,
            "case_qty": float(case_qty) if case_qty not in (None, "") else None,
            "case_unit": record.get("case_unit"),
        })

    print(json.dumps({
        "rows": output,
        "unique_to_refs_in_file": sorted(r for r in seen_refs if not str(r).startswith("(no TO#")),
        "row_count": len(output),
    }, indent=2))


if __name__ == "__main__":
    main()
