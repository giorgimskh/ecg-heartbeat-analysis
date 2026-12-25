"""Check the offline dashboard against the public Python API using Node.js."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

import numpy as np

from ecgbeats import beat_times, heart_rate, unreliable_sections
from tests.recordings import READABLE, UNREADABLE
from tests.signals import burst, level_drop, long_pause, noise, pulses

DASHBOARD = Path(__file__).resolve().parents[1] / "dashboard.html"


@unittest.skipUnless(shutil.which("node"), "Node.js is needed for dashboard tests")
class DashboardTests(unittest.TestCase):
    def run_js(self, body, data=None):
        engine = DASHBOARD.read_text(encoding="utf-8").split('<script id="engine">')[1].split("</script>")[0]
        script = 'const input = JSON.parse(require("node:fs").readFileSync(0, "utf8"));\n'
        result = subprocess.run(
            ["node", "-e", engine + "\n" + script + body], input=json.dumps(data),
            text=True, capture_output=True, timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_synthetic_demo_matches_python(self):
        fixtures = self.run_js("""
            const cases = [60, 72, 90, 120, 180, 360].map(fs => {
              const x = synthetic(fs);
              return [fs, Array.from(x), analyze(x, fs)];
            });
            console.log(JSON.stringify(cases));
        """)
        for fs, x, timings in fixtures:
            self.assertEqual(len(timings), 24)
            self.check_times(fs, x, timings)

    def test_noisy_pulses_and_flat_signals(self):
        rng = np.random.default_rng(99)
        cases = [(360, [0] * 800)]
        for fs in (60, 100, 250, 360, 500, 2000):
            t = np.arange(4 * fs) / fs
            x = rng.normal(0, 0.008, len(t))
            for peak in (0.03, 0.951, 1.816, 2.769, 3.99):
                x += np.exp(-0.5 * ((t - peak) / 0.013) ** 2)
            cases.append((fs, x.tolist()))
        output = self.run_js(
            "console.log(JSON.stringify(input.map(([fs, x]) => analyze(x, fs))));", cases
        )
        for (fs, x), timings in zip(cases, output, strict=True):
            self.check_times(fs, x, timings)

    def test_bursts_and_level_changes_match_python(self):
        cases = []
        for fs in (60, 250, 360):
            for change in (burst, level_drop, long_pause):
                cases.append((fs, change(pulses(fs)[0], fs).tolist()))
        output = self.run_js(
            "console.log(JSON.stringify(input.map(([fs, x]) => analyze(x, fs))));", cases
        )
        for (fs, x), timings in zip(cases, output, strict=True):
            self.assertGreater(len(timings), 0)
            self.check_times(fs, x, timings)

    def test_unreliable_sections_match_python(self):
        cases = []
        for fs in (60, 250, 360):
            clean = pulses(fs)[0]
            mixed = clean.copy()
            mixed[20 * fs:40 * fs] = 0.3 * noise(fs, "pink", 20)
            for x in (clean, mixed, noise(fs, "white"), noise(fs, "brown", 7), burst(clean, fs), np.zeros(fs)):
                cases.append((fs, x.tolist(), beat_times(x, fs).tolist()))
        output = self.run_js(
            "console.log(JSON.stringify(input.map(([fs, x, times]) => unreliableSections(x, fs, times))));", cases
        )
        self.assertTrue(any(output))
        for (fs, x, times), sections in zip(cases, output, strict=True):
            with self.subTest(fs=fs, samples=len(x)):
                expected = unreliable_sections(x, fs, times)
                self.assertEqual(len(sections), len(expected))
                if expected:
                    np.testing.assert_allclose(sections, expected, rtol=0, atol=1e-8)

    def check_times(self, fs, x, timings):
        for method in ("sample", "parabola", "spline"):
            with self.subTest(fs=fs, method=method):
                np.testing.assert_allclose(
                    [event[method] for event in timings], beat_times(x, fs, method=method),
                    rtol=0, atol=1e-8,
                )

    def test_csv_import_and_export(self):
        output = self.run_js("""
            const x = readCSV(input, "lead, II");
            const csv = toCSV([{sample: 0.2}, {sample: 1.05}], "sample");
            console.log(JSON.stringify([Array.from(x), csv]));
        """, 'time,"lead, II"\r\n0,-0.3\r\n1,2e-2\r\n2,0')
        self.assertEqual(output, [[-0.3, 0.02, 0], "beat,time_s,rr_ms\r\n1,0.200000,\r\n2,1.050000,850.000\r\n"])

    def test_csv_rejects_ambiguous_and_invalid_data(self):
        bad = ["ecg,ecg\n0,1", "a\n2", "ecg\nNaN", "ecg\n1\n\n2", "ecg\n0x20"]
        errors = self.run_js("""
            console.log(JSON.stringify(input.map(text => {
                try { readCSV(text, "ecg"); return false; }
                catch (error) { return true; }
            })));
        """, bad)
        self.assertTrue(all(errors))

    def test_csv_layouts_match_python(self):
        cases = [case[:2] for case in READABLE.values()]
        output = self.run_js("""
            console.log(JSON.stringify(input.map(([text, column]) => {
                const {names, rate} = csvLayout(text);
                return [Array.from(readCSV(text, column)), rate, names.includes(column)];
            })));
        """, cases)
        for (name, (_, _, values, rate)), result in zip(READABLE.items(), output, strict=True):
            with self.subTest(name):
                np.testing.assert_allclose(result[0], values)
                self.assertEqual(result[1:], [rate, True])
        errors = self.run_js("""
            console.log(JSON.stringify(input.map(([text, column]) => {
                try { return readCSV(text, column).length; }
                catch (error) { return error.message; }
            })));
        """, list(UNREADABLE.values()))
        for name, error in zip(UNREADABLE, errors, strict=True):
            with self.subTest(name):
                self.assertIsInstance(error, str)

    def test_interval_summary_matches_python(self):
        from ecgbeats import interval_stats

        cases = [[], [0], [1, 2], [0.15, 0.95, 1.95, 2.85], [1, 2, 3, 4]]
        output = self.run_js("console.log(JSON.stringify(input.map(intervalStats)));", cases)
        for times, stats in zip(cases, output, strict=True):
            expected = interval_stats(times)
            for metric, key in (("median", "median_rr_ms"), ("sdrr", "sdrr_ms"), ("rmssd", "rmssd_ms")):
                self.assertAlmostEqual(stats[metric], expected[key])

    def test_heart_rate_matches_python(self):
        rng = np.random.default_rng(5)
        times = np.cumsum(rng.uniform(0.4, 1.4, 70)).tolist()
        cases = [[times, 65.3, size, bad] for size in (5, 10, 30, 60) for bad in ([], [[20, 30]], [[0, 65.3]])]
        cases += [[[], 5, 10, []], [[1, 2], 5, 10, []]]
        output = self.run_js("console.log(JSON.stringify(input.map(c => heartRate(...c))));", cases)
        for case, rates in zip(cases, output, strict=True):
            expected = heart_rate(*case)
            self.assertEqual(len(rates), len(expected))
            for actual, window in zip(rates, expected):
                for a, b in zip(actual, window, strict=True):
                    self.assertAlmostEqual(a, b)

    def test_peak_navigation(self):
        actual = self.run_js("""
            const indexes = input.map(t => nearestIndex([1, 2, 4, 5], t));
            console.log(JSON.stringify(indexes));
        """, [-1, 1.4, 2.3, 4, 4.9, 6])
        self.assertEqual(actual, [0, 0, 1, 2, 3, 3])
