"""Package the verified desktop and web distributions for a local release."""
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from notices import stems
from nks_jobs import ordered


def release_version():
    versions = {
        json.loads(p.read_text(encoding="utf-8"))["version"]
        for p in Path("source").glob("*/dictionary.json")
    }
    if len(versions) != 1 or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", next(iter(versions))):
        raise ValueError(f"Expected a single release version, got {versions}")
    return versions.pop()


def members(folder, extension):
    fonts = {name + extension for name in stems()}
    actual = {p.name for p in folder.iterdir() if p.suffix.lower() in (".otf", ".woff")}
    if len(fonts) != 80 or actual != fonts:
        raise ValueError(f"{folder}: unexpected font inventory {sorted(actual ^ fonts)}")
    licences = {
        p.relative_to("resources").as_posix()
        for p in Path("resources/licences").rglob("*")
        if p.is_file() and not any(part.startswith(".") for part in p.parts)
    }
    if not licences:
        raise ValueError("Missing third-party licences")
    names = fonts | licences | {"README.txt", "LICENSE", "UNICODE-LICENSE.txt", "SOURCES.md"}
    for name in sorted(names):
        path = folder / name
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Missing or empty release file: {path}")
    return sorted(names)


def package(staging, version, folder, extension):
    title = f"Nova-Kingston-Sans-{version}-{extension[1:].upper()}"
    archive = staging / (title + ".zip")
    files = {title + "/" + name: folder / name for name in members(folder, extension)}
    with ZipFile(archive, "x") as output:
        for name, path in files.items():
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            entry.compress_type = ZIP_STORED if path.suffix == ".woff" else ZIP_DEFLATED
            entry.file_size = path.stat().st_size
            with path.open("rb") as src, output.open(entry, "w") as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)
    with ZipFile(archive) as result:
        if result.namelist() != list(files) or result.testzip() is not None:
            raise ValueError(f"Archive verification failed: {archive}")
    return archive


def main():
    version = release_version()
    dist = Path("build/dist")
    dist.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dist) as tmp:
        def archive_for(pair):
            return package(Path(tmp), version, *pair)
        archives = list(ordered(archive_for, [
            (Path('build/opentype'), '.otf'),
            (Path('build/woff'), '.woff'),
        ], threads=True))
        for archive in archives:
            target = archive.replace(dist / archive.name)
            print("Created", target)


if __name__ == "__main__":
    main()
