"""Exercise the validation gate with temporary data, without font generation."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path('aux').resolve()))
import validation_run as run


class Gate(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(dir=Path('build').resolve())
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir,Path.cwd())
        os.chdir(tmp.name)
        for context in (patch.dict(os.environ,PROFILE='0'),contextlib.redirect_stdout(io.StringIO())):
            context.__enter__()
            self.addCleanup(context.__exit__,None,None,None)
        run.main('start')

    def report(self):
        return json.loads(run.REPORT.read_text())

    def test_multiple_failures(self):
        run.main('group','-c','raise SystemExit(4)','+','-c','print("ok")')
        run.main('run','-c','raise SystemExit(8)')
        with self.assertRaises(SystemExit) as err:
            run.main('finish')
        self.assertNotEqual(err.exception.code,0)
        report=self.report()
        self.assertEqual(report['status'],'failed')
        self.assertEqual([r['code'] for r in report['checks']],[4,0,8])
        self.assertEqual(Path(report['checks'][1]['log']).read_text().strip(),'ok')

    def test_prerequisite(self):
        run.main('run','tests/integration/baseline.py')
        run.main('run','tests/integration/adjacent.py','build/validation/previous')
        run.main('run','-c','pass')
        self.assertEqual([x['status'] for x in self.report()['checks']],['failed','blocked','passed'])
        with self.assertRaises(SystemExit):
            run.main('finish')

    def test_empty_and_success(self):
        with self.assertRaises(SystemExit):
            run.main('finish')
        run.main('run','-c','pass')
        run.main('finish')
        self.assertEqual(self.report()['status'],'passed')
        with self.assertRaises(SystemExit):
            run.main('finish')


if __name__=='__main__':
    unittest.main()
