---
name: "workboard"
description: "Derek's Work Board workflow. Use on /workboard or when he dumps tasks or ideas, asks to sort or sync the board, or wants the weekly status draft."
---

# Work Board workflow

Board: https://claude.ai/artifact/2dNdFP3mFW77armVvU3vNJ (live database: tasks, ideas, docs inbox). Reference doc in the Organizer project: claude/work-board-workflow.md.
Feeds: Weeks work tracker Google Sheet (https://docs.google.com/spreadsheets/d/1atG_AMtDK8XLJ2nFsi2PHdHwNcrEsp88R8DShbd-ITo/edit), Organizer project improvement-backlog.md, Derek's Slack task list.

## Board model
- Areas: A Freight, B Warehousing, C TMS, D NetSuite, E Cross-border, F Run readiness, G Automation, H Team, X Other
- Task fields: title, area, pri (1-3), eff (S=1h, M=3h, L=6h), due, st (todo, doing, waiting, blocked, parked, done), next, note, docs, del (Delegate? flag for Sam), prop (true = Claude-proposed, shown with ~)
- Idea fields: title, area, impact H/M/L, effort S/M/L, win Now/Next/Later, st (inbox, scoping, active, parked, done, killed), goal, why, qs, first
- Read and write rows with ArtifactData against the board URL (collections: tasks, ideas, inbox). Never republish the page to change data.

## Steps
1. Capture: Derek dumps anything (task, idea, link, note, file). He never sorts by hand.
2. Sort: for each dumped item set area, effort, priority and due date. Mark proposals prop=true. Add a next step. Tasks go to tasks; ideas go to ideas (status inbox). State assumptions in one line.
3. Sync (on request or daily): pull new Weeks tracker rows, Slack task-list items and new improvement-backlog entries into the board. Dedupe by title before adding. Never recreate a task already present.
4. Review: Derek confirms or edits every ~ item in the Review tab. Flag any proposed item unconfirmed for more than 24h.
5. Execute: Derek works Focus top-down, uses Start timer and Log minutes. Blocked or waiting items carry a follow-up date.
6. Ideas to tasks: Start on an idea creates a task carrying goal, open questions and first move.
7. Docs: files attached to a task are context. Read them when asked to work that task.
8. Delegate: weekly, list tasks flagged Delegate? and propose handoff to Sam White.
9. Close: statusPatch to done records doneAt and time to done automatically.
10. Weekly (Friday): draft the status update from Done and Focus in Derek's format: Updates grouped by business line with nested sub-bullets, then Last week's WIG and This Week's WIG. Terse fragments, house abbreviations bare, quantified.

## KPIs
- Overdue count: target 0
- Proposed (~) items unconfirmed over 24h: target 0
- Aging 7d+ on board: trending down
- Avg time to done: trending down
- Due-this-week completion: 85%+
- Logged vs estimated hours by area
- Share of Delegate? tasks actually handed to Sam

## Rules
- Replies lead with the answer, no recap, extras one line at most.
- Never count anything as shipped or received; Derek says when something has.
- Run-specific data lives in the dashboards, not memory.
- OTIF dashboard (https://claude.ai/artifact/BTHXaTha2T4wqWrq4ZaaLB) can be linked as a card; not done yet.

## Automation candidates (not built)
- Daily scheduled sync (step 3)
- Monday status draft (step 10)
- Folder watch that matches dropped docs to tasks (needs a connected folder)