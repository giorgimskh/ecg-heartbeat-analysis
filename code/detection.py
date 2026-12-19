"""Find steep ECG edges, link weak edges to strong ones and enforce a beat gap."""
import numpy as np

def detect(x, fs, width=8, low=.25, high=.5, gap=200):
    sigma = width * fs / 1000
    radius = int(np.ceil(3*sigma))
    kernel = np.exp(-.5*(np.arange(-radius, radius + 1)/sigma)**2)
    smooth = np.convolve(np.pad(x, radius, mode="edge"), kernel/kernel.sum(), "valid")
    g = np.r_[0, abs(smooth[2:] - smooth[:-2]), 0]
    g /= np.percentile(g, 99) or g.max() or 1
    peaks = np.flatnonzero((g[1:-1] > g[:-2]) & (g[1:-1] >= g[2:])) + 1
    weak = peaks[g[peaks] >= low]
    candidates = []
    for group in np.split(weak, np.flatnonzero(np.diff(weak) > round(.04*fs)) + 1):
        if len(group) and g[group].max() >= high:
            edge = group[g[group].argmax()]
            start = max(0, edge - round(.06*fs), group[0] - round(.025*fs))
            end = min(edge + round(.06*fs), group[-1] + round(.025*fs))
            candidates.append((g[edge], start + x[start:end + 1].argmax()))
    blocked, beats = np.zeros(len(x), bool), []
    distance = int(np.ceil(fs*gap/1000))
    for strength, p in sorted(candidates, reverse=True):
        if not blocked[p]:
            beats.append(p)
            blocked[max(0, p - distance + 1):p + distance] = True
    return np.array(sorted(beats), int)

def match(times, peaks, fs, tolerance=.1):
    j = 0
    for i, time in enumerate(times):
        while j < len(peaks) and peaks[j]/fs < time - tolerance - 1e-12:
            j += 1
        if j < len(peaks) and peaks[j]/fs <= time + tolerance + 1e-12:
            yield i, j
            j += 1
