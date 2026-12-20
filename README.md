# ECG heartbeat analysis

At 60 Hz, an ECG records one sample every 16.7 milliseconds. What happens
when the peak of a heartbeat falls between two samples?

I tested three ways to estimate the peak time. The simplest picks the highest
sample. The second fits a parabola through that sample and its two neighbors.
The third fits a cubic spline and uses Newton’s method to find its peak.

I used 44 recordings from the [MIT-BIH Arrhythmia Database](https://physionet.org/content/mitdb/1.0.0/).
I tuned the detector on 22 recordings and tested it on the other 22 at six
sampling rates. I also looked at how noise affects detection and whether
clustering beats by shape can separate normal and ventricular beats.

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

The full run creates `results/` locally for plots, tables and the run log.
