import unittest

import numpy as np

from ecgbeats import beat_times
from ecgbeats.peaks import refine, spline, thomas


class NumericalTests(unittest.TestCase):
    def test_tridiagonal_solver(self):
        for n in (1, 4, 64):
            rhs = np.random.default_rng(42).normal(size=n)
            solution = thomas(rhs)
            actual = 4 * solution
            actual[1:] += solution[:-1]
            actual[:-1] += solution[1:]
            np.testing.assert_allclose(actual, rhs, atol=1e-12)

    def test_spline_reproduces_knots_with_natural_ends(self):
        samples = [1, 4, -1, 3, 0]
        curve = spline(samples)
        np.testing.assert_allclose([curve(i) for i in range(5)], samples, atol=1e-12)
        self.assertAlmostEqual(curve(0, 2), 0)
        self.assertAlmostEqual(curve(4, 2), 0)

    def test_refinement_needs_a_complete_window(self):
        signal = np.zeros(12)
        signal[6] = 1
        self.assertTrue(np.isnan(refine(signal, 5, 12)))
        self.assertTrue(np.isnan(refine(signal, 7, 12)))
        self.assertTrue(np.isfinite(refine(signal, 6, 12)))

    def test_refractory_period(self):
        signal = np.zeros(360)
        signal[[90, 130, 260]] = [1, 0.6, 1]
        np.testing.assert_allclose(beat_times(signal, 360, method="sample"), np.array([90, 260]) / 360)

    def test_inverting_does_not_modify_input(self):
        signal = -np.exp(-0.5 * ((np.arange(240) - 120) / 4) ** 2)
        original = signal.copy()
        beat_times(signal, 120, invert=True)
        np.testing.assert_array_equal(signal, original)
