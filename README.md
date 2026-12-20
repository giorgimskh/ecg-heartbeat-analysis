# ECG heartbeat analysis

How much precision does an ECG recorder lose when it samples at 60 Hz
instead of 360 Hz? This Python project compares a sampled
maximum, a three-point parabola and a natural cubic spline refined with
Newton's method. It also evaluates beat detection and waveform clustering
using the [MIT-BIH Arrhythmia Database](https://physionet.org/content/mitdb/1.0.0/).

## Results on 22 held-out records

Beat detection F1 changed from **0.992 at 360 Hz** to **0.989 at 60 Hz**.
Timing was more sensitive to the sampling rate. At 60 Hz, spline interpolation
cut the mean absolute peak timing error roughly in half compared with picking
the highest sample.

| Sampling rate | Highest sample | Parabola | Cubic spline |
| --- | ---: | ---: | ---: |
| 360 Hz | 1.41 ms | 0.86 ms | 0.74 ms |
| 90 Hz | 3.56 ms | 1.87 ms | 1.62 ms |
| 60 Hz | 4.79 ms | 2.66 ms | 2.41 ms |

These errors use a spline fitted at 360 Hz as the reference, which can favor
the spline method. The [full results](results/D2_test.csv) also include errors
relative to the original beat annotations.

## Reproduce the results

From the repository root, install the dependencies, cache the 44 eligible
records and run the 16 experiments.

```sh
python -m pip install -r requirements.txt
python code/download_data.py
python code/run_all.py
```

The download needs internet access and skips cached files. The runner
uses local data. A full run writes to `results/`. For a quick check with
record 100 alone, run `python code/download_data.py 100` followed by
`python code/run_all.py --preview`. Preview outputs stay in
`results/preview/` and omit the held-out evaluation.

## Where to start

- [Held-out results](results/D2_test.csv) contain the six sampling rates and final scores.
- [Timing comparison](results/B1_timing_ms.png) shows mean and 95th-percentile timing errors on the tuning records.
- [90 Hz peak](results/peak_90Hz.png) illustrates both interpolants around one detection.
- [Noise experiment](results/D1_noise_90Hz.png) uses clean peak references throughout.
- [Run log](results/run_log.txt) records both record lists, parameters and total runtime.

Clustering
scores cover matched normal and ventricular beats with complete windows.
