"""Exercise cache decisions with text fixtures only."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'aux'))
from incremental import ensure, signature, core_inputs


class IncrementalTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir='build')
        self.addCleanup(tmp.cleanup)
        cwd = Path.cwd()
        self.addCleanup(os.chdir, cwd)
        os.chdir(tmp.name)
        Path('build').mkdir()
        self.src = Path('input')
        self.src.write_text('abc')
        self.dst = Path('build/output')
        self.action = Mock(side_effect=lambda: self.dst.write_bytes(self.src.read_bytes()))

    def update(self):
        return ensure(self.dst, signature([self.src]), self.action)

    def test_content_not_timestamp(self):
        self.assertTrue(self.update())
        self.src.touch()
        self.assertFalse(self.update())
        timestamp = self.src.stat().st_mtime_ns
        self.src.write_text('xyz')
        os.utime(self.src, ns=(timestamp, timestamp))
        self.assertTrue(self.update())
        self.assertEqual(self.action.call_count, 2)

    def test_missing_or_damaged(self):
        self.update()
        self.dst.unlink()
        self.assertTrue(self.update())
        self.dst.write_text('bad')
        self.assertTrue(self.update())
        self.assertFalse(self.update())

    def test_failed_action_does_not_commit(self):
        self.update()
        self.src.write_text('new')
        with self.assertRaises(RuntimeError):
            ensure(self.dst, signature([self.src]), Mock(side_effect=RuntimeError))
        self.assertTrue(self.update())

    def test_group_isolation(self):
        Path('source/Regular/extra').mkdir(parents=True)
        Path('aux').mkdir()
        Path('aux/Regular.index').write_text('0041 1 Latin.svg\n')
        Path('source/family.json').write_text('{"ExtendedSouth":["tamil"]}')
        for name in ('Latin.svg', 'Tamil.svg'):
            Path('source/Regular', name).touch()
        paths = core_inputs('Regular')
        self.assertIn(Path('source/Regular/Latin.svg'), paths)
        self.assertNotIn(Path('source/Regular/Tamil.svg'), paths)
        extra = Path('source/Regular/grouping.json')
        extra.touch()
        self.assertIn(extra, core_inputs('Regular'))


if __name__ == '__main__':
    unittest.main()
