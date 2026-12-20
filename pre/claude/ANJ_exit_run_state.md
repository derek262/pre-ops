# ANJ exit (Nellson Anjou to UNIS and ASMB) – run state

Updated Mon 12/7 17:50 ET · phase: Phase 4 done (TOs and RN match); on the dashboard

- Source: coverage plan "ANJ Movement Plan 2026.12.02" + requester's 12/7 update (adds PK0328 trays). Totals 44,977 lb + 9,790 ea (not summed).
- 12/7 17:35 Derek: all crisps (NC1639, NC1640, NC1669, NC1687), chunks (NC1671, NC1686, NC1634) and EPG-S go to Assemblers; edit NetSuite and WISE directly, no board re-approval. Summit is off the plan.
- Board: https://claude.ai/artifact/DMh7c2LRU3iVvUekZ8u7s7 (slug 641142a7-3857-4901-a6e4-c201abcdc002) updated to the posted plan (original approval 21:34 UTC cleared by the change; Derek waived re-approval in chat).
- Approval check (trig_01BPs4cipMXsrrDuw3ZHnUsS) fired 22:39 UTC; not acted on (stale plan, approval waived) and not rescheduled.

## Rulings (12/7)
Deliver-by Mon 12/14; transit 3 calendar days; Anjou 2 trucks/day; small UNIS lines on 2 mixed pallets; post plan qty and correct Anjou NetSuite stock before IF (NC1639 0 of 18,765 lb, FC2059 132 of 180, FC2051 0 of 50); pick up after Anjou QA release (FC0919, NC1639, PT5443, 1 EPG-S tote); trays 500 lb/pallet; TO header employee Derek.

## TOs (pickup Wed 12/9, drop Mon 12/14), read back 12/7 17:40
| TO | Internal id | External ID | Route | Lines | Qty | Pallets | WISE |
|---|---|---|---|---|---|---|---|
| TO3586 | 657787 | TL-ANJ-CHI-05-ASMB | Anjou -> ASMB (dry) | NC1639, NC1640, NC1687, PK0328 | 20,105 lb + 9,790 ea | 30 | n/a (ASMB) |
| TO3587 | 657788 | TL-ANJ-CHI-06-ASMB | Anjou -> ASMB, stop 1 of 2 (reefer) | NC1669, NC1671, NC1686, NC1634, EPG-S | 4,464 lb + 5 EPG-S totes | 11 | n/a (ASMB) |
| TO3588 | 657789 | TL-ANJ-CHI-06-SUMMIT | Summit stop | — | — | — | CLOSED 12/7 (lines closed, memo says why) |
| TO3589 | 657896 | TL-ANJ-CHI-06-UNIS | Anjou -> UNIS, stop 2 of 2 | 13 lines | 10,408 lb | 9 (incl. 2 mixed) | RN-50514: 13 lines, 194 CS, Joliet, Imported |

Trucks: 2 (ANJ-CHI-05 dry 30 pal / 26,455 lb gross; ANJ-CHI-06 reefer 20 pal / 25,772 lb gross).

## Dashboard (published 12/7 22:50 UTC, artifact version 1796683801-1bd2, seq 74)
- Run "ANJ exit · 12/14": RULES.runs coman ASMB, build and SLA 2026-12-14 (exit move, no production build; build set = SLA like HS 12/7).
- runmap.json (device dashboard_tools) memo_re "^Network move \| ANJ exit" (excludes closed TO3588, whose memo starts "CLOSED"); backup runmap_2026-12-07_pre-ANJexit.json.bak.
- NS/NSD/BASE.to for TO3586, TO3587, TO3589 (ship 12/9, drop 12/14); BASE.req = posted lines; BASE.meta.plans + planSrc; EXT.orig 12/14; EXT.to (origin Nellson Anjou, TO3589 rn RN-50514); EXT.rides TO3589 -> TO3587 (one truck); TRUCK_FROM TO3586/3587/3589 = Nellson Anjou; PLANNED rows for TO3586 and TO3587 only (a TO3589 row would show the multi-stop as a third truck). Remove PLANNED rows once Owlery loads exist.
- Folder: Production_Readiness_Dashboard_v4.html = published page (md5 91f376d9); copy _2026-12-07_ANJexit.html; backup _pre-ANJexit_backup.html.
- Change log reply posted in #david-logistics thread (ts 1796683830.680399).

## Communications
- Slack #material-movements thread ts 1796681853.738689 (registry "ANJ exit · 12/14"): plan 12/7, corrected plan reply 12/7 17:39, Jonathan Yue tagged.
- Anjou pickup notice: first version (old split) was sent by Derek 12/7; correction reply drafted in the same thread (Gmail draft r999858649878103235) with Truck List v2 attached; Google Doc copy 1l48SL0SzhyYCr4J_3969rAqv6ez4DG-WM3T4OgqVmWk.

## Open
- ASMB inbound: 2 trucks land Mon 12/14 (ASMB appointments not Claude's).
- IF blockers: Anjou NetSuite stock for NC1639, FC2059, FC2051; Anjou QA releases (Helene).
