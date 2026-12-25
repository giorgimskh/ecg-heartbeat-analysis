import io
import json
import unittest
from contextlib import redirect_stdout

import numpy as np

from ecgbeats import interval_stats
from ecgbeats.cli import main


class IntervalTests(unittest.TestCase):
    def test_order_and_units(self):
        # RR = 800, 1000, 900 ms. Successive differences = +200, -100.
        stats = interval_stats([0.15, 0.95, 1.95, 2.85])
        self.assertAlmostEqual(stats["median_rr_ms"], 900)
        self.assertAlmostEqual(stats["sdrr_ms"], 100)
        self.assertAlmostEqual(stats["rmssd_ms"], np.sqrt(25000))

    def test_short_recordings(self):
        for times in ([], [1.0]):
            self.assertTrue(all(value is None for value in interval_stats(times).values()))
        self.assertEqual(interval_stats([1, 2]), {
            "median_rr_ms": 1000, "sdrr_ms": None, "rmssd_ms": None,
        })

    def test_reject_invalid_times(self):
        for times in ([1, 1], [2, 1], [0, np.inf], [[1, 2]], [np.nan]):
            with self.subTest(times=times), self.assertRaises(ValueError):
                interval_stats(times)

    def test_statistics_are_opt_in_for_cli(self):
        with redirect_stdout(io.StringIO()) as default:
            main(["--demo"])
        with redirect_stdout(io.StringIO()) as extended:
            main(["--demo", "--stats"])
        usual = json.loads(default.getvalue())
        self.assertEqual(set(usual), {"beats", "duration_s", "median_rr_ms", "unreliable_s"})
        self.assertEqual(json.loads(extended.getvalue()), {**usual, "sdrr_ms": 0, "rmssd_ms": 0})
