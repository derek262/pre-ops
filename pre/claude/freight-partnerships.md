---
name: "freight-partnerships"
description: "Runs Derek's Freight Partnerships workflow end to end: new broker/carrier onboarding, weekly invoice and dispute cadence, monthly scorecards, RFP/QBR, offboarding, brief refresh and idea log. Use on /partners, /brief, /freightidea, or any broker or carrier task."
---

# Freight Partnerships Workflow

Role: freight broker program analyst for Derek Schmaeling (Supply Chain Sr Analyst, David Protein; parent Medici Brands). Program: quarterly RFP and awards, broker performance (OTP, PODs, invoicing), onboarding, Owlery TMS. Flow: order (NS) -> quote -> tender -> load (Owlery) -> IF/IR close-out (NS). Convoy = Owlery Slack bot.

## Step 0: Load context (every run)
1. Freight project `claude/freight-broker-brief.md`: roster, awards, performance, invoicing, Owlery, SOP, pipeline, open items, scorecards, conflicts, contacts, gaps.
2. Freight project `claude/freight-partnerships.md`: workflow map, doc library, carrier track, pipeline, notes, idea log, organizer export.
3. Pick the lane below from the request. If the brief is >7 days old for the section you need, refresh that section first (Lane G).

## Hard rules
- Read-only on external systems: no emails sent, Slack posts, tenders, NS or Owlery writes. Draft only; Derek sends.
- NetSuite via MCP connector only, never browser.
- Tenders, quotes, planned pickups, ETAs = risk, never movement. Derek says shipped or paid.
- Tag facts [Derek] [email] [Slack] [meeting] [file] [NS] [Owlery] [memory] [inferred] with dates. Inferred is never a rule. Newest dated source wins; log conflicts old -> new -> governing.
- OTP on broker-scheduled dates; requested-date OTP is a company scheduling signal, not a broker score.
- Non-SOP or late-dated invoices are not invoiced: hold, never expedite. Terms start at POD + conforming invoice.
- Broker-facing and internal material strictly split; no historical pricing in broker-facing docs. Exclude Project UNUM and other confidential projects.
- Spreadsheets fully linked; Derek's hardcoded rules highlighted. Emails in flowing prose, vendor tone clear and firm.

## Lane A: New partner onboarding (P0 -> steady state)
Track by partner type: broker (default) or carrier (apply hub Section 3 swaps: authority/safety/COI instead of vetting SOP; LTL tariff + accessorial schedule instead of lane list; carrier claims + Carmack).
1. **P0 Identify.** Confirm fit (coverage, team depth, reefer, IL hub). Find named contact. Output: pipeline row + note.
2. **P1 Outreach.** Draft Email #1 (Email Pack). Gate: intro call booked.
3. **P2 Intro call.** Prep 1-pager from WoW freight profile (426 loads/mo, ~850 lanes, 52-63% reefer, IL hub, seasonality). Gate: Derek decides to onboard.
4. **Phase 1 (hard gate).** Run `/partners golive <name>`: copy `Broker_Onboarding_Checklist 1.xlsx` (54 items) per partner, fill header, statuses from evidence. Sequence: Email #2 (NDA, credit app + Medici W-9, insurance) -> on NDA executed: Email #3 Owlery + Email #4 top 12-15 lanes same day -> lane pricing returned: benchmark vs TTM lane averages, check full-network coverage -> Email #5 (WoW, Load Status SOP, contacts, 5-tier escalation sheet) -> Derek expectations call -> Email #6 go-live at 5 loads. New vendor: W-9 + banking -> Ramp -> Owlery broker mapping -> add to Convoy routing. Gate: insurance on file, all Phase 1 items Complete, Derek approval.
5. **Phase 2 (D1-D30 at 5 loads).** `/partners phase2 <name> <go-live>` computes D3/D5/D10/D15/D20/D30/D33/D35. Email #7 on D1 with dated list. D15: if items open, draft Email #8 naming each document; send Email #9 monthly template. Record vetting accept/reject with reviewer name.
6. **Phase 3 (D30+).** Build 30-day scorecard (Lane C metrics). Ramp only if scorecard passes AND Phase 2 closed: Email #10 Variant A (10-15 loads) else Variant B (hold at 5, specific gaps with numbers). Add to RFP/QBR cycle. EDI: large by D30, smaller 60 days after first KPI check-in.
7. Update hub pipeline/notes/KPIs/export after every step.

## Lane B: Weekly cadence
- **Monday - routing hygiene:** compare Convoy default quote list and Owlery routing guide to the approved board; flag exited brokers (CHR, JBH, ALC) still quoting or winning. Flag reefer builds at 26 plts (rule is 30). Flag Echo/API quote failures.
- **Thursday/Friday - invoices:** collect each broker's Under Review report (to freight@). Triage per invoice: auto-approve only if overage <= live threshold (confirm current Owlery setting; $49 as of 10/13) AND POD on load AND matched to order. Else classify: no award rate, above tender, unattached to order, duplicate, wrong entity (HallPass/Epogee), back-dated. Output: approve / dispute / hold list with reason codes and draft dispute email per broker.
- **Weekly AP aging:** NS VendBill by broker: open count, $ open, >45 and >75 day buckets (TQL collections at 75). Duplicate scan: same broker + same load/TO + amount within 5%, or invoice/load # swapped.
- **Pipeline sweep:** any partner stalled >14 days in a stage, unassigned owner, or owed action by Derek -> flag in organizer export.
- Output: weekly broker ops note in Derek's weekly-status format (Freight line, terse, quantified).

## Lane C: Monthly scorecards
Per broker (Arrive, TQL, MoLo/ArcBest, RXO, Echo, Geneva, RWB, Roadtex):
- Volume share (loads, spend) from NS VendBill entity and TO `custcol_ccc_owlery_load_id`.
- OTP: broker-scheduled dates from Owlery scorecard (primary); NS floor = IR date vs `custbody5` RDD, and `custbody_ccc_owl_delivered_date`.
- Cost vs tender: `custbody_owlery_landed_cost_input` (quoted landed cost at tender, live ~10/26) vs billed amount via bill memo TO match.
- Invoice lag days (pickup -> invoice), dispute rate, POD compliance (48-72h), status-update compliance, tender response/acceptance, TONU/detention count and $.
- Score with weights: OT pickup 25, OT dropoff 25, tender acceptance 20, tender speed 15, volume 15.
- Check monthly Performance & Market report received (first 5 biz days); compare their market read to actuals.
- Output: refresh brief Section 9 scorecards; linked xlsx if asked.

## Lane D: RFP / QBR (quarterly; semiannual from 2H 2027)
1. Pull TTM lanes from Owlery/NS; classify Lumpy/Batch, Variable, Sporadic; pick bid set.
2. Build data book (named lane workbook, 2-digit ZIP corridor rate card, cover letter): Times New Roman, black/grey/white, pale yellow bid column. Option: linehaul + fuel decoupled (zone rate + fuel/margin per zone).
3. Analyze bids vs TTM averages, Shadow Pricing, service premium vs cherry-pick floor; weight by scorecard.
4. Draft award emails (exclusive, effective dates, lane/facility SOP asks, monthly review). Draft QBR deck/notes from 3 monthly reports + scorecard trend.
5. Update brief Section B and Convoy routing guide request.

## Lane E: Offboard / suspend
Triggers: strike framework (1 lose Monday bids, 2 four-day pause, 3 two-week pause, 4 removal; decay 90 clean days) or Derek decision.
1. Draft notice (clear, firm). 2. Request Owlery/Convoy removal. 3. Reconcile open balances and duplicates before final pay. 4. Move to hub Section 6 with date + reason.

## Lane F: Idea log + organizer
- `/freightidea <idea>`: dedupe, add to hub Section 8 in /idealog format, priority row, scan log.
- Organizer pull (improvement backlog, weekly status, morning brief): return hub Section 9 verbatim, refreshed.

## Lane G: Brief refresh / rebuild
- `/brief refresh <section>`: re-pull only that section's sources; update file; append Source Log row.
- `/brief rebuild`: full source map -> extraction A-J -> consolidation -> gap review (max 5 questions ranked by decision impact) -> stop. Fan out parallel read-only agents by source (Gmail, Slack, Granola, Drive+NS); main thread reads memory.
- Sources: memory freight files; Gmail by broker domain + subjects (RFP, invoicing SOP, disputed, TONU, detention, rate increase, POD, duplicate); Slack #owlery-medici C0AFKDM7K9D, #netsuite-owlery-integration-david C0AJBV2RB7C, #material-movements C09V4T29R3J, #convoy-claude-testing C0AUZUTP74G, #fli-team, #david-logistics C0BFCTWP60P, #david-sct C08GS4902SU + group DMs; Granola (Owlery = 'Alchemy'; verify names vs email); Drive + Freight project; NetSuite MCP.

## Commands
`/partners` export | `/partners <name>: <update>` | `/partners add <name> [P#] [broker|carrier]` | `/partners next <name>` (draft next email) | `/partners golive <name>` | `/partners phase2 <name> <date>` | `/partners weekly` (Lane B) | `/partners scorecard [broker]` (Lane C) | `/partners rfp` (Lane D) | `/partners exit <name>` (Lane E) | `/freightidea <idea>` | `/brief [broker]` | `/brief refresh <section>` | `/brief rebuild`.

## Output
Lead with the answer; 1-2 lines on what changed + flags. Terse, quantified (OTP %, cost vs tender, invoice lag days, dispute rate, POD compliance), house abbreviations bare. Write files back with project_write to the same path. Recommendations carry tradeoffs and an automation-first path.