"""Verify both release directories against the family plan and Unicode inventory."""
import filecmp
import sys
sys.path.insert(0, "aux")
from incremental import read_stamp, signature, digest
from hashlib import sha256
import json
from pathlib import Path
from fontTools.ttLib import TTFont

groups = json.loads(Path("source/family.json").read_text())
styles = ("Regular", "SemiBold", "Bold", "Italic", "Monospace")
names = {f"NovaKingstonSans{group}-{style}" for style in styles for group in groups}
assert "" in groups and len(names) == 80
desktop, web = Path("build/opentype"), Path("build/woff")
for folder, ext, notice in [(desktop, ".otf", "README.txt"), (web, ".woff", "web.txt")]:
    wanted = {name + ext for name in names}
    actual = {p.name for p in folder.iterdir() if p.suffix.lower() in (".otf", ".woff")}
    assert actual == wanted, (folder, sorted(actual ^ wanted))
    readme = Path("resources", notice)
    if not readme.exists():
        readme = Path("aux/notices", notice)
    for src, dst in [(readme, "README.txt"), (Path("LICENSE"), "LICENSE"),
                     (Path("source/SOURCES.md"), "SOURCES.md"),
                     (Path("UNICODE-LICENSE.txt"), "UNICODE-LICENSE.txt")]:
        assert filecmp.cmp(src, folder / dst, shallow=False), (folder, dst)
    for src in Path("resources/licences").rglob("*"):
        if src.is_file():
            assert filecmp.cmp(src, folder / src.relative_to("resources"), shallow=False), src

assigned = set()
for row in Path("UnicodeData.txt").read_text().splitlines():
    code, label, category, *_ = row.split(";")
    if category in {"Co", "Cs", "Cc"}:
        continue
    cp = int(code, 16)
    if label.endswith(", First>"):
        start = cp
    elif label.endswith(", Last>"):
        assigned.update(range(start, cp + 1))
    else:
        assigned.add(cp)


def approved_repertoire():
    path = Path("tests/fixtures/repertoire-2.0.0.txt")
    text = path.read_text(encoding="ascii")
    if sha256(text.encode("ascii")).hexdigest() != "654f5e2b931d71c48f625defed32c4273a5f2905533ae81e5da6d4455673dd3d":
        raise AssertionError("Unexpected change to approved 2.0.0 Unicode ranges")
    approved = set()
    for line in text.splitlines():
        first, last = (int(value, 16) for value in line.split(".."))
        approved.update(range(first, last + 1))
    if len(approved) != 141602:
        raise AssertionError("Invalid 2.0.0 repertoire size")
    return approved


def check_repertoire(style, actual, approved):
    if actual == approved:
        return

    def describe(points):
        sample = ", ".join(f"U+{cp:04X}" for cp in sorted(points)[:12])
        return f"{len(points)} [{sample}]"

    raise AssertionError(
        f"{style} Unicode repertoire mismatch. Missing {describe(approved - actual)}, "
        f"unexpected {describe(actual - approved)}"
    )


approved = approved_repertoire()
reference = {}
for style in styles:
    union = set()
    for group in groups:
        stem = f"NovaKingstonSans{group}-{style}"
        src = desktop / (stem + ".otf")
        stamp = read_stamp(Path("build/.state/opentype", src.name + ".json"))
        assert stamp.get("inputs") == signature([Path("build/expanded", src.name)]), stem
        assert stamp.get("output") == digest(src), stem
        with TTFont(src, lazy=True, checkChecksums=2) as a, TTFont(
                web / (stem + ".woff"), lazy=True, checkChecksums=2) as b:
            assert a.flavor is None and b.flavor == "woff", stem
            assert set(a.reader.keys()) == set(b.reader.keys()), stem
            for tag in a.reader.keys():
                x, y = a.reader[tag], b.reader[tag]
                if tag == "head":  # Container-dependent checkSumAdjustment.
                    x, y = x[:8] + x[12:], y[:8] + y[12:]
                assert x == y, (stem, tag)
            codes = set(a.getBestCmap())
            assert codes == reference.setdefault(group, codes), stem
            if not group:
                assert {0x05D0, 0x0627} <= codes, (stem, "missing Hebrew or Arabic")
            union.update(codes)
    check_repertoire(style, union & assigned, approved)
    print(style, len(groups), "matching pairs,", len(union & assigned), "assigned code points")
