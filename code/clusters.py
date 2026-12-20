"""Lloyd updates minimize the sum of squared distances to assigned centers."""
import numpy as np
def kmeans(x, k):
    rng, best = np.random.default_rng(42), np.inf
    for _ in range(3):
        centers = np.repeat(x[[rng.integers(len(x))]], k, axis=0)
        nearest = np.full(len(x), np.inf)
        for j in range(1, k):
            nearest = np.minimum(nearest, ((x - centers[j - 1])**2).sum(axis=1))
            centers[j] = x[rng.choice(len(x), p=nearest/nearest.sum() if nearest.sum() else None)]
        previous = None
        for step in range(50):
            # Drop the squared length of x, common to all centers.
            distances = (centers**2).sum(axis=1) - 2*np.einsum('ij,kj->ik', x, centers)
            groups = distances.argmin(axis=1)
            if np.array_equal(previous, groups):
                break
            previous = groups
            for i in np.unique(groups):
                centers[i] = x[groups == i].mean(axis=0)
        cost = np.sum((x - centers[groups])**2)
        if cost < best:
            best, labels = cost, groups
    return best, labels != np.bincount(labels).argmax()

def features(x, fs, peaks, labels, rr, normalize):
    offsets = np.arange(-round(.25*fs), round(.4*fs) + 1)
    ids = np.flatnonzero((peaks + offsets[0] >= 0) & (peaks + offsets[-1] < len(x)))
    ids = ids[(ids > 0) & (ids < len(peaks) - 1)]
    shape = x[peaks[ids, None] + offsets]
    shape -= shape.mean(axis=1, keepdims=True)
    if normalize:
        shape /= np.maximum(abs(shape).max(axis=1, keepdims=True), 1e-12)
    shape /= np.sqrt(len(offsets))
    if rr:
        gaps = np.diff(peaks)
        timing = np.column_stack((gaps[ids - 1], gaps[ids])) / np.median(gaps) - 1
        shape = np.column_stack((shape, timing))
    return shape, labels[ids]
