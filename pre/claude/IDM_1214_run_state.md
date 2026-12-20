# IDM 12/14 run state (net new run, as of Tue 12/1/2026 ~3:05pm ET)
Phase: G1 done, TOs POSTED, G2 done, UNIS DNs CREATED. Next: Phase 5 dashboard go-live, then Idaho co-man notice package. Nothing counted as shipped or received.

runs: IDM 12/14 (Idaho Milk Products, Jerome ID; NetSuite loc 185) | need file: Paul coverage plan 2026.11.30 (16 lines) | Becca ask: on site Fri 12/4 (not met: Mon 12/7) | SLA deliver-by Fri 12/11 (confirmed)
board_url: https://claude.ai/artifact/JigdVZxVQaxJ9EJB9TMUBd (approved 19:17 UTC 12/1, hash b2116268).

## Rules applied this run (Derek 12/1)
- Freight transit counts calendar days; pickups and deliveries only on business days. Thu pickup + 3 = Mon.
- TO lines use only the plan's PM id and spec id; item from the spec's VIA record.
- Rulings only for real open decisions.
- Approve on the board = Claude posts automatically (board polled every 5 min on 12/1).

## Posted TOs (Pending Fulfillment, employee Jonathan Yue 37429, ship Thu 12/3, drop Mon 12/7, related txn IDM 12/14)
TO5256 (633265) TL-IDM-1214-UNIS-01: UNIS -> Idaho, dry, 11 lines, 40,550 lb, 378 packs, 25 pal. DN-4506792.
TO5257 (633363) TL-IDM-1214-UNIS-02-UNIS: UNIS -> Idaho, reefer stop 1 of 2, 3 lines, 390,000 ea, 272 cases, 16 pal. DN-4506800.
TO5258 (633266) TL-IDM-1214-UNIS-02-SUMMIT: Summit -> Idaho, reefer stop 2 of 2, 2 lines, 8,250 lb, 187 cases, 6 pal. No DN (Summit pickup process).
Memos read "[PO # pending]"; header memo and line 1 patchable when Rashae sends PO numbers.

## UNIS DNs (WISE, created 12/1 ~1:55pm local WISE time, status Imported, Regular Order, TL, ship to Idaho Milk Products - Co-Man 800 Dairy Drive Jerome ID 83338, no dates, Buyer Item ID blank (TO Receiver IDs blank), PO # and Ref = TO number)
DN-4506792 = TO5256: 11 lines / 378 CS, WISE weight 40,550.12 lb (matches NetSuite). Items: AG9955 (tote), 1009511, 406 / 365269ESR, 514679 SPM, EPG-C, 521264, Locust Bean Gum, DSPANH-001, SHMP-003, 102965 / 100011821 (only FC0940 entry with stock), SC1422239.
DN-4506800 = TO5257: 3 lines / 272 CS (FDAVPROLDPP04A 126, FDAVPROCDPP04C 126, FDAVPROLDPPHS01 20), WISE weight 6,806 lb vs VIA 6,726 lb.
WISE stock at entry (GOOD available): every line covered (tightest SHMP-003 7 vs 1, EPG-C 25 vs 5).

## Next
Phase 5: dashboard runmap (memo regex IDM 12/14, build 12/14, SLA 12/11) and refresh. Then co-man notice package (Claude Doc + Google Doc + trucks graphic); ask Derek equipment and pallets once. Owlery tender UNIS-02 as one 2-stop reefer load. Summit pickup notice for TO5258. Patch PO #s when Rashae replies.
