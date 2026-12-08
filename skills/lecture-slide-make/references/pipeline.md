# Lecture material pipeline: the source of truth moves twice

The flow of making one deck is split into 7 stages. The key point is that **where the source of truth (SSOT) lives** changes by stage: the JSON up to skeleton generation, the editing surface once a person starts touching it, and the pptx file from the moment it is finished as pptx.

| Stage | Who | What | Source of truth |
|---|---|---|---|
| 1. Structure | AI-led | Fix audience, slide count, the question per slide ("what does this slide answer?") | JSON |
| 2. Copy | AI-led, human approves | Titles and bullets per slide in JSON, note-form rules applied | JSON |
| 3. Material | Human chooses | Screenshots, logos, QR codes into `assets/shots/` | Asset folder |
| 4. Skeleton | AI 60-70% | pptx from `build_deck.py`; presets chosen with the decision tree | JSON |
| 5. Detail touch | Human 30-40% | Open the pptx and adjust layout, emphasis, images | **Edited pptx** |
| 6. Review loop | AI reviews, human edits | Instructions from a fresh context; the person edits the pptx directly | Edited pptx |
| 7. Finish | Human | Page numbers, PDF conversion, recording | Edited pptx |

## Once an edited copy exists, do not regenerate

The moment a person edits the pptx in stage 5, **that file is the source of truth**. Regenerating from JSON wipes hand-placed screenshots and title edits.

- While an edited copy exists, do not rerun the generator. Fix the generator but do not run it; the fixes pay off in the next deck.
- Do not edit the pptx with review results; deliver them as **"slide number + what to change and how"** instructions. A person edits.
- To bring edits back into the JSON, first compare the generated and edited decks with `compare_deck.py` to pin down what changed.

## The first pass is not a finished deck

Before generating everything, show only **3 deck grammars x 3 slides = 9 slides** and let the user pick one. Handed 30 finished slides, the reaction is "start over", not "adjust". And talking over slides brings out content that was nowhere in the script; asking someone to fill in a table does not.

## The review loop has two passes

Each time the version goes up, diff it against the previous one and look with two sets of eyes.

| Pass | What it looks at |
|---|---|
| Blank pass | From scratch, without knowing the previous instructions. Catches new violations |
| Comparison pass | Each previous instruction: applied / partly / not. Catches half-done fixes |

**Fix-induced regressions**, new violations inside the lines that were fixed, are common. Always re-read the added lines of the diff for regressions.

## Feed the edited copy back into the generator

When a person finishes the pptx by hand, the edits are data for improving the generator. Do not compare by hand.

```bash
python3 scripts/compare_deck.py <generated.pptx> <edited.pptx>
```

| Signal | Meaning |
|---|---|
| Slides with ▪ bullets drop sharply in the edited copy | Turning markers off is right (`marker: false`) |
| Font sizes only in the edited copy | A step missing from the ladder: a new type is needed or the wrong step was chosen |
| A size common in the generated copy disappears in the edited copy | That step was rejected wholesale |
| Slides with images rise sharply in the edited copy | Assets did not get attached, and a person filled them in |
| Median words per slide differ | Retune `_meta.density.words_per_slide_max` |

Apply the results to **the generator and JSON defaults**, not to documents, so the next deck inherits what this one taught and the same gap does not recur.
