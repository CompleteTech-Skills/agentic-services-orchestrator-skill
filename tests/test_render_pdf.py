"""Exercise the direct PDF command with the rendering dependencies installed."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts import render_pdf


class LogoSelectionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "draft.md"
        self.source.write_text("# Draft", encoding="utf-8")
        self.out = self.root / "draft.pdf"

    def selected_logo(self, *flags):
        argv = ["render_pdf.py", "--markdown", str(self.source), "--out", str(self.out), *flags]
        with patch.object(sys, "argv", argv), patch.object(render_pdf, "build_pdf") as build:
            with redirect_stdout(io.StringIO()):
                self.assertEqual(render_pdf.main(), 0)
            return build.call_args.args[1]["logo"]

    def test_logo_choice_is_explicit(self):
        self.assertIsNone(self.selected_logo())
        bundled = Path(render_pdf.__file__).resolve().parents[1] / "assets" / "logo.png"
        self.assertEqual(self.selected_logo("--bundled-logo"), bundled.resolve())
        custom = self.root / "approved.png"
        custom.touch()
        self.assertEqual(self.selected_logo("--logo", str(custom)), custom.resolve())
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
            self.selected_logo("--logo", str(custom), "--bundled-logo")
        self.assertEqual(exc.exception.code, 2)

    def test_missing_bundled_logo_stops_before_rendering(self):
        error = io.StringIO()
        script = self.root / "scripts" / "render_pdf.py"
        with patch.object(render_pdf, "__file__", str(script)), redirect_stderr(error):
            with self.assertRaises(SystemExit) as exc:
                self.selected_logo("--bundled-logo")
        self.assertEqual(exc.exception.code, 2)
        self.assertIn("Logo file not found", error.getvalue())
        self.assertIn("--logo PATH", error.getvalue())
