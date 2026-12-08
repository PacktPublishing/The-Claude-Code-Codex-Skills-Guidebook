#!/usr/bin/env python3
"""drawio_kit: draws architecture diagrams with large service logos in code and exports a draw.io file and a PNG.

A layout script imports only this module and finishes in 20-40 lines:

    from drawio_kit import Diagram
    d = Diagram(icons_dir="icons", font="Pretendard")
    d.title("Service architecture", 40, 20)
    api = d.container("API server", "supabase", 40, 100, 600, 180)
    a = d.step("Validate request", 70, 160, 200, 70)
    b = d.step("Save to DB", 330, 160, 200, 70)
    d.edge(a, b, "valid")
    db = d.logo_node("Google Sheets", "googlesheets", 120, 360)
    d.edge(a, db, "read", exit_=(0.5, 1), entry=(0.5, 0))
    d.credit("© 2026 Your Name", 560, 480)
    d.render("out/service.drawio", "out/service.png")

Coordinates are px. Step boxes go inside containers; external services are large logo nodes.
Logos are <slug>.png files in icons_dir, embedded as base64 (the draw.io CLI cannot read external file paths).
Rendering uses the draw.io desktop CLI (`draw.io -x -f png -s 2`) and reduces the result to width 1200, 256 colors.
Override the draw.io path with the DRAWIO_BIN environment variable.
"""
from __future__ import annotations

import base64
import os
import platform
import shutil
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

INK, MUTED, ACCENT = "#1a1a1a", "#6b6b6b", "#2b4ac6"


def find_drawio() -> str:
    env = os.environ.get("DRAWIO_BIN")
    if env and Path(env).exists():
        return env
    candidates = {
        "Darwin": ["/Applications/draw.io.app/Contents/MacOS/draw.io"],
        "Windows": [r"C:\Program Files\draw.io\draw.io.exe", os.path.expandvars(r"%LOCALAPPDATA%\Programs\draw.io\draw.io.exe")],
        "Linux": ["/usr/bin/drawio", "/opt/drawio/drawio", "/snap/bin/drawio"],
    }.get(platform.system(), [])
    for c in candidates:
        if Path(c).exists():
            return c
    for name in ("drawio", "draw.io"):
        p = shutil.which(name)
        if p:
            return p
    raise FileNotFoundError(
        "draw.io desktop not found. Install it from https://github.com/jgraph/drawio-desktop/releases or set DRAWIO_BIN."
    )


class Diagram:
    def __init__(self, icons_dir: str | Path = "icons", font: str = "Pretendard", background: str = "#ffffff"):
        self.icons = Path(icons_dir)
        self.font = font
        self.background = background
        self.cells: list[str] = []
        self._n = 1

    # ---- low level ----
    def _id(self) -> str:
        self._n += 1
        return f"c{self._n}"

    def data_uri(self, name: str) -> str:
        p = self.icons / f"{name}.png"
        if not p.exists():
            raise FileNotFoundError(f"Logo missing: {p} (put a CC0 logo in {self.icons}/ as <slug>.png)")
        return "data:image/png," + base64.b64encode(p.read_bytes()).decode()

    def vertex(self, value: str, style: str, x, y, w, h, parent: str = "1") -> str:
        i = self._id()
        self.cells.append(
            f'<mxCell id="{i}" value="{escape(value)}" style="{style}" vertex="1" parent="{parent}">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>'
        )
        return i

    def edge(self, src: str, dst: str, label: str = "", *, dashed=False, both=False,
             exit_=None, entry=None, pos: float = 0.0, offset=(0, 0), points=(), color="#8a8a8a") -> None:
        """Arrow src->dst. exit_/entry are (x, y) ratios 0-1. pos is the label position (-1 to 1), points are bend points."""
        i = self._id()
        style = (
            f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;strokeColor={color};strokeWidth=1.6;"
            f"fontFamily={self.font};fontSize=12;fontColor={MUTED};labelBackgroundColor={self.background};"
            + ("dashed=1;" if dashed else "")
            + ("startArrow=classic;startFill=1;" if both else "")
            + (f"exitX={exit_[0]};exitY={exit_[1]};exitDx=0;exitDy=0;" if exit_ else "")
            + (f"entryX={entry[0]};entryY={entry[1]};entryDx=0;entryDy=0;" if entry else "")
        )
        pts = "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in points)
        self.cells.append(
            f'<mxCell id="{i}" value="{escape(label)}" style="{style}" edge="1" parent="1" source="{src}" target="{dst}">'
            f'<mxGeometry x="{pos}" relative="1" as="geometry"><mxPoint x="{offset[0]}" y="{offset[1]}" as="offset"/>'
            + (f'<Array as="points">{pts}</Array>' if points else "")
            + "</mxGeometry></mxCell>"
        )

    # ---- high level (reference style vocabulary) ----
    def title(self, text: str, x, y, w=700, h=44, size=26) -> str:
        return self.vertex(text, f"text;html=1;align=left;verticalAlign=middle;fontFamily={self.font};fontSize={size};fontStyle=1;fontColor={INK};", x, y, w, h)

    def credit(self, text: str, x, y, w=600, h=30) -> str:
        return self.vertex(text, f"text;html=1;align=right;verticalAlign=middle;fontFamily={self.font};fontSize=12;fontColor={MUTED};", x, y, w, h)

    def actor(self, label: str, x, y, size=80) -> str:
        return self.vertex(label, f"ellipse;whiteSpace=wrap;html=1;aspect=fixed;fillColor=#f6f5f4;strokeColor={MUTED};fontFamily={self.font};fontSize=14;", x, y, size, size)

    def container(self, title: str, logo: str, x, y, w, h, stroke=ACCENT, fill="#eef1fb") -> str:
        """Rounded container + small logo at top left + title. Place steps inside it."""
        i = self.vertex("", f"rounded=1;arcSize=6;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};strokeWidth=2;", x, y, w, h)
        self.vertex("", f"shape=image;imageAspect=1;image={self.data_uri(logo)};", x + 16, y + 12, 32, 32)
        self.vertex(title, f"text;html=1;align=left;verticalAlign=middle;fontFamily={self.font};fontSize=16;fontStyle=1;fontColor={INK};", x + 56, y + 8, w - 72, 40)
        return i

    def logo_node(self, label: str, logo: str, x, y, size=96) -> str:
        """Large logo + label below. Use for external services and storage."""
        return self.vertex(
            label,
            f"shape=image;imageAspect=1;image={self.data_uri(logo)};verticalLabelPosition=bottom;verticalAlign=top;"
            f"labelPosition=center;align=center;html=1;fontFamily={self.font};fontSize=14;fontColor={INK};spacingTop=6;",
            x, y, size, size,
        )

    def step(self, label: str, x, y, w, h, stroke=ACCENT, shape="") -> str:
        """A processing step inside a container. Pass shape='rhombus;' for a branch."""
        return self.vertex(
            label,
            f"{shape}rounded=1;arcSize=14;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor={stroke};strokeWidth=1.4;"
            f"fontFamily={self.font};fontSize=14;fontColor={INK};",
            x, y, w, h,
        )

    # ---- output ----
    def xml(self, name: str = "architecture") -> str:
        return (
            f'<mxfile><diagram name="{name}" id="arch"><mxGraphModel grid="0" background="{self.background}">'
            '<root><mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(self.cells) + "</root></mxGraphModel></diagram></mxfile>"
        )

    def render(self, drawio_path: str | Path, png_path: str | Path | None = None, *, width: int = 1200, colors: int = 256, scale: int = 2) -> Path:
        drawio_path = Path(drawio_path)
        drawio_path.parent.mkdir(parents=True, exist_ok=True)
        drawio_path.write_text(self.xml(), encoding="utf-8")
        print("wrote", drawio_path, drawio_path.stat().st_size // 1024, "KB")
        if png_path is None:
            return drawio_path
        png_path = Path(png_path)
        png_path.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run([find_drawio(), "-x", "-f", "png", "-s", str(scale), "-b", "24", "-o", str(png_path), str(drawio_path)],
                           capture_output=True, text=True)
        if r.returncode != 0 or not png_path.exists():
            raise RuntimeError(f"draw.io export failed: {r.stderr.strip()[-400:]}")
        try:
            from PIL import Image
        except ImportError:
            print("pillow not installed: keeping the full-size PNG (pip install pillow to resize and reduce to 256 colors)")
            return png_path
        im = Image.open(png_path).convert("RGB")
        if im.width > width:
            im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        im.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG).save(png_path, optimize=True)
        print("png", png_path, im.size, png_path.stat().st_size // 1024, "KB")
        return png_path
