"""Local disturbances must not hide beats elsewhere in the recording."""
import unittest

import numpy as np

from ecgbeats import beat_times
from tests.signals import burst, level_drop, long_pause, pulses

RATES = (60, 250, 360)


class RobustnessTests(unittest.TestCase):
    def assert_same_beats(self, found, expected):
        self.assertEqual(len(found), len(expected))
        np.testing.assert_allclose(found, expected, atol=0.02)

    def test_burst_only_affects_nearby_beats(self):
        for fs in RATES:
            for start in (0, 20, 58.9):
                with self.subTest(fs=fs, start=start):
                    clean, beats = pulses(fs)
                    found = beat_times(burst(clean, fs, start), fs)
                    # Beats inside the burst are lost. Allow the detector 0.3 s to recover.
                    away = lambda t: t[(t < start - 0.3) | (t > start + 1.4)]
                    self.assert_same_beats(away(found), away(beats))

    def test_smaller_beats_after_a_level_drop(self):
        # Mild drops matter too. They can end up sharing a scale with taller beats.
        for fs in RATES:
            clean, beats = pulses(fs)
            for factor in (0.8, 0.5, 0.4, 0.35, 0.3, 0.2):
                with self.subTest(fs=fs, factor=factor):
                    self.assert_same_beats(beat_times(level_drop(clean, fs, factor), fs), beats)

    def test_fast_heart_rates(self):
        # A longer minimum gap scores well on common datasets but halves these rates.
        for fs in RATES:
            for bpm in (180, 205, 235):
                with self.subTest(fs=fs, bpm=bpm):
                    t = np.arange(30 * fs) / fs
                    beats = np.arange(0.3, 29.7, 60 / bpm)
                    signal = sum(np.exp(-0.5 * ((t - beat) / 0.012) ** 2) for beat in beats)
                    self.assert_same_beats(beat_times(signal, fs), beats)

    def test_long_pause_adds_no_beats(self):
        for fs in RATES:
            with self.subTest(fs=fs):
                clean, _ = pulses(fs)
                found = beat_times(long_pause(clean, fs), fs)
                self.assertFalse(np.any((found > 20.5) & (found < 39.5)))
