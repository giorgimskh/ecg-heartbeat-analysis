"use strict";
(() => {
const $ = id => document.getElementById(id);
const methods = ["sample", "parabola", "spline"];
let signal, fs, unreliable, beats, times, stats, selected, method = "spline", csvText = "";

function windowLength() { return Math.min(+$("zoom").value, signal.length / fs); }

function plot(svg, start, duration, detail) {
  const width = svg.clientWidth || 1000, height = detail ? 157 : 212;
  const left = 16, span = width - 2 * left;
  const first = Math.max(0, Math.floor(start * fs));
  const last = Math.min(signal.length - 1, Math.ceil((start + duration) * fs));
  let low = Infinity, high = -Infinity;
  for (let i = first; i <= last; i++) {
    low = Math.min(low, signal[i]);
    high = Math.max(high, signal[i]);
  }
  const X = t => left + span * (t - start) / duration;
  const Y = v => high === low ? height / 2 : 25 + (height - 67) * (high - v) / (high - low);
  const point = i => X(i / fs).toFixed(2) + "," + Y(signal[i]).toFixed(2);
  const ticks = width < 340 ? 2 : width < 620 ? 4 : 8;
  let html = '<rect width="100%" height="100%" rx="8" fill="#f7faf9"/>';
  if (!detail) {
    for (const [from, to] of unreliable) {
      const a = Math.max(from, start), b = Math.min(to, start + duration);
      if (a < b) html += `<rect class="unreliable" x="${X(a)}" width="${X(b) - X(a)}" height="${height - 28}" fill="#fbe6dc"/>`;
    }
  }
  for (let i = 1; i < 6; i++) {
    const y = i * (height - 28) / 6;
    html += `<path d="M0 ${y}H${width}" stroke="#dce9e6"/>`;
  }
  for (let i = 0; i <= ticks; i++) {
    const time = start + duration * i / ticks, x = X(time);
    const label = detail ? ((time - beats[selected].sample) * 1000).toFixed(1) + " ms"
      : time.toFixed(duration < 1 ? 3 : 2) + " s";
    const align = i === 0 ? "start" : i === ticks ? "end" : "middle";
    html += `<path d="M${x} 0V${height - 28}" stroke="#dce9e6"/>
      <text x="${x}" y="${height - 9}" text-anchor="${align}" fill="#526c71" font-size="11" font-family="sans-serif">${label}</text>`;
  }
  const chosen = beats[selected];
  if (chosen) {
    const x = X(chosen[method]);
    if (x >= left && x <= width - left) {
      html += `<path d="M${x} 6V${height - 29}" stroke="#bb512c" stroke-width="1.5" stroke-dasharray="4 3"/>`;
    }
  }
  // Show the fitted curve over its actual support around the selected sample.
  if (detail && method !== "sample") {
    const p = Math.round(chosen.sample * fs);
    const full = p >= 6 && p + 6 <= signal.length;
    const fit = method === "spline" && full ? naturalSpline(signal, p) : null;
    const l = signal[p - 1], c = signal[p], r = signal[p + 1];
    if (fit || (method === "parabola" && c >= l && c >= r && 2*c > l + r)) {
      const radius = fit ? 4 : 1;
      const curve = Array.from({length: 161}, (_, i) => {
        const t = radius * (i / 80 - 1);
        const v = fit ? fit(6 + t)[2] : c + t * (r - l + t * (l + r - 2*c)) / 2;
        return X((p + t) / fs).toFixed(2) + "," + Y(v).toFixed(2);
      });
      html += `<polyline points="${curve.join(" ")}" fill="none" stroke="#bf4d21" stroke-width="2"/>`;
    }
  }
  const line = [];
  for (let i = first; i <= last; i++) line.push(point(i));
  html += `<polyline points="${line.join(" ")}" fill="none" stroke="#006f65" stroke-linejoin="round" stroke-width="${detail && method !== "sample" ? 0.7 : 2}"/>`;
  if (detail) {
    for (let i = first; i <= last; i++) {
      html += `<circle cx="${X(i / fs)}" cy="${Y(signal[i])}" r="3.5" fill="#006f65" stroke="white"/>`;
    }
  } else {
    beats.forEach((beat, i) => {
      if (beat[method] < start || beat[method] > start + duration) return;
      const x = X(beat[method]), y = Y(signal[Math.round(beat.sample * fs)]);
      html += `<circle cx="${x}" cy="${y}" r="${i === selected ? 6 : 4.5}"
        fill="${i === selected ? "#c74e20" : "#006f65"}" stroke="white" stroke-width="1.7"/>`;
    });
  }
  svg.setAttribute("viewBox", "0 0 " + width + " " + height);
  svg.innerHTML = html; // Only numbers and fixed labels go into the plot.
}

function render() {
  const duration = signal.length / fs, windowSize = windowLength();
  const start = +$("scroll").value, current = beats[selected];
  $("duration").textContent = duration.toFixed(duration < 1 ? 3 : 1) + " s";
  $("count").textContent = beats.length;
  $("start").textContent = start.toFixed(2) + " s";
  $("end").textContent = (start + windowSize).toFixed(2) + " s";
  $("scroll").disabled = windowSize >= duration;
  $("prev").disabled = selected <= 0;
  $("next").disabled = selected >= beats.length - 1;
  $("export").disabled = !beats.length;
  $("selection").textContent = current ? "Peak " + (selected + 1) + " of " + beats.length : "No peaks detected";
  plot($("trace"), start, windowSize, false);
  drawRates();
  drawIntervals();
  for (const m of methods) $(m).textContent = current ? current[m].toFixed(6) + " s" : "—";
  $("closeup").toggleAttribute("hidden", !current);
  if (current) {
    plot($("closeup"), current.sample - 4 / fs, 8 / fs, true);
    const delta = 1000 * (current[method] - current.sample);
    $("offset").textContent = "Estimate relative to highest sample: " + (delta > 0 ? "+" : "") + delta.toFixed(3) + " ms";
  } else {
    $("offset").textContent = "Check the signal column, polarity and sample rate.";
  }
}

function updateStats() {
  times = beats.map(beat => beat[method]);
  stats = intervalStats(times);
  for (const key of ["median", "sdrr", "rmssd"]) {
    $(key).textContent = stats[key] === null ? "—" : stats[key].toFixed(1) + " ms";
  }
}

function drawRates() {
  const size = +$("rateWindow").value, duration = signal.length / fs, svg = $("rates");
  const windows = heartRate(times, duration, size, unreliable);
  const known = windows.filter(([, , bpm]) => bpm !== null), values = known.map(([, , bpm]) => bpm);
  svg.toggleAttribute("hidden", !known.length);
  if (!known.length) {
    $("rateText").textContent = "Too few reliable beats to calculate a heart rate.";
    svg.innerHTML = "";
    return;
  }
  const least = values.reduce((a, b) => Math.min(a, b)), most = values.reduce((a, b) => Math.max(a, b));
  const missing = windows.length - known.length;
  $("rateText").textContent = (Math.round(least) === Math.round(most) ? `${Math.round(most)}`
    : `${Math.round(least)}–${Math.round(most)}`) + " beats per minute"
    + (missing ? ` · ${missing} of ${windows.length} windows without a reliable rate` : "");
  const width = svg.clientWidth || 1000, span = width - 74;
  const X = t => 56 + span * t / duration;
  const low = Math.floor(least - 5), high = Math.ceil(most + 5);
  const Y = value => 16 + (high - value) * 74 / (high - low);
  const lines = known.map(([start, end, bpm]) => {
    const a = X(start), b = X(end), y = Y(bpm);
    const label = b - a >= 34
      ? `<text x="${(a + b) / 2}" y="${y - 7}" text-anchor="middle" fill="#112e34" font-size="12" font-weight="600" font-family="sans-serif">${Math.round(bpm)}</text>` : "";
    return `<path class="rate" d="M${a + Math.min(2, (b - a) / 8)} ${y}H${b - Math.min(2, (b - a) / 8)}" stroke="#006f65" stroke-width="3"/>${label}`;
  });
  svg.setAttribute("viewBox", "0 0 " + width + " 124");
  svg.innerHTML = `
    <rect x="${X(+$("scroll").value)}" width="${span * windowLength() / duration}" y="6" height="94" rx="5" fill="#e1f1ed"/>
    <path d="M56 16H${width-18} M56 90H${width-18}" stroke="#c9ded9" stroke-dasharray="4 4"/>
    <g fill="#526c71" font-size="12" font-family="sans-serif">
      <text x="0" y="20">${high}</text><text x="0" y="94">${low}</text>
      <text x="0" y="58">bpm</text><text x="56" y="118">0 s</text>
      <text x="${width-18}" y="118" text-anchor="end">${duration.toFixed(2)} s</text>
    </g>${lines.join("")}`;
}

function drawIntervals() {
  const rr = stats.rr, svg = $("trend");
  svg.toggleAttribute("hidden", !rr.length);
  if (!rr.length) {
    $("rrSelection").textContent = "At least two peaks are needed for an interval.";
    svg.innerHTML = "";
    return;
  }
  $("rrSelection").textContent = selected
    ? `Peaks ${selected}–${selected + 1} · ${rr[selected - 1].toFixed(1)} ms`
    : "Select an interval to inspect its ending peak.";
  const width = svg.clientWidth || 1000, span = width - 74;
  const duration = signal.length / fs;
  const X = t => 56 + span * t / duration;
  const low = Math.floor(Math.min(...rr) - 1), high = Math.ceil(Math.max(...rr) + 1);
  const Y = value => 16 + (high - value) * 74 / (high - low);
  const coords = rr.map((value, i) => [X(times[i + 1]).toFixed(2), Y(value).toFixed(2)]);
  const dots = coords.length <= width / 6
    ? coords.map(([x, y]) => `<circle cx="${x}" cy="${y}" r="3.5" fill="#006f65"/>`).join("") : "";
  const point = coords[selected - 1];
  const mark = point
    ? `<circle cx="${point[0]}" cy="${point[1]}" r="5.5" fill="#c74e20" stroke="white" stroke-width="1.5"/>` : "";
  svg.setAttribute("viewBox", "0 0 " + width + " 124");
  svg.innerHTML = `
    <rect x="${X(+$("scroll").value)}" width="${span * windowLength() / duration}" y="6" height="94" rx="5" fill="#e1f1ed"/>
    <path d="M56 16H${width-18} M56 90H${width-18}" stroke="#c9ded9" stroke-dasharray="4 4"/>
    <g fill="#526c71" font-size="12" font-family="sans-serif">
      <text x="0" y="20">${high}</text><text x="0" y="94">${low}</text>
      <text x="0" y="58">ms</text><text x="56" y="118">0 s</text>
      <text x="${width-18}" y="118" text-anchor="end">${duration.toFixed(2)} s</text>
    </g>
    <polyline points="${coords.join(" ")}" stroke="#006f65" stroke-width="1.7" fill="none" stroke-linejoin="round"/>
    ${dots}${mark}`;
}

function setWindow(center) {
  const slider = $("scroll");
  slider.max = Math.max(0, signal.length / fs - windowLength());
  slider.value = Math.max(0, Math.min(+slider.max, center - windowLength() / 2));
  render();
}

function showQuality() {
  const seconds = unreliable.reduce((sum, [start, end]) => sum + end - start, 0);
  $("quality").hidden = !seconds;
  $("quality").textContent = !seconds ? "" : seconds > signal.length / fs / 2
    ? "No reliable heartbeat found. The marked peaks may be noise."
    : `${seconds.toFixed(1)} s of this recording looks unreliable. Peaks in the shaded parts may be noise.`;
}

function loadSignal(samples, rate, name, initialIndex = name ? 0 : 2) {
  const detected = analyze(samples, rate);
  stopPlayback();
  cursor = null;
  signal = samples;
  fs = rate;
  beats = detected;
  unreliable = unreliableSections(signal, fs, beats.map(beat => beat.spline));
  showQuality();
  selected = Math.max(0, Math.min(initialIndex, beats.length - 1));
  $("source").textContent = name || "Synthetic ECG";
  $("rateLabel").hidden = $("example").hidden = Boolean(name);
  $("reset").hidden = !name;
  $("caption").textContent = (name ? fs + " Hz · " : "") + "Select a peak or interval to inspect its timing.";
  updateStats();
  setWindow(times[selected] > windowLength() ? times[selected] : 0);
}

function demo(index = 2) {
  const rate = +$("rate").value;
  loadSignal(synthetic(rate), rate, "", index);
}

// Move a lightweight cursor every frame. Redraw only at beat or window changes.
let frame = null, cursor = null, lastTick = null;
function stopPlayback() {
  if (frame !== null) cancelAnimationFrame(frame);
  frame = lastTick = null;
  $("play").textContent = "Play";
  $("play").setAttribute("aria-pressed", "false");
  $("playhead")?.remove();
}

function tick(now) {
  const duration = signal.length / fs;
  if (lastTick !== null) cursor += (now - lastTick) * +$("speed").value / 1000;
  lastTick = now;
  if (cursor >= duration) {
    stopPlayback();
    cursor = null;
    selected = Math.max(0, times.length - 1);
    setWindow(duration);
    return;
  }
  const index = nearestIndex(times, cursor);
  if (cursor > +$("scroll").value + windowLength()) {
    selected = index;
    setWindow(cursor + windowLength() * 0.4);
  } else if (index !== selected) {
    selected = index;
    render();
  }
  const svg = $("trace");
  let line = $("playhead");
  if (!line) {
    line = document.createElementNS("http://www.w3.org/2000/svg", "path");
    line.id = "playhead";
    line.setAttribute("stroke", "#152e48");
    line.setAttribute("stroke-width", "1.5");
    svg.appendChild(line);
  }
  const x = 16 + (svg.clientWidth - 32) * (cursor - +$("scroll").value) / windowLength();
  line.setAttribute("d", `M${x} 5V184`);
  frame = requestAnimationFrame(tick);
}

$("play").onclick = () => {
  if (frame !== null) return stopPlayback();
  if (cursor === null) {
    cursor = +$("scroll").value;
    if (selected === times.length - 1) { cursor = 0; setWindow(0); }
  }
  $("play").textContent = "Pause";
  $("play").setAttribute("aria-pressed", "true");
  frame = requestAnimationFrame(tick);
};
document.addEventListener("visibilitychange", () => { if (document.hidden) stopPlayback(); });

function focusBeat(index) {
  if (index < 0 || index >= beats.length) return;
  stopPlayback();
  selected = index;
  cursor = times[index];
  setWindow(cursor);
}

$("prev").onclick = () => focusBeat(selected - 1);
$("next").onclick = () => focusBeat(selected + 1);
$("zoom").onchange = () => {
  stopPlayback();
  cursor = times[selected] ?? 0;
  setWindow(cursor);
};
$("scroll").oninput = () => {
  stopPlayback();
  cursor = +$("scroll").value;
  selected = nearestIndex(times, cursor + windowLength() / 2);
  render();
};
$("trace").onclick = event => {
  const box = $("trace").getBoundingClientRect();
  const time = +$("scroll").value + windowLength() * (event.clientX - box.left - 16) / (box.width - 32);
  if (!times.length) return;
  stopPlayback();
  selected = nearestIndex(times, time);
  cursor = times[selected];
  render();
};
$("rateWindow").onchange = render;
$("rates").onclick = event => {
  const box = $("rates").getBoundingClientRect();
  const time = (signal.length / fs) * (event.clientX - box.left - 56) / (box.width - 74);
  focusBeat(nearestIndex(times, time));
};
$("trend").onclick = event => {
  const box = $("trend").getBoundingClientRect();
  const time = (signal.length / fs) * (event.clientX - box.left - 56) / (box.width - 74);
  focusBeat(Math.max(1, nearestIndex(times, time)));
};
for (const input of document.querySelectorAll('input[name="method"]')) {
  input.onchange = () => { method = input.value; updateStats(); render(); };
}
$("rate").onchange = () => demo(selected);
$("reset").onclick = () => demo();
$("open").onclick = () => { stopPlayback(); $("importer").showModal(); };
$("cancel").onclick = () => $("importer").close();
$("importer").onclose = () => {
  $("upload").reset();
  $("column").replaceChildren();
  $("submit").disabled = true;
  $("rateNote").hidden = true;
  $("error").textContent = csvText = "";
};
$("file").onchange = async () => {
  const file = $("file").files[0];
  $("column").replaceChildren();
  $("submit").disabled = true;
  $("error").textContent = "";
  // Do not carry a rate read from one file over to the next.
  if (!$("rateNote").hidden) $("fs").value = "";
  $("rateNote").hidden = true;
  if (!file) return;
  try {
    if (file.size > 10000000) throw Error("Use the Python CLI for files larger than 10 MB.");
    const text = await file.text();
    if (file !== $("file").files[0]) return;
    const {names, rate} = csvLayout(text);
    if (names.length > 256) throw Error("Choose a CSV with at most 256 columns.");
    for (const name of names) {
      if (name) $("column").add(new Option(name, name, false, name.toLowerCase() === "ecg"));
    }
    if (!$("column").length) throw Error("The CSV needs a header.");
    csvText = text;
    if (rate) $("fs").value = rate;
    $("rateNote").hidden = !rate;
    $("submit").disabled = false;
  } catch (error) { $("error").textContent = error.message; }
};
$("upload").onsubmit = event => {
  event.preventDefault();
  try {
    const x = readCSV(csvText, $("column").value);
    if ($("invert").checked) for (let i = 0; i < x.length; i++) x[i] *= -1;
    loadSignal(x, +$("fs").value, $("file").files[0].name);
    $("importer").close();
  } catch (error) { $("error").textContent = error.message; }
};
function downloadCSV(filename, text) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], {type:"text/csv"}));
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
}
$("export").onclick = () => downloadCSV("beats-" + method + ".csv", toCSV(beats, method));
$("example").onclick = () => {
  const rows = Array.from(signal, (v, i) => (i / fs).toFixed(8) + "," + v);
  downloadCSV("synthetic-" + fs + "Hz.csv", ["time_s,ecg", ...rows, ""].join("\r\n"));
};
document.body.classList.add("ready");
try {
  demo();
  window.addEventListener("resize", render);
} catch (error) {
  document.body.classList.remove("ready");
  console.error(error);
}
})();
