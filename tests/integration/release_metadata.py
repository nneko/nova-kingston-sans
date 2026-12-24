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

    before = records(previous, '1.0')
    after = records(current, '2.0.0')
    assert before == after, (stem, 'unexpected name changes', before - after, after - before)
