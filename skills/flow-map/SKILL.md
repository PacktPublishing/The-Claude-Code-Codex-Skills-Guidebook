---
name: flow-map
description: "Draws business and content flows as HTML diagrams in a shared skin and stacks them by version. Two types: content production pipeline (topic, structure, material, production) and business funnel (exposure, inquiry, contract, delivery). Uses latest.html as the base, applies the changes as a new dated snapshot, regenerates the gallery (index.html), and opens it in the browser. Use for \"draw/update the pipeline\", \"draw the funnel\", \"visualize the flow\", \"flow-map\". Owns rendering and versioning; does not make slides."
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
  argument-hint: "[content-pipeline|business-funnel] [summary of changes]"
---

# flow-map - generating and versioning flow diagrams

Draws business and content flows as **HTML diagrams whose versions accumulate**. Instead of drawing from scratch each time, it **builds on the latest version -> new dated snapshot**, so the gallery shows how the flow evolved.

> Outputs accumulate as dated files under `framework/diagrams/<type>/`. git holds the full history; dated files are browsable snapshots.

## Configure before first use

| Item | What to do |
|---|---|
| Work folder | A git repository that holds your diagrams (`<WORK>` below). Run every command from there. |
| Skin | Copy `assets/skin.css` from this skill to `<WORK>/framework/skin.css`. Change colors there. |
| Gallery script | Run `python3 ~/.claude/skills/flow-map/scripts/build_gallery.py` from `<WORK>`. Add labels for new types to `TYPE_LABELS` in that script. |
| Data source | Optional. If your content pipeline shows live counts, name the command that prints them (`<DATA_COMMAND>`). Without one, leave numbers out. |

## Diagram types
| Type | Content |
|------|------|
| `content-pipeline` | Content production flow: topic -> structure -> material research -> production |
| `business-funnel` | Company-wide funnel: exposure -> lead -> conversion -> delivery -> resale (knowledge-selling funnel) |

For a new type, create `framework/diagrams/<new-name>/` and put the first version there under the same rules. Add a label to `TYPE_LABELS` in `build_gallery.py`.

## Reference assets
- Shared skin: `<WORK>/framework/skin.css` (typography, layout, base palette)
- Diagrams: `<WORK>/framework/diagrams/<type>/<YYYY-MM-DD>.html` + `latest.html`
- Gallery: `<WORK>/framework/diagrams/index.html`
- Gallery generator: `scripts/build_gallery.py` in this skill

---

## Procedure

### Step 0 - Fix the type
If the argument has a type, use it. Otherwise ask: content-pipeline / business-funnel / new type.

### Step 1 - Read the base
Read `framework/diagrams/<type>/latest.html` to understand the current structure. If it does not exist (new type), start from a new skeleton that links `skin.css`.

### Step 2 - Agree on the changes
Confirm with the user what to change or improve (add or move stages, update tools, change color meanings). Do not make changes by guesswork. Preserve the meaning of structure and colors (the legend).

### Step 3 - Write the new snapshot
Write a new file `framework/diagrams/<type>/<today>.html`. From the second one on the same day, add `-b`, `-c` suffixes.
- First lines: the Pretendard CDN + `<link rel="stylesheet" href="../../skin.css">` (`../skin.css` for index.html).
- Inline only **diagram-specific CSS** in `<style>`. The shared parts (typography, .wrap, .eyebrow, h1, .sub, .stamp, .tag, footer) come from skin.css.
- Version stamp in `<header>`: `<span class="stamp">Snapshot YYYY-MM-DD - /flow-map <type></span>`.
- (content-pipeline) If `<DATA_COMMAND>` is configured, check the latest numbers with it (no estimates).

### Step 4 - Update latest + regenerate the gallery
```bash
cp framework/diagrams/<type>/<today>.html framework/diagrams/<type>/latest.html
python3 ~/.claude/skills/flow-map/scripts/build_gallery.py
```

### Step 5 - Verify rendering + open
```bash
cd framework && python3 -m http.server <PORT> &   # any free port
```
Confirm 200 on the local server, then check the layout with a screenshot (anything broken?). When done, stop the server and delete temporary screenshots. Open it for the user with `open framework/diagrams/index.html` (or that type's latest.html).

### Step 6 - Commit
Commit the changes with git. Push only when the user agrees or asks.

---

## Principles
- **Keep versions**: never overwrite an existing dated file. Add a new date and update only latest.
- **Skin consistency**: every diagram links skin.css and inlines only its own CSS. Do not rewrite shared styles in a new diagram.
- **Preserve meaning**: do not change what colors and legends mean (project, skill, target stage, and so on).
- **No estimated data**: numbers (counts, distributions) are real query results only. If you cannot get them, leave them blank or say so.
- This skill stops at diagrams. Hand slides and document rendering to other skills.
