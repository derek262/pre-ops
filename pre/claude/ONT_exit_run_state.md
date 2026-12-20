# ONT exit (Nellson Ontario to ASMB and UNIS) – run state

Updated Mon 12/7 19:05 ET · phase: Phase 5 done (dashboard live); daily monitoring from here

- Source: Paul's "ONT Movement Plan 2026.12.07", section A only. Section B mastercases (PM5377 6x4, PM1771 6x12) held pending Rachael; not on the board.
- Totals (section A): 104,797 lb + 27,000 ea SPB to ASMB; 80,480 lb to UNIS (lb and ea not summed).
- Board: https://claude.ai/artifact/KLL6D2MANfboU1B8C6MXyQ (slug 9477645a-762d-4669-a18f-145e309eec0f). Approved by Derek 12/7 23:27 UTC, hash 11dd8f90, verified against the plan before posting.
- Naming (Derek 12/7): never say "ONT exit" in Slack, emails or truck lists for this run; it is "Nellson ONT" (Paul's own label). Project docs and NetSuite memos keep "ONT exit".

## Rulings (Derek, on the board 12/7)
1. Deliver-by Mon 12/14 (confirmed). 2. Transit 4 calendar days (confirmed). 3. 3 trucks/day out of Ontario (confirmed). 4. TO3405: not in NetSuite; SPB 27,000 ea included on CHI-03; Sam/Juno to confirm with Nellson nothing physically shipped. 5. EPG-S direct to ASMB. 6. Mixed pallets for small lines. 7. Post plan qty; Ontario NetSuite stock corrected before IF. 8. TO header employee Jonathan Yue.
- Accepted late by Derek (Accept anyway): CHI-04 arrives Tue 12/15, CHI-05 arrives Fri 12/18 vs deliver-by Mon 12/14.
- G2 (UNIS RNs): Derek yes 12/7 18:38 ET ("do all the next steps"); RNs created 18:58 ET.

## TOs (posted 12/7, read back 12/7 18:38 ET; from Nellson Ontario loc 2; employee Jonathan Yue; Related Transaction "ONT exit")
| TO | Internal id | External ID | To | Pickup | Drop | Lines | Qty | Pallets | WISE |
|---|---|---|---|---|---|---|---|---|---|
| TO3592 | 659296 | TL-ONT-CHI-01-ASMB | ASMB | Thu 12/10 | Mon 12/14 | EPG-S | 20 totes (40,000 lb) | 20 | n/a |
| TO3593 | 659692 | TL-ONT-CHI-02-ASMB | ASMB | Thu 12/10 | Mon 12/14 | PT5435, PT5430, PT5474 | 41,172 lb | 22 | n/a |
| TO3594 | 659600 | TL-ONT-CHI-03-ASMB (reefer) | ASMB | Wed 12/9 | Mon 12/14 | NC1675, NC1702, NC1635 (line memo "older Gen 2.5 spec"), BS1014, PK0238, FC0904, FC0901, FC0932 | 23,626 lb + 27,000 ea | 15 (1 mixed) | n/a |
| TO3595 | 659388 | TL-ONT-CHI-04-UNIS | UNIS | Fri 12/11 | Tue 12/15 | PT5439 950 packs | 41,886 lb | 19 | RN-50515: 1 line, 950 CS, Imported |
| TO3596 | 659601 | TL-ONT-CHI-05-UNIS | UNIS | Mon 12/14 | Fri 12/18 | PT5439 843 packs + FC0908, FC0927, FC2059, FC0923, FC0905, FC0914 | 38,594 lb | 19 (2 mixed) | RN-50516: 7 lines, 873 CS, Imported |

- Mixed pallets carry the pallet count on the first line of each (FC0904; FC0908 and FC0923), others 0, as on the ANJ exit TOs.
- Posting note: one create hit HTTP 429; checked by external ID (not created), retried once.

## Communications (12/7)
- Slack #material-movements run thread "Nellson ONT | ASMB + UNIS | Deliver by Mon 12/14" ts 1796687373.256509 (registry "Nellson ONT · 12/14", tags Paul Nameth on Derek's word): v1 parent (cc Paul, Dashboard), baseline 1796687377.123199. A notes reply (1796687382.517819) was posted and Derek ruled no "On your notes" posts ever again; he deletes it, plus the stray top-level "Moved" message (1796687382.874169).
- Gmail drafts (not sent; short bodies pointing to the Excel, no "ONT exit"): Nellson Ontario pickups r-3535679562479363946 with "Nellson Ontario Truck List 2026-12-09 pickup.xlsx" (all 5 trucks, pick lots); Assemblers inbound notice r8580429872162240765 (cc mccooklog@, manufacturing@, paul@, rachael@, bryce@, jake@) with "Assemblers Truck List 2026-12-14 delivery.xlsx" (older Gen 2.5 chunk specs highlighted).

## Dashboard (live 12/7 19:01 ET)
- Run key "Nellson ONT · 12/14" on the Production Readiness Dashboard (artifact version 1796688062-b22e, built on live version 1796686984-f72a so the newer DN data for TO5307/5308/5311 is kept). Folder file Production_Readiness_Dashboard_v4.html md5 cbbf08ce verified; backup Production_Readiness_Dashboard_v4_backup_2026-12-07_pre_ONT.html.
- runmap.json entry added under runs (memo_re "^Network move \| ONT exit", ASMB, build 2026-12-18, SLA 2026-12-14); backup dashboard_tools/runmap_backup_2026-12-07_pre_ONT.json.
- BASE.to TO3592-TO3596 written with board ship/drop and lines, so deviation and OTIF to plan are measured. EXT.to carries RN-50515/RN-50516; SLA note records the late trucks Derek accepted.
- Change log reply posted in #david-logistics thread (ts 1796688090.057759).

## Open
- IF blockers (Ontario NetSuite spec lots): PT5435 0/30,755 lb (collagen all on PT5439 lot), NC1675 0/10,250, NC1635 0/3,125, FC0905 127/150, FC0914 112/120, FC0908 592/600.
- TO3405: Sam/Juno confirm with Nellson.
- PBCC follow-up TO once Paul sends the final list.

## Pre-flight reference
- Item / VIA (custcol_ccc_spec) / parent: EPG-S 2276 / none / PM4156 (qty in totes); PT5435 2517/1020/PM4142; PT5430 2511/607/PM4125; PT5474 2254/2135/PM5301; NC1675 2803/2120/PM4167; NC1702 2803/2537/PM4167; NC1635 2802/2332/PM4139; BS1014 2522/736/PM4160; PK0238 3237/924/PM5339; FC0904 1520/767/PM4132; FC0901 2510/985/PM4123; FC0932 1360/877/PM4190; PT5439 2517/719/PM4142; FC0908 1233/777/PM4137; FC0927 1331/848/PM4180; FC2059 3241/1593/PM5304; FC0923 1542/838/PM4176; FC0905 1560/768/PM4133; FC0914 1526/792/PM4155. Jonathan Yue employee id 37429.
