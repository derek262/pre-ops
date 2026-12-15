---
name: "to-netsuite-uploader"
description: "Creates and verifies David Protein NetSuite Transfer Orders through the connector (ns_createRecord, recordType transferOrder). Use when a truck plan or line list is confirmed and the TOs need posting, when asked about a TO header or line field, when a TO create call errors (Dropoff Date, custcol_ccc_spec, Invalid transfer order), when location internal IDs are needed, when TO lines need reading back and verifying, or for fulfill/receive and qty/date policy. For the full monthly cycle (deficits, truck building) use to-process; for reconciling an ASMB shipment export against existing TOs use asmb-outbound."
---

# TO NetSuite Uploader

Posts Transfer Orders into NetSuite correctly on the first attempt, verifies them,
and carries the fulfill / receive policy that follows.

**Method:** the NetSuite MCP connector — `ns_createRecord`, recordType
`transferOrder`. **The deliverable is posted TOs, not a CSV.** A review
spreadsheet is a fine interim sanity check, but the job isn't done until the TOs
exist in NetSuite in Pending Fulfillment, ready for Derek to approve and fulfill.

**Scope:** FL, ASMB, DSW, Summit Cold, ONT, ANJ, MFF, Envision Cold, UNIS.

**Not this skill:** building truck loads or consolidating deficits (`to-process`);
reconciling an Assemblers shipment export against existing TOs (`asmb-outbound`);
the ASMB→BMC→Summit repack lane (`bmc-workflow`).

The human-readable version of this reference, for sharing outside Claude, lives
at `_DOCS/NETSUITE_TO_UPLOAD_POLICY.md`.

---

## The governing rule — read this first

**A TO line is write-once.** Line 1 can be patched afterward; **line 2 and beyond
cannot be patched at all** through the connector. Every field you will ever want
on a line has to be in the create call.

There is no cheap fix later — only the NetSuite UI, browser automation, or voiding
by hand. The connector has no delete-line capability either, so an update sent
without a `line` key **appends a duplicate line** that must be voided manually.
TOs cannot be deleted at all, only voided.

So: never create a TO to "get started" and fill fields in later. Resolve
everything first, then post once.

---

## 1. Pre-flight — clear every item before writing the create call

Each item skipped here becomes an unpatchable defect on line 2+.

- Every co-man part number translated to a David **Spec ID**. A `P`/`R` code from
  a co-man is *their* number — never assume it is ours.
- Every Spec ID resolved to the active **"(Parent)"** NetSuite item. Every other
  variant is marked `[DO NOT USE]`.
- Every Spec ID resolved to its **VIA** (Vendor Item Attribute) record id, and
  resolved **by spec** — never by item and never by PM.
- **Work inward from Derek's coverage plan file, one row at a time.** (1) The Spec ID picks the active VIA row (VIA's own `isinactive = 'F'`; the spec is on `custrecord_ccc_vqp_spec` → `CUSTOMLIST1428.name`; `BUILTIN.DF()` cannot be used in WHERE, so join the list or filter in Python). Do not search VIA by `externalid` alone: newer VIA rows have a null `externalid` (PT5470, FC2068, FC2084, FC2086). The VIA record id is the spec number. (2) The line item is that VIA row's `custrecord_ccc_vqp_item`; confirm it is the active "(Parent)" item. Cross-check the plan's Parent ID (PM####) against it, but never use an item-master `externalid` lookup as the source (Derek 12/1). (3) Take UOM, Qty / Pack, Packs / Pallet and the per-run quantity straight from the plan row and compute packs and pallets from them; cross-check parent, pack size and packs per pallet against VIA and report any disagreement rather than overriding either source.
- Ambiguities resolved **by asking Derek**, not guessing. One co-man code can map
  to two Spec IDs (two converters, same physical item).
- Quantities in the right UOM: packaging in **eaches**, raw material in **pounds**.
- **# of Packs** and **# of Pallets** computed from VIA, both rounded up, left
  blank rather than guessed.
- Pick-up and drop-off dates known. **Both are mandatory** and the drop-off
  failure message names a field that exists under a different title.
- Production run number known (`LT{Prod#}`), to write into `custbodyto_related_transaction` on every TO in the run. If the run number is unclear, ask Derek.
- Each PO on exactly one truck, and **no duplicate TO already exists** for this
  lane and run (query below).

If any item can't be cleared, stop and report it rather than posting a line with
a guess in it.

---

## 2. Header fields

| Field | Value | Status | Notes |
|---|---|---|---|
| `customForm` | `{id: 628}` | required | David Protein Transfer Order |
| `subsidiary` | `{id: 4}` | required | David Protein |
| `location` | `{id: source}` | required | the **FROM** warehouse |
| `transferLocation` | `{id: dest}` | required | the **TO** facility |
| `employee` | `{id: 54996}` | required | Samantha White (samantha@davidprotein.com); TOs are posted under her, not Derek (changed 2026-11-23) |
| `tranDate` | `YYYY-MM-DD` | required | ISO only — `M/D/YYYY` returns HTTP 400 |
| `shipDate` | `YYYY-MM-DD` | required | = **Pick-Up Date** |
| `custbody5` | `YYYY-MM-DD` | required | = **Drop-Off Date** |
| `externalId` | `TL-LT-{Prod#}-{WH}-{Seq}` | required | e.g. `TL-LT-2082-FL-001`; multi-stop legs add `-MS-STOP{n}` (§2a) |
| `memo` | free text | required | the run's LT number, then the PO numbers on the truck, comma-separated (the dashboard matches TOs to runs by memo; Derek 12/9); multi-stop legs lead with stop count and route (§2a) |
| `custbodyto_related_transaction` | text, e.g. `LT4618` | required | the **production run's number** (`LT{Prod#}`, the same Prod# in the `externalId`), set on **every TO/load in the run**. Free-Form Text field ("Related Transaction"), header level, so it can be patched later, but set it at create. Never leave blank or put the TO's own number in it |

**The drop-off date trap.** Omitting `custbody5` fails with
`HTTP 400 — "Please enter value(s) for: Dropoff Date."` "Dropoff Date" appears
nowhere under that name — not in `ns_getRecordTypeMetadata`, not in the
`customfield` table, where `CUSTBODY5` is titled **Required Delivery Date**. Form
628 relabels it. Line-level `expectedShipDate` / `expectedReceiptDate` do **not**
satisfy the validation. Set all four date fields.

**Naming convention**, used identically in NetSuite, Owlery, and every email
subject line: `TL-LT-[Production#]-[Warehouse]-[Sequence]`. Sequence can be
priority-ordered (001/002/003) under a tight production window. Multi-stop legs
append `-MS-STOP[n]` (§2a).

**External ID vs Spec ID are different IDs — never conflate them.** External ID is
the TO / truck-doc ID at header level. Spec ID is the ingredient identifier at
line level (`custcol_ccc_spec_id`).

---

## 2a. Multi-stop loads — MS-STOP tagging

Tal's design (2026-12-02), applied to the **load reference, not the TO number**
(Derek). NetSuite holds one From and one To per TO, so a multi-stop truck posts
**one TO per stop**, tied together by `externalId` and `memo`. The TO number
(`tranId`) stays exactly as NetSuite issues it: never rename or suffix it, in
NetSuite or in Owlery.

| Field | Single-stop | Multi-stop, leg n of N |
|---|---|---|
| `externalId` | `TL-LT-5180-UNIS-04` | `TL-LT-5180-UNIS-04-MS-STOP1`, `TL-LT-5180-UNIS-04-MS-STOP2`, … |
| `memo` | PO numbers | `MS {n}/{N} \| {Stop 1} > {Stop 2} > … > {Final} \| LT#### \| {PO numbers}` |

- **Base** = the truck's reference as a single-stop truck would carry it (the lead
  stop's `TL-LT-{Prod#}-{WH}-{Seq}`). Every leg shares the same base; only
  `-MS-STOP{n}` differs. Never append an origin or destination code to the base —
  `TL-TND-1123-UNIS-12-ASMB` is the retired format.
- **Stop order** = the physical route: pickup sequence on a multi-pickup truck,
  delivery sequence on a multi-drop truck. STOP1 is the first dock the driver hits.
- **Stop count and route** live in the memo (`MS 2/2 | UNIS > Summit > ASMB | …`),
  with the route string identical on every leg, so any one leg describes the whole
  load. Use short location names (UNIS, Summit, ASMB, Tandem, FL, ANJ).
- **Dates per leg:** `shipDate` = that stop's pickup; `custbody5` = that leg's
  arrival at its To location. Same-run legs carry the same
  `custbodyto_related_transaction`.
- Board or plan output that still carries `TL-…-<ORIGIN>` stop IDs is rewritten to
  this format at post time. Never post the old suffix.

**Pre-post check — every item must pass, else stop and report:** N legs for N
stops; suffixes STOP1..STOPN contiguous with no gap or repeat; same base and same
route string on every leg; no TO already uses the base (`externalid = '<base>'` or
`externalid LIKE '<base>-MS-%'`).

**Post** legs one at a time in stop order (STOP1 first), then read back the group:

```sql
SELECT t.id, t.tranid, t.externalid, t.memo
FROM transaction t
WHERE t.type = 'TrnfrOrd'
  AND t.externalid LIKE 'TL-LT-5180-UNIS-04-MS-STOP%'
ORDER BY t.externalid;
```

Confirm N rows, contiguous suffixes, one route string, and `MS n/N` matching each
suffix.

**Owlery matching:** the Owlery order number stays the TO number. Legs group on the
base (everything before `-MS-STOP`); a load is valid when it holds STOP1..STOPN with
N equal to the memo count and one route string. Anything else is an exception to
flag, not to connect by hand.

**Retagging** an already-posted multi-stop (legacy `-ASMB`-style reference) is a
header-only patch of `externalId` and `memo` with no line payload (§7).

---

## 3. Location internal IDs

| Facility | ID | Facility | ID |
|---|---|---|---|
| First Logistics (FL) | 44 | Nellson — Anjou (ANJ) | 32 |
| Assemblers (ASMB) | 1 | Nellson — Ontario (ONT) | 2 |
| DSW Distribution Centers | 25 | Mount Franklin Foods (MFF) | 36 |
| Summit Cold | 24 | UNIS — Chicago | 152 |
| Envision Cold | 47 | Bolke Miller (BMC-3) | 45 |
| Long Grove Confectionary (ALG) | 4 | Barchemy | 5 |
| Tandem | 57 | Murphy (Epogee) | 27 |
| Maker's Pride Boise | 137 | | |

The first twelve were confirmed active in NetSuite 2026-09-11; Tandem, Murphy and Maker's Pride came from to-process and were not in that check. Tandem (57) needs `shipOverride` + the Pittsburgh address. This is the one list of location ids.

**Three look-alikes to stay off:**

- `39 "Nellson Ontario"` is **inactive**. Ontario is **2** only.
- `93 "Summit Cold - Hodgkins, IL"` is flagged *DO NOT USE* in NetSuite itself, and
  `92` is a separate Summit, IL record. David's Summit lane is **24**.
- `161 "UNIS - Chicago - Svelte"` is the Svelte entity. David's UNIS is **152**.

For any facility not listed, query `location` and confirm `isinactive = 'F'`
before using it — do not infer an ID from a similar name.

---

## 4. Line fields — set every one of these at creation

Every field below is set in the create call (# of Packs and # of Pallets required since 2026-09-05).

| Form label | Script id | Status | Source |
|---|---|---|---|
| Parent Name | `item` | required | the active "(Parent)" item id |
| Qty | `quantity` | required | deficit, ceiled to a full pack |
| Spec ID Line | `custcol_ccc_spec_id` | required | VIA `externalid` / Item Master |
| Parent Material ID Line | `custcol_ccc_parent_id` | required | the `PM####` code, **from VIA** |
| Spec Line Item Filter | `custcol_ccc_spec_line_item_filter` | required | the line's own item id |
| Spec Line Item (Spec Name) | `custcol_ccc_spec` | required | VIA record id (rectype 1192) |
| # of Packs | `custcol_ccc_of_packs` | required | computed from VIA — §5 |
| # of Pallets | `custcol_ccc_of_pallets` | required | computed from VIA — §5 |
| Line Level Memo | `custcolline_level_memo` | required | co-man part # + PO #; add `\| LT####` when the TO carries more than one run; no co-man part # gives `<spec> \| LT####` |
| Expected Ship / Receipt Date | `expectedShipDate` · `expectedReceiptDate` | required | pickup · dropoff |
| Shipper ID / Receiver ID | `custcol_ccc_shipper_id` · `custcol_ccc_receiver_id` | report gaps | VIA per-warehouse name |

One fully specified line:

```json
"item": { "items": [{
  "item":                              { "id": 3237 },
  "quantity":                          197500,
  "custcol_ccc_spec_id":               "PK0238",
  "custcol_ccc_parent_id":             "PM5339",
  "custcol_ccc_spec_line_item_filter": { "id": 3237 },
  "custcol_ccc_spec":                  { "id": 924 },
  "custcol_ccc_of_packs":              395,
  "custcol_ccc_of_pallets":            8,
  "custcolline_level_memo":            "P10014127 | PO 2222272",
  "expectedShipDate":                  "2026-08-14",
  "expectedReceiptDate":               "2026-08-17"
}] }
```

Omit `units` — the base/stock unit is already correct. Some active packaging items
carry no `unitstype` at all and still post fine.

### Four traps in that payload

**Parent ID does not auto-source.** It does **not** inherit from the item, whatever
older notes claim. TO2447 was created without it and all twelve lines came back
`NULL`; only 42% of order lines on TO-prefixed transfer orders dated 1 Aug –
11 Sep 2026 carry it. Take the value **from the VIA record, not from the plan** —
Item Setup's PM column is deficit-derived and has read the wrong parent (PM4154
for PT5442, where the real parent is PM4162). Treat any deficit or demand file's
PM column as untrusted.

**Spec Name is gated behind the filter field.** Setting `custcol_ccc_spec` alone
returns `Invalid Field Value <id> for the following field: custcol_ccc_spec`. It
only accepts a value when `custcol_ccc_spec_line_item_filter` is set to the line's
own item id **in the same payload**.

**Resolve by SPEC — never by item, never by PM.** One parent can carry many specs
on the same NetSuite item, each with its own pack math and its own name at every
warehouse. PM4142 "Collagen" is item 2517 with six active VIA rows. Resolving by
item or PM cannot tell them apart — that is how TO2478/TO2488 shipped 78,795 lb of
Omya (PT5439) tagged as Halavet (PT5436) on 2026-08-17, caught four days later
only because Anjou's COA lot numbers didn't match their receipt. Note that VIA's
field literally named `custrecord_ccc_spec_id` holds the **parent**; the real spec
code is on the linked list record `custrecord_ccc_vqp_spec` → `CUSTOMLIST1428.name`.
Filter on VIA's own `isinactive`, not the list's — active VIA rows point at
inactive spec entries by design.

**The line memo carries the co-man's number, not ours.** Whoever receives the truck
reads *their* code off the paperwork. Format: `P10014127 | PO 2222272`.

### The two lookups

```sql
-- cross-check only: the "(Parent)" item for a PM. The line item comes from VIA
-- (custrecord_ccc_vqp_item). Every other variant is [DO NOT USE].
SELECT id, itemid, externalid, itemtype, unitstype, stockunit, custitem16
FROM item WHERE isinactive = 'F' AND externalid IN ('PM5339', 'PM5327');

-- newer items have a NULL externalid; find those by name
SELECT id, itemid, unitstype FROM item
WHERE isinactive = 'F' AND UPPER(itemid) LIKE '%COOKIE DOUGH WRAPPER%';

-- the VIA record for Spec Name. Run this even if you know the item id:
-- custrecord_ccc_vqp_item is the line item. Rows with a NULL externalid:
-- match the spec on custrecord_ccc_vqp_spec instead.
SELECT id, externalid, name, custrecord_ccc_spec_name,
       custrecord_ccc_parent_id, custrecord_ccc_vqp_item, isinactive
FROM customrecord_ccc_vendor_quantity_price
WHERE externalid IN ('PK0238', 'PK0226');
```

VIA `name` often carries the supplier in parentheses, which is the fastest way to
separate two specs sharing one co-man code. Where one spec has two active VIA
rows, break the tie on lowest `custrecord_ccc_vqp_consumption_priority`.

---

## 5. UOM, packs and pallets

**UOM rule:**

- **Packaging** — wrappers, cartons, films, the "Gold - …" items → **eaches**
  (`unitstype` 6).
- **Raw material** — maltitol, acid casein, flavors, chunks, peanut crisp →
  **pounds** (`unitstype` 2).
- **Never sum eaches and pounds into one total.** A packaging line at 1.5M eaches
  is plausible, but re-verify any single line that looks like an order-of-magnitude
  outlier before trusting it.

**Packs and pallets are mandatory on every line** (Derek 2026-09-05), set at create
time, and **VIA is the authority for both** — not the Item Master, not the plan,
not the warehouse's paperwork.

```
# of Packs   = ceil(qty / divisor)
# of Pallets = ceil(# of Packs / VIA Packs-per-Pallet)
```

| What you need | VIA field | Script id | Watch for |
|---|---|---|---|
| Divisor, eaches line | Eaches per Pack | `custrecord_ccc_eaches_per_pack` | — |
| Divisor, pounds line | Pack Size | `custrecord_ccc_vqp_packsize` | on packaging rows this is the pack's *weight*, not its count |
| Packs per pallet | Packs / Pallets | `custrecord29` | disagrees with TI-HI on 36 of 487 rows |
| Pallet-build cross-check | TI-HI | `custrecord23` | TI × HI should equal packs/pallet |
| ✕ do not use | Units Type | `custrecord28` | null on 175 of 487 rows |
| ✕ do not use | Lbs/Truck · Pallets/Truck | `custrecord62` · `custrecord63` | stale |

All of these are **free-form text** in NetSuite — parse defensively, never assume
a number.

- **Pick the divisor from the TO line's UOM, not from VIA.** Many packaging rows
  populate both divisor fields.
- **Both round up.** A partial pack still ships as a whole container; a partial
  pallet still occupies a floor position.
- **The one sanctioned exception to "mandatory": leave the field blank and report
  it** where VIA has no divisor or no packs-per-pallet. A blank is a gap someone can
  close; a guess propagates into the truck plan and the BOL as a number that looks
  authoritative. `_SCRIPTS/via_lookup.py --lines lines.csv` (columns
  `spec_id,qty,uom,origin,dest`) reports these as BLOCKING and writes nothing.
- **Shipper / Receiver ID: validate and report gaps, do not auto-populate**
  (Derek 2026-09-05). Coverage is solid only on FL, ASMB and Nellson — measured
  25% and 22% of lines respectively across 1 Aug – 11 Sep 2026. Surface the gap so
  it gets backfilled rather than writing a blank or a guess.

---

## 6. Read it back — always

```sql
SELECT tl.linesequencenumber, i.itemid, tl.quantity,
       tl.custcol_ccc_spec_id, tl.custcol_ccc_parent_id,
       tl.custcol_ccc_spec, tl.custcol_ccc_of_packs,
       tl.custcol_ccc_of_pallets, tl.custcolline_level_memo
FROM transactionline tl
INNER JOIN item i ON i.id = tl.item
WHERE tl.transaction = <internal id> AND tl.quantity > 0
ORDER BY tl.linesequencenumber;
```

- Filter `quantity > 0` — a TO generates one +order line plus offsetting
  −inventory lines, so sequence numbers come back 3, 6, 9, …
- **Confirm the line count matches your input.** A wrong count means a duplicate
  was appended.
- Do **not** add `tl.location` or `tl.transferlocation` to a joined query — it
  throws an unexpected SuiteScript error. Read those from `ns_getRecord`.
- Header check: `ns_getRecord transferOrder <id>` for `tranId, tranDate, memo,
  externalId, location, transferLocation, shipDate, custbody5, status`. Expect
  Pending Fulfillment.

**Duplicate check before creating** — `transferlocation` isn't queryable in that
join, so filter on source location:

```sql
SELECT t.id, t.tranid, t.trandate, t.memo FROM transaction t
WHERE t.type = 'TrnfrOrd'
  AND t.trandate >= TO_DATE('2026-08-01','YYYY-MM-DD')
  AND EXISTS (SELECT 1 FROM transactionline tl
              WHERE tl.transaction = t.id AND tl.location = <source id>)
ORDER BY t.trandate DESC;
```

**SuiteQL quirks:** no `FETCH FIRST` (use `ROWNUM <= N`); no CTEs; status is the
**raw code** (`B` Pending Fulfillment, `G` Received, `H` Closed) so
`t.status IN ('TrnfrOrd:B')` returns zero rows, and `BUILTIN.DF()` cannot be used
in a WHERE clause. Dedupe open-TO claims by tranid with `MAX(ABS(quantity))`,
never `SUM`.

---

## 7. Patching what can still be patched

- **Header-only patches are safe.** Dates (`shipDate`, `custbody5`) were corrected
  on eleven TOs on 2026-08-28 by sending header fields with **no line payload at
  all** — that is how you avoid duplicating lines. Re-verify lines and totals
  after.
- **Line 1 patches cleanly** with just
  `{line: 1, custcol_ccc_parent_id, custcol_ccc_spec_line_item_filter,
  custcol_ccc_spec}` — no amount, no item needed.
- **Line 2+ cannot be patched.** On TO2447 it was attempted five ways and the
  errors escalated: line key + custom columns → *Amount*; plus amount and rate →
  *Parent Name*; plus item and quantity → *Invalid transfer order*; plus units,
  both dates, spec id and memo at full fidelity → *Invalid transfer order*; all
  twelve lines in one array → failed at line 2, identically.
- **Failed updates are atomic.** Those five rejected calls left the record at
  exactly twelve lines, no duplicates, no field damage. The duplicate-line trap
  only bites when the `line` key is omitted — always include it.
- **A duplicate-line TO is fixed by closing the specific duplicate lines by
  number.** Closing the header kills the good lines too and permanently burns the
  externalId.
- The connector **cannot lower** qty on a line that is already fulfilled or has
  lots assigned.

---

## 8. After creation — qty, dates, sequence

- **Qty is what physically ships.** If the BOL differs from the order, revise the
  TO line to the loaded amount *before* fulfilling. Don't leave the original ask
  on the line once you know better.
- **Fulfill on the actual ship date, receive on the actual delivery date.**
  Backdate the transaction if entering it after the fact.
- **Post the TO before any Inventory Adjustment** touches the same material.
  Posting after causes owned inventory to double-count or scrub out.
- **Receipt gates the next team.** Receiving an RM TO is what lets Manufacturing
  build FG; receiving an FG TO is what lets Fulfillment ship. An unreceived TO is a
  production block, not a paperwork backlog.
- **Book on-hand is not free-to-promise.** A TO does not commit inventory until
  fulfillment, so `inventorybalance.quantityavailable` reads free while open TOs
  already claim it. Net the open-TO claims yourself before promising material.
- **Anjou only:** the R# and the assembler PO# must exist in NetSuite *before* the
  ANJ TO is created, and both belong in the subject line of every Anjou email.
  Anjou also gets a direct heads-up before any broker contacts them.

---

## 9. Failure modes

| Error | Cause | Fix |
|---|---|---|
| `Please enter value(s) for: Dropoff Date.` | `custbody5` missing | set `shipDate` **and** `custbody5` |
| `Invalid Field Value <id> … custcol_ccc_spec` | filter field not set | add `custcol_ccc_spec_line_item_filter` = the line's item id |
| HTTP 400 on `tranDate` | `M/D/YYYY` format | ISO `YYYY-MM-DD` |
| Duplicate line appears | update sent without a `line` key | close the duplicate lines by number; void only as a last resort |
| `Please enter a value for Amount` | patching line 2+ | unfixable via connector |
| `Please enter value(s) for: Parent Name` | patching line 2+, after adding amount | unfixable via connector |
| `Invalid transfer order` | patching line 2+, after adding item | unfixable via connector |
| `HTTP 429 CONCURRENCY_LIMIT_EXCEEDED` | parallel create calls | post TOs one at a time; query by `externalId` before any retry (the failed call created nothing on LT5179 UNIS-09) |
| Item or VIA is inactive / `[DO NOT USE]` (EPG-S, item 1263) | spec has no active parent | do not post; report to Derek, the line can't be patched later |

---

## Reporting back

When TOs are posted, report: TO number and internal id per truck, the externalId
they carry, line count, totals split by UOM (eaches and pounds never summed
together), and any field left blank with the reason. TO numbers are **not** issued
in truck order — join on `externalId`, never on sequence. A multi-stop truck reports
as one truck: base reference, route, and its legs in stop order
(`TO3435 MS-STOP1 + TO3437 MS-STOP2`).

Surface, rather than silently resolving: a spec whose VIA row has no pack data, a
naming gap on Shipper/Receiver ID, a co-man code that maps to two Spec IDs, and any
disagreement between the plan's PM and VIA's.

---

*Field ids, labels and location ids verified against live NetSuite 2026-09-11.
Connector behavior verified 2026-08-13 on TO2447 / TO2448 / TO2451 (LT2082
Nellson-Anjou run), and across TO2454–TO2461, TO2565–TO2575, TO2609–TO2611.*