# ECGbeats

[![MIT license](https://img.shields.io/badge/license-MIT-08766b.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-34546b.svg)](pyproject.toml)

Find heartbeat peaks in a single ECG channel, estimate when each peak occurred
between samples, and export the intervals between beats. Use the browser demo,
a NumPy-based Python package, or the command line.

[![Synthetic ECG with one of the detected peaks highlighted](docs/explorer.svg)](https://github.com/giorgimskh/ecg-heartbeat-analysis/raw/refs/heads/main/dashboard.html)

**[Download the offline explorer](https://github.com/giorgimskh/ecg-heartbeat-analysis/raw/refs/heads/main/dashboard.html)** ·
[Python quickstart](#python-quickstart) · [Benchmark protocol](docs/benchmark.md)

Save [dashboard.html](dashboard.html) and open it in a browser. No server
or installation is required. Start with the synthetic signal, change the
sample rate to 60 Hz, then click a peak. Switch between the highest sample,
a parabola and a cubic spline to see how the estimated time moves.

**Open CSV** reads a local file in the browser. **Export beats** saves the
selected method's times and RR intervals for the entire recording. For files
over 10 MB or 250,000 samples, use the Python CLI.

## How well does it detect beats?

On 22 held-out MIT-BIH recordings, ECGbeats matched 48,283 of 48,443
selected beat annotations at 360 Hz. We used the same channel, annotations
and ±100 ms matching window for all three detectors.

| Detector | Precision at 360 Hz | Recall at 360 Hz | F1 at 360 Hz | F1 at 60 Hz |
| --- | ---: | ---: | ---: | ---: |
| ECGbeats | 98.75% | 99.67% | 99.21% | 98.91% |
| WFDB XQRS | 98.45% | 99.20% | 98.82% | 90.27% |
| WFDB GQRS | 98.54% | 99.82% | 99.18% | 99.06% |

The two highest F1 scores at 360 Hz differ by just 0.03 percentage points.
GQRS had higher recall and led at 60 Hz. These scores measure detection
within a window. They do not establish which interpolation method is most
accurate. See the [benchmark notes](docs/benchmark.md) for the stricter
±50 ms comparison, limitations and an investigation of record 207.

## Python quickstart

Use Python 3.10 or newer in a virtual environment.

```sh
git clone https://github.com/giorgimskh/ecg-heartbeat-analysis.git
cd ecg-heartbeat-analysis
python -m pip install .
ecgbeats --demo
```

The CLI smoke test uses ten synthetic pulses one second apart.

```json
{"beats": 10, "duration_s": 10.0, "median_rr_ms": 1000.0}
```

### Analyze a CSV

Use a header and one uniformly spaced sample per row. For a column named
`lead_II` recorded at 360 samples per second, run

```sh
ecgbeats --input recording.csv --column lead_II --fs 360 --output beats.csv
```

The default column is `ecg`. Other columns, including timestamps, are ignored.
Choose the actual sample rate (60–2000 Hz) and check for missing rows first.
Use `--invert` for downward peaks. The research experiments cover 60–360 Hz.

The CLI prints a JSON summary. The optional CSV contains `beat` (starting
at 1), `time_s` (seconds from the first sample) and `rr_ms` (milliseconds
since the previous peak). The first interval is blank. With fewer than two
peaks the median interval is `null`. The CLI refuses to overwrite files.

### Call the API

```python
import numpy as np
from ecgbeats import beat_times

signal = np.genfromtxt("recording.csv", delimiter=",", names=True)["lead_II"]
seconds = beat_times(signal, fs=360, method="spline")
intervals_ms = np.diff(seconds) * 1000
```

The detector smooths the signal, groups nearby steep edges, then selects
local peaks at least 250 ms apart. Choose the same timing method with
`--method` in the CLI or `method` in Python.

| Method | Peak time estimate |
| --- | --- |
| `sample` | The highest sample in the candidate region. |
| `parabola` | The vertex of a parabola fitted to three neighboring samples. |
| `spline` (default) | A local maximum of a natural cubic spline fitted to 12 samples. |

If refinement fails, the detector keeps the sampled time. Noise can produce
extra peaks and closely spaced beats can be missed. This project is for
research and education. Do not use it for diagnosis or monitoring.

## Reproduce the experiments

Use Python 3.11+ for the research dependencies. These commands download the
[MIT-BIH recordings](https://physionet.org/content/mitdb/1.0.0/) and run the
three-detector comparison.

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

## Development

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

Install Node.js 22 to include the offline checks comparing the browser
implementation with Python. [CI](.github/workflows/tests.yml) also runs
a Chromium smoke test with Playwright. When reporting a bug, include your
sample rate, command and a small synthetic example. Keep private recordings
and exports out of the repository and issues.

## License

The code is available under the [MIT License](LICENSE). The recordings
are distributed separately under [PhysioNet’s terms](https://physionet.org/content/mitdb/1.0.0/).
