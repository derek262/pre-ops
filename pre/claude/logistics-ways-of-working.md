---
name: "logistics-ways-of-working"
description: "Log a logistics way of working. Trigger on /wow followed by the practice, or 'log this way of working'. Not for ideas (use idealog)."
---

# Logistics Ways of Working

Logs a way of working (a standing rule, habit, cadence or handoff norm for the logistics team) into the project doc `claude/logistics-ways-of-working.md`.

## Trigger
`/wow <way of working>` or "log this way of working". Ideas for future improvement go to `idealog`, not here. A way of working is how the team operates now or should operate by default.

## Steps
1. `project_read` `claude/logistics-ways-of-working.md`. Read Setup, Entry template and Log first.
2. Check the Log for overlap. If a close match exists, say so in one line and still log, noting `Overlap: #N`.
3. Append a new numbered entry at the end of the Log using the Entry template. Next number = highest existing + 1. Remove the `(none yet)` placeholder on first entry.
   - Title: short noun phrase.
   - Way of working: the rule in one line, from Derek's words.
   - Applies to / Why / Area (A-H) / Owner: fill what Derek said. Infer Area and tag `[Inferred]`. Default Owner Derek.
   - KPI: only if Derek named one or one is obvious. Otherwise `[Derek] KPI?` as an open question.
   - Status: Proposed. Set Adopted only if Derek says it is already standing practice.
   - Open questions: max 3, each tagged `[Derek]`.
4. `project_write` the full updated doc back to the same path. Never delete or reorder existing entries.
5. Add a one-line dated note under the Log (`- Nov 3, 2026 (/wow): added #N`).
6. Reply in one or two lines: entry number, title, area, status, and any open `[Derek]` question. No recap.

## Rules
- No research unless Derek asks. Capture only.
- Terse fragments, house abbreviations bare (FL, UNIS, ASMB, BMC, FEI, TO, IF/IR), quantified where possible.
- Open POs and vendor ETAs are risk, never coverage.
- When Derek corrects an entry, supersede the old text in place rather than appending.
- Statuses: Proposed / Adopted / Superseded / Retired, each with date and one-line reason on change.