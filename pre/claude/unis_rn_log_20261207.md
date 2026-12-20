# UNIS RN log 2026-12-07 (ANJ exit, Nellson Anjou to UNIS)

Direct entry. PO No. and Reference = TO number. Cases = NetSuite packs.

## Saved
| TO | RN | Lines | Cases | Cross check |
|---|---|---|---|---|
| TO3589 (TL-ANJ-CHI-06-UNIS, stop 2 of 2) | RN-50514 | 13 | 194 | Pass 12/7 17:40: Imported, PO/Ref TO3589, no Valley View/889, lines match NetSuite TO3589 |

RN-50514 history: saved 12/7 with EPG-S 5 CS + BS1005 3 CS; same evening Derek moved EPG-S to Assemblers and the other UNIS lines onto TO3589, so 12 lines were added and EPG-S removed. Lines: BS1005 3, FC0918 3, FC0919 49, FC0901 1, FC2068 8, FC2053 1, FC0932 1, FC2051 1, FC0904 1, PT5457 42, FC2059 4, FC0926 10, PT5443 70 (CS). CS weights match NetSuite pack sizes on every line.

## Not needed
- TO3586 is now Anjou -> Assemblers (no RN). The NC1639 missing UNIS item no longer matters for this move.

## Method learned (RN line edits)
PUT /v2/joliet/bam/inbound/receipt/{RN} does not change lines. The form's own endpoints do: POST /v2/joliet/bam/inbound/receipt/{RN}/item-line with {itemSpecId, ItemName, desc, filterItem, unitId, unitName "CS", qty (string), titleId, goodsType "GOOD", createTimestamp} adds a line; DELETE /v2/joliet/bam/inbound/receipt/{RN}/item-line/{lineId} removes one. Read back with GET after each change.

## Item choices
FC2068 -> ITEM-5234810 (twin ITEM-5237325 has no stock); FC0901 -> ITEM-5234807 (05506); FC0918 -> ITEM-2618562 (10J081-721).

# UNIS DN log 2026-12-07 (held ASMB trucks, Derek "make those now" 6:04pm ET)

Direct entry, POST /v2/joliet/bam/outbound/order, headers Content-Type + Authorization (raw cp-token) only, no facility header. Ship to/from copied from DN-4516101 (Assemblers, 8601 W 47th St, McCook IL 60525; ship from ADDR-137746 Joliet). Reference = PO No. = TO number. Buyer Item ID = NetSuite TO line Receiver ID (matches Paul's coverage plan on every line). No dates.

## Saved
| TO | DN | Lines | Cases | Cross check |
|---|---|---|---|---|
| TO5308 (UNIS-07, pickup 12/10) | DN-4529579 | 8 | 1,069 | Pass 12/7 6:05pm: Imported, Regular Order, Truckload, ship to Assemblers, no Valley View/889, one DN for TO5308, every line item/CS/qty/buyer ID matches NetSuite, WISE weight = NetSuite lb |

Lines: PT5435 530 (ITEM-5201029 Genu-In Life), PT5430 240 (ITEM-5201012), PT5457 120 (ITEM-5201039), FC2068 125 (ITEM-5234810), FC0933 22 (ITEM-5201041), FC0918 21 (ITEM-2618562), FC0904 9 (ITEM-5201021), FC2057 2 (ITEM-2618541, 43 cs available after LT5083 received).

| TO5311 (UNIS-10, pickup 12/22) | DN-4529688 | 1 | 161 | Pass 12/7 6:45pm: PK0365 cartons only (ITEM-5237180, buyer PK0365), 220 cs available |
| TO5307 (UNIS-06, pickup 12/11) | DN-4529689 | 8 | 1,024 | Pass 12/7 6:45pm: PT5435 480, PT5430 240, PT5457 160, PT5474 70 (ITEM-5234690), PK0372 38 (ITEM-5237205), FC0260 29 (ITEM-2618553, two NetSuite lines 17 + 12 merged), FC2053 5 (ITEM-5234681), FC0930 2 (ITEM-5234800) |

Derek 12/7 6:41pm: "Take the red velvet wrappers off the truck as well as make the fudge brownie DN anyway."
- TO5311: PK0344 line (114 cs, 957,600 ea) removed in NetSuite (REST replace item sublist keeping line 1); read back: only PK0365 161 cs / 4 pal remains. Wrappers go vendor-direct to ASMB on LT5304 (Sky Kim).
- TO5307: built with FC0260 at 0 of 29 CS available at UNIS (WISE 12/7 6pm). UNIS cannot commit that line until LT4665/LT4762/LT5191 lands; the truck ships short of fudge brownie if it does not land by the 12/11 pickup.

## Weight warnings (UNIS item fixes)
- PK0365 ITEM-5237180: WISE CS 29.66 lb vs NetSuite pack 32.536 lb (9%).

# UNIS RN log 2026-12-07 (Nellson ONT move, Nellson Ontario to UNIS; Derek G2 yes 6:38pm, "do those two things" 6:52pm)

Direct entry, POST /v2/joliet/bam/inbound/receipt, Authorization = raw cp-token (the "Bearer " form returned 401 tonight). PO No. and Reference = TO number. Cases = NetSuite packs; every WISE CS weight equals the NetSuite pack size (0% gap). Step 0 open-RN sweep not run this batch; WISE would have refused a duplicate PO No.

| TO | RN | Lines | Cases | Cross check |
|---|---|---|---|---|
| TO3595 (TL-ONT-CHI-04-UNIS, pickup 12/11, drop 12/15) | RN-50515 | 1 | 950 | Pass 12/7 6:58pm: Imported, PO/Ref TO3595, Joliet path, no Valley View/889, PT5439 ITEM-5201027 950 CS |
| TO3596 (TL-ONT-CHI-05-UNIS, pickup 12/14, drop 12/18) | RN-50516 | 7 | 873 | Pass 12/7 6:58pm: Imported, PO/Ref TO3596, PT5439 843, FC0908 12, FC0927 4, FC2059 4, FC0923 4, FC0905 3, FC0914 3 (CS) |

Item choices: FC0927 has a twin under another customer (ITEM-5237330, ORG-844159); used David's ITEM-2618572 (ORG-800899).
