"""Verify the scoring protocol without downloading any recordings."""
import csv
import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np

# Use the installed package and locate the separate research scripts.
sys.path.append(str(Path(__file__).resolve().parents[1] / "code"))
from benchmark import TEST_RECORDS, metrics, rate_errors, records, report, score


class ProtocolTests(unittest.TestCase):
    def test_records_are_disjoint(self):
        self.assertEqual(len(set(TEST_RECORDS)), 22)
        self.assertFalse(set(TEST_RECORDS).intersection(records[::2]))

    def test_window_includes_both_endpoints(self):
        self.assertEqual(score([1, 2], [0.9, 2.1], 100), (2, 0, 0, 0))
        self.assertEqual(score([1, 2], [0.9, 2.1], 50), (0, 2, 2, 0))

    def test_one_prediction_cannot_match_two_beats(self):
        self.assertEqual(score([1, 1.12], [1.06], 100), (1, 0, 1, 0))

    def test_duplicate_predictions_count_as_extra(self):
        self.assertEqual(score([1], [1, 1], 100), (1, 1, 0, 0))

    def test_excluded_labels_do_not_change_score(self):
        counts = score([1], [1, 2, 3], 100, excluded=[1.02, 1.95, 2.04])
        self.assertEqual(counts, (1, 2, 0, 1))
        self.assertEqual(metrics(counts), (1 / 3, 1, 0.5))

    def test_heart_rate_error(self):
        # 60 bpm against 120 bpm in the first window. The second has no beats.
        errors = rate_errors(np.arange(0.5, 10), np.arange(0.25, 10, 0.5), 20)
        np.testing.assert_allclose(errors, [60])

    def test_empty_inputs(self):
        self.assertEqual(metrics(score([], [], 100)), (0, 0, 0))
        self.assertEqual(score([0.5], [], 100), (0, 0, 1, 0))

    def test_invalid_event_times(self):
        for values in ([2, 1], [0, np.nan], [[0]]):
            with self.assertRaises(ValueError):
                score([0], values, 100)

    def test_pooled_f1_uses_counts(self):
        target = io.StringIO()
        with redirect_stdout(io.StringIO()):
            report([("101", 360, 100, "ecgbeats", (9, 0, 0, 0)),
                    ("105", 360, 100, "ecgbeats", (0, 1, 1, 0))], target)
        pooled = list(csv.DictReader(io.StringIO(target.getvalue())))[-1]
        self.assertEqual(pooled["record"], "pooled")
        self.assertEqual(float(pooled["f1"]), 0.9)
