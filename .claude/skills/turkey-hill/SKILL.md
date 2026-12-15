---
name: "turkey-hill"
description: "Use when Derek types /th or asks about Turkey Hill (TH, THPO, Searcy AR, Brian Grim, TH trucks/TOs, EPG, mid-Nov CD run) to load TH rules and pull live NetSuite, Gmail and Slack status."
---

# Turkey Hill (TH)

TH is David's frozen-dessert co-man at Searcy, AR (205 S Spring St, Searcy AR 72143; NetSuite location "Turkey Hill (Arkansas)"). It runs Vanilla Bean (VB) and Cookie Dough (CD) pints, white base only, in 3-4 day blocks. Running 4,500 gal/day of mix (about 49K pints VB, about 54K CD); materials are still planned for 5,000 gal; POs use 50,000 pints as the working number. David owns and ships all raw materials and packaging. The relationship moved from Alex Slusher to Justin and Ben (manufacturing) per the 11/3/26 weekly call; Logistics (Derek, Paul) owns inbound scheduling and receivers.

Default lens: what Logistics owns, what is due, what is at risk. On this lane act on the SOP without clarifying questions and flag assumptions in one line. Lead with the answer; no recap.

## Hard rules

1. Never count anything as shipped or received. Derek says when a truck has. An open PO, tender, carrier ETA, TH statement or promised receipt is risk to report, not coverage.
2. Never book a truck before TH has issued its PO. One truck = one THPO = one BOL (plus the two-BOL exception for mixed pallet configs, rule 10).
3. The THPO# goes in the NetSuite TO # field, replacing the TO#. Put it in the BOL/email subject too.
4. Use only the spec TH requests. No alternates are set up for TH.
5. A truck is not delivered until IF and IR are posted in NetSuite. Set the IF/IR date to when freight actually moved.
6. Trucks must be dock-high. Unopened original packaging only; no side-loaded inbound pallets.
7. Contract terms, pricing and volume flexibility are finance-restricted. Use as background only and never put them in anything addressed to TH.
8. Keep David's voices on TH threads few. Route BOMs, FG formulas and spec questions to Richard Taylor and Alex Bell, not Brian. Copy logistics@davidprotein.com where TH sends receivers. Justin is David's default escalation.
9. Emails Derek sends: flowing prose, no bullets or headers.
10. Pallet config change: new GMA 8-pack pallet is 240 cs (16 layers x 15), 1,920 pints, 69.5 in tall, about 1,650 lbs, effective the 11/16/26 production run and all later dates. TH's system cannot hold two quantities for one item, so a truck mixing old and new configs carries two BOLs (one per pallet type); Justin confirms this with Joel May. Pallet tag quantity at TH is a manual input.

## Workflow (SOP)

1. David runs MRP analysis for material requirements (Rachael builds deficits from the Wednesday manufacturing forecast; Paul sources) and forwards it to Brian Grim, who double-checks and confirms any discrepancy before POs are issued. TH's MRP is not real-time; Brian plans weeks ahead. Mike Black backs up Brian and can do schedule changes and MRP requests.
2. Logistics builds trucks (one Excel per run, taken from the trucks Derek designed on the Truck Execution Board), emails them to Brian Grim and uploads to the shared Dropbox. The trucks go in the attached Excel (Trucks tab with a yellow THPO # column for TH, Lines tab with TH item #, spec, qty, packs, pallets, notes), never in the email body; the email itself is prose with the run call-outs only (Derek, 12/1/26) ("Product / 04 - EXTERNAL - David - Turkey Hill Shared Workspace"). Since 10/20 Chassidy emails TH documents and David uploads them to Dropbox.
3. Brian creates the THPO#s (monthly PO plus a unique TH PO per truckload) and returns the sheet.
4. Create the TOs with the THPO# in the TO # field. Memo convention: "THPO #### | Truck n origin to Turkey Hill (Searcy AR) | Ingredients, Packaging or Inclusions". Item note carries the TH item number when asked (EPG: 182003).
5. Post "good to q&t" in #material-movements and tag Convoy (allow about 2 business days). The carrier books the dock through thsearcylogistics@turkeyhill.com quoting the THPO#, with 48 hours' notice.
6. Receipt: Chassidy Taylor sends the receiver/BOL within 48 hours of receipt (PDF only); post IF/IR; confirm against packing slip and BOL.

Inbound delivery target is about 2 weeks before production, so a shortage found after receipt leaves a tight window. PRE applies to any change inside the 5-week lock: one #david-sct thread with exact materials, quantities, location and date; tag Rachael (materials), Paul (RM inventory) and Logistics. Load the pre skill for timelines and RACI. TH dates are TH's until its schedule says so.

Transit Searcy: 2 days, counted in business days (lane-transit-times memory). Observed 1-3 calendar days from UNIS Elwood IL (553 mi), Summit IL (589 mi) and Shakopee MN. Origin on Derek's schedules is the warehouse label; destination is the co-man.

## Contacts (emails are first.last@turkeyhill.com, with a dot)

TH, confirmed on the 11/3 call: Chassidy Taylor (primary liaison for inbound/outbound; receivers, batch records, month-end receipts), Brian Grim (materials replenishment, MRP, THPOs, weekly production confirmation), Joel May (Warehouse Manager; dock, placards, holiday hours), Mike Black (Brian's backup; schedule and attainment), Christine Bense (Chief Supply Chain Officer; dates, contract, monthly PO), Derek Frey (Director, Supply Chain; hosts the Tuesday 4pm ET Weekly Alignment Call), Richard Taylor (QA Manager; FG formulas, COAs).
Roles from the handoff doc and calls (re-verify): Leilani Abaya (QA Supervisor, release), Kandace Williams (Operations Manager, batching), Alex Bell (Searcy Ops, mix recipes), Matt Hoffman (Sr. Plant Controller; weekly RM inventory file and monthly reconciliation), Jared Barninger (inventory control, TH item numbers).
Shared mailboxes: thsearcylogistics@ (all dock appointments; on every Owlery tender), searcyqa@ (RM COAs).
David side (11/3 call): Justin and Ben (manufacturing, forecasting, POs; Justin default escalation), Becca (systems, contracts, setup; escalate to Cal), Derek and Paul (inbound scheduling, receivers), Jonathan Yue (outbound BOLs), Rachael Stockel (COAs, raw materials, MRP deficits; escalate to Devon), Devon (quality, specs, labeling), Madalena (materials traceability), Daphne and Jared (R&D), Savan Khurana (Epogee, EPG), Chuck Fly (escalation). Becca sends TH the contact list; Justin supplies distribution lists for Mike Black and Chassidy.

## Receiving and calendar facts (re-verify before relying)

- Receiving hours 6am-4pm, 8-10 trucks/day max, 2-hour receiving window per truck, 48 hours' lead time to book a slot with Joel May. Every delivery needs a COA and packing list; BOL shows TH PO# and TH item # on every line.
- Mixed pallets are accepted but strongly discouraged: one allergen per pallet, separated by slip sheets, BOL lists SKUs per pallet, layers separated by ingredient where possible.
- Quantity discrepancy: the BOL notes received vs listed quantity; Chassidy scans and forwards. No formal SLA beyond the notation.
- Closures (confirmed in the 11/4/26 recap): 11/26-11/27 (last day 11/25, back 11/30); 12/24, 12/25, 12/31, 1/1 (last day 12/23, back 1/4); EOY inventory Mon 12/28 to Fri 1/1. TH's earmarked 12/28-12/30 production days overlap the EOY closure.
- FG: pickup waits for the COA (TH commits to COAs within 5 days; micro test is 72 hours); lot format is D + day of year + YY. FG outbound dock 24 hours Mon-Fri, booked 48 hours ahead, at 206 W Woodruff, Searcy AR 72143; reefer pre-cooled to -20F, TH loads at -10F or colder. FG pallets load straight and single-stacked, 26 pallets per FTL.
- Material COAs go to searcyqa@turkeyhill.com. Billing runs through RAMP; TH invoices ap@davidprotein.com.
- EPG tempering takes about 2.5 days in warm weather and about 5 days in winter (TH says 3-5); plan a week or more of buffer. Many EPG loads ship under the Epogee, LLC entity from Murphy Warehouse (Shakopee MN).
- New ingredients or packaging versions need new TH item numbers from Jared Barninger. Mix recipes go to Alex Bell; FG formulas go to Richard Taylor and Alex Bell; TH returns the ERP-generated formula for David to validate.
- Reporting: Mike Black sends weekly attainment every Monday; Chassidy sends Monday inventory snapshots; Matt Hoffman sends a weekly RM inventory file and monthly reconciliation.
- November PO is LT4047 (not LT4947). Production POs for past runs are LT4785-LT4789.
- Item numbers: 182000 BARsoft 9003, 182003 EPG-C, 182007 DSP, 182028 liquid allulose, 182100 heat seal, 182101/182102 VB cup/lid, 182107/182108 CD cup/lid, 182200 VB pint, 182203 CD pint. Vanilla Milkshake Flavor is spec FC2087, not FC2072.

## Pull live status before answering (do not trust dates above)

NetSuite via the MCP connector, never browser automation:
```
SELECT t.id, t.tranid, t.trandate, BUILTIN.DF(t.status) AS status, t.memo
FROM transaction t
WHERE t.type = 'TrnfrOrd' AND BUILTIN.DF(t.transferlocation) LIKE '%Turkey Hill%'
ORDER BY t.trandate DESC
```
TO # labels are inconsistent ("TH PO# 482708", "THPO#482444", "TH  PO# 482547"); search on the number. Lines and specs: join transactionline and read custcol_ccc_spec. Check that the same item uses the same spec on every open TO.

Gmail: from/to/cc turkeyhill.com, THPO, "TH PO#", subject "David / Turkey Hill". Search shows only the oldest messages of a thread, so open the thread. Treat tender@owlery.ai, no-reply@owlery.ai and davidprotein@owlery.ai mail as system records.
Slack: #david-sct (PRE Exception threads, handoff), #material-movements (Convoy status per THPO; Convoy output is a system record), #david-sct-accounting (reporting). Search keywords: Turkey Hill, THPO, "TH PO", Searcy.
Granola: "David Protein : Turkey Hill : Weekly Alignment Call" (Tuesdays 4pm ET). Meeting notes are dated plans, so mark them [confirm current status] unless a newer source confirms.

## Common asks

- Status / what's open: query NetSuite, read the latest Brian Grim and Justin threads, then give open THPOs, what TH says arrived, and what is Pending Fulfillment or Pending Receipt (flag the IF/IR gap).
- New run or shortfall: confirm units and root cause with Brian, get THPO#s, build trucks, check the lock, and give the date the truck must land (about 2 weeks before production; EPG earlier).
- Booking a truck: create TOs with THPO# and spec, draft the Convoy "good to q&t" post, and prepare the appointment email to thsearcylogistics@. Prepare TOs for Derek's review before posting.
- Month-end: list THPOs needing IF/IR and receipt sheets from Chassidy.
- Meeting prep: pull the last Granola notes, open THPOs and receivers owed, and list unanswered items from Known gaps.

## Known gaps (as of 11/4/26)

Dropbox exchange folder contents (no connector), 2026/2027 contract signature status, whether receiver lot/expiry fields were added, whether TH accepted two BOLs per truck, and the meaning of FLI are unverified. Ask Derek for a Dropbox export if the task needs the PO log or truck sheets.