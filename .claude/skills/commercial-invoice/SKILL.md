---
name: commercial-invoice
description: >
  Fills out Canada Customs Invoice (form CI1/BSF189) PDF forms for David Protein
  shipments to Nellson Anjou (Montreal). Use this skill whenever Rachael asks to
  "fill out a commercial invoice", "create an invoice for a TO", or shares a NetSuite
  Transfer Order screenshot. The skill handles looking up HS codes, COO, item pricing,
  pack counts, and weights automatically from reference files, and saves the completed
  PDF named COMMERCIAL_INVOICE_TO[number].pdf.
---

# Commercial Invoice Skill

## Overview

This skill fills out Canada Customs Invoices (form CI1/BSF189) for David Protein shipments
from US locations to Nellson Anjou (Montreal, Quebec, Canada). Each invoice starts from
the base template, applies standard fields, then fills in shipment-specific fields from
a NetSuite Transfer Order (TO) screenshot plus reference files.

## Reference Files (in Cowork Folder)

Always look for these files in the user's Cowork Folder:
- `COMMERCIAL_INVOICE_BaseTemplate.pdf` — Pre-filled template with standard fields
- `COMMERCIAL INVOICE_Template.pdf` — Blank original (fallback if base template missing)
- `HS CODE DAVID'S.xlsx` — HS codes and country of origin for each ingredient
- `Linus Technology - Item Master (2).xlsx` — Pack sizes (col U) and prices per lb (col AI)
- `Locations612.xls` — Location name → City, State lookup (XML-formatted .xls, parse with xml.etree)

If the base template is missing, rebuild it from the blank template using the base fields below.

## PDF Form Field IDs

The form has these fillable field IDs:
- `vendor` — Section 1: Vendor
- `dateofship` — Section 2: Date (format: yyyy/mm/dd)
- `otherref` — Section 3: Other references (pre-filled)
- `consignname` — Section 4: Consignee
- `purchname` — Section 5: Purchaser
- `countrship` — Section 6: Country of transhipment
- `countorig` — Section 7: Country of origin
- `transportation` — Section 8: Transportation
- `conditionsofsale` — Section 9: Conditions of sale
- `currencyofsettle` — Section 10: Currency
- `11a`–`11k` — Section 11: Number of packages (one row per item)
- `12a`–`12k` — Section 12: Item description (one row per item)
- `13a`–`13k` — Section 13: Quantity (one row per item)
- `14a`–`14k` — Section 14: Unit price (one row per item)
- `15a`–`15k` — Section 15: Total (one row per item)
- `net16` — Section 16: Net weight total
- `gross16` — Section 16: Gross weight total
- `invoicetot17` — Section 17: Invoice total
- `origname` — Section 20: Originator
- `chec22` — Section 22: Checkbox (fields 23–25 not applicable)

## Standard Base Fields (Same on Every Invoice)

These never change — always include them:

```
vendor:         LINUS TECHNOLOGY MERGERSUB LLC
                169 MADISON AVE STE 2523
                NEW YORK, NY 10016
                Rachael Stockel, rachael@davidprotein.com

consignname:    LES ALIMENTS MULTIBAR INC (Nellson Anjou)
                9000 boul. des Sciences, Montreal, Quebec H1J 3A9
                Francois Portelance, Francois.Portelance@nellsonllc.com

purchname:      LES ALIMENTS MULTIBAR INC (Nellson Anjou)
                9000 boul. des Sciences, Montreal, Quebec H1J 3A9

origname:       LES ALIMENTS MULTIBAR INC (Nellson Anjou)

otherref:       CUSTOM BOND ON FEDEX FILE - FedEx Trade Networks
countrship:     N/A
conditionsofsale: Transfer/Movement only
currencyofsettle: USD
```

## Unique Fields Per Shipment

Extract these from the NetSuite TO screenshot and reference files:

### Section 2 — Date
Use the **Pickup Date** from the NetSuite screenshot, formatted as `yyyy/mm/dd`.
Example: 3/26/2026 → `2026/03/26`

### Section 7 — Country of Origin
If all items share the same COO, fill it here. If mixed, leave blank (origins are noted in Section 12).

### Section 8 — Transportation
Format as two lines:
```
TRUCK
[City], [State]
```
Look up the "From Location" from the NetSuite screenshot in `Locations612.xls`.
Parse as XML (it's XML disguised as .xls):
```python
import xml.etree.ElementTree as ET
ns = {'ss': 'urn:schemas-microsoft-com:office:spreadsheet'}
tree = ET.parse('Locations612.xls')
# Find rows where Name column matches the From Location
```
Match the location name to get City and State/Province.

### Sections 11–15 — Line Items

For each item in the NetSuite TO, fill one row (a, b, c, ...):

**Section 11 — Number of Packages**
```
# packs = round(qty_lbs / pack_size_lbs)
```
Look up `Pack Size (Lbs)` in column U of the item master by matching the Spec ID (column E).
Note: some pack size cells contain Excel formulas like `=CONVERT(15,"kg","lbm")` — evaluate these manually (15 kg × 2.20462 = 33.07 lbs).

**Section 12 — Item Description**
Format: `[DESCRIPTION] - HS: [code] - COO: [country]`

Look up the item in `HS CODE DAVID'S.xlsx` by matching item description or spec code.
Use the description from the HS codes file (not the item master name).
Example: `MALTITOL SYRUP - HS: 2905.44.00 - COO: CHINA`

If an item is not found in the HS codes file, fill in `[ITEM NAME] - HS: [TBD] - COO: [TBD]`
and flag it to the user.

**Section 13 — Quantity**
Use the qty and units directly from the NetSuite TO screenshot.
Example: `2,866 LBS`

**Section 14 — Unit Price**
Look up `Price ($) / Lb` from column AI of the item master by matching Spec ID (column E).
**Always use the item master price, not the transfer price shown on the TO.**
If the item master shows $0 or the item isn't found, flag it to the user before proceeding.

**Section 15 — Line Total**
```
total = qty_lbs × price_per_lb  (round to 2 decimal places)
```

### Section 16 — Total Weight
Sum all quantities (net and gross are the same value):
```
net16 = gross16 = sum of all item quantities in lbs
```
Format with commas: e.g., `6,069`

### Section 17 — Invoice Total
Sum all Section 15 line totals:
```
invoicetot17 = sum of all line totals
```
Format: e.g., `42,406.45`

## Python Code Pattern

Use pypdf to fill the form:

```python
from pypdf import PdfReader, PdfWriter

reader = PdfReader('COMMERCIAL_INVOICE_BaseTemplate.pdf')
writer = PdfWriter()
writer.append(reader)

writer.update_page_form_field_values(
    writer.pages[0],
    {
        'dateofship': '2026/03/26',
        'transportation': 'TRUCK\nCity, ST',
        'countorig': 'USA',
        '11a': '84', '12a': 'NSA DARK CHOC CHUNKS - HS: 1806.90.99 - COO: USA',
        '13a': '2,100 LBS', '14a': '6.02', '15a': '12,642.00',
        # ... more rows ...
        'net16': '6,069', 'gross16': '6,069',
        'invoicetot17': '42,406.45',
    },
    auto_regenerate=True
)

with open('COMMERCIAL_INVOICE_TO130.pdf', 'wb') as f:
    writer.write(f)
```

## Output

- Save completed invoice directly to the user's Cowork Folder
- Name: `COMMERCIAL_INVOICE_TO[number].pdf` where TO number comes from the NetSuite screenshot
- Also keep `COMMERCIAL_INVOICE_BaseTemplate.pdf` up to date in the Cowork Folder

## Flagging Issues

Before filling, flag these to the user and wait for confirmation:
1. Any item not found in the HS codes file (HS code unknown)
2. Any item with $0 price in both the TO and item master
3. Any location not found in Locations612.xls

## Notes on Reference File Formats

- **Item master**: Header is on row 6 (rows 1–5 are title/notes). Spec ID is column E (index 4). Pack Size is column U (index 20). Price/Lb is column AI (index 34).
- **HS codes file**: Headers on row 1. Columns: Nellson Item #, David's Item #, Description, Description 2, HS Code, COO. Match by description when item numbers don't align.
- **Locations612.xls**: XML format despite .xls extension. Parse with `xml.etree.ElementTree`. Columns: Name, Phone, City, State/Province, Country.
