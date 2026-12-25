"""Score three detectors against the same MIT-BIH annotations.

Run from a checkout with the research dependencies and cached records.
"""
import argparse
import csv
from collections import defaultdict

import numpy as np

from download_data import records, root
from ecgbeats import beat_times, heart_rate
from ecgbeats.detection import match

BEATS = frozenset("NLRejVEAaJS")
TEST_RECORDS = records[1::2]
RATES = (360, 60)
WINDOWS_MS = (100, 50)


def score(reference, predictions, window_ms, excluded=()):
    """One-to-one matching in seconds. Never remove detections near excluded labels."""
    reference = np.asarray(reference, dtype=float)
    predictions = np.asarray(predictions, dtype=float)
    excluded = np.asarray(excluded, dtype=float)
    for values in (reference, predictions, excluded):
        if values.ndim != 1 or not np.isfinite(values).all() or (np.diff(values) < 0).any():
            raise ValueError("expected sorted, finite event times")
    tolerance = window_ms / 1000
    unmatched = np.ones(len(predictions), dtype=bool)
    for _, j in match(reference, predictions, 1, tolerance):
        unmatched[j] = False
    extra = predictions[unmatched]
    tp = len(predictions) - len(extra)
    start = np.searchsorted(excluded, extra - tolerance - 1e-12)
    stop = np.searchsorted(excluded, extra + tolerance + 1e-12, side="right")
    return tp, len(extra), len(reference) - tp, int((stop > start).sum())


def metrics(counts):
    tp, fp, fn, _ = counts
    return (tp / max(1, tp + fp), tp / max(1, tp + fn),
            2 * tp / max(1, 2 * tp + fp + fn))


def rate_errors(reference, predictions, duration):
    """Absolute heart rate errors in bpm over ten-second windows."""
    pairs = zip(heart_rate(reference, duration), heart_rate(np.unique(predictions), duration))
    return [abs(a - b) for (*_, a), (*_, b) in pairs if a is not None and b is not None]


def evaluate(names, errors):
    import wfdb
    from wfdb.processing import gqrs_detect, xqrs_detect

    for name in names:
        path = str(root / "data" / name)
        signal = wfdb.read_record(path, channels=[0], layout="uniform").signals.values[:, 0]
        annotations = wfdb.read_annotations(path, annotator="atr")
        symbols = np.asarray(annotations.symbol)
        seconds = annotations.sample / 360
        reference = seconds[np.isin(symbols, list(BEATS))]
        excluded = seconds[symbols == "!"]
        for fs in RATES:
            # Preserve the original experiment's decimation for every detector.
            x = signal[::360 // fs]
            predictions = {
                "ecgbeats": beat_times(x, fs),
                "XQRS": xqrs_detect(x, fs, verbose=False) / fs,
                "GQRS": gqrs_detect(x, fs) / fs,
            }
            for detector, times in predictions.items():
                errors[fs, detector] += rate_errors(reference, times, len(signal) / 360)
            for window in WINDOWS_MS:
                for detector, times in predictions.items():
                    counts = score(reference, times, window, excluded)
                    yield name, fs, window, detector, counts


def report(rows, target):
    totals = defaultdict(lambda: np.zeros(4, dtype=int))
    writer = csv.writer(target)
    writer.writerow(["record", "hz", "tolerance_ms", "detector", "tp", "fp", "fn",
                     "fp_near_bang", "precision", "recall", "f1"])
    for name, fs, window, detector, counts in rows:
        totals[fs, window, detector] += counts
        writer.writerow([name, fs, window, detector, *counts, *metrics(counts)])
    print(" Hz  ±ms  detector     precision   recall       F1")
    for key, counts in totals.items():
        fs, window, detector = key
        precision, recall, f1 = metrics(counts)
        writer.writerow(["pooled", *key, *counts, precision, recall, f1])
        print(f"{fs:3}  {window:3}  {detector:<11} {precision:9.3%} {recall:8.3%} {f1:8.3%}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="smoke test on record 100 only")
    args = parser.parse_args()
    names = records[:1] if args.preview else TEST_RECORDS
    missing = [name for name in names if any(
        not (root / "data" / f"{name}.{ext}").is_file() for ext in ("hea", "dat", "atr")
    )]
    if missing:
        parser.error("missing data. Run python code/download_data.py " + " ".join(missing))
    target = root / "results" / ("preview" if args.preview else "") / "benchmark.csv"
    errors = defaultdict(list)
    rows = list(evaluate(names, errors))
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as f:
        report(rows, f)
    print("Heart rate over 10 s windows")
    for (fs, detector), values in errors.items():
        print(f"{fs:3}  {detector:<11} mean error {np.mean(values):5.2f} bpm, "
              f"within 5 bpm {np.mean(np.array(values) <= 5):6.1%} of {len(values)}")
    print(f"{len(names)} recording(s) · {target.relative_to(root)}")


if __name__ == "__main__":
    main()
