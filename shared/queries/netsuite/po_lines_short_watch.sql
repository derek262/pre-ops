-- id: po_lines_short_watch
-- source: pre/claude/short_watch.md (copied by shared/extract_queries.py; edit the source, not this file)
SELECT t.tranid, BUILTIN.DF(t.status), BUILTIN.DF(t.entity), tl.expectedreceiptdate, BUILTIN.DF(tl.item), tl.quantity, tl.quantityshiprecv FROM transaction t JOIN transactionline tl ON tl.transaction=t.id WHERE t.type='PurchOrd' AND t.tranid IN ({tranids}) AND tl.mainline='F' AND tl.quantity<>0
