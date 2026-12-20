# PRE Ops vs IMD v1, IMD v2 and Super Highway: feature parity (12/20)

The rule: an old page is retired only when every row it owns is "in" here and checked against it on the same day's data.

| Feature (owner page) | PRE Ops v1 | Where it lands |
|---|---|---|
| Run list, build and drop-dead dates (v1/v2 Summary) | in | Network overview, run object |
| TO status from NetSuite, IF/IR docs (v1/v2) | in | TO object |
| Owlery load, pickup and drop times (v1/v2 Trucks) | in, read-only | TO object |
| UNIS / Summit ship signals (v1) | in | TO object |
| Dock plan, pallets in/out by site and day (v1/v2 Warehouses) | in | Site object |
| TO owners table (v1/v2) | in | Overview, person object |
| IF/IR close-out backlog (Close-Out Tracker) | in | Queue, TO object |
| Raw materials coverage incl. co-man on-hand and warehouse inventory (v1/v2 Raw materials) | partial: plan vs TO lines only | Run object |
| Manual truck status overrides and edits, saved (v1/v2 tcedit, MAN) | missing | TO and run objects |
| Truck tab: problem loads, broker, rides, split TOs, dock timing (v1/v2 Trucks) | missing | Queue + run object |
| Warehouse capacity calculator (cap, min hold, days, FC warehouse) (v1/v2) | missing | Site object |
| UNIS forecast, logistics forecast, pallet cost $10.50, forecast accuracy (v2 UNISFC, Warehouse Forecast) | missing | Site object |
| Scorecard: OTIF to SLA, inbound on time, by carrier (v1/v2 Scorecard) | missing | Run object, overview |
| Logistics checklist per co-man (TH, ASMB...) with ticks (v1/v2 Logistics) | missing | Run object |
| Plan drop box: drop Paul's plan .xlsx, preview new run board (v1/v2 Home, engine-exit) | missing | Overview |
| Encrypted per-run boards (v1 x/*.json) | missing | Run object |
| Shipments categories: FG to fulfillment centers, FG to retail, POs, Live/Archived (v2) | missing | Filters on every object |
| IF/IR posting lag, all four areas (v2 Summary) | missing | Overview |
| Mail events from receivers/carriers (v1/v2 MAILEV) | missing | TO object |
| Rules, Audit, Backend tabs (v1/v2) | missing | Settings drawer (Derek only) |
| Super Highway paperwork slots per TO (BOL, POD, COA...), completeness, aging | partial: links only | TO object, queue |
| Super Highway push/pull checklist, CC rules, follow-up drafts | missing | TO object actions |
| Super Highway rules and document sources | missing | Settings drawer |
| New: one queue across all sources, cross-links, global search, owner/site filters | in (not in any old page) | — |

Count: 8 in, 2 partial, 15 missing (plus the new queue/search). Rough coverage: about a third of the old pages' features.
