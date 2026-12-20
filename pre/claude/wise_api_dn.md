# WISE API: building UNIS DNs (standing rule, Derek 12/2/26)

Build DNs in WISE through the API, not the order-entry forms. Forms are the fallback only if the API refuses. Gate G2 (Derek's yes on the summary) still applies.

Run every call with javascript_tool in a logged-in WISE tab (wise.logisticsteam.com/client-portal). If the login page shows, ask Derek to log in. Never print the token.
Headers: `Authorization: <localStorage cp-token>` (raw, no Bearer), `WISE-Company-Id: ORG-1`, `WISE-Facility-Id: F1`, `Content-Type: application/json`.

| Step | Call | Notes |
|---|---|---|
| Existing DN check | POST /v2/joliet/bam/outbound/order/search-by-paging `{referenceNos:[...], paging:{pageNo:1,limit:20}}` | `orders` empty = none |
| Items | POST /v2/shared/fd-app/item-spec/search `{names:[UNIS item ids], customerId:'ORG-800899'}` | ITEM-id, desc starts with Spec ID, status; never use an Inactive twin (AG9955 is Inactive, use AG9955 (tote)) |
| Units | POST /v2/joliet/bam/item-unit/search `{itemSpecIds:[...]}` | take unit named CS; its weight = stored pack weight |
| Inventory | POST /v2/joliet/bam/inventory/cp-itemSpec-inventory `{itemSpecIds:[...], customerId:'ORG-800899'}` | sum qty where type GOOD and status AVAILABLE |
| Ship to / from | GET /v2/joliet/bam/outbound/order/{DN} of the last DN to that destination | copy shipToAddress, shipFromId, shipFrom, shipFromAddress after checking the address against NetSuite. Turkey Hill: DN-4405905 |
| Create | POST /v2/joliet/bam/outbound/order | body below; response `{id:'DN-...'}`; one POST per order, no retries |
| Cross check | GET /v2/joliet/bam/outbound/order/{DN} | reference, poNo, orderType, shipMethod, ship to, no dates, each line item/UOM/qty/buyerItemId |

Create body: `{customerId:'ORG-800899', orderType:'Regular Order', referenceNo:<NetSuite TO #>, poNo:'PO <buyer PO>', shipMethod:'Truckload', shipFromId, shipFrom, shipFromAddress, shipToAddress, source:'CLIENT PORTAL', itemLines:[{titleId:'ORG-800899', itemSpecId, unitId:<CS unit id>, qty:<cases>, buyerItemId:<Receiver ID>}]}`

Buyer Item ID on a coverage-plan run: the plan's Receiver ID column (Derek 12/2: use exactly what he sent); flag any line where NetSuite's Receiver ID differs.

First live use: DN-4511655 (TH PO #483658-UNIS, 13 lines, 218 CS) and DN-4511656 (TH PO #483659, 12 lines, 325 CS), 12/2/26, both Imported, cross check passed with Buyer Item IDs saved.
