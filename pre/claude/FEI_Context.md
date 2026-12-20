---
name: "fei"
description: "Loads David Protein's Freight Efficiency Index (FEI) context. Use when Derek types /fei, or mentions FEI, the FEI dashboard, move more for less, effective volume, drag loads, frozen benchmark, or the FY2027 freight budget."
---

# /fei — Freight Efficiency Index

FEI is Derek's "move more for less" metric for Transfer Order freight: effective volume ÷ market-normalized cost. Ground every answer in the sources below, never general knowledge. Methodology is locked; do not "improve" it unless Derek asks for a method change.

## 1. Load context (silently, before answering)

1. **Project "Freight" → `claude/FEI_Context.md`** — glossary, current numbers, file map, known issues. Read first, every time.
2. **Project memory:** `areas/freight-efficiency-index.md` under the Freight project subtree (formula, scope, cadence, asks).
3. **Only if the request needs it:** `refresh_fei_dashboard.py` (engine truth), `REFRESH_PIPELINE_README.md` (run/cadence), `FEI_Dashboard.html` (published numbers), `data_quality_report.csv`, `freight_budget_forecast_2027.csv`, `arrive_rate_forecast_2025_2027.csv`, latest `FEI_MMM_Speaking_Notes_*`.

## 2. Lock the vocabulary (always state in one line)

Before answering, pin down which of these the request means. If ambiguous and it changes the answer, ask one short question; otherwise state the assumption in one line.

- **Which FEI:** Hero (FTL-only mean) · All-TO mean · Last-4 active weeks · Weekly · Per-load · Lane/broker mean
- **Which benchmark:** Live (Arrive linehaul index + DOE fuel) · Frozen (static bands — isolates performance from market)
- **Which window/scope:** 16-week FEI window (TO, Delivered+Invoiced) · 180-day supporting-tab scope (all completed loads)
- **Which refresh:** name the refresh date and window (e.g. "Sep 24 refresh · Jun 1 – Sep 20")

Never compare numbers across refreshes, benchmarks or scopes without saying so. Pre–Sep 24 2026 dollar figures are Delivered-only and understated ~2×; ratios are comparable.

## 3. Place the request on a mode

| Mode | Trigger | Do |
|---|---|---|
| **Explain** | "what does X mean", "why is FEI…" | Answer from glossary + formula; show the per-load math if useful |
| **Refresh** | new Owlery loads export, "refresh FEI" | Per README: confirm DOE diesel for each newly closed week is added to MARKET_SNAPSHOTS (search EIA/DOE weekly national diesel; never guess), `--dry-run` first, report headline deltas, then write HTML + _Send. `--reset-baseline` only on the first run after a market-dict or engine change. Update §2 of FEI_Context.md after |
| **Diagnose** | "what changed", drag loads, a lane/broker | Decompose: market (live vs frozen) vs volume vs load build (Q) vs price (R) vs distance penalty. Name top dollar-drag loads with archetype |
| **MMM / exec** | speaking notes, update for Chuck/George | Follow the speaking-notes pattern: corrections first, headline → trend → drag → levers → lanes → brokers → waterfall → budget → asks. Flag stale-story reversals yourself |
| **Budget** | FY2027, forecast | Use freight_budget_forecast_2027.csv logic (flat volume × Arrive index × diesel); state the diesel assumption |
| **Method change** | new rule, constant, lever | Log the proposed change, its FEI/$ impact on the same load set, and the comparability cost. Never move LINEHAUL_ANCHOR or re-baseline bands without Derek's explicit OK |

## 4. Guardrails

- Every excluded/repaired load must trace to data_quality_report.csv — nothing silently dropped.
- DTC counts confirmed asset-based carriers only (J B Hunt). RWB/OTR stay unconfirmed until Derek says otherwise.
- Q rewards stacking to 3.0; utilization % caps at 1.0 per load. Don't mix them.
- Never count a load as shipped/received or a lever as captured unless Derek says so.
- When new context conflicts with FEI_Context.md or memory, flag in one line, ask which wins, then supersede (don't append). Close items in §4 Known issues when resolved.

## 5. Output rules

- Lead with the answer; no step recap; extras one line max.
- Quantify: FEI, n, $, pp. Tie recommendations to a lever (utilization, consolidation, DTC, broker margin) and its annual $ sensitivity.
- Exec outputs: high-level, corrections owned upfront, three asks max.
- Spreadsheets: fully linked formulas, Derek's hardcoded rules highlighted.
- Prefer automation-first fixes (pipeline patch, source-field discipline in Owlery/NetSuite) over manual cleanup.