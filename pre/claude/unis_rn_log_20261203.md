# UNIS DN log 2026-12-03 (ASMB 12/21 + 12/28 runs)

Direct entry, POST /v2/joliet/bam/outbound/order, headers Content-Type + Authorization only (no facility header). Ship to Assemblers copied from DN-4450369 (8601 W 47th St, McCook IL 60525). Reference and PO No. = TO number (no buyer PO). Buyer Item ID = Receiver ID from Paul's coverage plan (NetSuite TO lines carry no Receiver ID). Same-spec TO lines merged into one DN line. No dates.

## Saved (all Imported, read back by DN, cross check pass)
| TO | DN | Lines | Cases |
|---|---|---|---|
| TO5301 | DN-4516096 | 4 | 1,193 |
| TO5302 | DN-4516097 | 4 | 818 |
| TO5303 | DN-4516098 | 10 | 881 |
| TO5304 | DN-4516099 | 2 | 7 |
| TO5305 | DN-4516100 | 6 | 1,038 |
| TO5306 | DN-4516101 | 6 | 980 |
| TO5309 | DN-4516102 | 9 | 1,098 |
| TO5310 | DN-4516103 | 2 | 13 |
Total 6,028 CS. One DN per TO confirmed by reference search.

## Not created (stock at UNIS, WISE GOOD AVAILABLE 12/3 5:30pm)
- TO5307 (UNIS-06, pickup 12/11): FC0260 fudge brownie 29 CS needed, 0 available (relies on LT4665 / LT5191).
- TO5308 (UNIS-07, pickup 12/10): FC2057 brown sugar 2 CS needed, 1 available.
- TO5311 (UNIS-10, pickup 12/22): PK0344 wrappers 114 CS needed, 95 available. PK0365 cartons 220 CS available vs 161 (NetSuite shows 0; WISE has stock).

## Item choices
BS1007 -> ITEM-5201061 (406 / 365269ESR, plan shipper ID); FC0901 -> ITEM-5234807 (05506); FC0930 -> ITEM-5234800 (034051020); FC2103 -> ITEM-5237605 Gerkens Sienna (only active FC2103 item; plan shipper ID 100000781 differs, VIA 2525 is Gerkens).
Weight check: NetSuite pack sizes within 1% of WISE CS weights on every item used.
Facility: body has no facility field; same path and headers as the 11/23 DNs that landed at Joliet.
