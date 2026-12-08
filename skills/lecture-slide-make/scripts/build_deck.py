#!/usr/bin/env python3
"""Lecture and talk deck builder: creates an editable .pptx from one content JSON file.

Supports variable-length decks (talks, lectures, consulting) with a top-level "slides" array.

Usage:
    python3 build_deck.py <content.json> [out.pptx] [--strict-assets]

Why pptx: users edit the output directly, so it must contain editable native
shapes and text. HTML-to-PDF-to-image slides cannot be edited and are unsuitable.
"""
import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Pt

# ---------------------------------------------------------------- Themes (colors)
# Colors live in themes/<name>.json; select them by name here.
#
# Selection order (first match wins)
#     1. Content JSON "theme" key — override for one deck
#     2. Nearest ancestor design-system/theme.json — project or course default
#     3. DEFAULT_THEME — preserve the previous rendering
#
# The blue-slate default is intentional. Projects without an explicit theme, including talks,
# must render as they did before the switch to grayscale.
DEFAULT_THEME = "blue-slate"
THEME_DIR = Path(__file__).resolve().parent.parent / "themes"

# Four color roles. Grayscale emphasis uses brightness, fill, and line weight.
#     (a) Improved option: samples good, two_panel right, stages final node → tint fill + accent border
#     (b) Locked/different: layers, matrix cells, bars → accent fill + thick line
#     (c) Executed: timeline filled vs. empty dots → presence of fill
#     (d) Chrome: section labels, course lines, ordinals, return loops → mark
_THEME = {}

def _rgb(hexstr):
    h = hexstr.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _find_project_theme(start_dir, limit=4):
    """Walk upward from the content JSON directory to find design-system/theme.json.
    Stop at .git or after limit levels to avoid selecting another project outside the worktree."""
    d = Path(start_dir).resolve()
    for _ in range(limit + 1):
        cand = d / "design-system" / "theme.json"
        if cand.exists():
            return json.loads(cand.read_text(encoding="utf-8")).get("theme")
        if (d / ".git").exists() or d.parent == d:
            break
        d = d.parent
    return None


def load_theme(name):
    """Load a theme and bind it to the global color constants."""
    global _THEME, TEXT, TEXT_SUB, BORDER, HAIRLINE, SHOT_BG
    global ACCENT, ACCENT_DARK, ACCENT_LIGHT, ACCENT_TINT, MARK, ORDINAL
    path = THEME_DIR / f"{name}.json"
    if not path.exists():
        avail = ", ".join(sorted(p.stem for p in THEME_DIR.glob("*.json")))
        sys.exit(f"Theme '{name}' not found. Available in {THEME_DIR}: {avail}")
    _THEME = json.loads(path.read_text(encoding="utf-8"))
    c = _THEME["color"]
    TEXT         = _rgb(c["text"])         # Ink
    TEXT_SUB     = _rgb(c["textSub"])      # Secondary body text
    BORDER       = _rgb(c["border"])       # Default border
    HAIRLINE     = _rgb(c["hairline"])     # Lines, arrows, and inactive elements only
    SHOT_BG      = _rgb(c["surface"])      # Neutral surface (empty slots and comparison cards)
    ACCENT       = _rgb(c["accent"])       # (a)(b) Emphasis strokes, fills, and section labels
    ACCENT_DARK  = _rgb(c["accentDark"])   # Emphasis text
    ACCENT_LIGHT = _rgb(c["accentLight"])
    ACCENT_TINT  = _rgb(c["tint"])         # (a) Emphasis surface
    MARK         = _rgb(c["mark"])         # (d) Chrome
    ORDINAL      = _rgb(c["ordinal"])      # (d) Recap ordinals only — one shade apart from mark
    return _THEME


WHITE = RGBColor(0xFF, 0xFF, 0xFF)
_DEFAULT = object()   # Default-color sentinel. Read the actual value at call time; see below.
load_theme(DEFAULT_THEME)   # Import-time default. build() rebinds to the selected theme.

FONT = "Noto Sans KR"   # Chosen on 2026-08-18. Negative character spacing is prohibited.
MONO = "JetBrains Mono"

# ---------------------------------------------------------------- Typography scale (SSOT)
# Tier name → (CSS px size, line spacing). Elements obtain both through these names.
# Do not add numeric size literals. If another tier seems necessary, distinguish elements
# with weight (400/700) and color instead. (Confirmed 2026-08-18)
TYPE = {
    "display": (56, 1.28),  # Display title — cover and exercise titles
    "title":   (36, 1.38),  # Slide title — objectives, overview, Plan Build Sustain, recap
    "heading": (20, 1.50),  # Subheading — PBS stage names and summaries
    "label":   (18, 1.40),  # Section label — objectives, outcomes, key concepts, deliverables, exercises, course line,
                            #                          cover session, node titles, stage bands (PLAN/BUILD/SUSTAIN), exercise outputs
    "body":    (16, 1.60),  # Body — bullets, recap sentences, node descriptions, loop labels, INPUT/OUTPUT, recap outputs
    "caption": (14, 1.55),  # Caption — ▪ tags, duration in minutes, screenshot slots
    "chrome":  (12, 1.30),  # Chrome — copyright and page numbers (minimum 12; do not reduce)
}

# Talk-only typography scale (confirmed 2026-08-31).
# Measured from a manually refined reference deck and converted to a 1280x720 canvas.
# Fixed six-slide VOD decks retain the old values; only build_talk uses this table.
TALK_TYPE = {
    "display": (61, 1.28),
    "title":   (41, 1.26),
    "heading": (20, 1.50),   # Prose directly below the title. Measured reference spacing: 150%
    "label":   (23, 1.38),
    "body":    (20, 1.50),
    "caption": (15, 1.48),
    "chrome":  (13, 1.30),
}


# Seminar-room and conference variant. Only the body tier differs from TALK_TYPE.
# Evidence (2026-09-01): titles at 30.75pt, labels at 17.25pt, and captions at 11.25pt
# matched TALK_TYPE across 45 refined slides; only body text increased from 15pt to 20pt.
# 20pt = 26.667px (pt_of multiplies by 0.75). Leave the label tier unchanged.
TALK_TYPE_ROOM = dict(TALK_TYPE, body=(26.667, 1.50))

# Whether talk body bullets use ▪. build_talk overrides this via _meta.body_marker.
MARKER_DEFAULT = True


def fs(tier):
    return TYPE[tier][0]

def lh(tier):
    return TYPE[tier][1]


# Use the same 1280x720 px canvas as HTML decks; calculate dimensions in px.
CANVAS_W, CANVAS_H = 1280, 720
PAD_X, PAD_TOP, PAD_BOTTOM = 64, 52, 40
CONTENT_W = CANVAS_W - PAD_X * 2


def px(v):
    """CSS px → EMU. 96px = 1in."""
    return Emu(int(round(v * 914400 / 96)))


def pt_of(css_px):
    """CSS px → pt (1px = 0.75pt). Match the visual size of HTML decks."""
    return Pt(css_px * 0.75)


# ---------------------------------------------------------------- Primitives
def flat(shape):
    """Remove shadows inherited from the theme default style (effectRef).
    shadow.inherit=False alone leaves shadows in some LibreOffice and PowerPoint versions."""
    sp = shape._element
    style = sp.find('{http://schemas.openxmlformats.org/presentationml/2006/main}style')
    if style is not None:
        sp.remove(style)
    shape.shadow.inherit = False
    return shape


def textbox(slide, x, y, w, h, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(px(x), px(y), px(w), px(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    tf.paragraphs[0].alignment = align
    return box, tf


def _lh_for_size(size):
    """Find line spacing by size in the scale; use the median for unknown sizes."""
    for _sz, _lh in TYPE.values():
        if abs(_sz - size) < 0.51:
            return _lh
    return 1.40


def run(par, text, size, *, bold=True, color=_DEFAULT, font=_DEFAULT, spacing=None):
    # An argument default freezes the import-time palette. Read it at call time.
    color = TEXT if color is _DEFAULT else color
    font = FONT if font is _DEFAULT else font
    # Many elements write to the first paragraph without para(): running heads, footers, labels, captions.
    # PowerPoint defaults to 100% spacing there, causing lines to collide when text wraps.
    # Apply the scale value only when unspecified (25 paragraphs lacked it on 2026-08-31).
    if par.line_spacing is None:
        par.line_spacing = _lh_for_size(size)
    r = par.add_run()
    r.text = text
    r.font.size = pt_of(size)
    r.font.bold = bold
    r.font.color.rgb = color
    r.font.name = font
    if spacing is not None:
        r.font._rPr.set("spc", str(int(spacing * 100)))
    return r


def para(tf, first=False, line=None, space_after=0):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    if line:
        p.line_spacing = line
    p.space_after = Pt(space_after)
    return p


def hline(slide, x, y, w, color=_DEFAULT, weight=0.75):
    color = BORDER if color is _DEFAULT else color
    ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, px(x), px(y), px(w), Emu(0))
    ln.fill.background()
    ln.line.color.rgb = color
    ln.line.width = Pt(weight)
    flat(ln)
    return ln


def vline(slide, x, y, h, color=_DEFAULT, weight=0.75):
    color = BORDER if color is _DEFAULT else color
    ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, px(x), px(y), Emu(0), px(h))
    ln.fill.background()
    ln.line.color.rgb = color
    ln.line.width = Pt(weight)
    flat(ln)
    return ln

def bullets_height(items, w, *, tier="body", gap=9):
    """Actual height used by bullets(). All layout measurements use this function.
    Extra 4px per line corrects the Noto Sans KR line gap; rendering exceeds estimates, as in _theory_samples."""
    step = round(fs(tier) * lh(tier)) + 4
    return sum(wrapped_lines(it if isinstance(it, str) else it[0], w, tier) * step + gap
               for it in items)


def bullets(slide, x, y, w, items, *, size=None, gap=9, line=None, tier="body",
            marker=True):
    size = size or fs("body")
    line = line or lh("body")
    """Concise bullets. items is [(plain, bold_or_None), ...] or a list of strings.

    marker=False omits ▪ and hanging indents, producing a multiline
    body block without markers. Many refined talk decks had more plain body blocks
    than slides retaining ▪. Previously the builder could not produce this format,
    so users removed markers manually in PowerPoint each time."""
    box, tf = textbox(slide, x, y, w, bullets_height(items, w, tier=tier, gap=gap))
    for i, item in enumerate(items):
        p = para(tf, first=(i == 0), line=line, space_after=gap)
        if marker:
            # Hanging indent. If a wrapped second line enters the marker column,
            # the item reads as a paragraph rather than a list (observed 2026-08-31 on an author slide).
            hang = int(Pt(size * 1.15))
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(hang))
            pPr.set("indent", str(-hang))
            run(p, "▪  ", size, color=HAIRLINE)
        for seg, strong in normalize(item):
            run(p, seg, size, bold=strong, color=TEXT)
    return box


def normalize(item):
    """Split 'before **bold** after' into [(text, is_bold)]."""
    if isinstance(item, (list, tuple)):
        return item
    out, buf, strong = [], "", False
    for chunk in item.split("**"):
        if chunk:
            out.append((chunk, strong))
        strong = not strong
    return out or [(item, False)]



def footer(slide, page, copyright_text, total=6):
    # Minimum chrome size: 12px
    # Page numbering always uses "current / total" to show how much remains.
    y = CANVAS_H - 54
    hline(slide, PAD_X, y, CONTENT_W)
    _, tf = textbox(slide, PAD_X, y + 13, CONTENT_W, 18, align=PP_ALIGN.CENTER)
    run(tf.paragraphs[0], copyright_text, fs("chrome"), bold=False, color=TEXT_SUB)
    _, tf2 = textbox(slide, PAD_X, y + 13, CONTENT_W, 18, align=PP_ALIGN.RIGHT)
    run(tf2.paragraphs[0], f"{page:02d} / {total:02d}", fs("chrome"), color=HAIRLINE)


def page_number(slide, page, total):
    """Page number only, for decks with the divider and copyright on the master."""
    y = CANVAS_H - 54
    _, tf = textbox(slide, PAD_X, y + 13, CONTENT_W, 18, align=PP_ALIGN.RIGHT)
    run(tf.paragraphs[0], f"{page:02d} / {total:02d}", fs("chrome"), color=HAIRLINE)


# Long talk decks need a running head (eyebrow) to show the current section.
# Omitting runhead renders the slide without one.
RUNHEAD_W = 320


def headline(slide, title_text, runhead=None):
    """One slide-title tier. A runhead adds navigation at the top right.
    Return the y coordinate below the underline."""
    y = PAD_TOP + 8
    title_h = round(fs("title") * lh("title")) + 6
    title_w = CONTENT_W - RUNHEAD_W if runhead else CONTENT_W
    box, tf = textbox(slide, PAD_X, y, title_w, title_h)
    p = para(tf, first=True, line=lh("title"))
    run(p, title_text, fs("title"), color=TEXT)
    if runhead:
        # Chrome tier. Align the running head with the title top, flush right.
        _, tf2 = textbox(slide, PAD_X + CONTENT_W - RUNHEAD_W, y + 6,
                         RUNHEAD_W, 22, align=PP_ALIGN.RIGHT)
        run(tf2.paragraphs[0], runhead, fs("chrome"), bold=False, color=TEXT_SUB)
    bottom = y + title_h + 18
    hline(slide, PAD_X, bottom, CONTENT_W)
    return bottom


def col_label(slide, x, y, text, w=240):
    """Column label: one bold line in the body color, without underline or tracking.
    Return y plus the label height and 10."""
    h = round(fs("label") * lh("label")) + 4
    _, tf = textbox(slide, x, y, w, h)
    run(tf.paragraphs[0], text, fs("label"), color=TEXT)
    return y + h + 10


# ---------------------------------------------------------------- Slides
# shot_id values rendered as placeholders because files were missing in this build.
# Report gaps during the build so they are easy to find later.
MISSING_SHOTS = []


def shot_slot(s, x, y, w, h, shot_id, shot_desc, base_dir=None):
    """Screenshot slot. Load assets/shots/<shot_id>.png beside the JSON when available,
    using contain-fit; otherwise draw a dashed placeholder.

    Record fallbacks in MISSING_SHOTS. Users tend to delete placeholder slides
    rather than fill them, so the build must report missing assets."""
    if base_dir:
        img = Path(base_dir) / "assets" / "shots" / f"{shot_id}.png"
        if img.exists():
            from PIL import Image
            iw, ih = Image.open(img).size
            scale = min(w / iw, h / ih)
            dw, dh = iw * scale, ih * scale
            pic = s.shapes.add_picture(str(img), px(x + (w - dw) / 2), px(y + (h - dh) / 2),
                                       px(dw), px(dh))
            pic.line.color.rgb = BORDER
            pic.line.width = Pt(0.75)
            pic.shadow.inherit = False
            return pic
    MISSING_SHOTS.append(shot_id)
    slot = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, px(x), px(y), px(w), px(h))
    slot.adjustments[0] = 0.03
    slot.fill.solid()
    slot.fill.fore_color.rgb = SHOT_BG
    slot.line.color.rgb = HAIRLINE
    slot.line.width = Pt(1.2)
    slot.line.dash_style = 4  # dash
    flat(slot)
    tf = slot.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run(p, f"{shot_id}.png", fs("caption"), bold=False, color=TEXT_SUB, font=MONO)
    p2 = para(tf, line=lh("caption"), space_after=0)
    p2.alignment = PP_ALIGN.CENTER
    run(p2, shot_desc, fs("caption"), bold=False, color=TEXT_SUB)
    return slot

def _find_noto_font():
    """Look for a NotoSansKR-Regular font file in candidate paths; return None if absent.
    This approximate lookup only supports wrapped_lines() width estimates; the render font
    is selected separately by global FONT or the content JSON "font" key."""
    names = ("NotoSansKR-Regular.ttf", "NotoSansKR-Regular.otf")
    roots = [
        Path.home() / "Library" / "Fonts",
        Path("/Library") / "Fonts",
        Path("C:/Windows/Fonts"),
    ]
    for root in roots:
        if not root.exists():
            continue
        for name in names:
            cand = root / name
            if cand.exists():
                return cand
    fonts_dir = Path("/usr/share/fonts")
    if fonts_dir.exists():
        for name in names:
            hit = next(fonts_dir.rglob(name), None)
            if hit:
                return hit
    return None


def wrapped_lines(text, box_w=CONTENT_W, tier="body"):
    """Count how many lines text wraps into within box_w.

    A fixed one-line gap below a theory slide lead or takeaway caused overlap
    when text wrapped to two lines. Count lines to adjust the spacing.
    Without PIL or a font file, estimate using character count × font size × 0.95."""
    if not text:
        return 0
    size = fs(tier)
    width_of = None
    font_path = _find_noto_font()
    if font_path is not None:
        try:
            from PIL import ImageFont
            font = ImageFont.truetype(str(font_path), size)
            width_of = font.getlength
        except Exception:
            width_of = None
    if width_of is None:
        width_of = lambda s: len(s) * size * 0.95
    n, cur = 1, ""
    for word in text.replace("**", "").split(" "):
        trial = word if not cur else cur + " " + word
        if width_of(trial) <= box_w:
            cur = trial
        else:
            n += 1
            cur = word
    return n

def _fig_box(s, x, y, w, h, title, points=None, *, accent=False, tint=False,
             title_tier="label", center=False):
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, px(x), px(y), px(max(8, w)), px(max(8, h)))
    box.adjustments[0] = 0.06
    if tint:
        box.fill.solid()
        box.fill.fore_color.rgb = ACCENT_TINT
    else:
        box.fill.background()
    box.line.color.rgb = ACCENT if accent else BORDER
    box.line.width = Pt(1.2 if accent else 1.0)
    flat(box)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = px(12)
    tf.margin_top = tf.margin_bottom = px(9)
    tf.vertical_anchor = MSO_ANCHOR.TOP if points else MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
    p.space_after = Pt(6 if points else 0)
    run(p, title, fs(title_tier), color=ACCENT_DARK if accent else TEXT)
    for t in (points or []):
        p2 = para(tf, line=lh("caption"), space_after=3)
        p2.alignment = PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
        run(p2, "▪  ", fs("caption"), bold=False, color=HAIRLINE)
        run(p2, t, fs("caption"), bold=False, color=TEXT)
    return box


def _fig_arrow_down(s, cx, y, h, *, accent=False):
    col = ACCENT if accent else HAIRLINE
    vline(s, cx, y, max(4, h - 8), color=col, weight=1.2)
    tri = s.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, px(cx - 5), px(y + h - 9), px(10), px(9))
    tri.rotation = 180
    tri.fill.solid(); tri.fill.fore_color.rgb = col; tri.line.fill.background(); flat(tri)


def _fig_arrow_right(s, x, cy, w, *, accent=False):
    col = ACCENT if accent else HAIRLINE
    arr = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, px(x), px(cy - 6), px(max(12, w)), px(12))
    arr.fill.solid(); arr.fill.fore_color.rgb = col; arr.line.fill.background(); flat(arr)


def _fig_connect(s, x1, y1, x2, y2, *, accent=False, dashed=False):
    """Right-angle connector from a hub to its branches."""
    col = ACCENT if accent else HAIRLINE
    mid = x1 + (x2 - x1) * 0.45
    for shp in (hline(s, x1, y1, mid - x1, color=col, weight=1.0),
                vline(s, mid, min(y1, y2), abs(y2 - y1), color=col, weight=1.0),
                hline(s, mid, y2, x2 - mid, color=col, weight=1.0)):
        if dashed:
            shp.line.dash_style = 4


def _alpha_fill(shape, color, pct):
    """Translucent fill makes overlapping circles darker automatically. Brightness is the only
    way to convey overlap in grayscale, so Venn diagrams need this."""
    from pptx.oxml.ns import qn
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    sf = shape._element.spPr.find(qn("a:solidFill"))
    clr = sf.find(qn("a:srgbClr"))
    clr.append(clr.makeelement(qn("a:alpha"), {"val": str(int(pct * 1000))}))
    return shape


def _fig_note(s, x, y, w, text):
    if not text:
        return y
    _, tf = textbox(s, x, y + 8, w, 22)
    run(para(tf, first=True, line=lh("caption")), text, fs("caption"), bold=False, color=TEXT_SUB)
    return y + 8 + round(fs("caption") * lh("caption")) * wrapped_lines(text, w, "caption")


def _note_h(spec):
    return 32 if spec.get("note") else 0


# ---------------------------------------------------------------- 14 presets

def _fig_two_panel(s, spec, rect):
    """Different left and right flows. arrows=False shows unordered items."""
    X, Y, W, H = rect
    gap = max(32, W * 0.05)
    col_w = (W - gap) / 2
    sides = (spec["left"], spec["right"])
    n = max(len(sd["nodes"]) for sd in sides)
    nh = _note_h(spec)
    body = H - 46 - nh                          # 46 = actual height used by col_label
    arrows = spec.get("arrows", True)
    arrow_h = min(30, max(16, body * 0.10)) if arrows else 14
    box_h = max(40, (body - arrow_h * (n - 1)) / n)
    # Compressed boxes make titles and bullets overlap the box below. Detect silent overlap here.
    # (2026-08-24 incident: stack compressed three-level boxes to 54px.)
    need = 34 + max(len(nd.get("points") or []) if isinstance(nd, dict) else 0
                    for sd in sides for nd in sd["nodes"]) * (round(fs("caption") * lh("caption")) + 3)
    if box_h < need:
        print(f"  ! two_panel box {int(box_h)}px < required {int(need)}px — text overlaps the box below. "
              f"Switch layout to split or full, or reduce the nodes", file=sys.stderr)
    for i, sd in enumerate(sides):
        x = X + (col_w + gap) * i
        accent = (i == 1)
        yy = col_label(s, x, Y, sd["label"], w=col_w)
        for j, node in enumerate(sd["nodes"]):
            title, pts = (node, None) if isinstance(node, str) else (node["title"], node.get("points"))
            _fig_box(s, x, yy, col_w, box_h, title, pts,
                     accent=accent, tint=accent and j == len(sd["nodes"]) - 1)
            yy += box_h
            if j < len(sd["nodes"]) - 1:
                if arrows:
                    _fig_arrow_down(s, x + col_w / 2, yy, arrow_h, accent=accent)
                yy += arrow_h
    vline(s, X + col_w + gap / 2, Y + 6, H - nh - 12)
    return _fig_note(s, X, Y + H - nh, W, spec.get("note"))


def _fig_layers(s, spec, rect):
    """Layers with distinct properties. Lower means further inside; inset=0 gives a flat stack."""
    X, Y, W, H = rect
    layers = spec["layers"]
    nh = _note_h(spec)
    body = H - nh
    gap = 10
    h = max(40, (body - gap * (len(layers) - 1)) / len(layers))
    inset = spec.get("inset", 20)
    yy = Y
    for i, lay in enumerate(layers):
        acc = bool(lay.get("accent"))
        pad = inset * i
        box = _fig_box(s, X + pad, yy, W - pad * 2, h, lay["label"], accent=acc, tint=acc)
        if lay.get("note"):
            p = box.text_frame.paragraphs[0]
            run(p, "      ", fs("caption"), bold=False)
            run(p, lay["note"], fs("caption"), bold=False, color=ACCENT_DARK if acc else TEXT_SUB)
        yy += h + gap
    return _fig_note(s, X, Y + body, W, spec.get("note"))


def _fig_timeline(s, spec, rect):
    """Execution and omissions at the same moments. Filled dots mean guaranteed execution."""
    X, Y, W, H = rect
    marks, rows = spec["marks"], spec["rows"]
    nh = _note_h(spec)
    body = H - nh
    lab_w = min(150, W * 0.18)
    track_x, track_w = X + lab_w, W - lab_w
    stepx = track_w / (len(marks) + 1)
    for i, m in enumerate(marks):
        cx = track_x + stepx * (i + 1)
        _, tf = textbox(s, cx - stepx / 2, Y, stepx, 20, align=PP_ALIGN.CENTER)
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        run(tf.paragraphs[0], m, fs("caption"), bold=False, color=TEXT_SUB)
    y2 = Y + 28
    row_h = min(96, max(44, (body - 28) / len(rows)))
    for r, rw in enumerate(rows):
        cy = y2 + row_h * r + row_h / 2
        acc = bool(rw.get("accent"))
        _, tf = textbox(s, X, cy - 12, lab_w - 14, 24)
        run(tf.paragraphs[0], rw["label"], fs("label"), color=ACCENT_DARK if acc else TEXT)
        hline(s, track_x, cy, track_w, color=ACCENT if acc else BORDER, weight=1.2 if acc else 0.75)
        for i, hit in enumerate(rw["hits"]):
            cx = track_x + stepx * (i + 1)
            dot = s.shapes.add_shape(MSO_SHAPE.OVAL, px(cx - 8), px(cy - 8), px(16), px(16))
            dot.fill.solid()
            dot.fill.fore_color.rgb = (ACCENT if acc else HAIRLINE) if hit else WHITE
            dot.line.color.rgb = ACCENT if acc else HAIRLINE
            dot.line.width = Pt(1.2); flat(dot)
    return _fig_note(s, X, Y + body, W, spec.get("note"))


def _fig_stages(s, spec, rect):
    """Left-to-right stages. taper creates a funnel; loop adds a dashed return path."""
    X, Y, W, H = rect
    stages = spec["stages"]
    nh = _note_h(spec)
    loop_h = 50 if spec.get("loop") else 0
    body = H - nh - loop_h
    n = len(stages)
    gap = max(26, W * 0.035)
    w = (W - gap * (n - 1)) / n
    taper = spec.get("taper")
    need = 60 + max(len(st.get("points") or []) for st in stages) * (round(fs("caption") * lh("caption")) + 7)
    h_full = max(64, min(body, max(need, body * 0.78) if taper else need))
    xs = []
    for i, st in enumerate(stages):
        x = X + (w + gap) * i
        xs.append(x)
        h = h_full * (1 - 0.45 * i / max(1, n - 1)) if taper else h_full
        acc = bool(st.get("accent")) or (taper and i == n - 1)
        _fig_box(s, x, Y + (h_full - h) / 2, w, h, st["title"], st.get("points"), accent=acc, tint=acc)
        if i < n - 1:
            _fig_arrow_right(s, x + w + 8, Y + h_full / 2, gap - 16)
    if spec.get("loop"):
        ly = Y + h_full + 24
        fx, lx = xs[0] + w / 2, xs[-1] + w / 2
        for shp in (vline(s, lx, Y + h_full, ly - (Y + h_full), color=ACCENT, weight=1.2),
                    hline(s, fx, ly, lx - fx, color=ACCENT, weight=1.2),
                    vline(s, fx, Y + h_full + 8, ly - (Y + h_full) - 8, color=ACCENT, weight=1.2)):
            shp.line.dash_style = 4
        up = s.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, px(fx - 6), px(Y + h_full), px(12), px(10))
        up.fill.solid(); up.fill.fore_color.rgb = ACCENT; up.line.fill.background(); flat(up)
        lbl_w = min(W, max(200, len(spec["loop"]) * 15 + 44))
        lb = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                px(X + W / 2 - lbl_w / 2), px(ly - 14), px(lbl_w), px(28))
        lb.adjustments[0] = 0.5
        lb.fill.solid(); lb.fill.fore_color.rgb = WHITE; lb.line.fill.background(); flat(lb)
        lb.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        lp = lb.text_frame.paragraphs[0]; lp.alignment = PP_ALIGN.CENTER
        run(lp, spec["loop"], fs("body"), color=ACCENT_DARK)
    return _fig_note(s, X, Y + body + loop_h, W, spec.get("note"))


def _fig_placemap(s, spec, rect):
    """Show where things sit within one screen. The frame itself is the metaphor."""
    X, Y, W, H = rect
    nh = _note_h(spec)
    body = H - nh
    lab_h = (int(fs("caption") * lh("caption")) + 6) if spec.get("frame_label") else 0
    if lab_h:
        _, tf = textbox(s, X, Y, W, lab_h - 4)
        run(tf.paragraphs[0], spec["frame_label"], fs("caption"), bold=False, color=HAIRLINE)
    fy = Y + lab_h
    frame_h = body - lab_h
    frame = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, px(X), px(fy), px(W), px(frame_h))
    frame.adjustments[0] = 0.03
    frame.fill.solid(); frame.fill.fore_color.rgb = SHOT_BG
    frame.line.color.rgb = BORDER; frame.line.width = Pt(1.0); flat(frame)
    pad = 14
    for a in spec["areas"]:
        _fig_box(s, X + pad + W * a["x"], fy + pad, W * a["w"] - pad * 2, frame_h - pad * 2,
                 a["label"], a.get("points"), accent=bool(a.get("accent")), tint=bool(a.get("accent")))
    return _fig_note(s, X, Y + body, W, spec.get("note"))


def _fig_cards(s, spec, rect):
    """N equal items with no priority, such as a four-product map.
    Wrap to two rows above five items."""
    X, Y, W, H = rect
    items = spec["cards"]
    nh = _note_h(spec)
    body = H - nh
    per = spec.get("per_row") or (len(items) if len(items) <= 4 else (len(items) + 1) // 2)
    rows = (len(items) + per - 1) // per
    gapx = max(18, W * 0.025)
    gapy = 16
    w = (W - gapx * (per - 1)) / per
    h = max(56, (body - gapy * (rows - 1)) / rows)
    for i, it in enumerate(items):
        r, c = divmod(i, per)
        _fig_box(s, X + (w + gapx) * c, Y + (h + gapy) * r, w, h,
                 it["title"], it.get("points"), accent=bool(it.get("accent")), tint=bool(it.get("accent")))
    return _fig_note(s, X, Y + body, W, spec.get("note"))


def _fig_hub(s, spec, rect):
    """One center applies to many places: instructions to every chat, a reference file to every output."""
    X, Y, W, H = rect
    spokes = spec["spokes"]
    nh = _note_h(spec)
    body = H - nh
    hub_w = W * 0.32
    sp_x = X + hub_w + max(48, W * 0.07)
    sp_w = X + W - sp_x
    gap = 14
    sh = max(44, (body - gap * (len(spokes) - 1)) / len(spokes))
    hub_h = min(body, max(80, body * 0.5))
    hub_cy = Y + body / 2
    _fig_box(s, X, hub_cy - hub_h / 2, hub_w, hub_h, spec["hub"]["title"],
             spec["hub"].get("points"), accent=True, tint=True)
    for i, sp in enumerate(spokes):
        yy = Y + (sh + gap) * i
        title, pts = (sp, None) if isinstance(sp, str) else (sp["title"], sp.get("points"))
        _fig_connect(s, X + hub_w, hub_cy, sp_x, yy + sh / 2, accent=True, dashed=True)
        _fig_box(s, sp_x, yy, sp_w, sh, title, pts)
    return _fig_note(s, X, Y + body, W, spec.get("note"))


def _fig_branch(s, spec, rect):
    """One condition splits the path, for fallback rules or decision branches."""
    X, Y, W, H = rect
    nh = _note_h(spec)
    body = H - nh
    cond_w = W * 0.3
    br_x = X + cond_w + max(56, W * 0.08)
    br_w = X + W - br_x
    branches = spec["branches"][:3]
    gap = 18
    bh = max(50, (body - gap * (len(branches) - 1)) / len(branches))
    cy = Y + body / 2
    ch = min(body, max(72, body * 0.42))
    _fig_box(s, X, cy - ch / 2, cond_w, ch, spec["condition"], spec.get("condition_points"), center=False)
    for i, br in enumerate(branches):
        yy = Y + (bh + gap) * i
        acc = bool(br.get("accent"))
        _fig_connect(s, X + cond_w, cy, br_x, yy + bh / 2, accent=acc)
        if br.get("edge"):
            _, tf = textbox(s, X + cond_w + 6, yy + bh / 2 - 26, br_x - X - cond_w - 6, 20)
            run(tf.paragraphs[0], br["edge"], fs("caption"), bold=False,
                color=ACCENT_DARK if acc else TEXT_SUB)
        _fig_box(s, br_x, yy, br_w, bh, br["title"], br.get("points"), accent=acc, tint=acc)
    return _fig_note(s, X, Y + body, W, spec.get("note"))


def _fig_nested(s, spec, rect):
    """Containment from outside inward: chats within a project, records within a session."""
    X, Y, W, H = rect
    rings = spec["rings"]
    nh = _note_h(spec)
    body = H - nh
    n = len(rings)
    stepx = (W * 0.30) / max(1, n - 1) if n > 1 else 0
    stepy = (body * 0.30) / max(1, n - 1) if n > 1 else 0
    # Keep outer-ring labels and captions clear of the inner ring.
    ring_head = 10 + int(fs("label") * lh("label")) + 2 + (20 if any(r.get("note") for r in rings) else 0) + 8
    if n > 1:
        stepy = max(stepy, min(ring_head, (body - 80) / (2 * (n - 1))))
    for i, ring in enumerate(rings):
        acc = bool(ring.get("accent")) or i == n - 1
        x, y = X + stepx * i, Y + stepy * i
        w, h = W - stepx * 2 * i, body - stepy * 2 * i
        box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, px(x), px(y), px(w), px(h))
        box.adjustments[0] = 0.05
        box.fill.solid()
        box.fill.fore_color.rgb = ACCENT_TINT if acc else (SHOT_BG if i == 0 else WHITE)
        box.line.color.rgb = ACCENT if acc else BORDER
        box.line.width = Pt(1.2 if acc else 1.0); flat(box)
        label_h = int(fs("label") * lh("label")) + 2
        _, tf = textbox(s, x + 14, y + 10, w - 28, label_h)
        run(tf.paragraphs[0], ring["label"], fs("label"), color=ACCENT_DARK if acc else TEXT)
        if ring.get("note"):
            _, tf = textbox(s, x + 14, y + 10 + label_h, w - 28, 20)
            run(tf.paragraphs[0], ring["note"], fs("caption"), bold=False, color=TEXT_SUB)
    return _fig_note(s, X, Y + body, W, spec.get("note"))


def _fig_matrix(s, spec, rect):
    """2x2 matrix for two decision axes. Apply accent to one highlighted cell only."""
    X, Y, W, H = rect
    nh = _note_h(spec)
    body = H - nh
    # Axis-label space follows font size. Fixed dimensions let enlarged labels cover cells.
    ax_w = round(fs("label") * lh("label")) + 22  # Vertical-axis label width (vertical text)
    ax_h = round(fs("label") * lh("label")) + 8  # Horizontal-axis label height
    gx, gy = X + ax_w, Y + ax_h
    gw, gh = W - ax_w, body - ax_h
    gap = 12
    cw, chh = (gw - gap) / 2, (gh - gap) / 2
    cols, rowsl = spec["cols"], spec["rows"]
    for c in range(2):
        _, tf = textbox(s, gx + (cw + gap) * c, Y, cw, ax_h - 6, align=PP_ALIGN.CENTER)
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        run(tf.paragraphs[0], cols[c], fs("label"), color=TEXT_SUB)
    for r in range(2):
        # Set the vertical axis vertically (confirmed 2026-08-31). Horizontal long labels
        # wrap across lines, consume axis width, and obscure their relationship to cells.
        _, tf = textbox(s, X, gy + (chh + gap) * r, ax_w - 16, chh,
                        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        tf._bodyPr.set("vert", "eaVert")
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        run(tf.paragraphs[0], rowsl[r], fs("label"), color=TEXT_SUB)
    for i, cell in enumerate(spec["cells"][:4]):
        r, c = divmod(i, 2)
        acc = bool(cell.get("accent"))
        _fig_box(s, gx + (cw + gap) * c, gy + (chh + gap) * r, cw, chh,
                 cell["title"], cell.get("points"), accent=acc, tint=acc)
    return _fig_note(s, X, Y + body, W, spec.get("note"))


def _fig_bars(s, spec, rect):
    """Comparison bars. Use only numbers supported by sources."""
    X, Y, W, H = rect
    bars = spec["bars"]
    nh = _note_h(spec)
    body = H - nh
    lab_w = min(220, W * 0.26)
    val_w = 110
    track_x = X + lab_w
    track_w = W - lab_w - val_w
    top = max(v["value"] for v in bars) or 1
    gap = 14
    bh = min(56, max(26, (body - gap * (len(bars) - 1)) / len(bars)))
    for i, b in enumerate(bars):
        yy = Y + (bh + gap) * i
        acc = bool(b.get("accent"))
        _, tf = textbox(s, X, yy + bh / 2 - 12, lab_w - 14, 24)
        run(tf.paragraphs[0], b["label"], fs("body"), color=ACCENT_DARK if acc else TEXT)
        bw = max(6, track_w * b["value"] / top)
        bar = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, px(track_x), px(yy + 4), px(bw), px(bh - 8))
        bar.adjustments[0] = 0.18
        bar.fill.solid(); bar.fill.fore_color.rgb = ACCENT if acc else BORDER
        bar.line.fill.background(); flat(bar)
        _, tf = textbox(s, track_x + bw + 12, yy + bh / 2 - 12, val_w, 24)
        run(tf.paragraphs[0], b.get("display") or str(b["value"]), fs("body"),
            color=ACCENT_DARK if acc else TEXT_SUB)
    return _fig_note(s, X, Y + body, W, spec.get("note"))


def _fig_area(s, spec, rect):
    """Stacked area for shares or totals over time, beyond bars or timeline.
    Stack bottom to top, with the focus series at the bottom; only a straight-baseline band
    allows direct size comparisons. Start y at 0 because area represents magnitude.
    Label band endpoints directly instead of a legend. Use sourced numbers."""
    X, Y, W, H = rect
    series = spec["series"][:3]
    if len(spec["series"]) > 3:
        print("  ! area supports up to 3 stacked series — extras are discarded. Group the rest as 'Other'",
              file=sys.stderr)
    xl = spec["x_labels"]
    n = len(xl)
    nh = _note_h(spec)
    body = H - nh
    lab_w = 150                                  # Right-hand endpoint-label column
    ax_h = 30                                    # x-label row
    pw, ph = W - lab_w, body - ax_h
    top = (spec.get("y_max") or
           max(sum(sr["values"][i] for sr in series) for i in range(n))) * 1.06 or 1
    xs = [X + pw * i / (n - 1) for i in range(n)]

    def ypos(v):
        return Y + ph - ph * v / top

    for frac in (1 / 3, 2 / 3):                  # Two unlabeled grid lines plus the baseline
        hline(s, X, Y + ph * frac, pw, color=HAIRLINE, weight=0.75)
    hline(s, X, Y + ph, pw, color=BORDER, weight=1.0)

    cum = [0.0] * n
    prev_y = [Y + ph] * n
    labels = []
    for sr in series:
        acc = bool(sr.get("accent"))
        cum = [c + v for c, v in zip(cum, sr["values"])]
        ys = [ypos(c) for c in cum]
        pts = list(zip(xs, ys)) + list(zip(reversed(xs), reversed(prev_y)))
        fb = s.shapes.build_freeform(pts[0][0], pts[0][1], scale=9525)
        fb.add_line_segments(pts[1:], close=True)
        band = fb.convert_to_shape()
        _alpha_fill(band, ACCENT if acc else HAIRLINE, 26 if acc else 16)
        band.line.fill.background(); flat(band)
        fb = s.shapes.build_freeform(xs[0], ys[0], scale=9525)   # Draw the upper boundary separately
        fb.add_line_segments(list(zip(xs, ys))[1:], close=False)
        edge = fb.convert_to_shape()
        edge.fill.background()
        edge.line.color.rgb = ACCENT if acc else HAIRLINE
        edge.line.width = Pt(1.6 if acc else 1.0); flat(edge)
        labels.append(((ys[-1] + prev_y[-1]) / 2, sr, acc))
        prev_y = ys

    # Endpoint labels: enforce spacing from the top to avoid overlap between thin bands.
    lab_h, sep = 44, 50
    labels.sort(key=lambda t: t[0])              # Start at the top (small y)
    adj = []
    for cy, sr, acc in labels:
        if adj and cy - adj[-1][0] < sep:
            cy = adj[-1][0] + sep
        adj.append([cy, sr, acc])
    over = adj[-1][0] - (Y + ph - lab_h / 2)
    if over > 0:                                 # If labels extend below the bottom, shift the whole group upward
        for t in adj:
            t[0] -= over
    for cy, sr, acc in adj:
        _, tf = textbox(s, X + pw + 10, cy - lab_h / 2, lab_w - 10, lab_h)
        run(tf.paragraphs[0], sr["label"], fs("label"), color=ACCENT_DARK if acc else TEXT)
        if sr.get("display"):
            run(para(tf, line=lh("caption")), sr["display"], fs("caption"), bold=False, color=TEXT_SUB)

    idxs = (0, n // 2, n - 1) if n > 4 else range(n)   # Show only the first, middle, and last x labels
    for i in idxs:
        _, tf = textbox(s, max(X, xs[i] - 60), Y + ph + 6, 120, 22)
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if i == 0 else (PP_ALIGN.RIGHT if i == n - 1 else PP_ALIGN.CENTER)
        run(p, xl[i], fs("caption"), bold=False, color=TEXT_SUB)
    return _fig_note(s, X, Y + body, W, spec.get("note"))


def _fig_kpi(s, spec, rect):
    """KPI card row: large numbers, deltas, and comparison bases, a quantitative cards variant.
    Direction uses ▲▼ rather than color (grayscale principle). At most three cards,
    with accent on one focus card. Always include the delta comparison basis.
    Use one or two sparklines/progress indicators per row. Use sourced numbers."""
    X, Y, W, H = rect
    cards = spec["cards"]
    if len(cards) > 3:
        print("  ! kpi supports up to 3 cards per slide — extras are discarded. Use a table for 5 or more",
              file=sys.stderr)
        cards = cards[:3]
    nh = _note_h(spec)
    body = H - nh
    gap = 24
    cw = (W - gap * (len(cards) - 1)) / len(cards)
    ch = min(body, 260)
    yc = Y + (body - ch) / 2
    pad = 20
    for i, c in enumerate(cards):
        acc = bool(c.get("accent"))
        x = X + (cw + gap) * i
        box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, px(x), px(yc), px(cw), px(ch))
        box.adjustments[0] = 0.05
        if acc:
            box.fill.solid(); box.fill.fore_color.rgb = ACCENT_TINT
        else:
            box.fill.background()
        box.line.color.rgb = ACCENT if acc else BORDER
        box.line.width = Pt(1.2 if acc else 1.0); flat(box)
        _, tf = textbox(s, x + pad, yc + pad, cw - pad * 2, 26)
        run(tf.paragraphs[0], c["label"], fs("label"), color=TEXT_SUB)
        _, tf = textbox(s, x + pad, yc + pad + 36, cw - pad * 2, 56)
        p = tf.paragraphs[0]
        run(p, str(c["value"]), fs("title"), color=ACCENT_DARK if acc else TEXT)
        if c.get("unit"):
            run(p, "  " + c["unit"], fs("body"), bold=False, color=TEXT_SUB)
        if c.get("delta"):
            _, tf = textbox(s, x + pad, yc + pad + 104, cw - pad * 2, 24)
            p = tf.paragraphs[0]
            run(p, c["delta"], fs("body"), color=ACCENT_DARK if acc else TEXT)
            if c.get("basis"):
                run(p, "  " + c["basis"], fs("body"), bold=False, color=TEXT_SUB)
        vy = yc + ch - pad - 34
        if c.get("progress") is not None:
            track = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, px(x + pad), px(vy + 14), px(cw - pad * 2), px(10))
            track.fill.solid(); track.fill.fore_color.rgb = SHOT_BG
            track.line.fill.background(); flat(track)
            fw = max(10, (cw - pad * 2) * max(0.0, min(1.0, float(c["progress"]))))
            bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, px(x + pad), px(vy + 14), px(fw), px(10))
            bar.fill.solid(); bar.fill.fore_color.rgb = ACCENT if acc else BORDER
            bar.line.fill.background(); flat(bar)
        elif c.get("spark"):
            vals = [float(v) for v in c["spark"]]
            span = (max(vals) - min(vals)) or 1
            sw, sh_ = cw - pad * 2, 30
            pts = [(x + pad + sw * j / (len(vals) - 1),
                    vy + sh_ - sh_ * (v - min(vals)) / span) for j, v in enumerate(vals)]
            fb = s.shapes.build_freeform(pts[0][0], pts[0][1], scale=9525)
            fb.add_line_segments(pts[1:], close=False)
            sp = fb.convert_to_shape()
            sp.fill.background()
            sp.line.color.rgb = ACCENT if acc else HAIRLINE
            sp.line.width = Pt(1.5); flat(sp)
    return _fig_note(s, X, Y + body, W, spec.get("note"))


def _venn_label(s, cx, cy, w, label, points, *, acc=False, tier="label"):
    """Circle label. Center it vertically, where the circle is widest."""
    h = 24 + (round(fs("caption") * lh("caption")) + 3) * len(points or [])
    _, tf = textbox(s, cx - w / 2, cy - h / 2, w, h, align=PP_ALIGN.CENTER)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run(p, label, fs(tier), color=ACCENT_DARK if acc else TEXT)
    for t in (points or []):
        p2 = para(tf, line=lh("caption"), space_after=3)
        p2.alignment = PP_ALIGN.CENTER
        run(p2, t, fs("caption"), bold=False, color=TEXT_SUB)


def _fig_venn(s, spec, rect):
    """Overlapping sets, a nested variant: nested means complete containment,
    while venn means partial intersection. Two or three circles.

    Translucent fills convey grayscale overlap; intersections become one shade darker."""
    X, Y, W, H = rect
    sets = spec["sets"][:3]
    nh = _note_h(spec)
    body = H - nh
    ov = spec.get("overlap")
    n = len(sets)

    if n == 2:
        # Diameter d, center spacing 0.70d (30% overlap), total width 1.70d
        d = min(body, W / 1.70)
        r = d / 2
        cy = Y + body / 2
        mid = X + W / 2
        cxs = [mid - 0.35 * d, mid + 0.35 * d]
        lab_w = d * 0.62
        lab_pos = [(cxs[0] - r * 0.42, cy), (cxs[1] + r * 0.42, cy)]
        ov_pos = (mid, cy)
        ov_w = d * 0.32
    else:
        d = min(body * 0.70, W * 0.58)
        r = d / 2
        cx0, cy0 = X + W / 2, Y + body / 2
        off = d * 0.27
        cxs = [cx0 - off, cx0 + off, cx0]
        cys = [cy0 - off * 0.92, cy0 - off * 0.92, cy0 + off * 0.92]
        lab_w = d * 0.52
        lab_pos = [(cx0 - off - r * 0.44, cy0 - off * 1.30),
                   (cx0 + off + r * 0.44, cy0 - off * 1.30),
                   (cx0, cy0 + off * 1.66)]      # Move the lower-circle label down to avoid the intersection
        ov_pos = (cx0, cy0 - off * 0.10)
        # The three-circle intersection is narrow. Use a wide single-line box and a short label.
        # (Overflow overlaps the lower-circle label; observed 2026-08-24.)
        ov_w = d * 0.50

    for i, st in enumerate(sets):
        cx = cxs[i]
        cy_i = cy if n == 2 else cys[i]
        acc = bool(st.get("accent"))
        c = s.shapes.add_shape(MSO_SHAPE.OVAL, px(cx - r), px(cy_i - r), px(d), px(d))
        _alpha_fill(c, HAIRLINE, 20)
        c.line.color.rgb = ACCENT if acc else HAIRLINE
        c.line.width = Pt(1.6 if acc else 1.0)
        flat(c)

    for i, st in enumerate(sets):
        _venn_label(s, lab_pos[i][0], lab_pos[i][1], lab_w,
                    st["label"], st.get("points"), acc=bool(st.get("accent")))
    if ov:
        _venn_label(s, ov_pos[0], ov_pos[1], ov_w,
                    ov["label"], ov.get("points"), acc=True, tier="body")
    return _fig_note(s, X, Y + body, W, spec.get("note"))


FIGURES = {
    "two_panel": _fig_two_panel,
    "layers": _fig_layers,
    "timeline": _fig_timeline,
    "stages": _fig_stages,
    "placemap": _fig_placemap,
    "cards": _fig_cards,
    "hub": _fig_hub,
    "branch": _fig_branch,
    "nested": _fig_nested,
    "venn": _fig_venn,
    "matrix": _fig_matrix,
    "bars": _fig_bars,
    "area": _fig_area,
    "kpi": _fig_kpi,
}


def _fig_aside(s, aside, x, y, w):
    """Text beside or below a diagram. Include only what the diagram cannot convey.
    Use one tier below body bullets so side text does not compete with the diagram."""
    tier = aside.get("tier", "caption")
    yy = col_label(s, x, y, aside["label"], w=w) if aside.get("label") else y
    if aside.get("lead"):
        _, tf = textbox(s, x, yy, w, 24)
        run(para(tf, first=True, line=lh(tier)), aside["lead"], fs(tier), bold=False, color=TEXT)
        yy += round(fs(tier) * lh(tier)) * wrapped_lines(aside["lead"], w, tier=tier) + 18
    if aside.get("points"):
        bullets(s, x, yy, w, aside["points"], size=fs(tier), line=lh(tier), tier=tier)
    return yy

def _shot_block(s, th, y, base_dir, reserve=0):
    """Screenshot: show functions requiring visual inspection instead of describing them in prose.
    Without an image, shot_slot shows a filename and description for the user to fill later."""
    sh = th["shot"]
    if sh.get("layout") == "top":
        return _shot_top(s, sh, y, base_dir, reserve)
    h = sh.get("h", 244)
    left_w = int(CONTENT_W * 0.54)
    right_x = PAD_X + left_w + 36
    right_w = CONTENT_W - left_w - 36

    shot_slot(s, PAD_X, y, left_w, h, sh["shot_id"], sh["shot_desc"], base_dir)
    yy = col_label(s, right_x, y, sh["label"], w=right_w) if sh.get("label") else y
    if sh.get("points"):
        bullets(s, right_x, yy, right_w, sh["points"])
    return y + h



def _shot_top(s, sh, y, base_dir, reserve=0):
    """Full-width screenshot above two columns of explanation.
    A side split shrinks 4:3 captures. Use this layout when the screen is the focus."""
    cols = sh["columns"]
    tier = sh.get("desc_tier", "caption")     # The screenshot is the focus, so use a lower tier for explanations
    step = round(fs(tier) * lh(tier))
    gap = 40
    col_w = (CONTENT_W - gap) / 2
    # Measure actual height: col_label 46 + (line count x step + 9) per bullet.
    # Without line counts, the takeaway overlaps two-line bullets.
    desc_h = 46 + max(bullets_height(c["points"], col_w, tier=tier) for c in cols)
    # Do not set a minimum height. Use remaining space; a shortage means too much content.
    # (A fixed minimum caused overflow.)
    h = sh.get("h") or ((CANVAS_H - 54 - 24) - 30 - y - desc_h - reserve)
    if h < 120:
        print(f"  ! Top screenshot height {int(h)}px — insufficient space for the main screen. "
              f"Shorten the explanation or takeaway", file=sys.stderr)
    shot_slot(s, PAD_X, y, CONTENT_W, h, sh["shot_id"], sh["shot_desc"], base_dir)
    yy = y + h + 22
    for i, c in enumerate(cols[:2]):
        x = PAD_X + (col_w + gap) * i
        if i:
            vline(s, PAD_X + col_w + gap / 2, yy - 4, desc_h - 12)
        by = col_label(s, x, yy, c["label"], w=col_w)
        bullets(s, x, by, col_w, c["points"], size=fs(tier), line=lh(tier), tier=tier)
    return yy + desc_h


def _figure_block(s, th, y, avail):
    """layout allocates diagram space; the diagram function draws only within it.
      full  : full width (default)
      split : diagram left + explanation right
      stack : diagram above + two-column explanation below
    """
    spec = th["figure"]
    fn = FIGURES.get(spec.get("preset"))
    if fn is None:
        raise SystemExit(f"Unknown diagram preset: {spec.get('preset')!r} (available: {', '.join(FIGURES)})")
    aside = spec.get("aside")
    # The default is split. A left diagram with right-hand text is more common
    # than a standalone full-width diagram.
    # Specify "stack" in JSON for wide diagrams (stages, timeline, bars, two_panel).
    layout = spec.get("layout") or ("split" if aside else "full")
    if layout == "split" and aside:
        ratio = spec.get("ratio", 0.58)
        gap = 44
        fw = CONTENT_W * ratio - gap / 2
        fn(s, spec, (PAD_X, y, fw, avail))
        _fig_aside(s, aside, PAD_X + fw + gap, y, CONTENT_W - fw - gap)
        return y + avail
    if layout == "stack" and aside:
        desc_h = 46 + bullets_height(aside.get("points") or [], CONTENT_W, tier="caption")
        fh = max(120, avail - desc_h - 20)
        fn(s, spec, (PAD_X, y, CONTENT_W, fh))
        _fig_aside(s, aside, PAD_X, y + fh + 20, CONTENT_W)
        return y + avail
    return fn(s, spec, (PAD_X, y, CONTENT_W, avail))


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])

# ================================================================ Talk and lecture decks (variable length)
# Render directly from the JSON "slides" array.
# Structure: cover → [section divider → content slides] x N → EOD divider (optional Q&A).
# Obtain size and spacing only through TYPE names.

def _headline_block(slide, title, subhead=None, runhead=None):
    """Slide title and optional subhead. Return the body start y."""
    bottom = headline(slide, title, runhead)
    if subhead:
        _, tf = textbox(slide, PAD_X, bottom + 16, CONTENT_W, 26)
        # Reference measurements: one or two lines of full prose, not a short subtitle label.
        # Use body color rather than gray (confirmed 2026-08-31).
        run(para(tf, first=True, line=lh("heading")), subhead, fs("heading"),
            bold=False, color=TEXT)
        return bottom + 54
    return bottom


def talk_cover(prs, d, s, spec):
    # A cover shot_id places an image below the text.
    if spec.get("shot_id"):
        img_h = spec.get("shot_h", 250)
        shot_slot(s, PAD_X + CONTENT_W / 2 - 300, CANVAS_H - img_h - 76, 600, img_h,
                  spec["shot_id"], spec.get("shot_desc", ""), d.get("_dir"))
        cy = (CANVAS_H - img_h - 76) / 2 + 24
        _, tf = textbox(s, PAD_X, cy - 96, CONTENT_W, 26, align=PP_ALIGN.CENTER)
        run(tf.paragraphs[0], spec["event"], fs("label"), color=MARK)
        _, tf = textbox(s, PAD_X, cy - 58, CONTENT_W, 24, align=PP_ALIGN.CENTER)
        run(tf.paragraphs[0], spec["meta"], fs("label"), bold=False, color=TEXT_SUB)
        _, tf = textbox(s, PAD_X, cy - 12, CONTENT_W, 80, align=PP_ALIGN.CENTER)
        run(para(tf, first=True, line=lh("display")), spec["title"], fs("display"), color=TEXT)
        if spec.get("speaker"):
            _, tf = textbox(s, PAD_X, cy + 74, CONTENT_W, 24, align=PP_ALIGN.CENTER)
            run(tf.paragraphs[0], spec["speaker"], fs("label"), bold=False, color=TEXT_SUB)
        return
    cy = CANVAS_H / 2
    _, tf = textbox(s, PAD_X, cy - 132, CONTENT_W, 26, align=PP_ALIGN.CENTER)
    run(tf.paragraphs[0], spec["event"], fs("label"), color=MARK)

    _, tf = textbox(s, PAD_X, cy - 92, CONTENT_W, 24, align=PP_ALIGN.CENTER)
    run(tf.paragraphs[0], spec["meta"], fs("label"), bold=False, color=TEXT_SUB)

    _, tf = textbox(s, PAD_X, cy - 40, CONTENT_W, 96, align=PP_ALIGN.CENTER)
    p = para(tf, first=True, line=lh("display"))
    run(p, spec["title"], fs("display"), color=TEXT)

    if spec.get("speaker"):
        _, tf = textbox(s, PAD_X, cy + 76, CONTENT_W, 24, align=PP_ALIGN.CENTER)
        run(tf.paragraphs[0], spec["speaker"], fs("label"), bold=False, color=TEXT_SUB)


def talk_divider(prs, d, s, spec):
    """Shared section, EOD, and Q&A dividers. White background; accent on labels only."""
    cy = CANVAS_H / 2
    if spec.get("label"):
        _, tf = textbox(s, PAD_X, cy - 106, CONTENT_W, 24, align=PP_ALIGN.CENTER)
        run(tf.paragraphs[0], spec["label"], fs("label"), color=MARK)
    _, tf = textbox(s, PAD_X, cy - 62, CONTENT_W, 96, align=PP_ALIGN.CENTER)
    run(para(tf, first=True, line=lh("display")), spec["title"], fs("display"), color=TEXT)
    # Toggle the divider line independently of sub. Previously it vanished without sub.
    if spec.get("rule", True):
        hline(s, PAD_X + CONTENT_W / 2 - 120, cy + 42, 240)
    if spec.get("sub"):
        _, tf = textbox(s, PAD_X, cy + 62, CONTENT_W, 26, align=PP_ALIGN.CENTER)
        run(tf.paragraphs[0], spec["sub"], fs("body"), bold=False, color=TEXT_SUB)


def talk_bullets(prs, d, s, spec):
    y = _headline_block(s, spec["title"], spec.get("subhead"), spec.get("runhead"))
    y += 34
    if spec.get("lead"):
        _, tf = textbox(s, PAD_X, y, CONTENT_W, 26)
        run(para(tf, first=True, line=lh("heading")), spec["lead"], fs("heading"), color=TEXT)
        y += 46
    bullets(s, PAD_X, y, CONTENT_W, spec["items"], gap=14,
            marker=spec.get("marker", MARKER_DEFAULT))
    if spec.get("note"):
        _, tf = textbox(s, PAD_X, CANVAS_H - 96, CONTENT_W, 20)
        run(tf.paragraphs[0], spec["note"], fs("caption"), bold=False, color=TEXT_SUB)


def talk_split(prs, d, s, spec):
    """Two-column contrast: AS-IS/TO-BE, in/out of scope, problem/solution."""
    y = _headline_block(s, spec["title"], spec.get("subhead"), spec.get("runhead"))
    y += 34
    gap = 56
    col_w = (CONTENT_W - gap) / 2
    for i, col in enumerate(spec["columns"]):
        x = PAD_X + (col_w + gap) * i
        if i:
            vline(s, PAD_X + col_w + gap / 2, y - 6, 300)
        cy = col_label(s, x, y, col["label"], w=col_w)
        bullets(s, x, cy, col_w, col["items"], gap=13,
                marker=spec.get("marker", MARKER_DEFAULT))
    if spec.get("note"):
        _, tf = textbox(s, PAD_X, CANVAS_H - 96, CONTENT_W, 20)
        run(tf.paragraphs[0], spec["note"], fs("caption"), bold=False, color=TEXT_SUB)


def talk_table(prs, d, s, spec):
    """Comparison table: show contrasting concepts in a table rather than prose."""
    y = _headline_block(s, spec["title"], spec.get("subhead"), spec.get("runhead"))
    y += 30
    cols = spec["header"]
    widths = spec.get("widths") or [1] * len(cols)
    unit = CONTENT_W / sum(widths)
    xs, acc = [], PAD_X
    for w in widths:
        xs.append(acc)
        acc += w * unit

    # Calculate row height from the scale. Fixed px lets dividers cross enlarged body text.
    head_h = int(fs("label") * lh("label")) + 6
    for i, h in enumerate(cols):
        _, tf = textbox(s, xs[i], y, widths[i] * unit - 18, head_h)
        run(tf.paragraphs[0], h, fs("label"), color=TEXT)
    y += head_h + 8
    hline(s, PAD_X, y, CONTENT_W, color=ACCENT, weight=1.5)
    y += 12

    line_h = int(fs("body") * lh("body"))
    row_h = spec.get("row_h", line_h + 20)
    for r, row in enumerate(spec["rows"]):
        for i, cell in enumerate(row):
            _, tf = textbox(s, xs[i], y, widths[i] * unit - 18, line_h + 6)
            p = para(tf, first=True, line=lh("body"))
            for seg, strong in normalize(cell):
                run(p, seg, fs("body"), bold=strong, color=TEXT if strong else TEXT_SUB)
        y += row_h
        if r < len(spec["rows"]) - 1:
            hline(s, PAD_X, y - 6, CONTENT_W)
    if spec.get("note"):
        _, tf = textbox(s, PAD_X, CANVAS_H - 96, CONTENT_W, 20)
        run(tf.paragraphs[0], spec["note"], fs("caption"), bold=False, color=TEXT_SUB)


def talk_process(prs, d, s, spec):
    """Process diagram: automatically arrange ordered stages horizontally."""
    y = _headline_block(s, spec["title"], spec.get("subhead"), spec.get("runhead"))
    nodes = spec["nodes"]
    n = len(nodes)
    gap = 26
    node_w = (CONTENT_W - gap * (n - 1)) / n
    node_h = 132
    oy = y + 96

    for i, nd in enumerate(nodes):
        x = PAD_X + (node_w + gap) * i
        box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, px(x), px(oy), px(node_w), px(node_h))
        box.adjustments[0] = 0.08
        focal = nd.get("focal")
        if focal == "fill":
            box.fill.solid()
            box.fill.fore_color.rgb = ACCENT
            box.line.color.rgb = ACCENT
        elif focal == "outline":
            box.fill.background()
            box.line.color.rgb = ACCENT
            box.line.width = Pt(1.5)
        else:
            box.fill.background()
            box.line.color.rgb = BORDER
            box.line.width = Pt(1.0)
        flat(box)
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = px(14)
        tf.margin_top = tf.margin_bottom = px(12)
        tf.vertical_anchor = MSO_ANCHOR.TOP
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        p.line_spacing = lh("label")
        p.space_after = Pt(6)
        run(p, f'{i + 1}  {nd["title"]}', fs("label"),
            color=WHITE if focal == "fill" else (ACCENT_DARK if focal == "outline" else TEXT))
        p2 = para(tf, line=lh("body"))
        p2.alignment = PP_ALIGN.LEFT
        run(p2, nd["sub"], fs("body"), bold=False,
            color=RGBColor(0xD7, 0xE4, 0xFF) if focal == "fill" else TEXT_SUB)

        if i < n - 1:
            arr = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW,
                                     px(x + node_w + 5), px(oy + node_h / 2 - 6),
                                     px(gap - 10), px(12))
            arr.fill.solid()
            arr.fill.fore_color.rgb = HAIRLINE
            arr.line.fill.background()
            flat(arr)

    by = oy + node_h + 30
    if spec.get("input"):
        _, tf = textbox(s, PAD_X, by, CONTENT_W / 2, 20)
        run(tf.paragraphs[0], spec["input"], fs("body"), bold=False, color=TEXT_SUB)
    if spec.get("output"):
        _, tf = textbox(s, PAD_X + CONTENT_W / 2, by, CONTENT_W / 2, 20, align=PP_ALIGN.RIGHT)
        run(tf.paragraphs[0], spec["output"], fs("body"), bold=False, color=TEXT_SUB)
    if spec.get("note"):
        _, tf = textbox(s, PAD_X, by + 34, CONTENT_W, 20)
        run(tf.paragraphs[0], spec["note"], fs("caption"), bold=False, color=TEXT_SUB)


def talk_steps(prs, d, s, spec):
    """Sequential procedure: numbered list with numbering fixed by purpose."""
    y = _headline_block(s, spec["title"], spec.get("subhead"), spec.get("runhead"))
    y += 30
    if spec.get("lead"):
        _, tf = textbox(s, PAD_X, y, CONTENT_W, 26)
        run(para(tf, first=True, line=lh("heading")), spec["lead"], fs("heading"), color=TEXT)
        y += 44

    items = spec["items"]
    has_desc = any(isinstance(it, dict) and it.get("desc") for it in items)
    # Calculate name-row height from the body scale. A fixed 27px in rooms (20pt body)
    # makes descriptions overlap the names.
    name_h = int(TYPE["body"][0] * TYPE["body"][1]) + 4
    desc_h = int(TYPE["caption"][0] * TYPE["caption"][1]) + 2
    row_h = spec.get("row_h", (name_h + desc_h + 14) if has_desc else (name_h + 16))
    for i, it in enumerate(items):
        name = it["name"] if isinstance(it, dict) else it
        desc = it.get("desc") if isinstance(it, dict) else None
        _, tf = textbox(s, PAD_X, y, 44, 24)
        run(para(tf, first=True, line=lh("body")), f"{i + 1}", fs("body"), color=ACCENT_DARK)
        _, tf = textbox(s, PAD_X + 44, y, CONTENT_W - 44, 24)
        p = para(tf, first=True, line=lh("body"))
        for seg, strong in normalize(name):
            run(p, seg, fs("body"), bold=strong, color=TEXT if strong else TEXT_SUB)
        if desc:
            _, tf = textbox(s, PAD_X + 44, y + name_h, CONTENT_W - 44, desc_h)
            run(para(tf, first=True, line=lh("caption")), desc, fs("caption"),
                bold=False, color=TEXT_SUB)
        y += row_h
        if i < len(items) - 1:
            hline(s, PAD_X, y - 12, CONTENT_W)
    if spec.get("note"):
        _, tf = textbox(s, PAD_X, CANVAS_H - 96, CONTENT_W, 20)
        run(tf.paragraphs[0], spec["note"], fs("caption"), bold=False, color=TEXT_SUB)


def talk_recap(prs, d, s, spec):
    """Recap before EOD: numbered key points and an optional handoff path."""
    y = _headline_block(s, spec["title"], spec.get("subhead"), spec.get("runhead"))
    y += 34
    ly = col_label(s, PAD_X, y, spec.get("label", "Key points"), w=CONTENT_W)
    _, tf = textbox(s, PAD_X, ly, CONTENT_W, 0)
    for i, line in enumerate(spec["items"]):
        p = para(tf, first=(i == 0), line=lh("body"), space_after=16)
        run(p, f"{i + 1}  ", fs("body"), color=ORDINAL)
        for seg, strong in normalize(line):
            run(p, seg, fs("body"), bold=strong, color=TEXT if strong else TEXT_SUB)
    if spec.get("handoff"):
        hy = CANVAS_H - 192
        hline(s, PAD_X, hy, CONTENT_W)
        hy = col_label(s, PAD_X, hy + 18, spec.get("handoff_label", "Handoff"), w=CONTENT_W)
        _, tf = textbox(s, PAD_X, hy, CONTENT_W, 24)
        p = para(tf, first=True, line=lh("body"))
        for seg, strong in normalize(spec["handoff"]):
            run(p, seg, fs("body"), bold=strong, color=TEXT if strong else TEXT_SUB)


# ---------------------------------------------------------------- Two talk structures (introduced 2026-08-31)
# Talk decks center on screenshots and diagrams (confirmed). Bullet lists are the fallback.
# Generalize shot_slot / FIGURES from VOD theory slides for the talk path.
# Both functions wrap existing layout functions rather than creating new layouts.

BODY_BOTTOM = CANVAS_H - 54 - 24   # Space reserved above the footer underline


def _talk_body_top(s, spec):
    y = _headline_block(s, spec["title"], spec.get("subhead"), spec.get("runhead"))
    return y + 28


def _talk_note(s, spec):
    """One line at the bottom for context the diagram cannot convey."""
    if not spec.get("note"):
        return 0
    _, tf = textbox(s, PAD_X, CANVAS_H - 96, CONTENT_W, 20)
    run(tf.paragraphs[0], spec["note"], fs("caption"), bold=False, color=TEXT_SUB)
    return 34


def _talk_shot_pair(s, sh, y, base_dir):
    """Two screens side by side when visual differences make the point: bad/good, before/after.
    For beginners, show visual contrast rather than expecting them to read nodes."""
    gap = 36
    col_w = (CONTENT_W - gap) / 2
    h = sh.get("h", 296)
    for i, c in enumerate(sh["columns"][:2]):
        x = PAD_X + (col_w + gap) * i
        # Labels are optional. Missing keys previously raised KeyError; an empty string still
        # consumed 46px. Without a label, move the screenshot up by that amount.
        cy = col_label(s, x, y, c["label"], w=col_w) if c.get("label") else y
        shot_slot(s, x, cy, col_w, h, c["shot_id"], c.get("shot_desc", ""), base_dir)
        if c.get("caption"):
            _, tf = textbox(s, x, cy + h + 10, col_w, 40)
            run(para(tf, first=True, line=lh("caption")), c["caption"],
                fs("caption"), bold=False, color=TEXT_SUB)
    return y + 46 + h


def talk_shot(prs, d, s, spec):
    """Screenshot slide with three layouts.
      side : screen left + explanation right (default)
      top  : full-width screen + two-column explanation below; the screen is the focus
      pair : two screens side by side
    Without an image, show a filename and description for the user to fill later."""
    y = _talk_body_top(s, spec)
    sh = spec["shot"]
    base_dir = d.get("_dir")
    reserve = _talk_note(s, spec)
    if sh.get("layout") == "pair":
        _talk_shot_pair(s, sh, y, base_dir)
    else:
        _shot_block(s, {"shot": sh}, y, base_dir, reserve=reserve)


def talk_figure(prs, d, s, spec):
    """Diagram slide using the 14 FIGURES presets unchanged.
    Default to split (diagram left, explanation right). Specify stack for wide presets only."""
    y = _talk_body_top(s, spec)
    avail = BODY_BOTTOM - y - _talk_note(s, spec)
    _figure_block(s, {"figure": spec["figure"]}, y, avail)


def talk_contacts(prs, d, s, spec):
    """A horizontal row of QR codes provides follow-up paths after the talk.
    Include at the end by default (requested 2026-08-31)."""
    y = _talk_body_top(s, spec)
    items = spec["items"]
    n = max(1, len(items))
    gap = 44
    col_w = (CONTENT_W - gap * (n - 1)) / n
    qr = min(col_w, 220)
    for i, it in enumerate(items):
        x = PAD_X + (col_w + gap) * i
        shot_slot(s, x + (col_w - qr) / 2, y, qr, qr,
                  it["shot_id"], it.get("shot_desc", ""), d.get("_dir"))
        _, tf = textbox(s, x, y + qr + 18, col_w, 28, align=PP_ALIGN.CENTER)
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        run(tf.paragraphs[0], it["label"], fs("label"), color=TEXT)
        if it.get("sub"):
            _, tf = textbox(s, x, y + qr + 50, col_w, 24, align=PP_ALIGN.CENTER)
            tf.paragraphs[0].alignment = PP_ALIGN.CENTER
            run(tf.paragraphs[0], it["sub"], fs("caption"), bold=False, color=TEXT_SUB)
    _talk_note(s, spec)


TALK_SLIDES = {
    "cover":   talk_cover,
    "divider": talk_divider,
    "bullets": talk_bullets,
    "split":   talk_split,
    "table":   talk_table,
    "process": talk_process,
    "steps":   talk_steps,
    "recap":   talk_recap,
    "shot":    talk_shot,
    "figure":  talk_figure,
    "contacts": talk_contacts,
}


def install_master_chrome(prs, copyright_text):
    """Move elements repeated identically on every slide to the slide master.
    Footer divider and copyright belong there; page numbers remain on each slide.

    python-pptx lacks add_textbox on masters/layouts. Draw on a temporary slide,
    move its XML into the master spTree, then remove the temporary slide. In the output,
    edit [View > Slide Master] once to update every slide."""
    from copy import deepcopy
    tmp = blank(prs)
    y = CANVAS_H - 54
    hline(tmp, PAD_X, y, CONTENT_W)
    _, tf = textbox(tmp, PAD_X, y + 13, CONTENT_W, 18, align=PP_ALIGN.CENTER)
    run(tf.paragraphs[0], copyright_text, fs("chrome"), bold=False, color=TEXT_SUB)

    master_tree = prs.slide_master.shapes._spTree
    for sp in list(tmp.shapes):
        master_tree.append(deepcopy(sp._element))

    # Remove the temporary slide from relationships and the slide list
    xml_slides = prs.slides._sldIdLst
    last = list(xml_slides)[-1]
    prs.part.drop_rel(last.rId)
    xml_slides.remove(last)


def _talk_lint(data, specs):
    """Report to stderr without blocking. Only missing assets (--strict-assets) block rendering.
    Warnings surface problems early, at build time."""
    meta = data.get("_meta", {})
    warn = lambda m: print(f"   ⚠ {m}", file=sys.stderr)

    def slide_text(sp):
        out = [sp.get("title", ""), sp.get("subhead", ""), sp.get("lead", ""), sp.get("sub", "")]
        out += [str(x) for x in sp.get("items", [])]
        for col in sp.get("columns", []) or []:
            out.append(col.get("label", ""))
            out += [str(x) for x in col.get("items", [])]
        return " ".join(x for x in out if x)

    # Density counts whitespace-separated units; Korean units differ from English words. Default cap: 40.
    dens = meta.get("density", {})
    cap = dens.get("words_per_slide_max", 40)
    if cap:
        over = [(i, n) for i, sp in enumerate(specs, 1)
                if (n := len(slide_text(sp).split())) > cap]
        if over:
            warn(f"Over {cap} words per slide on {len(over)} slides: " +
                 ", ".join(f"{i}({n})" for i, n in over[:8]))


def build_talk(data, out_path, strict_assets=False):
    meta = data.get("_meta", {})
    # Switch to the talk scale. One CLI process per deck keeps it separate from VOD rendering.
    # venue=room raises only body text to 20pt for readability at the back of seminar rooms.
    venue = meta.get("venue", "vod")
    TYPE.update(TALK_TYPE_ROOM if venue == "room" else TALK_TYPE)
    # Talks default to body text without markers; lectures retain ▪.
    global MARKER_DEFAULT
    MARKER_DEFAULT = meta.get("body_marker", meta.get("genre") != "talk")
    print(f"   Genre {meta.get('genre', '(undeclared)')} · Viewing context {venue}"
          f" · Body {fs('body') * 0.75:.4g}pt · Markers {'on' if MARKER_DEFAULT else 'off'}",
          file=sys.stderr)
    MISSING_SHOTS.clear()
    prs = Presentation()
    prs.slide_width = px(CANVAS_W)
    prs.slide_height = px(CANVAS_H)
    specs = data["slides"]
    total = len(specs)
    # Disabled by default. Master editing saw little practical use in PowerPoint,
    # and copying template slides requires the footer to be on the slide itself
    # so it is copied too. Enable with use_master: true in JSON when needed.
    use_master = data.get("use_master", False)
    if use_master:
        install_master_chrome(prs, data["copyright"])
    for i, spec in enumerate(specs):
        kind = spec["type"]
        if kind not in TALK_SLIDES:
            raise SystemExit(f"Unknown slide type: {kind} (available: {', '.join(TALK_SLIDES)})")
        s = blank(prs)
        TALK_SLIDES[kind](prs, data, s, spec)
        if use_master:
            page_number(s, i + 1, total)
        else:
            footer(s, i + 1, data["copyright"], total)
        # Spoken remarks belong only in speaker notes
        if spec.get("notes"):
            s.notes_slide.notes_text_frame.text = spec["notes"]

    _talk_lint(data, specs)
    if MISSING_SHOTS:
        uniq = sorted(set(MISSING_SHOTS))
        print(f"   ⚠ Missing screenshots: {len(uniq)} — rendered as placeholders: "
              + ", ".join(uniq), file=sys.stderr)
        for sid in uniq:
            print(f"     assets/shots/{sid}.png", file=sys.stderr)
        if strict_assets:
            raise SystemExit("--strict-assets: stopping because assets are missing")
    for u in meta.get("unrenderable", []):
        print(f"   · Manual slide {u.get('slide')} ({u.get('kind')}) — outside builder support",
              file=sys.stderr)
    prs.save(out_path)
    return out_path


# ---------------------------------------------------------------- Entry point
def build(data, out_path, strict_assets=False):
    # Resolve colors before drawing. DEFAULT_THEME preserves previous rendering when unspecified.
    theme_name = data.get("theme") or _find_project_theme(data.get("_dir", ".")) or DEFAULT_THEME
    th = load_theme(theme_name)
    # This line identifies which theme produced a saved pptx later.
    print(f"   Theme {th['name']} {th['version']}", file=sys.stderr)
    # A top-level "font" key in content JSON overrides the global font name.
    # Use a separate key because "theme" already selects the theme.
    global FONT
    if data.get("font"):
        FONT = data["font"]
    if not data.get("slides"):
        raise SystemExit('A slides array is required — this builder supports variable-length decks only')
    return build_talk(data, out_path, strict_assets=strict_assets)


def main():
    if len(sys.argv) < 2:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    argv = [a for a in sys.argv[1:] if not a.startswith("--")]
    strict = "--strict-assets" in sys.argv
    src = Path(argv[0])
    data = json.loads(src.read_text(encoding="utf-8"))
    data["_dir"] = str(src.parent)  # Base directory for locating assets/shots images
    out = Path(argv[1]) if len(argv) > 1 else src.with_suffix(".pptx")
    build(data, out, strict_assets=strict)
    print(f"→ {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
