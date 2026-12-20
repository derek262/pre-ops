# UNIS DN log 2026-12-14 (YaYA Dec trial truck)

Direct entry via API, POST /v2/joliet/bam/outbound/order. Derek "create the DN using API" 9:48am ET. Release to UNIS on TO3641 unticked before entry (integration had not synced; no UNIS Identifier) to avoid a duplicate DN.

## Saved
| TO | DN | Lines | Cases | Cross check |
|---|---|---|---|---|
| TO3641 (TL-YAYA-1217-UNIS-01, pickup 12/14) | DN-4551680 | 4 | 53 | Pass: Imported, Regular Order, Truckload, ship from ADDR-137746 Joliet, no Valley View/889, one DN for TO3641, lines match NetSuite |

Lines: FC2054 5 CS (ITEM-5234699, 43.4 lb CS), BS1060 21 CS (ITEM-5237441, 55.12), FC2075 20 CS (ITEM-5234809, 50), FC2087 7 CS (ITEM-5234697, 45.9). All CS weights match NetSuite pack sizes. WISE available 12/14 9:50am: 207 / 160 / 200 / 600 CS.

Ship to put directly on the DN (no stored YaYA ship to): YaYA Foods Corp. - Horner Avenue, 322 Horner Avenue Unit 1, Toronto ON M8W 1Z3, CA. Reference TO3641; PO No. = YaYA POs PO75147 | PO74678 | PO74679 | PO74680. No dates.

## Item choices
FC2054 twins: ITEM-5234699 (stock 207, 43.4 lb) over ITEM-5237322 (no stock, 43 lb). FC2087: ITEM-5234697 active (ITEM-5234695 inactive). FC2075 WISE desc carries Cargill 100000211, confirming YaYA item 100000211DV = Gerkens.

## Open
- No Receiver ID on any TO3641 line, so Buyer Item ID left blank on all 4 DN lines.
- Not on truck: PM5353 DKP (PO75148) and PM5553 Sodium Citrate (PO75149): 0 at UNIS in NetSuite; open UNIS POs LT5070/LT5310/LT5311 (DKP) and LT5216 (SC) unreceived.
