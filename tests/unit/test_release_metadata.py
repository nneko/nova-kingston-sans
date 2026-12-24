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
        self.new = table('9.8.7')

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

    def test_release_rename(self):
        self.old=table('4.5.6')
        self.new=table('4.5.7')
        self.check()

    def test_source_versions_follow_the_dictionaries(self):
        from release_metadata import STYLES,source_identity
        from tempfile import TemporaryDirectory
        import json
        with TemporaryDirectory() as folder:
            root=Path(folder)
            for style in STYLES:
                src=root/style
                src.mkdir()
                (src/'dictionary.json').write_text(json.dumps({'version':'4.5.7'}))
                (src/'metadata.ttx').write_text('<ttFont><head><fontRevision value="4.507"/></head></ttFont>')
            self.assertEqual(source_identity(root),('4.5.7',round(4.507*65536)/65536))
            (src/'dictionary.json').write_text(json.dumps({'version':'4.5.6'}))
            with self.assertRaises(ValueError):
                source_identity(root)

    def test_file_checksums(self):
        from release_version import check_digest
        from tempfile import TemporaryDirectory
        import hashlib,json
        with TemporaryDirectory() as folder:
            root=Path(folder)
            for key,origin in [('opentype/a.otf','expanded/a.otf'),('woff/a.woff','woff/a.woff'),
                               ('core/opentype/a.otf','core/opentype/a.otf'),('core/woff/a.woff','core/woff/a.woff')]:
                path=root/key
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(b'fixture')
                stamp=root/'.state'/(origin+'.json')
                stamp.parent.mkdir(parents=True,exist_ok=True)
                with self.assertRaises(ValueError):
                    check_digest(path,root)
                stamp.write_text(json.dumps({'output':hashlib.sha256(b'fixture').hexdigest()}))
                check_digest(path,root)
                path.write_bytes(b'changed')
                with self.assertRaises(ValueError):
                    check_digest(path,root)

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
