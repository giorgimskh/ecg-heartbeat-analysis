"""Read common CSV layouts and refuse ambiguous ones."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import numpy as np

from ecgbeats.cli import main
from ecgbeats.recording import read_recording
from tests.recordings import READABLE, UNREADABLE, WATCH
from tests.signals import pulses


class RecordingTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "recording.csv"

    def write(self, text, encoding="utf-8"):
        self.path.write_bytes(text.encode(encoding))
        return self.path

    def test_readable_layouts(self):
        for name, (text, column, values, rate) in READABLE.items():
            for encoding in ("utf-8", "utf-8-sig"):
                with self.subTest(name, encoding=encoding):
                    found, stated = read_recording(self.write(text, encoding), column)
                    np.testing.assert_allclose(found, values)
                    self.assertEqual(stated, rate)

    def test_unreadable_layouts(self):
        for name, (text, column) in UNREADABLE.items():
            with self.subTest(name), self.assertRaises(ValueError):
                read_recording(self.write(text), column)

    def test_error_names_the_line(self):
        lines = (WATCH + "1\n2\noops\n4").split("\n")
        with self.assertRaisesRegex(ValueError, f"line {lines.index('oops') + 1}$"):
            read_recording(self.write("\n".join(lines)), "ecg")

    def run_cli(self, *options):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            main(["--input", str(self.path), *options])
        return json.loads(out.getvalue()), err.getvalue()

    def test_watch_export_needs_no_options(self):
        signal, beats = pulses(512, 30)
        self.write(WATCH + "\n".join(f"{1000 * value:.3f}" for value in signal))
        summary, warning = self.run_cli()
        self.assertEqual(summary["beats"], len(beats))
        self.assertAlmostEqual(summary["duration_s"], 30)
        self.assertAlmostEqual(summary["median_rr_ms"], 837.1, delta=0.5)
        self.assertEqual(warning, "")

    def test_fs_option_wins_with_a_warning(self):
        self.write(WATCH + "0\n" * 1024)
        summary, warning = self.run_cli("--fs", "256")
        self.assertEqual(summary["duration_s"], 4)
        self.assertIn("states 512 Hz", warning)

    def test_rate_is_required_if_not_stated(self):
        self.write("ecg\n0\n1\n0")
        with redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
            main(["--input", str(self.path)])
        self.assertIn("Add --fs", err.getvalue())
