"""Command line interface for a single recording."""

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

from . import beat_times, heart_rate, interval_stats, unreliable_sections


def read_channel(path, column):
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source, strict=True)
        if not rows.fieldnames or rows.fieldnames.count(column) != 1:
            raise ValueError(f"expected exactly one column named {column!r}")
        values = []
        for row in rows:
            try:
                value = float(row[column])
                if not np.isfinite(value):
                    raise ValueError
            except (TypeError, ValueError):
                raise ValueError(f"invalid {column!r} at line {rows.line_num}") from None
            values.append(value)
        return values


def demo():
    """Ten evenly spaced synthetic pulses at 360 Hz."""
    t = np.arange(3600) / 360
    return np.exp(-0.5 * ((t % 1 - 0.5) / 0.016) ** 2)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Locate peaks in a single ECG channel.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="use synthetic pulses")
    source.add_argument("--input", type=Path, help="CSV with column names")
    parser.add_argument("--fs", type=float, help="samples per second (required for CSV)")
    parser.add_argument("--column", help="CSV signal column (default: ecg)")
    parser.add_argument("--method", choices=["sample", "parabola", "spline"], default="spline")
    parser.add_argument("--invert", action="store_true", help="look for downward peaks")
    parser.add_argument("--stats", action="store_true", help="include SDRR and RMSSD in milliseconds")
    parser.add_argument("--heart-rate", type=float, metavar="SECONDS",
                        help="include the average heart rate in each window of this length")
    parser.add_argument("--output", type=Path, help="write beat times to a new CSV")
    args = parser.parse_args(argv)
    if args.demo and (args.fs is not None or args.column or args.invert):
        parser.error("--fs, --column and --invert apply only to CSV input")
    if args.input and args.fs is None:
        parser.error("--input requires --fs")

    if args.heart_rate is not None and not 1 <= args.heart_rate < float("inf"):
        parser.error("--heart-rate must be at least 1 second")

    try:
        fs = 360 if args.demo else args.fs
        signal = demo() if args.demo else read_channel(args.input, args.column or "ecg")
        times = beat_times(signal, fs, method=args.method, invert=args.invert)
        intervals = np.diff(times)
        unreliable = unreliable_sections(signal, fs, times)
        if args.output:
            with args.output.open("x", newline="", encoding="utf-8") as target:
                writer = csv.writer(target)
                writer.writerow(["beat", "time_s", "rr_ms"])
                for i, time in enumerate(times):
                    rr = f"{intervals[i-1] * 1000:.3f}" if i else ""
                    writer.writerow([i + 1, f"{time:.6f}", rr])
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))

    summary = {"beats": len(times), "duration_s": round(len(signal) / fs, 6)}
    for key, value in interval_stats(times).items():
        if args.stats or key == "median_rr_ms":
            summary[key] = round(value, 3) if value is not None else None
    seconds = sum(end - start for start, end in unreliable) or 0.0
    summary["unreliable_s"] = round(seconds, 3)
    if args.heart_rate is not None:
        summary["heart_rate"] = [
            {"start_s": start, "end_s": round(end, 3), "bpm": None if bpm is None else round(bpm, 1)}
            for start, end, bpm in heart_rate(times, len(signal) / fs, args.heart_rate, unreliable)]
    if seconds > len(signal) / fs / 2:
        print("warning: no reliable heartbeat found, the beats may be noise", file=sys.stderr)
    elif unreliable:
        places = ", ".join(f"{start:.1f}-{end:.1f} s" for start, end in unreliable)
        print(f"warning: beats may be noise at {places}", file=sys.stderr)
    print(json.dumps(summary))
