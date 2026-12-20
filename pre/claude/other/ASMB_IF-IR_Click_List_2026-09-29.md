# BMC IF/IR Click List — 2026-09-29

Source: Assemblers "Shipment Item 15.csv" (33 BMC rows, ship dates 2026-Sep-08 → Sep-24)
Scope: ASMB → Bolke Miller (BMC-3), NetSuite location 45. Master list built from NetSuite's
own open-TO list first (54 open; 13 Rejected from May, 41 Pending Fulfillment).
All non-BMC rows in the file (Cold Track, RealCold Lockhart/Clearfield, WinCo, Multibar,
COMPACTOR, Coolabs, individual samples) are out of scope and were disregarded.

---

## READ THIS FIRST — the item-master split recurred

All 16 BMC TOs in this file were written against the **legacy** items `DP-GD-PBC-EA` (1725)
and `DP-GD-CD-EA` (1729), which hold essentially none of these lots at Assemblers. Every
bulk lot in the file lives on **`BULK-132-PBC` (4086)** / **`BULK-132-CD` (4085)**, which
transact in **cases**, not eaches. Same failure mode as the 2026-09-01 run.

Fix applied (the pattern proven by TO797–802, TO4357–4373, all Received): rewrite the line
onto the BULK item, restate quantity in cases (1 case = 132 bars), commit lots in cases.

**Root cause is upstream, not here.** TO creation is still generating these on the legacy
items — 25 of the 25 unshipped TOs below carry the same defect and will each need the same
rewrite. Worth fixing in the TO-creation step rather than repairing them one batch at a time.

---

## READY — click Fulfill, then Receive (12 TOs)

Quantity, ship date, Dropoff Date (`custbody5`) and inventory-detail lot assignments are all
pre-set and verified by read-back. **No lot picking required.** Ship = Receive (same-day, BMC).

### PBC — item rewritten 1725 → `BULK-132-PBC` (4086)

| # | TO | Internal ID | Qty (cases) | Lots committed | Date | Notes |
|---|----|-------------|-------------|----------------|------|-------|
| 1 | TO4374 | 333556 | 1,260 | P25126 1,260 | 9/16 | date was 9/8 |
| 2 | TO4375 | 333557 | 1,260 | P25126 1,092 · P22626 168 | 9/16 | date was 9/8 |
| 3 | TO4376 | 333671 | 1,260 | P25126 1,229 · P22626 31 | 9/17 | date was 9/8 |
| 4 | TO4377 | 333672 | 1,260 | P25226 809 · P25126 451 | 9/17 | date was 9/8 |
| 5 | TO4378 | 333673 | 1,260 | P25226 1,260 | 9/18 | date was 9/9 |
| 6 | TO4379 | 333558 | 1,260 | P25326 1,259 · P25226 1 | 9/24 | date was 9/9 |
| 7 | TO4380 | 333559 | 1,260 | P25226 966 · P25326 294 | 9/23 | date was 9/9 |
| 8 | **TO4381** | 333560 | **1,014** | P25326 908 · P25226 106 | 9/24 | **qty cut from 1,260 — see variance note** |
| 9 | TO4392 | 333677 | 805 | P25226 805 | 9/18 | qty 106,240 ea → 805 cs (+0.15) |

### CD — item rewritten 1729 → `BULK-132-CD` (4085)

| # | TO | Internal ID | Qty (cases) | Lots committed | Date | Notes |
|---|----|-------------|-------------|----------------|------|-------|
| 10 | TO4394 | 333679 | 1,260 | P24326 1,260 | 9/16 | date was 9/15 |
| 11 | TO4396 | 333681 | 1,260 | P24426 1,132 · P24326 95 · P24526 33 | 9/17 | date was 9/15 |
| 12 | TO4411 | 333694 | 847 | P24526 847 | 9/18 | qty 111,784 ea → 847 cs; date was 9/21 |

**Variance note — TO4381.** Shipped 1,014 of 1,260 cases (−246 cs, −19.5%). Set to actual per
the standing rule, approved 9/29. If a second truck against truck 031 lands in a later file,
this needs revisiting before it's fulfilled — otherwise the balance is silently written off.

---

## BLOCKED — do not click (4 TOs)

Lots the file names do not exist as bulk at Assemblers. Not a NetSuite problem — chase ASMB.

| TO | ID | Ship | Problem |
|----|----|------|---------|
| **TO4370** | 333669 | 9/8 | Needs **P22326 469 cs** of CD bulk. P22326 exists only as finished `DP-GD-CD-C12` (Indy 5,290 · Lockhart 744 · ASMB 12) — zero as bulk. **Third consecutive run blocked** (also 8/4, 9/11). Escalate or close. Also needs P22626 12 cs PBC, so it's a 2-item TO either way. |
| **TO4393** | 333678 | 9/16 | Two faults: **P21826 29 cs** has no CD bulk (sits as FB at ASMB 8,428 and as C12 at Clearfield/Lockhart), and **P19926 13 cs** exists *only* on legacy `DP-GD-CD-EA` (1,848 ea), not on 4085 — so it can't ride the rewrite. P24426 1,184 cs is fine. |
| **TO4395** | 333680 | 9/17 | **P22226 46 cs has zero on hand anywhere in NetSuite.** And **P22426 164 cs is on `BULK-132-PBC`, not CD** (864.6 cs) — reads like ASMB mislabeled the flavor on that lot. Confirm which it actually is before anything else. |
| **TO4397** | 333682 | 9/18 | **P22226 23 cs** — same zero-on-hand lot as TO4395. |

**P24326 is now tight.** Was 2,250.6 cs; TO4394 (1,260) and TO4396 (95) consumed 1,355, leaving
**990.6 cs**. TO4395 needs 1,050 of it — so even once P22226/P22426 are sorted, TO4395 is
**59.4 cases short** on P24326. Don't unblock it without re-checking.

Two other lots cleared by a single case: **P24426** (3,375 avail / 3,374 needed) and
**P25226** (3,948 / 3,947). Nothing left to give there.

---

## NO SHIPMENT ROWS — 25 TOs, all ship dates already passed

None of these have an IF or IR posted (verified via `createdfrom` join), and none appear in
the file. All are `REUP-AUGREPACK2`, all 166,320 ea, all still on the legacy items.

| Trucks | TOs | Ship dates | Item |
|---|---|---|---|
| 010–011 | TO4360, TO4361 | 8/21 | PBC |
| 032–041 | TO4382–TO4391 | 9/10 – 9/14 | PBC |
| 048–060 | TO4398–TO4410 | 9/16 – 9/21 | CD |

**Read on the pattern:** the file covers trucks 020, 024–031, 042–047 and 061. The gaps are
contiguous blocks, not scattered — that looks like a **partial export** rather than 25 trucks
failing to ship. Before chasing ASMB on all 25, ask for a shipment pull covering trucks
010–011, 032–041 and 048–060 specifically. TO4360/4361 at 8/21 are the real outliers — five
weeks past ship date is worth a separate question.

---

## Next steps

1. Click Fulfill → Receive on the 12 above, in listed order (CD ones last; P24326/P24426 are tight).
2. Ask ASMB for the missing-truck shipment pull (010–011, 032–041, 048–060).
3. Ask ASMB to confirm P22426's actual flavor (CD per the file vs PBC per NetSuite) and where P22226 went.
4. Decide on TO4370 — third run blocked; the material appears to have moved as finished goods, not bulk.
5. Fix TO creation to write `BULK-132-CD`/`BULK-132-PBC` in cases, so the next batch doesn't need rewriting.

---

## UPDATE — 2026-09-29, later

**11 of the 12 are DONE.** TO4374, 4375, 4376, 4377, 4378, 4379, 4380, 4381, 4392, 4394, 4396
all **Received** at full quantity. IF4204–4215 / IR2742–2753 posted 9/16–9/21. Committed lots
carried straight through onto the receipts (verified: IR2753 = P24426 1,132 · P24326 95 · P24526 33;
IR2750 = P25326 908 · P25226 106). TO4381 posted at the corrected 1,014 cases.

**TO4411 — still Pending Fulfillment, prepped, one click away.** 847 cs `BULK-132-CD`,
lot P24526 committed, dates 9/18. P24526 has 1,448 cs available. Nothing blocking it.

**TO4393 and TO4397 — unblocked by lot substitution (Derek's call, 9/29).**
Rewritten onto `BULK-132-CD` (4085), full shipped quantity preserved, verified by read-back:

| TO | ID | Qty (cases) | Lots committed | Date |
|----|----|-------------|----------------|------|
| TO4393 | 333678 | 1,226 | P24426 1,184 · **P24526 42** (sub for P21826 29 + P19926 13) | 9/16 |
| TO4397 | 333682 | 1,260 | P24426 1,058 · **P24526 202** (179 actual + 23 sub for P22226) | 9/18 |

Substitute lot chosen as **P24526** (exp 9/2/2027) on FIFO — the next-oldest freely available
CD bulk lot. **P24326 deliberately left untouched** (895.6 cs remaining) because it is the only
lot TO4395 could ever draw on. Note P24426 is now down to ~1 case spare after both trucks.

**TO4395 — still blocked, escalated.** Draft posted to #david-supply-chain covering P22226
(no balance record anywhere), P22426 (labeled CD in the file, sits on `BULK-132-PBC`), and
P24326 now 154 cs short after trucks 044/046 consumed 1,355 cs. Also asks for a re-pull of the
missing truck blocks 010–011, 032–041, 048–060.

**Click order now:** TO4411, TO4393, TO4397 — all three prepped, no lot picking.
