"""Publish the expanded desktop set and the notices for each format."""
from pathlib import Path
import json
import filecmp
import os
import shutil
from tempfile import TemporaryDirectory


def notice(name):
    original = Path("resources") / name
    return original if original.is_file() else Path(__file__).parent / "notices" / name


def stems():
    groups = json.loads(Path("source/family.json").read_text())
    styles = ("Regular", "SemiBold", "Bold", "Italic", "Monospace")
    if len(groups) != 16 or "" not in groups:
        raise ValueError("Expected a base and fifteen companion groups")
    return sorted("NovaKingstonSans" + group + "-" + style
                  for group in groups for style in styles)


def notices(folder, readme):
    shutil.copyfile("LICENSE", folder / "LICENSE")
    shutil.copyfile(notice(readme), folder / "README.txt")
    shutil.copytree("source/licences", folder / "licences", dirs_exist_ok=True)
    shutil.copyfile("source/SOURCES.md", folder / "SOURCES.md")
    shutil.copyfile("UNICODE-LICENSE.txt", folder / "UNICODE-LICENSE.txt")


if __name__ == "__main__":
    dest = Path("build/opentype")
    dest.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest) as staging:
        for stem in stems():
            name = stem + ".otf"
            tmp = Path(staging) / name
            source = Path("build/expanded") / name
            if (dest / name).is_file() and filecmp.cmp(source, dest / name, shallow=False):
                continue
            shutil.copyfile(source, tmp)
            os.replace(tmp, dest / name)
    notices(dest, "README.txt")
