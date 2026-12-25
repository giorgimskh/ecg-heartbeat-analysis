"""Synthetic recordings with known beat times and common disturbances."""
import numpy as np


def pulses(fs, seconds=60):
    """Return a clean ECG-like signal and its exact beat times."""
    t = np.arange(seconds * fs) / fs
    beats = np.arange(0.5, seconds - 0.5, 0.8371)
    signal = np.zeros(len(t))
    for beat in beats:
        signal += np.exp(-0.5 * ((t - beat) / 0.012) ** 2)
        signal += 0.25 * np.exp(-0.5 * ((t - beat - 0.25) / 0.05) ** 2)
    return signal, beats


def burst(signal, fs, start=20, seconds=1.1):
    """Add noise ten times taller than the beats."""
    changed = signal.copy()
    part = slice(int(start * fs), int((start + seconds) * fs))
    changed[part] += 10 * np.random.default_rng(0).standard_normal(len(changed[part]))
    return changed


def level_drop(signal, fs, factor=0.3):
    """Shrink the second half, like a loosening electrode."""
    changed = signal.copy()
    changed[len(changed) // 2:] *= factor
    return changed


def long_pause(signal, fs, start=20, stop=40):
    """Replace the beats with faint noise."""
    changed = signal.copy()
    part = slice(start * fs, stop * fs)
    changed[part] = 0.005 * np.random.default_rng(1).standard_normal(len(changed[part]))
    return changed
