#!/usr/bin/env python3
"""Scan framework/diagrams/ and generate the gallery index.html.

Lists every version per type (content-pipeline, business-funnel, ...) newest first,
with a shortcut to each type's latest.html plus links to past versions. The /flow-map skill calls it after every update.

Usage: python3 scripts/build_gallery.py   (run from your work folder; it reads ./framework/diagrams)
"""
import re
from datetime import datetime, timezone
from pathlib import Path

DIAGRAMS = Path.cwd() / "framework" / "diagrams"

TYPE_LABELS = {
    "content-pipeline": "Content production pipeline",
    "business-funnel": "Business funnel",
}


def title_of(html: Path) -> str:
    m = re.search(r"<title>([^<]*)</title>", html.read_text(encoding="utf-8"))
    return (m.group(1).strip() if m else html.stem)


def collect():
    types = {}
    for d in sorted(DIAGRAMS.iterdir()):
        if not d.is_dir():
            continue
        versions = sorted(
            [f for f in d.glob("*.html") if f.name != "latest.html"],
            key=lambda f: f.stem, reverse=True,
        )
        if versions:
            types[d.name] = versions
    return types


CARD = """    <section class="dcard">
      <div class="dhead">
        <h2>{label}</h2>
        <a class="open" href="{slug}/latest.html">Open latest &rarr;</a>
      </div>
      <div class="dtitle">{title}</div>
      <div class="vlist">
{rows}
      </div>
    </section>"""


def main():
    types = collect()
    now = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M")
    cards = []
    for slug, versions in types.items():
        label = TYPE_LABELS.get(slug, slug)
        rows = "\n".join(
            f'        <a class="ver{" latest" if i == 0 else ""}" href="{slug}/{v.name}">'
            f'<b>{v.stem}</b>{" (latest)" if i == 0 else ""}</a>'
            for i, v in enumerate(versions)
        )
        cards.append(CARD.format(label=label, slug=slug, title=title_of(versions[0]), rows=rows))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>flow-map diagram gallery</title>
<link rel="stylesheet" as="style" crossorigin
 href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css">
<link rel="stylesheet" href="../skin.css">
<style>
.dcard{{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:20px 22px;margin-bottom:16px}}
.dhead{{display:flex;align-items:baseline;justify-content:space-between;gap:12px}}
.dhead h2{{font-size:19px;font-weight:700}}
.open{{font-size:13px;font-weight:700;color:var(--blue);text-decoration:none;white-space:nowrap}}
.open:hover{{text-decoration:underline}}
.dtitle{{font-size:12.5px;color:var(--muted);margin:3px 0 14px}}
.vlist{{display:flex;flex-wrap:wrap;gap:8px}}
.ver{{font-size:12.5px;color:var(--ink);text-decoration:none;background:var(--bg);
  border:1px solid var(--line);border-radius:8px;padding:6px 12px}}
.ver.latest{{background:var(--blue-soft);border-color:var(--blue);color:var(--blue-dark)}}
.ver:hover{{border-color:var(--blue)}}
.ver b{{font-weight:700}}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="eyebrow">flow-map · Diagram Gallery</div>
    <h1>Flow diagrams</h1>
    <p class="sub">Content pipelines and business funnels, collected by version. Each /flow-map update adds a new dated version.</p>
    <span class="stamp">Updated {now}</span>
  </header>

{chr(10).join(cards)}

  <footer>/flow-map: versions kept as dated files, git holds the full history</footer>
</div>
</body>
</html>
"""
    out = DIAGRAMS / "index.html"
    out.write_text(html, encoding="utf-8")
    n = sum(len(v) for v in types.values())
    print(f"Gallery written: {out}")
    print(f"  {len(types)} type(s), {n} version(s) in total")
    for slug, versions in types.items():
        print(f"  - {slug}: {', '.join(v.stem for v in versions)}")


if __name__ == "__main__":
    main()
