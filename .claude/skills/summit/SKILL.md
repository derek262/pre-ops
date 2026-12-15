---
name: "summit"
description: "Use when Derek types /summit or asks about Summit Cold Storage (Summit IL, summitcold.com, Janice, e-Vista, Costco pickups, BMC→Summit, v26001) to load Summit context and pull the right live sources."
---

# /summit — Summit Cold Storage context router

Usage: `/summit <question or topic>` · `/summit refresh` (rebuild the Active State section) · `/summit` alone (5-line status brief) · `/summit release <load>` · `/summit close` (month-end sign-off check).

## Step 1 — Load the base context
1. If the session is attached to the **Warehousing** project, `project_read` `context/Summit-context.md` (10 sections).
2. If it isn't available, use the Core Facts at the bottom and say in one line that the full file wasn't reachable.
3. Don't re-read sources the file already covers unless the router marks the topic live.

## Step 2 — Route the question
Static = answer from the file. Live = file + refresh only the listed sources.

| If he mentions | Section | Type | Refresh from |
|---|---|---|---|
| contact, who, escalate, Janice, Steve, Gary, Carlos, cservice, contract, bailee | 1 Relationship | Static | Gmail only if the person/topic is new |
| lane, origin, destination, BMC, REUP, Costco, Sam's, ONT, Anjou, Denali, Turkey Hill, Hershey | 2 Lanes | Static + NetSuite counts | NetSuite location 24 |
| capacity, pallets on hand, space, forecast, ramp, draw-down | 3 Capacity & holds | Live | Summit daily CSV in Drive (Paul's folder, `Summit_YYYY.MM.DD_1300_InventoryBalanceResults`), Costco PO Tracker › Summit→BMC Plan, Slack #david-costco-sct |
| appointment, hours, release, cutoff, receiving, detention, temp, freezer/cooler, holiday | 4 Receiving & appointments | Static (rules) / Live (specific load) | Gmail cservice@/janice@ threads, Owlery [system record] |
| Gen 2, Gen 2.5, Gen 3, v26001, v25202, QA hold, recall, mold, disposal | 5 QA & segregation | Live | Slack #david-sct, #david-rd-sct, Gmail jrosales@/pawelm@ |
| on hand, lot, count, IA, reconcile, XDOCK, integration, item master, e-Vista | 6 Inventory | Live | NetSuite inventorybalance location 24 vs latest Summit CSV; Slack #netsuite, #david-rm-inventory |
| rate, fee, invoice, accessorial, freight cost, renewal | 7 Commercial | Static (rates) / Live (invoices, quotes) | Drive contract PDF + Big Sheet › 3PL Warehouse Costs AB–AF; Gmail steve@/janice@; Convoy cost by TO |
| a TO#, LT#, PO#, THPO, SO#, TL-…-SUMMIT load, open, this week, what's due | 8 Active state | **Always live** | NetSuite SuiteQL (location 24, custbody5, custbody_ccc_owl_delivered_date, IF/IR via previoustransactionlink), Owlery/Convoy [system record], Gmail appointment threads |
| exception, why did, lesson, history | 9 History | Static | — |
| skill, query, tracker, automation | 10 Tools | Static | — |

If a question spans sections, combine them. If ambiguous, pick the likelier section and say so in one line. Don't ask.

## Step 3 — Workflows

### Release / outbound pick request (`/summit release <load>`)
Draft the email to cservice@summitcold.com, cc janice@ and carlos@ (natural prose, no bullets). Before drafting, check:
- Every line exists on hand at Summit (NetSuite location 24 AND latest Summit CSV). Release only what's on hand. Full pallets unless case-pick is agreed for that order.
- Include item, qty, lot if specified, **destination name + full address, PO/TO #**, pickup date/time, carrier.
- Cross-dock packaging: include Summit **pallet IDs** from the CSV.
- Timing: appointment booked by **3:00 pm the day before**; next-day orders/changes by **3:30 pm local** the day before. Later = same-day ($250 work-in) → flag the fee in one line.
- Temp: state freezer/cooler for any new SKU.

### Inbound to Summit
- Confirm the Summit delivery appointment exists (cservice@ "ALL SET FOR…"). Summit is dock-high only; trailers clean and pre-cooled.
- Mixed-PO loads: pallets must be marked/segregated by PO, or Summit signs "subject to count".
- New item: onboard by email first (Item ID, case type, case dims, case weight, TiHi, cases/pallet, description, eaches/case for packaging).
- Receipts are confirmed the next morning. Request the receipt sheet for truck audits.
- Packaging to Summit: **v26001 only**. v25202 stays at FL / is disposed. Gen 3 packaging → UNIS.

### Changes to a live load
There's no integration, so NetSuite edits reach Summit **only via an emailed updated BOL/release**. A change isn't complete until Summit confirms execution. Always draft the BOL/release email alongside any TO edit.

### Month-end close (`/summit close`)
1. SuiteQL every TO touching location 24 with ship/Owlery date in the month. List: Owlery delivered or past ship date with no IF; IF with no IR; stale Pending Fulfillment.
2. Compare against the Summit outbound/receipt reports (Gmail/Drive). Don't IR off a POD if Summit's WMS hasn't taken the freight in.
3. Output the gap table. Sign-off line only when the gaps are zero or explained.

### Holds
Hold/release instructions go in writing to janice@ + jrosales@ + pawelm@. Name the lot, case count and reason, and copy Quality. Summit segregates under a separate PID and photographs. Disposal needs a certificate of disposal.

## Step 4 — Rules (always)
- **Confidential:** never mention Project UNUM in any output.
- **Never count anything as shipped or received** until Derek says so. Open POs, ETAs and Owlery Delivered Dates are risk. Report IF/IR as record status only.
- Owlery/Convoy/e-Vista output = [system record]. Granola = dated plans → [confirm current status] unless newer source confirms.
- When a live source contradicts the file, lead with the newer fact, flag the conflict in one line, and offer to update `context/Summit-context.md`. Don't silently rewrite.
- NetSuite via MCP connector only; read-only unless Derek asks for an edit. On SOP lanes (TO creation, BMC REUP → use `bmc-workflow`; TO cycle → `to-process`), act on the SOP and flag assumptions in one line.
- Emails: natural flowing prose, no bullets.
- Answer style: lead with the answer, no recap, extras one line max.

## /summit refresh
Re-pull section 8 (open TOs to/from location 24, IF/IR gaps, open POs to Summit, open email asks, latest CSV pallet count). Show the diff vs the file. Write the updated section back after Derek confirms.

## Core facts (fallback)
- Summit Cold Storage Corp (JKC Trucking affiliate), 5450 S Center Ave, Summit IL 60501. Main 708-924-1137. NetSuite location **24 "Summit Cold"** (92/93 inactive).
- Contacts: cservice@ (appointments/releases) → Janice Stang-Jensen, Office Mgr, janice@ x278 → Gary Lewis glewis@ (stuck driver) → Steve Kinloch, COO, steve@ 312-909-1511 (commercial/capacity). Ops cc: carlos@, pawelm@. Holds/disposal: jrosales@. Item master: Robert.
- Internal: Derek = relationship + BMC↔Summit leg + month-end sign-off; Jonathan = tenders/appointments/item onboarding; Paul = TOs + e-Vista daily queries; Kat = integration (not before late Nov); Chuck = contract/rates.
- Hours ⚠ unresolved: Owlery 06:00–14:30 CST; Summit emails cite later. Holidays: 11/26 closed, 11/27 7a–10p, 12/24 & 12/31 7a–noon, 12/25 & 1/1 closed.
- Contract eff. 9/1/2025, auto-renews 9/1; termination notice ≥6 months (by 2/28 for 8/31). Profile 60 pallets; ~296 on hand 11/2.
- Rates ⚠ two sets: contract $22 storage / $20 handling vs Big Sheet $16 / $15. Case pick $0.35, wrap/BOL/lot $5, pallet $16, same-day $250, late >2h $150, re-handling $20/pallet.
- Costco VP12: 420 cartons/pallet, 44 pallets/truck. BMC default repack destination = Summit.
- Key NS fields: custbody5 = Required Delivery Date; custbody_ccc_owl_delivered_date = Owlery Delivered Date; externalid = TL load ID.