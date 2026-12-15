---
name: run-readiness
description: "Answers \"how ready for production is the co-man?\" for a David Protein LT run by reconciling the MRP deficit, NetSuite transfer orders, and the co-man's WMS receipt export, then building/updating the per-run dashboard. Use when given a deficit file, a bare list of TO numbers, an inbound schedule, or a co-man receipt export."
---

# Per-run production readiness

Derek sends some combination of: a deficit xlsx, a bare list of TO numbers, his own inbound-schedule xlsx, and a co-man WMS receipt export. The deliverable is a lean single-page HTML dashboard (`run_LT####.html` in the "Deficit Dashboard" project folder + a published artifact) whose lead section answers **can the co-man run on the scheduled date?**

Don't ask what's on the TOs — pull it from NetSuite. Don't ask for freight cost — ask Convoy.

## Order of work

1. Read the deficit file. Its layout varies per run — inspect it, don't assume.
2. Pull the TOs from NetSuite (query below). The memo reveals the run number and lane.
3. Parse the co-man receipt export and reconcile.
4. Ask Convoy (Slack) for freight cost and load status.
5. Build/update the dashboard, render-check once, deliver, publish.

## Reconcile three sources, never two

Required (MRP deficit) × authorized (NetSuite TOs) × actual (co-man receipts). Each pairwise gap is a **different problem with a different owner** — never collapse them:

| Gap | Means |
|---|---|
| required vs. on-a-TO | an unsourced line — nobody is moving it |
| on-a-TO vs. receipted | freight is late **or** NetSuite fulfillment is stale |
| co-man expected vs. TO qty | a receiving count that will fail |

Bucket every deficit line into exactly one state — `RECEIVED` / `IN_TRANSIT` / `NOT_SHIPPED` / `NO_TO` — and report **weight and line count for each**. Headline number = receipted lb ÷ required lb. Weight alone hides that eleven separate materials are stuck; line count alone overstates the damage.

**Before calling anything a freight failure, check Convoy.** "Six loads never shipped" has twice turned out to be "all tendered, some picked up, NetSuite never fulfilled, and the delivery appointments were never moved when pickups slipped." Same numbers, completely different action.

Name the downstream consequence, not the variance: "NetSuite stale on receipted material" lands as "MRP will re-order material that's already on the floor."

## NetSuite: TO headers and lines

MCP `ns_runCustomSuiteQL`.

```sql
-- headers
SELECT t.id, t.tranid, t.trandate, t.status, BUILTIN.DF(t.transferlocation) AS dest,
       t.shipdate, t.memo
FROM transaction t WHERE t.tranid IN ('TO####', ...) ORDER BY t.tranid

-- lines: POSITIVE rows only
SELECT t.tranid, tl.linesequencenumber, BUILTIN.DF(tl.item), tl.quantity,
       BUILTIN.DF(tl.units), BUILTIN.DF(tl.location)
FROM transaction t, transactionline tl, item i
WHERE tl.transaction=t.id AND tl.item=i.id AND tl.mainline='F' AND tl.taxline='F'
  AND tl.quantity > 0 AND t.tranid IN (...)

-- origin: the NEGATIVE rows carry it
SELECT DISTINCT t.tranid, BUILTIN.DF(tl.location) FROM transaction t, transactionline tl
WHERE tl.transaction=t.id AND tl.mainline='F' AND tl.taxline='F' AND tl.quantity < 0 AND ...
```

- **Each TO line returns 3 rows** — two negative at the origin, one positive at the destination. Filter `quantity > 0` or you triple-count.
- Status: `B` = Pending Fulfillment, `F` = Fulfilled.
- Rachael's memos carry run + lane + line count ("LT4347 FL -> Assemblers, 6 lines (...)"). No memo usually means a pre-existing order being reused — flag it.
- NetSuite often returns **parent items** ("Acid Casein (Parent)") with no PT/FS/BS/FC/NC spec ID. Match to deficit lines by item name and say so; never invent spec IDs.
- Use a **±1 lb tolerance** on "fully covered" — NetSuite carries decimals (836.89942 vs a 836.9 request) and exact compare falsely reads short.

## Deficit xlsx (Rachael's MRP export)

One sheet, no header row, starts row 2 or 3. Read it before assuming. Common shape: `B` Spec ID(s) comma-separated · `C` PM ID · `D` Ingredient "(Parent)" · `E` Buffer · `F` Lead time (months) · `G` Current inventory · `I` Demand · `J` Deficit (negative).

Some runs add `K/L/M/N` warehouse-pull columns plus a **second lower-right block (Spec ID · UOM · Qty)** that is then the authoritative request. When that block is absent, the deficit column IS the requirement.

The deficit does **not** equal demand − inventory (it nets allocation/on-order). Report it as given; don't recompute.

Identify lines by **Spec ID, never PM ID**. Never mix units in one coverage bar.

## Co-man WMS receipt export ("Receipt Item ##.csv")

Columns: Receipt · Receipt status · Item code · Item description · Lot code · Expiry · Base quantity · Case quantity · Full Pallet quantity · Received at · Receive Order · Receipt reference 1 · Receipt reference 2 · Receive Order expected quantity.

Every one of these traps has bitten:

- **The TO number is in "Receipt reference 1"** (sometimes ref 2, sometimes with the `TL-LT-####-<ORIGIN>-###` truck ID in the other). "Receive Order" is the WMS's own internal id — matching on it finds nothing.
- **Co-man item codes share no key with David spec IDs.** `GRAC25071501N`=NC1676, `300000006126`=BS1013, `Genu-In`=collagen, `Huakang`=maltitol, `1004910`=PT5430. Explicit map only — never fuzzy-match descriptions.
- One row = one lot. Sum **Base quantity** per receipt.
- "Receive Order expected quantity" is the **co-man's** expectation, not the NetSuite TO qty. Report both; trust neither silently.
- "Received at" is `%Y-%b-%d %I:%M %p` (12-hour) — string `max()` picks the wrong as-of timestamp. Parse it.
- The export is workspace-wide. Filter to this run's TOs or you pull in every other LT.

**Reuse `inbound_inventory.py`** in the Deficit Dashboard folder rather than re-deriving: `parse_receipts(path)`, `received_by_to(receipts, tos)`, `readiness(required, to_lines, receipts, to_status)` → `pct_on_floor`, `weight_in(state)`, `gating()`, `summary()`, `unmapped`. Extend `COMAN_ITEM_TO_SPEC` when an unmapped code surfaces. Derek wants this wired into his NetSuite cleaner — ask where that script lives before rebuilding the logic elsewhere.

## Convoy = the Owlery Slack bot

Bot `U0ASZM8LXC5`; DM channel `D0ATG0QVDMF` (also in #transfer-orders, #david-freight-automations). **It answers in a thread on your message**, usually 1–6 minutes — post, do other work, then read the thread.

Working ask: a bare list of TO numbers plus "what are the freight costs on these." It also gives status, broker, miles, load #, pickup/delivery appointments and tracking pings, separates quote-only from tendered, and volunteers real anomalies unprompted.

**Convoy's tables do not survive the Slack MCP read** — only surrounding prose and totals come through. Always ask for **plain-text pipe-delimited lines, one per row, no table formatting.** If a table comes back anyway, re-ask for plain lines rather than reporting only the total.

## Dashboard

Copy the most recent `run_LT####.html` and replace **only** the DATA block plus run-specific labels; bump `generated` and `stage`. Section order:

1. Banner (run, product, destination, requirement, TO count, origins, on-site-by date, receipts as-of)
2. KPI row — readiness %, MRP lines, uncovered lines, TOs, $/lb, NetSuite lagging, over-pull, total freight. Pick a tile count that fills the grid rows evenly.
3. **Production readiness — \<co-man\>** — hero %, stacked weight bar by state, per-spec table (Material / Spec ID / Required / On a TO / Receipted / Coverage / Status / Where)
4. Deficit coverage — **scale bar LENGTH by the line's weight**, fill by coverage. Fifteen identical full bars reading "covered" is pure noise; weight-scaling makes the four materials carrying ~84% of the run dominate.
5. Transfer orders — put **NetSuite status beside what the co-man receipted**. That contrast is the highest-value column on the page.
6. Lanes & origins → 7. Freight cost & FEI → 8. Open before production

Every section needs a graceful empty state. Re-read headings and sub-copy each stage — they go stale fast. Reserve red for real problems; an unstarted stage is muted, not critical. Don't add sections he didn't ask for.

**Brand tokens** (davidprotein.com): Instrument Serif 400 display via Google Fonts; Suisse International → Helvetica Neue for UI; ABC Monument Grotesk Mono → ui-monospace for uppercase letterspaced labels. White / `#f7f5f5` panels / `#ededed` fills; black ink; gold `#b59f4a`; bronze `#a26632`; green `#026f23`; orange `#d66824`; red `#c22e2e`; grid `#dcdcdc`. Square corners, pill chips only, hairline rules, big serif numbers, black-and-gold dark mode.

**FEI** (locked, from `refresh_fei_dashboard.py`): FEI = Q/(R×scaler); Q = min(pallets/cap,1), cap dry 30 / reefer 26; rates $/mi dry 4.00/2.60/1.95, reefer 5.30/3.80/2.90 for <250/<600/≥600 mi; expected = miles<30 ? 300+shortRate×miles : rate×miles×1.1016; λ = min(0.5, floor(miles/250)×0.1); scaler = 1+λ(1−Q)(miles/925). Bands: strong ≥0.70 · watch 0.55–0.70 · drag <0.55.

## Delivery

One artifact + one local HTML file **per run** — never overwrite a prior run's artifact while that run is still delivering. Render with Playwright and screenshot-check once, then `SendUserFile` → `device_commit_files` into the "Deficit Dashboard" folder (`force: true` on re-commits) → publish the artifact titled `Production Run LT####`.

For the artifact copy, strip `<!DOCTYPE>`, `<html>`, `<head>`, `<body>` — the Artifact tool supplies the skeleton. Keep `<title>`, the Google-Fonts `<link>` and `<style>` at the top of the file.