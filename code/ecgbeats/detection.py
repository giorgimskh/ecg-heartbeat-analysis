"""Find steep ECG edges, link weak edges to strong ones and enforce a beat gap."""
import numpy as np

def local_scale(g, fs, ratio=1.5):
    """99th percentile of edge strengths, adapted to bursts and level changes.

    Split the recording into blocks of about two seconds. The median peak
    strength of five neighboring blocks gives the local level. Take the
    percentile over every block within a factor `ratio` of that level. Two
    seconds alone hold too few samples for a stable percentile at 60 Hz.
    """
    n = max(1, int(len(g) / (2*fs)))
    cuts = [i*len(g)//n for i in range(n + 1)]
    blocks = [g[a:b] for a, b in zip(cuts, cuts[1:])]
    peaks = np.array([part.max() for part in blocks])
    scale, pools = np.empty(n), {}
    for i in range(n):
        # Shift the window inward at the ends so it keeps five blocks.
        start = max(0, min(i - 2, n - 5))
        level = np.median(peaks[start:start + 5])
        # Round to quarter octaves so that similar levels share one percentile.
        step = int(np.floor(4*np.log2(level) + .5)) if level else None
        if step not in pools:
            level = 2**(step/4) if level else 0
            pool = [part for part, peak in zip(blocks, peaks) if level/ratio <= peak <= level*ratio]
            pools[step] = (np.percentile(np.concatenate(pool), 99) if pool else 0) or level or g.max() or 1
        scale[i] = pools[step]
    # A pause must not turn its background noise into beats.
    return np.repeat(np.maximum(scale, .2*np.median(scale)), np.diff(cuts))

def slope(x, fs, width):
    """Signed edge strength after Gaussian smoothing. The width is in ms."""
    sigma = width * fs / 1000
    radius = int(np.ceil(3*sigma))
    kernel = np.exp(-.5*(np.arange(-radius, radius + 1)/sigma)**2)
    smooth = np.convolve(np.pad(x, radius, mode="edge"), kernel/kernel.sum(), "valid")
    return np.r_[0, smooth[2:] - smooth[:-2], 0]

def detect(x, fs, width=8, low=.25, high=.5, gap=200, ratio=1.5):
    g = abs(slope(x, fs, width))
    # Find edges first. A step in the scale could create or hide a local maximum.
    peaks = np.flatnonzero((g[1:-1] > g[:-2]) & (g[1:-1] >= g[2:])) + 1
    g /= local_scale(g, fs, ratio)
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
