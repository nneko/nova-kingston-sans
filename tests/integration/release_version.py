"""Verify the 10 core and 160 distributed files against their build digests."""
import json
from pathlib import Path
import sys
sys.path.insert(0,'aux')
from incremental import digest, read_stamp
from fontTools.ttLib import TTFont
from release_metadata import source_identity, check_identity, STYLES


def check_digest(path, root=Path("build")):
    rel=path.relative_to(root)
    # The distributor copies each expanded OTF without modifying its bytes.
    origin=Path("expanded",rel.name) if rel.parent==Path("opentype") else rel
    stamp=root/".state"/(str(origin)+".json")
    expected=read_stamp(stamp).get("output")
    if not expected or digest(path)!=expected:
        raise ValueError(f"{path} differs from the recorded build output or lacks a valid stamp at {stamp}")


def main():
    groups=json.loads(Path("source/family.json").read_text())
    assert "" in groups and len(groups)==16
    identity=source_identity()
    for style in STYLES:
        core="NovaKingstonSans-"+style
        paths=[Path("build/core/opentype",core+".otf"),Path("build/core/woff",core+".woff")]
        for group in groups:
            stem="NovaKingstonSans"+group+"-"+style
            paths.extend([Path("build/opentype",stem+".otf"),Path("build/woff",stem+".woff")])
        for path in paths:
            check_digest(path)
            with TTFont(path,lazy=True) as font:
                check_identity(font,path.stem,identity)
        print(style,len(paths),"file checksums and metadata verified")


if __name__=="__main__":
    main()
