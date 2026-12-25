"""Single-channel ECG peak timing for research and education."""

import numpy as np

from .detection import detect
from .peaks import refine
from .intervals import heart_rate, interval_stats
from .quality import unreliable_sections

__all__ = ["beat_times", "heart_rate", "interval_stats", "unreliable_sections"]


def beat_times(samples, fs: float, *, method="spline", invert=False) -> np.ndarray:
    """Return peak times in seconds from the first uniformly spaced sample.

    fs is in Hz. Use invert=True for downward peaks. Interpolation falls
    back to the sampled peak at boundaries or if no maximum is found.
    """
    if method not in ("sample", "parabola", "spline"):
        raise ValueError("method must be sample, parabola or spline")
    if not np.isfinite(fs) or not 60 <= fs <= 2000:
        raise ValueError("sampling rate must be between 60 and 2000 Hz")
    signal = np.asarray(samples, dtype=float)
    if signal.ndim != 1 or signal.size < 3 or not np.isfinite(signal).all():
        raise ValueError("expected one channel with at least three finite samples")
    if invert:
        signal = -signal

    peaks = detect(signal, fs, width=7, low=0.2, high=0.55, gap=250)
    positions = peaks.astype(float)
    if method == "parabola":
        inside = (peaks > 0) & (peaks < len(signal) - 1)
        p = peaks[inside]
        left, center, right = signal[p - 1], signal[p], signal[p + 1]
        bend = 2 * center - left - right
        positions[inside] += np.divide(
            right - left, 2 * bend, out=np.zeros_like(center),
            where=(bend > 0) & (center >= left) & (center >= right),
        )
    elif method == "spline":
        for i, peak in enumerate(peaks):
            refined = refine(signal, peak, 12)
            if np.isfinite(refined):
                positions[i] = refined
    return positions / fs
