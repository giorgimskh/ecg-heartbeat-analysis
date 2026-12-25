# Using ECGbeats

[Back to ECGbeats](../README.md)

## Analyze a CSV

Use a header and one uniformly spaced sample per row. For a column named
`lead_II` recorded at 360 samples per second, run

```sh
ecgbeats --input recording.csv --column lead_II --fs 360 --output beats.csv
```

The default column is `ecg`. Other columns, including timestamps, are ignored.
Choose the actual sample rate (60–2000 Hz) and check for missing rows first.
Use `--invert` for downward peaks. The research experiments cover 60–360 Hz.

### Supported layouts

| Layout | Example |
| --- | --- |
| Commas with decimal points | `0,0.12` |
| Semicolons with decimal commas or points | `0;0,12` |
| Recording details above the signal | `Sample Rate,512 hertz`, then the values |

Recording details are skipped if they state a sample rate, or if a blank line
and a header row follow them. The stated rate is used unless you pass `--fs`.
The label can be in any language if the value ends in `Hz` or `hertz`. Values
without a header row become a column named `ecg`.

This follows the layout of Apple Watch ECG exports as other open-source readers
describe it. It was tested with made-up files, not with a real export.

Ambiguous files are refused. Examples are mixed decimal signs, or values such
as `0,12` without quotes or a header row in a comma-separated file.

### Output

The CLI prints a JSON summary. The optional CSV contains `beat` (starting
at 1), `time_s` (seconds from the first sample) and `rr_ms` (milliseconds
since the previous peak). The first interval is blank. With fewer than two
peaks the median interval is `null`. The CLI refuses to overwrite files.

## Call the API

```python
import numpy as np
from ecgbeats import beat_times, interval_stats, unreliable_sections

signal = np.genfromtxt("recording.csv", delimiter=",", names=True)["lead_II"]
seconds = beat_times(signal, fs=360, method="spline")
print(interval_stats(seconds))
print(unreliable_sections(signal, 360, seconds))  # [(start_s, end_s), ...]
```

## Measure heart rate over time

Add `--heart-rate` with a window length in seconds.

```sh
ecgbeats --input recording.csv --column lead_II --fs 360 --heart-rate 10
```

The summary then includes the average for each window, for example
`{"start_s": 0.0, "end_s": 10.0, "bpm": 74.2}`. In Python, use

```python
from ecgbeats import heart_rate

bad = unreliable_sections(signal, 360, seconds)
print(heart_rate(seconds, len(signal) / 360, window=10, unreliable=bad))
```

The rate is 60 divided by the mean time between beats in seconds. Each interval
counts in the window where it ends. Intervals that touch an unreliable section
are skipped, and `bpm` is `null` (`None` in Python) if fewer than two remain.
Missed or extra beats change the result.

## Check the signal quality

Noise alone can look like beats to the detector. The quality check scores each
section of about ten seconds by how alike its beats are and how far they stand
out from the signal between them. The CLI prints a warning and reports the
flagged time as `unreliable_s`. The explorer shows a message and shades those
parts. All detected beats are kept, so review or discard them yourself.

On held-out data it flagged 100% of baseline wander, 99% of muscle noise and
69% of electrode motion noise recorded without a heartbeat. It wrongly flagged
about 0.5% of sections where detection was accurate. No warning does not prove
that the beats are correct. Sections with fewer than three beats are not
judged. See [how it was tested](benchmark.md#how-well-does-the-quality-check-work).

## Compare beat intervals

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

## Detection details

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
beats can be missed.
