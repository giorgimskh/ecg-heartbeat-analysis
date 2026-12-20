"""Tune on alternating records, then evaluate fixed settings on the held-out split."""
import argparse
import time
from functools import partial

from download_data import records, root


def run(preview=False):
    import experiments as exp

    start = time.perf_counter()
    tuning = records[:1] if preview else records[::2]
    out = root / "results" / ("preview" if preview else "")
    out.mkdir(exist_ok=True, parents=True)
    save = partial(exp.save, out)

    data = [exp.load(name) for name in tuning]
    params, runs = exp.tune_detector(data, save)
    m = exp.tune_timing(runs, save)
    k, rr, norm = exp.tune_clusters(runs, save)
    exp.diagnostics(data, runs, m, save)
    log = [
        "Tuning " + ", ".join(tuning),
        f"Detector {params}, m={m}, k={k}, RR={rr}, normalize={norm}",
    ]

    # Use identical Gaussian draws and clean 360 Hz references for each strength.
    noise_rows = []
    for sigma in [0, 0.02, 0.05, 0.10, 0.20]:
        group, scores = exp.prepare(data, 90, params, sigma)
        noise_rows.append((sigma, *scores, *exp.timing(90, m, group)[:3]))
    save("D1_noise_90Hz", "sigma_mV" + exp.metrics + " " + exp.methods,
         noise_rows, "f1|" + exp.methods)

    if not preview:
        held = [exp.load(name) for name in records[1::2]]
        final = []
        for fs in exp.rates:
            group, scores = exp.prepare(held, fs, params)
            beats = exp.timing(fs, m, group)
            clusters = exp.cluster(fs, group, k, rr, norm)
            final.append((fs, *scores, *beats, *clusters))
        columns = "Hz" + exp.metrics + " " + exp.timing_names + " rr_sample rr_parabola rr_spline " + exp.bpm
        columns += " J tp fn fp tn agreement V_sensitivity false_alarm"
        save("D2_test", columns, final, "f1 V_sensitivity false_alarm|" + exp.methods)
        log.append("Test " + ", ".join(records[1::2]))

    log.extend(["D1 seed 42, 90 Hz", f"Total runtime {time.perf_counter() - start:.2f} s"])
    (out / "run_log.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
    print("\n".join(log))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="run only on record 100")
    run(parser.parse_args().preview)
