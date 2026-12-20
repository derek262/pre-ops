---
name: "unis"
description: "Use when Derek types /unis or asks about UNIS (UNIS Chicago, Elwood, Joliet, WISE, RN/DN, UNIS item master) to load the UNIS context and pull the right live sources."
---

# /unis — UNIS context router

Usage: `/unis <question or topic>` · `/unis refresh` (rebuild the Active State section) · `/unis` alone (give a 5-line status brief).

## Step 1 — Load the base context
1. If the session is attached to the **Warehousing** project, `project_read` `context/UNIS-context.md`. That is the full context file (11 sections).
2. If it isn't available, use the Core Facts at the bottom of this skill and say in one line that the full file wasn't reachable.
3. Do not re-read sources the file already covers unless the router below says the topic is time-sensitive.

## Step 2 — Route the question
Match Derek's words to a section, then refresh only the live sources listed for it. Static = answer from the file. Live = file + refresh.

| If he mentions | Section | Type | Refresh from |
|---|---|---|---|
| contact, who, escalate, Matt, Luis, Javier, Fabian, Jennifer, Tim, meeting | 1 Relationship | Static | Gmail only if the person is new |
| API, EDI, integration, item.com, WISE access, portal, item master upload, WSP ticket | 2 Onboarding & integration | Live | Gmail (jennifer.kuo@, goutham.lokku@, crosscountry), Slack #crosscountry-uat |
| RN, appointment, receiving, not received, Imported, OS&D, variance, packing list in, SLA | 3 Inbound | Live | Gmail (matthew.david@, luis-fernando.torres@, luis.reyes@), Slack #material-movements, NetSuite location 152 IR status |
| DN, pick, BOL, outbound, rush, holiday, COA | 4 Outbound | Live | Gmail + Owlery threads [system record], NetSuite IF status |
| UOM, cases, lbs, pack size, case weight, decimals, export columns | 5 Units & weights | Static + check | Slack #david-rm-inventory; NetSuite custitem_ccc_pack for named items |
| discrepancy, mis-pick, IA, cycle count, photos | 6 Inventory accuracy | Live | Slack #netsuite, #david-rm-inventory, #fli-team |
| pest, fumigation, temperature, allergen, hold | 7 Quality & facility | Static | Gmail fumigation threads if asked for status |
| rate, fee, invoice, AR, storage, forecast, capacity, MSA, transport rate | 8 Storage & commercial | Static (rates) / Live (AR, forecast, MSA) | Drive Big Sheet › 3PL Warehouse Costs; Gmail rhonda.moffett@, timothy.nitka@, ar@ |
| a TO#, LT#, PO#, TL-…-UNIS load, open, this week, what's due | 9 Active state | **Always live** | NetSuite (SuiteQL, location 152, custbody5, custbody_ccc_owl_delivered_date, IF/IR createdfrom), Owlery [system record], Gmail RN threads |
| lane, origin, destination, ONT, ASMB, Anjou, FL wind-down | 10 Lanes | Static + NetSuite counts | NetSuite |
| forecast skill, dashboard, saved search, automation | 11 Tools | Static | — |
| email UNIS, issue, error, action request, SOP code, ack, ETA, root cause, scorecard, response time, communication | 12 Communication standard | Static + Live (scorecard) | This skill's Communication standard section; scorecard for current numbers; Partner Action Requests tracker for open requests and Standing Rules |

If the question spans sections, combine them. If it's ambiguous between two sections, pick the likelier one and say so in one line. Don't ask.

## Step 3 — Rules (always)
- **Confidential:** never mention Project UNUM in any output.
- **Never count anything as shipped or received** until Derek says so. Open POs, ETAs and Owlery Delivered Dates are risk, not coverage. Report NetSuite IF/IR as record status only.
- Owlery/Convoy output = [system record]. Granola meetings = dated plans, so tag [confirm current status] unless a newer source confirms.
- When a live source contradicts the file, lead with the newer fact, flag the conflict in one line, and offer to update `context/UNIS-context.md`. Don't silently rewrite it.
- NetSuite through the MCP connector only; read-only unless Derek asks for an edit. On defined SOP lanes (TO creation, ASMB receipts), act on the SOP and flag assumptions in one line.
- Answer style: lead with the answer, no recap of steps, extras get at most one line.

## Communication standard (section 12)
Every issue DP raises with UNIS follows the UNIS Issue Communication SOP (Claude Doc: https://claude.ai/artifact/1b2BnycoNmrBBXzCC4XVZU; tab "Full SOP" for the detail, tab "UNIS Quick Card" for the one-page version UNIS works from).
- **Subject:** `[UNIS Action Request] <CODE> | <reference> <short description>`, always cc logistics@davidprotein.com. One issue per email.
- **Codes:** RCV-01 to 06 (receiving), INV-01 to 05 (inventory), SHP-01 to 06 (shipping, incl. BOL and packing list), QA-01 to 03 (quality), TECH-01 to 03 (system). Full list in the SOP.
- **Acknowledgment:** within 2 business hours (Mon-Fri 7 AM-5 PM CT), naming one owner and an ETA.
- **Resolution clocks:** Tier A (blocks a shipment) 4 business hours; Tier B (system fix) 1 business day; Tier C (physical count or move) 2 business days.
- **UNIS reply format:** Found / Fix by ETA (with adjust, RN or DN ID) / Root cause code / Prevention.
- **Root-cause codes:** RC1 UNIS receiving entry, RC2 UNIS pick/putaway/move/adjustment, RC3 vendor or carrier, RC4 COA not sent by DP, RC5 DP data (item master, RN, PO, TO), RC6 WISE system, RC7 still investigating (replace by the ETA). DP-side causes count.
- **Closure:** closed when UNIS sends the completed reply; DP follows up weekly on open requests; tracker flags STALE after 5 business days.
- **Ownership:** Matthew David is accountable for every request being owned and closed. Domain SPOCs are TBD until UNIS fills the SOP's Ownership table.

Tools:
- **Drafting a request:** when Derek or the team wants to email UNIS about an issue, use the `unis-communication-organizer` skill. It codes the email and saves a Gmail draft with the right recipients; it never sends.
- **Fallback page:** UNIS request mapper (https://claude.ai/artifact/FS4Si7eNaFJ3EgeqMD6DHX), paste an email and copy the mapped subject and body.
- **Scorecard:** UNIS communication scorecard (https://claude.ai/artifact/BDhidrdHByW8GGYgNC95sa). It reads tagged Gmail threads live and shows answered rate, % sent with a code, waiting on UNIS, % first reply within 2 business hours and median first reply. Internal only; external viewers get no live data. Limits: Gmail search returns 5 messages per thread, so long threads can be timed late; status is inferred from who sent last; closure, ETA hits and root causes are not tracked yet.
- **Tracker:** Partner Action Requests sheet (Jonathan's daily 8:55 run) logs every tagged thread and holds the Standing Rules.

Lesson behind the standard (12/15, Ace-K lot 202411172): UNIS received the PO correctly; the split across PSI-ACK and Anhui Jinhe came from DP's own 11/6 item master consolidation (ADJUST-443283 on 11/10) leaving the old item active. When consolidating SKUs in WISE, move stock and inactivate the old item in the same request.

## /unis refresh
Re-pull section 9 (open TOs to/from location 152, IF/IR gaps, open POs to UNIS, open email asks), show the diff vs the file, and write the updated section back to the project doc after Derek confirms.

## Core facts (fallback if the project file isn't reachable)
- Site: UNIS - Chicago, 3901 S Brandon Rd, Elwood IL 60421. WISE facility = "Joliet". NetSuite locations: 152 (main, all TOs/stock), 161 Svelte, 178 HallPass.
- Hours Mon–Fri: receiving 06:00–14:00, shipping 07:00–17:00; appointment-based; no Saturday receiving.
- Escalation: Luis Torres (first responder) → Luis Reyes (backup); urgent floor: phone Javier Gonzalez Montane (Dir. Ops) or Fabian Quiroz (GM); IT/item master: Jennifer Kuo; account: Matthew David (Account Manager). CC davidprotein.joliet@unisco.com.
- Internal: Jonathan Yue runs UNIS day to day and owns the UNIS item master; Kat owns the integration.
- Every inbound needs an RN; "Imported" = never checked in. RN/DN edits: Open/Uncommitted edit in WISE; otherwise Matt rolls back to Open. DN auto-recommits 30 min after save.
- SLA: contract 48h, working target 24h (conflicting statements exist).
- UNIS counts in cases; NetSuite in lb (Pack Size = custitem_ccc_pack) or eaches.
- Rate card (eff. 2026-02-06): in/out $6.25/pallet ($325 min per inbound truckload), storage $10.50/pallet initial + $10.50/month, labor $50/hr, B pallet $14.75. Joliet→McCook transport $500.
- Key NS fields: custbody5 = TO dropoff; custbody_ccc_owl_delivered_date = Owlery Delivered Date; externalid = TL load ID.