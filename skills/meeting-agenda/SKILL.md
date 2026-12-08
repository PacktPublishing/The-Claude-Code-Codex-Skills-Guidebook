---
name: meeting-agenda
description: "Turns a meeting agenda into a one- or two-page work document. Three formats: A (recurring check-in, table-centered, 1 page), B (heavy decision meeting, 2-page pre-read), C (negotiation with an outside organization present). Forces options and a decision method for every decision item, and an owner and deadline for every next action. Use for \"make a meeting agenda\", \"prepare meeting material\", \"agenda for next week's kickoff\", \"prepare negotiation notes\". Output is Markdown; docx or PDF conversion is a separate next step."
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
  argument-hint: "<meeting purpose or notes> [A|B|C]"
---

# meeting-agenda

Turns a meeting agenda into **a 1-2 page document where decisions and actions are visible at a glance**.

## Four principles

1. **Attach options and a decision method to every decision item.** An item that only says "discuss" does not end in the meeting.
2. **A next action needs one owner and a deadline to count as an action.** If either is missing, it does not go in the table.
3. **The body holds only the minimum needed to decide.** Evidence and details go to an appendix.
4. **No em dashes or middle dots.** Use colons, commas, and line breaks instead. (This is the author's house style; drop the rule and its check below if you do not want it.)

## Procedure

### 1. Ask three questions (skip what you already know)

| Question | Why it decides the format |
|---|---|
| Who attends: only our team, or is an outside organization present? | Outside attendees -> format C |
| Is there a decision to finish in the meeting, and how heavy is it? | Light -> A; a contract or change of direction -> B |
| Recurring meeting or first meeting? | Recurring -> the first section reviews last meeting's actions |

### 2. Pick the format

| Format | Situation | Length | Template |
|---|---|---|---|
| A, table-centered | Recurring check-in, progress review, 15-60 minutes | 1-page body | `templates/agenda-A.md` |
| B, briefing | Heavy decisions such as contract terms or a change of direction; assumes a pre-read | 2-page body | `templates/agenda-B.md` |
| C, external negotiation | A client, partner, or publisher sits at the table | Speaking order first, no page limit | `templates/agenda-C.md` |

### 3. Fill in the template

The shared skeleton is four blocks: status, background, decisions needed, next actions. Order and wording differ by format.

**Rules for format C only** (the other organization reads this document)

- List attendees by real name and title. Do not write roles like "the person in charge".
- Give internal terms (project code names, framework names) a one-line explanation on first use.
- **Do not include a "Recommendation" column** in the decision table. Keep the document at options and make your proposal out loud in the meeting. A written recommendation in front of the other party narrows your room to negotiate.
- No open-questions section. Fold those into the decision table.
- Work the schedule table back from **the other party's final date (launch, opening)**, not from your delivery date.
- Order the body the way you will speak in the meeting. Put detailed tables (schedule, scope, comparison) where you will talk about them, not in an appendix.

### 4. Check

After saving, check the following. Fix anything that fails.

```bash
# Zero banned punctuation (em dash, middle dot)
grep -nP "[\x{2014}\x{00B7}]" agenda.md

# No undecided entries in the next-actions table
grep -niE "TBD|TBC|undecided" agenda.md
```

- Does every decision item have at least two options?
- Does every next-action row have one owner and a date?
- For A and B, does the page count stay within the limit after conversion to docx or PDF? If not, cut quotations and move reference material to the appendix.

### 5. Hand off

The output is Markdown. If a distribution format is needed, pass it on:

- docx: ask your agent's Word/docx skill to "convert this Markdown to docx, keeping table formatting".
- Google Docs: pasting the Markdown keeps the tables.

## Conventions

- File name: `<MMDD>-<topic>-agenda.md` (for example `1007-q4-budget-agenda.md`)
- Document header: `<Project name> / YYYY-MM-DD meeting agenda`
- Follow your house style for book, course, and series titles.
