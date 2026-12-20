# LT5135 / LT5179 run state (as of Mon 11/23/2026)
Nothing counted as shipped or received. Gate G1 approved 11/23; 10 TOs posted in NetSuite (Pending Fulfillment). Gate G2 approved 11/23; 10 UNIS DNs created in WISE (Imported) and read back against the plan. Dashboard runmap added and refreshed 11/23. Assemblers notice/appointment email drafted (not sent).

runs: LT5135 (ASMB 12/7), LT5179 (ASMB 12/14) | co_man: Assemblers | origins: UNIS Chicago (loc 152), Murphy (EPG-S) | need file: Paul coverage plan 11/18
board_url: https://claude.ai/artifact/GDCNvR99u4FZMyF2LqWRAR (saved plan in db doc plan/current)
dashboard_url: https://claude.ai/artifact/BTHXaTha2T4wqWrq4ZaaLB (v13 published 11/23). Runmap keys: "LT5135 · 12/7" (memo ^LT5135, build 12/7, dropDead 12/1), "LT5179 · 12/14" (memo ^LT5179, build 12/14, dropDead 12/8). TO5158/59/60 tag LT5135 (UNIS-03 carries both, tags LT5135), TO5161-67 tag LT5179. Plan ingredient totals loaded from Paul's plan (EPG-S left out of plan totals, units are totes).
SLA deliver-by (confirmed by Derek): LT5135 12/1, LT5179 12/8.

## Rulings (answered at G1)
R1-R3 confirmed. R4 fold. R5 no (ASMB on-hand not netted). R6 post as is, then superseded: EPG-S item/VIA inactive, so Epogee creates the Murphy TO; Slack request sent to #material-movements tagging Savan Khurana (1 load, 21 totes, pickup Mon 11/30, delivery Tue 12/1, LT5179). R7 accept (Barchemy TO3410 exp 12/15). R8 one TO per truck. Transit approved at 0 days UNIS, 1 day Murphy (Assemblers skill says UNIS to ASMB one day; flagged).

## TOs and DNs (UNIS Chicago 152 to Assemblers 1, TO header employee Derek 971; Derek wants Samantha White 54996 on future TOs)
DN reference = PO No. = TO number. Regular Order, Truckload, Rush off, dates blank, UOM CS.
TO5158 id 603831 TL-LT-5135-UNIS-01, 11/25, 2 lines, 42,781.67 lb, 26 pal | DN-4450353, 1,271 cs
TO5159 id 604114 TL-LT-5135-UNIS-02, 11/25, 4 lines, 42,987.90 lb, 22 pal | DN-4450364, 754 cs
TO5160 id 604115 TL-LT-5135-UNIS-03, 11/25, 17 lines, 27,777.17 lb, 28 pal (LT5135 and LT5179) | DN-4450368, 568 cs, 12 lines (same-item TO lines combined)
TO5161 id 604116 TL-LT-5179-UNIS-04, 11/30, 1 line, 42,825.65 lb, 26 pal | DN-4450369, 1,295 cs
TO5162 id 603838 TL-LT-5179-UNIS-05, 11/30, 1 line, 42,825.65 lb, 26 pal | DN-4450370, 1,295 cs
TO5163 id 604120 TL-LT-5179-UNIS-06, 11/30, 2 lines, 42,992.95 lb, 22 pal | DN-4450371, 910 cs
TO5164 id 603841 TL-LT-5179-UNIS-07, 11/30, 1 line, 43,048.72 lb, 20 pal | DN-4450374, 781 cs
TO5165 id 603711 TL-LT-5179-UNIS-08, 12/01, 3 lines, 42,818.97 lb, 26 pal | DN-4450375, 973 cs
TO5166 id 603603 TL-LT-5179-UNIS-10, 12/01, 4 lines, 42,763.89 lb, 27 pal | DN-4450376, 975 cs
TO5167 id 603843 TL-LT-5179-UNIS-09, 12/01, 2 lines, 43,225.00 lb, 17 pal | DN-4450377, 175 cs
DN total 8,997 cases. Shipper/Receiver IDs left blank on TOs (Derek: not needed). Murphy EPG-S load: no TO from us.
WISE notes: DN direct entry via POST /v2/joliet/bam/outbound/order; item lookup POST /v2/shared/fd-app/item-spec/search; CS unit via /v2/joliet/bam/item-unit/search; read back via GET /v2/joliet/bam/outbound/order/{DN} (fields appointmentTime, carrierName, loadNo, itemLines). Sequential posting, no retries.
Barchemy NC1672 126,000 lb Midnight Chunks on LT5179: TO3408 41,100 lb and TO3409 42,000 lb (pickup 12/7, drop 12/8), TO3410 42,000 lb (pickup 12/14, drop 12/15). Total 125,100 lb, 900 lb short. Memos blank (untagged).

## Dashboard refresh notes
Owlery's new 6am PO/TO Shipment Report CSV has a different schema than the All-loads export the refresh script reads; converted it to the old columns (All-loads-2026-11-23.csv in the Deficit Dashboard folder). New TOs have no Owlery loads yet, so pickup/delivery show NA until loads are tendered.

## Dashboard v10 to v13 (11/23): filtered to LT5135/LT5179 only, plus Derek's comments
Full file saved to the Deficit Dashboard folder (Production_Readiness_Dashboard_v4.html). Latest version is v13.
- v10: Trucks tab columns Pallets (NetSuite), UNIS DN, UNIS status (Outbound Schedule Report col N, matched on ReferenceNo=TO), Appointment (WISE appointmentTime, then UNIS report date, then Owlery pickup time). Extra rows EPG-S Murphy (not posted) and Barchemy TO3408/09/10. "Held up by material" section (only trucks/runs blocked by material; none at UNIS, EPG-S blocked by inactive item). Drop-dead relabelled SLA (fallback 2 days before build, flagged). Hero card "Every run is tracking according to plan" unless a truck misses build. Scorecard lag uses Chuck's business-day Oracle formula (on time <=2 business days).
- v11/v12: static Audit tab (dashboard design decisions only); route and DN cells simplified; trucks table abbreviated and widened; Warehouses restored from the Owlery CSV plus PLANNED rows for unbooked TOs.
- v13: (1) Shared TO5160 is now split between runs by plan (LT5135 first, remainder to LT5179) via EXT.shared and matLines(); Barchemy TO3408-3410 count as pending LT5179 material via EXT.extra lines. Result: "Ingredients off plan" fell from 9 of 15 to 1 of 28 (Midnight Chunks -900 lb), and "Not covered" is only Midnight Chunks. Cause of the old flags: TO5160 tagged to LT5135 only, and Barchemy untagged. A "What Not covered means" note was added on Raw materials. (2) Scorecard: "By run" table only shows in global view. (3) Scorecard global view now embeds the TO Close-Out Tracker (artifact JRChwgLCDPT9gByvusRX6p): KPI cards, documents-per-day chart, days-to-log bars, delivered-not-received bars and list, targets, IF/IR detail with filters. It is a static network-wide snapshot (TRK block, 739 docs, 10/26 to 11/23) using calendar-day lag; the by-run table and single-run view use Chuck's business-day formula. No IF/IR exist yet for these two runs.
EXT and TRK data blocks are static; refresh script does not update them yet.
Open: re-pull NetSuite when connector returns (pallets, PO lookup for EPG-S and 900 lb Barchemy gap, RM category 1,2 filter); tag Barchemy TOs LT5179 in memo; Derek decision on TO3410 timing (lands 12/15, after 12/14 build); extend refresh script to EXT/TRK; optional short-ship flag (UNIS OSR OrderedQty vs ShippedQty, ASMB receipt vs IF).

## Next
1. Derek reviews and sends the Assemblers draft (Karen, Pedro, cc mccooklog@): 3 trucks 11/25, 4 on 11/30, 3 on 12/1; notice on 11/25 is about 2 days.
2. Tender the 10 loads in Owlery (carriers), then send carrier/truck details to ASMB.
3. Daily live loop only with Derek's yes.
4. Optional: switch TO5158-TO5167 header employee to Samantha; update UNIS DN/RN tracker.
