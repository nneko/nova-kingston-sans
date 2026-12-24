"""Package every expanded OTF as WOFF and keep core test pairs private."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from fontTools.ttLib import TTFont
from notices import notices, stems
from incremental import ensure, signature


def package(root, names):
    web = root / "woff"
    web.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=web) as staging:
        for name in names:
            src = root / "opentype" / (name + ".otf")
            tmp = Path(staging) / (name + ".woff")
            def convert():
                with TTFont(src, lazy=True, recalcTimestamp=False, recalcBBoxes=False) as font:
                    font.flavor = "woff"
                    font.save(tmp, reorderTables=False)
                os.replace(tmp, web / tmp.name)
            ensure(web / tmp.name, signature([__file__, src]), convert)


if __name__ == "__main__":
    names = stems()
    package(Path("build"), names)
    notices(Path("build/woff"), "web.txt")
    package(Path("build/core"), [n for n in names if n.startswith("NovaKingstonSans-")])
