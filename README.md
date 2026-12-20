# ECG heartbeat analysis

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Find heartbeat peaks in a single ECG channel and export the time between
beats. You can run the detector on a CSV, call it from Python, or compare
three ways of locating a peak that falls between samples.

## Try it in a minute

From a clean checkout, use Python 3.10 or newer in a virtual environment.
The detector only needs NumPy. The demo runs offline after installation.

```sh
git clone https://github.com/giorgimskh/ecg-heartbeat-analysis.git
cd ecg-heartbeat-analysis
python -m pip install .
ecgbeats --demo
```

The demo generates ten evenly spaced pulses. You should see:

```json
{"beats": 10, "duration_s": 10.0, "median_rr_ms": 1000.0}
```

## Analyze a CSV

Use a header row and one sample per row, in time order. For example, if
your signal column is called `lead_II` and you recorded 360 samples per second:

```sh
ecgbeats --input recording.csv --column lead_II --fs 360 --output beats.csv
```

- The default column is `ecg`. Other columns, including timestamps, are ignored.
  Check that the samples are evenly spaced and there are no missing rows.
- Use `--invert` for downward peaks. The command accepts 60–2000 Hz.
  The experiments below cover 60–360 Hz.
- The JSON summary goes to standard output. The optional CSV contains
  `beat` (starting at 1), `time_s` (seconds from the first sample), and
  `rr_ms` (milliseconds since the previous peak). The first interval is blank.
  With fewer than two peaks, the median interval is `null`.
- The command reads the file locally and refuses to overwrite an existing file.
  Keep private recordings and exports outside the repository.

## Use it in Python

```python
import numpy as np
from ecgbeats import beat_times

signal = np.genfromtxt("recording.csv", delimiter=",", names=True)["lead_II"]
seconds = beat_times(signal, fs=360, method="spline")
intervals_ms = np.diff(seconds) * 1000
```

### Choosing a timing method

At 60 Hz, samples are about 16.7 ms apart. A peak can fall anywhere in that
gap. Pass the same method name to `--method` or `beat_times`.

| Method | How it estimates the peak time |
| --- | --- |
| `sample` | Uses the detected sample directly. |
| `parabola` | Fits a curve through the sample and its two neighbors. |
| `spline` (default) | Fits a natural cubic spline over 12 samples and searches for a local maximum. |

If interpolation fails, the detector keeps the sampled time. It enforces
a 250 ms gap between detected samples. Noise can produce extra peaks, and
closely spaced beats can be missed. This is a research tool for exploring
signals, not a diagnostic or monitoring device.

## Reproduce the experiments

The research scripts use 44 recordings from the
[MIT-BIH Arrhythmia Database](https://physionet.org/content/mitdb/1.0.0/).
They tune the detector on 22 recordings and evaluate it on the other 22.
They also compare timing across six sampling rates, add noise, and cluster
beats by waveform shape.

Start with a single recording:

```sh
python -m pip install -r requirements.txt
python code/download_data.py 100
python code/run_all.py --preview
```

For all 16 experiments, including the held-out evaluation:

```sh
python code/download_data.py
python code/run_all.py
```

Downloads are cached in `data/`. The scripts write tables and plots to
`results/preview/` or `results/`. Both directories stay local.

The experiments downsample by taking every nth sample without an anti-alias
filter. The timing reference uses a 360 Hz spline, which can favor spline
interpolation. Compare the raw annotation errors in `D2_test.csv` as well.

## Development

Install your checkout in editable mode and run the offline tests:

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

Bug reports are most useful with the command, Python version, sampling rate
and a small synthetic example. Please leave patient data out of issues.

## License

The code is available under the [MIT License](LICENSE). The MIT-BIH recordings
are distributed separately under [PhysioNet’s terms](https://physionet.org/content/mitdb/1.0.0/).
