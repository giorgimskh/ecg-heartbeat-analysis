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


def noise(fs, color, seconds=60):
    """Return noise without any heartbeat. Brown noise drifts, white noise hisses."""
    n = seconds * fs
    spectrum = np.fft.rfft(np.random.default_rng(0).standard_normal(n))
    frequency = np.maximum(np.fft.rfftfreq(n, 1 / fs), 0.5)
    return np.fft.irfft(spectrum / frequency ** {"white": 0, "pink": 0.5, "brown": 1}[color], n)
