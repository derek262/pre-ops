---
name: "carrier-invoice-audit"
description: "Reconciles a carrier/broker past-due statement against Owlery invoice and load exports into a linked Excel audit with action buckets to get each invoice into Ramp. Use on /invoice-audit or past-due carrier statements."
---

# Carrier Invoice Audit (Past-Due Statement vs. Owlery → Ramp)

Goal: for every line on a carrier's past-due statement, find its status in Owlery, figure out why it hasn't reached or cleared Ramp, and say exactly what to do to get it paid. Also measure how often the carrier makes billing errors (double billing, rate/accessorial variance, date mismatches).

Output: one fully linked Excel workbook `<CARRIER>_Past_Due_Recon_<YYYY-MM-DD>.xlsx`, plus a short chat answer listing the action per bucket with invoice numbers.

## 1. Inputs

Expect these (Derek exports them from Owlery; all CSV):
- Owlery invoice exports: `needsReview`, `approved`, `disputing`, `archived`, `paymentCreated` (any may be missing, so use whatever is there)
- Owlery `All-loads` export
- Carrier past-due statement (xlsx/csv). If it only comes as a screenshot, transcribe it to values, say so in one line, and ask Derek to spot-check the PO numbers.
- A prior carrier recon workbook may be attached as the format reference. If so, mirror its tab and section layout.

Don't ask clarifying questions if the carrier profile below covers the carrier. Flag assumptions in one line.

## 2. Carrier key mapping (set this first)

Work out these five things from the statement columns and the Owlery exports, then record them on the Notes tab:

| Item | Arrive Logistics | TQL (Total Quality Logistics) |
|---|---|---|
| Statement field = Owlery `Invoice #` | `Load #` | `PO number` |
| Statement field = Owlery `Load` (load ID) | `Shipment ID` | none; older TQL loads use the PO # itself as the Owlery Load ID |
| Order ref (TO/SO/LT/PO) source | n/a | `Customer PO` (parse the primary ref by hand into a yellow input column) |
| Rebill suffix | n/a | trailing letter (A, R, …) |
| Aging | `DPD` given | `Days old` as of the statement date; DPD = Days old − terms (Net 30) |
| Ramp columns on statement | In Ramp?, Ramp Status, Ramp Amount | Ramp, Ramp Status (`#N/A` = not found) |
| Double-invoice signal | Shipment ID appears as an Owlery Invoice # | one Owlery load with 2+ invoices |

For a new carrier, infer the same rows and state them in one line before building.

## 3. Data prep

- Stack every Owlery invoice export into one `Owlery_Invoices` tab with a `Source Report` column (Needs Review / Approved / Disputed / Archived / Payment Created). Normalize the columns: Invoice #, Load, Orders, Invoice Date, Payment Due, Pickup Date, Awarded ($), Actual ($), Reason (No-Auto-Approval reason / Approval reason / Dispute reason / "Archived <date>"), By, Sent to Accounting, Tags, GL Code.
- Parse `$4,300` into numbers and `Nov 12, 2026` into dates. Store Invoice #, Load and statement keys as **text** on every tab so MATCH works.
- Payment Created has no Awarded/Actual columns, so it is excluded from the $ checks (note this).
- `Owlery_Loads`: keep Load ID, Reference #s, Status, Exception, Price, Pickup/Dropoff date and location, GL, Tags, Mode, Equipment. Add a token helper column so order refs match exactly:
  `=","&SUBSTITUTE(SUBSTITUTE(SUBSTITUTE(SUBSTITUTE(B2," ",","),"(",""),")",""),"/",",")&","`, then match with `"*,"&ref&",*"`.

## 4. Workbook (banker format, fully linked)

Style: Arial 10; inputs blue; **Derek's hardcoded rules / hand parses yellow fill**; formulas black; cross-tab links green; navy section bars; frozen panes and filters on data tabs. Every derived value is a live formula. Include tie-out cells that show 0 or ✓.

Tabs, in order: `Summary`, `Recon`, `Dup Invoices`, `<Carrier>_Stmt`, `Owlery_Invoices`, `Owlery_Loads`, `Notes`.

### Owlery_Invoices formula columns
Sent to Ramp? (`LEFT(SentToAccounting,12)="Sent to Ramp"`), Inv # = Load ID?, # Owlery Invs on Load (COUNTIF), Actual − Awarded, Accessorial/Var? (|var| > tolerance).

### Owlery_Loads formula columns
Owlery Invoices on Load, Stmt Lines Tied (by key or order ref), Moved but No Owlery Invoice? (Delivered/In Progress with 0 invoices).

### Recon (one row per statement line), with grouped colored headers
- **Statement**: #, key, base key (suffix dropped), customer PO, order ref, date, aging, DPD, balance, Ramp amt, Ramp status (blank/#N/A → "Not found").
- **Owlery invoice**, three-step match with helper rows: (1) exact key = Invoice #; (2) base key = Invoice #; (3) base key = Owlery `Load` on another invoice. Show `Match Via` (Exact / Base # / Via Load ID / None), Owlery Inv #, Status ("Not in Owlery" if none), Inv Date, Awarded, Actual, Actual − Awarded, Sent to Ramp, GL Code (show "(blank)"), Hold/Dispute reason.
- **Owlery load**: status where key = Load ID (or the statement Shipment ID for Arrive-type carriers), load matched by order ref, its status, # loads with that ref, ref load already has an Owlery invoice?
- **Checks**: Stmt − Actual and match?, Stmt − Awarded and match?, Date Δ = statement date − Owlery Inv Date and match? (as a formula), key on statement >1×?, order ref on >1 statement line?, plus a carrier-specific double-invoice flag (Arrive: Shipment ID appears as an Owlery Invoice #, and are both invoices sent to Ramp?).
- **Action**: Code (nested IF, first match wins), then Bucket / Next Step / Owner via INDEX-MATCH to the Summary action table.

### Action buckets (codes; Next Step/Owner text lives on Summary and is editable)
For lines matched with `Exact`:
- A Archived → unarchive, re-link to the correct load, approve (Logistics)
- B Disputed, reason contains "exactly one load" or "not linked" → link the invoice to the right load (or have the carrier resubmit with the Owlery load ID), add the awarded rate, approve (Logistics + carrier)
- C Disputed, other reason (no awarded rate / over rate) → enter the awarded rate from the rate con or approve the variance (Logistics)
- D Needs Review (no POD) → get the POD, upload it, approve (Logistics + carrier)
- J Payment Created → send remittance (AP)
- E Approved, not sent to Ramp → re-trigger the sync or enter it manually (AP)
- F Statement Ramp status = Missing info → fix the missing fields in Ramp, usually a **blank GL code** or missing TO/PO; also fix the GL default in Owlery (AP + Logistics)
- H Sent, Ramp not found → search Ramp by Owlery #/load and resubmit (AP)
- I In Ramp, awaiting payment → confirm the pay date (AP)

Then:
- G Matched via Base # or Load ID → already invoiced under a different #. Check Ramp; remit under the Owlery #; get backup for any delta (AP + carrier)
- (Arrive-type) Shipment ID on 2 statement Load #s → carrier double billing; pay one, get the other credited
- (Arrive-type) Shipment ID used as an Owlery Invoice # → void the duplicate in Owlery; stop or recover it if both hit Ramp
- K Order ref on >1 statement line → possible duplicate; hold and ask for the rate con + POD or a credit
- L Ref load already has an Owlery invoice → accessorial/TONU billed separately; get backup and pay as a manual bill
- M Load Delivered, never invoiced → carrier uploads the invoice to Owlery
- N No invoice, no load → booked outside Owlery; get the rate con + POD, tie to the NetSuite TO/PO, enter a manual Ramp bill (Logistics + AP)

The bucket total must tie to the statement line count (✓).

### Summary sections
1. Inputs (yellow): statement as-of date, amount tolerance ($0.01), date tolerance (0 days), terms (days).
2. Headline: lines and $, past due vs. not yet due, tie-out to the raw statement, aging tie-out.
3. By Owlery status: lines, $, past-due $, %, ✓ tie.
4. Action plan table: Code, Bucket, Lines, $, Past-due $, Not-yet-due $, %, Blocks Ramp?, Next Step, Owner; total ✓ and blocked subtotal.
5. Color key / error tracker: each color with a live count of lines, % of lines, $ on flagged lines, $ variance, Recon columns and rule. Colors: blue = rebill / different # or Shipment-ID-as-invoice; teal = same ref/key on >1 line; red = ≠ Awarded; salmon = ≠ Actual; yellow = date mismatch; orange = blank GL; gold = Ramp Missing info / not found; lavender = load not Invoiced; grey = not in Owlery. Apply as conditional formatting on Recon.
6. Accessorial / rate variance: statement lines matched, plus all Owlery invoices by status; count with data, # Actual ≠ Awarded, frequency, net, over, under, average over per occurrence.
7. Owlery-wide double invoicing: loads with 2+ invoices, how many have both sent to Ramp, $ at risk (load price; say if the price is blank). Detail goes on the `Dup Invoices` tab (keys as inputs, everything else lookups).
8. Date Δ distribution buckets, with a ✓ tie to the matched count.
9. Owlery load status table (Invoiced / Delivered / In Progress / Open / Cancelled): loads, price, loads with an Owlery invoice, loads tied to the statement, read-across.

### Notes tab
Sources with row counts, the key mapping used, matching logic, the hand-parsed fields, and known gaps.

## 5. Build and verify

- Build with openpyxl from a Python script, then recalculate with the xlsx skill's `recalc.py` and fix every formula error (watch for literal "#N/A" text in notes tripping the checker).
- Read back the computed Summary and Recon values. Confirm the totals tie, every line has a bucket, and the bucket assignments make sense on spot checks.
- Also grep the raw exports for each unmatched key and order ref to catch matches the formulas missed (Owlery invoice keyed to the wrong load, rebills, archived invoices).
- Deliver with SendUserFile to `/mnt/user-data/outputs/`.

## 6. Chat answer

Start with the total: lines, $, and how much is blocked from Ramp. Then give one table row per bucket that has lines: bucket, lines, $, what to do, with the specific invoice numbers. Add one line for any duplicate-payment risk found Owlery-wide, and one line for any transcription or parse assumption. Don't recap the build steps.