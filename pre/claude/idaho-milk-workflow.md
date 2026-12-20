---
name: "idaho-workflow"
description: "Runs David Protein's Idaho Milk (Jerome, ID) ice cream co-man lane: monthly PO, inbound truck list and POs, OpenDock appointments, FG release POs, COAs, IF/IR close-out. Use on /idaho, Idaho Milk, POIC, Jerome ID."
---

# Idaho Milk workflow

Sources: Idaho Production Processes (Google Doc, file id 14C_GVuDAmA83_ETavYKyNb5YclciLsy5hHc4a05FkKE, owned by Becca) and Idaho's dock guidelines. Living reference doc: https://claude.ai/artifact/6tdJfMqUpPmspSmh8dRm6D and project doc claude/idaho-milk-workflow.md. Re-read the Google Doc before acting; it changes. Never count an open PO, ETA or planned pickup as shipped or received; Derek says when something has.

## Rules
- Idaho Milk Enterprises, 800 Dairy Drive, Jerome, ID 83338. Receiving Mon-Fri 8:00 AM-4:30 PM MT (listed MDT; 10:00 AM-6:30 PM ET). Sit-down forklifts, dock doors and levelers.
- Every inbound and outbound truck is booked in OpenDock (https://schedule.opendock.com/warehouses/d93aa4c8-ec91-4622-a6d6-9a6a85fbc578) under the Idaho PO number. Note reefer or special handling. Unscheduled arrivals may be delayed or rescheduled. Update changes in OpenDock same day. Driver checks in at Shipping & Receiving office.
- Dock help and all Owlery tenders: icwarehouse@idahomilk.us. Inbound tenders also go to IceCreamPlantProcurement@idahomilk.us.

## Monthly cycle
1. Plan: keep a 90-day rolling forecast with Louis Armstrong (larmstrong@). PO due by the 1st for next month: quantities by SKU with RDDs. Idaho returns a deficit report. (Recipient of PO and sender of deficit report are blank in Idaho's doc: ask Becca, do not guess.)
2. Inbound materials: build MRP and truck plan; send truck list to Rashae Rangel (rrangel@). One line per material: Idaho item number, qty, UOM (lb or ea), packs, pallets, blank Idaho PO column; proposed delivery date per truck. New or changed materials: spec sheet to Rashae and Kathy Whittaker (kwhittaker@) before it ships (check NetSuite first: an item already shipped to Idaho is not new). The email is short: trucks, pickup and delivery dates, ask for one PO per truck, point to the attached Truck List. No full inbound-notice table.
Truck List fields: co-man Idaho Milk (short IDM); truck ref = board id (UNIS-01, UNIS-02), externalId TL-IDM-<MMDD>-<truck>[-<stop origin>]; Item # = Idaho item number N01xxxx (from the coverage plan when the TO receiver ID is blank); PO # = POIC######, one per truck, issued by Rashae, shared by every stop of a multi-stop truck.
3. Idaho confirms it can receive and issues one PO per truck (POIC######). Post TOs in NetSuite against those POs, book freight, send Owlery tender. Suppliers/3PLs put the Idaho PO in the paperwork heading and the Idaho item number on each line.
4. Book delivery in OpenDock with the Idaho PO. Inbound RM COAs go to COASubmission@idahomilk.us.
5. Idaho sends receipt sheets to logistics@ and freight@davidprotein.com and updates the Inbounds Tab in the Production Tracker. Missing or unclear: Jay Towne (jtowne@); escalate Kevin Orr (korr@).
6. Outbound: Idaho posts production and release in the Production Tracker; Idaho QA sends FG COA at release to COAs@davidprotein.com (issues: MacKenzie Norwood, mnorwood@).
7. Submit PO to D'Arcy Dangerfield-Suljic (ddangerfield-suljic@) and Tammy Betancourt (tbetancourt@): one monthly PO, a release per shipment (e.g. David October-1). Each release: PO and release ID, product and qty (check tracker for available inventory), requested pickup date, ship-to. Idaho enters a sales order and sends an order confirmation.
8. Book the pickup in OpenDock under that PO. Idaho emails one invoice and BOL per TO to logistics@ and freight@davidprotein.com.
9. Close out in NetSuite same day: IF = picked up, IR = delivered; drop-off date = Owlery Delivered Date.
10. Raw material inventory report (Tammy Betancourt; monthly or bi-monthly until a long-term process exists): log date and period, reconcile item and lot to NetSuite on-hand, flag variances by item with qty and lot, send questions to Idaho.

## Other contacts
Recipes, batching, new SKU BOMs: Santosh Dhakal (sdhakal@). Mix ranges, pilot data: Andrew Crumpley (acrumpley@). Vendor onboarding (W-9): Carol Castillo (ccastillo@). Procurement support: Jim Bergin, Jenna Munoz. All @idahomilk.us.

## How to act
Act on the steps without clarifying questions; flag assumptions in one line. For emails to Idaho, write natural flowing prose, no bullets. Use the NetSuite MCP connector for TOs, not the browser. Open items to track: appointment lead time, receiving SLA and detention terms, holiday closures, inventory report format and first date, who books inbound OpenDock slots.