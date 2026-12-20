---
name: "hershey"
description: "Use when Derek types /hershey or asks about Hershey (Hershey's Ice Cream, Hershey Creamery, Cameron St, Middletown, Tim Ryan, Tabitha, Hershey POs 1480xx, TO3289/TO3290, TC/CD pints) to load the Hershey context and pull the right live sources."
---

# /hershey: Hershey context router

Usage: `/hershey <question or topic>` · `/hershey refresh` (rebuild Active State) · `/hershey` alone (5-line status brief).

## Step 1: Load the base context
1. If the session is attached to the **CoMans** project, `project_read` `claude/hershey-context.md`. That is the full context pack (10 sections plus Conflicts, Gaps, Sources).
2. If it isn't available, use the Core facts at the bottom and say in one line that the full file wasn't reachable.
3. Do not re-read sources the file already covers unless the router below says the topic is time-sensitive.
4. The Hershey Handoff Document (Drive id `13gsfAMmU4ZifC82wZqMVRFPcapmZJQHl6Afit3Bibc8`, Alex Slusher, as of 10/21) is a dated secondary source. The pack wins where they differ.

## Step 2: Route the question
Match Derek's words to a section, then refresh only the live sources listed for it. Static = answer from the file. Live = file + refresh.

| If he mentions | Section | Type | Refresh from |
|---|---|---|---|
| who, contact, Tim, Tabitha, Zach, Mike Mescan, Nic, escalate, weekly sync, ownership, FLI, Alex handoff | 1 Relationship | Static | Gmail (from/to hersheyicecream.com) only if the person is new |
| PO, PO#, delivery ref, appointment, lead time, drop-dead date, 5-week lock, exceptions, TO prep, broker email, truck plan | 2 PO and truck workflow | Static + check | Gmail "David / Hershey" threads; Slack #david-sct, #material-movements |
| run, schedule, CD, TC, VB, VAN, TPB, BOM, alternates, lot, repack, label, version number, shrink bundle, pallet 10x15, last production day | 3 Production cycle | Live | Gmail (Tim's run and repack recaps), Slack #david-sct, NetSuite BOM records (TC BOM id 11442) |
| origin, UNIS, Summit, Murphy, Epogee, EPG, Denali, flake, LT#, direct vs warehouse routing | 4 Inbound lanes | Live | NetSuite TOs to "Hershey's Ice Cream" and "Hershey's Ice Cream - Cameron"; Slack #material-movements; Owlery [system record] |
| receipt, month-end, SHMP, short, damage, photos, SLA, holiday, closure, UOM, item master, invoice | 5 Receiving and paperwork | Live | Gmail (Tabitha threads), Slack #david-sct, NetSuite IR/IF status |
| inventory, split alignment, CoreX, TC capacity, TGT, COA release, repack dates | 6 Inventory and capacity | Live | Slack #david-sct (split alignment posts), NetSuite TO3289/TO3290 and Core X TOs |
| quality, COA, hold, CAPA, version mixup, retains, sensory | 7 Quality | Static | Drive RM COA folder `1huvrrNIA0rnmx7REA84pT54NeZftVx2p` only if asked for status |
| price, tolling, repack rate, contract, second filler, 2027, acquisition | 8 Commercial | Static, **internal only** | none; never pull outward |
| open, this week, what's due, status, a PO/TO/LT number, trucks in transit | 9 Active state | **Always live** | NetSuite (SuiteQL, destination location like %hershey% plus named TOs), Slack, Owlery [system record], Gmail |
| Convoy, Owlery, dashboard, tracker, automation, skill | 10 Tools | Static | none |

If the question spans sections, combine them. If ambiguous between two, pick the likelier and say so in one line. Don't ask.

## Step 3: Rules (always)
- **Confidential:** sections 8 and the "Confidential background" block (pricing, second filler, 2027 capacity, the 237k TC floor, acquisition, finance-channel content) are internal. Never put them in anything drafted for or shared with Hershey, and never quote INTERNAL threads outward.
- **Never count anything as shipped or received** until Derek says so. Open POs, ETAs, tenders and Owlery Delivered Dates are risk, not coverage. Report NetSuite IF/IR/status as record status only.
- **TO prep:** prepare TOs for Derek's review first; do not post to NetSuite until he approves. Check the to-process / to-netsuite-uploader skills for field rules.
- **PO # on every BOL and appointment email.** Hershey PO # is the Owlery delivery ref. Required PO date = drop-dead date. Split loads use -1/-2.
- **Hershey contact etiquette:** Tim Ryan is primary; keep him informed; never send unannounced trucks. Emails Derek sends are flowing prose, no bullets.
- Tag sources: Owlery/Convoy output = [system record]; Granola and the Handoff Doc = dated plans, tag [confirm current status] unless a newer source confirms.
- When a live source contradicts the file, lead with the newer fact, flag the conflict in one line, and offer to update `claude/hershey-context.md`. Don't silently rewrite it.
- NetSuite through the MCP connector only; read-only unless Derek asks for an edit.
- Answer style: lead with the answer, no recap of steps, extras get at most one line.

## /hershey refresh
Re-pull section 9: NetSuite TOs to/from Hershey locations (open and last 90 days), IF/IR gaps, open POs, Convoy/Owlery state, open email asks from Tim/Tabitha. Show the diff vs the file, and write the updated section back to the project doc only after Derek confirms. Note any PO numbers that appear in Slack/email but not NetSuite (e.g. PO 148022 as of 11/3).

## Core facts (fallback if the project file isn't reachable)
- Hershey Creamery Co., Harrisburg PA: frozen-dessert pint co-man (TC, CD, VB). No signed manufacturing agreement. David supplies all RM and packaging; Hershey issues a PO per delivery; David books TO in NetSuite and Owlery; a broker delivers.
- Sites: Cameron St (CMS) 301 S Cameron St, Harrisburg PA 17101 (production, RM and packaging receiving); Middletown (MDT) 1200 AIP Dr, Middletown PA 17057 (repack, mastercases, FG pickups). NS locations "Hershey's Ice Cream" and "Hershey's Ice Cream - Cameron".
- Contacts: Tim Ryan, VP Operations (primary); Tabitha Connelly, Supply Chain Manager (inbound, receipts, COAs); Zach Waite (escalation, terms); Mike Dubesky, Director of Distribution (repack, FG pickups, invoices); Mike Mescan (CMS appointments, x4268); Nic Strohecker (MDT appointments, x4151). Weekly sync Wed 2:00-2:30pm ET.
- Holiday closures: closed 11/26, 11/27 (last day 11/25, back 11/30); plant shutdown 12/11 (back 12/14); shutdown 12/19-1/3 (back 1/4); also closed 12/24, 12/25, 12/31, 1/1. Last production day of 2026: 12/16.
- Pallet: 10x15, 150 cases, 1,200 pints, ~1,075 lb; 26 per truck, 28 pinwheeled (receiver OK), 30 turned. Reefers precooled to -20F; dock-high trucks only.
- Repack lag ~17 days (10 COA + 7 repack); tooling install ~11/4 targeted. TC only produced at Hershey.
- FLI takes over from PO 148022 (delivery 11/18); trucks before that were already in NetSuite as of 10/26.