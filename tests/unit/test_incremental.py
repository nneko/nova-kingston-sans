"""Exercise cache decisions with text fixtures only."""
import os
import json
import subprocess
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

    def test_notice_workers_spawn(self):
        # Use the actual script entry point and force the macOS process model.
        aux = Path(__file__).resolve().parents[2] / 'aux'
        Path('source').mkdir()
        groups = [''] + ['Group%d' % i for i in range(15)]
        Path('source/family.json').write_text(json.dumps(dict.fromkeys(groups, [])))
        Path('resources/licences').mkdir(parents=True)
        files = {'LICENSE': 'LICENSE', 'UNICODE-LICENSE.txt': 'UNICODE-LICENSE.txt',
                 'source/SOURCES.md': 'SOURCES.md', 'resources/README.txt': 'README.txt',
                 'resources/licences/sample.txt': 'licences/sample.txt'}
        for name in files:
            Path(name).write_text(name)
        expanded = Path('build/expanded')
        expanded.mkdir()
        for group in groups:
            for style in ('Regular', 'SemiBold', 'Bold', 'Italic', 'Monospace'):
                name = f'NovaKingstonSans{group}-{style}.otf'
                (expanded / name).write_text(name)
        # sitecustomize sets the start method before the script creates its pool.
        Path('sitecustomize.py').write_text(
            'import multiprocessing as mp\nmp.set_start_method("spawn", force=True)\n')
        env = dict(os.environ, JOBS='2', NKS_CHILD='0')
        env['PYTHONPATH'] = os.pathsep.join(filter(None, [str(Path.cwd()), env.get('PYTHONPATH')]))
        subprocess.run([sys.executable, '-B', str(aux / 'notices.py')],
                       env=env, check=True, timeout=60)
        dest = Path('build/opentype')
        self.assertEqual(len(list(dest.glob('*.otf'))), 80)
        for item in expanded.iterdir():
            self.assertEqual((dest / item.name).read_text(), item.name)
        for name, target in files.items():
            self.assertEqual((dest / target).read_text(), name)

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
