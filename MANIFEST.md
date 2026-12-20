# MANIFEST

Decision per artifact: **port** (becomes code in `apps/`), **archive** (HTML kept under `archive/artifacts/`, not ported), **excluded** (out of scope per Derek 12/20).

Counts from the artifact list read 12/20 (125 listed): port 36, archive 70, excluded 19. Skills (33) are already in `.claude/skills/`. Scheduled tasks are in `tasks/`.

## Layout target
- `apps/<product>/` logic + template per product (inventory-movement, super-highway, unis, close-out, work-board, pre-boards, workflows)
- `shared/` one NetSuite, Owlery and Drive pull used by every app
- `state/` run data only; `tasks/` task prompts; `pre/` imported project docs (read-only source)

| Artifact | id | Decision | Target | Note |
|---|---|---|---|---|
| TO Paperwork Board | `6e62b4ae` | port | apps/super-highway/ | TO Paperwork Board: PRIORITY |
| Q1 2027 freight network map | `ca7c3bf9` | excluded | - | Q1 2027 freight (excluded) |
| Q1 2027 FTL and LTL lane map | `cea80df9` | excluded | - | Q1 2027 freight (excluded) |
| How a David bar gets to the shelf | `ebbfc8f2` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Inventory Movement Dashboard | `54a6e8ec` | port | apps/inventory-movement/ | v1 live page: PRIORITY |
| David–Broker Service Commitment Memorandum – Q1 2027 | `4ad9f50e` | excluded | - | Q1 2027 freight (excluded) |
| UNIS item labels: deep dive | `09510966` | excluded | - | UNIS item label docs (excluded) |
| SKU naming analysis | `719005fa` | excluded | - | UNIS item label docs (excluded) |
| Arrive Q1 2027 meeting book | `d3c99e20` | excluded | - | Q1 2027 freight (excluded) |
| Data | `6479a84a` | excluded | - | Data 6479a84a (excluded) |
| EPG to UNIS freight savings | `0101b51f` | excluded | - | EPG to UNIS freight savings (excluded) |
| UNIS item label standard | `9d6d7168` | excluded | - | UNIS item label docs (excluded) |
| Work Board | `0d2d3dc1` | port | apps/work-board/ | Work Board |
| Production Run Tandem 10/15 — David Protein | `38cfcca8` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| ONT 11.09 Anjou Re-Source: Handoff to Paul | `3e531e47` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Run & Warehouse Flow | `0b95107e` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| UNIS communication scorecard | `52c167b5` | port | apps/unis/ | communication scorecard |
| Inventory Movement Dashboard · v2 | `66dda2e6` | port | apps/inventory-movement-v2/ | already in repo (dashboards/inventory-movement-v2) |
| UNIS Issue Communication SOP | `04c004e5` | port | apps/unis/ | Issue Communication SOP to markdown |
| UNIS request mapper | `74dfa850` | port | apps/unis/ | request mapper |
| Accounting meeting guide: logistics inputs | `0a1ce41f` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Freight forecasting playbook v1 | `cc6a2360` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Owlery Onsite Recap — Dec 8, 2026 | `e4f2d28e` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| UNIS inbound forecast miss, week of Dec 7 | `a5b14569` | port | apps/unis/ | inbound forecast miss |
| PRE run handover | `b6fcca84` | port | apps/pre/ | PRE run handover doc to markdown |
| Inventory Movement Dashboard handover | `3ea010a5` | port | apps/inventory-movement/ | handover doc to markdown |
| Q1 2027 Bid Desk | `eb43e9bf` | excluded | - | Q1 2027 freight (excluded) |
| Inventory Movement Dashboard · Shipments preview | `88ee973b` | port | apps/inventory-movement/ | Shipments preview, folds into IMD |
| Agentic Logistics Team — Operating Plan | `14290a35` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Summary page: 5 ways to classify inventory movements | `108f018c` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Document Quality Loop | `08efed87` | excluded | - | Document Quality Loop (excluded) |
| Inventory Movement Dashboard · restore point 12/9 (seq 115) | `0850a054` | port | apps/inventory-movement/ | restore point 12/9, keep as test fixture |
| Freight Partner Requirements One-Pager | `8009f993` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| David Protein SOP Register for Owlery | `8b22b7b1` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Owlery Decision Inventory: what we decide on Owlery data every day | `06f8fec9` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Broker Service Grading — Method and Data Sources | `81eacc7b` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Owlery x David Protein Onsite Agenda / Tue Dec 8 | `a7afbc38` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| NetSuite Super Highway: Design Spec | `157b4658` | port | apps/super-highway/ | Design Spec to markdown |
| NetSuite IF/IR Script, WMS Mapping, Intended-Order Field | `b155949a` | port | apps/super-highway/ | IF/IR script doc to markdown |
| UNIS month view · Warehouses tab preview | `83a2faea` | port | apps/unis/ | Warehouses tab preview |
| UNIS Month View | `8a4e1e9e` | port | apps/unis/ | UNIS Month View: PRIORITY |
| UNIS This Week | `bc5a6909` | port | apps/unis/ | UNIS This Week: PRIORITY |
| Truck Execution Board · ANJ exit | `641142a7` | port | apps/pre-boards/ | ANJ exit board |
| Truck Execution Board | `7b2d045d` | port | apps/pre-boards/ | Truck Execution Board |
| Truck Execution Board · ONT exit | `9477645a` | port | apps/pre-boards/ | ONT exit board |
| ASMB 12/21 + 12/28 Truck Execution Board | `afee7067` | port | apps/pre-boards/ | ASMB 12/21+12/28 board |
| Partner Paperwork SOP: Packing Lists and Receipt Sheets | `af91aec8` | port | apps/super-highway/ | Partner Paperwork SOP to markdown |
| ASMB inbound notice: LT5180 + LT5136/LT5137 | `53cb5e19` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| HS 12/7 — Hershey's Ice Cream inbound notice | `9a55c41e` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| HS 12/7 Truck Execution Board | `81e97728` | port | apps/pre-boards/ | HS 12/7 board |
| David / Turkey Hill – THPO 483658 and 483659 next steps (email draft) | `ba6d09c9` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| LT5099, LT5100 — Turkey Hill inbound notice | `049e6304` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Truck Execution Board · TH LT5099/LT5100 | `dca301df` | port | apps/pre-boards/ | TH LT5099/5100 board |
| Truck Execution Board | `6ee09861` | port | apps/pre-boards/ | Truck Execution Board (earlier) |
| Framework | `0a0e435f` | excluded | - | Framework (excluded) |
| Q1 2027 Bid Send Checklist | `06fd55e0` | excluded | - | Q1 2027 freight (excluded) |
| IDM 12/14 Truck Execution Board | `8f7d462e` | port | apps/pre-boards/ | IDM 12/14 board |
| Reefer Pallet Count: 30 vs 26 — Math & Open Items | `5ce475cb` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Truck Plan Board | `b68b881e` | port | apps/pre-boards/ | Truck Plan Board |
| Dock Appointment Board | `5aa28345` | port | apps/pre-boards/ | Dock Appointment Board |
| Idaho Milk Workflow | `2fb2ffbf` | port | apps/workflows/ | Idaho Milk Workflow |
| LT5135 + LT5179 Assemblers inbound notice (draft, not sent) | `09b76f06` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Order Approvals: Builder Handoff (Copy) | `4946fcc4` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| RCA: BMC Drop-Trailer Program Failure (Steve / Geneva) | `c1f9314f` | excluded | - | Geneva RCA (excluded) |
| TO Close-Out Tracker | `8d0c6bf6` | port | apps/close-out/ | TO Close-Out Tracker: PRIORITY |
| Production Run Board (Copy) | `26e6fdca` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Geneva Repack Loop | `6f2aab43` | excluded | - | Geneva Repack Loop (excluded) |
| Handoff: ASMB 11/23 + 11/30 inbound email and schedule | `e5b35bf5` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Item Onboarding RACI | `aa6b4cc9` | port | apps/workflows/ | Item Onboarding RACI to markdown |
| Geneva Partnership — ASMB↔BMC Shuttle Program | `15769041` | excluded | - | Geneva (excluded) |
| My Role Goal: Process Design & Optimization | `1915a675` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Assemblers Insurance Survey: Question Log (Medici Brands Stock & Cargo) | `c84d5cd0` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Freight RFP Workflow | `581eda0b` | excluded | - | Freight RFP workflow, Q1 freight (excluded) |
| Shipment Photo Requirements — V2 | `91ffdd65` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Owlery Auto Quote & Tender: Planning Workflow Setup | `93c493d2` | excluded | - | Owlery Auto Quote & Tender (excluded) |
| Medici Brands — Freight Partner Requirements | `0a878698` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Vendor Outbound Load Photo SOP | `68d21472` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| OTIF Production Readiness Dashboard | `63a26a1c` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Turkey Hill Knowledge Base | `dc41d2df` | port | apps/workflows/ | Turkey Hill KB to markdown |
| Project UNUM — Handoff & Archive Summary | `7841c1d2` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| ASMB → BMC → Summit: Geneva Handoff | `3793b05e` | excluded | - | Geneva (excluded) |
| BMC Workflow: ASMB → BMC → Summit/Costco | `2475548a` | port | apps/workflows/ | BMC Workflow doc to markdown |
| Slack Digest Bot — Build Handoff | `5aff98fc` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| UNIS Undigested TOs | `c9d922f6` | port | apps/unis/ | Undigested TOs (copy on disk: other/unis_undigested.html) |
| LT4940 handoff — inbound POs and TOs for the OTIF dashboard | `456d01c4` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| OTIF dashboard: feature inventory to review | `79e3eebd` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| OTIF dashboard: Claude Code handoff and daily NetSuite feed prompt | `5633bbc4` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Run & Warehouse Flow | `57399cd0` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| UNIS Inbound SLA | `6ba43c84` | port | apps/unis/ | Inbound SLA |
| Production Readiness | `314540cb` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Production Run LT2116 — David Protein | `50d81f89` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Production Run LT4621 | `89613e98` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Run Execution Template | `4c6e24a1` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Production Run LT4616 — David Protein | `90e80589` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Production Run LT4618 — David Protein | `9081c50d` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Production Run LT4557 — David Protein | `45ce0928` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| TO Run Data Flow | `ec6b71df` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| TO Run Readiness | `2c09ba74` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Production Run LT4556 — David Protein | `35cf7ec4` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| TO Upload Policy | `0c7bfe25` | port | apps/workflows/ | TO Upload Policy to markdown |
| LT4557 Sourcing Readiness | `1eed6629` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Production Run LT4346 — David Protein | `4935f8c8` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Production Run LT4347 — David Protein | `ee7465ec` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Jonathan PTO handoff, Dec 14 to 18 | `54caff54` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Freight Variance Dashboard | `2d1cc750` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| IF/IR Posting Lag | `baedf37f` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| UNIS Daily QA | `d783ee5f` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Production Run Board | `b48b1585` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Order Approvals: Builder Handoff | `f2ddde57` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| UNIS Cookbook | `b8a93327` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Costco VP12 Outbound | `f6541cbf` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Medici SCT Network | `8890df18` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| UNIS sync tracker | `159cabc3` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Procurement Dashboard | `971a0b68` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| OTIF Dashboard | `ee9bd244` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Retailer-Related Expenses: P&L Glossary | `1cc758b3` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Retail Supply Chain 2026 | `8416638d` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Order Approvals | `ad9490f2` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Medici Competency Framework | `b236e25f` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| The FLIwheel | `a24b8343` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| David Protein Product Hub | `77dfc30f` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| Phase 2 Integrations | `bb0e1d17` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| LT4031 Run Record | `d5064d37` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| RXO Review Dashboard | `632fd33a` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |
| RXO 30-Day Onboarding Review: Meeting Brief | `315512d9` | archive | archive/artifacts/ | not in the priority set; export HTML to archive, no port |

Not yet listed: artifacts beyond the first page of the list (about 0 more); they default to archive.

## Export status (2026-12-20)
Exported by script, sha256-verified where the artifact is file-based: super-highway, inventory-movement-v1 (page, engine-exit, 8 build scripts, 11 encrypted boards; geneva_apply excluded), closeout-tracker, work-board. unis-month-view and unis-this-week are Data-type artifacts: page + datasets saved from their database (no sha256 available). IMD v2 already in dashboards/inventory-movement-v2/.
