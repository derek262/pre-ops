---
name: "rfp"
description: "Loads David Protein's freight RFP context. Use when Derek types /rfp, or mentions the RFP, bids, data book, broker awards, SLC memorandum or the RFP workflow doc."
---

# /rfp — Freight RFP context

When this triggers, the topic is the quarterly freight RFP: data book through award, Owlery load, monitoring and broker re-tiering. Ground every answer in the sources below. Don't answer from general knowledge.

## 1. Load context (silently, before answering)

1. **Workflow doc (source of truth for the process):** Claude Doc "Freight RFP Workflow"
   - Link: https://claude.ai/artifact/Bt8McEVbdoJPGRgwyPYLdE
   - Doc id: 581eda0b-5150-4f4a-bcf5-c82728a2d019
   - Tab: 423b5dad-5ea1
   - Body node: 6662bb15-0c11
   - Read the outline first, then only the section the request touches. Sections: Purpose & scope · Current state & cycle history · Workflow stages (8-stage diagram + gate table) · Scoring & analysis methods · Service terms (SLC memorandum) · Tools & automation · KPIs · Source library by stage · Gaps & improvement backlog.
2. **Claude Project "Freight":** use the Projects tool to read the master files named in the doc's Source library. Read only the ones the request needs.
3. **Project memory:** overview.md and strategy-and-methods.md under the Freight project subtree.

## 2. Place the request on a stage

Tie the request to one stage and say which in a few words (e.g. "Stage 4 — Analyze + score"):

| # | Stage | Master sources |
| --- | --- | --- |
| 1 | Prepare data | Owlery CSV, NetSuite, RFP Math, EPG Schedule, FEI Dashboard, Gmail BOLs |
| 2 | Build data book | RFP Data Book 10.12 (internal), RFP Data Book For Brokers (broker-facing), non-binding wording |
| 3 | Run bid | Contract Board + Spot Board brokers, hard deadline |
| 4 | Analyze + score | RFP Aggregated 10282025, Shadow Pricing, DAT, scorecard (OTP 25 / OTD 25 / tender acceptance 20 / tender speed 15 / volume 15) |
| 5 | Award | Winners tab, SLC memorandum (newer Brokers Copy = operative) |
| 6 | Load to Owlery | Routing guide, auto-tender / exception rules |
| 7 | Monitor | Owlery loads, invoice audit, KPIs |
| 8 | Re-tier brokers | Scorecard → Contract / Spot roster, corrective actions |

## 2a. Inputs to request up front (ask Derek's group in one message, Stage 1)

Ask for all of these at kickoff so the build runs in one pass:

1. **Geographic outbound split by DC and pack** (4ct / 12ct / bulk). Include any DC openings or closures, e.g. ColdTrack Edison → RealCold NJ, 111 NJ-10, East Hanover NJ 07936.
2. **Vasari production runs for the bid window.** Use the master bar plan and the frozen dessert (FD) plan, with facility, SKU, pack and bars or pints per run.
3. **Frozen dessert fulfillment split.** Site share and annual pints, plus which co-mans are in scope.
4. **Co-man changes.** Who is closing and where their volume goes, e.g. Nellson → Tandem, First Logistics → UNIS, Mount Franklin / Envision removed.
5. **Owlery exports from BOTH books.** The DP main book, and the HallPass/Linus book (Murphy, RoadTex, RM Palmer, GNut live only there).
6. **The Epogee / Murphy outbound TO export** (Transfer-orders CSV).
7. **Dates.** Issue date, deadline, award date and rate validity window.

Pull these yourself, without asking:

- NetSuite TOs, using the mainline transactionline location because the header location is null.
- NetSuite work orders, for the BOM per bar.
- VIA pack and pallet data (`custrecord_ccc_eaches_per_pack`, `custrecord29`).
- Vasari via MCP. The plan lists Tandem as facility "MPTO".

## 2b. Volume model (plan lanes replace history)

- **Plan lanes come from the production model, not Owlery history.** Plan lanes are:
  - co-man → DC and BMC
  - BMC → Summit
  - UNIS / Summit → co-man
  - chunk and crisp suppliers → Summit / co-man
  - FD co-man → FD DCs
  - Murphy (Epogee)

  Flag them in Lane Master, exclude their history, and rebuild them in Volume Build.
- **Outbound trucks** = bars ÷ bars-per-truck, by pack.
  - Derive bars-per-truck from full ASMB → RealCold Lockhart TOs: C4 126,672; C12 213,408; bulk-132 to BMC 166,320; BMC VP → Summit 221,760.
  - Split by the DC table from the last 3 months of NetSuite outbound.
- **Inbound trucks** = Vasari bars × BOM lbs per bar (from work orders), ÷ 42,000 lb per truck.
  - Dry material comes from UNIS; reefer material from Summit.
  - Packaging pallets come from VIA, at 26 pallets per dry truck.
  - Reverse the same chain for supplier → Summit/UNIS lanes. The chunk and crisp supplier split is a rule to confirm.
- **Frozen dessert:** 1,200 pints per pallet × 30 pallets = 36,000 pints per reefer truck (from the [LIVE] David Product Information sheet). Split by site share.
- **Epogee:** last 3 months of TOs × (1 + uplift).
- **Volume rule:** use the last 3 months plus the uplift. Every Claude-set number goes on a Plan Rules "assumption booklet" tab, highlighted, for Derek to audit.
- **Flag conflicts in one line.** Example: Vasari total vs a stated weekly bar rule.

## 2c. Bid portal

The Bid Desk artifact (https://claude.ai/artifact/W3zT4U2YjPBVR3S6TExen1) records broker files and ranks each lane.

- Rates only go down. The lowest rate a broker ever gives stands. Raises and blanks on resubmission are ignored.
- Ties go to the earliest submission.
- It drafts rank-only broker notices, with no rates and no gaps shown.
- Outside brokers cannot write to an artifact. Files come in by email and Derek or Claude records them.
- For each new cycle, swap the LANES array and the DEADLINE.

## 2d. Pipeline mechanics

Run the scratchpad scripts in this order: build.py (remaps, plan-lane flags) → stage2.py (dates, data book) → volume2.py (Vasari/BOM/FD/Epogee model) → broker.py (locked broker book).

Before and after every LibreOffice recalc, run:

```
pkill -9 -f soffice; rm -f outputs/.~lock*
```

A stale lock file hangs the recalc.

## 3. Name the cycle

Cycles get confused easily, so always name the one you mean:

- **Q1 2027:** Issue Nov 18 2026, due Dec 2 5 PM CT. 96 named lanes and 1,171 loads, built from Vasari + BOM + Epogee. Broker Info card dropped. Brokers must name their people and carriers, re-sign the SLA, send insurance language, and pre-clear accessorials in Owlery.
- **Q3 2026:** Arrive / TQL / MOLO awards, Lane 2, Lane 19. This is in memory only; no project file supports it yet.
- **Q4 2025:** Oct 2025 bids, 70 lanes, awards to MOLO / Arrive / ALC / ECHO (FTL) and ECHO / ArcBest (LTL). Fully documented in the project.
- **Summer 2025:** 40 lanes, RFP Ag.

If the cycle is ambiguous and the answer depends on it, ask one short question. Otherwise state the assumed cycle in one line.

## 4. New context Derek provides

- File it into the matching section of the workflow doc. Edit only that section and change nothing else.
- Check it off or add items in the Gaps & improvement backlog.
- If it conflicts with the doc or memory, flag the conflict in one line and ask which version wins. Supersede the old fact; don't append alongside it.
- Never count an award, acceptance or signature as done unless Derek says so or a file proves it.

## 5. Output rules

- Lead with the answer. No recap of the steps taken. Extras get one line at most.
- Spreadsheets: fully linked formulas, Derek's hardcoded rules highlighted, Times New Roman, black/grey/white, pale yellow bid column, no color coding.
- Broker emails: flowing prose with partner framing and hard deadlines. Avoid language that undercuts negotiating leverage.
- Translate recommendations into the doc's KPIs where possible.
- Prefer automation-first, system-based fixes (locked template, lane IDs, linked volumes) over manual work.