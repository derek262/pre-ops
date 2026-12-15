# BMC (Bolke Miller) Transfer Order & Repack Process — SOP

**Last updated: July 7, 2026.** This is Derek's canonical, officially-issued SOP for the
BMC lane. Treat it as the source of truth over anything else in this skill if the two
ever conflict — flag the conflict rather than silently picking one.

## 1. Purpose & Overview

Governs the REUP/repack cycle: bars move from Assemblers (ASMB, source) to Bolke Miller
(BMC, Waukegan, IL) for repacking into variety-pack cartons, then outbound to Summit
Cold (default destination). This is a **3-stop chain with BMC as the midpoint**, and is
distinct from the standard monthly transfer order cycle. Covers volume planning,
delivery appointment scheduling with BMC, inbound receiving requirements, NetSuite TO
creation, and outbound deliverable packet structure.

## 2. Process Flow at a Glance

1. Plan volume and truckloads using confirmed pack/truck math (Section 5).
2. Send a pre-notification email to BMC (Nicholas & Jill) with POs and requested dates
   — **before tendering any freight** (Section 6).
3. Wait for BMC's confirmation that POs are entered into their system.
4. Tender freight to the carrier. The carrier then books the actual appointment slot
   directly with BMC Shipping Dept (Section 7).
5. Prepare inbound loads to meet BMC's receiving requirements (Section 8).
6. Create NetSuite transfer orders using the correct item codes and naming convention
   (Section 9).
7. Once BMC's repack output builds sufficient buffer, plan and execute the outbound
   BMC → Summit leg (Section 10).
8. Deliver stakeholder packets and NS upload files (Section 11).

## 3. Roles & Contacts

| Contact | Email | Role |
|---|---|---|
| Nicholas L'Heureux | Nicolas.LHeureux@bolkemiller.com | BMC office team — pre-notification / PO entry |
| Jill Shatley | JShatley@bolkemiller.com | BMC office team — pre-notification / PO entry |
| BMC Shipping Dept | bmcshippingdept@bolkemiller.com | Carrier-facing appointment booking (post-tender) |
| BMC vendor contact (NS) | nnava@bolkemiller.com | NetSuite vendor record contact (vendor ID 1525) |
| Johnny Ashman | (internal — confirm) | Coordinates delivery appointments & outbound pickup scheduling; org/role TBD |

## 4. Facility Information

| | BMC-1 | BMC-3 (NetSuite location, internal ID 45) |
|---|---|---|
| Address | 1585 Lakeside Drive, Waukegan, IL 60085 | 1350 Bridge Drive, Waukegan, IL 60085 |
| Office hours | Mon–Fri, 6:00 AM–2:30 PM | Mon–Fri, 6:00 AM–5:00 PM |

Appointments are scheduled by email only, 6:00 AM–2:30 PM Monday–Friday. Closed weekends.

## 5. Volume Planning — Pack & Truck Math

Confirmed with Jake McCurry (source of truth):

**Inbound (ASMB → BMC):** 132 bars/tray × 6 trays/layer × 7 layers = 5,544 bars/pallet;
30 pallets/dry van = **166,320 bars per full inbound truck**.

**Outbound (BMC → Summit):** 420 cartons/pallet × 44 pallets/dry van = **18,480 cartons
per full outbound truck**.

**Throughput constraint:** BMC can only finish-repack ~**60–62 pallets/day** (roughly
half a truckload/day). Standard plan: Week 1 = repack-only, building a buffer (target
~300 pallets); Week 2+ = repack + ship-out in parallel, capped at ~4 outbound
trucks/day.

**Load-building rules:**
- Single SKU per truck is preferred for full trucks.
- **Superseded by Derek 2026-07-15:** this section originally read "a partial truck is
  only acceptable on the last load of a SKU — never mix SKUs on a partial." Confirmed
  standing practice is the opposite — mixing two SKUs' leftover partials onto one
  shared truck (as long as combined pallets stay under the 30-pallet cap) is standard,
  not an exception. Follow SKILL.md Part 1 on this point, not the line above.
- Pickup time = drop-off time minus 4 hours.

## 6. Delivery Appointment Pre-Notification (Before Tendering Freight)

BMC's system requires POs to exist before an appointment can be scheduled against them.
If freight is tendered before POs are entered, BMC's delivery team has nothing to
schedule against — causing delays and back-and-forth. Sequence:

1. Compile all POs planned for delivery: PO numbers, requested delivery dates/times,
   inventory detail (SKU, quantities, pallets), and delivery notes.
2. Email the request to Nicholas L'Heureux and Jill Shatley — **before tendering any
   freight** — so their office team can enter the POs into BMC's internal system.
3. Wait for their confirmation that POs were received, entered, and that BMC can
   receive the requested deliveries (or any required adjustments). **Do not tender
   freight before this confirmation.**
4. Only once confirmed, tender freight to the carrier.

## 7. Carrier Appointment Booking (After Tender)

Per BMC's LOG-001 Receiving Guidelines, once freight is tendered, the **carrier** — not
David Protein — books the actual appointment slot:

1. Carrier emails BMC Shipping Dept (bmcshippingdept@bolkemiller.com) with customer
   name, PO number, and requested delivery date/time.
2. BMC Logistics responds confirming a date/time close to the request, subject to
   availability.
3. BMC will not book an appointment more than 1 week out from the requested delivery
   date — carrier instructions must go out with enough lead time to book inside that
   window.
4. The carrier is responsible for proactively emailing BMC Shipping Dept about any
   delay, cancellation, reschedule, or other issue that would make them late to the
   booked appointment.

## 8. Inbound Receiving Requirements

Every inbound load must meet these requirements or risks delay/rejection at BMC's dock:

- Pallet placard on each pallet: item number, quantity, lot code, and expiration date.
- Packing list accompanying all inbound deliveries (item number, quantity, lot code,
  exp. date); driver must have a copy with every BOL.
- Case labeling: every case on the pallet must show part number, quantity per box,
  description of contents, and lot code.
- Mixed pallets (more than one lot code) require a "Mixed Pallet" label. No more than
  two lot codes allowed on a mixed pallet.

## 9. NetSuite Transfer Order Creation

**Item codes (critical — common source of upload errors):**
- `BULK-132-CD` / `BULK-132-PBC` are pallet/tray descriptors only — never use in NS
  uploads.
- Inbound ASMB→BMC: `DP-GD-CD-EA` (internal ID 1729) and `DP-GD-PBC-EA`, unit = each.
  recordType = `lotnumberedassemblyitem` — NOT `inventoryitem` (that 400s).
- Outbound BMC→Summit: `DP-GD-CDxPBCVP12` (12-count mixed CD+PBC carton), unit = each
  at carton level.

**Naming convention:**
- Inbound: `REUP-LT{prod}-ASMB-BMC-N`
- Outbound: `REUP-LT{prod}-BMC-SUMMIT-N`
- If no numeric production number exists yet, substitute a descriptive tag, e.g.
  `REUP-JULYREPACK1-ASMB-BMC-NNN`.

See `references/netsuite_details.md` for the full connector field structure and known
connector gotchas (Spec ID at creation, no delete-line, ISO date format).

## 10. Outbound BMC → Summit Leg

Once BMC's repack buffer is built (Section 5), plan outbound truckloads using the
outbound pack/truck math and the ~4-trucks/day cap. Johnny Ashman coordinates outbound
pickup scheduling (role/org to confirm).

## 11. Deliverable Packet Structure

- One packet per stakeholder, not a combined workbook: `_ASMB_Packet.xlsx`,
  `_BMC_Packet.xlsx`, `_Summit_Packet.xlsx`.
- BMC's packet includes both legs (inbound + outbound) since it's the chain's midpoint.
- Separately produce a single-sheet (no tabs) NS bulk-upload file plus a matching CSV,
  both upload-ready with no column edits needed.

## Appendix A — Best-Practice Appointment Request Email

This structure was confirmed as BMC's best-received delivery appointment request
(paired with a backup Excel of POs/quantities — do not paste PO-level detail into the
email body):

1. Context: production start date at ASMB, and the week inbound deliveries into BMC
   begin.
2. Direct ask for additional delivery appointments, referencing the attached Excel.
3. Per-date truckload breakdown as a simple bulleted list (e.g., "5/26: 4 truckloads").
4. State appointment time preference (e.g., afternoon preferred).
5. Flag outbound pickup coordination separately if a different contact/workflow
   applies.
6. Restate BMC's own repack throughput estimate and the resulting phased outbound plan.
7. Close by proactively inviting BMC to flag dock, labor, staging, or capacity
   constraints early to avoid congestion.

## Appendix B — Current Run Status (Living — Verify in NetSuite)

July Repack 1 (run date 2026-07-06): inbound ASMB→BMC leg complete. 11 TOs created
(TO743–TO753), moving 1,751,055 CD bars — 10 full trucks + 1 partial (87,855 ea).
Outbound BMC→Summit leg for this run has not yet been built.

**This section is a point-in-time snapshot as of the SOP's last-updated date above —
it will go stale. Before acting on it, re-verify current TO/run status directly in
NetSuite rather than trusting this appen