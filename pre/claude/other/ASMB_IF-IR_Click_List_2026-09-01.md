# Assemblers IF/IR Click List — 2026-09-01
Source: Neulogy "Receipt Item 10.csv" (receipts through 2026-Aug-31 1:42 PM)
Scope: the 22 TOs Derek listed. Master list built from NetSuite open ASMB TOs first.

## READY — click Fulfill, then Receive (5 TOs)
All quantities, ship/dropoff dates and inventory-detail lot assignments are pre-set and verified.
No lot picking required.

| # | TO | Internal ID | Line(s) | Qty | Lot (spec) | Source loc | Dates |
|---|----|-------------|---------|-----|------------|-----------|-------|
| 1 | TO4461 | 334975 | High Protein Dark Chunks | 42,000 | NC1674 | Barchemy | 8/25 |
| 2 | TO4467 | 334980 | High Protein White Chunks | 42,000 | NC1675 | Barchemy | 8/25 |
| 3 | TO2465 | 327128 | Gold 4CT CF BB | 134,200 | PK0236 | First Logistics | 8/18 |
|   |        |        | Milk Protein Isolate | 5,555.59 | PT5474 | First Logistics | 8/18 |
|   |        |        | Glycerin | 2,800 | **BS1014** (was BS1007) | First Logistics | 8/18 |
| 4 | TO2537 | 350927 | Peanut Oil | **2,000** (was 1,985) | FS2036 | UNIS - Chicago | **8/31** (was 8/28) |
| 5 | TO4349 - LT2200 | 331190 | Completed Vanilla Crisp | 34,800 | NC1640 (assignment fixed 32,400 → 34,800) | Georgia Nut - W Howard | 8/19 |

## DO NOT CLICK — already complete
- **TO2461** — IF2945 + IR1975 posted 8/25; all 7 lines fully fulfilled AND received.
  Still shows "Partially Fulfilled" only because of a 0.0000037 lb float residue on the
  Blueberry WONF Flavor line. **Action: close the order** so it drops off the open list.

## BLOCKED — inventory/location problems, cannot be prepped
- **TO2339** (302536) — 2,100 lb Detroit Dark Chunks NC1671, physically received at ASMB 8/5
  (receipt 5196804, lot 260860-D). TO ships from location **"Summit Cold - Summit, IL"**,
  which holds **0** of NC1671. The 5,700 lb sits at location **"Summit Cold"** (only 724.99
  uncommitted). Fix: correct the TO's source location, or move the stock via IA. Open 4 weeks.
- **TO - LT4348** (331189) — Derek confirmed the material received was **silica crisps**.
  A matching spec exists under the same parent: VIA 2061 "Completed Vanilla Crisp
  (1111-Linus Silica)" = lot **NC1669**. BUT NC1669 has **0 on hand at Georgia Nut - W Howard**
  (the TO's source); the only NC1669 stock is 34,800 already sitting **at Assemblers**.
  So the silica crisps were never booked into W Howard. Fix: book the production into
  W Howard (or re-point the TO), then switch the line spec NC1640 → NC1669 and cut
  23,775 → 22,775. Left completely untouched.

## NO RECEIPT IN FILE (14 TOs)
### Not yet shipped — expected, no action (12)
TO2565, TO2566, TO2567, TO2568, TO2569, TO2570 (LT4347 FL, ship 9/1)
TO2571, TO2572 (LT4347 DSW, ship 8/31, dropoff 9/4)
TO2573, TO2574, TO2575 (LT4347 Summit, ship 9/1)
TO2579 (ship 9/2)

### Genuine gaps — should have landed, chase Assemblers (2)
- **TO2514** (345336) — ship 8/24. Replaces TO4481 / TL-LT-4346-FL-002. No FL-002 receipt
  appears anywhere in the file (FL-001, FL-004, DSW-001, DSW-002 all present).
- **TO2536** (350826) — ship 8/28. No receipt.

### DATA DEFECT — fix before either is ever fulfilled
**TO2514 and TO2579 have `custcol_ccc_spec` NULL on every line** with spec IDs present as free
text — the exact broken pattern from the 2026-08-07 Rachael/Amy escalation. Must be repaired
(walk Parent -> Spec Name) before Fulfill/Receive.

## OTHER OPEN ASMB TOs (not on Derek's list, none in this file)
Fulfilled, awaiting receipt (IR only): TO625, TO665, TO695, TO2382, TO2522, TO4482
Pending fulfillment: TO2555
