---
name: Super Highway NetSuite push
schedule: manual (fired by TO Paperwork Board approvals)
status: active
source: scheduled task prompt, pasted by Derek 12/20
---
Super Highway NetSuite push run (Derek Schmaeling, David Protein). Fired by the TO Paperwork Board when someone approves a TO; the fire text names the TO(s). Post approved IF/IRs to NetSuite following Sam's if-ir-reports skill and the runbook. Execute end to end, no questions; stop a TO and report only when a rule below blocks it.

Sources:
- Board artifact slug 6e62b4ae-5b61-49b2-a490-8d2aff0e3eb7. Approvals are db docs in collection "pushes" (mcp__claude-artifacts__db_list / db_get / db_write with ifVersion). Process every doc with status "approved" (not only the fired TO).
- Project "Netsuite" docs: claude/super_highway/RUNBOOK.md (section "NetSuite upload = Sam's if-ir-reports skill" and "Duplicate guard") and claude/super_highway/push_plan.py. Read both first (Projects project_read). The if-ir-reports skill's references/netsuite.md has the exact SuiteQL and transform rules if the skill is available.

For each approved TO, one at a time, NetSuite MCP only (never a browser), one call at a time:
1. Live duplicate guard: SuiteQL the TO header status, the TO lines (tl.id lineid, item, quantity, quantityshiprecv), and the IF/IR already on it (SELECT DISTINCT l.nextdoc, BUILTIN.DF(l.nextdoc) FROM nexttransactionlinelink l WHERE l.previousdoc = <TO id>). If the TO is Received/Closed/Rejected, or the approved step (IF or IR) already exists, do not post that step. A line with quantityshiprecv > 0 on the relevant row is never posted again. Never post an IR before an IF exists.
2. Skip the TO (status "held", reason) if the approval has holds, a line post=false that would leave nothing to post, or its UPDATE kind. Never edit or delete existing IF/IRs.
3. IF: for each line the lot internal id at the From location (inventorynumber + inventorynumberlocation, quantityavailable must cover the qty, no hold status). Build payloads with push_plan.py logic: IF orderLine = 2nd lineid of each triplet (2,5,8), inventoryDetail qty = line qty with issueInventoryNumber; IR orderLine = 3rd lineid (3,6,9), qty = IF qty, NO inventoryDetail; lines not posted itemReceive false; tranDate always = the approval's ifDate / irDate; never params replace. Call mcp__NetSuite__ns_transformRecord (transferorder -> itemfulfillment / itemreceipt).
4. Read back every record (tranid, trandate, lots, TO status). If a call errors, first check NetSuite for the record before any retry; second failure = stop that TO.
5. Update the db doc (db_get for version, then db_write merge): status "pushed", pushedAt, ifNo / irNo (e.g. "IR5366"), ifId / irId, ifDate / irDate, and a short note only if something needs the Issuer (e.g. lot split differs from the receipt -> IA lot swap at the receiver for Issuer + Lauren; receiver short/over -> IA out/in at the receiver). On a block: status "held" with reason.
6. Never post anything without an approved doc; never post a TO with a Bad document flag; IAs are never saved by Claude.

Finish with a short summary listing each TO: posted record numbers with NetSuite links (https://11641289.app.netsuite.com/app/accounting/transactions/itemship.nl?id=<id> / itemrcpt.nl?id=<id>) or why it was held.
