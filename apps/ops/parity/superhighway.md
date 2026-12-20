# superhighway: Super Highway TO paperwork inside PRE Ops (parity, 12/20 build)

Old pages: Super Highway board `apps/super-highway/index.html` + `shw.json` (as of 12/18), the IMD v2 Superhighway block
(`dashboards/inventory-movement-v2/build/ship_block.js.txt`, SHW section, 12/9 rules) and `state/super_highway/outreach.json`.
Module: `apps/ops/mods/superhighway.js`, feed `apps/ops/feeds/superhighway.py`, check `apps/ops/checks/superhighway.py`.

How it is checked: the rule code (73 lines: md, SLOTS, hay/qOk/sets, inWin, slotsOf, bolOf, where, ageBucket, AGE, portal,
cls, bd, codeOf, siteOR, ALWAYS_CC, draftUrl, allSlots, CKL, R, PUSH, isDone, hasInvoice, archived, closerLook, flagged,
hasNum, ready, CKT, emailUrl, and the viewComplete roll-up with NOTSITE) is copied by script from the old page; the guard
check fails if any copied line drifts. The guard check also runs the old page's own script headless in node on the same
shw.json and compares it with the module on the feed: every TO's slot status, aging bucket, open bd, lag and complete flag
(221 TOs, all equal), the four headline tiles, every completeness-by-site row, the site request drafts (subject + body,
11 sites), the Documents by TO counts for every old view (open 180, flagged 46, incomplete 33, archived 0, all 180; ready
5 vs 4, the one drop allowed only because NetSuite already has it today), every timing bucket (same 158, l12 72, l3 26,
m01 0, m25 8, m5 25), the booked-or-in-transit list (47), the complete-TO-set tile for each of the 18 locations
(e.g. BMC 61 of 75), and the paperwork queue (33 TOs = the old missing board's 33). Old app as-of 12/18; shown with that date.

Reviewer pass (12/20): opened the old page (Playwright on apps/super-highway/index.html + shw.json) and the module build
side by side. Fixed: (1) board-only TOs (TO1207, TO1208, TO10013266) ignored the Paperwork filter, so with "Archived" the
tiles read 4 of 5 documents instead of 0; (2) the old operating view "Documents by TO" had no list anywhere (only the
queue's missing/BAD/ready items), so "Needs a closer look" (46), "Complete set", timing buckets etc. had nothing to show:
now an overview list driven by the Paperwork filter; (3) the booked-or-in-transit table (old pending view) existed only
as a filter: now listed; (4) the Request column lost the Thread link and first-sent date; (5) the per-TO Gmail draft
column of the missing board and the "Delivered" column of Documents by TO were missing; (6) the location tile's
"Complete TO sets" and "oldest bd" were missing on site objects; (7) v2's per-line document readings (NS IF/IR, shipping
record with WMS fallback, BOL, receiving record) were not shown.

| Feature | Old page, where | New location | Status | Checked against the old page (same shw.json) |
|---|---|---|---|---|
| Document slots per TO: packing list + receipt required, BOL shown not counted (SLOTS) | SH `SLOTS`, `cell()`, `bolOf()`; v2 `shDetail` documents | TO object, Paperwork section: one card per slot (status, doc link, where, source, filed date, lag, TO folder) | in | per-TO cls/ageBucket/open/lag identical for all 221 TOs (guard) |
| POD counts as receipt sheet, signed non-Owlery BOL as packing list | SH rules + build | same cards (doc kind shown via name/source) | in | same slot data copied unchanged (guard: slots equal shw.json) |
| COA slot | not in SH or v2 (no COA slot in shw.json) | none | dropped: no source has a COA slot; add when the board collects COAs | n/a |
| Shipping invoice slot (archive rule) | SH `hasInvoice`, `archived` | Paperwork filter "Archived" | in | 0 archived, old 0 |
| Completeness % | SH tile "Completeness" | overview Paperwork KPIs; per TO "x of y on file"; run, site, person KPIs | in | 89%, 316 of 355 = old tile; 7 days 82% 62 of 76 = old; RoadTex on 73% 319 of 436 = old (Playwright, both pages) |
| On time % (24 business hours SLA) | SH tile "On time" | overview KPIs, site KPIs | in | 69%, 202 of 293 = old |
| Missing, past due + oldest | SH tile | overview KPIs, run/site/person KPIs | in | 39, oldest 21 bd = old |
| Complete TO sets | SH tile | overview KPIs; site and Paperwork-site objects (the tile with a location picked) | in | 82%, 147 of 180 = old; 7 days 32 of 40, RoadTex on 147 of 221 = old; per location all 18 equal the old tile with fLoc (guard), e.g. BMC 61 of 75, ASMB 120 of 122 |
| Aging buckets (AGE: same day, 1-2 bd late, 3+ late, not due, missing 1-5, missing >5) | SH `ageBucket`, `AGE`, fAge select | slot card label; Paperwork filter options (list on the overview) | in | TO counts same 158, l12 72, l3 26, m01 0, m25 8, m5 25 = old (guard runs the old viewOnfile per bucket) |
| Window 7 / 30 days | SH fWin | overview control and settings (viewer setting) | in | default 30 = old |
| RoadTex lanes toggle | SH fg checkbox | overview control and settings | in | default hidden = old (180 scope TOs) |
| Location filter (tiles follow it) | SH fLoc | site object (UNIS, ASMB, BMC, Summit, Tandem) and a new "Paperwork site" object for every other location: missing (with oldest bd), complete, on time, avg time, complete TO sets; links from every table | in | site rows equal (guard); BMC 14 missing oldest 20 bd, 61/75, 47/75 = old tiles with fLoc=BMC |
| Document filter (packing list / receipt) | SH fSlot | Paperwork filter "Packing list missing" / "Receipt missing"; site table Packing lists / Receipt sheets columns | partial: the headline tiles and completeness table are not recomputed for one document type (the per-site split columns give the same counts) | 9 / 30 TOs, old 9 / 30 |
| Search over TO, sites, document names, sources, dates | SH `hay`/`qOk` | core search + appended "Paperwork matches" (same every-word rule) | in | "Geneva POD" 11, "e-Vista" 28, "Barchemy" 12 TOs = old page (Playwright) |
| Missing action board (by site, per TO: missing, bd since truck moved, moved date, already on file, Gmail draft) | SH `viewMissing`; v2 `shPaperwork` missing | queue group Paperwork (one item per TO, ranked by bd), site/Paperwork-site object table (now with the Gmail draft column), overview Documents by TO "needs action" list, TO object | in (better: ranked queue, next step per site thread) | queue 33 TOs = old missing list (guard); BMC 14 rows, 14 missing = old group "BMC · 14 documents on 14 TOs" |
| Per-TO prepared Gmail drafts (drafts.json) | SH `D.drafts` link | TO object line "Gmail draft already prepared" | in | same drafts.json |
| Site request draft (one per site, never names another partner, ALWAYS_CC) | SH `draftUrl`, `reqBtn`; v2 `shDraftUrl` | site / Paperwork-site object and TO object: draft shown with Copy and "Open as a Gmail draft"; nothing is sent | in | subject + body equal for all 11 sites (guard) |
| Open thread link, first sent, follow-up count | SH `reqBtn` | site objects, overview Request column (Thread link + first sent + f/u, else "Draft request" to the site), settings contacts table | in (newer data) | uses state/super_highway/outreach.json (12/18 touches) instead of the board's older copy, so counts are newer (BMC 4 follow-ups vs the board's 2) |
| Follow-up rules (one thread per site, reply only, stop after 3 follow-ups) | outreach.json rules, RUNBOOK | follow-up reply draft per open thread (Copy), "follow-ups stopped" note at 3, rules text in settings | in (new: reply draft) | rules text copied from outreach.json |
| "I sent it" mark per site (who, when) | none | site objects, shared via OPS.store('superhighway') `req_<SITE>` | new | n/a |
| Document check badges (CKL, CKT) and reasons | SH `ckBadge`, `detail()` flags | slot cards, Document check list, chips in run/person tables | in | same flags from shw.json |
| BAD document queue | none (old: "Check flags") | queue group Paperwork, sev 58 | new | 14 TOs = board BAD flags (guard) |
| Correction / wrong-load email (Sam's structure) | SH `emailUrl`; v2 `shExcUrl` | TO object, per non-PASS flag: draft with Copy and Gmail draft link | in | copied verbatim |
| NetSuite IF / IR column | SH `nsCell`; v2 `shNs` | TO object lede, run/person/site tables | in (better) | board's 12/18 NetSuite read plus today's NetSuite IF/IR docs |
| Next step (ready, ties out, check flags, waiting, done, approved, held, pushed) | SH `pushCell`; v2 `shPushTxt` | TO lede, run/person tables | in | same states; "done" now says "chase the documents" when paperwork is still missing |
| NetSuite upload table (item, PM, spec, NS TO, shipper, receiver, delta, IF qty edit, IR qty, lot, post/hold, IF/IR dates and sources, holds) | SH `detail()` | TO object, "NetSuite vs paperwork" | in | same plan lines (TO3507: 1,176 / 1,176 / 1,176, 0%, IF in NetSuite IF7153, as on the old page) |
| Per-line document readings (NS TO / IF / IR, shipping record with WMS-export fallback, BOL, receiving record, ties out) | v2 `shDetail` recon table (`shRec`, `shVal`); SH `recCell`/`valCell` (still in the page code) | TO object, "What each document says, per line" (collapsed) | in | `recCell`/`valCell` copied by script (guard checks the lines); same recon.lines from shw.json |
| v2 "Approve for NetSuite: update IF/IR" (UPDATE kind) | v2 `shDetail` | none | dropped-with-reason | the newer SH page (12/18) removed it: differences go to an IA at the receiver, never an edit of a posted IF/IR |
| Documents by TO list (TO, lane, delivered, shipping record, receiving record, NetSuite and next step; newest first; archived hidden with a count; first 500) | SH `viewOnfile`; v2 `shPaperwork` | overview Paperwork section: with no filter, "Documents by TO (180 open)" with the 70 that need action first and the rest collapsed; with a Paperwork filter, every matching TO | in (was missing before the review) | open 180 = old 180 (guard + Playwright) |
| Documents by TO views: open, ready, flagged, pending, incomplete, archived, all | SH fSet; v2 SH.set | Paperwork filter (applies to queue, the overview list and every list) | in | open 180, flagged 46, incomplete 33, pending 47, archived 0, all 180 = old (guard runs the old viewOnfile); ready 4 vs old 5 (TO3508 is received in NetSuite 12/20, so nothing left to push; the guard allows only such drops) |
| Push approval (editors only, duplicate guard, cancel, values stored) | SH `approvePush`, `cancelPush` (artifact db pushes/<TO>) | TO object button; shared in OPS.store('superhighway') `push_<TO>` with who and when; cancel | partial | works in the browser (tested with a mock db: approve, shown "Approved · name, date", cancel). The Super Highway NetSuite push run reads the old artifact's db, not this store, and the auto-start (fire_trigger) is not ported |
| Bulk "Approve all that tie out" | SH `data-bulk` | overview Paperwork section | in | 5 tie-outs on the board; 4 still open in NetSuite today |
| Ready-to-push queue items | none (old: filter only) | client queue items (group Paperwork) from shared state, hidden once approved | new | 4 items |
| Pending view (booked or in transit: TO, lane, Owlery status and load, pickup, delivery, waiting on) | SH `viewPending` | overview table (collapsed under Documents by TO, open when the Paperwork filter is "Booked or in transit"); TO object explains it | in | 47 = old (guard runs the old viewPending) |
| Not tracked reasons (lane not tracked, outside window, not delivered) | v2 `shTruck` | TO object for TOs not on the board | in | same reasons |
| Completeness and timing by site (missing, avg time to receive h, complete, on time, PL, RC, request; NOTSITE excluded; alphabetical) | SH `viewComplete`; v2 `shBySite` | overview Paperwork table, site KPIs | in | every row and All sites equal (guard) |
| Sources and rules text | SH `viewSrc`; v2 rules details | settings object, copied by script from the page | in | text parsed from the page, not retyped |
| Rule constants (SLA, ALWAYS_CC, NOTSITE, thresholds, archive, ready rule) | SH code | settings object "Rules in the code" | in | read from the page text by the feed |
| Folders and document log links, source labels | SH `folders()`, `D.src` | settings object | in | same shw.json fields |
| IMD v1 paperwork links (EXT.docs) | core TO card | kept in the TO Paperwork section; the core card line now shows "x of y on file" and jumps to the section | in | same EXT.docs |
| v2 rule "not due until over 1 bd" | v2 `shCls` (open<=1) | not used: the Super Highway page's newer rule (open<1, 24 business hours, team 12/18) | dropped-with-reason | newer rule wins |
| Tabs, tab memory, light/dark button | SH tabs | none: one surface; the core follows the system theme | dropped-with-reason | Derek 12/20: no tabs |
| shw.json rows / lag / delivered arrays | in shw.json, not read by the current page | not used | dropped-with-reason | the page itself does not use them |
