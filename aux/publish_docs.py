"""Publish the validated README and specification outputs."""
import argparse
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from readme_samples import FILES, STYLES

FONTS = tuple(f"fonts/NovaKingstonSans-{style}.woff" for style in STYLES)
SPECIFICATION = (*FONTS, "Specification.html")
OUTPUTS = (*FILES, *SPECIFICATION)
REQUIRED = {"tests/integration/specimen.py", "tests/integration/readme_samples.py",
            "tests/unit/test_readme_templates.py"}


def publish(root=Path(".")):
    build = root / "build"
    state = json.loads((build / "validation/summary.json").read_text())
    checks = state["checks"]
    if (state["status"] != "passed" or any(c["status"] != "passed" for c in checks)
            or not REQUIRED.issubset(c["command"][0] for c in checks)):
        raise RuntimeError("Incomplete validation. Tracked documentation left unchanged.")
    install(root, OUTPUTS)


def install(root, outputs):
    """Install one checked set. Standalone targets validate it in the same make run."""
    build = root / "build"
    docs = root / "docs"
    if docs.is_symlink():
        raise ValueError(f"Unexpected symlink in documentation path {docs}")
    changed = []
    with TemporaryDirectory(dir=docs, prefix=".publish-") as tmp:
        pending = []
        for index, name in enumerate(outputs):
            source = build / "docs"
            if name not in FILES:
                source = source / "repository"
            source = source / name
            target = docs / name
            data = source.read_bytes()
            if not data:
                raise ValueError(f"Empty documentation output {source}")
            if target.is_symlink() or target.parent.is_symlink():
                raise ValueError(f"Unexpected symlink in documentation path {target}")
            if target.exists() and target.read_bytes() == data:
                continue
            staged = Path(tmp, f"{index}.new")
            staged.write_bytes(data)
            backup = None
            if target.exists():
                backup = Path(tmp, f"{index}.old")
                shutil.copy2(target, backup)
            pending.append((target, staged, backup))
        new_fonts = "Specification.html" in outputs and not (docs / "fonts").exists()
        if new_fonts:
            (docs / "fonts").mkdir()
        try:
            for target, staged, backup in pending:
                os.replace(staged, target)
                changed.append((target, backup))
        except BaseException:
            for target, backup in reversed(changed):
                if backup is None:
                    target.unlink()
                else:
                    os.replace(backup, target)
            if new_fonts:
                (docs / "fonts").rmdir()
            raise
    print(f"Published {len(changed)} changed files out of {len(outputs)} documentation outputs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--samples", action="store_true")
    scope.add_argument("--specification", action="store_true")
    args = parser.parse_args()
    if args.samples:
        install(Path("."), FILES)
    elif args.specification:
        install(Path("."), SPECIFICATION)
    else:
        publish()
