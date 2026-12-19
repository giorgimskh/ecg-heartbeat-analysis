# ECG heartbeat analysis

How does lowering the sample rate from 360 Hz to 60 Hz affect heartbeat detection,
timing and clustering? This numerical programming project uses channel zero of
the [MIT-BIH Arrhythmia Database](https://physionet.org/content/mitdb/1.0.0/).

## Run from the repository root

With Python 3.11 or later and a suitable environment, run the following commands.
Skip installation and download if the dependencies and record 100 are already present.

```sh
python -m pip install -r requirements.txt
python code/download_data.py 100
python code/experiments.py --preview
```

The preview runs A1–C5, including numerical verification, and writes PNGs,
CSVs and a run log to `results/preview/`. Start with `detected_100.png`,
`peak_90Hz.png` and `B1_timing_ms.csv`. Record 100 has just one ventricular
beat, so its clustering percentages cannot establish general performance.

For all 22 tuning records, run `python code/download_data.py` and then
`python code/experiments.py`. The downloader caches the 44 eligible records.
The runner reserves the other 22 for later held-out evaluation.

## Code budget

The 300-line limit includes all Python source, tests, comments and blank lines.
Check with `wc -l code/*.py tests/*.py`. The compact version combines the
algorithms into five implementation files and runs the verification file
during the experiments. The old timing and clustering flags are unnecessary.

See the [course notes](README_mskhrikadze_giorgi.md) for the mathematical
methods and [AI usage log](supplementary/AI_USAGE_LOG.md) for development notes.
