#!/usr/bin/env python3
"""card-news builder: builds a card PNG deck from one content JSON file and measures it against the spec.

  python3 build.py <content.json>

Zero dependencies. Uses only the headless mode of an installed Chrome (or Chromium, Edge). No playwright, npm, or pip.
  - Render: Chrome --screenshot. Canvas and output resolution are equal, so the scale is 1x.
  - Spec check: Chrome --dump-dom collects the result of the self-check script inside template.html.
    Static CSS parsing cannot resolve the cascade and turns into a "CSS file check", so the builder
    measures the values the browser actually applied.

To set the browser path yourself, put the executable path in the CARD_NEWS_CHROME environment variable.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Mobile sharing tier spec. Pairs with the three size steps (64/40/32) in template.html. Change both together.
MIN_DISPLAY_PX = 390      # minimum width a card is displayed at on a phone
MIN_EFFECTIVE_PT = 11     # effective floor for text readable without zooming
MAX_SIZE_STEPS = 3        # max number of distinct font sizes in one card
MAX_ITEMS = 6             # max items per card
MIN_CONTRAST = 4.5        # WCAG AA body text contrast
BANNED_PUNCT = re.compile(r"[—–·]")   # em dash, en dash, middle dot: house style bans them as AI-tone traces. Edit to taste.

CHROME_CANDIDATES = [
    # macOS
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    # Windows
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    # Linux (looked up on PATH)
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge",
]


def find_chrome():
    env = os.environ.get("CARD_NEWS_CHROME")
    if env and Path(env).exists():
        return env
    for c in CHROME_CANDIDATES:
        if Path(c).exists():
            return c
        found = shutil.which(c)
        if found:
            return found
    return None


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def rich(s):
    """Only **emphasis** is allowed. Hierarchy comes from color and weight, never size."""
    return re.sub(r"\*\*(.+?)\*\*", r'<b style="color:#31302e">\1</b>', esc(s))


def br(s):
    return esc(s).replace("\n", "<br>")


def render_card(c):
    if c.get("type") == "cover":
        return f"""<div class="card cover">
  <div class="bar"></div>
  <div class="sm-a eyebrow">{esc(c.get('eyebrow', ''))}</div>
  <div class="lg">{br(c['title'])}</div>
  <div class="rule"></div>
  <div class="md-r">{br(c.get('sub', ''))}</div>
  <div class="foot"><span class="sm">{esc(c.get('foot_left', ''))}</span><span class="sm">{esc(c.get('foot_right', ''))}</span></div>
</div>"""

    items = "".join(
        '<li><span class="{kc} k">{k}</span><span class="sm v">{v}</span></li>'.format(
            kc="sm-a" if it.get("accent") else "sm-b", k=esc(it["k"]), v=esc(it["v"]))
        for it in c.get("items", []))
    note = ""
    if c.get("note"):
        note = f'<div class="note"><span class="sm">{rich(c["note"]).replace(chr(10), "<br>")}</span></div>'
    foot = ""
    if c.get("foot_left") or c.get("foot_right"):
        foot = (f'<div class="foot"><span class="sm">{esc(c.get("foot_left", ""))}</span>'
                f'<span class="sm">{esc(c.get("foot_right", ""))}</span></div>')
    return f"""<div class="card">
  <div class="bar"></div>
  <div class="sm-a label">{esc(c.get('label', ''))}</div>
  <div class="md title">{br(c['title'])}</div>
  <ul>{items}</ul>
  {note}{foot}
</div>"""


def build_html(cards, w, h):
    tpl = (HERE / "template.html").read_text(encoding="utf-8")
    body = "\n".join(render_card(c) for c in cards)
    return tpl.replace("__W__", str(w)).replace("__H__", str(h)).replace("__CARDS__", body)


def chrome(exe, args, timeout=90):
    return subprocess.run([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                           "--no-sandbox"] + args,
                          capture_output=True, text=True, timeout=timeout)


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: build.py <content.json>")
    exe = find_chrome()
    if not exe:
        sys.exit("FAIL: Chrome not found. Install Chrome or set CARD_NEWS_CHROME to its path.")

    spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    meta, cards = spec["meta"], spec["cards"]
    w, h = (int(x) for x in meta.get("canvas", "1080x1350").split("x"))
    out = Path(meta["outdir"]).expanduser()
    work = out / "_src"
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(exist_ok=True)

    floor = MIN_EFFECTIVE_PT / (MIN_DISPLAY_PX / w)
    fails, warns = [], []

    # 1. Static checks: what can be caught reliably without a browser
    flat = json.dumps(spec, ensure_ascii=False)
    for m in BANNED_PUNCT.finditer(flat):
        ctx = flat[max(0, m.start() - 30):m.start() + 30]
        fails.append(f"Banned punctuation {m.group()!r}: ...{ctx}...")
    for i, c in enumerate(cards, 1):
        n = len(c.get("items", []))
        if n > MAX_ITEMS:
            fails.append(f"Card {i}: {n} items (max {MAX_ITEMS}). Split the card.")

    # 2. Render the full HTML and collect browser measurements
    all_html = work / "_all.html"
    all_html.write_text(build_html(cards, w, h), encoding="utf-8")
    dom = chrome(exe, ["--virtual-time-budget=4000", "--dump-dom", all_html.as_uri()]).stdout
    m = re.search(r"LINT_JSON:(\{.*?\})</div>", dom, re.S)
    if not m:
        sys.exit("FAIL: could not collect the self-check result (check the script in template.html)")
    report = json.loads(m.group(1))

    for r in report["cards"]:
        i = r["i"]
        if len(r["sizes"]) > MAX_SIZE_STEPS:
            fails.append(f"Card {i}: {len(r['sizes'])} font sizes {r['sizes']} (max {MAX_SIZE_STEPS})")
        if r["minSize"] < floor:
            fails.append(f"Card {i}: smallest text {r['minSize']}px < floor {floor:.1f}px")
        if r["contrast"] < MIN_CONTRAST:
            fails.append(f"Card {i}: contrast {r['contrast']}:1 < {MIN_CONTRAST} \"{r['contrastText']}\"")
        if r["slack"] < 0:
            fails.append(f"Card {i}: content overflows by {-r['slack']}px (clipped) \"{r['lowest']}\"")
        elif r["slack"] < 24:
            warns.append(f"Card {i}: bottom margin {r['slack']}px. Better to shorten the text.")

    if len(report["cards"]) != len(cards):
        fails.append(f"Card count mismatch: defined {len(cards)} vs rendered {len(report['cards'])}")

    # 3. Write PNGs only after the checks pass
    if fails:
        print("FAIL")
        for f in fails:
            print("  -", f)
        for w_ in warns:
            print("  ! ", w_)
        sys.exit(1)

    for old in out.glob("card-*.png"):
        old.unlink()
    for i, c in enumerate(cards, 1):
        f = work / f"card-{i:02d}.html"
        f.write_text(build_html([c], w, h), encoding="utf-8")
        png = out / f"card-{i:02d}.png"
        chrome(exe, [f"--window-size={w},{h}", "--virtual-time-budget=3000",
                     f"--screenshot={png}", f.as_uri()])
        if not png.exists():
            sys.exit(f"FAIL: could not create card-{i:02d}.png")

    n = len(list(out.glob("card-*.png")))
    print("PASS")
    print(f"  {n} cards / canvas {w}x{h} / text floor {floor:.1f}px")
    for w_ in warns:
        print("  ! ", w_)
    print(f"  Output: {out}")
    if n != len(cards):
        sys.exit(f"FAIL: {n} PNGs != {len(cards)} defined")


if __name__ == "__main__":
    main()
