# ECGbeats

[![MIT license](https://img.shields.io/badge/license-MIT-08766b.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-34546b.svg)](pyproject.toml)

**[Launch live demo](https://giorgimskh.github.io/ecg-heartbeat-analysis/)** · [Offline ZIP](#offline-explorer) · [Python quickstart](#python-quickstart) · [Benchmark protocol](docs/benchmark.md)

Explore how sampling rate changes the timing of a heartbeat. Play a synthetic
ECG or open your own CSV. The signal stays in your browser.

[![Open the live ECGbeats explorer showing a waveform and beat intervals](docs/explorer.svg)](https://giorgimskh.github.io/ecg-heartbeat-analysis/)

### Try it in 30 seconds

1. Press **Play** and select a dot in **Beat intervals** to jump to the corresponding peak.
2. Switch the sample rate from 90 Hz to 60 Hz. Compare the highest sample, parabola and cubic spline in the close-up.
3. Choose **Export beats** to download peak times and intervals, or **Save demo CSV** to get the input signal.

## Offline explorer

[Download ECGbeats.zip](https://raw.githubusercontent.com/giorgimskh/ecg-heartbeat-analysis/main/ECGbeats.zip),
extract it and open `dashboard.html` in a browser with JavaScript enabled.
No Python or server is required. For files over 10 MB or 250,000 samples,
use the Python CLI.

## How well does it detect beats?

On 22 held-out MIT-BIH recordings, ECGbeats matched 47,873 of 48,443
selected beat annotations at 360 Hz. We used the same channel, annotations
and ±100 ms matching window for all three detectors.

| Detector | Precision at 360 Hz | Recall at 360 Hz | F1 at 360 Hz | F1 at 60 Hz |
| --- | ---: | ---: | ---: | ---: |
| ECGbeats | 98.74% | 98.82% | 98.78% | 98.79% |
| WFDB XQRS | 98.45% | 99.20% | 98.82% | 90.27% |
| WFDB GQRS | 98.54% | 99.82% | 99.18% | 99.06% |

GQRS had the highest F1 at both rates. ECGbeats settings were chosen across
three more datasets, which costs some recall here and gives fewer false beats
and better noise tolerance [elsewhere](docs/benchmark.md#how-were-the-settings-chosen). These scores measure detection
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
{"beats": 10, "duration_s": 10.0, "median_rr_ms": 1000.0, "unreliable_s": 0.0}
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
from ecgbeats import beat_times, interval_stats, unreliable_sections

signal = np.genfromtxt("recording.csv", delimiter=",", names=True)["lead_II"]
seconds = beat_times(signal, fs=360, method="spline")
print(interval_stats(seconds))
print(unreliable_sections(signal, 360, seconds))  # [(start_s, end_s), ...]
```

### Check the signal quality

Noise alone can look like beats to the detector. The quality check scores each
section of about ten seconds by how alike its beats are and how far they stand
out from the signal between them. The CLI prints a warning and reports the
flagged time as `unreliable_s`. The explorer shows a message and shades those
parts. All detected beats are kept, so review or discard them yourself.

On held-out data it flagged 100% of baseline wander, 99% of muscle noise and
69% of electrode motion noise recorded without a heartbeat. It wrongly flagged
about 0.5% of sections where detection was accurate. No warning does not prove
that the beats are correct. Sections with fewer than three beats are not
judged. See [how it was tested](docs/benchmark.md#how-well-does-the-quality-check-work).

### Compare beat intervals

Use `ecgbeats --demo --stats` or add `--stats` to a CSV command. The API and
explorer use the same definitions, with times in seconds and statistics in
milliseconds.

| Field | Calculation | Minimum peaks |
| --- | --- | ---: |
| `median_rr_ms` | Median time between adjacent peaks | 2 |
| `sdrr_ms` | Sample standard deviation of the intervals | 3 |
| `rmssd_ms` | Root mean square of successive interval differences | 3 |

Unavailable values appear as `null` in JSON. The statistics include every
detected interval. Missed or extra peaks affect them. No normal-beat
classification or artifact correction is applied.

### How it works

The detector smooths the signal, scales edges to the local signal strength,
groups nearby steep edges, then selects local peaks at least 250 ms apart.
The local scale keeps a short noise burst or a change in amplitude from hiding
beats elsewhere in the recording. Choose the same timing method with
`--method` in the CLI or `method` in Python.

| Method | Peak time estimate |
| --- | --- |
| `sample` | The highest sample in the candidate region. |
| `parabola` | The vertex of a parabola fitted to three neighboring samples. |
| `spline` (default) | A local maximum of a natural cubic spline fitted to 12 samples. |

If refinement fails, the detector keeps the sampled time. Noise can produce
extra peaks, even in a recording without any heartbeat, and closely spaced
beats can be missed. This project is for research and education. Do not use it for diagnosis or monitoring.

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

The static app lives in `docs/`. Edit `index.html`, `explorer.css`, `engine.js`
or `explorer.js`, then run `python tools/package_explorer.py`. This builds
the standalone HTML and ZIP. Tests check both against the same source.
The folder can be served directly by GitHub Pages from `main` at `/docs`.

Install Node.js 22 to include the offline checks comparing the browser
implementation with Python. [CI](.github/workflows/tests.yml) also runs
a Chromium smoke test with Playwright. When reporting a bug, include your
sample rate, command and a small synthetic example. Keep private recordings
and exports out of the repository and issues.

## License

The code is available under the [MIT License](LICENSE). The recordings
are distributed separately under [PhysioNet’s terms](https://physionet.org/content/mitdb/1.0.0/).
