# Visual decision tree

Three questions for choosing what fills the body of one slide. Go top to bottom and stop at the first "yes".

## The three questions

| Question | Answer | Slide type |
|---|---|---|
| **Q1. Do you need to see the real thing?** (medium) | You need to see a screen | `shot` |
| | You need text originals side by side | `table` |
| **Q2. What is the skeleton relationship?** (eight branches, mutually exclusive) | Contrast: A and B differ | go to Q3 |
| | Sequence: A then B | `figure` / `stages` |
| | Containment: B inside A | `figure` / `layers` or `nested` |
| | Distribution: one to many | `figure` / `hub` |
| | Branching: depends on a condition | `figure` / `branch` |
| | Parallel: N equal items | `figure` / `cards` |
| | Position: what is where | `figure` / `placemap` |
| | Quantity: size differences | `figure` / `bars` |
| **Q3. What shape is the contrast?** (only when Q2 led to contrast) | Two decision axes | `figure` / `matrix` |
| | Differs by point in time | `figure` / `timeline` |
| | Left and right run as different structures | `figure` / `two_panel` |
| | 3 or more attribute axes | `table` |

If nothing fits, `bullets`. Bullets are the fallback, not the default.

## 14 diagram presets

The `figure.preset` value of a `figure` slide. All are native python-pptx shapes, so they stay editable in the pptx. `examples/preset-catalog.json` has a real example of each preset's JSON keys.

| Preset | Relationship | When | Rules and limits |
|---|---|---|---|
| `two_panel` | Contrast | Left and right run as different flows | `arrows: true` only when there is an order. Do not invent a flow |
| `layers` | Containment | Each layer has a different nature | `accent` only on layers that lock or change |
| `timeline` | Contrast | At the same points in time, what runs and what is skipped | An empty dot means skipped |
| `stages` | Sequence | Flows left to right | `loop` when the last returns to the first, `taper` when each stage narrows |
| `placemap` | Position | What sits where within one screen | The frame label is the metaphor |
| `cards` | Parallel | N equal items | No item leads. `per_row` sets items per row |
| `hub` | Distribution | One center applies to many places | 4 spokes or fewer |
| `branch` | Branching | One condition splits the path | One-line `condition`, 2-3 branches |
| `nested` | Containment | Narrowing from outside in | Only for full containment; for partial overlap use `venn` |
| `venn` | Containment | Overlapping sets | 2 or 3 circles. `overlap` labels the intersection |
| `matrix` | Contrast | Two decision axes | `accent` on one highlighted cell only |
| `bars` | Quantity | Comparing numbers | 8 rows or fewer, descending. Numbers with sources only. `accent` on one focus row |
| `area` | Quantity | Composition changing over time | Up to 3 stacked series. y axis starts at 0 |
| `kpi` | Quantity | Summary of a few key numbers | Up to 3 cards. Direction by ▲▼ glyphs, not color. Deltas need a comparison basis (`basis`) |

## Three layouts

Where the diagram sits on the slide. Choose with `figure.layout`.

| Value | Layout | When |
|---|---|---|
| `full` | Diagram at full width | Default |
| `split` | Diagram left + explanation right (`aside`) | Only what the diagram cannot hold goes on the right as text. `ratio` sets the split |
| `stack` | Diagram on top + explanation below | Wide diagrams: `timeline`, `stages`, `bars`, `area`, `kpi` |

## What not to draw

- Do not make a diagram to "prettify" something a paragraph handles.
- One diagram per slide. Needing two means there are two key points; split the slide.
- With many comparison items, a table beats a diagram. That is the last branch of Q3.
