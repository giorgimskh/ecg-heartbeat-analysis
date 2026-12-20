"""Reusable detector, peak-timing and clustering experiments on cached recordings."""
import runpy

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import wfdb

from clusters import features, kmeans
from download_data import root
from ecgbeats.detection import detect, match
from ecgbeats.peaks import refine, spline, stationary

rates = [360, 180, 120, 90, 72, 60]
metrics = ' sensitivity precision f1'
methods = 'sample parabola spline'
p95 = 'p95_sample p95_parabola p95_spline'
timing_names = methods + ' ' + p95 + ' raw_sample raw_parabola raw_spline'
bpm = 'bpm_sample bpm_parabola bpm_spline'


def reference(x, t):
    left = max(0, round(t*360) - 18)
    return refine(x, left + x[left:round(t*360) + 19].argmax(), 8)/360


def load(name):
    path = str(root/'data'/name)
    x = wfdb.read_record(path, channels=[0], layout='uniform').signals.values[:, 0]
    a = wfdb.read_annotations(path, annotator='atr')
    classes = dict(zip('NLRejVEAaJS', 'NNNNNVVSSSS'))
    keep = [i for i, s in enumerate(a.symbol) if s in classes]
    times, labels = a.sample[keep]/360, np.array([classes[a.symbol[i]] for i in keep])
    return x, times, labels, np.array([reference(x, t) for t in times])


def save(out, name, columns, rows, plot):
    table = pd.DataFrame(rows, columns=columns.split())
    table.to_csv(out/f'{name}.csv', index=False)
    if plot == 'heatmap':
        plt.colorbar(plt.imshow(table.f1.values.reshape(4, 4), origin='lower'), label='F1')
        plt.gca().set(xticks=range(4), xticklabels=table.high.unique(), xlabel='High', yticks=range(4), yticklabels=table.low.unique(), ylabel='Low')
    elif plot:
        panels = plot.split('|')
        fig, axes = plt.subplots(1, len(panels), figsize=(5.6*len(panels), 4), layout='constrained')
        for ax, panel in zip(np.atleast_1d(axes), panels):
            table.plot(x=table.columns[0], y=panel.split(), marker='o', ax=ax, grid=True, secondary_y=['J'] if 'J' in panel else [])
            if panel.startswith('sample'):
                ax.set_ylabel('Mean absolute error (ms)')
            if 'Hz' in table:
                ax.set(xscale='log', xticks=rates, xticklabels=rates, xlabel='Sampling rate (Hz, log scale)')
                ax.minorticks_off()
    plt.gcf().suptitle(name.replace('_', ' '))
    plt.savefig(out/f'{name}.png', bbox_inches='tight')
    plt.close()
    return table


def prepare(records_data, fs, settings, noise=0):
    matched, rng = [], np.random.default_rng(42)
    for x, times, labels, ref in records_data:
        y = x[::360//fs]
        if noise:
            y = y + noise*rng.standard_normal(len(y))
        peaks = detect(y, fs, *settings)
        i, j = np.array(list(match(times, peaks, fs)), int).reshape(-1, 2).T
        classes = np.full(len(peaks), '')
        classes[j] = labels[i]
        matched.append((y, peaks, classes, i, j, ref[i], times[i]))
    tp, found = np.sum([(len(row[3]), len(row[1])) for row in matched], axis=0)
    expected = sum(len(times) for _, times, _, _ in records_data)
    return matched, (tp/expected, tp/max(1, found), 2*tp/(expected + found))


def tune_detector(data, save):
    def detection(*settings):
        return prepare(data, 360, settings)[1]

    a = save('A1_width', 'ms' + metrics, [(w, *detection(w)) for w in [4, 8, 12, 16]], 'f1')
    width = a.ms[a.f1.idxmax()]
    lows, highs = [.1, .2, .25, .3], [.4, .5, .6, .7]
    grid = [(l, h, *detection(width, l, h)) for l in lows for h in highs]
    a = save('A2_thresholds', 'low high' + metrics, grid, 'heatmap')
    low, high = a.loc[a.f1.idxmax(), ['low', 'high']]
    gaps = [(g, *detection(width, low, high, g)) for g in [150, 200, 250, 300]]
    a = save('A3_gap', 'ms' + metrics, gaps, 'f1')
    params = (int(width), low, high, int(a.ms[a.f1.idxmax()]))
    runs = {fs: prepare(data, fs, params) for fs in rates}
    save('A4_sampling', 'Hz' + metrics, [(fs, *scores) for fs, (_, scores) in runs.items()], 'f1')
    return params, runs


def timing(fs, m, group):
    errors, raw, intervals = [], [], []
    for x, p, _, i, j, ref, t in group:
        b = p[j]
        l, c, r = x[np.maximum(0, b - 1)], x[b], x[np.minimum(len(x) - 1, b + 1)]
        bend = (c - l) + (c - r)
        shift = np.divide(r - l, 2*bend, out=np.zeros_like(c), where=(bend > 1e-12) & (c >= l) & (c >= r))
        refined = np.array([refine(x, q, m) for q in b])
        predicted = np.column_stack((b, b + shift, np.where(np.isnan(refined), b, refined)))/fs
        errors.extend(abs(predicted - ref[:, None])*1000)
        raw.extend(abs(predicted[np.isfinite(ref)] - t[np.isfinite(ref), None])*1000)
        consecutive = (np.diff(i) == 1) & (np.diff(j) == 1)
        rr = np.diff(predicted, axis=0)[consecutive]
        actual = np.diff(ref)[consecutive, None]
        actual[actual <= 0] = np.nan
        intervals.extend(np.column_stack((1000*abs(rr - actual), abs(60/rr - 60/actual))))
    return np.r_[np.nanmean(errors, axis=0), np.nanpercentile(errors, 95, axis=0), np.mean(raw, axis=0), np.nanmean(intervals, axis=0)]


def tune_timing(runs, save):
    sizes = [(m, timing(90, m, runs[90][0])[2]) for m in [4, 6, 8, 12]]
    save('B2_window', 'm mean_ms', sizes, 'mean_ms')
    m = min(sizes, key=lambda pair:pair[1])[0]
    rows = [(fs, *timing(fs, m, runs[fs][0])) for fs in rates]
    save('B1_timing_ms', 'Hz ' + timing_names, [r[:10] for r in rows], methods + '|' + p95)
    save('B5_RR_ms', 'Hz ' + methods + ' ' + bpm, [(r[0], *r[10:]) for r in rows], methods + '|' + bpm)
    return m


def cluster(fs, group, k, rr=False, norm=False, pool=False):
    sets = [features(x, fs, p, c, rr, norm) for x, p, c, *_ in group]
    if pool:
        sets = [tuple(np.concatenate(parts) for parts in zip(*sets))]
    cost = tp = fn = fp = tn = 0
    for x, c in sets:
        score, flag = kmeans(x, k)
        cost += score
        tp, fn = tp + sum(c[flag] == 'V'), fn + sum(c[~flag] == 'V')
        fp, tn = fp + sum(c[flag] == 'N'), tn + sum(c[~flag] == 'N')
    return cost, tp, fn, fp, tn, (tp + tn)/(tp + tn + fp + fn), tp/(tp + fn), fp/(fp + tn)


def tune_clusters(runs, save):
    def compare(name, axis, rows, plot='agreement sensitivity false_alarm'):
        table = save(name, axis + ' J tp fn fp tn agreement sensitivity false_alarm', rows, plot)
        return table[axis][(table.sensitivity - table.false_alarm).idxmax()]

    base = runs[360][0]
    k = compare('C1_elbow', 'k', [(k, *cluster(360, base, k)) for k in range(2, 7)], 'J agreement')
    rr = compare('C2_features', 'RR', [(i, *cluster(360, base, k, i)) for i in [0, 1]])
    norm = compare('C3_amplitude', 'normalize', [(i, *cluster(360, base, k, rr, i)) for i in [0, 1]])
    compare('C4_pooling', 'pooled', [(i, *cluster(360, base, k, rr, norm, i)) for i in [0, 1]])
    compare('C5_sampling', 'Hz', [(fs, *cluster(fs, runs[fs][0], k, rr, norm)) for fs in rates])
    return k, rr, norm


def diagnostics(data, runs, m, save):
    check = runpy.run_path(str(root/'tests'/'verify.py'))
    save('B4_solver_seconds', 'n max_error Thomas dense', check['rows'], 'Thomas dense')
    x, p, *_ = runs[360][0][0]
    marks = pd.DataFrame({'ECG':x[:3600]}, index=np.arange(3600)/360)
    for label, ids in [('detected', p), ('reference', np.rint(data[0][1]*360).astype(int))]:
        marks[label] = marks.ECG.where(np.isin(np.arange(3600), ids))
    marks.plot(style=['-', 'go', 'r+'], figsize=(11, 3), xlabel='Time (s)', ylabel='Voltage (mV)')
    save('detected_100', 'seconds ECG detected reference', marks.reset_index().values, None)
    x, peaks, *_ = runs[90][0][0]
    peak, mid = peaks[1], m//2
    s = spline(x[peak - mid:peak + mid])
    shift, newton = stationary(s, mid)
    _, bisect = stationary(s, mid, True)
    trace = pd.DataFrame({'Newton':pd.Series(newton), 'bisection':pd.Series(bisect)})
    for method, label in enumerate(['Newton', 'bisection']):
        attempts = [stationary(spline(y[q - mid:q + mid]), mid, method) for y, p, _, i, j, *_ in runs[90][0]
                for q in p[j] if mid <= q <= len(y) - mid]
        trace[label + '_failures'] = sum(np.isnan(u) for u, h in attempts)
        trace[label + '_mean_steps'] = np.mean([len(h) - 1 for u, h in attempts])
    save('B3_slope_residual', 'step ' + ' '.join(trace.columns), trace.reset_index().values, 'Newton bisection')
    offsets, (l, c, r) = np.linspace(-1, 1, 101), x[peak - 1:peak + 2]
    curve = c + (r - l)*offsets/2 + (l + r - 2*c)*offsets**2/2
    zoom = [(u, y, s(mid + u)) for u, y in zip(offsets, curve)]
    plt.plot([-1, 0, 1], [l, c, r], 'ko', shift, s(mid + shift), 'r*', zorder=3)
    plt.plot(offsets, curve, '--', offsets, [row[2] for row in zoom])
    plt.gca().set(xlabel='Offset (samples)', ylabel='Voltage (mV)')
    plt.legend(['samples', 'Newton', 'parabola', 'spline'])
    save('peak_90Hz', 'offset parabola spline', zoom, None)
