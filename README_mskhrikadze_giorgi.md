# ECG heartbeat analysis · Giorgi Mskhrikadze

## Reproduction

Tested on Fedora Linux 44, AMD Ryzen 7 250, Python 3.14.10, NumPy 2.5.3,
Matplotlib 3.11.2, pandas 3.1.2, WFDB 6.3.0 and SciPy 1.18.1.
The full run took **86.13 seconds** with all records cached. That includes
loading, numerical verification, experiments and plots. Downloading data
and building the PDFs are separate. The target is under 600 seconds.
Timing measurements depend on machine load.

From the repository root, use an environment with the dependencies below.

```sh
python -m pip install -r requirements.txt
python code/download_data.py
python code/run_all.py
```

To try just record 100, download with `python code/download_data.py 100`
and run `python code/run_all.py --preview`. Preview results stay under
`results/preview/`. This skips D2 and cannot measure the effect of
pooling records. Record 100 has a single ventricular annotation.

## Study split

The [MIT-BIH Arrhythmia Database](https://physionet.org/content/mitdb/1.0.0/)
is cached locally under `data/`. Exclude paced records 102, 104, 107 and
217. Use alternating records in numeric order starting with 100 for tuning.
Freeze the chosen settings before loading the other 22 records for D2.
The split is by record. Use channel zero, usually MLII. Map N, L, R, e and j
to normal, V and E to ventricular, and A, a, J and S to supraventricular.
Ignore other symbols. The exact lists are in `results/run_log.txt`.

## Code map for the oral exam

| File | Lines | Purpose |
| --- | ---: | --- |
| `code/download_data.py` | 15 | Eligible IDs and cached downloads |
| `code/detection.py` | 35 | ECG edges, minimum separation and one-to-one matching |
| `code/peaks.py` | 54 | Thomas, natural spline, Newton and bisection |
| `code/clusters.py` | 39 | Beat features and k-means |
| `code/experiments.py` | 159 | Data, A–C tuning, scoring and plotting |
| `code/run_all.py` | 28 | D1, D2 and total runtime |
| `tests/verify.py` | 18 | Independent reference checks and solver timing |

Implementation totals 330 lines. Including the verification file gives 348
physical lines. Check with `wc -l code/*.py tests/*.py`.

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
within 50 evaluations. A failed estimate retains the detected sample. For three samples L, C, R
with a local maximum at C, the parabolic shift in samples is
`(R - L) / (2 * ((C - L) + (C - R)))`. Keep the center for a flat or
non-maximum triple.

The reference uses the highest sample within 50 ms of each annotation
and an eight-point 360 Hz spline. Unavailable references are omitted from
the refined comparisons. This reference may favor splines. For a second
comparison use the raw annotation error columns. B1 compares the sampled
maximum, a three-point parabola vertex and a spline maximum. B2 chooses
the lowest mean absolute error at 90 Hz among 4, 6, 8 and 12 points.
B3 reports the absolute slope by iteration for one beat, plus failures and
mean updates across complete matched 90 Hz windows. The initial evaluation
has index zero. Each solver is evaluated independently for B3. B4 measures ten solves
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
up to 50 times, stopping when assignments stabilize. Keep the smallest within-cluster sum of squares J. The largest
cluster is normal. Score only matched N and V beats. The fit includes S
and unmatched detections. TP and FN count flagged and missed ventricular
beats. FP and TN count flagged and unflagged normal beats.

C1–C3 choose k, RR features and normalization in sequence by maximizing
sensitivity minus false-alarm rate, equivalent to maximizing balanced
accuracy. C4 compares per-record and pooled fits. They are identical in
the single-record preview. C5 refits each record at each rate with fixed
settings.

## Robustness and final evaluation

D1 adds Gaussian noise after subsampling to 90 Hz. Standard deviations are
0, 0.02, 0.05, 0.10 and 0.20 mV. Resetting the generator to seed 42 for each
strength scales the same noise realization across conditions. Use the clean
360 Hz references throughout. At zero noise D1 must agree with A4 and B1
at 90 Hz. Timing errors apply only to matched beats with valid references,
so compare them with the detection scores.

D2 uses the detection settings chosen in A1–A3, the window chosen in B2
and the per-record settings chosen in C1–C3. The settings selected on this
run were an 8 ms Gaussian width, low and high thresholds of 0.10 and 0.40,
a 250 ms minimum gap, 12 spline points and three waveform clusters without
extra RR coordinates or amplitude normalization. The clustering generator
uses seed 42. The centers are fitted independently in each record without
class labels. There is no test-set parameter search.

Read the detection columns `sensitivity`, `precision` and `f1` separately
from `V_sensitivity`, `false_alarm`, `agreement` and the four N/V confusion
counts. The latter exclude unmatched detections, S beats and incomplete
windows. The columns `sample`, `parabola` and `spline` give mean absolute
timing error in ms. The prefixes `p95_`, `raw_`, `rr_` and `bpm_` denote the
95th percentile, mean against raw annotation times, mean RR error in ms and
mean instantaneous heart-rate error in bpm.

## Output inventory

Each stem below produces both a PNG and a CSV in `results/`. The full run
also writes `results/run_log.txt`. The preview directory is optional.

| Group | Output stems |
| --- | --- |
| Detection | `A1_width`, `A2_thresholds`, `A3_gap`, `A4_sampling` |
| Timing | `B1_timing_ms`, `B2_window`, `B3_slope_residual`, `B4_solver_seconds`, `B5_RR_ms` |
| Clustering | `C1_elbow`, `C2_features`, `C3_amplitude`, `C4_pooling`, `C5_sampling` |
| Robustness and test | `D1_noise_90Hz`, `D2_test` |
| Explanatory figures | `detected_100`, `peak_90Hz` |

## Verification and document builds

The experiment driver automatically runs `tests/verify.py`. SciPy checks
the natural spline and NumPy's dense solver checks the Thomas solutions.
Both root methods are tested on a quadratic with a known maximum. To run
only these checks on Linux use `PYTHONPATH=code python tests/verify.py`.
For a stricter full run use `python -W error::RuntimeWarning code/run_all.py`.

The LaTeX files are skeletons. Replace prompts with your own analysis and
citations. Review the declaration before signing. The date is the PDF
build date. Keep the finished report and deck within eight pages each.
With TeX Live, Beamer, TeX Gyre, and latexmk installed, run from the root

```sh
(cd report && latexmk -pdf p2_np_mskhrikadze_giorgi_report.tex)
(cd presentation && latexmk -pdf p2_np_mskhrikadze_giorgi_presentation.tex)
```

These generate the matching PDFs in `report/` and `presentation/`. Without
the full figures, the source shows placeholders. Run the full study first
to include the result plots. Keep the relative folder layout in the ZIP.
Exclude raw downloads, Python caches and the local environment.
