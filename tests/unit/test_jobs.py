"""Scheduler, cache, and report controls using temporary input data only."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path[:0] = [str(Path(d).resolve()) for d in ('aux','tests','tests/integration')]
import nks_jobs as jobs
from nks_vectors import vectors
from nks_mappings import mappings
from classify_terminals import merged
import outline
from fontTools.svgLib.path import parse_path
from fontTools.pens.recordingPen import RecordingPen


class Scheduling(unittest.TestCase):
    def test_order(self):
        for n in (1, 2):
            with patch.dict(os.environ, JOBS=str(n), NKS_CHILD=''):
                self.assertEqual(list(jobs.ordered(abs, [-3,1,-4])), [3,1,4])

    def test_invalid_limit(self):
        with patch.dict(os.environ, JOBS='0', NKS_CHILD=''):
            self.assertRaises(ValueError, jobs.budget)

    def test_worker_failure(self):
        with patch.dict(os.environ, JOBS='2', NKS_CHILD='', PROFILE='0'):
            with self.assertRaises(ValueError):
                list(jobs.ordered(int, ['1','bad']))
            with self.assertRaises(SystemExit) as err:
                with patch('builtins.print'):
                    jobs.batch([['-c','raise SystemExit(3)'],['-c','pass']])
            self.assertEqual(err.exception.code, 3)

    def test_nested(self):
        with patch.dict(os.environ, JOBS='5', NKS_CHILD='1'):
            self.assertEqual(jobs.budget(), 1)


class Cache(unittest.TestCase):
    def setUp(self):
        Path('build').mkdir(exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=Path('build').resolve())
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        env = patch.dict(os.environ, NKS_CACHE='1', NKS_MEASUREMENTS='measurements')
        env.start()
        self.addCleanup(env.stop)

    def test_vectors(self):
        path = Path('sample.svg')
        path.write_text('<svg viewBox="0 0 10 10"><g id="a"><path d="M1 0Q2 4 3 1L2 2Z"/></g></svg>')
        pen = RecordingPen()
        parse_path('M1 0Q2 4 3 1L2 2Z', pen)
        original = list(vectors(path))
        self.assertEqual(original[0][-1], pen.value)
        with patch('nks_vectors.encode', side_effect=AssertionError):
            self.assertEqual(list(vectors(path)), original)
        next(Path('build').rglob('*.bin')).write_bytes(b'broken')
        self.assertEqual(list(vectors(path)), original)
        stamp = path.stat().st_mtime_ns
        path.write_text(path.read_text().replace('M1','M2'))
        os.utime(path, ns=(stamp,stamp))
        self.assertNotEqual(list(vectors(path)), original)

    def test_maps(self):
        p = Path('a.ttx')
        p.write_text('<ttFont><mtx name="a" width="2"/><map name="a" code="0x41"/></ttFont>')
        for _ in range(2):
            self.assertEqual(mappings(p), [[['a',65]], {'a':2}])
        p.write_text(p.read_text().replace('0x41','0x42'))
        self.assertEqual(mappings(p)[0], [['a',66]])

    def test_measurements(self):
        def fake(exe, path, dest, ids):
            dest.write_bytes(b'measured')
        for name in ('engine','input','ids'):
            Path(name).write_text(name)
        with patch.object(outline, '_measure', side_effect=fake) as compute:
            for i,change in enumerate((None,None,'ids','input','engine')):
                if change:
                    Path(change).write_text('updated')
                dest=Path(str(i))
                outline.measure('engine','input',dest,Path('ids'))
                self.assertEqual(dest.read_bytes(), b'measured')
                self.assertEqual(compute.call_count,max(1,i))
            next_file = list(Path('measurements').glob('*.bin'))
            for entry in next_file:
                entry.write_bytes(b'broken')
            outline.measure('engine','input',Path('recovered'),Path('ids'))
            self.assertEqual(compute.call_count,5)

    def test_merge(self):
        for face in ('Z','A'):
            Path(face+'.classified').write_text(face+',glyph,classification\n')
        self.assertEqual([row['Face'] for row,_ in merged(Path('.'),['Face','Glyph'])],['A','Z'])
        Path('A.classified').write_text('B,glyph,classification\n')
        with self.assertRaises(ValueError):
            list(merged(Path('.'),['Face','Glyph']))


if __name__ == '__main__':
    unittest.main()
