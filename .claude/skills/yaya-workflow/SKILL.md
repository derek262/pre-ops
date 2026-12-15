---
name: "yaya-workflow"
description: "Runs David Protein's YaYA Foods inbound logistics SOP for Tetra RTD inbounds: site routing, appointments, PO#, shared tracker, importer-of-record paperwork, BOL/COA, 2-week landing check. Use on /yaya or YaYA inbounds."
---

# YaYA Foods Inbound Workflow

Source: "YaYA Foods: Inbound Logistics SOP", David Protein RTD (Tetra), Oct 21, 2026. This is a defined SOP lane: act on it without clarifying questions and flag assumptions in one line.

## Reference data

Delivery is by appointment only at every site. Receiving hours Mon-Fri 8:00 AM to 5:00 PM (local, Toronto). No weekend or after-hours appointments.

| Site | Receives | Address | Appointment email |
|---|---|---|---|
| Horner Avenue (main) | Most ingredients: allergens and raw materials EXCEPT flammables and frozen | 322 Horner Avenue, Unit 1, Toronto, ON M8W 1Z3 | hrn.receiving@yayafoods.com |
| Kipling | Sleeves; frozen or refrigerated material; flammables (oil, flavors) | 450 Kipling Ave, Toronto, ON M8Z 5E1 | Receiving@yayafoods.com |
| Martin Grove | Production packaging: Tetra, trays, caps (NOT sleeves) | 1211 Martin Grove Rd, Etobicoke, ON M9W 4X2 (Units 6 & 7) | martingrove.receiving@yayafoods.com |

Importer of record on ALL shipping and customs paperwork:

- YaYA Foods Corp.
- 450B Kipling Ave, Toronto, Ontario, M8Z 5E1, Canada
- Tax ID / EIN: 92-13249
- DUNS# 243835993

COA inbox: QAHOLDRELEASED@yayafoods.onmicrosoft.com

## Routing rule (decide in this order)

1. Packaging (Tetra, trays, caps) -> Martin Grove.
2. Sleeves -> Kipling.
3. Frozen, refrigerated, or flammable (oil, flavors) -> Kipling.
4. Everything else (allergens, raw materials, most ingredients) -> Horner Avenue.

If an item fits two rules (e.g., a frozen allergen), Kipling wins because the temperature/flammable constraint overrides the Horner default. Mixed loads: flag and split by site; never send a mixed-site load to one dock without confirming with YaYA.

## Steps for every shipment

1. **Route + book.** Pick the site from the routing rule, then email that site's receiving address to book the appointment (Mon-Fri, 8-5). Draft the email in natural flowing prose, no bullets or headers. Include YaYA PO#, supplier, pallet count/qty, ship-from, and requested date/time window.
2. **Get the YaYA PO#.** YaYA issues a PO for every inbound and it must appear on the BOL. No PO# means no tender and no appointment confirmation: chase YaYA first.
3. **Add the load to the YaYA shared tracker.** Minimum fields: supplier, quantities, ETA. Do NOT include David internal PO numbers, item codes, expiry date, or storage conditions (YaYA pulls those from spec sheets). Note that the shipment was added, by email or in a tracker note.
4. **Importer of record.** Put the YaYA Foods Corp. block above on the BOL, commercial invoice, and any customs paperwork. Never list David Protein as importer.
5. **BOL + lot COA.** Send the BOL and lot-specific COA before or with the truck. COAs go to the COA inbox above. Confirm the COA lot matches the lot on the BOL.
6. **2-week landing rule.** All material EXCEPT milk must land at least 14 days before the production date. Compute need-by = production date - 14 days; required ship date = need-by - lane transit (use the lane-transit-times memory; add buffer for cross-border). Anything projected to land inside the window is an exception to escalate, not coverage to count.
7. **Quality docs on file.** Before the load ships, confirm the supplier's GFSI certificate, allergen statement, and spec are already on file with YaYA quality. If any is missing, hold the tender and route the doc request to the owner (see procurement-roles / quality owner).

## Pre-tender checklist (one pass per load)

- [ ] Site chosen via routing rule
- [ ] Appointment confirmed in writing, within Mon-Fri 8-5
- [ ] YaYA PO# in hand and on BOL
- [ ] Tracker row added (supplier, qty, ETA only); no internal PO/item/expiry/storage data
- [ ] YaYA Foods Corp. block on all paperwork
- [ ] BOL + lot COA sent (COA to the COA inbox)
- [ ] Need-by date met (production date - 14 days, milk exempt)
- [ ] GFSI cert, allergen statement, spec confirmed on file with YaYA quality

## Rules of the road

- Never account for a load as shipped or received; Derek will say when it has. An open PO or vendor ETA is risk, not coverage.
- NetSuite work goes through the NetSuite MCP connector, not browser automation.
- Log each load in the daily load close-out flow (IF/IR same day).

## KPIs to report per run

- Appointment-before-ship rate (target 100%)
- Loads with YaYA PO# on BOL (target 100%)
- Loads landing >= 14 days before production date, milk excluded (target 100%)
- Loads with COA delivered before or with truck (target 100%)
- Wrong-site deliveries and refused loads (target 0)
- Loads missing docs at tender (GFSI/allergen/spec) (target 0)

## Automation opportunities

- Auto-route site from item category (rules above) when a TO/PO line list is loaded.
- Auto-draft the appointment email and tracker row from the load record.
- Auto-compute need-by and required ship date from the production plan; flag late loads.
- Pre-tender checker that blocks tender when PO#, COA, or quality docs are missing.

## Flags to verify with YaYA (SOP source ambiguities)

- EIN "92-13249" has only 7 digits (a US EIN is 9); confirm before it goes on customs paperwork.
- Importer address is "450B Kipling Ave" while the Kipling receiving dock is "450 Kipling Ave"; confirm the suite/unit.
- The shared tracker location and the BOL recipient (assumed: the site's receiving email) are not named in the SOP.
- Tetra here is packaging (Tetra, trays, caps); milk is the only landing-window exception.