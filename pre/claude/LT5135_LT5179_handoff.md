# LT5135 / LT5179 (ASMB 12/7 and 12/14): handoff for a new chat
As of Mon 11/23/2026. Nothing has been posted to NetSuite or WISE. Nothing is counted as shipped or received.

## Where things are
- Truck Execution Board (the approved layout, holds the 12-truck design, stock status and dock lanes): https://claude.ai/artifact/GDCNvR99u4FZMyF2LqWRAR . Read it with the Artifact read action to recover the embedded data (design, UNIS stock, NetSuite PO ETAs).
- Earlier versions: full Dock Appointment Board https://claude.ai/artifact/CC8oKTTJBrFaFiQ3zXMRz7 ; single-table draft https://claude.ai/artifact/PYQQY5ghai1Fr8coCQ56u4
- Need file: Paul's coverage plan dated 11/18 (Coverage Plan sheet, section A Book TOs, section B Monitor TOs). It must be re-attached in a new chat.
- Workflow and board preferences are in memory (dock-appointment-board area).

## Need (Paul 11/18, lb per run, LT5135 / LT5179)
16 UNIS items plus Murphy EPG-S 42,000 lb on LT5179. Monitor only: Barchemy Midnight chunks 126,000 lb on LT5179 (TO3408 and TO3409 expected 12/7, TO3410 expected 12/14).

## Design rules used
Dry truck 44,000 lb gross and 30 positions. Tare 45 lb per pallet (named ruling). Fill heaviest first, tightest fit, split only when needed. Result: 3 trucks for LT5135, 8 UNIS trucks plus 1 Murphy truck for LT5179.

## Stock (11/23)
On hand at UNIS: Drive Inventory Ops report, UNIS "Current Inventory Report", Available column. All 16 lines covered; collagen PT5470 tightest (4,499 cs vs 4,152 cs total need). Inbound: NetSuite open POs to UNIS Chicago (location 152), by item parent and expected receipt date; a PO counts only on its ETA, past-ETA POs are listed but not counted. Open-TO netting at UNIS was not confirmed (the query returned 0 rows, shape unverified).

## Assumptions still open
- Drop-dead dates assumed: LT5135 need-by 12/4, LT5179 12/10; earliest delivery 12/1; delayed-material window opens 12/2 and 12/9.
- Transit UNIS to Assemblers: set to 1 business day (Assemblers rules) but Derek's saved lane note says Assemblers same day. Confirm. Murphy transit 1 day is a guess.
- All dock caps except Assemblers (8 a day, half day 12/11) are assumed; UNIS pickup cap 8 is assumed. Murphy dock has no data.
- Stock at Murphy for EPG-S is not in any report (unconfirmed).
- ASMB already holds large stock (acid casein 142,131 lb, sodium caseinate 83,554 lb, EPG-S 139,785 lb, erythritol 29,450 lb, MPI 90 32,397 lb, glycerin 78,986 lb). Not netted against Paul's need; ASMB consumption before 12/7 is unknown. Derek has not answered whether to net.
- One TO per production run on a shared truck is proposed, not confirmed.

## Open rulings before any TO is posted (gate G1)
R4 tail-load question; R6 EPG-S has no active Parent item; R7 Barchemy TO3410 lands 12/15, after the assumed drop-dead. Full R1 to R8 are in LT5135_LT5179_run_state.json (delivered in the first chat). Gate G2 (Derek's yes on the WISE summary) is needed before any DN or RN.

## Not built yet
Saved selections on the board (needs the artifact db capability), "Approve and post", TO posting (to-netsuite-uploader with the assemblers skill), UNIS DNs and RNs (unis-dn-rn-creator), dashboard update, emails (drafts only), and the continuous refresh from the PO Tracker, Drive inventory reports, NetSuite and the Owlery 6am send. No scheduled task has been created.
