"""Check all source name records against the version used by the packager."""
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path[:0] = ["aux", "tests/integration"]
from release import release_version
from release_metadata import STYLES, source_identity


def main():
    version = release_version()
    major, minor, patch = map(int, version.split("."))
    revision = round((major + minor/10 + patch/1000)*65536)/65536
    assert source_identity() == (version, revision), (version, revision)
    for style in STYLES:
        folder = Path("source", style)
        stem = "NovaKingstonSans-" + style
        dictionary = json.loads((folder/"dictionary.json").read_text())
        assert dictionary["FontName"] == stem
        expected = {3: version+";NOVA;"+stem, 5: "Version "+version, 6: stem}
        found = set()
        for _, element in ET.iterparse(folder/"metadata.ttx"):
            if element.tag == "namerecord":
                key = int(element.attrib["nameID"])
                if key in expected:
                    assert element.text.strip() == expected[key], (style,key,element.text)
                    found.add(key)
            element.clear()
        assert found == set(expected), (style, found)
    print("Source version and naming records verified for all five styles", version)


if __name__ == "__main__":
    main()
