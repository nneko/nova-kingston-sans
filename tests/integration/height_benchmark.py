"""Compare unhinted extrema with the Latin design grid and frozen reference data."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
from string import ascii_uppercase
import tempfile

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen

LETTERS = "acemnorsuvwxz" + ascii_uppercase
STYLES = ("Regular", "SemiBold", "Bold", "Italic", "Monospace")
FIXTURE = Path("tests/fixtures/reference-heights.csv")
HEADER = ["file", "units_per_em", "letter", "bottom", "top"]


def measure(path):
    face = hb.Face(path.read_bytes())
    font = hb.Font(face)
    font.scale = (face.upem, face.upem)
    for char in LETTERS:
        gid = font.get_nominal_glyph(ord(char))
        pen = BoundsPen(None)
        if gid:
            font.draw_glyph_with_pen(gid, pen)
        if not pen.bounds:
            raise ValueError(f"Missing outline in {path} for {char}")
        _, bottom, _, top = pen.bounds
        yield [path.name, str(face.upem), char, f"{bottom:.4f}", f"{top:.4f}"]


def references():
    rows = []
    for line in sorted(Path("resources/SHA256SUMS").read_text().splitlines(),
                       key=lambda line: line.split(maxsplit=1)[1]):
        digest, name = line.split(maxsplit=1)
        path = Path(name)
        if path.suffix.lower() in (".ttf", ".otf"):
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(f"Unexpected reference file {path}")
            rows.extend(measure(path))
    return rows


def check_grid(row):
    name, units, char, low, high = row
    target = 1460 if char.isupper() else 1020
    if units != "2000" or not (abs(float(low)) < .01 and abs(float(high)-target) < .01):
        raise ValueError(f"{name} {char} spans {low} to {high}, expected 0 to {target}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", action="store_true", help="Use the frozen references offline")
    args = parser.parse_args()
    data = FIXTURE.read_bytes()
    if hashlib.sha256(data).hexdigest() != FIXTURE.with_suffix(".sha256").read_text().strip():
        raise ValueError("Reference height fixture checksum mismatch")
    header, *saved = csv.reader(io.StringIO(data.decode("utf-8")))
    if header != HEADER or len(saved) != 28*len(LETTERS):
        raise ValueError("Unexpected height benchmark inventory")
    if not args.csv:
        actual = references()
        if len(actual) != len(saved):
            raise ValueError("Reference font coverage changed")
        for expected, current in zip(saved, actual):
            if expected[:3] != current[:3] or not all(
                    abs(float(a)-float(b)) < .01 for a,b in zip(expected[3:], current[3:])):
                raise ValueError(f"Expected {expected}, measured {current}")
    rows = []
    for style in STYLES:
        for row in measure(Path("build/core/opentype")/f"NovaKingstonSans-{style}.otf"):
            check_grid(row)
            rows.append(row)
    with tempfile.NamedTemporaryFile(mode="w", newline="", encoding="utf-8", delete=False,
                                     dir="build", prefix="height-benchmark-", suffix=".csv") as f:
        out = csv.writer(f)
        out.writerow(HEADER + ["bottom_per_1000", "top_per_1000"])
        for row in rows + saved:
            out.writerow(row + [round(float(n)*1000/int(row[1]),4) for n in row[3:]])
    print(len(rows), "Nova heights and", len(saved), "reference heights verified", f.name)


if __name__ == "__main__":
    main()
