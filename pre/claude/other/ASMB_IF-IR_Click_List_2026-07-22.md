# ASMB Inbound — IF/IR Click List (from Receipt Item (2).csv, processed 7/22/2026)

All TO edits below are already written to NetSuite. Dropoff Date (custbody5) set to actual delivery date on all 14 TOs. Ship date updated on unshipped TOs only.

## A. Full IF + IR (TO qtys already corrected to actuals — just click Fulfill then Receive)

| TO | Date to use | Item(s) | Qty (edited) | Prior qty |
|---|---|---|---|---|
| TO784 | 7/14 | Completed Vanilla Crisp | 18,846.3 | 20,000 |
| TO862 | 7/20 | Soluble Corn Fiber (Promitor) | 11,200 | 9,800 |
| TO866 | 7/22 | Acid Casein | 42,989.7 | 43,596.41 |
| TO867 | 7/22 | Acid Casein | 42,989.7 | 43,596.41 |
| TO868 | 7/22 | Acid Casein | 42,989.7 | 43,596.41 |
| TO2166 | 7/22 | EPG-S | 21 totes (=42,000 lb) | no change |
| TO2169 | 7/22 | Collagen / CD Wrappers / Vanilla Crisp | 24,156 / 177,197 / 1,080 | 24,691.8 / 176,400 / — |

## B. Remainder IF + IR (partially processed already — fulfill/receive the remainder)

| TO | Date | Remainder to IF | Remainder to IR |
|---|---|---|---|
| TO661 | 7/6 | Egg White 7,425.83 | same |
| TO663 | 7/6 | Egg White 749.53, Ace K 135 | same — **see warning below** |
| TO697 | 7/10 | Collagen 1,569.76 | 1,772.44 (received 28,651.32 → 30,423.76) |

**⚠ TO663 inventory gap at First Logistics:** Egg White available is only 227.17 (7,653 on hand, 7,425.83 committed to TO661); Ace K on hand 55 vs 135 needed. ASMB physically received the full quantities, so FL's book inventory is short — resolve before the IF will save (likely needs an inventory adjustment or cycle count at FL).

## C. Edit the IF down first, then TO closes (MCP blocked: "cannot be overfulfilled")

IRs on these already match ASMB actuals; the IF is overstated vs what arrived.

| TO | IF to edit | Change | Then set TO line qty to |
|---|---|---|---|
| TO724 | IF1696 | Collagen 25,792 → 25,740; Acid Casein 15,435 → 15,432 | same values |
| TO726 | IF1697 | Acid Casein 41,895 → 41,887.4 | 41,887.4 |
| TO733 | IF1705 / IF1706 | Glycerin 24,804 → 24,750; Maltitol 14,330 → 14,300 | 24,750 / 14,300 |

Ping me after the IF edits and I'll push the TO line corrections for these three.

## D. Line to delete

- **TO734 — Ace K 55 lb line (line 13):** never fulfilled, zero receipts at ASMB. Delete it. Other TO734 lines already corrected (Egg White 7,650 → 6,745; Sucrose Ester 1,364 → 176) and fully received — deleting the Ace K line should flip TO734 to Received/Closed.

## Rounding note
Per your call, TO724/TO734 lines were set to the IF's whole numbers (25,740 / 15,432 / 6,745 / 176); ASMB's decimals (15,432.2 / 6,745.77 / 176.37) treated as noise.

## Not in the receipt file (no action taken)
24 other open ASMB-bound TOs had zero receipt rows, including past-due: TO695, TO625, TO665 (Long Grove, June), TO857–TO861, TO863, TO2167, TO2168, TO2170–TO2183, TO2229, LT2036/LT1916-6, LT2036-2, LT2165. Separate cleanup pass needed.
