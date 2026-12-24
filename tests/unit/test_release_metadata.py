"""Exercise the release comparison using in-memory name records only."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

from fontTools.ttLib.tables._n_a_m_e import makeName

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integration'))
from release_metadata import check_release_names

STEM = 'NovaKingstonSans-Regular'


def table(version):
    values = {3: version + ';NOVA;' + STEM, 5: 'Version ' + version, 6: STEM}
    return SimpleNamespace(names=[
        makeName(value, key, platform, encoding, language)
        for platform, encoding, language in [(1, 0, 0), (3, 1, 1033)]
        for key, value in values.items()
    ])


class ReleaseMetadataTests(unittest.TestCase):
    def setUp(self):
        self.old = table('1.0')
        self.new = table('2.0.0')

    def check(self):
        check_release_names(self.old, self.new, STEM)

    def test_approved_transition_in_any_order(self):
        self.new.names.reverse()
        self.check()

    def test_every_record_is_protected(self):
        for source in (self.old, self.new):
            for record in source.names:
                with self.subTest(key=record.nameID, platform=record.platformID):
                    original = record.string
                    record.string = original + 'x'
                    with self.assertRaises(AssertionError):
                        self.check()
                    record.string = original

    def test_duplicate(self):
        self.new.names.append(self.new.names[0])
        with self.assertRaises(AssertionError):
            self.check()

    def test_missing_translation(self):
        self.new.names.pop(0)
        with self.assertRaises(AssertionError):
            self.check()

    def test_missing_version_in_both(self):
        for source in (self.old, self.new):
            source.names = [n for n in source.names if n.nameID != 5]
        with self.assertRaises(AssertionError):
            self.check()

    def test_changed_language(self):
        self.new.names[3].langID = 1031
        with self.assertRaises(AssertionError):
            self.check()


if __name__ == '__main__':
    unittest.main()
