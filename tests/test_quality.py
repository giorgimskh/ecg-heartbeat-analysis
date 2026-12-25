"""Noise must raise a warning, and unusual but real heartbeats must not."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import numpy as np

from ecgbeats import beat_times, unreliable_sections
from ecgbeats.cli import main
from tests.signals import level_drop, long_pause, noise, pulses

RATES = (60, 250, 360)


def check(signal, fs):
    return unreliable_sections(signal, fs, beat_times(signal, fs))


class QualityTests(unittest.TestCase):
    def test_noise_is_flagged_at_any_size(self):
        for fs in RATES:
            for color in ("white", "pink", "brown"):
                for size in (0.001, 1, 1000):
                    with self.subTest(fs=fs, color=color, size=size):
                        signal = size * noise(fs, color)
                        self.assertGreater(len(beat_times(signal, fs)), 0)
                        self.assertEqual(check(signal, fs), [(0, 60)])

    def test_short_noise_recording_is_flagged(self):
        for fs in RATES:
            with self.subTest(fs=fs):
                self.assertEqual(check(noise(fs, "white", 5), fs), [(0, 5)])

    def test_waves_do_not_pass_as_a_heartbeat(self):
        for fs in RATES:
            t = np.arange(20 * fs) / fs
            for hertz in (0.3, 1, 50):
                with self.subTest(fs=fs, hertz=hertz):
                    wave = np.sin(2 * np.pi * hertz * t)
                    # Hum forms one long edge group at higher rates, so almost nothing is detected.
                    if len(beat_times(wave, fs)) >= 3:
                        self.assertEqual(check(wave, fs), [(0, 20)])
                    else:
                        self.assertEqual(hertz, 50)

    def test_real_beats_pass(self):
        for fs in RATES:
            clean, _ = pulses(fs)
            for change in (lambda x, fs: x, level_drop, long_pause, lambda x, fs: -x):
                with self.subTest(fs=fs):
                    self.assertEqual(check(change(clean, fs), fs), [])

    def test_irregular_rhythm_and_mixed_shapes_pass(self):
        rng = np.random.default_rng(3)
        for fs in RATES:
            with self.subTest(fs=fs):
                t = np.arange(60 * fs) / fs
                signal = 0.02 * rng.standard_normal(len(t))
                at = 0.5
                while at < 59.5:
                    wide = rng.random() < 0.4
                    signal += (1.5 if wide else 1) * np.exp(-0.5 * ((t - at) / (0.035 if wide else 0.012)) ** 2)
                    at += rng.uniform(0.45, 1.3)
                self.assertEqual(check(signal, fs), [])

    def test_fast_heart_rate_passes(self):
        for fs in RATES:
            with self.subTest(fs=fs):
                t = np.arange(30 * fs) / fs
                signal = sum(np.exp(-0.5 * ((t - beat) / 0.012) ** 2) for beat in np.arange(0.3, 29.7, 60 / 235))
                self.assertEqual(check(signal, fs), [])

    def test_only_the_noisy_part_is_flagged(self):
        for fs in RATES:
            with self.subTest(fs=fs):
                signal, _ = pulses(fs)
                signal[20 * fs:40 * fs] = 0.3 * noise(fs, "white", 20)
                self.assertEqual(check(signal, fs), [(20, 40)])

    def test_too_few_beats_are_not_judged(self):
        self.assertEqual(check(np.zeros(3600), 360), [])
        self.assertEqual(unreliable_sections([0, 1, 0], 360, [1 / 360]), [])
        clean, _ = pulses(360, 2)
        self.assertEqual(check(clean, 360), [])


class CommandLineTests(unittest.TestCase):
    def run_cli(self, signal):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "signal.csv"
            path.write_text("ecg\n" + "\n".join(map(str, signal)))
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
                main(["--input", str(path), "--fs", "60"])
        return json.loads(out.getvalue()), err.getvalue()

    def test_noise_warning_keeps_the_beats(self):
        summary, warning = self.run_cli(noise(60, "white"))
        self.assertGreater(summary["beats"], 0)
        self.assertEqual(summary["unreliable_s"], 60)
        self.assertIn("no reliable heartbeat found", warning)

    def test_warning_names_the_noisy_part(self):
        signal, _ = pulses(60)
        signal[20 * 60:40 * 60] = 0.3 * noise(60, "white", 20)
        summary, warning = self.run_cli(signal)
        self.assertEqual(summary["unreliable_s"], 20)
        self.assertIn("20.0-40.0 s", warning)

    def test_clean_signal_has_no_warning(self):
        summary, warning = self.run_cli(pulses(60)[0])
        self.assertEqual(summary["unreliable_s"], 0)
        self.assertEqual(warning, "")
