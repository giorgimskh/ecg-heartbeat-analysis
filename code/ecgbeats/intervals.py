"""Descriptive statistics for the detected intervals, without beat classification."""
from collections.abc import Sequence

import numpy as np


def interval_stats(times: Sequence[float] | np.ndarray) -> dict[str, float | None]:
    """Summarize increasing peak times in seconds. All output values are in ms.

    SDRR uses the sample standard deviation. RMSSD uses successive differences.
    Neither metric removes missed or extra detections. Return None if there
    are too few intervals for a statistic.
    """
    peaks = np.asarray(times, dtype=float)
    if peaks.ndim != 1 or not np.isfinite(peaks).all():
        raise ValueError("peak times must be a finite one-dimensional sequence")
    rr = np.diff(peaks) * 1000
    if np.any(rr <= 0):
        raise ValueError("peak times must be strictly increasing")
    return {
        "median_rr_ms": float(np.median(rr)) if rr.size else None,
        "sdrr_ms": float(np.std(rr, ddof=1)) if rr.size >= 2 else None,
        "rmssd_ms": float(np.sqrt(np.mean(np.diff(rr) ** 2))) if rr.size >= 2 else None,
    }
