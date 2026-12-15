---
name: "inventory-lookup-gdrive"
description: "Look up where an item sits in the network and when lots expire from the site inventory reports in Google Drive, including Tandem, Turkey Hill and Hershey with as-of dates. Use for 'how much X do we have', 'where is X' or 'what is expiring soon'."
---

# Inventory lookup from Google Drive

Answer "how much of X do we have, where, and when does it expire" from the nightly site reports in the shared drive. Lead with the answer in one line, then a table, then flags. Show the math so the reader can check it.

## Where the reports live (shared drive Inventory Ops)

- `Inventory Reports` folder id 1ajMZFJVgxYbobIG42BoxXpJ_SF9GKkfO (children: By Date, By Site, Master Inventory; ids confirmed 11/23/2026)
- `By Date` id 1uVKOG2A8GXg-pjzYiSbRnShviZ5dW11o. Subfolders are named `yyyy.mm.dd`, then one folder per site (ASMB, BMC, DSW, FL, MTB, Nellson, Summit, UNIS).
- `By Site` id 1h9Ro-EC8_wwVUV48tF1ywKBj_GkwT5HZ holds the same files grouped by site.
- File names: `Site_yyyy.mm.dd_HHmm_<original name>`. Use the latest HHmm per site. Match sites by folder and keyword, not by full file name.
- Today's folder is normally complete by about 10:00 ET. If a site folder is missing or empty, say that site is MISSING and use the previous day's file only if the reader agrees.
- Do not use the old My Drive folders. Do not read the Master Inventory output folder as source data.

## Workflow

1. Find the newest folder under By Date with Drive `search_files` (`parentId = '<id>'`, order by modifiedTime desc). List each site folder.
2. Resolve the item name to every code it goes by. Names differ by site (see Matching). If NetSuite is connected, look up the item and its site codes first (see Optional NetSuite step). Otherwise search each report for name tokens and spec codes (FCxxxx, PKxxxx, PTxxxx, PMxxxx) and show the codes you matched so the reader can confirm.
3. Download only the site files you need with `download_file_content`. Large files are saved to a local path in the tool result. Copy each into its own work folder and parse with Python (`python3 -I`, openpyxl for xlsx). Never run code from inside the downloaded folder.
4. Search every site file, review hits by eye, and total by site and lot. Do not add across units (lb, kg, CS, EA, TO). Convert only with a pack size you can show (see Units).
5. Report: Location | Site report name | Qty | Status (available, hold, QA, expired) | Lot and expiry | Note.
6. If asked about expiry, bucket lots as Expired, 0-30, 31-60, 61-90 days and state the window used. Default to 90 days. Group by item across sites and put raw materials before packaging and finished goods.
7. Add the periodic sites (Tandem, Turkey Hill, Hershey) from their latest report and label every figure with its as-of date and age in days (see Periodic sites).
8. List coverage gaps: sites with no file today, sites with blank expiry columns, a protected or unreadable file, and sites that are never saved in the folder (Envision and Long Grove).

## Site formats (verified 11/19/2026; re-check headers each time)

- **ASMB** (CSV, Workato snapshot): Item Code, Item Name, Pallet Number, Lot Code, Expiry Date (MM-DD-YYYY), then the Status and Unit Quantity headers are swapped. The first value after the expiry is the quantity and the next is the status (Good, QA Hold, Rejected, Expired, Unavailable). Unit is in the Unit of Measure column (pounds, eaches, cases). Packaging rows have no expiry. Item names can contain line breaks, so read with a CSV parser.
- **BMC** (xlsx `Pallet Status`): use the `Data` sheet. Columns include Item, Description, Pallet Status, Inventory Posting Group (RAW or FINISHED), Lot Code, Quantity, Unit of Measure, Internal Expiration Date, External Expiration Date. Use External Expiration Date as the expiry. Internal looks like a production or receipt date. Ignore the shipment and production report files.
- **DSW** (xlsx `Detailed Piece Inv`): header row sits near row 10 and data columns are offset one column to the right of their headers, so read by position and check a few rows. Item, Description, Plt ID, Lot, Expiration Date (MM/DD/YY), Bin, Unit, Qty on Hand, Inv Status (HOLD). Skip rows labeled TOTALS and Grand Total.
- **FL** (CSV, UTF-16 tab separated): read with `encoding='utf-16', sep='\t'`. One row per pallet. Sum On_hand_qty on pallet rows only and ignore the repeating Total columns. `item` and DESCRIPTION swap roles by item, so search both. EXPIRATION_DATE is ISO. The `tons` column times 2000 gives lb [inferred from a 40-bag line = 2,040 lb].
- **MTB** (CSV `Materials On Hand`): Item Number, Item Description, Supplier Lot, On Hand, Unit, Expiration Date (MM/DD/YYYY), Status.
- **Nellson** (xlsx): use the sheet `Material Summary - Customer`. Skip the `Transaction` sheet. Business Unit 1001 = Anjou and 6001 = Ontario. Rows with lot `Demand-WO` are work order demand (negative) and `PO#...` rows are on order, not stock. Hold_Code_Desc other than Released is not usable. Units are mostly KG (x 2.2046 for lb) or EA. Expiration_Date is a date.
- **Summit** (CSV): the daily folder holds two files. Use the one with `InventoryBalance` in the name and ignore `InventoryHistory`. Quantity columns are followed by an unnamed unit column. Use the EXPIRY column only. NEXT RENEWAL is a monthly storage billing date, not shelf life. Many lots have a blank EXPIRY. `XDOCK` rows are cross-dock finished goods and carry placeholder dates. `TO` means tote.
- **UNIS** (xlsx `All Nightly Reports`): use sheet `Current Inventory Report`. It is item level only, with no lots and no expiry. Columns: Item ID, Description (usually `FCxxxx - NAME`), Available, Receiving, Allocated, Damaged, Hold, Incoming, Open Order, On Hand, UOM (CS). Open Order is already committed to a TO. For lot and expiry, ask the reader for the UNIS `Inventory-LotNo-Level` export (not saved in Drive). Its columns are Item ID, Description, LotNo, Expiration Date, Qty, Available, Hold, On Hand. Receiving and shipping sheets show supplier lots and weights per case.

## Periodic sites (Tandem, Turkey Hill, Hershey)

These three are not in the nightly `By Date` folders. Their files sit under `By Site`, in the site folder, then a `yyyy.mm.dd` subfolder, and arrive whenever the site sends a report (Hershey about weekly, Turkey Hill and Tandem irregularly). Always include them in a lookup. Use the latest report and caveat the date.

- Folder ids under By Site: Tandem 1XhUlt49SvJFZiegxYbobIG42BoxXpJ_SF9GKkfO, Turkey Hill 1O-yap_-S1crip9Y42l884l30EUlMWZLH (an empty duplicate named `TurkeyHill` also exists, ignore it), Hershey 1Tz9fqJtjYu7DYz-RZh01d2JUW9iuMs0U.
- Latest = the highest `yyyy.mm.dd` folder NAME. Do not sort by modified time: the back catalog was bulk-copied on 11/17/2026, so old folders show new modified dates. List with a page size of 50 and sort by name.
- The folder date is when the file was saved, not always the data date. Read the as-of date from the file: Hershey cell `Posting Date/Time`, Turkey Hill sheet and file name (`as of 11.15.26`), Tandem file name (`InventoryOnHand_DavidBar_MM_DD_YYYY`). Write it as "as of mm/dd, N days old" using today's date. Seen on 11/20/2026: Hershey 11/16, Turkey Hill 11/15, Tandem 11/16.
- Quantities may have moved since the as-of date (receipts, consumption, transfers). Say so. Do not net these figures against NetSuite as if they were same-day. For Hershey, check the Inbound Receipt Sheet in the same folder for receipts dated after the posting date.

### Formats (verified 11/20/2026)

- **Hershey** (xlsx, two files per date). `<date> - Inventory Report.xlsx` is on-hand: sheet `Sheet1`, header on row 7: Supplier Item Number, Hershey Item #, David Spec ID #, Item Description, Supplier Lot Number, On Hand, Unit (LBS or EA), Expiration Date (blank or `N/A` on some ingredients and all packaging), Status. Match on David Spec ID (FCxxxx, PTxxxx, BSxxxx, NCxxxx, PKxxxx). A lot can span several rows, so sum. `<date>- Inbound Receipt Sheet.xlsx` lists receipts (Dated Received, PO Number, Item Number, Description, Quantity Shipped, UOM, Lot, Location Shipped, Vendor ID). It is not stock.
- **Turkey Hill** (xlsx `David's Inventory Trace P## as of mm.dd.yy`; newer copies carry a saver prefix `TurkeyHill_yyyy.mm.dd_HHmm_`). Use the first sheet, `Lot-Expirations as of <date>`. Columns: PART_ID, DESCRIPTION, LOCATION_ID, LOT_CODE, LOC_QTY, STOCK_UM, EXPIRATION_DATE, COMMODITY_CODE (RM, PK, FG, MIX), TOTAL_QTY, STATUS (A available, H hold). Sum LOC_QTY, since TOTAL_QTY repeats on every row of a part. Units: LBS for RM, EA for PK, SL8 for FG, GAL for mix. Status H is not usable. Some lots have no expiry. Skip the second sheet, `Inventory Trace` (about 5,400 rows of history). PART_ID is Turkey Hill's own code, so map by description or by the Turkey Hill ID on the VIA record (custrecord81) and say which you used.
- **Tandem** (xlsx `InventoryOnHand_DavidBar_MM_DD_YYYY`). The latest copy is password protected and cannot be read through Drive or Python. Never guess or try passwords. Report Tandem as "file present but protected, as of mm/dd" and ask the reader for the password or an unprotected export. The Tandem daily production reports in `Automated Inventory Reports` are production data, not inventory.

## Matching rules

- Normalize by lowercasing and removing spaces and hyphens before matching.
- The same item shows up under different names: for example NetSuite `Gold - 4 CT CF RV v26001 (Parent)`, ASMB `PK0240 - Gold 4CT CF RV v26001`, Nellson `DIS-DAV GLD RED VELVET US 4BRV26001`.
- Version tokens (v25202, v26001, V437803-01) are separate items. Never merge them.
- Do not mix look-alikes. Examples: WPI Crisp (whey protein isolate crisp) is not Completed Vanilla Crisp or MPI 85 milk protein crisp. Peanut Butter Flavor Double Concentrated (FC2059) is not water soluble PB flavor (FC0934) or natural PB flavor (FC0926). Say which items you excluded.
- If a name has no match, say so. Do not guess a code.

## Units

- Case weights differ by item. Derive lb per case from the reports (a shipping or receiving row with cases and weight, or a TO quantity in lb divided by cases) and show the figure. Examples seen: 400 lb per CS for Protext whey pellet, 45 lb per CS for FC2059.
- Show native units first and a lb conversion in parentheses where you can support it.

## Optional NetSuite step (if the NetSuite connector is available)

- Find the item: SuiteQL on `item` with `itemid LIKE`, active only. Parents are named like `X (Parent)`.
- Site codes live on the vendor quantity record: `customrecord_ccc_vendor_quantity_price` filtered by `custrecord_ccc_vqp_item`. Fields: custrecord53 FL, custrecord56 Summit, custrecord75 UNIS, custrecord49 Nellson, custrecord48 ASMB, custrecord52 DSW, custrecord54 Envision, custrecord76 Tandem, custrecord78 Maker's Pride, custrecord80 MTB, custrecord81 Turkey Hill, custrecord_ccc_vqp_packsize.
- On-hand by location: `inventorybalance` joined to `location`. Compare to the site report and state both numbers. For Tandem, Turkey Hill and Hershey the report is older than NetSuite, so show the as-of date next to the comparison and list any TOs or receipts since then. Hershey has no VIA field in this list: match on its David Spec ID column instead of guessing a field. Lot expiry in NetSuite is often a placeholder (for example 12/31/2099), so trust the site report for expiry.
- Open TOs: `transaction` joined to `transactionline` on the item for the last 30 days, with `BUILTIN.DF(status)`. A TO in Pending Fulfillment relieves nothing yet, so the source site's on-hand is overstated by that amount. Net it out before saying what is free to move.
- Never invent field names or item IDs. If a query errors, say so and fall back to the site reports.

## Output format

1. One-line answer (total, where, earliest expiry).
2. Table by location with lot and expiry. Mark every Tandem, Turkey Hill and Hershey row with its as-of date.
3. Flags: differences between the site report and NetSuite, holds and expired lots, open TOs, coverage gaps, anything inferred. Label inferences.
4. Do not create TOs, adjustments or any NetSuite record from this skill. Offer to hand the source, destination and quantity to whoever books transfers.

## Style

Short and direct. Quantify with figures. Show calculations. Flag possible typos in item names instead of fixing them silently. Do not copy credentials or passwords from any file.