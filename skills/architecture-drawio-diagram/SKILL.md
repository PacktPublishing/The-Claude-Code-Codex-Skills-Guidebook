---
name: architecture-drawio-diagram
description: "Draws infrastructure and backend architecture diagrams with large service logos in code and exports a draw.io file and a PNG. White background, processing steps inside rounded containers, external services as big logos, short labels on arrows. Use for \"draw an architecture diagram\", \"backend diagram\", \"infrastructure picture\", \"system diagram for a blog post\", \"service flow picture\". Text-box diagrams (HTML/SVG) belong to diagram-design style skills; this skill only handles pictures where logos and containers are the stars."
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
  argument-hint: "[structure description or source path] [output folder]"
---

# architecture-drawio-diagram: diagrams with big logos

Reproduces in code the style of the AWS architecture pictures common on developer blogs. Python lays out coordinates and writes `.drawio` XML; the draw.io desktop CLI exports the PNG. A `.drawio` file can be polished by hand in the app, which fits "AI makes it, a human finishes it".

```
layout script (20-40 lines per picture)  ->  scripts/drawio_kit.py  ->  <name>.drawio  ->  draw.io CLI  ->  <name>.png (width 1200, 256 colors)
        ^ write only this                    do not touch               editable in the app
```

## Prerequisites

| Need | Check | If missing |
|---|---|---|
| draw.io desktop | mac `/Applications/draw.io.app`, win `C:\Program Files\draw.io`, or `DRAWIO_BIN` | see Alternatives |
| python3 + pillow | `python3 -c "import PIL"` | without pillow you get only the full-size PNG |
| Logo PNGs (square, transparent) | `icons/<slug>.png` | see Logos. This pack ships no logo files; the example needs four (see `example/icons/README.md`) |

## Procedure

1. **Fix the structure first.** Actor (person) -> entry (channel, API) -> body (3-5 processing steps) -> storage and external services -> exit. If this skeleton does not come out, neither will the picture. If a straight line runs 5 boxes or more, group them in containers.
2. Copy `example/grading_bot.py` to make your layout script, named `<slug>-architecture.py`. Six helpers are enough: `title` `actor` `container` `step` `logo_node` `edge` `credit` (see the `scripts/drawio_kit.py` docstring).
3. Coordinate rules, for a 1200 canvas width: one container per row, 70 between rows. Steps inside containers are 200-260 wide, 80 high, 60 apart. External service logo_nodes are 96px, labels up to two lines.
4. Fix arrow start and end sides with `exit_`/`entry` (automatic routing overlaps). Keep labels short; use `both=True` for flows that come back and `dashed=True` for stretches a person connects.
5. **Put the title and credit inside the picture.** Blog images travel alone. Put the data source and as-of date in the credit.
6. After rendering, **look at the PNG.** Fix coordinates for overlapping labels, crossing arrows, and clipped text. If there is a lot of hand polishing, open the `.drawio` in the app, move things, then feed the coordinates back into the script (the script is the single source of truth).
7. The default result is a 1200-wide, 256-color PNG. Use it as is for blogs; for slides use `render(..., width=2400)`.

## Logos

- Only marks that are CC0 or allowed by the brand guidelines. Sources in priority order: each service's official brand page, then simpleicons.org (CC0 SVG).
- Bake them as 240px square transparent PNGs in `icons/<slug>.png`. When converting SVG to PNG, cairosvg drops gradients (a gradient logo once came out as a flat single color). Export with a browser render (Playwright) or directly from the draw.io app.
- Logos are embedded as base64 by default because the draw.io CLI cannot read external file paths.

## Alternatives: when draw.io desktop is not available

| Situation | Method | What you lose |
|---|---|---|
| No CLI, but a browser | `d.render("x.drawio")` (omit the PNG argument) to make only the `.drawio`, open it at app.diagrams.net, then File -> Export as -> PNG | Automation; you export once by hand |
| Cannot install anything, or want it straight in Markdown | Mermaid `flowchart` + `subgraph`. Containers become subgraphs, steps become nodes, labels `-->|label|`. GitHub, Notion, and most blogs render it as is | Logos; nodes are text boxes. The `architecture-beta` syntax supports icons but not arrow labels |
| An editorial diagram without logos | Ask Claude to draw it as HTML + inline SVG (or use a diagram-design style skill if you have one) | Logos, editing in the app |

Mermaid skeleton:

```mermaid
flowchart TB
  P((Participant)) -->|nickname| W
  subgraph D1[Discord server entry]
    W[#welcome]
  end
  subgraph S[Supabase Edge Function]
    V[Signature check] --> R[Masking] --> J{Verdict}
  end
  W -->|verify request| V
  J -->|below 95%| G[Gemini]
```

## Rejected alternatives (measured with the same picture)

- Diagrams (mingrammer): fast automatic layout, but only row control. Logo packs are mostly AWS and GCP.
- Mermaid architecture-beta: no arrow labels.
- D2: rows cannot be pinned, so it spreads out 7:1 horizontally.

## Completion check

- `python3 <slug>-architecture.py` writes both the `.drawio` and the `.png`.
- Open the PNG: zero overlapping labels, zero clipped text.
- The title and credit are inside the picture.
