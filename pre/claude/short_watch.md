# Short watch: past-due short checker + PO follow-up machine (Derek 12/18)

Purpose: every short or PO-dependent line on an active Truck Execution Board gets checked daily, and the right person gets a follow-up before the truck it rides on is at risk. Script: claude/short_watch.py. State: claude/short_watch_state.json (what was drafted, when). Runs weekdays from the scheduled task "Short watch | PO follow-ups | weekdays".

## What it checks (per PO a board line relies on)
| Case | Test | Action |
|---|---|---|
| Resolved | NetSuite received the needed item | Drops off the list |
| Receiving delay | Owlery shows the load delivered, NetSuite not received 1+ business day later | UNIS: [UNIS Action Request] RCV-01 draft per the UNIS SOP (To davidprotein.joliet@unisco.com, CC matthew.david@unisco.com, logistics@). Tier A if the truck picks up within 1 business day, else C. Other docks: flag to Derek |
| Past due, not delivered | PO past its NetSuite ETA (or past the Owlery delivery appt) | Broker email: status, new delivery date, reason |
| Due soon | PO not due yet, a truck relies on it, pickup or delivery within 2 business days (or the truck picks up within 3) | Broker email: confirm pickup and delivery appointment |
| Shipper not ready | The Owlery tender thread says the shipper is not ready | Broker reply on that thread: firm ready date, rebook, the received-by date the truck needs |
| No load | No Owlery load and the PO is past due or due within 3 business days | Flag to Derek (procurement / vendor follow-up) |

## Inputs each run
1. Lines: unpack the active boards (claude/logistics_tab.md: key in db lg/index, lg_pack.py) and take every line with st "none" (short) or "po" (on PO) plus its PO list (allpo / pos); pickup date from db lg/<run>/board/state placed[truck]; the posted TO number from NetSuite (externalId TL-LT-<run>-<truck>). Skip lines whose truck is delivered.
2. NetSuite (connector): `SELECT t.tranid, BUILTIN.DF(t.status), BUILTIN.DF(t.entity), tl.expectedreceiptdate, BUILTIN.DF(tl.item), tl.quantity, tl.quantityshiprecv FROM transaction t JOIN transactionline tl ON tl.transaction=t.id WHERE t.type='PurchOrd' AND t.tranid IN (...) AND tl.mainline='F' AND tl.quantity<>0`.
3. Owlery (Owlery MCP): load-search with dropoff facility of the receiving dock (UNIS, Summit, ...) and a window from 30 days back to 3 weeks out; match loads whose stop referenceNumbers carry the PO; load-by-id for broker contacts (brokerProfile.contacts), carrier, mode, actual and appointment dates.
4. Gmail: find the Owlery tender thread for the PO ("Details and documents for pickup <PO>" / "dropoff <PO>") and read its latest messages. If one exists, the broker follow-up is a REPLY on it (replyToMessageId = latest message, To = the broker people on the thread, CC freight@davidprotein.com). If the shipper says it is not ready, set thread.not_ready. Also skip a draft if the same question was already asked on the thread in the last business day.

## Output
- Gmail DRAFTS only (Derek sends; UNIS requests are drafts by SOP). One per PO per case, not repeated within 1 business day (state file).
- Dashboard: EXT.blocked ("Held up by material") is rewritten from the script's blocked rows, run key = the dashboard run key (e.g. "LT5182 · 1/11"). Publish rules from claude/dashboard_daily_refresh.md apply (fresh read, guard, patch-mode index.html only).
- Slack DM to Derek (his own DM) listing the drafts made and anything flagged, one line each. Nothing posts to a channel.

## First run 12/18
| PO | Line / truck | Finding | Draft |
|---|---|---|---|
| LT4988 Firmenich | FC2051 TasteGem 150 lb on TO3728 (UNIS-12, LT5182, pickup 12/23) | Owlery: ODFL (RWB) delivered to UNIS 12/3; NetSuite not received (0 of 1,250 lb) | UNIS RCV-01 Tier C |
| LT5207 Actus | PT5480 calcium caseinate 7,804 lb on Tandem UNIS-12 (LT5187 W2, pickup 12/29) | Arrive load AL73GBS5AW pickup 12/21, UNIS appt 12/22 10:00; Actus said 12/17 it may not be ready 12/21 | Reply to Arrive on the Owlery pickup thread: firm ready date, received at UNIS by 12/28 |
