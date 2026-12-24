"""Verify the release identity of each distribution file."""
import json
from pathlib import Path
from fontTools.ttLib import TTFont

VERSION = "2.0.0"
groups = json.loads(Path("source/family.json").read_text())
assert "" in groups and len(groups) == 16
for style in ("Regular", "SemiBold", "Bold", "Italic", "Monospace"):
    core = "NovaKingstonSans-" + style
    paths = [Path("build/core/opentype", core + ".otf"), Path("build/core/woff", core + ".woff")]
    for group in groups:
        stem = "NovaKingstonSans" + group + "-" + style
        paths.extend([Path("build/opentype", stem + ".otf"), Path("build/woff", stem + ".woff")])
    for path in paths:
        with TTFont(path, lazy=True) as font:
            assert font["head"].fontRevision == 2.0, path
            assert font["CFF "].cff[0].version == VERSION, path
            for key, value in [(3, VERSION + ";NOVA;" + path.stem),
                               (5, "Version " + VERSION), (6, path.stem)]:
                records = [r.toUnicode() for r in font["name"].names if r.nameID == key]
                assert records and set(records) == {value}, (path, key, records)
    print(style, len(paths), "release identities verified")
