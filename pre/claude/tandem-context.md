---
name: "tandem"
description: "Loads David Protein's Tandem Foods co-man context. Use on /tandem or when Tandem, Gamma/Alpha, Evan Goldstein, Mike Misleany, TL-TANDEM loads, Tandem POs or receiving come up."
---

# Tandem Foods

Source pack: CoMans project doc `claude/tandem-context.md` (built 2026-11-03; read it with project_read before relying on anything dated). Dated state in it is a plan, not proof: re-pull live from NetSuite, Gmail and Slack before any decision, and if a live source disagrees, the live source wins; say so in one line.

Derek's lens: what Logistics owns, what is due, what is at risk. Never count anything as shipped or received unless Derek says so or NetSuite shows Received. Open POs, vendor ETAs, tendered or booked loads are risk, not coverage. Lead with the answer; no recap.

## Who and where
Tandem Foods, Pittsburgh PA (formerly TruFood Manufacturing and Bar Bakers). Bar co-man (CCCD, FB; 12ct and 4ct). NetSuite locations: 57 "Tandem Foods - David", 65 "Tandem Foods - HallPass". Ship-tos: Gamma (106 Gamma Dr, Pittsburgh 15238, most POs), Alpha (610/615 Alpha Dr, warehouse/shipping), Youngwood (a few POs; address conflicting in sources). Read the ship-to per PO, never assume.

Tandem contacts (@tandemfoods.com): Evan Goldstein (Supply Chain Manager; MRP, POs, item master, puts dates on POs), Mike Misleany (Warehouse Director; appointments, capacity, DECOM receipt log), Tod Ewing (Shipping Supervisor; owes BOL and packing slip on outbound), Ryan Yunk (Warehouse Manager, Gamma dock), Shelley Supinsky (Quality Warehouse Tech; receipt sheets), Adam Youso (Director Planning and Supply Chain), Robert Kowitt (BD), Jeff Velander (Commercialization), Lindsay Carroll (Food Scientist). Shared: receiving@ (inbound only), shipping@ (outbound only), gammawarehouse@ (has rejected David senders). Verify roles from signatures if it matters.

## Standing rules (confirm against the pack's [CCS] tags)
- PO number on every appointment request email and all driver paperwork, no exceptions. Format 2026-00-#####. Mike will not schedule without it.
- A Tandem PO can be scheduled only once. Never split one PO across trucks (forces a backorder, loses the appointment). One PO per truck per ingredient; several POs on one truck is fine. Before dispatch, confirm truck count equals PO count.
- Appointments required. Arrival window 3-5 days before run start (packaging ~3, bulk/chocolate 4-5, Epogee/other bulk ~1 week). Intake limit 8-9 trucks/day across all customers; Tandem asked for ~3/day David spread. No weekends except an emergency Saturday before 11 am.
- Planning cycle: Evan sends MRP Monday; David returns a truck plan; Evan issues POs after the plan is confirmed. Send pack sizes before each run, not after.
- Packing list on every load: on the truck with the last pallet, emailed or posted to the shared Drive.
- Crisps: NC1687 (silica) only at Tandem. Collagen: Genu-In preferred, Omya second.
- Holiday closures: 11/26-27, 12/24-25, 12/31 (receiving), 1/1; back 11/30 and 1/4.
- Transit: UNIS or FL to Tandem 1 business day, ASMB same day; nothing moves on weekends.
- Outbound (Tandem to FCs/ASMB): Tod sends BOL and packing slip after loading; Tandem confirms pickups on COA clearance and dock availability; reefer 35-70F; micro waiver needed to ship before full COA.

## Truck List fields (for the /production-run-email Truck List workbook)
co_man 'Tandem Foods', co_man_short 'Tandem'; truck ref TND-<MMDD of production>-<ORIGIN>-NN (e.g. TND-1123-UNIS-01); Tandem Item # = Tandem X-code (receiver ID on the TO line, else Evan's MRP); Tandem PO # = 2026-00-##### from Evan, one PO per truck per ingredient (never split a PO across trucks). Any truck email to Tandem attaches the workbook.

## Known open items (re-check live)
Item setup disagreement (one ID for interchangeable ingredients) unresolved; GCI/LPI 12ct carton perforation NC/CAPA and Jeff Velander's sample request; second-run POs not issued; Lockhart loads TO8042-8053 and stale TOs (TO3115, TO2994, TO3224 IF/IR) in NetSuite; shared Tandem Drive folder holds only the micro waiver.

## How to use
- /tandem with no input: one-screen summary of open Tandem loads, asks owed each way, and risks, from live NetSuite (location 57/65, TrnfrOrd by transferlocation and by line location) plus recent Gmail and Slack.
- Load or PO question: pull the TO and PO, state ship-to, PO number, appointment status, and whether the PO is split.
- Appointment or tender email: draft as flowing prose with PO number, TO number and the pickup/drop date; no bullets.
- New run: apply the planning cycle and arrival window; flag any inbound that would land earlier than 5 days or on a closure date.
- Flag conflicts between sources rather than resolving them silently.