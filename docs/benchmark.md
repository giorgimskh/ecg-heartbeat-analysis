# Comparing heartbeat detectors

[Back to ECGbeats](../README.md) · [Scoring code](../code/benchmark.py) · [Offline tests](../tests/test_benchmark.py)

## What still works at 60 samples per second?

The study asks whether a wearable can keep only one ECG sample in six and still
measure the heart well.

| Question | Answer | Result |
| --- | --- | --- |
| Can we find the beats? | **Yes** | 98.7% of real beats found, 98.9% of detections correct |
| Can we measure heart rate? | **Yes, usually** | Off by 1.3 beats per minute on average. 90% of 10-second readings were within 5 |
| Can we time each peak exactly? | **Partly** | Average error of 4.8 ms, cut to 2.4 ms by estimating between samples |
| Can we spot abnormal beats by shape? | **Not reliably** | Flagged 93% of ventricular (abnormal) beats, but also 45% of normal ones |

Results come from 22 real recordings that were not used to choose the settings.
The first two rows come from `code/benchmark.py` and the last two from the
separate study in `code/run_all.py`, which [tunes its own detector](#reproduce-the-table).
Timing is compared with a refined peak at 360 samples per second.

## Protocol

The [record list](../code/download_data.py) contains 44 MIT-BIH recordings.
The original experiments use alternating records for tuning and evaluation.
The benchmark uses only the 22 evaluation records, starting with 101.
The split is by recording. It does not establish patient-level independence.

1. Read channel zero and the original annotation times at 360 Hz. Keep beat
   symbols `N L R e j V E A a J S`, matching the original experiment.
2. Run the public Python `beat_times` function with its default spline refinement.
   Run WFDB XQRS and GQRS with their default detector settings on the same
   samples. All detectors process each record independently.
3. Repeat at 60 Hz by taking every sixth sample. This matches the original
   experiment's direct decimation. There is no anti-alias filter. This is a
   stress test, not an evaluation of a separate physical 60 Hz device.
4. Match sorted reference times to the first available prediction within
   the inclusive tolerance. Each event can match once. Count unmatched
   predictions as FP and missed references as FN. Pool TP, FP and FN across
   recordings before calculating precision, recall and F1.
5. Repeat scoring with a ±50 ms tolerance. A detector can find the correct
   region while placing its marker away from the annotated timestamp. No
   per-detector delay correction or retuning is applied.

ECGbeats uses parameters tuned on the other 22 recordings and
[three more datasets](#how-were-the-settings-chosen). The WFDB
implementations use their defaults. Treat the comparison as evidence for
these configurations on this split. Differences of a few hundredths of a
percentage point are too small to support a general ranking.

## Does the matching window matter?

| Detector | 360 Hz, ±100 ms | 360 Hz, ±50 ms | 60 Hz, ±100 ms | 60 Hz, ±50 ms |
| --- | ---: | ---: | ---: | ---: |
| ECGbeats | 98.78% | 97.93% | 98.79% | 94.86% |
| WFDB XQRS | 98.82% | 98.02% | 90.27% | 19.29% |
| WFDB GQRS | 99.18% | 97.24% | 99.06% | 95.69% |

These are pooled F1 scores. XQRS is particularly sensitive to the scoring
window in the 60 Hz experiment. Review marker offsets before interpreting
the change as missed beats.

## How accurate is the heart rate?

The script also calculates the average heart rate in each ten-second window,
from the detected beats and from the annotated beats. It uses the same formula
for both and does not skip unreliable sections. Windows need at least two
intervals from each source.

| Detector | 360 Hz, mean error | 360 Hz, within 5 bpm | 60 Hz, mean error | 60 Hz, within 5 bpm |
| --- | ---: | ---: | ---: | ---: |
| ECGbeats | 1.28 bpm | 91.6% | 1.25 bpm | 90.3% |
| WFDB XQRS | 0.87 bpm | 94.2% | 10.17 bpm | 69.4% |
| WFDB GQRS | 0.79 bpm | 93.1% | 0.90 bpm | 92.4% |

One missed or extra beat changes a ten-second average by several bpm, so most
large errors come from detection and not from peak timing.

## How were the settings chosen?

Earlier versions divided every edge by one 99th percentile for the whole
recording. A 1.1 s noise burst could then hide every beat. The detector now
scales edges to blocks of similar strength. The [robustness tests](../tests/test_robustness.py)
cover bursts, amplitude drops, pauses and heart rates up to 235 bpm.

The settings were then tuned on part of four PhysioNet datasets and scored
once on the rest. The rule was the highest mean F1 with each dataset counted
equally, among settings that keep every beat after an amplitude drop.

| Dataset | Tuning | Test |
| --- | --- | --- |
| [MIT-BIH](https://physionet.org/content/mitdb/1.0.0/), 360 and 60 Hz | 22 recordings | The other 22 |
| [SVDB](https://physionet.org/content/svdb/1.0.0/), 128 Hz | First 39 recordings | Last 39 |
| [INCART](https://physionet.org/content/incartdb/1.0.0/), 257 Hz | Odd patients, minutes 0–10 | Even patients, minutes 10–20 |
| [NSTDB](https://physionet.org/content/nstdb/1.0.0/), noisy parts at 18, 12 and 6 dB | Recording 118 | Recording 119 |

Test F1 at ±100 ms, before and after tuning with the local scale in place

| Test data | Before | Tuned | WFDB XQRS | WFDB GQRS |
| --- | ---: | ---: | ---: | ---: |
| MIT-BIH, 360 Hz | 99.11% | 98.78% | 98.82% | 99.18% |
| MIT-BIH, 60 Hz | 98.88% | 98.79% | 90.27% | 99.06% |
| SVDB | 98.40% | 99.07% | 98.34% | 99.15% |
| INCART lead I | 91.44% | 91.02% | 92.58% | 93.76% |
| INCART lead II | 98.26% | 99.25% | 99.14% | 98.92% |
| NSTDB | 87.06% | 92.18% | 91.22% | 74.36% |

Outside NSTDB, false detections fell from 8,344 to 6,053 and missed beats rose
from 3,399 to 4,414. On MIT-BIH at 360 Hz, missed beats rose from 109 to 570.
The original whole-recording scale reached 99.21% there.

A minimum gap of 300 ms scored higher in tuning. It was rejected because it
finds fewer than half the beats above 200 bpm.

Limits of this comparison

- Overall scores of the MIT-BIH, SVDB and NSTDB test recordings were seen
  before tuning. They were not used to pick settings. The INCART test minutes
  were new.
- NSTDB adds noise to MIT-BIH recordings. Its test is one recording at three
  noise levels.
- SVDB, INCART and NSTDB scores count every beat label. MIT-BIH scores use
  the symbols listed above.
- The detector still reports beats in pure noise. The [quality check](#how-well-does-the-quality-check-work) flags most of it.
- The repository script reproduces the MIT-BIH results only.

## How well does the quality check work?

`unreliable_sections` multiplies two numbers for each section of about ten
seconds. Similarity is the typical correlation between a beat's edges and the
closest half of the other beats. Contrast is the typical steepest edge of a
beat divided by the RMS edge strength between beats. Sections scoring below
4.5 are flagged.

The limit was chosen on the tuning data above and then scored once on the test
data. A false warning is a flagged section where the detector reached at least
90% F1.

| Test data | False warnings |
| --- | ---: |
| MIT-BIH, 360 Hz | 6 of 3,830 (0.16%) |
| MIT-BIH, 60 Hz | 11 of 3,841 (0.29%) |
| SVDB | 58 of 6,838 (0.85%) |
| INCART lead I | 26 of 1,946 (1.34%) |
| INCART lead II | 6 of 2,424 (0.25%) |
| NSTDB | 0 of 680 (0.00%) |

The signals without a heartbeat are the NSTDB noise recordings at 360, 120 and
60 Hz, with first halves for tuning and second halves for testing, plus
synthetic noise.

| Signal without a heartbeat | Sections flagged |
| --- | ---: |
| Baseline wander (`bw`) | 540 of 540 (100%) |
| Muscle noise (`ma`) | 534 of 540 (98.9%) |
| Electrode motion (`em`) | 372 of 540 (68.9%) |
| Synthetic white, pink and brown noise | 810 of 810 (100%) |

Electrode motion is the weak spot because its jumps can resemble beats. The
check also misses many sections where noise only partly hides the heartbeat.
Of the NSTDB sections with F1 below 50%, it flagged 26 of 79. Five INCART
lead I recordings were flagged for more than half their length. Mean section
F1 in those was 57% to 77%.

## Why does record 207 stand out?

At 360 Hz and ±100 ms, record 207 accounts for 326 of the 610 unmatched
ECGbeats predictions. Of those 326, **283 fall within 100 ms of a `!`
annotation**, which is outside the selected reference set. That overlap
helps explain the concentration of errors. It does not establish that
those predictions were correct.

The `fp_near_bang` column counts each unmatched prediction at most once,
even when several such annotations are nearby. This diagnostic does not
alter the score. No records were removed after reviewing the errors.

## Reproduce the table

From the repository root with Python 3.11+ installed, run

```sh
python -m pip install -r requirements.txt
python code/download_data.py
python code/benchmark.py
```

For a quick smoke test use `python code/download_data.py 100` and
`python code/benchmark.py --preview`. To run the 16 experiments covering
parameter tuning, peak timing, clustering and noise, run `python code/run_all.py`
with all recordings or add `--preview` for record 100. Downloads and outputs
stay in the ignored `data/` and `results/` folders.

The reference run used Python 3.14, NumPy 2.5.3 and WFDB 6.3.0. The script
prints pooled metrics and writes per-record and pooled counts to
`results/benchmark.csv`. Preview mode uses **only** tuning record 100,
writes to `results/preview/` and cannot reproduce the tables above.

The original `code/run_all.py` scores the sample indices before refinement.
This comparison scores the times returned by the public API. The two can
differ slightly at the tolerance boundary. For the separate interpolation
experiment, the 360 Hz spline reference can favor spline interpolation.
Check the raw annotation errors in `D2_test.csv` alongside that reference.

The recordings are distributed separately under [PhysioNet’s terms](https://physionet.org/content/mitdb/1.0.0/).
