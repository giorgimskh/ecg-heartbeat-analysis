# Comparing heartbeat detectors

[Back to ECGbeats](../README.md) · [Scoring code](../code/benchmark.py) · [Offline tests](../tests/test_benchmark.py)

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

ECGbeats uses parameters tuned on the other 22 recordings. The WFDB
implementations use their defaults. Treat the comparison as evidence for
these configurations on this split. Differences of a few hundredths of a
percentage point are too small to support a general ranking.

## Does the matching window matter?

| Detector | 360 Hz, ±100 ms | 360 Hz, ±50 ms | 60 Hz, ±100 ms | 60 Hz, ±50 ms |
| --- | ---: | ---: | ---: | ---: |
| ECGbeats | 99.21% | 98.56% | 98.91% | 95.01% |
| WFDB XQRS | 98.82% | 98.02% | 90.27% | 19.29% |
| WFDB GQRS | 99.18% | 97.24% | 99.06% | 95.69% |

These are pooled F1 scores. XQRS is particularly sensitive to the scoring
window in the 60 Hz experiment. Review marker offsets before interpreting
the change as missed beats.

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

The reference run used Python 3.14, NumPy 2.5.3 and WFDB 6.3.0. The script
prints pooled metrics and writes per-record and pooled counts to
`results/benchmark.csv`. Preview mode uses **only** tuning record 100,
writes to `results/preview/` and cannot reproduce the tables above.

The original `code/run_all.py` scores the sample indices before refinement.
This comparison scores the times returned by the public API. The two can
differ slightly at the tolerance boundary. For the separate interpolation
experiment, the 360 Hz spline reference can favor spline interpolation.
Check the raw annotation errors in `D2_test.csv` alongside that reference.
