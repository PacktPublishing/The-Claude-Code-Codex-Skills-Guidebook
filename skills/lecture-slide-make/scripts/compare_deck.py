#!/usr/bin/env python3
"""Compare generated and manually refined pptx decks to improve the builder.

    python3 compare_deck.py <generated.pptx> <refined.pptx>

The goal is to **find formats the builder cannot produce**, rather than judge appearance.
Reviewing past refined decks revealed three changes made by hand, all previously
undocumented: marker-free body text, changed body font sizes, and retained running heads.
Encode these checks so the same manual work is unnecessary on the next deck.

Read-only. Does not write any files.
"""
import sys, collections
from pathlib import Path
from pptx import Presentation
from pptx.util import Emu

PT = lambda emu: round(Emu(emu).inches, 2)


def scan(path):
    prs = Presentation(path)
    d = {"n": len(prs.slides), "sizes": collections.Counter(), "marker": 0,
         "img": 0, "img_slides": 0, "layouts": collections.Counter(),
         "titles": [], "plain_body": 0, "words": [], "runhead": 0, "notes": 0}
    for s in prs.slides:
        d["layouts"][s.slide_layout.name] += 1
        has_marker = has_img = has_plain = False
        words = 0
        for sh in s.shapes:
            if sh.shape_type == 13:
                d["img"] += 1
                has_img = True
            if not sh.has_text_frame:
                continue
            t = sh.text_frame.text
            if not t.strip():
                continue
            words += len(t.split())
            sizes = {round(r.font.size.pt, 2)
                     for p in sh.text_frame.paragraphs for r in p.runs if r.font.size}
            for sz in sizes:
                d["sizes"][sz] += 1
            if "▪" in t:
                has_marker = True
            # Running head: small text at the upper right
            if sh.left and PT(sh.left) > 8.5 and sh.top and PT(sh.top) < 1.2:
                d["runhead"] += 1
            # Title candidates: the two largest size tiers in the deck
            d["titles"].append((max(sizes) if sizes else 0, t.strip().split("\n")[0]))
            # Marker-free body block: multiple lines without ▪
            if "▪" not in t and len(t.strip()) > 15 and "\n" in t.strip():
                has_plain = True
        d["marker"] += has_marker
        d["img_slides"] += has_img
        d["plain_body"] += has_plain
        d["words"].append(words)
        if s.has_notes_slide and s.notes_slide.notes_text_frame.text.strip():
            d["notes"] += 1
    return d


def ladder(d, top=7):
    return sorted(d["sizes"].items(), key=lambda x: -x[1])[:top]


def main():
    if len(sys.argv) < 3:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    gen, fix = Path(sys.argv[1]), Path(sys.argv[2])
    g, f = scan(gen), scan(fix)

    def row(label, a, b, note=""):
        print(f"  {label:<22} {str(a):>12} {str(b):>12}   {note}")

    print(f"\nGenerated {gen.name}  ↔  Refined {fix.name}\n")
    print(f"  {'':<22} {'Generated':>12} {'Refined':>12}")
    print("  " + "-" * 52)
    row("Slides", g["n"], f["n"])
    row("Slides with ▪", g["marker"], f["marker"],
        "← If the refined count is much lower, use marker=False" if f["marker"] < g["marker"] else "")
    row("Marker-free body slides", g["plain_body"], f["plain_body"])
    row("Slides with images", g["img_slides"], f["img_slides"],
        "← A higher refined count suggests missing assets in the generated deck" if f["img_slides"] > g["img_slides"] else "")
    row("Total images", g["img"], f["img"])
    row("Running heads", g["runhead"], f["runhead"])
    row("Slides with notes", g["notes"], f["notes"])
    gw = sorted(g["words"])[len(g["words"]) // 2] if g["words"] else 0
    fw = sorted(f["words"])[len(f["words"]) // 2] if f["words"] else 0
    row("Median words per slide", gw, fw,
        "← If the refined count is lower, reduce the density cap" if fw < gw else "")

    print("\n  Font scale (most used first)")
    print(f"    Generated  " + ", ".join(f"{k}pt×{v}" for k, v in ladder(g)))
    print(f"    Refined  " + ", ".join(f"{k}pt×{v}" for k, v in ladder(f)))
    only_fix = sorted(set(f["sizes"]) - set(g["sizes"]))
    if only_fix:
        print(f"    ⚠ Sizes only in refined deck: {', '.join(f'{x}pt' for x in only_fix)}")
        print("      → Outside the builder scale. A new tier is needed, or the wrong tier was chosen.")
    shifted = [(k, g["sizes"][k], f["sizes"].get(k, 0)) for k in sorted(g["sizes"])
               if g["sizes"][k] >= 20 and f["sizes"].get(k, 0) * 3 < g["sizes"][k]]
    if shifted:
        print("    ⚠ Sizes common in the generated deck but removed from the refined deck:")
        for k, a, b in shifted:
            print(f"        {k}pt  {a} → {b}   (this tier was rejected entirely)")

    print("\n  Masters/layouts")
    for tag, d in (("Generated", g), ("Refined", f)):
        print(f"    {tag}  " + ", ".join(f"{k}×{v}" for k, v in d["layouts"].items()))
    ext = set(f["layouts"]) - set(g["layouts"])
    if ext:
        print(f"    ⚠ Layouts only in refined deck: {', '.join(ext)}")
        print("      → Slides imported from another deck. Declare them in _meta.unrenderable.")

    print("\n  Title format (refined deck upper tiers)")
    top_sz = max(f["sizes"], default=0)
    # Title tiers include dividers (45.75), statements (36), and body-slide titles (30.75),
    # rather than just the two largest sizes. Treat all sizes at least 60% of the maximum as titles.
    lvl = {s for s, _ in f["titles"] if s >= top_sz * 0.6}
    import re
    lab = [t for s, t in f["titles"] if s in lvl and re.match(r"^[^:)]{1,20}[:)]\s", t)]
    tot = [t for s, t in f["titles"] if s in lvl]
    if tot:
        print(f"    Label+colon {len(lab)} / {len(tot)}")
        if lab:
            print("      Example: " + " · ".join(lab[:4]))
        print("      → Labels confined to repeated slots describe slot structure rather than title style.")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
