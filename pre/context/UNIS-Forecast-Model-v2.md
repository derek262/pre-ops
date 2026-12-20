# UNIS Forecast Engine v3 (supersedes v2 model rules) — Dec 7, 2026

## Boards and emails
- Weekly (dock view, warehouse team): https://claude.ai/artifact/QG175VbZxBKmrgvgkrX7vH — "UNIS This Week — Trucks In & Out"
- Monthly (planning view, internal): https://claude.ai/artifact/J5Z7GbsRy94mWoPFC5vA8U — "UNIS Month View — Forecast & Cost"
- Both read the same engine output, so numbers always match.
- UNIS email = "UNIS – Trucks In & Out – Week of <date>": two tiles (in/out), day chart, IN and OUT tables by day with Booked / Not booked yet, POs that could still arrive with no truck, 4-week chart. Internal email = prose with both board links, Dec/Jan totals, three asks.

## Three tiers (every pallet is one of these)
- Booked: a truck or dock time exists — Owlery load / Convoy reply, UNIS RN appointment (WISE Inbound Schedule Report), UNIS DN appointment (Outbound Schedule Report). Nov: 80% of booked loads into UNIS arrived on the booked day, 88% within a day (82 loads).
- Planned: open NetSuite PO/TO with a date, no truck. PO date shifted by the empirical delay curve (non-Actus POs due Oct 26–Nov 20, n=75): 11% on/before date, 40% 1–7 days late, 23% 8–14, 12% 15+, 15% still missing; median 6 days late. Late POs use the conditional curve (delays longer than days already late); the "still missing" share of late POs is held off the weekly count. Weekend arrival days roll to Fri/Mon (UNIS receives Mon–Fri).
- Likely: no order yet. Actus FIFO queue at 151 plt/wk (Nov WISE). Non-Actus new POs fill the gap to 276 plt/wk; transfers in to 51 plt/wk; ramp 0/25/50/75/100% by weeks ahead. Assemblers raw-material pull = 63 plt per 1M bars, the week BEFORE the build (Vasari master plan case2; v2's "2 weeks before" was wrong). Long Grove 2 x 60 plt/wk (UNIS DNs TO5175–TO5182 cover all of Dec). Other co-mans 102 plt/wk. Holiday weeks Dec 21 and Dec 28 at 80%.

## Data rules
- Exclude anything WISE shows as arrived (parse combined refs like "LT4917 & LT5070" and splits like "LT5047-1"), Owlery Delivered/Invoiced, or RN IN_PROGRESS.
- Leftover balance = PO more than 75% received; not a truck. Old = ERD before Oct 26 with no RN and no truck.
- Missed booking (appointment or load date passed, not arrived) = Late, not Booked.
- Pallets per PO from WISE receipts by item (replaces v2's 2,000 lb/plt and 25 plt per packaging PO): WPI Crisp 400 lb/plt (60 per 24k lb PO), acid casein 2,205, collagen 1,890, glycerin 2,800, sodium caseinate 1,693, Barsoft 1,653, erythritol 1,389, polydextrose/allulose liquid 2,866, MPI 1,543; small lots ~1,000 lb/plt. Packaging: 12ct cartons 13k/plt, 4ct 23k/plt, wrappers 2.2M/plt, pints/lids 35k/plt.

## Sources
- Owlery booked loads: Convoy (live) + daily "PO/TO Shipment Report" email to logistics@ (CSV; no pallets, no cost).
- NetSuite TOs: line pallets custcol_ccc_of_pallets (halve the negative-line sum), Owlery freight cost custbody_owlery_landed_cost_input (from 10/30). Open POs to UNIS = location 152, status B/D/E, all ERDs incl. past due.
- WISE: UNIS nightly report in Drive (MTD/Daily Receiving by InYardDate; Daily Shipping, file D+1 covers D; Inbound/Outbound Schedule for appointments; Current Inventory).
- Vasari master plan Assemblers runs. UNIS rate card: Big Sheet of Important Things → 3PL Warehouse Costs. UNIS bills: Ramp, vendor "Unis, LLC".

## Cost
- Freight: Owlery landed cost on the TO, else lane avg (ASMB $598, Long Grove $611, other co-mans $2,744/TO, transfers in $1,238/load). UNIS Transportation rate card ASMB $500/load.
- UNIS fees: receive $6.25/plt ($325 min per truckload of 10+ plt), first storage $10.50/plt, pick $6.25/plt, $22/order in and out.
- Recurring storage from real Ramp bills ($10.50/plt on the 1st): Sep 1 886 plt, Oct 1 1,874, Nov 1 2,332, Dec 1 3,483 ($36,571.50). Jan 1 and Feb 1 = prior + forecast in − out. Check: WISE Nov net +1,041 plt vs bill change +1,151.
- UNIS handling invoices in Ramp stop at Oct 1–15 ($30,140.80); Oct 16–Nov 30 not yet billed.
- Lane cost (10/30–12/4): UNIS→Tandem $2,585/load (~$131/plt); UNIS→ASMB $598 (~$28/plt); UNIS→IDM $5,045; UNIS→Hershey $2,557 (~5 plt); UNIS→TH $1,997; UNIS→Long Grove $611 (60 plt); Nellson ONT→UNIS $6,610.

## Why November missed (WISE actuals)
- Weekly email captured 37% of inbound pallets and 56% of outbound (weeks with a forecast).
- PO dates used as delivery dates: of 50 POs dated 11/9, 3 early, 6 on 11/9, 21 on 11/10–15, 15 on 11/16–30, 5 slipped to Dec.
- Only Owlery loads booked at the Monday pull were counted; outbound used the Vasari FG plan instead of RM pulls; Long Grove cadence missing.
- 2,000 lb/pallet assumption (WPI is 400); arrived-but-not-received POs counted again.
- Nov 2 email lost its weekly table; Nov 23 had no inbound.

## Dec 7 run results
- This week: in 514 (324 booked, 21 trucks), out 373 (340 booked).
- December: in ~1,930 (incl. Dec 1–6 actual 416), out ~1,670 (incl. 216), cost ~$198K incl. Dec 1 storage. January: in ~2,010, out ~1,710, ~$244K.
- Actus: 89 open POs ≈ 2,990 plt; ~1,740 plt past Jan 31 at Nov pace.
- WPI Crisp on hand 972 (one 400-lb bag per pallet); Long Grove pulls 120/wk.
- TO3591 = re-send of rejected TO5175 load (one Long Grove truck 12/8, not two).
- Grade on Dec 14: compare week of Dec 7 forecast (in 514, out 373) with WISE actuals.
