# UNIS ↔ NetSuite integration — cutover rules (go-live 12/9/26)

Source: go-live announcement Derek pasted 12/8/26. Hypercare in effect.

## Cutover line
- TOs **created on/after 12/9** with UNIS as origin or destination: check **Release to UNIS** on the TO. Integration creates the RN/DN. Do NOT create the RN/DN manually in WISE (duplicate risk).
- TOs **created before 12/9**: never sync retroactively. Stay on the manual path (WISE RN/DN via unis-dn-rn-creator, manual IF/IR) through close.

## Integrated path
| | Inbound to UNIS | Outbound from UNIS |
|---|---|---|
| Create TO | manual, Release to UNIS checked | manual, Release to UNIS checked |
| ~15 min | Sync Status = Synced, RN in UNIS Identifier | Sync Status = Synced, DN in UNIS Identifier; order flows into Owlery |
| Item Fulfillment | sender's IF still manual | auto-posted on UNIS ship, for qty actually shipped |
| Item Receipt | auto-posted when UNIS closes the receipt | (receiver side as before) |

## Pre-post item check (TO lines going to/from UNIS)
NetSuite must match WISE on: spec ID, UNIS ID, pack size (raws) / eaches per pack (packaging). Mismatch = likely sync error.

## Sync errors (hypercare)
1. Jonathan Yue, Samantha White, Derek solution together first.
2. Then CCC via the Hypercare email thread (UNIS: Goutham, Jennifer; CCC: Walt, Joseph, Victor). Logistics is on that thread.
3. Item data discrepancies → troubleshoot with Paul Nameth.
4. Internal flags → #netsuite.

## Docs
- Integration workflow artifact: https://claude.ai/artifact/62jis6UN3z4cTxwCzMCFKL (#sync)
- SOP: https://docs.google.com/document/d/1tEGWBd_LEryHeqwMCqf6m1lPfL-cFhpGk3jFjbt8kME
