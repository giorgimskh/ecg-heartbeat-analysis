"""Run tuning (A–C), then robustness and held-out evaluation with fixed settings."""
import time
start = time.perf_counter()
import experiments as e

# D1 uses the same Gaussian draws at each strength and clean 360 Hz references.
noise_rows = []
for sigma in [0, .02, .05, .10, .20]:
    group, scores = e.prepare(e.data, 90, e.params, sigma)
    noise_rows.append((sigma, *scores, *e.timing(90, e.m, group)[:3]))
e.save('D1_noise_90Hz', 'sigma_mV' + e.metrics + ' ' + e.methods, noise_rows, 'f1|' + e.methods)

if e.out.name != 'preview':
    held, final = [e.load(name) for name in e.records[1::2]], []
    for fs in e.rates:
        group, scores = e.prepare(held, fs, e.params)
        beats = e.timing(fs, e.m, group)
        clusters = e.cluster(fs, e.k, e.rr, e.norm, group=group)
        final.append((fs, *scores, *beats, *clusters))
    columns = 'Hz' + e.metrics + ' ' + e.timing_names + ' rr_sample rr_parabola rr_spline ' + e.bpm
    columns += ' J tp fn fp tn agreement V_sensitivity false_alarm'
    e.save('D2_test', columns, final, 'f1 V_sensitivity false_alarm|' + e.methods)
    e.log += "Test " + ', '.join(e.records[1::2]) + "\n"

elapsed = time.perf_counter() - start
summary = f"Total runtime {elapsed:.2f} s. Under 600 s: {elapsed < 600}"
(e.out/'run_log.txt').write_text(e.log + "D1 seed 42, 90 Hz\n" + summary + "\n")
print(summary)
