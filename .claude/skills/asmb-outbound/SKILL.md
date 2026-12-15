---
name: asmb-outbound
description: >
  Preps existing NetSuite Transfer Orders for fulfillment from an Assemblers (ASMB)
  shipment export. Covers the BMC (Bolke Miller) and Nellson-Anjou outbound lanes. Use
  whenever the user shares an ASMB "Shipment Item" export (CSV or Excel, any column
  layout) and wants matching TOs reconciled/prepped, says "process this ASMB file,"
  "prep BMC/Nellson TOs," "do the TO prep again," or gives TO numbers alongside a
  shipment file. Also trigger for "did TO### ship," reconciling a load/truck against
  NetSuite, or fixing stale ship dates/quantities on open ASMB→BMC or ASMB→Nellson TOs.
  Do NOT use for planning trucks, booking appointments, or creating new TOs from a
  production count — that's `bmc-workflow`. Do NOT use for the FL/DSW/Anjou/Envision/
  MFF monthly cycle — that's `to-process`. This skill starts once TOs already exist and
  there's a shipment file to reconcile against them.
---

# ASMB Outbound TO-Prep

## What this actually does — and doesn't do

NetSuite's API cannot create or edit an Item Fulfillment or Item Receipt directly —
they're "transform-only" record types, meaning the only way to create one is the same
action as clicking Fulfill/Receive in the UI. So this skill never touches IF/IR. What
it *does* do is edit the Transfer Order itself — ship date, corrected quantity, and
(where the lane calls for it) the lot commitment — so that when the person clicks
Fulfill/Receive themselves, NetSuite carries all of that through automatically instead
of them re-typing quantities or hunting through a lot picker. Think of it as filling
out the form ahead of time, not signing it.

This means the deliverable of a run through this skill is never a file — it's a set of
edited Transfer Orders plus a clear chat summary of what got changed, what got flagged,
and what's still blocked. Always show that summary; never silently write and move on.

## Why NetSuite alone can't be trusted as the checklist

The shipment file only tells you what it happened to capture. It can't tell you what's
*missing*. So every run starts from NetSuite's own open-TO list, not from the file —
otherwise a TO that never made it into the export (because it hasn't shipped, or
because of some upstream glitch) silently falls through the cracks instead of getting
flagged.

## The workflow, in order

### 1. Pick the lane(s) in scope

Right now this skill covers two lanes, each with its own reference file because their
mechanics genuinely differ (conversion math, whether lots get touched, dropoff-date
assumptions):

- **BMC (Bolke Miller)** — location ID **45**. See `references/bmc-lane.md`.
- **Nellson-Anjou** — location ID **32**. See `references/nellson-lane.md`.

If the file/TOs point at a destination that isn't one of these (e.g. "Cold Track,"
"RealCold Lockhart," or any other new destination), stop and ask which lane logic
applies before proceeding — don't assume a new destination follows BMC's or Nellson's
rules just because the file format looks the same. Building out a new lane means doing
the same empirical work described in the reference files (derive the quantity
conversion, confirm whether lots get touched, confirm the dropoff-date assumption) —
don't skip that just because the shape of the problem looks familiar.

Read the relevant lane reference file(s) now, before going further — they carry the
specific field names, payload shapes, and hard-won gotchas that make the difference
between this working cleanly and hitting an avoidable error.

### 2. Build the master list from NetSuite, not the file

For each lane in scope, query NetSuite directly for every open Transfer Order:

```sql
SELECT id, tranid, status, BUILTIN.DF(status) as status_label, trandate, shipdate
FROM transaction
WHERE type='TrnfrOrd' AND status NOT IN ('G','H') AND transferlocation=<lane_location_id>
ORDER BY trandate
```

`G` = Received, `H` = Closed — everything else is still open and potentially actionable.
This list is the checklist for the rest of the run.

### 3. Parse the shipment file

ASMB's export format has changed at least four times already (cumulative CSV with just
a case-quantity column → delta CSV/Excel with both Base and Case quantity columns →
wider pulls covering more destinations). Don't assume the column layout — run
`scripts/parse_shipment_file.py` on the file first; it auto-detects the shape and
normalizes everything into one row per (TO, item, lot) with ship date, base quantity +
unit, and case quantity + unit, regardless of which format came in. If it hits a
genuinely new layout it can't parse, read the raw file yourself, figure out the new
shape, and update the script rather than one-off parsing it by hand — the next file
will probably look similar.

The "Ship Order reference number" column sometimes holds more than one token (e.g.
`REUP-JULYREPACK2-ASMB-BMC-009, TO804`) — the script extracts the `TO\d+` pattern and
ignores the rest. It also strips numeric suffixes like `TO763-1` down to the base `TO763`
so multi-truck splits of the same TO get summed together, not treated as separate orders.

### 4. Match file rows to the master list, and characterize every gap

For each TO in the master list:

- **Rows found, quantities check out** → routine, proceed to step 6.
- **Rows found, quantities look wrong** → step 5 (variance handling).
- **No rows found, TO's ship date is still in the future** → not shipped yet, nothing
  to flag. This is expected and not an anomaly.
- **No rows found, TO's ship date has already passed** → flag as "needs a status
  check," not "skip." Something is off — the TO might genuinely not have shipped yet
  despite the date, or it might have shipped under a reference the file didn't capture.
  Don't guess; surface it.

Also don't assume a TO that was blocked in a previous run is still blocked — inventory
and TO status both change over time (a lot that was short last week may have been
replenished; a stale unapproved TO may have been rejected or closed by someone else
since). Always re-check current state fresh rather than carrying forward an old verdict.

### 5. Handle quantity variance

Comparing "what actually shipped" (from the file, converted per the lane's rules) against
"what NetSuite has ordered" will very often turn up small differences — a case short, a
few units over. The standing rule (confirmed by Derek, applies across every lane):
**edit the TO's line quantity to match what actually shipped, not what was originally
ordered.** NetSuite's own record of "what's expected" should reflect reality, and this
also gates a food-safety-relevant lot traceability concern downstream — don't fulfill
against a stale ordered quantity when the real number is known.

Where to draw the line between "just fix it" and "ask first" is a judgment call, not a
fixed threshold — a single case out of 1,260 is routine and gets corrected without
ceremony. A shipment that's 15%+ off, or a variance whose direction/scale doesn't look
like normal shipping slop, is worth a one-line flag in the summary even if you go ahead
and apply it (small-to-moderate cases), or worth pausing for confirmation before
writing anything (large or structurally odd cases — e.g. a truck that shipped half of
what a full-pallet TO called for, or a quantity that isn't even a clean multiple of the
item's case pack to begin with). When in doubt, flag rather than silently correct —
it's cheap to ask and expensive to quietly rewrite a transaction incorrectly.

### 6. Lot-level reconciliation (where the lane requires it)

If the lane's rules call for committing specific lots (see the lane reference file —
Nellson explicitly does not, BMC does), this is the step where real problems hide that
an aggregate quantity check will miss entirely. A TO's total can match perfectly while
individual lots don't reconcile against what's actually on hand — this has happened
more than once already. Before committing any lot:

```sql
SELECT il.inventorynumber, ibq.quantityonhand, ibq.quantityavailable
FROM inventorybalance ibq
JOIN inventorynumber il ON il.id = ibq.inventorynumber
WHERE ibq.item = <item_id> AND ibq.location = 1
  AND il.inventorynumber IN (<lot codes needed for this batch>)
```

Run this immediately before writing, not from an earlier check in the same session —
inventory here is live and contested; other fulfillments can happen concurrently while
this workflow runs, and one TO's need can also collide with another TO in the same
batch drawing from the same lot. If any lot's implied quantity exceeds what's actually
available, stop and flag that specific TO — don't guess which lot should absorb the
gap. This is a lot traceability field on a food product; a wrong guess here is a real
problem, not a cosmetic one.

### 7. Write the prep

Once quantities and (if applicable) lots are confirmed for a given TO, edit the
Transfer Order via the NetSuite connector's `ns_updateRecord`. The exact payload shape,
including the non-obvious `custbody5` "Dropoff Date" field, is in
`references/netsuite-mechanics.md` — read it before the first write of a session, the
field names are not what you'd guess from the metadata catalog.

### 8. Report back clearly

Close every run with a plain-language summary grouped as: TOs fully prepped (and what
changed on each), TOs flagged for a decision before proceeding, and TOs left alone
because nothing was wrong. Don't just say "done" — the person running this needs to
know exactly which transactions were touched and why, since these are live accounting/
inventory records for a food company where NetSuite is the source of truth. If asked
later "what did we do," this summary (and the memory this project already keeps) should
be able to answer without re-deriving anything.

## Adding a new lane later

If a new destination needs this treatment, follow the same discovery process used for
BMC and Nellson: confirm the NetSuite location ID, pull a real TO record to see its
line structure (single simple line vs. Parent/Spec multi-line), work out from a clean
example whether the file's quantity column needs a conversion factor or is already in
NetSuite's native unit, and confirm with the person whether lots should be touched at
all for that lane. Write up the findings as a new `references/<lane>.md` file rather
than folding it into an existing one — that's what keeps this skill's core workflow
(steps 1–8 above) stable as more lanes get added.
