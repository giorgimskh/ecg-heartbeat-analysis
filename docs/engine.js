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

// Signed edge strength after Gaussian smoothing.
function slope(x, fs) {
  const sigma = 0.007 * fs, radius = Math.ceil(3 * sigma);
  const kernel = Float64Array.from({length: radius * 2 + 1}, (_, i) =>
    Math.exp(-0.5 * ((i - radius) / sigma) ** 2));
  const total = kernel.reduce((a, b) => a + b, 0);
  const smooth = new Float64Array(x.length), edges = new Float64Array(x.length);
  for (let i = 0; i < x.length; i++) {
    for (let j = 0; j < kernel.length; j++) {
      smooth[i] += x[Math.min(x.length - 1, Math.max(0, i + j - radius))] * (kernel[j] / total);
    }
  }
  for (let i = 1; i < x.length - 1; i++) edges[i] = smooth[i + 1] - smooth[i - 1];
  return edges;
}

function detect(x, fs) {
  const g = slope(x, fs).map(Math.abs);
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

// Mirror ecgbeats.quality. Real beats look alike and stand out from the signal between them.
function unreliableSections(x, fs, times) {
  const limit = 4.5, edges = slope(x, fs), size = x.length;
  const near = roundEven(0.08 * fs), reach = roundEven(0.1 * fs);
  const all = times.map(t => roundEven(t * fs)), background = new Uint8Array(size).fill(1);
  for (const p of all) background.fill(0, Math.max(0, p - reach), p + reach + 1);
  const peaks = all.filter(p => p >= reach && p < size - reach);
  const n = Math.max(1, Math.floor(size / (10 * fs))), sections = [];
  for (let s = 0; s < n; s++) {
    const start = Math.floor(s * size / n), end = Math.floor((s + 1) * size / n);
    const beats = peaks.filter(p => p >= start && p < end);
    let count = 0, power = 0;
    for (let i = start; i < end; i++) if (background[i]) { count++; power += edges[i] ** 2; }
    if (beats.length < 3 || count < fs / 4) continue;
    const height = percentile(beats.map(p =>
      edges.subarray(p - reach, p + reach + 1).reduce((a, b) => Math.max(a, Math.abs(b)), 0)), 0.5);
    const shapes = beats.map(p => {
      const shape = edges.slice(p - near, p + near + 1);
      const norm = Math.sqrt(shape.reduce((a, b) => a + b * b, 0)) || 1;
      return shape.map(v => v / norm);
    });
    // Compare each beat with its closest half, so mixed beat types still pass.
    const similar = shapes.map((a, i) => {
      const others = shapes.filter((_, j) => j !== i)
        .map(b => a.reduce((sum, v, k) => sum + v * b[k], 0)).sort((p, q) => p - q);
      const closest = others.slice(Math.floor(others.length / 2));
      return closest.reduce((sum, v) => sum + v, 0) / closest.length;
    });
    if (percentile(similar, 0.5) * height < limit * Math.sqrt(power / count)) {
      const last = sections[sections.length - 1];
      if (last && last[1] === start / fs) last[1] = end / fs;
      else sections.push([start / fs, end / fs]);
    }
  }
  return sections;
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

function fields(line, delimiter = ",") {
  const cells = [];
  let value = "", quoted = false;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (c === '"' && quoted && line[i + 1] === '"') { value += c; i++; }
    else if (c === '"') quoted = !quoted;
    else if (c === delimiter && !quoted) { cells.push(value.trim()); value = ""; }
    else value += c;
  }
  if (quoted) throw Error("Use one row per sample and check the CSV quotes.");
  return [...cells, value.trim()];
}

// Exports translate the label, so a value such as 512 hertz is enough.
function statedRate(row) {
  if (row.length < 2) return null;
  const label = /^(?:sampl(?:e|ing)[ _-]?(?:rate|frequency)|fs)(?: ?\(hz\))?$/i;
  const match = /^(\d+(?:[.,]\d+)?)\s*(?:hz|hert\S*)$/i.exec(row[1])
    || (label.test(row[0]) && /^(\d+(?:[.,]\d+)?)$/.exec(row[1]));
  return match ? +match[1].replace(",", ".") : null;
}

// Mirror ecgbeats.recording. Skip recording details above the table only if they
// state a sample rate, or if a blank line and a header row follow.
function csvLayout(text) {
  const lines = text.trim().split(/\r\n?|\n/, 100), plain = lines[0].replace(/"[^"]*"/g, "");
  const delimiter = plain.includes(";") && !plain.includes(",") ? ";" : ",";
  const rows = lines.map((line, i) => {
    try { return line.trim() ? fields(line, delimiter) : []; }
    catch (error) { if (!i) throw error; return [""]; }
  });
  const number = value => /^[+-]?(?:\d+[.,]?\d*|[.,]\d+)(?:e[+-]?\d+)?$/i.test(value);
  const table = {delimiter, start: 0, header: true, names: rows[0], rate: null};
  const data = rows.findIndex(row => row.length && row.every(number));
  if (data < 1) return table;
  const above = rows[data - 1], header = above.length === rows[data].length;
  if (header && above.some(number)) return table;
  const details = rows.slice(0, header ? data - 1 : data);
  const rate = details.map(statedRate).find(Boolean) || null;
  const described = header && details.some(row => !row.length) && details.filter(row => row.length > 1).length >= 2;
  if (!rate && !described) return table;
  return {delimiter, start: header ? data - 1 : data, header, names: header ? above : ["ecg"], rate};
}

function readCSV(text, column) {
  const {delimiter, start, header, names} = csvLayout(text);
  const index = names.indexOf(column), first = start + (header ? 1 : 0);
  if (index < 0 || index !== names.lastIndexOf(column)) throw Error("Choose a unique column from the CSV header.");
  const lines = text.trim().split(/\r\n?|\n/);
  if (lines.length - first > 250000) throw Error("Use the Python CLI for files over 250,000 samples.");
  // A comma can only be a decimal sign if it does not separate the columns.
  const decimalComma = delimiter === ";" || !header;
  const x = new Float64Array(lines.length - first);
  let dots = false, commas = false;
  for (let i = first; i < lines.length; i++) {
    const row = fields(lines[i], delimiter);
    if (!header && row.length > 1) throw Error("Line " + (i + 1) + " has several values. Add a header row with column names.");
    let value = row[index] || "";
    if (decimalComma) {
      dots ||= value.includes(".");
      commas ||= value.includes(",");
      value = value.replaceAll(",", ".");
    }
    if ((dots && commas) || !/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(value) || !Number.isFinite(+value)) {
      throw Error("Check the signal value on line " + (i + 1) + ".");
    }
    x[i - first] = +value;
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

// Mirror ecgbeats.heart_rate. An interval belongs to the window in which it ends.
function heartRate(times, duration, size, unreliable = []) {
  const usable = times.slice(1).map((end, i) => [times[i], end])
    .filter(([first, last]) => unreliable.every(([start, end]) => last < start || first >= end));
  return Array.from({length: Math.ceil(duration / size)}, (_, i) => {
    const rr = usable.filter(([, last]) => last >= i * size && last < (i + 1) * size);
    const total = rr.reduce((sum, [first, last]) => sum + last - first, 0);
    return [i * size, Math.min((i + 1) * size, duration), rr.length >= 2 ? 60 * rr.length / total : null];
  });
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
