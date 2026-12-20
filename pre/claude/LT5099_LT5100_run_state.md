# Run state: Turkey Hill LT5099 (build Mon 12/14) + LT5100 (build Mon 12/28)

Updated Wed 12/2/2026 11:55 ET. Source: Paul's coverage plan 2026.11.30. Co-man: Turkey Hill (Arkansas), NetSuite location 121.
Board: https://claude.ai/artifact/UFDjs9sxZMvn5gr8eADDwZ (slug dca301df-7902-48d2-acc3-b918430672dc, db declared, state at board/state).
Phase: 5 done (dashboard live), Phase 4 co-man notice package drafted. Next: Phase 6 daily loop (scheduled dashboard refresh carries the runs).

## TOs posted 12/2 (all Pending Fulfillment, employee Samantha White, read back OK)
| Truck | NetSuite TO # | Internal id | External ID | From | Pickup | Drop-off | Lines | Pallets | Qty |
|---|---|---|---|---|---|---|---|---|---|
| SUMMIT-01 stop 1 (LT5099) | TH PO #483658 | 638489 | TL-TH-483658-SUMMIT | Summit Cold (24) | Fri 12/4 | Mon 12/7 | 1 | 1 | 455 lb |
| SUMMIT-01 stop 2 (LT5099) | TH PO #483658-UNIS | 638492 | TL-TH-483658-UNIS | UNIS - Chicago (152) | Fri 12/4 | Mon 12/7 | 13 | 19 | 15,370.4 lb; 94,600 ea |
| UNIS-02 (LT5100) | TH PO #483659 | 638699 | TL-TH-483659 | UNIS - Chicago (152) | Tue 12/8 | Thu 12/10 | 12 | 24 | 21,146.3 lb; 185,000 ea |
SUMMIT-01 is one truck / one THPO (483658) posted as two TOs. NetSuite enforces unique TO numbers, so the UNIS leg is "TH PO #483658-UNIS".

## UNIS DNs created 12/2 (WISE API, see claude/wise_api_dn.md; cross-check passed)
| DN | Reference | PO No. | Lines | Cases | WISE weight | Status |
|---|---|---|---|---|---|---|
| DN-4511655 | TH PO #483658-UNIS | PO 483658 | 13 | 218 | 17,133 lb | Imported |
| DN-4511656 | TH PO #483659 | PO 483659 | 12 | 325 | 24,280 lb | Imported |
Buyer Item IDs = coverage plan Receiver IDs; FC0939 182024 per plan vs NetSuite Receiver ID 182027 (unresolved).

## Dashboard (Phase 5, 12/2): artifact v36 (1796229844-e43b), device file md5 911381b0…, backup Production_Readiness_Dashboard_v4_2026-12-02_v36_TH_backup.html
- Runs LT5099 · 12/14 (SLA 12/7) and LT5100 · 12/28 (SLA 12/14) added to RULES.runs, runmap.json, NS, NSD, EXT.to, EXT.sla, BASE.req, PLANNED.
- refresh_dashboard.py and the engine's Owlery matcher now accept TH TO numbers (TOKEY = TO\d+ or TH PO #\d{6}(-SUFFIX)); backups *_pre-TH.
- Playwright: no page errors, no NaN/undefined; Materials 14 + 11 ingredients, Not covered 0. Known: Scorecard 400px overflow (pre-existing).
- Gap: SUMMIT-01 shows as 2 trucks on the dashboard and Slack baseline (counts TOs); standing rule says one truck.
- Slack run threads (shadow, Derek DM): LT5099 thread 1796229917.876169, LT5100 thread 1796229918.899849, baselines posted.

## Co-man notice package (drafts, 12/2)
- Claude Doc: https://claude.ai/artifact/1a5cWVVXR7Uq8isovXfzGf
- Google Doc: https://docs.google.com/document/d/1tuAXFWiIEHR9d6Vj1NcMeCoxVjp-8sQAHDTShWENw2U/edit
- TH_LT5099_LT5100_Truck_List_2026.12.02.xlsx (truck ref = THPO; TH Item # = plan Receiver ID; TH PO # = THPO) and trucks-by-run graphic.

## Slack sent 12/2 outside /pre-run (Derek: not a /pre-run step)
- #material-movements Convoy posts for THPO 483658 (p1796229628078699) and 483659 (p1796229629296229).

## SLA / timeline (ASSUMED, board rulings not answered)
- LT5099 deliver-by Mon 12/7 (EPG-C tempering). LT5100 deliver-by Mon 12/14. LT5100 12/28 build sits inside TH EOY inventory week (unconfirmed).

## Plan notes to carry
- Vanilla pints (LT5100): 5 CS V26057-A (PK0267) first, then 52 CS V00423-C (PK0311); same TH item 182101.
- Cookie dough (LT5099): Summit picks lot F071979 only (33 CS, pallet 101403161); TH to expect 1/4" inclusion.
- Flag: SUMMIT-01 reefer carries liquid totes (allulose, glycerin); confirm set point.

## Open items
- Summit pick instruction for lot F071979 (drafted 12/1, not sent).
- FC0939 TH item 182024 (plan) vs 182027 (NetSuite Receiver ID).
- Upload THPO sheet to TH Dropbox; dock booking via thsearcylogistics@ 48h ahead quoting THPO.
- Truck-level counting for multi-stop trucks on the dashboard and Slack updater.
