---
name: lecture-slide-make
description: "Builds lecture, seminar, and internal training slide decks (.pptx) from one content JSON file. Draws cover, divider, bullets, two-column, table, procedure, screenshot, recap, and QR contact slides plus 14 diagram presets (two panel, layers, timeline, stages, placemap, cards, hub, branch, nested, venn, matrix, bars, area, KPI) as native python-pptx shapes. Use for \"make lecture slides\", \"training deck\", \"seminar deck\", \"turn this concept into a diagram\", \"turn this lesson plan into slides\". Copy first, then pick diagrams with a decision tree. For design-led external proposals or brand decks a designer's template is better; this skill is for content-first lectures and training."
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
  argument-hint: "<content.json> [out.pptx] [--strict-assets]"
---

# lecture-slide-make

Turns one content JSON file into an **editable pptx**. The JSON owns the copy and structure; the script owns the look. The user polishes the resulting pptx in PowerPoint.

Three reference documents are this skill's decision criteria. Read each at its step.

| Document | When to read |
|---|---|
| `references/decision-tree.md` | Step 3, when choosing what fills a slide's body |
| `references/slide-anatomy.md` | Steps 2 and 5: component names, type ladder, writing rules, final gates |
| `references/pipeline.md` | After the user has edited the pptx: no regeneration, review loop |

## 1. Fix the structure first

Agree with the user before writing JSON. Changing structure after slides exist means rebuilding everything.

| Ask | Why |
|---|---|
| Audience and venue | In a seminar room, raise only body text to 20pt (`_meta.venue: "room"`). Labels and captions stay the same, so if tables and diagram captions get tight, cut copy |
| Genre | Lecture and consulting (`lecture`, noun-phrase titles) or talk (`talk`, full-sentence hooks) |
| Number of slides and the question per slide | One line per slide: "what does this slide answer?" 10-14 slides fit 20 minutes |

**The first pass is not a finished deck.** Show 3 deck grammars x 3 slides each first and let the user choose one. Handed 30 finished slides, the reaction is "start over", not "adjust the direction".

The default skeleton is **cover -> [divider -> body slides] x N -> recap -> contacts**. Add the recap and contacts slides without asking.

## 2. Write the copy in JSON

Copy `examples/lecture-sample.json` and fill it in. Top-level keys:

```json
{
  "title": "Deck title",
  "copyright": "© 2026 Your Name. All rights reserved.",
  "font": "Noto Sans KR",
  "theme": "blue-slate",
  "_meta": { "genre": "lecture", "venue": "room", "density": { "words_per_slide_max": 40 } },
  "slides": [ { "type": "cover", "..." : "..." } ]
}
```

11 slide types:

| type | Use | Main keys |
|---|---|---|
| `cover` | Cover | event, meta, title, speaker |
| `divider` | Divider, when the section changes | label (bracketed prefix like `[Theory]`), title, sub |
| `bullets` | 3-6 bullets | title, lead, items, note |
| `split` | Two-column parallel: AS-IS/TO-BE, problem/solution | title, columns[2] (`{label, items}`) |
| `table` | Comparison table, 3+ attribute axes | title, header[], rows[][], widths[] |
| `process` | Ordered steps laid out horizontally | title, nodes[], input, output |
| `steps` | Exercise procedure, numbered list | title, items (`{name, desc}`) |
| `figure` | Diagram, 14 presets | title, figure (`{preset, layout, ...}`) |
| `shot` | Screenshot: side / top / pair | title, shot (`{shot_id, shot_desc, label, points}`) |
| `recap` | Recap: numbered key sentences | title, items, handoff |
| `contacts` | QR codes in a row | title, items (`{shot_id, label, sub}`) |

Put `notes` on any slide to fill the speaker notes. **What you say goes in notes; the screen holds only what people read.**

Copy rules follow the writing cheat sheet in `references/slide-anatomy.md`. In short:

- Titles are a short noun phrase. No sentence titles.
- Bullets end in a noun or a short fragment. 3-6 per slide.
- No middle dot (·), em dash (—), or `->`. Use `→` for arrows.
- No AI-tone filler such as "let's explore together" or "you will be able to".

## 3. Pick the visual

Decide what fills each slide's body with the three questions in `references/decision-tree.md`.

1. Do you need to see the real thing? -> `shot` or `table`
2. What is the skeleton relationship? -> sequence, containment, distribution, branching, parallel, position, or quantity: use that preset
3. If it is a contrast, what shape? -> two axes: `matrix`; by point in time: `timeline`; left and right run differently: `two_panel`; many attributes: `table`

If nothing fits, `bullets`. Bullets are the fallback, not the default. `examples/preset-catalog.json` has a real slide for each of the 14 presets; copy one and change the values.

## 4. Build

```bash
python3 ~/.claude/skills/lecture-slide-make/scripts/build_deck.py content.json out.pptx
```

- Screenshots are read from `assets/shots/<shot_id>.png` next to the JSON. Missing ones become empty dashed slots and the missing list is printed to stderr. Right before finishing, run with `--strict-assets` to confirm zero.
- If a slide exceeds `density.words_per_slide_max` words, it warns. Do not shrink the text; split the slide.
- Use font sizes only by name from the `TYPE` table at the top of the script. Never put numbers in directly.
- Colors live in `themes/<name>.json`: `blue-slate` (blue + slate gray) and `ink-neutral` (black + gray). For company colors, copy a theme file under a new name.
- For files that will be opened on Windows, `"font": "Malgun Gothic"` is safer. The default font, Noto Sans KR, also covers Latin text; any installed font works.
- The script's text-width estimate is tuned for Korean (full-width) text, so English copy may get slightly generous line spacing. Check the render.

## 5. Final gates

Do not move on with a failure.

```bash
# G1 render: convert to PDF and check overflow and overlap by eye
soffice --headless --convert-to pdf out.pptx

# G2 mechanical lint: zero banned characters
unzip -p out.pptx "ppt/slides/slide*.xml" | grep -oP '(?<=<a:t>)[^<]+' > /tmp/deck-text.txt
grep -cP "[\x{2014}\x{00B7}]|->" /tmp/deck-text.txt
grep -niE "let's explore|you will be able to" /tmp/deck-text.txt
```

- **G3 judgment review**: placeholders left in, sentence titles, inverted hierarchy, and typos cannot be caught by grep. Hand the PDF to a **new conversation**, not the one that made the deck.
- **G4 human final**: look at the rendered PDF and the review report together and confirm.

The G1 PDF is the distribution copy. If the recipient's PC may lack the font, send the PDF instead of the pptx.

## After the user edits the pptx

**That pptx is the source of truth.** Do not regenerate from JSON: hand-placed screenshots and title edits would all be lost. Deliver review results as instructions ("slide number + what to change and how") and let the user edit. Measure the difference between the edited and generated decks with the comparison script.

```bash
python3 ~/.claude/skills/lecture-slide-make/scripts/compare_deck.py generated.pptx edited.pptx
```

How to read the result is in `references/pipeline.md`. Apply what you learn to the generator and JSON defaults, not to documents.

## Changing the look

| Change | Where |
|---|---|
| Accent and gray colors | `themes/<name>.json`. Never put colors in code |
| Font | Top-level `font` in the JSON |
| Font sizes | The `TYPE` table at the top of the script. Use names only |
| New slide type | Add a `talk_<name>` function and register it in `TALK_SLIDES` |
| New diagram preset | Add a `_fig_<name>` function and register it in `FIGURES` |

## Dependencies

```bash
pip install python-pptx pillow
```

Pillow measures text width and is optional. PDF conversion needs LibreOffice.
