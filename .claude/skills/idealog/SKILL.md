---
name: idealog
description: Adds an idea to Derek's improvement backlog. Trigger when a message starts with "/idealog" (or "/addidea") followed by an idea, e.g. "/idealog build X". Also trigger on "log this idea" or "add to the idea log". Not for editing, promoting or killing existing entries unless asked.
---

# /idealog

Derek types `/idealog <idea>`. Add the idea to the improvement backlog, confirm in one line. Capture only: no research, no building.

## Where the log lives
`improvement-backlog.md` (project file `claude/improvement-backlog.md`). Read it first, every time. Follow its own Setup section (focus areas A-H, name traps, writing rules, status key).

## Steps
1. **Parse.** Everything after `/idealog` is the idea. If empty, ask for the idea in one line. Don't ask anything else; guess and tag `[Inferred]`.
2. **Dedupe.** Scan Inbox and the Priority table. If it overlaps an existing entry, merge into that entry (add evidence and the date) instead of creating a new one. Say which.
3. **New entry.** Next number under `## Inbox`, above `### Also noted`. Format:
   - `### N. Title – added by Derek, <Mon D>`
   - **Goal:** one line.
   - **Source / Evidence:** Derek, <date> (/idealog): his words, quoted. Include any pasted context.
   - **Why it matters [Inferred]:** one to three terse lines. Link to related entries by #.
   - **Area:** from A-H. Outside A-H: say so, lower priority.
   - **What we know:** only what he said.
   - **Open questions:** 2-5, each prefixed `[Derek]`.
   - **First move:** one capture-only step.
4. **Priority table.** Add a row: `| N | Idea | Area letters | Impact [Inferred] | Effort [Inferred] | Inbox – added by Derek | Now (Days 0-30) / Next (Days 30-60) / Later [Inferred] |`
5. **Scan log.** Append: `- <Mon D>, 2026 (/idealog): Derek added #N (title). Overlap: <none / #x>. No evidence search.`
6. **Save.**
   - If the file is writable (Cowork, Claude Code): edit in place.
   - In claude.ai chat the project copy is read-only: write the updated file to /mnt/user-data/outputs/improvement-backlog.md, present it, and say once to replace the project copy.
7. **Reply** in two lines max: `Logged as #N: <title> (Area X, <Window>).` plus any merge or overlap note. No recap of the entry.

## Rules
- Terse fragments, house abbreviations bare, specific figures. No filler.
- Never search Granola/Slack/Gmail unless Derek asks.
- Don't promote, park or kill entries; Derek does that.
- Don't treat open POs, ETAs or plans in an idea as done or covered.
- Ideas clearly about tasks (not improvements) still get logged; note "task-like" in Why it matters.
