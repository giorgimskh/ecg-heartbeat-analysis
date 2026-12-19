"""Natural cubic interpolation in sample units, with zero endpoint curvature."""
import numpy as np

def thomas(rhs):
    # Equal knot spacing gives diagonals 1, 4, 1. Eliminate, then substitute.
    x, d = np.array(rhs, float), np.full(len(rhs), 4.0)
    for i in range(1, len(x)):
        d[i] -= 1 / d[i - 1]
        x[i] -= x[i - 1] / d[i - 1]
    x[-1] /= d[-1]
    for i in reversed(range(len(x) - 1)):
        x[i] = (x[i] - x[i + 1]) / d[i]
    return x

def spline(y):
    curvature = np.r_[0, thomas(6 * np.diff(y, n=2)), 0]
    b = np.diff(y) - (2*curvature[:-1] + curvature[1:]) / 6
    c, d = curvature[:-1]/2, np.diff(curvature)/6
    def value(x, order=0):
        i = min(int(x), len(y) - 2)
        t = x - i
        if order == 1:
            return b[i] + t*(2*c[i] + 3*d[i]*t)
        if order == 2:
            return 2*c[i] + 6*d[i]*t
        return y[i] + t*(b[i] + t*(c[i] + d[i]*t))
    return value

def stationary(s, center, bisect=False):
    left = center if s(center, 1) >= 0 else center - 1
    x, history = (left + 0.5 if bisect else center), []
    for step in range(50):
        slope, curvature = s(x, 1), s(x, 2)
        history.append(abs(slope))
        if abs(slope) < 1e-8 and curvature < 0:
            return x - center, history
        if bisect:
            # Move to the midpoint of the uphill half of the interval.
            x += np.sign(slope) * 0.25 / 2**step
        elif curvature and left <= x - slope/curvature <= left + 1:
            x -= slope/curvature
        else:
            break
    return np.nan, history

def refine(signal, peak, m):
    mid = m//2
    if peak < mid or peak + mid > len(signal):
        return np.nan
    s = spline(signal[peak - mid:peak + mid])
    shift, _ = stationary(s, mid)
    if np.isnan(shift):
        shift, _ = stationary(s, mid, True)
    return peak + shift
