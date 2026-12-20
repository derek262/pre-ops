# Inventory Movement Dashboard: restore point before the global view / filtering rework (Derek 12/9 17:34)

Derek is about to change the whole global view and the way the dashboard is filtered. If it does not work out, he reverts to this point with no significant regression and no lost data.

## The restore point
- Live dashboard https://claude.ai/artifact/BTHXaTha2T4wqWrq4ZaaLB at **seq 115, version 1796855638-e928** (12/9 5:34pm ET). Everything Derek approved through 12/9 is in it: Logistics tab and boards, plan drop box, Summary tiles, brokers, Geneva, Epogee, dock caps, Freight forecast, co-man colours and build-date order, Summary returns to global, run-level archive (finished runs), dock plan paging, tight runs table.
- Full copy of every file (index.html, lg/engine-exit.html, the 7 encrypted boards under x/, the guard and the restore script): private artifact https://claude.ai/artifact/22Z3BTJVVmWPHu7eZGrQBh ("Inventory Movement Dashboard · restore point 12/9 (seq 115)"). It opens without its database, which is expected: it is a file store, not a working dashboard.
- Second copy of the page: PRE project doc claude/restore_points/dashboard_2026-12-09_seq115.html.
- sha256 (first 16): index.html 5fa5958ddba4ee2b · lg/engine-exit.html 1b2b3e9f0846bcc3 · x/46fc… af94f028973353cc · x/6c79… fbd13f61f223526a · x/87ad… 05b51687ab174872 · x/8c8a… b050d263e928ff7e · x/f6c3… ff9ec23fff27cd7f · x/fa3a… 0089724f2b387315 · x/fa6c… 4b27942fd16fa177.
- Guard at the restore point: claude/dashboard_guard.py as of 12/9 5:34pm (also build/dashboard_guard.py.txt in the restore artifact).

## Database (not part of any file; the rework must not touch it)
The dashboard's db survives any republish. The rework must not write to or delete these:
- `truckStatus` (manual truck statuses): TO5166 delivered (12/7), TO5302 planned (12/9), TO5305 delivered (12/8).
- `runChecklist`: LT5179 · 12/14 to, dn, note, book, apt all done (12/7).
- `lg/index` (version 1, 12/8 00:29): the key and list for the 7 encrypted Truck Execution Boards. If it is lost, the boards in x/ cannot be opened. Never rewrite it during the rework.

## How to revert (any session)
1. Fresh read of the live dashboard (read_file paths ["index.html"]) = current.html, and list_files.
2. Get restore.html: read_file index.html from the restore artifact (22Z3BTJVVmWPHu7eZGrQBh), or project_read claude/restore_points/dashboard_2026-12-09_seq115.html.
3. `python3 dashboard_restore.py restore.html current.html out.html` (claude/dashboard_restore.py). It keeps the restore point's page and copies today's data into it (RULES, NS, NSASOF, NSD, DOCK, EXT, RMLAG, TRK, OWLAPI, GENEVA, BASE, SNAP, HIST, PLANNED, RUNLOG, MAILEV, CAPS, CLOSED, UMW forecast), so no refresh since 12/9 is lost. Tested: restore point onto itself = byte-identical; the seq 112 engine with seq 115 data loads with no page errors.
4. Run the restore point's guard (build/dashboard_guard.py.txt from the restore artifact) on out.html with --files, then the Playwright checks (every tab, global and a run view, no NaN/undefined, no overflow at 400px).
5. publish_files on the live dashboard, mode patch, base_version = the live version, shared_live org, files: index.html = out.html. If the rework added, renamed or removed served files, put the restore point's files back too (lg/engine-exit.html, x/*.json) and list any new files in `remove`.
6. Put back claude/dashboard_guard.py from the restore artifact (the rework's guard may check things the old page does not have), and any build/*.py.txt patch scripts the rework changed.
7. Post one row in the change log thread (C0BFCTWP60P, ts 1796406489.989659): "Reverted to the 12/9 restore point (seq 115)".

## Rules while the rework is in progress
- Daily refresh, the 1:30pm Owlery check-in and the Monday forecast keep running on whatever is live. They swap data blocks and run the guard; if the rework changes a block name or removes something the guard checks, they will refuse to publish and push an alert. That is the intended safety: update the guard in the same publish as the rework, never by turning a check off quietly.
- Keep these block names unchanged (the scheduled tasks and dashboard_restore.py depend on them): NS, NSASOF, NSD, DOCK, EXT, RMLAG, TRK, OWLAPI, GENEVA, BASE, SNAP, RULES, UMW/UMWCSS, and the LG/HOME blocks.
- Publish in patch mode only (keeps x/ and lg/ files).
