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


def heart_rate(times, duration, window=10, unreliable=()):
    """Average heart rate in each window, as (start_s, end_s, bpm) tuples.

    Divide 60 by the mean interval between beats. An interval belongs to the
    window in which it ends. Skip intervals that touch an unreliable section.
    The rate is None if fewer than two intervals remain. The last window may
    be shorter than the others.
    """
    if not np.isfinite([duration, window]).all() or duration <= 0 or window <= 0:
        raise ValueError("duration and window must be positive")
    interval_stats(times)  # Reject unsorted or invalid times.
    peaks = np.asarray(times, dtype=float)
    first, last = peaks[:-1], peaks[1:]
    usable = np.ones(len(last), bool)
    for start, end in unreliable:
        usable &= (last < start) | (first >= end)
    rates = []
    for i in range(int(np.ceil(duration / window))):
        start, end = i*window, min((i + 1)*window, duration)
        rr = (last - first)[usable & (last >= start) & (last < (i + 1)*window)]
        rates.append((start, end, float(60 / rr.mean()) if len(rr) >= 2 else None))
    return rates
