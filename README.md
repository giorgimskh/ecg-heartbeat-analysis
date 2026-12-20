# ECG heartbeat analysis

At 60 Hz, an ECG records one sample every 16.7 milliseconds. What happens
when the peak of a heartbeat falls between two samples?

I tested three ways to estimate the peak time. The simplest picks the highest
sample. The second fits a parabola through that sample and its two neighbors.
The third fits a cubic spline and uses Newton’s method to find its peak.

[See how the curves fit a single heartbeat at 90 Hz](results/peak_90Hz.png).

## What changed at lower sampling rates?

I used 44 recordings from the [MIT-BIH Arrhythmia Database](https://physionet.org/content/mitdb/1.0.0/),
tuning the detector on 22 and testing it on the other 22.

The detector still found beats reliably at 60 Hz. Its F1 score dropped from
0.992 at 360 Hz to 0.989 at 60 Hz. Pinpointing the peak was harder.
At 60 Hz, picking the highest sample gave an average timing error of 4.79 ms.
A three-point parabola brought that down to 2.66 ms, close to the spline’s 2.41 ms.

Mean absolute timing error on the test recordings

| Sampling rate | Highest sample | Parabola | Cubic spline |
| --- | ---: | ---: | ---: |
| 360 Hz | 1.41 ms | 0.86 ms | 0.74 ms |
| 90 Hz | 3.56 ms | 1.87 ms | 1.62 ms |
| 60 Hz | 4.79 ms | 2.66 ms | 2.41 ms |

I used a spline fitted to the original 360 Hz signal as the timing reference.
That choice can favor the spline. The [full results](results/D2_test.csv)
also show how each method compares with the beat annotations across all six
sampling rates.

I also tested [how noise affects detection](results/D1_noise_90Hz.png) and
[how well waveform clustering separates normal and ventricular beats](results/C2_features.csv).

## Try it on one recording

Run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
python code/download_data.py 100
python code/run_all.py --preview
```

The downloader creates `data/` locally and skips files you already have.
The preview writes plots and tables to `results/preview/` and skips the
held-out evaluation.

## Run all 16 experiments

```sh
python code/download_data.py
python code/run_all.py
```

The full run writes to `results/`. The [run log](results/run_log.txt)
lists the recordings in each group, the settings used and the total runtime.
