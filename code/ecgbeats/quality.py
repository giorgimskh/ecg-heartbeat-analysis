"""Flag parts of a recording where the detected beats look like noise."""
import numpy as np

from .detection import slope


def unreliable_sections(samples, fs, times, limit=4.5):
    """Return (start, end) pairs in seconds where beats cannot be trusted.

    Real beats resemble each other and rise steeply above the signal between
    them. Score sections of about ten seconds by similarity times contrast.
    Sections with fewer than three beats cannot be judged and are not listed.
    Pass the times from beat_times for the same samples. Inverting the signal
    does not change the result.
    """
    x = np.asarray(samples, dtype=float)
    peaks = np.rint(np.asarray(times, dtype=float) * fs).astype(int)
    edges = slope(x, fs, 7)
    near, reach = round(.08*fs), round(.1*fs)
    background = np.ones(len(x), bool)
    for p in peaks:
        background[max(0, p - reach):p + reach + 1] = False
    peaks = peaks[(peaks >= reach) & (peaks < len(x) - reach)]

    n = max(1, int(len(x) / (10*fs)))
    cuts = [i*len(x)//n for i in range(n + 1)]
    sections = []
    for start, end in zip(cuts, cuts[1:]):
        beats = peaks[(peaks >= start) & (peaks < end)]
        rest = edges[start:end][background[start:end]]
        if len(beats) < 3 or len(rest) < fs/4:
            continue
        height = np.median([abs(edges[p - reach:p + reach + 1]).max() for p in beats])
        shapes = np.array([edges[p - near:p + near + 1] for p in beats])
        norms = np.sqrt((shapes**2).sum(1, keepdims=True))
        shapes = shapes / np.where(norms, norms, 1)
        # Compare each beat with its closest half, so mixed beat types still pass.
        similar = []
        for i, row in enumerate(shapes @ shapes.T):
            others = np.sort(np.delete(row, i))
            similar.append(others[len(others)//2:].mean())
        if np.median(similar)*height < limit*np.sqrt((rest**2).mean()):
            if sections and sections[-1][1] == start/fs:
                sections[-1] = (sections[-1][0], end/fs)
            else:
                sections.append((start/fs, end/fs))
    return sections
