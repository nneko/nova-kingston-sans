"""Publish the expanded desktop set and the notices for each format."""
from pathlib import Path
import json
import shutil
import os
from tempfile import TemporaryDirectory
from incremental import ensure, signature
from nks_jobs import ordered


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
    shutil.copytree("resources/licences", folder / "licences", dirs_exist_ok=True)
    shutil.copyfile("source/SOURCES.md", folder / "SOURCES.md")
    shutil.copyfile("UNICODE-LICENSE.txt", folder / "UNICODE-LICENSE.txt")


DEST = Path("build/opentype")


def publish(stem):
    src = Path("build/expanded", stem + ".otf")
    dst = DEST / src.name
    def write():
        with TemporaryDirectory(dir=DEST) as folder:
            staged = Path(folder, src.name)
            shutil.copyfile(src, staged)
            os.replace(staged, dst)
    ensure(dst, signature([src]), write)


if __name__ == "__main__":
    DEST.mkdir(parents=True, exist_ok=True)
    list(ordered(publish, stems()))
    notices(DEST, "README.txt")
