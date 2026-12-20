import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import numpy as np

from ecgbeats import beat_times
from ecgbeats.cli import demo, main


class BeatTests(unittest.TestCase):
    def test_peak_times(self):
        for method in ("sample", "parabola", "spline"):
            with self.subTest(method=method):
                times = beat_times(demo(), 360, method=method)
                np.testing.assert_allclose(times, np.arange(10) + 0.5, atol=1e-5)

    def test_subsample_peak(self):
        x = np.exp(-0.5 * ((np.arange(360) - 180.4) / 5) ** 2)
        for method in ("parabola", "spline"):
            times = beat_times(-x, 360, method=method, invert=True)
            np.testing.assert_allclose(times * 360, [180.4], atol=0.02)

    def test_flat_signal(self):
        self.assertEqual(beat_times(np.zeros(600), 60).size, 0)

    def test_invalid_samples(self):
        for data in ([], [[1, 2, 3]], [1, np.nan, 2], [1, 2, np.inf]):
            with self.assertRaises(ValueError):
                beat_times(data, 360)

    def test_invalid_options(self):
        for fs in (0, -10, np.nan, 2001):
            with self.assertRaises(ValueError):
                beat_times(demo(), fs)
        with self.assertRaises(ValueError):
            beat_times(demo(), 360, method="invalid")


class CommandTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name) / "signal.csv"
        self.output = Path(directory.name) / "beats.csv"
        self.args = ["--input", str(self.source), "--fs", "360", "--column", "lead"]

    def test_csv_and_no_overwrite(self):
        np.savetxt(self.source, demo(), header="lead", comments="")
        args = self.args + ["--output", str(self.output)]
        with redirect_stdout(io.StringIO()) as summary:
            main(args)
        self.assertEqual(json.loads(summary.getvalue())["beats"], 10)
        original = self.output.read_text()
        rows = list(csv.DictReader(original.splitlines()))
        self.assertEqual(len(rows), 10)
        self.assertEqual(rows[0]["rr_ms"], "")
        self.assertAlmostEqual(float(rows[1]["rr_ms"]), 1000, places=2)
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(args)
        self.assertEqual(self.output.read_text(), original)

    def test_bad_csv(self):
        for contents in ("other\n1", "lead\n1\nnan", "lead,lead\n1,2"):
            self.source.write_text(contents)
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                main(self.args)
            self.assertEqual(error.exception.code, 2)

    def test_no_intervals(self):
        self.source.write_text("lead\n0\n0\n0\n")
        with redirect_stdout(io.StringIO()) as summary:
            main(self.args)
        self.assertIsNone(json.loads(summary.getvalue())["median_rr_ms"])
