---
name: "bmc-workflow"
description: "Runs David Protein's full BMC repack SOP end to end — the REUP/REPACK workflow that moves BULK-132 CD/PBC bars from Assemblers (ASMB) to Bolke Miller (BMC) for repacking into variety-pack cartons, then on to Summit Cold. Use whenever the user mentions BMC, Bolke Miller, BULK-132, a REUP/repack cycle, or asks to build trucks, plan volume, draft BMC pre-notification or appointment emails, create NetSuite Transfer Orders, or draft BMC/Assemblers follow-ups for an ASMB→BMC or BMC→Summit run. Don't use for other TO lanes (FL, DSW, Anjou, Envision)."
---

# BMC Repack Workflow

## Overview

BMC (Bolke Miller, Waukegan IL) is a co-man that repacks David Protein bars into
variety-pack cartons. This is a **3-stop chain with BMC as the midpoint** — Assemblers
(source) → BMC (repack) → Summit Cold (default outbound destination) — and it is
distinct from the standard monthly TO cycle: it has its own appointment-booking
sequence, receiving requirements, and contacts, all of which are laid out in
`references/sop.md` (the full, officially-issued SOP, last updated 2026-07-07). **Read
that file before running a BMC cycle** — this SKILL.md gives the condensed, actionable
version of each step, but the reference has the full contact list, facility hours, and
the appendix email template.

These cycles are usually named `REUP-LT{prod}-{From}-{To}-N` when tied to a numbered
production run, or `REUP-{DescriptiveTag}-{From}-{To}-N` when there's no production
number yet (e.g. `JULYREPACK1`) — confirm the run name with the user before it goes
into external IDs.

**Work through the steps below in order — don't skip ahead, and don't jump to
NetSuite.** NetSuite Transfer Order creation is deliberately the *last* step in this
process, not an early one: everything else (volume math, pre-notification, appointment
booking, receiving prep, outbound planning) needs to happen and be confirmed first, so
that the TOs get created once with real, confirmed dates rather than placeholders that
need revisiting. The two most common sources of rework on this cycle are (a) getting
the truck math wrong before creating TOs, since NetSuite TOs can't be deleted via the
connector, and (b) tendering freight — or creating TOs — before BMC has actually
confirmed delivery timing, which forces a redo once real dates land.

## Part 0 — Contacts & facilities (quick reference)

| Contact | Email | Role |
|---|---|---|
| Nicholas L'Heureux | Nicolas.LHeureux@bolkemiller.com | Pre-notification / PO entry |
| Jill Shatley | JShatley@bolkemiller.com | Pre-notification / PO entry |
| BMC Shipping Dept | bmcshippingdept@bolkemiller.com | Carrier-facing appointment booking (after tender) |
| BMC vendor contact (NS) | nnava@bolkemiller.com | NetSuite vendor record (vendor ID 1525) |
| Johnny Ashman | (internal — confirm role) | Outbound pickup coordination |

BMC-3 is the NetSuite transactional location (internal ID **45**), 1350 Bridge Drive,
Waukegan IL, office hours Mon–Fri 6am–5pm. BMC-1 (1585 Lakeside Drive) has separate,
shorter office hours (6am–2:30pm) — appointments are scheduled by email only within
those hours, closed weekends. Full detail in `references/sop.md` Sections 3–4.

## Part 1 — Volume & truck-load math

**Item identity — this trips people up, get it right first:**
`BULK-132-CD` / `BULK-132-PBC` are pallet/tray *config descriptors*, not NetSuite item
codes. The actual NetSuite items are:

| Leg | Item | NS item id | Record type | UOM |
|---|---|---|---|---|
| Inbound (CD) | `DP-GD-CD-EA` | 1729 | `lotnumberedassemblyitem` | each |
| Inbound (PBC) | `DP-GD-PBC-EA` | (look up — same pattern) | `lotnumberedassemblyitem` | each |
| Outbound (mixed CD+PBC 12-ct) | `DP-GD-CDxPBCVP12` | (look up) | — | each, carton level |

`lotnumberedassemblyitem` matters because using `inventoryitem` as the recordType on
these SuiteQL/connector calls returns HTTP 400 — confirm the record type before you query.

**Pack/pallet/truck constants (confirmed with BMC, don't re-derive):**

- Inbound bars: 132 bars/tray × 6 trays/layer × 7 layers = **5,544 bars/pallet**; 30
  pallets/dry van = **166,320 ea per full inbound truck**.
- Outbound cartons: **420 cartons/pallet**; 44 pallets/dry van = **18,480 ea (cartons)
  per full outbound truck**.
- **BMC's repack throughput cap is ~60–62 pallets/day** of finished output (roughly
  half a truckload/day) — this is an *outbound* production constraint, not an inbound
  receiving limit. Don't apply it to how fast BMC can receive inbound trucks; only to
  how fast repacked product can ship out. Standard plan: **Week 1 = repack-only**,
  building a buffer (target ~300 pallets); **Week 2+ = repack + ship-out in parallel**,
  capped at ~4 outbound trucks/day.

**Building the truck list from a bar count:**

1. Divide the total ea count by 166,320 (inbound) or 18,480 (outbound) to get full
   trucks; the remainder is a partial.
2. Keep **one SKU per truck for full trucks. Mixing SKUs on a partial/final truck is
   standard practice and confirmed by Derek** — when two SKUs each leave a small
   leftover partial, combine both onto one shared truck rather than running two
   separate near-empty trucks, as long as the combined pallet count stays under 30.
   (Note: the written SOP text says partials should never mix SKUs — this has been
   superseded by confirmed standing practice; mixed-SKU partials are the norm here,
   not an exception to flag.)
3. Never round up to a full pallet/truck to cover a deficit, and never round down and
   drop material — ship the exact ceiling of what's needed (see the general lbs→packs
   rounding rule if this cycle ever moves to a weight-based item).
4. Standard timing: pickup time = drop-off time minus 4 hours. Sanity-check any
   pickup/drop-off windows against the actual truck count you land on — windows built
   for a different truck count (e.g. after an inventory correction) need to be
   reconfirmed with BMC and Assemblers, not silently reused.

**Before finalizing truck counts**, double check the input inventory figures against
their actual source (WMS pull, not a screenshot glanced at quickly) — a wrong bar count
propagates into every downstream TO and email, and re-doing a whole batch of NetSuite
TOs because the input number was wrong is expensive (NetSuite TOs can't be deleted via
the connector — see Part 6).

## Part 2 — Pre-notification to BMC (before tendering any freight)

**Do this before booking a carrier.** BMC's system requires POs to exist before an
appointment can be scheduled against them — tendering freight first leaves the carrier
with nothing to schedule against, causing delays. Sequence:

1. Compile all POs planned for delivery: PO numbers, requested delivery dates/times,
   inventory detail (SKU, quantities, pallets), and delivery notes.
2. Email Nicholas L'Heureux and Jill Shatley (Part 0 contacts) with this detail —
   before any freight is tendered — so BMC's office team can enter the POs into their
   internal system. See `references/sop.md` Appendix A for the best-received email
   structure (paired with a backup Excel — don't paste PO-level detail into the email
   body itself).
3. Wait for BMC's confirmation that the POs were received, entered, and that they can
   receive the requested deliveries. **Do not tender freight before this
   confirmation** — this is the step most likely to get skipped under time pressure,
   and skipping it is what causes the delays it exists to prevent.
4. Only once confirmed, tender freight to the carrier.

## Part 3 — Carrier appointment booking and confirming delivery timing

Once freight is tendered, the **carrier** — not Derek — books the actual appointment
slot with BMC, per BMC's LOG-001 receiving guidelines:

1. The carrier emails BMC Shipping Dept (bmcshippingdept@bolkemiller.com) with
   customer name, PO number, and requested delivery date/time.
2. BMC Logistics confirms a date/time close to the request, subject to availability.
3. BMC won't book more than 1 week out from the requested delivery date — make sure
   carrier instructions go out with enough lead time to land inside that window.
4. The carrier (not Derek) is responsible for proactively flagging any delay,
   cancellation, or reschedule to BMC Shipping Dept.

**Geneva drop-trailer lane (from 11/24/2026):** Geneva books BMC appointments weekly by load count instead of per-load carrier booking. Use skill `repack-loop` and Freight project `claude/geneva-drop-trailer-program.md` for that lane; Part 2 pre-notification still applies.

**Get confirmed delivery timing before Part 6.** Do not create TOs on requested times; wait for BMC's confirmed times.

## Part 4 — Inbound receiving requirements

Every inbound load must meet these or risk delay/rejection at BMC:
- Pallet placard on each pallet: item number, quantity, lot code, expiration date.
- Packing list with every delivery (item, qty, lot, exp.); driver carries a copy with every BOL.
- Every case labeled: part number, qty per box, description, lot code.
- Mixed pallets (more than one lot) need a "Mixed Pallet" label; max two lots per pallet.

## Part 5 — Outbound BMC → Summit leg

Once the repack buffer is built (Part 1), plan outbound trucks with the outbound math (420 cartons/pallet, 44 pallets/van) and the ~4 trucks/day cap. Johnny Ashman coordinates outbound pickups (role to confirm). Book Summit delivery by 3 PM the day before (skill `summit`).

## Part 6 — NetSuite TO creation (last)

Read `references/netsuite_details.md` first. Key points:
- **Units:** Derek's standing rule governs and supersedes the Part 1 item table: inbound TOs are created as the BULK-132 SKUs with quantity in trays (bars / 132), 42 trays/pallet, pallets from the truckload schedule. Verify the BULK-132 item internal IDs in NetSuite before posting; flag in one line if NS only has the DP-GD items.
- Header: customForm 628, subsidiary 4, location = FROM (ASMB 1 / BMC 45), transferLocation = TO (BMC 45 / Summit 24), employee 971, tranDate ISO YYYY-MM-DD, memo = exact appointment times, externalId per naming below.
- Set `custcol_ccc_spec_id` on every line in the create call; lines can't be fixed after (no delete-line; line 2+ edits fail).
- Naming: `REUP-LT{prod}-ASMB-BMC-N`, `REUP-LT{prod}-BMC-SUMMIT-N`; descriptive tag if no production number.
- No delete via connector: bad batch → Derek voids in UI, rebuild with a new external ID prefix.
- Created status Pending Fulfillment; Derek fulfills.

## Part 7 — Follow-up bundle

- One packet per stakeholder: `_ASMB_Packet.xlsx`, `_BMC_Packet.xlsx` (both legs), `_Summit_Packet.xlsx`; fully linked formulas.
- One single-sheet NS bulk-upload file plus matching CSV, upload-ready.
- Draft BMC and ASMB follow-up emails (flowing prose, TO/PO/truck IDs, dates) and the inbound tracker. Drafts only; Derek sends.