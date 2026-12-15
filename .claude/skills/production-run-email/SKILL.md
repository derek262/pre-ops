---
name: "production-run-email"
description: "Drafts the daily per-run production readiness email (internal + co-man) from the refreshed Production Readiness Dashboard, and owns the Truck List Excel attached to every truck email. Use on /runemail, 'run email', after a dashboard refresh, or any co-man truck email."
---

# Production run email: externalization of the Production Readiness Dashboard

Purpose: one email per active run per day that tells anyone (internal + that run's co-man) whether the co-man is ready for production, what is still inbound and when, and how well the plan is being met. The email is the summary; the run's SharePoint page is the detail. Same numbers as the dashboard, never different ones.

## Order of operations
1. Dashboard first. The email reads the dashboard's data blocks (SNAP, NS, NSD, NSASOF, BASE.req, RULES.runs). If the dashboard has not been refreshed today, run the production-readiness-dashboard skill first (new Owlery All-loads CSV, NetSuite via the MCP connector, never browser). Never email off stale data.
2. Active runs = runs in runmap.json whose build date has not passed (plus any run within 2 days after build for the wrap-up). One email and one SharePoint page per run.
3. Per run, compute the fields below, draft the email in Gmail (create_draft only, never send), and write the SharePoint page content.
4. Reply to Derek with the answer: which runs have drafts, which are Action needed, anything NA. One line each.

## Fields per run (all pulled from the dashboard logic, not recomputed differently)
- Run name, co-man, build date, drop-dead date (Derek confirms drop-dead per run; if unconfirmed, say so, never assume).
- Days to production.
- Readiness status: Ready / Watch / Action needed. Action needed = a truck lands after build date or drop-dead. Watch = within 2 days of build, or a truck is past its drop date.
- Trucks: total, delivered, in transit, not yet picked up, late. Delivered = Owlery delivered date, else IF plus IR in NetSuite. Picked up = IF exists.
- Raw materials: by ingredient, only material received in NetSuite counts as covered. Open POs and vendor ETAs are risk, never coverage. Ingredients in lb, packaging in each, never summed together.
- Next arrivals: each open truck with ingredient, qty, carrier, and planned delivery date.
- Variance vs plan: later than plan, load design changes, added trucks. NA unless plan trucks match posted TOs.
- OTIF to date for the run (production OTIF: delivered by drop-dead, no credit for co-man exceptions).
- Anything without data shows NA with the reason in words, never a stand-in number.

## Audience and scope
To: the co-man contact(s) for the run plus internal distribution (Paul for RM Inventory, Rachael for Materials Planning, Logistics). Look up contacts in the co-man skills (assemblers, bmc-workflow, barchemy-workflow, mountaintop-workflow, tandem, hershey, turkey-hill, unis) and procurement-roles; if a contact is not found, leave To blank and flag it.
Keep to inbound-to-co-man freight and readiness. Leave out NetSuite close-out (IF/IR backlog, same-day logging), warehouse dock capacity, finished goods outbound, and internal cost. Those stay on the dashboard.

## Co-man inbound notice format (FINAL, Derek 11/23; wins over anything below that conflicts)
The co-man email is ONLY what the co-man cares about. Never include status, broker or carrier, DN numbers, NetSuite or dashboard commentary, SLA or risk notes, or any "things worth calling out" section. Derek keeps those internal.
1. Header: To (co-man contacts from the co-man skill), Cc (co-man shared mailbox plus manufacturing@davidprotein.com), Subject "[Runs] — [Co-man] inbound notice", Attachment name.
2. Opening: two sentences. What is coming for which runs and build dates, and that delivery dates are planned and appointment times follow as booked.
3. One section per run, headed "[RUN] — ready [date the last truck lands] with N trucks" with one line under it: how many land by when, and which truck is last. Loads that feed several runs get their own "Shared by both runs" table (decide from the line memos; each TO line is tagged to its run in custcolline_level_memo like "PT5430 | LT5135") and each run's section says the shared load also feeds it. Trucks never include loads the co-man does not receive. Count trucks, not pallets, in the readiness line. A multi-stop truck counts once and is one table row: TO # lists each stop's TO ("TO5257 + TO5258"), From reads "UNIS Chicago, then Summit Cold", lines grouped by stop, lb and ea totals kept apart.
4. Tables, five columns only: TO #, Truck (external ID, or the vendor name when none), From, What's on it, Delivers. What's on it = material name with the co-man item ID in parentheses (the receiver ID on the NetSuite TO line, custcol_ccc_receiver_id), qty in lb, then total lb / pallets for the truck (pallets from custcol_ccc_of_pallets summed, or Derek's stated count for vendor loads); mark reefer loads "(reefer)". Delivers = weekday and date, plus the appointment time when one exists. Include non-TO loads (e.g. a vendor-created TO such as Murphy EPG-S, shown as "TO to follow") and vendor loads such as Barchemy.
5. Close with one line pointing to the attached schedule, then "Thanks for keeping us running." and "Derek". Nothing else.
6. Deliver BOTH a Claude Doc and a Google Doc in Derek's Drive (create_file with contentMimeType text/html, simple bordered table, column widths set) because he copies the tables into Gmail and cannot copy from the Claude Doc. Never send; Gmail draft only if asked.
7. NetSuite must be connected before building. If the NetSuite tools are missing, stop, say the connector needs reconnecting, and wait; do not ship NA item IDs. Pull lines with: SELECT t.tranid, tl.linesequencenumber, BUILTIN.DF(tl.item), tl.quantity, tl.custcol_ccc_spec_id, tl.custcol_ccc_receiver_id, tl.custcol_ccc_of_packs, tl.custcol_ccc_of_pallets, tl.custcolline_level_memo FROM transaction t JOIN transactionline tl ON tl.transaction = t.id WHERE t.type='TrnfrOrd' AND t.tranid IN (...) AND tl.quantity > 0 AND tl.mainline='F'.
8. Ask Derek once, only if unknown, for equipment (Dry or Reefer) and pallet counts on vendor loads that are not UNIS or other warehouse TOs. Do not assume.

## Email format (older notes, updated 11/18 from the ASMB 11/23 + 11/30 email: Derek asked for the LT4347 "inbound notice" format, so tables are right for co-man inbound notices; every other email stays natural flowing prose)
Subject: [Run(s)] — [Co-man] inbound notice (readiness-status subject format only for internal readiness emails).
Organize by production run, not by delivery day. One table per run: LT4945 + LT4948 (11/23), LT4949 (11/30), and a "feeds all runs" table for loads that serve several runs (decide from the TO memo and external ID; flag any assumption). Each table header carries load count, lb and pallets. Columns: TO #, Truck / external ID, From (with reefer or dry), What's on it (material with the co-man's item ID in parentheses, qty, pallets), Delivers (day, time), Status, Broker.
Status words: Received (receipt no.), Appt (time and M-number), Posted; appt not yet scheduled, Held (reason). Mark dates not yet booked as planned.
Open with one sentence on what is coming and how many loads are received. Close with: Totals line (loads, how many received), "A few things worth calling out" (bold lead sentence plus 1–2 sentences each: received loads and missing COAs or mismatches, items that must land by a date, pallet counts booked vs planned, changes to existing TOs, the busiest day, anything kept as is, loads with no time yet), the schedule attachment note, then "Thanks for keeping us running. Derek".
Deliver the email as a Google Doc to copy and paste, with compact column widths (What's on it about a third to half the table). Draft in Gmail only if asked; never send. Only state a number from NetSuite, Owlery or the co-man's receipt.

## SharePoint page (one per run, same URL every day, overwritten daily)
Sections: status header (status, days to build, drop-dead), truck table (truck, ingredient, qty, carrier, planned date, status, delivered date), ingredient coverage table, variance vs plan, OTIF to date, last updated timestamp. Write the page as a self-contained file named [RUN]_Readiness.html in the Deficit Dashboard folder under a SharePoint_Pages subfolder, then give Derek the file to upload until a SharePoint connector exists. Record each run's page URL in runmap.json as sharepoint_url; the email links to it. If sharepoint_url is blank, write the draft with a placeholder and flag it.

## Companion files (build with every run email)
1. Truck List workbook (see section below), attached to the co-man email.
2. One simple graphic: one bar per run in trucks (received, delivery scheduled, not yet scheduled for delivery) with one line naming what is not scheduled. Count trucks, never pallets, in the graphic.
3. Handoff doc (Claude Doc) listing the links, NetSuite changes by TO, open items as a checklist, and how to refresh.

## Truck List workbook (standard Excel for every truck email; Derek 12/1, supersedes the 11/23 Excel layout)
This skill owns it. Every email that talks trucks attaches it, whichever skill sends the email (/pre-run, /tandem, /assemblers, /idaho-workflow, /bmc-workflow and other co-man lanes call this section): co-man inbound notices, schedule updates, date or quantity changes, and the daily run email when any truck changed since the last send.
- Layout source of truth: PRE project file `David_Tandem - 2026.11.23 Production Truck List 2026.11.12_v2 David.xlsx`. Format doc: PRE project doc `claude/truck_list_excel_format.md`. Builder: PRE project doc `claude/truck_list_build.py`.
- NO DRIFT: copy the builder, fill only the run JSON, run it, recalc with the xlsx skill's recalc.py, zero formula errors. Never restyle or rebuild from memory. Layout changes only on Derek's ask, then update the builder and format doc the same turn.
- Sheet 1 Truck List: one band per truck `<Origin (City, ST)> → <Co-man> | <truck ref> | Dry van/Reefer | Pickup <Dow M/D> | Proposed delivery <Dow M/D>`; columns Item Description, PM ID, Spec ID, Supplier Item Code, <Co-man> Item #, Quantity, UOM, Packs, Pallets, <Co-man> PO #, Notes; pallet Total per truck as a live SUM. Multi-stop: one block per stop, ref '(second stop)'. Vendor-direct: '<Vendor> (vendor PO, direct)', ref '<Vendor> PO LT####', no pickup segment.
- Sheet 2 Totals by Item: one row per spec + UOM, lb then ea, Quantity as live SUMIFS on Truck List, Deliveries and PO # listed. Lb and ea never summed.
- Co-man PO # amber; yellow on any field changed since the last send. Notes only what the co-man needs (date moves, quantity changes, direct-ship swaps); no status, broker, DN, SLA or risk.
- Data: lines, packs, pallets and receiver ID from the posted NetSuite TOs (SuiteQL in step 7 above; the approved board plan before posting); PM id and spec id only from the plan; vendor-direct lines from the vendor PO.
- Co-man fields come from the co-man skill's 'Truck List fields' line: co-man name and short name, truck ref pattern, what Item # and PO # are and where they come from. If the co-man skill has no such line, ask Derek once and write the answer into that co-man skill in the same session.

## Where status and brokers come from
Received = IR in NetSuite or the co-man receipt email. Appointment times and carriers = Owlery tender and appointment emails in Gmail ("Details and documents for pickup/dropoff TOxxxx") and the co-man's appointment replies. Pickup/drop questions = Convoy in Slack. Co-man item ID = the receiver ID on the TO line; when it is blank use the co-man's coverage plan. Check live NetSuite TO lines before writing the email.

## Rules
- Draft only. Derek reviews and sends. Never auto-send to a co-man.
- Never account for anything as shipped or received unless NetSuite or Owlery shows it.
- Finished runs: send one wrap-up with the final on-time and in-full score, then stop daily emails.
- Escalation: if a run flips to Action needed since yesterday, lead the subject with ACTION NEEDED and put it in the reply to Derek first.
- Track: runs emailed per day, drafts sent unedited vs edited (aim for unedited), time from dashboard refresh to draft ready.

## Open items to confirm with Derek
SharePoint site and page URL pattern; per-run recipient lists; send window (after the daily Owlery refresh); whether to move to a scheduled task once the daily Owlery email exists.