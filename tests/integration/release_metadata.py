"""Validate the approved changes to core font naming records."""

def check_release_names(previous, current, stem):
    """Preserve every name record except the two versioned strings."""
    from collections import Counter

    def records(table, version):
        expected = {3: version + ';NOVA;' + stem, 5: 'Version ' + version}
        seen = set()
        result = Counter()
        for record in table.names:
            key = (record.nameID, record.platformID, record.platEncID, record.langID)
            value = record.toBytes()
            if record.nameID in expected:
                target = expected[record.nameID]
                assert value == target.encode(record.getEncoding()), (
                    stem, key, 'expected', target, 'found', record.toUnicode())
                seen.add(record.nameID)
                value = None
            result[key, value] += 1
        assert seen == set(expected), (stem, 'missing version records', set(expected) - seen)
        return result

    before = records(previous, version_of(previous))
    after = records(current, version_of(current))
    assert before == after, (stem, 'unexpected name changes', before - after, after - before)


import json
from pathlib import Path
from xml.etree import ElementTree as ET

STYLES=("Regular","SemiBold","Bold","Italic","Monospace")


def version_of(table):
    values={r.toUnicode() for r in table.names if r.nameID==5}
    assert len(values)==1,values
    value=values.pop()
    assert value.startswith("Version ") and value[8:].strip(),value
    return value[8:]


def source_identity(root=Path("source")):
    records=set()
    for style in STYLES:
        folder=root/style
        version=json.loads((folder/"dictionary.json").read_text())["version"]
        if not isinstance(version,str) or not version.strip():
            raise ValueError(folder)
        with (folder/"metadata.ttx").open("rb") as stream:
            for _,elem in ET.iterparse(stream):
                if elem.tag=="fontRevision":
                    revision=float(elem.attrib["value"])
                    records.add((version,round(revision*65536)/65536))
                    break
                elem.clear()
            else:
                raise ValueError(f"Missing fontRevision in {folder}")
    if len(records)!=1:
        raise ValueError(f"Inconsistent source metadata {records}")
    return records.pop()


def check_identity(font,stem,identity):
    version,revision=identity
    assert font["head"].fontRevision==revision,(stem,"head")
    assert font["CFF "].cff[0].version==version,(stem,"CFF")
    for key,value in ((3,version+";NOVA;"+stem),(5,"Version "+version),(6,stem)):
        records={r.toUnicode() for r in font["name"].names if r.nameID==key}
        assert records=={value},(stem,key,records)
