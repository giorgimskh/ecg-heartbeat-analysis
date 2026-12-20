"""B4 and numerical checks. Run via the experiment driver."""
from timeit import timeit
import numpy as np
from scipy.interpolate import CubicSpline
from ecgbeats.peaks import thomas, spline, stationary
y = np.array([0., 2., 1., 0.])
expected = CubicSpline(range(4), y, bc_type='natural')
for x in np.linspace(0, 3, 31):
    np.testing.assert_allclose(spline(y)(x), expected(x), atol=1e-12)
for bisect in (False, True):
    assert abs(stationary(lambda x, d: 2*(1.25 - x) if d == 1 else - 2, 1, bisect)[0] - .25) < 1e-7
rows = []
for n in [4, 16, 64, 256]:
    a = np.diag(np.ones(n - 1), 1)
    matrix, b = 4*np.eye(n) + a + a.T, np.arange(n)/n
    error = max(abs(thomas(b) - np.linalg.solve(matrix, b)))
    assert error < 1e-14
    rows.append((n, error, timeit(lambda:thomas(b), number=10), timeit(lambda:np.linalg.solve(matrix, b), number=10)))
