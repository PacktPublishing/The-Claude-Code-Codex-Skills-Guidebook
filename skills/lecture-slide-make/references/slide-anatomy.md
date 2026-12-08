# Slide anatomy

The names and sizes of the elements that make up one slide, the skeleton of the whole deck, and the copy rules, in one place. A glossary so the generator and the reviewer use the same names.

## Components by zone

### Header zone

| No. | Name | What it is | Type level | Verdict |
|---|---|---|---|---|
| 1 | Kicker / eyebrow | Small label above the title: section name, chapter number | | **Dropped**. The slide title does that job |
| 1 | Running head | A kicker repeated across the deck, like a book's running head | | **Dropped** |
| 2 | Headline / slide title | The largest text on the slide. A short noun phrase ("Learning goals") | title 36 | Adopted |
| 2 | Action title / governing message | The consulting-deck habit of writing the title as a conclusion sentence | | **Not adopted**. Conflicts with the note-form principle |
| 3 | Subhead | A short noun phrase supplementing the title | heading 20 | Off by default; only where needed |

### Body zone

| No. | Name | What it is | Type level |
|---|---|---|---|
| 4 | Lead-in | A summary noun phrase between title and bullets ("3 core principles") | heading 20 |
| 4 | Body / bullets | The content. ▪ square bullets, note form | body 16 |
| 4 | Heading | Divides blocks inside the body. Always larger than the body it heads | heading 20 |
| 5 | Section / column label | Head of a table, column, or area ("Before / After") | label 18 |
| 5 | Callout | A box pulled out of the body for emphasis. One per slide | title label 18, content body 16 |
| 6 | Caption | Explanation under images and charts. Tags and slot names use this level too | caption 14 |
| 6 | Data label | A value placed directly on a chart bar. Preferred over legends | caption 14 |
| 7 | Source line / footnote | Sources and caveats. One line at the very bottom | chrome 12 |

### Footer zone (chrome)

Grouped as chrome because it is the frame, not the content.

| No. | Name | What it is | Type level |
|---|---|---|---|
| 8 | Footer | A band repeated at the bottom of every slide, holding the copyright | chrome 12 |
| 9 | Folio / page number | `current / total` ("07 / 24") so the remaining length is visible. Minimum 12px | chrome 12 |
| | Logo / wordmark | Large once on the cover; small in the footer on body slides, or omitted | |

## The 7-level type ladder

Choose sizes by name only. Do not create new sizes; make distinctions within a level with weight (400/700) and color. Based on a 1280x720 canvas; pt = px x 0.75.

| Level | px / line height | Components |
|---|---|---|
| display | 56 / 1.28 | Cover title, the three dividers |
| title | 36 / 1.38 | Headline (slide title) |
| heading | 20 / 1.50 | Subhead, heading, lead-in |
| label | 18 / 1.40 | Section and column labels, callout titles, diagram node titles |
| body | 16 / 1.60 | Body bullets, definitions, callout content, node descriptions |
| caption | 14 / 1.55 | Captions, data labels, tags, slots |
| chrome | 12 / 1.30 | Footer, page number, source line. **Minimum 12; never lower** |

For venues where the back row is far away, such as seminar rooms, raise only the body level to 20pt (`_meta.venue: "room"`).

## Deck structure: core and optional

The default skeleton is **cover -> [section divider -> body slides] x N -> recap divider**. Trackers and progress bars are out of the standard.

| Slide | Core/optional | What it is |
|---|---|---|
| Cover (`cover`) | Core | Course name, session. The largest type in the deck |
| Divider (`divider`) | Core | Breaks the flow to signal a transition. Minimal text. Three kinds: section start, recap, Q&A (live only) |
| Layout grid / margins | Core | Margins that shift from slide to slide make a deck look loose |
| Recap (`recap`) | Core | Numbered list of key sentences + (optional) handoff |
| Where to continue (`contacts`) | Core | 3 QR codes: where to follow up after the talk |
| Agenda / contents | Optional | For 3+ parts or long live sessions |
| Back cover | Optional | Skip if the recap divider is enough |

## Six style signatures

| Signature | Example |
|---|---|
| Arrow compression | "evidence → conclusion". Only the Unicode →, never `->` |
| Bracket labels | `[Exercise 1]`, `[Tip]`. UI too: "the [+] button" |
| Note-form fragments | Bullets end in a noun or fragment. The only exception is the definition sentence on the recap slide |
| Parallel structure | Pros/cons, AS-IS/TO-BE, problem/solution. Trade-offs always come in pairs |
| Bold + colon definitions | "**Design pattern**: a formalized solution to a common problem" |
| Tables first | Contrast concepts with a 2-4 column table, not prose |

## Two genres

The same person splits title and tone by genre. Declare it with `_meta.genre`.

| | Lecture and consulting (`lecture`) | Talk and storytelling (`talk`) |
|---|---|---|
| Title | One noun phrase ("Layers of automation design") | A full-sentence hook ("I canceled this year's hiring plan") + label and colon |
| Tone | Dry note form, technical document | Conversational monologue, self-deprecating humor, memes allowed |
| Bullets | ▪ three-level hierarchy | 2-4 per slide, no markers |
| Material | Lesson plans, theory, research | Your own retrospective: voice transcripts, notes, real outputs |

## Writing cheat sheet

| Item | Rule |
|---|---|
| Three numbering styles | `1.` sequential steps / `①②③` pointing at screen elements / `Step N` exercise steps. Fixed by use; never mixed |
| Term pairing | Local term (English) when you write in another language |
| Arrows | `→`. Never `->` |
| Banned characters | Middle dot (·) becomes a comma; no em dash (—); no forced line breaks |
| Page numbers | `07 / 24`. chrome 12px minimum |
| Banned elements | Pill badges, running heads, trackers, filled-color dividers, sentence-style closing lines |
| No AI tone | "let's explore together", "you will be able to ..." |

## Four final gates

Do not move on with a failure.

| Gate | What | How |
|---|---|---|
| G1 render | Overflow, overlap | Convert to PDF with LibreOffice and check by eye |
| G2 mechanical lint | Banned characters, AI tone | Extract slide text and grep for zero hits |
| G3 judgment review | Placeholders left in, sentence titles, inverted hierarchy, typos | A reviewer in a fresh context, **not the session that made it** |
| G4 human final | Rendered PDF + review report | Confirm, then deliver |
