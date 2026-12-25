# ECGbeats

[![MIT license](https://img.shields.io/badge/license-MIT-08766b.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-34546b.svg)](pyproject.toml)

**Find heartbeats in an ECG recording and measure heart rate over time.**

An ECG records the heart's electrical activity. Each heartbeat makes one tall
spike. ECGbeats finds those spikes, times them and turns them into heart rate.
It is built to work at low sampling rates too, like those a wearable might use
to save data.

**[Launch live demo](https://giorgimskh.github.io/ecg-heartbeat-analysis/)** · [Offline version](#offline-explorer) · [Python](#python)

[![Open the live ECGbeats explorer showing a waveform and heart rate](docs/explorer.svg)](https://giorgimskh.github.io/ecg-heartbeat-analysis/)

## Features

- **Beat detection** from 60 to 2000 samples per second
- **Heart rate** averaged over the time window you choose
- **Precise timing** that estimates the top of a beat between two samples
- **Noise warnings** for parts that don't look like a reliable heartbeat
- **CSV import and export** in the browser or from the command line
- **Private**: in the browser, your recording never leaves your device

## Offline explorer

[Download ECGbeats.zip](https://raw.githubusercontent.com/giorgimskh/ecg-heartbeat-analysis/main/ECGbeats.zip),
extract it and open `dashboard.html` in your browser. Nothing to install.

## Python

```sh
git clone https://github.com/giorgimskh/ecg-heartbeat-analysis.git
cd ecg-heartbeat-analysis
python -m pip install .
ecgbeats --demo
```

Analyze your own CSV, with a header and one evenly spaced sample per row.
Files with semicolons and decimal commas work too:

```sh
ecgbeats --input recording.csv --column lead_II --fs 360 --heart-rate 10 --output beats.csv
```

`--fs` is the number of samples per second. Leave it out if the file states it,
as ECG exports from a watch often do. `--heart-rate 10` gives the average
for every 10 seconds. Run `ecgbeats --help` for all options.

Or use it in your code:

```python
import numpy as np
from ecgbeats import beat_times, heart_rate

signal = np.genfromtxt("recording.csv", delimiter=",", names=True)["lead_II"]
beats = beat_times(signal, fs=360)
print(heart_rate(beats, duration=len(signal) / 360, window=10))
```

## Good to know

Noise can cause missed or extra beats, and noise warnings don't catch every
case. ECGbeats is for research and education, not for diagnosis or monitoring.

More: [usage details](docs/usage.md) · [accuracy and study results](docs/benchmark.md) · [development](docs/development.md) · [MIT License](LICENSE)
