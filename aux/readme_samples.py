"""Shape README lettering from shipping fonts. Artwork stays byte-for-byte intact."""
from functools import lru_cache
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import os
import re
import sys

ROOT = Path("docs/samples/templates")
SITE = Path("build/docs")
FONTS = Path("build/opentype")
STYLES = ("Regular", "SemiBold", "Bold", "Italic", "Monospace")
NAMES = ("growing-light", "growing-dark", "poster", "player", "radio", "editor", "terminal")
LABEL = re.compile(r"<text\s[^>]*>[^<]*</text>")
FILES = ("banner.svg",) + tuple("samples/" + name + ".svg" for name in NAMES)


@lru_cache(None)
def face(style):
    import uharfbuzz as hb
    if style not in STYLES:
        raise ValueError(style)
    font = hb.Font(hb.Face((FONTS / f"NovaKingstonSans-{style}.otf").read_bytes()))
    if font.face.upem != 2000:
        raise ValueError("Unexpected em")
    return font


@lru_cache(None)
def outline(style, gid):
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.pens.svgPathPen import SVGPathPen
    font = face(style)
    path = SVGPathPen(None, ntos=lambda n: str(round(n, 4)))
    box = BoundsPen(None)
    font.draw_glyph_with_pen(gid, path)
    font.draw_glyph_with_pen(gid, box)
    return path.getCommands(), box.bounds


def shape(style, text):
    import uharfbuzz as hb
    font = face(style)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {"liga": False, "clig": False})
    if len(buf.glyph_infos) != len(text):
        raise ValueError((style, text, "unexpected substitution"))
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        if not info.codepoint:
            raise ValueError((style, text, "missing glyph"))
        if style == "Monospace" and (pos.x_advance, pos.x_offset, pos.y_offset) != (1240, 0, 0):
            raise ValueError((text, "fixed grid violation"))
        path, box = outline(style, info.codepoint)
        yield pos.x_advance, pos.x_offset, pos.y_offset, path, box


def compose(node, width, height, shaper=shape):
    text, style = node.text, node.attrib["data-face"]
    mode = node.attrib["data-mode"]
    x, y, size, limit = (float(node.attrib[k]) for k in ("x", "y", "data-size", "data-limit"))
    z = size / 2000
    cursor = 0
    ink = []
    for i, (advance, dx, dy, path, box) in enumerate(shaper(style, text)):
        if box:
            ink.append((i, cursor + dx, dy, path, box))
        cursor += advance
    if not ink or mode not in ("fit", "track", "right", "origin"):
        raise ValueError(text)
    left = min(u + box[0] for _, u, _, _, box in ink)
    right = max(u + box[2] for _, u, _, _, box in ink)
    track = 0
    if mode == "fit":
        z = limit / (right - left)
    if mode == "track":
        track = (limit/z - (right-left)) / (ink[-1][0]-ink[0][0])
        if track < 0:
            raise ValueError((text, "headline would require negative tracking"))
    if mode in ("fit", "track"):
        x -= z*left
    elif mode == "right":
        x -= z*cursor
    elif z*cursor > limit + .01:
        raise ValueError((text, "layout overflow"))
    label = escape(text, quote=True)
    result = [f'<g aria-label="{label}" data-face="{style}" fill="{node.attrib["fill"]}" transform="translate({x} {y}) scale({z} {-z})">']
    bounds = []
    for i, u, v, path, (l, b, r, t) in ink:
        u += i*track
        bounds.append((x+z*(u+l), y-z*(v+t), x+z*(u+r), y-z*(v+b)))
        result.append(f'<path transform="translate({u} {v})" d="{path}"/>')
    a,b,c,d = (fn(q[i] for q in bounds) for i,fn in enumerate((min,min,max,max)))
    if not (0 <= a < c <= width and 0 <= b < d <= height):
        raise ValueError((text, "clipped lettering", a,b,c,d))
    if mode in ("fit","track") and max(abs(a-52), abs(c-1148)) > .01:
        raise ValueError((text, "headline alignment"))
    return "".join(result) + "</g>", (a,b,c,d)


def render(name, shaper=shape):
    template = (ROOT / (name + ".svg.in")).read_text(encoding="utf-8")
    root = ET.fromstring(template)
    width, height = map(float, (root.attrib["width"], root.attrib["height"]))
    placed = []

    def replace(match):
        node = ET.fromstring(match[0])
        group, (a,b,c,d) = compose(node, width, height, shaper)
        for word, l,t,r,s in placed:
            if min(r,c)-max(l,a) > .05 and min(s,d)-max(t,b) > .05:
                raise ValueError((name, word, node.text, "overlapping labels"))
        placed.append((node.text,a,b,c,d))
        return group

    svg = LABEL.sub(replace, template)
    if not placed or "<text" in svg or "<use" in svg:
        raise ValueError((name, "unresolved lettering"))
    ET.fromstring(svg)
    return svg.encode("utf-8")


def install(dest, contents):
    dest.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest) as directory:
        pending = []
        for name, data in contents.items():
            target = dest / name
            if target.is_file() and target.read_bytes() == data:
                continue
            temp = Path(directory, name)
            temp.parent.mkdir(parents=True, exist_ok=True)
            temp.write_bytes(data)
            pending.append((temp,target))
        for temp,target in pending:
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(temp,target)


def readme():
    source = Path("README.md").read_text(encoding="utf-8")
    def link(match):
        url = match[1]
        if url.startswith(("#", "/", "https:", "http:", "mailto:", "docs/samples/",
                           "docs/banner.svg", "docs/Specification.html")):
            return match[0]
        return "](../" + url + ")"
    return re.sub(r"\]\(([^)]+)\)", link, source).encode("utf-8")


def main():
    if sys.argv[1:] == ["--banner"]:
        from banner import banner
        install(SITE, {"banner.svg": banner(FONTS / "NovaKingstonSans-Regular.otf", False).encode()})
    elif not sys.argv[1:]:
        from banner import banner
        data = {"banner.svg":banner(FONTS / "NovaKingstonSans-Regular.otf", False).encode()}
        data.update({"samples/"+n+".svg":render(n) for n in NAMES})
        data["samples/LICENSE.txt"] = Path("docs/samples/LICENSE.txt").read_bytes()
        install(SITE, data)
        install(SITE.parent, {"README.md": readme()})
    else:
        raise SystemExit("Usage: readme_samples.py [--banner]")


if __name__ == "__main__":
    main()
