"use strict";
const el = (id) => document.getElementById(id);
const fmt = (x, n = 1) =>
  x == null
    ? "—"
    : x.toLocaleString("en-US", {
        minimumFractionDigits: n,
        maximumFractionDigits: n,
      });
const clock = (sec) =>
  Math.floor(sec / 60) + ":" + String(sec % 60).padStart(2, "0");
const units = { 1: "km/h", 2: "%", 4: "kW", 5: "V", 6: "°C" };
const paths = [
  "M4 6a2 2 0 1 0 4 0 2 2 0 1 0-4 0M8 6h8a3 3 0 1 1 0 6H8a3 3 0 1 0 0 6h8m0 0a2 2 0 1 0 4 0 2 2 0 1 0-4 0",
  "M14 2 4 14h7l-1 8 10-13h-7z",
  "M3 18a10 10 0 1 1 18 0H3Zm9-4 5-6M5 11l2 1M12 5v2",
  "M10 14V5a3 3 0 1 1 6 0v9a5 5 0 1 1-6 0M13 9v9M5 7h2M5 11h2",
];
let data,
  frame,
  active,
  index,
  timer,
  filtered,
  request = 0,
  scale;
const offline = window.VOLT_DATA;
const fetchJson = async (path) => {
  const response = await fetch(path);
  if (!response.ok) throw Error("Could not load " + path);
  return response.json();
};
function card(label, value, unit, icon) {
  return `<div class="stat"><span>${label}</span><strong>${value}</strong><small>${unit}</small>${icon == null ? "" : `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[icon]}"/></svg>`}</div>`;
}
function stop() {
  clearInterval(timer);
  timer = null;
  el("play").textContent = "▶";
  el("play").setAttribute("aria-label", "Play replay");
}
function show(tab) {
  stop();
  for (const b of document.querySelectorAll("[data-tab]")) {
    const on = b.dataset.tab === tab;
    el(b.dataset.tab).hidden = !on;
    b.setAttribute("aria-pressed", String(on));
  }
  if (tab === "drive" && frame) plot();
  window.scrollTo(0, 0);
}
function fail(err) {
  el("status").hidden = false;
  el("status").textContent = err.message + " · Refresh the page to retry.";
}
async function selectDrive(id, sec, signal) {
  stop();
  const ticket = ++request;
  const frames = offline
    ? data.frames[id]
    : (await fetchJson("/api/drives/" + id)).frames;
  if (ticket !== request) return;
  frame = frames;
  active = data.trips.find((t) => t.trip === id);
  el("picker").value = id;
  if (signal) el("signal").value = signal;
  el("driveName").textContent = "Drive " + id;
  el("meta").textContent =
    `${active.season} · ${fmt(active.ambient)} °C outside · ${fmt(active.minutes)} min · ${data.metrics.test_trips.includes(id) ? "Held-out drive" : "Training drive"}`;
  el("stats").innerHTML = [
    card("Distance", fmt(active.km, 2), "km", 0),
    card("Net drive energy", fmt(active.kwh, 2), "kWh", 1),
    card("Consumption", fmt(active.wh_km, 0), "Wh/km", 2),
    card("Peak battery temp.", fmt(active.peak_c, 0), "°C", 3),
  ].join("");
  const excluded = data.excluded.find((x) => x.trip === id);
  el("quality").textContent = excluded
    ? `Replay ends before the frozen sensor interval beginning at ${clock(excluded.start)}. See Battery checks.`
    : "Net drive energy excludes stationary charging. Negative power indicates energy entering the battery.";
  el("seek").max = frame.length - 1;
  el("duration").textContent = clock(frame.at(-1)[0]);
  index =
    sec == null
      ? Math.floor(frame.length * 0.36)
      : frame.findIndex((f) => f[0] >= sec);
  index = Math.max(index, 0);
  el("status").hidden = true;
  show("drive");
}
function plot() {
  if (!frame || el("drive").hidden) return;
  const k = Number(el("signal").value),
    w = el("plot").clientWidth,
    h = el("plot").clientHeight;
  if (w < 60) return;
  const vals = frame
    .flatMap((f) => (k === 2 ? [f[2], f[3]] : [f[k]]))
    .filter((v) => v != null);
  let low = Math.min(...vals),
    high = Math.max(...vals);
  const delta = Math.max(high - low, 1);
  low = k === 1 ? 0 : Math.floor(low - delta * 0.07);
  high = Math.ceil(high + delta * 0.07);
  const left = 38,
    right = w - 13,
    top = 12,
    bottom = h - 26;
  const x = (t) => left + ((right - left) * t) / frame.at(-1)[0];
  const y = (v) => bottom - ((v - low) / (high - low)) * (bottom - top);
  scale = { x, y, k, left, right };
  let html = `<svg viewBox="0 0 ${w} ${h}" aria-hidden="true">
 <defs><linearGradient id="wash" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#10b995" stop-opacity=".24"/><stop offset="1" stop-color="#10b995" stop-opacity=".015"/></linearGradient></defs>`;
  for (let a = 0; a <= 4; a++) {
    const v = low + ((high - low) * a) / 4,
      t = Math.round((frame.at(-1)[0] * a) / 4);
    html += `<path d="M${left} ${y(v)}H${right}" stroke="#dce6e7" stroke-dasharray="4 4"/><g font-size="11" fill="#5e7380"><text x="30" y="${y(v) + 4}" text-anchor="end">${fmt(v, delta < 6 ? 1 : 0)}</text><text x="${x(t)}" y="${h - 4}" text-anchor="${a === 4 ? "end" : a === 0 ? "start" : "middle"}">${clock(t)}</text></g>`;
  }
  function curve(col, color, area) {
    let line = "",
      start,
      end;
    function finish() {
      if (!line) return;
      if (area)
        html += `<path fill="url(#wash)" d="${line} L${end} ${bottom} H${start}Z"/>`;
      html += `<path d="${line}" fill="none" stroke="${color}" stroke-linejoin="round" stroke-width="2.2"/>`;
      line = "";
    }
    for (const f of frame) {
      if (f[col] == null) {
        finish();
        continue;
      }
      end = x(f[0]).toFixed(2);
      if (!line) start = end;
      line += (line ? "L" : "M") + end + " " + y(f[col]).toFixed(2);
    }
    finish();
  }
  curve(k, "#06856f", true);
  if (k === 2) curve(3, "#5b65de", false);
  el("series").innerHTML =
    k === 2
      ? '<i></i> Recorded <i class="blue"></i> Estimated'
      : "<i></i> " + el("signal").selectedOptions[0].textContent;
  el("plot").innerHTML =
    html +
    `<line id="cursor" y1="${top}" y2="${bottom}" stroke="#142f3a" stroke-dasharray="3 3"/><circle id="point" r="5.5" stroke="#fff" stroke-width="2.5" fill="#0d3442"/></svg>`;
  update(index);
}
function update(i) {
  index = Math.max(0, Math.min(i, frame.length - 1));
  el("seek").value = index;
  const f = frame[index],
    { x, y, k } = scale;
  const [sec, speed, reading, estimate, kw, volts, temp, rate, charging] = f;
  el("elapsed").textContent = clock(sec);
  el("current").textContent =
    fmt(f[k]) + (k === 2 ? " / " + fmt(estimate) : "") + " " + units[k];
  const cx = x(sec);
  for (const key of ["x1", "x2"]) el("cursor").setAttribute(key, cx);
  el("point").setAttribute("cx", cx);
  el("point").setAttribute("cy", y(f[k] ?? estimate));
  el("instant").innerHTML = [
    ["Charge (BMS)", fmt(reading) + " %"],
    ["Predicted", fmt(estimate) + " %"],
    [charging ? "Charging" : "Power", fmt(kw) + " kW"],
    ["Voltage", fmt(volts) + " V"],
  ]
    .map(([a, b]) => `<div><span>${a}</span><b>${b}</b></div>`)
    .join("");
  const cap = +el("capacity").value,
    res = +el("reserve").value;
  el("capText").textContent = cap + " kWh";
  el("resText").textContent = res + " %";
  el("soc").textContent = fmt(estimate) + "% estimated";
  el("buffer").textContent = res + "% reserve";
  el("km").textContent =
    rate > 0 && !charging
      ? fmt((Math.max(estimate - res, 0) * cap * 10) / rate)
      : "—";
  el("basis").textContent = charging
    ? "Paused during charging"
    : rate > 0
      ? `At ${fmt(rate, 0)} Wh/km · recent driving`
      : "Waiting for 500 m of net driving use";
  el("batteryBar").innerHTML = Array.from(
    { length: 40 },
    (_, n) =>
      '<span class="' +
      (n * 2.5 >= estimate ? "" : n * 2.5 < res ? "reserve" : "fill") +
      '"></span>',
  ).join("");
}
function toggle() {
  if (timer) {
    stop();
    return;
  }
  if (index === frame.length - 1) update(0);
  el("play").textContent = "Ⅱ";
  el("play").setAttribute("aria-label", "Pause replay");
  let last = performance.now(),
    pos = frame[index][0];
  timer = setInterval(() => {
    const now = performance.now();
    pos += ((now - last) * Number(el("rate").value)) / 1000;
    last = now;
    let i = index;
    while (i < frame.length - 1 && frame[i + 1][0] <= pos) i++;
    if (i !== index) update(i);
    if (index === frame.length - 1) stop();
  }, 75);
}
function table(headers, rows) {
  return (
    "<table><thead><tr>" +
    headers.map((h) => `<th>${h}</th>`).join("") +
    "</tr></thead><tbody>" +
    rows
      .map((r) => "<tr>" + r.map((c) => `<td>${c}</td>`).join("") + "</tr>")
      .join("") +
    "</tbody></table>"
  );
}
const jump = (id, sec, signal = 1) =>
  `<button class="link" data-jump="${id}" data-sec="${sec}" data-signal="${signal}">${id} ↗</button>`;
function list() {
  const season = el("filter").value,
    sort = el("sort").value;
  filtered = data.trips.filter(
    (t) => season === "All seasons" || t.season === season,
  );
  if (sort !== "trip") filtered.sort((a, b) => b[sort] - a[sort]);
  el("match").textContent = filtered.length + " drives";
  el("table").innerHTML = table(
    [
      "Trip",
      "Season",
      "Minutes",
      "km",
      "kWh",
      "Wh/km",
      "Ambient °C",
      "Peak km/h",
    ],
    filtered.map((t) => [
      jump(t.trip, 0),
      t.season,
      fmt(t.minutes),
      fmt(t.km, 2),
      fmt(t.kwh, 2),
      fmt(t.wh_km),
      fmt(t.ambient),
      fmt(t.top_speed),
    ]),
  );
}
function analyse() {
  const [summer, winter] = data.seasons,
    ratio = winter.weighted_wh_km / summer.weighted_wh_km;
  el("compare").innerHTML =
    `<h2>Winter drives used ${fmt((ratio - 1) * 100, 0)}% more energy per km</h2>` +
    data.seasons
      .map(
        (s) =>
          `<div class="bar ${s.season.toLowerCase()}"><span>${s.season} · ${s.drives}</span><div><span style="width:${(s.weighted_wh_km / winter.weighted_wh_km) * 100}%"></span></div><b>${fmt(s.weighted_wh_km)} Wh/km</b></div>`,
      )
      .join("") +
    "<p>Net driving energy divided by distance across each season. Routes and driving conditions also differ, so this comparison cannot isolate temperature effects.</p>";
  list();
  const m = data.metrics;
  el("validation").innerHTML =
    card("Held-out drives", m.test_trips.length, "of 70") +
    card("Charge error · MAE", fmt(m.mae_pp, 2), "pp") +
    card("Median baseline", fmt(m.median_baseline_pp, 2), "pp") +
    card("Voltage events", data.events.length, "flagged");
  el("sessions").innerHTML = table(
    [
      "Drive",
      "Start",
      "Minutes",
      "Received kWh",
      "Mean kW",
      "Peak kW",
      "Pack °C",
    ],
    data.sessions.map((s) => [
      jump(s.trip, s.start, 4),
      clock(s.start),
      fmt(s.minutes),
      fmt(s.received_kwh, 2),
      fmt(s.mean_kw),
      fmt(s.peak_kw),
      s.pack_start + " → " + s.pack_end,
    ]),
  );
  el("method").textContent =
    `Excess voltage drops above ${data.threshold} V relative to a load and temperature model. Select a drive to inspect an event. These flags do not diagnose battery faults. Charge error is measured in percentage points (pp).`;
  el("events").innerHTML = table(
    [
      "Drive",
      "Time",
      "Load change (A)",
      "Drop (V)",
      "Excess (V)",
      "Speed (km/h)",
      "Pack °C",
    ],
    data.events.map((e) => [
      jump(e.trip, e.sec, 5),
      clock(e.sec),
      fmt(e.load_step_a),
      fmt(e.drop_v, 2),
      fmt(e.extra_v, 2),
      fmt(e.speed),
      fmt(e.pack),
    ]),
  );
  el("excluded").innerHTML = table(
    ["Drive", "Start", "End", "Raw samples"],
    data.excluded.map((e) => [
      e.trip,
      clock(e.start),
      clock(e.end),
      fmt(e.samples, 0),
    ]),
  );
}
async function init() {
  data = offline || (await fetchJson("/api/summary"));
  el("picker").innerHTML = data.trips
    .map((t) => `<option value="${t.trip}">${t.trip} · ${t.season}</option>`)
    .join("");
  analyse();
  await selectDrive("A11");
  document
    .querySelectorAll("[data-tab]")
    .forEach((b) => (b.onclick = () => show(b.dataset.tab)));
  document.addEventListener("click", (event) => {
    const b = event.target.closest("[data-jump]");
    if (b)
      selectDrive(b.dataset.jump, +b.dataset.sec, b.dataset.signal).catch(fail);
  });
  el("picker").onchange = (e) => selectDrive(e.target.value).catch(fail);
  for (const [id, d] of [
    ["next", 1],
    ["prev", -1],
  ])
    el(id).onclick = () => {
      const p = el("picker");
      selectDrive(
        p.options[(p.selectedIndex + d + p.length) % p.length].value,
      ).catch(fail);
    };
  el("seek").oninput = (e) => {
    stop();
    update(+e.target.value);
  };
  el("signal").onchange = plot;
  el("play").onclick = toggle;
  el("plot").onclick = (e) => {
    const { left, right } = scale;
    const sec =
      ((e.clientX - el("plot").getBoundingClientRect().left - left) *
        frame.at(-1)[0]) /
      (right - left);
    stop();
    const next = frame.findIndex((f) => f[0] >= sec);
    update(next < 0 ? frame.length - 1 : next);
  };
  for (const id of ["capacity", "reserve"])
    el(id).oninput = () => update(index);
  el("filter").onchange = el("sort").onchange = list;
  el("download").onclick = () => {
    const csv = [
      [...Object.keys(filtered[0]), "source"].join(","),
      ...filtered.map((t) => [...Object.values(t), `"${data.source}"`].join(",")),
    ].join("\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    a.download = "volt-iq-drives.csv";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  window.addEventListener("resize", plot);
}
init().catch(fail);
