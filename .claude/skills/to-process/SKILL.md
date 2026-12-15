---
name: "to-process"
description: "Owns David Protein's TO rules outside a PRE run: MRP deficit netting, warehouse inventory exports, VIA spec resolution, truck building and the packing objective, the linked truck-plan workbook, pickup/BOL, transit and receipt. Use for a deficit file or truck build that is not a PRE production run, or for any of those rules. For a PRE run use pre-run; BMC REUP lane is bmc-workflow."
---

# TO Process: end to end

Owner: Derek (derek@davidprotein.com). Rachael supplies MRP deficits. NetSuite is the system of record; Owlery does trucking and BOLs.

Purpose: raw materials and packaging sit in David warehouses; co-mans and assemblers need them for a production run ("LT"). This process turns the MRP deficit into trucks, posted NetSuite TOs, and a tracked shipment through receipt.

Routing: Assemblers to BMC to Summit repack (REUP) = `bmc-workflow`. Reconciling an ASMB shipment export to existing TOs = `asmb-outbound`. Posting/verifying TOs only = `to-netsuite-uploader`. A PRE production run (plan, board, TOs, go-live) = `pre-run`. Co-man receipt export reconciliation = `run-readiness`. This skill is the full cycle; enter at whatever phase the request implies, but flag any earlier gate that looks skipped. Costly mistakes come from working out of order: trucks before inventory is reconciled, TOs before quantities are final, tendering before the destination confirms it can receive.

## Operating principles (apply everywhere)

1. **Every step is a saved, numbered script** in `PRODUCTION_RUNS/{Run}/_BUILD/`. The version lives only in `version.py`. No hand extracts, no pasted values, no chat-only math. Hand extracts fabricate values (a hand-keyed spec existed in no master).
2. **One linked workbook per run** (`..._Truck_Plan_vN_LINKED.xlsx`). Every derived value is a live formula. Derek's own hardcoded rules (rulings) are named input cells, highlighted amber, so he can see where he set them and what they move.
3. **Never account for anything as shipped or received** until Derek says so or NetSuite shows `quantityshiprecv`. Open POs, vendor ETAs and declared inbound are risk columns, never coverage.
4. **State the basis of every number and date on first publish** (weight basis, UOM, source, DROP_BASIS). Lead with the operationally binding number.
5. **Checks must be able to fail.** Negative-test every check (mutate a donor row, confirm FAIL). Counts tie at tolerance 0; decimal weight ties at +/-1, as an explicit data column. A check whose result errors reads FAIL.
6. **Ship, then name the residual in one line.** No gold-plating. Use an explicit Bash `timeout` on long steps.
7. **Rulings are named inputs.** Dated, numbered, held on tab 02 / `rulings.json`; tag open items "STILL NEEDS DEREK" or "CONFIRM BEFORE TENDERING". Do not re-litigate a recorded ruling; apply it and show the figure both with and without it.

## Phase 0: Reference data (read live, never trust caches)

Source priority: **VIA > Item Master > WMS export (measurement tiebreak) > NetSuite book (corroboration).** Log every disagreement rather than silently preferring one.

- **VIA** = `CUSTOMRECORD_CCC_VENDOR_QUANTITY_PRICE` (rectype 1192, ~540 active rows). Read via SuiteQL through the NetSuite MCP connector (not browser automation). Cache: `_REFERENCE/via_snapshot.json`; refresh `_SCRIPTS/via_lookup.py --refresh-sql`; lines: `via_lookup.py --lines lines.csv` (cols `spec_id,qty,uom,origin,dest`). Field map: `_DOCS/VIA_RECORD_REFERENCE.md`.
- **Item Master**: `Linus Technology - Item Master (2026-08-06) PRIMARY.xlsx`, tab `Item Master - NetSuite Output` (case-insensitive match). Spec ID col 3, Assemblers ID 38, Nellson ID 39, First Logistics ID 43. Retired: `Important Spec details.xlsx` and the old Item Master Google Sheet. Never re-save it with openpyxl (wipes cached values; OneDrive blocks overwrite). Save dated new files and emit change lists asserting each current value.
- **Open POs**: NetSuite SuiteQL on PurchOrd (open = Pending Receipt, Partially Received, Pending Bill, Pending Approval; ETA = `transactionline.expectedreceiptdate`). Not the PO Tracker Google Sheet: the Drive connector returns its headers only. DSW is never a PO destination.

### VIA: resolve by SPEC, never by item or PM (highest-cost mistake)

One parent holds many specs on one NS item. PM4142 Collagen = item 2517 = six specs (PT5435 33.07 lb x 60/pallet; PT5436 33.00 x 40; PT5439 44.00 x 50 ...), each with its own pack math and warehouse names (FL calls PT5439 "160458"; it does not know "PT5439"). Resolving by item/PM shipped 78,795 lb of Omya (PT5439) tagged Halavet (PT5436) on TO2478/TO2488, caught only because Anjou's COA lots mismatched. Traps:

- `custrecord_ccc_spec_id` holds the **PM**. The real spec is `custrecord_ccc_vqp_spec` -> `CUSTOMLIST1428.name`.
- Filter on VIA `isinactive='F'`, not the list's. FC0947 has two active rows: tie-break lowest `custrecord_ccc_vqp_consumption_priority`.
- `GROUP BY` on this record throws; aggregate in Python. SuiteQL: `ROWNUM<=N` not `FETCH FIRST`; `BUILTIN.DF()` not usable in WHERE.
- Fields: `custrecord_ccc_vqp_packsize` (lb divisor), `custrecord_ccc_eaches_per_pack` (each divisor), `custrecord29` packs/pallet, `custrecord23` TI-HI, `custrecord65/83` net/gross lb per pallet, `custrecord70` HS code, `custrecord_ccc_vqp_price`. `custrecord28` Units Type is null on 175 rows: never use it for the divisor. Ignore VIA/master `Pallets/Truck` and `Lbs/Truck` (stale).
- Per-warehouse naming: `custrecord53` FL, `48` ASMB, `49` Nellson R# (ingredients) / P# (packaging), `51` MFF, `54` Envision, `75` UNIS, `52` DSW, `56` Summit, `66` ALG, `76` Tandem. Sparse: Summit has 4 rows; fall back to asmb/unis/mff/envision IDs and label the basis.
- **`custcol_ccc_spec` lookup shapes**: (1) clean; (2) tagged but inactive with an active untagged twin (FC0901 -> 985, PT5435 -> 1020, NC1634 -> 1919); (3) no tagged record (PT5474 -> 2135); (4) BLOCKER, surface the fork (NC1647 VIA 829 points at inactive item 1309; item 2803 White Chunks has NULL externalid and `externalid='PM4167'` returns the inactive twin); (5) two active VIAs on one item: break the tie by ever-purchased (`transactionline.custcol_ccc_spec_id` on PurchOrd). Always cross-check `custrecord_ccc_vqp_item` to the item and parent to `custcol_ccc_parent_id`.
- Spec comes from the **origin warehouse's own code**, never from a co-man R#/P#. A co-man part number identifies the item, not the supplier spec; it goes only in `custcolline_level_memo`. The Nellson ID column is not 1:1 (R1410226 maps to 4 specs): count hits before taking one. A new R#/PO# on a flavor line is the single-to-double concentrate conversion, not an ID error.
- When artifacts disagree on a spec, the plan wins; escalate to Derek and name the column read. A typed spec can be wrong (Hershey demand typed FC2072 where PM, supplier code and pack math say FC2087): two of three identifiers win; declare it as a `SPEC_RELABEL` with a matching check.
- Free-text spec on a `PK####` PM row means the PM column is the spec.

## Phase 1: Intake (T-30 to T-16)

1. **Rachael's TO Master** is password-protected (`linus09`, ECMA-376 agile; use the `cryptography` lib if msoffcrypto is missing). **Find the header by name** (scan ~12+ rows for `Spec ID`, `PM ID`, `Deficit`; the header can sit near row 133) and resolve columns by name, asserting found. Never read a fixed column: LT4618 v1 had Deficit in E, v2 in H (E is Buffer). A "-2" file can be a different production mix: diff by PM, not row. Lines = negative deficit, `need = abs(deficit)`; keep zero/positive rows to report what closed. Detect the packaging block structurally (blank Ingredient) and assert it is contiguous at the tail. Drop FG rows (`C12-*`, `V25202` wrappers/cartons) unless asked.
2. **Deficits are the quantity authority.** A co-man's own ask (e.g. Assemblers) is a second demand signal on its own reconciliation tab, joined as MAX, never summed. Report on-hand deltas to Rachael; do not re-net the deficit yourself.
3. Trial/addendum lines: pack = exact requested qty, as a flagged ADDENDUM block.
4. Rounding: **ceil to the nearest full pack** on need; never up to a pallet, never down. FLOOR packs on the availability side.

## Phase 2: Inventory truth and netting

**Which count wins:** WMS = what can be picked (FL, DSW, Summit, Anjou, ASMB). **UNIS is the exception: NetSuite (loc 152) is the count**; its aging export gives spec attribution and FEFO buckets (23 buckets must sum to Current Qty). Do not generalise the UNIS exception. NS `quantityavailable` is a ceiling; a Derek override (e.g. FL collagen) is a recorded decision with both figures shown. An empty export is a bad pull until proven otherwise. Prove absence on raw rows (`groupby` drops NaN keys). Run a mapping audit per warehouse. Confirm material on hand with the warehouse by email before locking a plan, using **VIA's naming field for that warehouse**, not the internal spec string.

**Weight basis:** FL RM = Available Qty (floor packs) x VIA pack_size, never the WMS weight/`tons` column (corrupt) and never On Hand; FL PK = eaches as-is; DSW = Uncommitted x pack_size (report On Hand beside it); Summit = col 38 `Available:Net Wgt LBS`; UNIS = qty x pack_size after unit conversion; ASMB = `Good` column only; Barchemy has no report (typed `BARCHEMY_COMMIT`). Say which lines a basis choice flips.

**Warehouse export traps:**
- **FL**: `Linus Technology - Inventory Report (##).csv`, UTF-16 tab-delimited, one row per LPN; header has 17 fields, data rows 18 (read from the left / `index_col=False`). `4712-12-31` = no expiry. Dedupe on `LOGISTICS_UNIT` where populated. Three quantity bases by schema (old `tons` x 2000; EA x pack when tons blank; newer `Available Qty`: eaches for PK, floor(packs) x pack_size for RM): detect the schema first. FL pallets are partial: `pallets x packs/pallet` is an upper bound; ask for the bag count. Exclude `supplier_spec` values matching `^v\d+$` (version strings double-count).
- **UNIS**: `InventoryAging<ts>.xlsx` tab `data`; description prefixed with spec. UOM: `CS` = one pack, **`PT` = one PALLET** (qty x packs/pallet), `EA` = undefined, BLOCKING. Read the UNIT column on every row; block the undefined unit, not the warehouse, and state the pounds the block hides. Where NS pounds and PT x net lb disagree on part-filled pallets, NS pounds win.
- **DSW**: header row 10, data offset from headers: take the first non-blank cell between consecutive header positions; 0-based Item=1, PLT ID=6, LOT=8, Exp=11, Count Unit=15, On Hand=17, Committed=20, Uncommitted=28. Drop TOTALS rows. Check HKML6590 reads Maltitol Syrup 90% Assay.
- **Summit**: data +1 col vs header; dates `MM.DD.YYYY` (`DATEVALUE(LEFT(SUBSTITUTE(TRIM(c),".","/"),10))`); blank expiry is normal; col 12 is renewal, not expiry; ignore XDOCK; exclude nonsense expiries and ask.
- **ASMB**: `Current Inventory Report YYYYMonDD.csv`; strip newlines; items can hide under numeric codes; not lot-tracked.
- **Envision**: `.xls` binary, needs LibreOffice; SKUs spec-prefixed. **Anjou**: yellow fill `FFFFEB9C` rows = TBC/held (read with openpyxl); the kg column is eaches on PACK rows.
- Multi-spec items: pull lot detail (`inventorynumber` joined to `inventorynumberlocation`; `inventorynumber` is the spec). A sum tying to item on-hand to 3 decimals proves the split is complete. One TO line per spec, each drawn against its own lot. Assembly items need `aggregateItemLocation`, not `InventoryItemLocations`. Never SUM `committedqtyperlocation` (repeats per lot).
- Holds/FEFO: expiry stored as text breaks FEFO; assert the sort key is populated and parsed. Skip/flag lots expiring on or before delivery. Record released lots in a `RELEASED` dict.
- Packaging pack data (confirmed 2026-08-10): cartons 500 ea/pack, 50 packs/pallet, 1,512.66 lb/pallet, 0.0605064 lb/ea; wrappers 8,400 ea/pack, 80 packs/pallet, 1,600 lb/pallet, 0.00238095 lb/ea. Gold wrappers (PK0169/70/0218/0223) per Derek 7/16: 300 per pack, 49 packs/pallet, 1,518.15 lb/pallet: confirm which applies. On packaging, VIA pack_size can be the pack's **weight**, not its count; carry `divisor`, `lb_per_pack`, `units` as separate fields and tag every row `lb` or `ea`. Split headlines by UOM. Ice cream mastercase: 750/pallet, double-stacks to 27 positions (exceeds reefer cap 26: open).

**Netting claims (standing since Tandem):**
- NS `quantityavailable` does not net open TOs. Net **supply** (on-hand per spec x origin), **never the deficit**. Hold claims in one pool across all deficit lines; show GROSS, COMMITTED, NET with a live check `net = gross - committed`. Test: where net still exceeds need, the allocation must not move.
- Read claims from **live TO lines**, not another run's plan file. **Join on `transactionline.item`, never on `custcol_ccc_spec`** (the tag found 4 claims where item found 30; 25 of 106 groups had NULL spec; two lines tagged FC2078 were really a wrapper item). Status codes `B` pending fulfillment, `G` received, `H` closed (`'TrnfrOrd:B'` returns nothing). A TO has one positive line carrying the DESTINATION and negative lines carrying the ORIGIN; take origin from the negatives, `MAX(ABS(qty))` per tranid, and net only the unfulfilled balance. Never join/filter `transactionline.transferlocation` or `tl.location` (throws the generic SuiteScript error); use `ns_getRecord`.
- A TO's SKU comes from the NS line item, not the Owlery export (which does not name items). Open TOs are not interchangeable across items (CD vs PBC).
- Sweep TOs created after posting never re-drive sizing; their credit is capped at the residual gap; ask before sweeping.
- Derek can switch netting off for a run (LT4618 v2): honor it as a named ruling.
- **Coverage = netted on-hand + `quantityshiprecv` + Derek's word.** Declared inbound counts only if verified in NS as Pending Receipt at the right location, at PO quantity, and is still risk unless Derek names it. Stock Derek names as at the warehouse counts only for the exact TOs he named, fenced by an assertion. Verify stock exists, not just the order (Owlery showed 25 loads; NS had 41).
- **Avoiding a warehouse is a TIERED POOL, not a sort order.** The allocator sorts consumption priority before warehouse, so reordering `version.WHS` fails. Split the pool and concatenate: a tier boundary is absolute. Then report the residue: "no other warehouse stocks this" vs "others ran out". Tiering outranks fill-by-resourcing.

## Phase 3: Allocation and truck building

- **Caps:** dry 44,000 lb / 30 floor positions / ~3,800 cu ft; reefer 43,500 lb / 26 / ~3,400 cu ft. Weight is gross (net + tare); tare 45 lb/pallet and `LOAD_FACTOR` 98% are two margins: choose one as a named cell, never stack unexamined. Dense ingredients (acid casein, collagen, maltitol, 1,700-2,200 lb/pallet) are weight-bound, so low cube is expected.
- **Temperature:** ambient and controlled never share, except DSW<->ONT and FL<->ASMB. Dry may ride a reefer; reefer never rides dry. Truly cold storage = CUSTOMLIST1310 values 5, 6, 14.
- **Geography:** FL, Summit, ONT are close (multi-stop OK). DSW is not close (DSW->ASMB is a measured 4-day lane). ANJ is always its own lane.
- **One PO rides one truck.** A SKU rides `ceil(volume/cap)` trucks. Enforce with live checks and re-check cap headroom after any data change (55 vs 55.15 lb/bag put six trucks 120 lb over). Re-measure the cost of a rule when data changes.
- **Packing objective (Derek 12/3, standing; the one home for this rule; replaces 'heaviest first, tightest fit' and 'pack SKUs contiguously')**, per shipping window (same ready date and deliver-by): (1) fewest trucks, n = max(ceil(gross/weight cap), ceil(pallets/position cap)), every truck but one filled to its weight or position cap; (2) then the fewest pallets on the one partial truck, so it can downsize: the partial takes the densest pallets (glycerin and polydextrose totes, about 2,900 to 3,000 lb per pallet), the full trucks the lighter ones; (3) lines may split across trucks at whole-pallet boundaries (more TO lines is the accepted cost); keep a line's pallets together only where it costs nothing; (4) a run's small adds ride a topped-off truck, never their own partial; (5) stock-limited lines load only what is on hand and state the ideal repack for when the rest is sourced (12/3: NC1667 at Summit 17 + 17 pallets now, 20 + 14 once the missing 33,375 lb arrives); (6) tag each partial, and once Derek gives smaller-truck caps, label which truck size it fits. Method: explode lines into pallet units; start at the lower bound n; move the densest units into the partial one at a time until the rest fits n-1 trucks by a balanced fill (each unit, heaviest first, onto the feasible truck with the lowest max(lb/weight cap, pallets/position cap)); merge back to one line per spec per run per truck; check plan totals per spec and run still match. A truck may carry several runs' lines and posts one TO per run. Mutate inside the checked range when negative-testing.
- **Fill trucks by re-sourcing** within the allowed tiers; Anjou->ONT outranks FL but is the longest haul: surface thin Anjou trucks.
- A part-empty truck is usually structural: compute the deadline-feasible floor on weight and pallets and explain each light truck by name. Truck count is subordinate to caps, temperature and PO atomicity; contiguity is not a constraint (see the packing objective).
- **Size freight on physical pallets** (floor positions vs pick-face pallets are different numbers; carry both, named). Lower bound `max(ceil(gross/WT_CAP), ceil(positions/POS_CAP))`.
- Mixing held with live freight is allowed if the truck can tender without the held portion.
- `truck_optimizer.py` v4.1 is a cross-check only (known bugs: reads cm/m pallet dims as inches, no UNIS/Summit-origin/Tandem config, needs the retired spec file); the per-run `_BUILD` solvers produce the plan.
- Solver and sheet must agree: generate sheet helper formulas from the same constants as the solver (DSW maltitol override: 26 totes solver vs 10 sheet).
- PO cancel test: `cancel = scheduled POs - POs consumed by the final plan`; show "Loads consuming this PO".
- Lane transit: DSW->ASMB 4 days, UNIS->ASMB 1, FL/Summit->ASMB same day. Encode `TRANSIT_DAYS` + `DROP_BASIS`; borrow the nearest-geography lane for a placeholder; never inherit padded dates. ASMB needs 48-72h notice and is closed weekends.

## Phase 4: The linked workbook and QA gates

Build chain: `version.py` -> `1_solve` -> `2_wb` -> `3_lines` -> `4_qa` -> LibreOffice recalc, in a re-runnable numbered `_BUILD/` (stages anchor to the prior stage's end row; params via `params.json`). Layout: tabs `01`..`NN` in reading order with a live START HERE index; rulings tab 02 (amber named inputs, rule tagged per row); Demand Join; a CROSS-CHECK master cell; posted-TO tab. Benchmark: ~20 tabs, ~40 checks, every check negative-tested.

- Read **both** recalc `total_errors` and the CROSS-CHECK cell; neither implies the other, and neither means Excel is clean. LibreOffice tolerates range broadcast inside `CEILING`/`IF`/`MATCH` that Excel returns `#VALUE!` for. Use SUMIF/SUMIFS, not XLOOKUP. No COUNTIF-own-column, TEXTJOIN-in-IF, MIN(IF); `_xlfn.MINIFS` works. SUMIFS keyed on non-unique truck+line+spec doubles split rows. Rewrite all references before renaming a sheet.
- Never publish `SUM(deficit) - SUM(covered)` as a shortfall. Never scrape with fixed rows: scan to max_row, classify by content, assert against the workbook's own total.
- openpyxl traps: `ws.cell(r,c,None)` is a no-op; never pipe a file-writing script into `head`; assert patch anchors are unique and read back.
- Relink, don't re-solve a delivered plan whose TOs are posted; prove with a cell-by-cell diff and propagation tests.
- Guard scripts (`_SCRIPTS/`): `24_specguard.py` (G1-G7; G6 upload-tab spec == plan spec), `25_nsuptab_v2.py` (linked upload tab), `26_regression_harness.py`, `27_specresolve.py`, `28_mapping_audit.py`, `29_netsuite_verify.py` (12 checks C1-C12; C3 ever-purchased is strongest). `normalize_inputs.py`, `nsuptab.py`, `16_nsupload.py` are retired.
- **Verify the warehouse leg backwards:** start from the warehouse's own item string, resolve to spec via VIA's per-warehouse ID, compare to plan; COUNTIF hits before taking one.
- Put the NS TO # in every downstream packet (ASMB pickup, BMC/Summit trackers, FEFO lists) right after the truck number, with a zero-blank tie-out. The FEFO list is a pick list, not a sort side effect.
- Deliver workbooks to co-mans as a **Drive link, not an attachment**; Derek attaches files himself in email drafts.

## Phase 5: Rulings round and go

Present a short list of open rulings (what, impact in lb/trucks, default if unanswered). Do not create TOs until Derek gives an explicit go. Run guard scripts with zero FAIL, duplicate-check externalIds, and for Anjou confirm the R# and PO# exist first.

## Phase 6: Create NetSuite TOs (connector only)

`ns_createRecord`, recordType `transferOrder`. The deliverable is posted TOs, not a CSV. **Post sequentially, one per call, externalId on every TO. Never blind-retry**: a 429/proxy error is UNKNOWN; query `externalid LIKE '<run prefix>%'` and retry only what is absent. The connector cannot delete lines or records; a bad TO is closed/voided by hand in the UI, and closing a whole header burns the externalId for good (use a `-R1` suffix on the replacement).

**Header:** `customForm` 628, `subsidiary` 4, `employee` 54996 (Samantha White, Derek 11/23); `location` = FROM, `transferLocation` = TO; `tranDate`, `shipDate` (pickup) and `custbody5` (dropoff) mandatory, all ISO `YYYY-MM-DD` (else HTTP 400); line-level expected dates do not satisfy custbody5. `externalId` = `TL-LT-{Prod#}-{WH}-{Seq}` (Tandem: `TL-TANDEM-{ORIGIN}-{SEQ}`; REUP lanes `REUP-{Run}-{From}-{To}-###`); the same ID appears in NS, Owlery and every email subject. `memo` = the run's LT number, then the co-man PO numbers (the dashboard matches TOs to runs by memo; Derek 12/9). Multi-stop externalId and memo: /to-netsuite-uploader §2a. `custbodyto_related_transaction` = the production run number (`LT{Prod#}`) on every TO in the run. Tandem (loc 57) needs `shipOverride` + the Pittsburgh address.

**Location IDs:** the one list is /to-netsuite-uploader §3.

**Every line, set at create (line 2+ cannot be patched afterward; line 1 can, and always include `line` or a duplicate is appended):**
- `item {id}`: the item on the spec's active VIA record (`custrecord_ccc_vqp_item`), confirmed as the active "(Parent)" item (variants are `[DO NOT USE]`). A PM `externalid` lookup is a cross-check only, never the source (Derek 12/1). Omit `units`; packaging in eaches (`unitstype` 6), RM in pounds (`unitstype` 2).
- `custcol_ccc_parent_id` (PM string from VIA, **does not auto-source**; the plan's PM column has been wrong), `custcol_ccc_spec_id` (spec string), `custcol_ccc_spec` ({id} of the VIA record, with `custcol_ccc_spec_line_item_filter` = the line's item id in the same payload), `custcolline_level_memo` (`<co-man part#> | PO <n>`; add ` | LT####` on a TO that carries more than one run; no co-man part # gives `<spec> | LT####`).
- `custcol_ccc_of_packs` = ceil(qty / divisor), divisor by the line's UOM (eaches -> `custrecord_ccc_eaches_per_pack`, lb -> `custrecord_ccc_vqp_packsize`); `custcol_ccc_of_pallets` = ceil(packs / `custrecord29`). Leave blank rather than guess; BLOCKING means write nothing. Advisory flags: `TI x HI != Packs/Pallet` (36 rows), `PALLET_WEIGHT_UNRECONCILED` (weight math only).
- `custcol_ccc_shipper_id` / `custcol_ccc_receiver_id`: validate against VIA and report gaps; do not auto-write (coverage solid only on FL, ASMB, Nellson).
- Put the volatile spec on line 1.

**Cannot do:** delete lines; edit line 2+ (fails with `Please enter a value for Amount` / `Invalid transfer order`); lower qty once fulfilled or lot-assigned (increases work); close line 2+ duplicates via `isClosed` (the newer test beats the 2026-08 note: use the NetSuite UI). Appending a line to a multi-line TO duplicates existing lines: avoid, or use the UI. Date fixes: **header-only patch** (`shipDate` + `custbody5`), never resend lines.

**Verify by readback** for the whole set (`linesequencenumber, item, quantity, custcol_ccc_spec_id, memo` vs plan) and run `29_netsuite_verify.py`. Record posted TO numbers on the workbook's TO tab.

## Phase 7: Notices, appointments, pickup, BOL (T-14)

- **Co-man notice** (Derek's format, brief and graphic): subject `<RUN> - <Facility> inbound notice`; "Hi team," + one scope sentence; a table per day (Day / TO / item / qty / pallets / appointment) with a bold totals row and a header like `Wednesday 9/16 - 9 loads, about 338,385 lb, 177 pallets`; then prose call-outs (partial loads, short-notice exceptions as a request, hold/release ask, "times are requests, not bookings"); close "Thanks for keeping us running." Prose, no bullets, in emails. Read two of Derek's recent sends to that partner first. Gmail drafts have failed to persist (create then update): create once and verify, else deliver copy-paste HTML.
- Delivery-appointment subject: `Delivery Appointment Request - (REUP-{run}-{from}-{to}-###)`.
- **Anjou:** heads-up before any broker contact; **R# and PO# in every subject line**; both must exist in NS before the TO.
- ASMB tenders: mccooklog@ / yortega@assemblers.com. BMC pre-notify before tender. Owlery tenders: davidprotein@owlery.ai; BOLs: tender@owlery.ai.
- Book trucks; Owlery auto-generates BOL/packing list. **Gate: validate the BOL vs the TO** (`packing_list_validator.py --ordered ... --packing-list ... --warehouse ... --external-id ... [--tare-allow]`; SHORT/OVER/MATCH/MISSING/EXTRA, gross vs net with a tare allowance for lb, eaches direct for packaging; add BOL pallet/case count vs the TO's `# of Pallets`). Match the warehouse item code through VIA's naming field. COA lots must match the TO spec. Scanned BOLs need OCR first.
- BOL vs TO disagree: revise the NS qty to the actual loaded amount (qty = what physically shipped; increases only once fulfilled) and book extra trucks for shortfalls.
- At pickup: signed BOL; **fulfill the TO on the actual ship date** (backdate if late). Send packing list + COA to the destination at shipment.
- Cross-border (ANJ): HS code, unit price, supplier spec/UOM come from VIA; Derek still requests commercial invoices on demand (`commercial-invoice` skill / `_SCRIPTS/commercial_invoice_ci1.py`); run the HS coverage check first.

## Phase 8: In transit

`owlery_status.py --prod {N}` (`--overdue`, `--alerts`, `--save`). Load status comes from Owlery (API pull and the 6am PO/TO Shipment Report), not Convoy. Convoy (Owlery Slack bot) is used only for freight cost, which the Owlery load CSV does not carry; its packaging weights are unreliable: never feed them into a BOL or CI. Chase delays with Owlery; send delivery alerts as trucks approach. Re-measure lane transit from shipDate/custbody5.

## Phase 9: Receipt and close-out

**Receive the TO on the actual delivery date**: it gates Manufacturing (RM) and Fulfillment (FG). Post the TO before any inventory adjustment on the same material. Judge receipt by `quantityshiprecv`; expect short-picks. A lighter inbound audit (packs x weight-per-unit rolled to totals) answers "how much came in" without the BOL validator. Run `run-readiness` for co-man receipt reconciliation. Close duplicates, not whole TOs. Update the workbook's TO tab, then report to George/Chuck in Derek's status format.

## Contacts (verify before first use on a lane)

Internal: manufacturing@, procurement@, Fulfillment@davidprotein.com; Rachael (MRP); Jake (vanilla/unflavored crisp). ASMB: Psowizral@, pedrog@, kareng@assemblers.com. FL (RealCold Ormond Beach): operations.ormond@realcold.com; FL Alsip: firstlogisticsllc.com addresses. ONT: ontwarehouse@, Norma.Gutierrez@nellsonllc.com. ANJ: pomanagement@, francois.portelance@nellsonllc.com. DSW: Green.Orders@, appts@dswdist.com. UNIS: Javier Gonzalez Montane (SOP), davidprotein.joliet@unisco.com. Summit: janice@summitcold.com. MFF: Amayaj@, ReneJ@mountfranklinfoods.com. Envision: no confirmed list, ask Derek.

## Common requests

- Deficit file / inventory count -> Phases 1-4, ending in a linked truck plan with checks.
- "Create the TOs for [run]" -> Phase 5 gate, then Phase 6 from a confirmed plan.
- "What does [warehouse] call [spec]?" -> VIA per-warehouse naming field.
- BOL vs order -> Phase 7 gate. Truck status -> Phase 8. "Received, close it out" -> Phase 9.

## Known open items (check before relying)

PK0244 lost its Spec ID; NC1676 missing from Item Master; HS codes for PT5463/FC0927; TO2478/TO2488 still need patching to PT5439; optimizer bugs unfixed; crisp pallet weight (1,078 vs 1,160 lb).