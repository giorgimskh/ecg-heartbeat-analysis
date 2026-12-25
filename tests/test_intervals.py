import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout

import numpy as np

from ecgbeats import heart_rate, interval_stats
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

    def test_heart_rate_in_each_window(self):
        # One beat per second, then two per second from 10 s.
        times = np.r_[np.arange(0.5, 10), np.arange(10, 20, 0.5)]
        rates = heart_rate(times, 24)
        self.assertEqual([r[:2] for r in rates], [(0, 10), (10, 20), (20, 24)])
        self.assertAlmostEqual(rates[0][2], 60)
        self.assertAlmostEqual(rates[1][2], 120)
        self.assertIsNone(rates[2][2])

    def test_heart_rate_is_an_average_of_the_intervals(self):
        # 800, 1000 and 900 ms average to 900 ms.
        self.assertAlmostEqual(heart_rate([0.15, 0.95, 1.95, 2.85], 3)[0][2], 60 / 0.9)

    def test_heart_rate_skips_unreliable_sections(self):
        times = np.r_[np.arange(0.5, 10), np.arange(10.1, 20, 0.3), np.arange(20.5, 30)]
        rates = heart_rate(times, 30, unreliable=[(10, 20)])
        self.assertAlmostEqual(rates[0][2], 60)
        self.assertIsNone(rates[1][2])
        self.assertAlmostEqual(rates[2][2], 60)

    def test_heart_rate_limits(self):
        for times in ([], [1], [1, 2]):
            self.assertEqual(heart_rate(times, 5), [(0, 5, None)])
        for duration, window in ((0, 10), (10, 0), (10, -1), (np.nan, 10), (10, np.inf)):
            with self.subTest(duration=duration, window=window), self.assertRaises(ValueError):
                heart_rate([1, 2, 3], duration, window)
        with self.assertRaises(ValueError):
            heart_rate([2, 1], 10)

    def test_heart_rate_option(self):
        with redirect_stdout(io.StringIO()) as output:
            main(["--demo", "--heart-rate", "5"])
        self.assertEqual(json.loads(output.getvalue())["heart_rate"], [
            {"start_s": 0, "end_s": 5, "bpm": 60}, {"start_s": 5, "end_s": 10, "bpm": 60}])
        for value in ("0", "-5", "nan", "inf"):
            with self.subTest(value=value), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["--demo", "--heart-rate", value])

    def test_statistics_are_opt_in_for_cli(self):
        with redirect_stdout(io.StringIO()) as default:
            main(["--demo"])
        with redirect_stdout(io.StringIO()) as extended:
            main(["--demo", "--stats"])
        usual = json.loads(default.getvalue())
        self.assertEqual(set(usual), {"beats", "duration_s", "median_rr_ms", "unreliable_s"})
        self.assertEqual(json.loads(extended.getvalue()), {**usual, "sdrr_ms": 0, "rmssd_ms": 0})
