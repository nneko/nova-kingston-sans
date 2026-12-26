"""Source-only checks. No fonts, cache files or generated reports required."""
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from fontTools.pens.boundsPen import BoundsPen
from fontTools.svgLib.path import parse_path


from fontTools.pens.recordingPen import RecordingPen

# Pin each stem width independently of the join geometry.
stem_joins = {
    0x0049: (186.4458200, 4),
    0x0069: (207.2222000, 2),
    0x00CC: (186.4458200, 4),
    0x00CD: (186.4458200, 4),
    0x00CE: (186.4458200, 4),
    0x00CF: (186.4458200, 4),
    0x00EC: (207.2222000, 2),
    0x00ED: (207.2222000, 2),
    0x00EE: (207.2222000, 2),
    0x00EF: (207.2222000, 2),
    0x0128: (186.4458200, 4),
    0x0129: (207.2222000, 2),
    0x012A: (186.4458200, 4),
    0x012B: (207.2222000, 2),
    0x012C: (186.4458200, 4),
    0x012D: (207.2222000, 2),
    0x012E: (186.4458200, 4),
    0x012F: (207.2222000, 2),
    0x0130: (186.4458200, 4),
    0x0131: (207.2222000, 2),
    0x01CF: (186.4458200, 4),
    0x01D0: (207.2222000, 2),
    0x0208: (186.4458200, 4),
    0x0209: (207.2222000, 2),
    0x020A: (186.4458200, 4),
    0x020B: (207.2222000, 2),
    0x0399: (186.4458200, 4),
    0x03AA: (186.4458200, 4),
    0x0406: (186.4458200, 4),
    0x0407: (186.4458200, 4),
    0x0456: (207.2222000, 2),
    0x0457: (207.2222000, 2),
    0x1D35: (112.7997211, 4),
    0x1D62: (125.3694310, 2),
    0x1E2C: (186.4458200, 4),
    0x1E2D: (207.2222000, 2),
    0x1E2E: (186.4458200, 4),
    0x1E2F: (207.2222000, 2),
    0x1EC8: (186.4458200, 4),
    0x1EC9: (207.2222000, 2),
    0x1ECA: (186.4458200, 4),
    0x1ECB: (207.2222000, 2),
    0x1FD8: (186.4458200, 4),
    0x1FD9: (186.4458200, 4),
    0x2071: (125.3694310, 2),
    0xFF29: (186.4458200, 4),
    0xFF49: (207.2222000, 2),
    0x1E04C: (125.3694310, 2),
    0x1E068: (125.3694310, 2),
}

def reference_width(g):
    pen = RecordingPen()
    parse_path(g[0].attrib["d"],pen)
    edges = set()
    for j,(op,q) in enumerate(pen.value):
        if op == "lineTo":
            x,y = pen.value[j-1][1][-1]
            if abs(x-q[0][0]) < .001 and abs(y-q[0][1]) > 500:
                edges.add(x)
    left,right = sorted(edges)[:2]
    return right-left

def check_joins(cp,path):
    expected_width, count = stem_joins[cp]
    pen = RecordingPen()
    parse_path(path,pen)
    points = pen.value
    vertical = []
    turns = 0
    for j,(op,q) in enumerate(points):
        if op not in ('curveTo','lineTo'):
            continue
        start = points[j-1][1][-1]
        if op=='lineTo':
            if abs(start[0]-q[0][0])<.001 and abs(start[1]-q[0][1])>2*expected_width:
                vertical.append(start[0])
            continue
        a,b,end = q
        dx,dy = (end[k]-start[k] for k in (0,1))
        radius = expected_width*38/170
        if abs(abs(dx)-radius)>.001 or abs(abs(dy)-radius)>.001:
            continue
        for axis in (0,1):
            corner = (end[0],start[1]) if axis==0 else (start[0],end[1])
            if all(abs(ctrl[k]-pt[k]-.552*(corner[k]-pt[k]))<.001
                   for ctrl,pt in ((a,start),(b,end)) for k in (0,1)):
                turns+=1
                break
    assert turns==count, (hex(cp),turns,count)
    assert len(vertical)==2 and abs(abs(vertical[0]-vertical[1])-expected_width)<.001, hex(cp)

root = Path("source")
approved = json.loads(Path("tests/optical-masters.json").read_text())
assert set(approved) == {"Regular", "SemiBold", "Bold", "Italic", "Monospace"}
inventory = {
    "Monospace": [
        "Latin-Extended.svg",
        "Letters.svg",
        "Modifiers.svg",
        "Cyrillic.svg",
        "Punctuation.svg",
        "Mathematics.svg",
        "Greek.svg",
        "Currency.svg",
        "Latin.svg",
        "Latin-1-Supplement.svg",
        "Superscripts-and-Subscripts.svg",
        "Halfwidth-and-Fullwidth-Forms.svg",
        "Numerals.svg",
        "Basic-Latin.svg"
    ],
    "Bold": [
        "Punctuation.svg",
        "Mathematics.svg",
        "Currency.svg",
        "Latin.svg",
        "Numerals.svg",
        "Basic-Latin.svg"
    ],
    "SemiBold": [
        "Punctuation.svg",
        "Mathematics.svg",
        "Currency.svg",
        "Latin.svg",
        "Numerals.svg",
        "Basic-Latin.svg"
    ],
    "Regular": [
        "Punctuation.svg",
        "Mathematics.svg",
        "Currency.svg",
        "Latin.svg",
        "Numerals.svg",
        "Basic-Latin.svg"
    ],
    "Italic": [
        "Punctuation.svg",
        "Mathematics.svg",
        "Currency.svg",
        "Latin.svg",
        "Numerals.svg",
        "Basic-Latin.svg"
    ]
}
for style, expected in approved.items():
    items = {}
    core = ET.parse(root/style/"metadata.ttx")
    guides = tuple(int(core.find(".//"+name).get("value")) for name in ("sxHeight","sCapHeight"))
    assert guides == ((1020,1372) if style=="Monospace" else (round(1020*1.08),round(1460*1.08)))
    for filename in inventory[style]:
        sheet = root / style / filename
        names = {}
        if sheet.with_suffix(".ttx").exists():
            meta = ET.parse(sheet.with_suffix(".ttx"))
            names = {g.get("name"):int(g.get("code"),16) for g in meta.iter("map")}
        else:
            meta = core
        widths = {g.get("name"):g.get("width") for g in meta.iter("mtx")}
        ids = {int(g.get("code"),16):g.get("name") for g in meta.iter("map")}
        for g in ET.parse(sheet).getroot():
            key = g.get("id","")
            cp = int(key[6:],16) if key.startswith("glyph-") else names.get(key)
            if cp is None or f"{cp:04X}" not in expected:
                continue
            assert cp not in items
            w = widths[ids[cp]]
            if key.startswith("glyph-"):
                assert w == g.get("data-advance"), (style, key)
            else:
                g.set("data-advance",w)
            items[cp] = g
    assert set(range(32,127)) <= items.keys()
    if style=="Monospace":
        assert stem_joins.keys() <= items.keys()
        for cp,(w,turns) in stem_joins.items():
            reference = items[ord("H" if turns == 4 else "l")]
            scale = .605 if cp in (0x1D35,0x1D62,0x2071,0x1E04C,0x1E068) else 1
            assert abs(w-reference_width(reference)*scale)<.001, hex(cp)
    boxes = {}
    for cp, g in items.items():
        path = g[0].attrib["d"] if len(g) else ""
        width = g.attrib["data-advance"]
        key = f"{cp:04X}"
        digest = hashlib.sha256((width + "/" + path).encode()).hexdigest()
        assert expected[key] == digest, (style, key, "unapproved outline or advance")
        if style == "Monospace":
            assert width == "1240"
            if cp in stem_joins:
                check_joins(cp,path)
        if cp == 32:
            assert not path
            continue
        assert len([e for e in g if e.tag.endswith("path")]) == 1 and path.endswith("Z"), (style, key)
        pen = BoundsPen(None)
        parse_path(path, pen)
        a, b, c, d = pen.bounds
        assert a < c and b < d
        if style == "Monospace":
            assert a >= 31.98 and c <= 1208.02, key
        boxes[chr(cp)] = pen.bounds
    assert len(expected) == len(items)
    cap = boxes["H"][3]
    for ch in "()[]{}":
        _, b, _, t = boxes[ch]
        assert b < 0 and t > cap and abs(t+b-cap) < .1, (style, ch, b, t, cap)
    if style == "Monospace":
        for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
            assert abs(boxes[ch][3] - cap) < 1, (ch, boxes[ch])
        for ch, low, high in (("x",0,1020), ("ｘ",0,1020), ("ˣ",575,1192.1), ("ₓ",0,617.1)):
            assert abs(boxes[ch][1]-low)<.01 and abs(boxes[ch][3]-high)<.01, (ch,boxes[ch])
        assert abs(boxes["o"][2]-boxes["o"][0]-1020) < .1
        assert abs(boxes["o"][3]-1020) < .1
        assert abs(cap-1371.5448) < .1
        for i in range(33, 127):
            for j in range(33, 127):
                assert 1240 + boxes[chr(j)][0] - boxes[chr(i)][2] >= 63.98
    else:
        import pathops
        for pair in ("/\\", "\\/", "_/", "\\_", "{/", "\\}"):
            left, right = [items[ord(ch)] for ch in pair]
            a, b = pathops.Path(), pathops.Path()
            parse_path(left[0].get("d"), a.getPen())
            parse_path(right[0].get("d"), b.getPen())
            b = b.transform(1,0,0,1,int(left.get("data-advance")),0)
            assert not len(pathops.op(a,b,pathops.PathOp.INTERSECTION)), (style,pair)
        assert abs(cap-1576.8) < .1 and abs(boxes["x"][3]-1101.6) < .1
    print(style, len(items), "source records verified")

# Exercise CFF-style implicit closures directly from the approved SVGs.
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "integration"))
from outline_compare import normalized
from design_rules import stems
from height_benchmark import LETTERS, check_grid


def recorded(d):
    pen = RecordingPen()
    parse_path(d, pen)
    return pen.value


def implicit(commands):
    result = []
    for op, pts in commands:
        if op == "moveTo":
            start = pts
        if op == "closePath" and result[-1] == ("lineTo", start):
            result.pop()
        result.append((op, pts))
    return result


for style in ("Regular", "SemiBold", "Bold", "Italic", "Monospace"):
    latin = ET.parse(root / style / "Latin.svg")
    for char in LETTERS:
        d = latin.find(f".//*[@id='glyph-{ord(char):04X}']")[0].get("d")
        pen = BoundsPen(None)
        parse_path(d, pen)
        check_grid([style, "2000", char, *pen.bounds[1::2]])

n_path = ET.parse(root / "Monospace/Latin.svg").find(".//*[@id='glyph-004E']")[0].get("d")
for commands in (recorded(n_path), implicit(recorded(n_path))):
    widths = stems(commands, 730)
    assert len(widths) == 3 and all(abs(a-b)<.01 for a,b in zip(
        widths, (184.67931, 227.87423, 184.67926))), widths

han = ET.parse(root / "Regular/CJK-Han-03.svg").find(".//*[@id='glyph-3900']")
explicit = recorded(han[0].get("d"))
assert normalized(explicit) == normalized(implicit(explicit))
# A genuine bend in the return segment must survive normalization.
assert normalized(recorded("M0 0L5 0L5 5L0 5L1 3Z")) != normalized(recorded("M0 0L5 0L5 5L0 5Z"))

# The foot is part of the stem. Combining marks must not resize it.
from design_rules import mono_masters
masters = mono_masters()
stem = masters["ı"]
assert stem and len(masters["i"]) > len(stem)
for letter in "iìíîïĩīĭǐịỉ":
    assert masters[letter][:len(stem)] == stem, letter
