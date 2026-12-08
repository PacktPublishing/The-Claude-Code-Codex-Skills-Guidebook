---
name: card-news
description: "Builds a card news PNG deck for mobile sharing (1080x1350) to a spec that reads on a phone. You edit only one content JSON file; template rendering and a spec check come with it. Use for \"make card news\", \"cards to send in a chat app\", \"Instagram carousel\", \"Threads card news\", \"turn this summary into cards\". Does not post or upload to social media."
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
  argument-hint: "[topic or source path] [number of cards]"
---

# card-news: building a card news deck

A skill so that you do not reinterpret design rules and write a new renderer every time you make card news. The spec is baked into the engine, and **the only file you touch each time is one content JSON file**.

```
content.json (content)  ->  template.html (engine)  ->  build.py  ->  card-NN.png
      ^ edit only this         do not touch             measured spec check
```

## Configure before first use

| Item | What to do |
|---|---|
| Chrome | Install Chrome, Chromium, or Edge. If it is not found automatically, set `CARD_NEWS_CHROME` to the executable path. |
| Fonts | The template's font stack is `Pretendard`, `Apple SD Gothic Neo`, `Malgun Gothic`, `Noto Sans KR`, then `sans-serif`. Change it in `template.html` if you want another typeface. |
| Colors | Change only the `:root` variables in `template.html`. |
| Banned punctuation | `build.py` bans em dash, en dash, and middle dot (`BANNED_PUNCT`). Edit the pattern if your style differs. |

## Spec (mobile sharing tier)

Cards are made on a laptop but read on a phone. A 1080px card shrinks to 390px wide in a chat app, so the text floor is set by the **shrink ratio**, not an absolute size. These values pair with the constants at the top of `build.py`.

| Item | Value |
|---|---|
| Canvas | 1080x1350 (4:5) by default. Square 1080x1080 is also allowed |
| Font sizes | **3 or fewer** distinct sizes (64 / 40 / 32px). Floor `11 / (390 / canvas width)` = **30.5px** at 1080 |
| Text color | Contrast with the actual background **4.5:1 or higher**. Light gray is for lines only, never text |
| Items per card | **6 or fewer** |
| Punctuation | em dash (`—`), en dash (`–`), middle dot (`·`) **banned** (house style: AI-tone traces) |

## Procedure

**1. Check the input**
- Material (source text, summary, research note), number of cards (default 5-8), canvas (chat apps, Threads, and Instagram all use the same spec)
- If the source is long, read and summarize it first. Cutting it into cards without a summary turns the cards into a table of contents.

**2. Design the narrative: a flow, not a list**
- Default shape: cover -> problem -> n cards of rules and evidence -> next action
- **One message per card.** Check that reading only the card titles tells the story.
- If you want more than 6 items, **split the card** rather than cutting content.
- Use relative time ("before you file", not "this month"). It should still make sense three months later.

**3. Write the content JSON**
- Copy `content.example.json` and replace only `cards`. Two card types: `cover` and the default (label + title + items + note).
- Set the output folder in `meta.outdir`. For delivery, a desktop folder is convenient.
- Use only `**...**` for emphasis. Build hierarchy with color and weight, never size (the 3-step rule).
- `items[].accent: true` puts that item's title in the accent color. One or two per card at most.
- Put the title and sources inside the card. Once exported to PNG, any text outside the image is gone.

**4. Build (with checks)**
```bash
python3 ~/.claude/skills/card-news/build.py <content.json>
```
- PNGs are created only on `PASS`. On `FAIL`, no PNG is made and the reasons are printed.
- A `!` warning appears if the bottom margin is under 24px. Not a failure, but shortening the text is better.
- If it fails because Chrome is missing, install Chrome or set `CARD_NEWS_CHROME`.

**5. Visual check: Read at least 3 cards as images**
The cover, the card with the most items, and the last card. Check these explicitly:
- Title line breaks do not leave a lone short word on its own line
- The last line does not intrude on the bottom margin
- Emoji do not render as boxes (tofu)
- The cover title breaks into the intended number of lines

**6. Prepare delivery**
- If the goal is delivery, write a short message to go with it and open the output folder.
- Some chat apps can shuffle the order when several images are sent at once; remind the user to check the order.
- Send the cards to yourself once. The verdict happens on a phone screen.

## Out of scope

| Request | Handling |
|---|---|
| A single concept diagram, a presentation deck | Outside this skill; not a card news format |
| Body text for Threads or LinkedIn posts | Outside this skill; cards summarize a body |
| Actually posting and uploading to social media | Outside this skill; a person does it |

## Completion check

```bash
python3 build.py <content.json>     # -> PASS + "N cards"
ls <outdir>/card-*.png | wc -l      # -> must equal the number of cards defined
```

To confirm `build.py` really catches failures, raise one card to 7 items or insert a middle dot. Both must drop to `FAIL`.

## Implementation notes

- **The renderer is headless Chrome.** No playwright, npm, or pip installs. Canvas and output resolution are equal, so the scale is 1x.
- **The spec check measures in the browser.** A self-check script inside `template.html` reads the actually applied size, color, and background with `getComputedStyle`, and `build.py` collects it with `--dump-dom`. Static CSS parsing cannot resolve the cascade.
- **Overflow is measured by comparing `getBoundingClientRect`.** With `overflow:hidden`, clipped text is not visible on screen.
- To change colors, change only the `:root` variables in `template.html`. Do not add size classes.
- Building deletes existing `card-*.png` files in `meta.outdir` before writing new ones.

### Known limits

- **Square 1080x1080 is supported in code but was not measured.** Only 1080x1350 was verified. The first time you use square, check by eye that `padding: 88px` and the `.title` margin still fit the shorter canvas.
- **Set the output path with `meta.outdir` every time.** The destination (delivery folder, social draft, project) differs per deck.
- There are only two card types, `cover` and the default. If you need a quote or stat-highlight type, add it to `template.html`, but **do not add size steps** (the 3-step rule).
