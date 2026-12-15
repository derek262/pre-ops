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

If the question spans sections, combine them. If it's ambiguous between two sections, pick the likelier one and say so in one line. Don't ask.

## Step 3 — Rules (always)
- **Confidential:** never mention Project UNUM in any output.
- **Never count anything as shipped or received** until Derek says so. Open POs, ETAs and Owlery Delivered Dates are risk, not coverage. Report NetSuite IF/IR as record status only.
- Owlery/Convoy output = [system record]. Granola meetings = dated plans, so tag [confirm current status] unless a newer source confirms.
- When a live source contradicts the file, lead with the newer fact, flag the conflict in one line, and offer to update `context/UNIS-context.md`. Don't silently rewrite it.
- NetSuite through the MCP connector only; read-only unless Derek asks for an edit. On defined SOP lanes (TO creation, ASMB receipts), act on the SOP and flag assumptions in one line.
- Answer style: lead with the answer, no recap of steps, extras get at most one line.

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