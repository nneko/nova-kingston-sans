"""Exercise publication with disposable fixtures only."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

sys.path.insert(0, "aux")
from publish_docs import FILES, FONTS, OUTPUTS, REQUIRED, SPECIFICATION, install, publish


class Publication(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.docs = self.root / "docs"
        self.site = self.root / "build/docs"
        for folder in (self.docs, self.site):
            (folder / "samples").mkdir(parents=True)
        self.report = self.root / "build/validation/summary.json"
        self.report.parent.mkdir()
        self.state = dict(status="passed", checks=[
            dict(command=[name], status="passed") for name in sorted(REQUIRED)])
        self.report.write_text(json.dumps(self.state))
        self.repo = self.site/"repository"
        (self.repo/"fonts").mkdir(parents=True)
        (self.docs/"fonts").mkdir()
        (self.site/"Specification.html").write_bytes(b"standalone")
        for name in OUTPUTS:
            (self.docs/name).write_bytes(b"old")
            ((self.site if name in FILES else self.repo)/name).write_bytes(b"new")
        (self.docs/"Specification.html.in").write_bytes(b"source")

    def unchanged(self):
        for name in OUTPUTS:
            self.assertEqual((self.docs/name).read_bytes(), b"old")

    def test_pass_and_repeat(self):
        self.assertEqual(len(OUTPUTS), 14)
        publish(self.root)
        for name in OUTPUTS:
            self.assertEqual((self.docs/name).read_bytes(), b"new")
        self.assertEqual((self.docs/"Specification.html.in").read_bytes(), b"source")
        with patch("publish_docs.os.replace") as replace:
            publish(self.root)
            replace.assert_not_called()

    def test_partial_publication(self):
        self.report.unlink()
        for subset in (SPECIFICATION, FILES):
            with self.subTest(outputs=subset):
                for name in OUTPUTS:
                    (self.docs/name).write_bytes(b"old")
                install(self.root, subset)
                for name in OUTPUTS:
                    self.assertEqual((self.docs/name).read_bytes(),
                                     b"new" if name in subset else b"old")
                self.assertFalse(self.report.exists())
                self.assertEqual((self.docs/"Specification.html.in").read_bytes(), b"source")

    def test_partial_rollback(self):
        original = os.replace
        for subset in (SPECIFICATION, FILES):
            with self.subTest(outputs=subset):
                def fail_last(src, dst):
                    if dst == self.docs/subset[-1] and src.suffix == ".new":
                        raise OSError("simulated write failure")
                    original(src, dst)
                with patch("publish_docs.os.replace", side_effect=fail_last):
                    with self.assertRaises(OSError):
                        install(self.root, subset)
                self.unchanged()

    def test_samples_without_fonts(self):
        for name in FONTS:
            (self.docs/name).unlink()
        (self.docs/"fonts").rmdir()
        install(self.root, FILES)
        self.assertFalse((self.docs/"fonts").exists())

    def test_gate(self):
        for state in ("failed", "running"):
            self.report.write_text(json.dumps(dict(self.state, status=state)))
            with self.assertRaises(RuntimeError):
                publish(self.root)
        self.state["checks"].pop()
        self.report.write_text(json.dumps(self.state))
        with self.assertRaises(RuntimeError):
            publish(self.root)
        self.unchanged()

    def test_missing(self):
        (self.repo/"Specification.html").unlink()
        with self.assertRaises(FileNotFoundError):
            publish(self.root)
        self.unchanged()

    def test_first_publish(self):
        for name in FONTS:
            (self.docs/name).unlink()
        (self.docs/"fonts").rmdir()
        publish(self.root)
        self.assertEqual((self.docs/"Specification.html").read_bytes(), b"new")
        self.assertEqual((self.site/"Specification.html").read_bytes(), b"standalone")
        for name in FONTS:
            self.assertEqual((self.docs/name).read_bytes(), b"new")

    def test_missing_font(self):
        (self.repo/FONTS[-1]).unlink()
        with self.assertRaises(FileNotFoundError):
            publish(self.root)
        self.unchanged()

    def test_rollback(self):
        original = os.replace
        def fail_last(src, dst):
            if dst.name == "Specification.html":
                raise OSError("simulated write failure")
            original(src,dst)
        with patch("publish_docs.os.replace", side_effect=fail_last):
            with self.assertRaises(OSError):
                publish(self.root)
        self.unchanged()


if __name__ == "__main__":
    unittest.main()
