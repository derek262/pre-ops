# Warehouses tab: dock caps and every load at the dock (Derek 12/8)

Derek 12/8 00:19: "I agree with 1 and 2, can you execute" (1 = real dock caps, 2 = every load at the dock, not only production runs). Live from dashboard version 1796707407-c8a1.

## What the tab does now
- Dock plan counts every load at each dock for the next 14 days:
  - Owlery loads (as before, via owlRows() + OWLAPI);
  - NetSuite TOs with no Owlery load yet: pending-fulfillment TO = outbound at its origin dock on the ship date; any open TO = inbound at its destination dock on the dropoff date (custbody5);
  - open NetSuite POs by ETA (expected receipt date), one load per PO per ETA at the receiving dock. POs referenced by an open TO tranid or memo are skipped (the TO is the truck, e.g. TOGN - LT4647, TO-LT4747).
  - The engine skips any TO or PO that an Owlery load already carries, and anything dated before the dashboard's as-of date.
  - Open POs past their ETA and not received are not drawn; their count per dock shows under the grid (12/8: UNIS 61, BMC 3, ASMB 1, Summit 1).
- Dock caps are per direction, loads a day (RULES.capDir): ASMB 8 in / 8 out, UNIS 3 out (Derek's confirmed limits, 12/3 board). Summit, BMC, Nellson Ontario, Tandem: no cap yet (they keep the old relative "heavy" rule). A cell is red when inbound or outbound is over its cap. Caps can be changed in the Capacity table (saved in the viewer's browser); the defaults live in RULES.capDir.
- Capacity table: cap in, cap out, peak in and peak out with dates, days over cap, utilization at peak.
- Clicking a cell lists every load; PO and NetSuite-only rows are labelled "(PO ETA, not a booked truck)" / "(NetSuite TO, no Owlery load)".

## Daily refresh (step 3d of claude/dashboard_daily_refresh.md)
Run both SuiteQL queries through the NetSuite MCP connector (one at a time). Keep the RPAD pad column: it forces the result into a tool-results file so it is never retyped.

Open TOs:
```sql
SELECT t.tranid, t.status, t.shipdate AS ship_d, t.custbody5 AS drop_d,
  (SELECT MAX(BUILTIN.DF(h.location)) FROM transactionline h WHERE h.transaction=t.id AND h.mainline='T') AS from_loc,
  (SELECT MAX(BUILTIN.DF(l.location)) FROM transactionline l WHERE l.transaction=t.id AND l.mainline='F' AND l.quantity>0) AS to_loc,
  (SELECT SUM(TO_NUMBER(NVL(l.custcol_ccc_of_pallets,'0'))) FROM transactionline l WHERE l.transaction=t.id AND l.mainline='F' AND l.quantity>0) AS pal,
  t.memo, RPAD('x',200,'x') AS pad
FROM transaction t
WHERE t.type='TrnfrOrd' AND t.status IN ('B','D','E','F')
  AND t.trandate >= TO_DATE('<today minus 100 days>','YYYY-MM-DD')
```
Open POs:
```sql
SELECT t.tranid, t.status, BUILTIN.DF(t.entity) AS vendor, BUILTIN.DF(tl.location) AS loc, tl.expectedreceiptdate AS eta,
  COUNT(*) AS nlines, SUM(tl.quantity - NVL(tl.quantityshiprecv,0)) AS open_qty, RPAD('x',150,'x') AS pad
FROM transaction t JOIN transactionline tl ON tl.transaction=t.id
WHERE t.type='PurchOrd' AND t.status IN ('B','D','E') AND tl.mainline='F' AND tl.itemtype IS NOT NULL
  AND tl.quantity > NVL(tl.quantityshiprecv,0)
  AND tl.expectedreceiptdate >= TO_DATE('<today minus 14 days>','YYYY-MM-DD') AND tl.expectedreceiptdate <= TO_DATE('<today plus 24 days>','YYYY-MM-DD')
GROUP BY t.tranid, t.status, BUILTIN.DF(t.entity), BUILTIN.DF(tl.location), tl.expectedreceiptdate
```
Then `python3 dock_refresh.py index.html <to result file> <po result file> <as-of date> index.html` (claude/dock_refresh.py). It replaces only the block between `/* DOCK:start` and `/* DOCK:end */`. If NetSuite is down, keep the previous DOCK block (the engine drops its past dates) and name its as-of in the summary.

## Do not regress
dashboard_guard.py checks `/* DOCK:start` and `const dirCap=id=>`. Never remove the DOCK block, dirCap/capTxt, the direction-aware isHeavy, suggest() and capacityHTML(), or the `capd` change handler.

## Open
- Caps for Summit Cold, Bolke Miller, Nellson Ontario, Tandem, and UNIS inbound: Derek to give them.
- A PO counts as one load on its ETA; split POs (LT4668-9 to -14) count one each. Multi-truck single POs undercount.
- UNIS shows 61 open POs past their ETA and not received: either late vendors or receipts not posted.
