# ECG heartbeat analysis · Giorgi Mskhrikadze

Use the [setup and run instructions](README.md) from the repository root.
The compact implementation covers phases 1–5. All experiments use the same
record split. Exclude paced records 102, 104, 107 and 217, then take alternating
records in numeric order starting with 100 for tuning. The other half stays
untouched. Use channel zero, which is usually MLII.

## Code map for the oral exam

| File | Lines | Purpose |
| --- | ---: | --- |
| `code/download_data.py` | 15 | Eligible IDs and cached downloads |
| `code/detection.py` | 35 | ECG edges, minimum separation and one-to-one matching |
| `code/peaks.py` | 54 | Thomas, natural spline, Newton and bisection |
| `code/clusters.py` | 35 | Beat features and k-means |
| `code/experiments.py` | 143 | Loading, tuning, scoring, plots, CSVs and logging |
| `tests/verify.py` | 18 | Independent reference checks and solver timing |

## Detection

The Gaussian weights sum to one. The centered difference estimates slope up
to a common scale, which cancels during normalization by the 99th percentile.
Keep local maxima of the absolute gradient. Link weak edges at most 40 ms
apart. A group needs a strong edge. Search the raw signal for its highest
sample, allowing a 25 ms margin within 60 ms of the strongest edge.
Keep stronger candidates first when enforcing the minimum gap. This positive
peak rule can perform poorly on inverted complexes.

Match the earliest available detection and annotation within 100 ms, each
at most once. Pool counts within the tuning set. Sensitivity is the fraction
of annotations matched, precision is the fraction of detections matched and
F1 is twice the number matched divided by the combined count.

A1 selects Gaussian width from 4, 8, 12 and 16 ms. A2 selects low and high
thresholds on a 4 by 4 grid (low on the vertical axis). A3 selects a gap
from 150, 200, 250 and 300 ms. Each stage keeps the first highest F1.
A4 evaluates fixed settings at 360, 180, 120, 90, 72 and 60 Hz. Taking every
k-th sample omits anti-alias filtering. Original annotation times stay fixed.

## Timing

The spline uses unit sample spacing. For values y, the interior second
derivatives M satisfy

```text
M[i-1] + 4 M[i] + M[i+1] = 6 (y[i+1] - 2 y[i] + y[i-1]).
```

Set endpoint curvatures to zero. For samples (0, 1, 0), the only unknown
is M[1] = -3. Thomas eliminates the lower diagonal and solves backward.
The cubic coefficients give value, slope and curvature on each interval.
Newton takes x minus slope divided by curvature. If the step leaves the
uphill interval or convergence fails, try bisection. Each midpoint moves
one quarter sample toward the uphill side on the first step, then half
as far each time. Require absolute slope below 1e-8 and negative curvature
within 50 evaluations. A failed estimate retains the detected sample.

The reference uses the highest sample within 50 ms of each annotation
and an eight-point 360 Hz spline. Unavailable references are omitted from
the refined comparisons. This reference may favor splines. For a second
comparison use the raw annotation error columns. B1 compares the sampled
maximum, a three-point parabola vertex and a spline maximum. B2 chooses
the lowest mean absolute error at 90 Hz among 4, 6, 8 and 12 points.
B3 reports the absolute slope by iteration for one beat, plus failures and
mean updates across complete matched 90 Hz windows. B4 measures ten solves
per size in seconds and checks maximum absolute difference. B5 uses
consecutive matches in both lists, with heart rate equal to 60 divided
by the interval in seconds.

## Clustering

Use complete windows from 250 ms before to 400 ms after each detection
with two neighboring beats. Subtract the window mean. Optional amplitude
normalization divides by the largest absolute value. Divide by the square
root of window width so distance measures mean squared shape difference.
Optional RR features divide previous and next intervals by the median
interval and subtract one.

For each of three seeded starts, k-means++ selects centers with probability
proportional to squared distance to the nearest existing center after the
first random choice. Alternate nearest-center assignment and averaging
50 times. Keep the smallest within-cluster sum of squares J. The largest
cluster is normal. Score only matched N and V beats. The fit includes S
and unmatched detections. TP and FN count flagged and missed ventricular
beats. FP and TN count flagged and unflagged normal beats.

C1–C3 choose k, RR features and normalization in sequence by maximizing
sensitivity minus false-alarm rate, equivalent to maximizing balanced
accuracy. C4 compares per-record and pooled fits. They are identical in
the single-record preview. C5 refits each record at each rate with fixed
settings. A1–C5 each produce a CSV and PNG. B1 plots means with 95th
percentiles in the CSV. B5 plots RR error with heart-rate error in the CSV.

## Checks and limits

The experiment driver automatically runs `tests/verify.py`. SciPy checks
the natural spline and NumPy's dense solver checks the Thomas solutions.
Both root methods are tested on a quadratic with a known maximum. These
focused checks replace the earlier full suite. The loader assumes complete,
valid MIT-BIH files. The preview is for record 100. The full run expects
all tuning records. Noise experiments and held-out evaluation are pending.
