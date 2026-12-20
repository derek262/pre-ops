# HS 12/7 — Hershey small movement (run state)

As of 2026-12-03 00:30 ET. Status: LIVE. Outbound TOs posted + UNIS DN-4513976; return-leg TO5291 + UNIS RN-50419; co-man notice in Derek's Gmail drafts; run on the Production Readiness Dashboard.

- Board: https://claude.ai/artifact/H3SaBY51K5p62sG3irjfQa (slug 81e97728-b364-4b88-9ba7-ebadb16afbef). G1 approved hash d0514058 (2026-12-03 04:04 UTC). Return leg added after G1 on Derek's chat ask.
- Plan of record: Paul's HS 11.30–12.14 Coverage Plan (2026.11.30), exactly as sent. Barsoft 131 bags / 4,332.039 lb; plan specs.
- Hershey POs: 148473 (UNIS lines), 148474 (Summit lines).

## Rulings (board 12/3)
sla Mon 12/7 · transit 1 calendar day rolled to next open receiving day · stack limit 3 · EPG-C as Tote (2 ea) · header employee Jonathan Yue (37429)

## Truck UNIS-01 — round trip, one reefer
Leg 1: pickup Fri 12/4 UNIS then Summit → Mon 12/7 Hershey's Ice Cream - Cameron (10 pallets, 16,124 lb net).
Leg 2: pickup Mon 12/7 Hershey Middletown (NS "Hershey's Ice Cream", 126) → Tue 12/8 UNIS (16 pallets est.).

## TOs (read back OK)
| TO # | internal id | externalId | From → To | Lines | Pallets | WISE |
|---|---|---|---|---|---|---|
| PO # 148473 | 644800 | TL-HS-1207-UNIS-01 | UNIS → Cameron | Allulose 5,732.02 lb; Barsoft 4,332.039 lb (131); EPG-C (Tote) 2 ea; DSP 200 lb | 8 | DN-4513976 |
| PO # 148474 | 644900 | TL-HS-1207-UNIS-01-SUMMIT | Summit → Cameron | Cookie Dough 210 lb (6); Variegate 1,650 lb (33) | 2 | n/a |
| TO5291 | 644801 | TL-HS-1207-UNIS-01-RETURN | Hershey Middletown → UNIS | PK0268 Ice Cream Master Case 8ct RSC (item 2390) 11,334 ea | 16 (est. 750/pallet) | RN-50419 |

TO5291 flag: NetSuite on hand at Hershey's Ice Cream for item 2390 is 6,873 ea vs 11,334 on the TO.

## WISE (API, 12/3)
- DN-4513976: Imported; ref "PO # 148473", PO "PO 148473", Truckload, ship to Hershey's Ice Cream - Cameron St; CS AG9955 (tote) 2, 1009511 131, EPG-C 2, DSPANH-001 4; buyer item IDs R30986/R30992/R30999/R30990. Cross check passed.
- RN-50419: Imported; first RN by API (POST /v2/joliet/bam/inbound/receipt {customerId,titleId,referenceNo,poNo,source,itemLines[{titleId,itemSpecId,unitId,qty}]}); Z1015656-1 (PK0268) 11,334 CS (CS = each). Receipt Type left blank for WISE.

## Dashboard (published 12/3 00:28, artifact version 1796275719-50a9)
- Run "HS 12/7": RULES.runs coman HERSHEY, build/SLA 2026-12-07; runmap memo_re "HS-1207"; BASE.req plan totals; NS/NSD for PO # 148473 + PO # 148474 (ship 12/4, drop 12/7, PF); EXT.to (DN-4513976 IMPORTED, 8 plt; Summit 2 plt); EXT.orig 12/7; EXT.rides PO # 148474 → PO # 148473 (one truck). Shows 1 truck, 6 ingredients Pending shipment.
- TO5291 (return leg) intentionally not tagged to the run.
- refresh_dashboard.py TOKEY now also matches "PO # 14xxxx" so daily refreshes keep Hershey TOs (backups *_pre-HS1207 in dashboard_tools).
- Live artifact was newer than the folder file (286,698 vs 277,183 bytes); patch was applied to the LIVE page and the folder v4 now matches it (md5 16028d2f…). Backup: Production_Readiness_Dashboard_v4_2026-12-03_pre-HS1207_backup.html; new dated copy _2026-12-03_HS1207.html.

## Co-man notice — Gmail draft (12/3), round trip
- Gmail draft id r7072805985208684963, To Tabitha + Tim, Cc manufacturing@, attachment "Hershey Truck List HS 12-7.xlsx".
- Claude Doc https://claude.ai/artifact/L4Mw6ePpG2WvMBenWvsk5X · Google Doc https://docs.google.com/document/d/1ikGxgkTG5m6CERCN13hEn2PX5WUOpIoqskjPA5hBRWM/edit
- Truck List builder change: optional truck "dest" for return-leg bands — not yet written back to claude/truck_list_build.py.

## Flags for Tabitha (not in the notice)
PO item refs differ from plan specs: BS1048 vs BS1049, 305226-2002 vs 305226-2000, 2P62-RXL vs 2P62-SCH-P; Barsoft PO 132 bags vs plan 131. Shipping the plan.
