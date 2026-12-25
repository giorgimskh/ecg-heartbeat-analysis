"use strict";
// Mirror ecgbeats.detection and ecgbeats.peaks. Tests exercise both runtimes.
function roundEven(x) {
  return x % 1 === 0.5 && Math.floor(x) % 2 === 0 ? Math.floor(x) : Math.round(x);
}

function synthetic(fs) {
  const pulse = (t, width) => Math.exp(-0.5 * (t / width) ** 2);
  const x = Float64Array.from({length: fs * 20}, (_, i) =>
    0.032 * Math.sin(1.6 * i / fs) + 0.005 * Math.sin(91 * i / fs));
  for (let at = 0.472, beat = 0; at < 20; at += 0.83 + 0.048 * Math.sin(++beat * 1.3)) {
    for (let i = Math.max(0, Math.floor((at - 0.32) * fs)); i < Math.min(x.length, (at + 0.48) * fs); i++) {
      const t = i / fs - at;
      x[i] += 0.11 * pulse(t + 0.18, 0.034) - 0.17 * pulse(t + 0.028, 0.01)
        + (1.04 + 0.073 * Math.sin(beat)) * pulse(t, 0.012)
        - 0.27 * pulse(t - 0.032, 0.014) + 0.27 * pulse(t - 0.245, 0.06);
    }
  }
  return x;
}

function percentile(values, fraction) {
  const sorted = Float64Array.from(values).sort(), pos = (sorted.length - 1) * fraction;
  const lo = Math.floor(pos), hi = Math.min(lo + 1, sorted.length - 1);
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo);
}

// Adapt to bursts and level changes. Pool two-second blocks of similar strength.
function localScale(g, fs) {
  const ratio = 1.5, n = Math.max(1, Math.floor(g.length / (2 * fs)));
  const cuts = Array.from({length: n + 1}, (_, i) => Math.floor(i * g.length / n));
  const peaks = cuts.slice(1).map((end, i) => g.subarray(cuts[i], end).reduce((a, b) => Math.max(a, b), 0));
  const highest = peaks.reduce((a, b) => Math.max(a, b), 0);
  const levels = new Float64Array(n), scale = new Float64Array(g.length), pools = new Map();
  for (let i = 0; i < n; i++) {
    const start = Math.max(0, Math.min(i - 2, n - 5));
    const local = percentile(peaks.slice(start, start + 5), 0.5);
    const step = local ? Math.floor(4 * Math.log2(local) + 0.5) : null;
    if (!pools.has(step)) {
      const level = local ? 2 ** (step / 4) : 0;
      const pool = [];
      peaks.forEach((peak, j) => {
        if (level / ratio > peak || peak > level * ratio) return;
        for (let k = cuts[j]; k < cuts[j + 1]; k++) pool.push(g[k]);
      });
      pools.set(step, (pool.length ? percentile(pool, 0.99) : 0) || level || highest || 1);
    }
    levels[i] = pools.get(step);
  }
  // A pause must not turn its background noise into beats.
  const floor = 0.2 * percentile(levels, 0.5);
  levels.forEach((level, i) => scale.fill(Math.max(level, floor), cuts[i], cuts[i + 1]));
  return scale;
}

function detect(x, fs) {
  const sigma = 0.007 * fs, radius = Math.ceil(3 * sigma);
  const kernel = Float64Array.from({length: radius * 2 + 1}, (_, i) =>
    Math.exp(-0.5 * ((i - radius) / sigma) ** 2));
  const total = kernel.reduce((a, b) => a + b, 0);
  const smooth = new Float64Array(x.length), g = new Float64Array(x.length);
  for (let i = 0; i < x.length; i++) {
    for (let j = 0; j < kernel.length; j++) {
      smooth[i] += x[Math.min(x.length - 1, Math.max(0, i + j - radius))] * (kernel[j] / total);
    }
  }
  for (let i = 1; i < x.length - 1; i++) g[i] = Math.abs(smooth[i + 1] - smooth[i - 1]);
  const scale = localScale(g, fs);
  const edges = [], candidates = [];
  for (let i = 1; i < x.length - 1; i++) {
    if (g[i] > g[i - 1] && g[i] >= g[i + 1] && g[i] / scale[i] >= 0.2) edges.push(i);
  }
  const reach = roundEven(0.06 * fs), pad = roundEven(0.025 * fs);
  for (let i = 0; i < edges.length; i++) {
    const first = edges[i];
    let best = first;
    while (edges[i + 1] - edges[i] <= roundEven(0.04 * fs)) {
      i++;
      if (g[edges[i]] / scale[edges[i]] > g[best] / scale[best]) best = edges[i];
    }
    if (g[best] / scale[best] < 0.55) continue;
    const last = Math.min(x.length - 1, best + reach, edges[i] + pad);
    let peak = Math.max(0, best - reach, first - pad);
    for (let k = peak + 1; k <= last; k++) if (x[k] > x[peak]) peak = k;
    candidates.push([g[best] / scale[best], peak]);
  }
  const peaks = [], blocked = new Uint8Array(x.length), gap = Math.ceil(fs / 4);
  for (const [, peak] of candidates.sort(([a, i], [b, j]) => b - a || j - i)) {
    if (!blocked[peak]) {
      peaks.push(peak);
      blocked.fill(1, Math.max(0, peak - gap + 1), peak + gap);
    }
  }
  return peaks.sort((a, b) => a - b);
}

// Natural cubic spline through the 12 samples surrounding a detected peak.
function naturalSpline(x, peak) {
  const y = x.slice(peak - 6, peak + 6);
  const d = new Float64Array(12).fill(4), k = new Float64Array(12);
  for (let i = 1; i <= 10; i++) {
    k[i] = 6 * (y[i + 1] - 2 * y[i] + y[i - 1]);
    if (i > 1) {
      d[i] -= 1 / d[i - 1];
      k[i] -= k[i - 1] / d[i - 1];
    }
  }
  for (let i = 10; i > 0; i--) k[i] = (k[i] - k[i + 1]) / d[i];
  return function evaluate(t) {
    const i = Math.floor(t), u = t - i;
    const b = y[i + 1] - y[i] - (2 * k[i] + k[i + 1]) / 6;
    const change = u * (k[i + 1] - k[i]);
    return [b + u * (k[i] + change / 2), k[i] + change, y[i] + u * (b + u * (k[i] / 2 + change / 6))];
  };
}

function refine(x, peak) {
  if (peak < 6 || peak + 6 > x.length) return peak;
  const derivatives = naturalSpline(x, peak);
  const left = derivatives(6)[0] >= 0 ? 6 : 5;
  for (const bisect of [false, true]) {
    let t = bisect ? left + 0.5 : 6;
    for (let step = 0; step < 50; step++) {
      const [slope, bend] = derivatives(t);
      if (Math.abs(slope) < 1e-8 && bend < 0) return peak + (t - 6);
      if (bisect) t += Math.sign(slope) * 0.25 / 2 ** step;
      else if (bend && t - slope / bend >= left && t - slope / bend <= left + 1) t -= slope / bend;
      else break;
    }
  }
  return peak;
}

function analyze(x, fs) {
  if (!(fs >= 60 && fs <= 2000) || x.length < 3 || !x.every(Number.isFinite)) {
    throw Error("Use at least three finite samples and a rate of 60–2000 Hz.");
  }
  return detect(x, fs).map(p => {
    const l = x[p - 1], c = x[p], r = x[p + 1], bend = 2 * c - l - r;
    const offset = bend > 0 && c >= l && c >= r ? (r - l) / (2 * bend) : 0;
    return {sample: p / fs, parabola: (p + offset) / fs, spline: refine(x, p) / fs};
  });
}

function toCSV(beats, method) {
  const rows = beats.map((beat, i) => {
    const rr = i ? ((beat[method] - beats[i - 1][method]) * 1000).toFixed(3) : "";
    return [i + 1, beat[method].toFixed(6), rr].join(",");
  });
  return ["beat,time_s,rr_ms", ...rows, ""].join("\r\n");
}

function fields(line) {
  const cells = [];
  let value = "", quoted = false;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (c === '"' && quoted && line[i + 1] === '"') { value += c; i++; }
    else if (c === '"') quoted = !quoted;
    else if (c === "," && !quoted) { cells.push(value.trim()); value = ""; }
    else value += c;
  }
  if (quoted) throw Error("Use one row per sample and check the CSV quotes.");
  return [...cells, value.trim()];
}

function readCSV(text, column) {
  const lines = text.trim().split(/\r\n?|\n/), headers = fields(lines[0]);
  const index = headers.indexOf(column);
  if (index < 0 || index !== headers.lastIndexOf(column)) throw Error("Choose a unique column from the CSV header.");
  if (lines.length > 250001) throw Error("Use the Python CLI for files over 250,000 samples.");
  const x = new Float64Array(lines.length - 1);
  for (let i = 1; i < lines.length; i++) {
    const value = fields(lines[i])[index];
    if (!value || !/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(value) || !Number.isFinite(+value)) {
      throw Error("Check the signal value on line " + (i + 1) + ".");
    }
    x[i - 1] = +value;
  }
  return x;
}

// Preserve the original beat order when taking successive differences.
function intervalStats(times) {
  const rr = times.slice(1).map((t, i) => 1000 * (t - times[i]));
  const n = rr.length;
  if (!n) return {rr, median: null, sdrr: null, rmssd: null};
  const sorted = rr.slice().sort((a, b) => a - b);
  const median = (sorted[Math.floor(n / 2)] + sorted[Math.floor((n - 1) / 2)]) / 2;
  const mean = rr.reduce((sum, x) => sum + x, 0) / n;
  const varianceSum = rr.reduce((sum, x) => sum + (x - mean) ** 2, 0);
  const diffSum = rr.slice(1).reduce((sum, x, i) => sum + (x - rr[i]) ** 2, 0);
  return {
    rr, median,
    sdrr: n > 1 ? Math.sqrt(varianceSum / (n - 1)) : null,
    rmssd: n > 1 ? Math.sqrt(diffSum / (n - 1)) : null
  };
}

function nearestIndex(sortedTimes, time) {
  let lo = 0, hi = sortedTimes.length - 1;
  while (lo < hi) {
    const mid = Math.floor((lo + hi) / 2);
    if (sortedTimes[mid] < time) lo = mid + 1;
    else hi = mid;
  }
  return lo && time - sortedTimes[lo - 1] < sortedTimes[lo] - time ? lo - 1 : lo;
}
