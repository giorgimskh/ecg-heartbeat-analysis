# ECG heartbeat analysis

How much precision does an ECG recorder lose when it samples at 60 Hz
instead of 360 Hz? This numerical programming project compares a sampled
maximum, a three-point parabola and a natural cubic spline refined with
Newton's method. It also evaluates beat detection and waveform clustering
using the [MIT-BIH Arrhythmia Database](https://physionet.org/content/mitdb/1.0.0/).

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

The 360 Hz spline is an estimated timing reference. Compare the raw annotation
columns before drawing conclusions about the two interpolants. Clustering
scores cover matched normal and ventricular beats with complete windows.

## Coursework materials

The [course README](README_mskhrikadze_giorgi.md) explains the numerical
methods, selection rules, environment, files and compilation commands.
The [report](report/p2_np_mskhrikadze_giorgi_report.tex) and
[Beamer deck](presentation/p2_np_mskhrikadze_giorgi_presentation.tex)
are editable outlines. Replace the prompts with your own work and check
the declaration and date before submission. See the
[AI usage log](supplementary/AI_USAGE_LOG.md).
