"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const data = window.POL_HORIZON,
    { colors, MapView, ink } = window.Coast;
  const shapes = {
    ship: "M3 15l1 4m16 0 1-4-9-4-9 4m3-1V7h12v7M9 7V4h6v3M12 12v6M2 21q3-2 5 0t5 0q3-2 5 0t5 0",
    plane:
      "M21 4q-1-2-4 0l-4 4-9-2-2 2 8 4-4 5-3-.5-1 1 4 2 2 3 1-1-.5-3 5-4 4 8 2-2-2-9 4-4z",
    report: "M3 3v18h18M7 16v-5m6 5V5m6 11V8",
    pad: "M7 5h10q4 0 5 11 0 5-4 2l-3-3H9l-3 3q-5 3-4-3 1-10 5-10Zm0 4v4m-2-2h4m6 1h.3m2.5-2.5h.3",
    code: "M8 6l-6 6 6 6m8-12 6 6-6 6m-3-15-2 18",
    plus: "M4 12h16M12 4v16",
    minus: "M4 12h16",
    close: "M5 5l14 14M19 5 5 19",
    center: "M8 3H3v5m13-5h5v5M3 16v5h5m13-5v5h-5M9 12h6M12 9v6",
    info: "M12 22a10 10 0 1 1 0-20 10 10 0 0 1 0 20ZM12 17v-6m0-4v.5",
    locate:
      "M12 20a8 8 0 1 1 0-16 8 8 0 1 1 0 16Zm0-5a3 3 0 1 1 0-6 3 3 0 1 1 0 6ZM12 2v2M2 12h2m8 10v-2m10-8h-2",
    left: "M15 5l-7 7 7 7",
    right: "M9 5l7 7-7 7",
    sort: "M3 6h11M3 11h8M3 16h5M18 5v14m-4-4 4 4 4-4",
    stepLeft: "M5 5v14M18 6 9 12l9 6Z",
    stepRight: "M19 5v14M6 6l9 6-9 6Z",
    play: "M7 4v16l13-8Z",
    pause: "M6 5h4v14H6ZM14 5h4v14h-4Z",
    download: "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
  };
  const icon = (k) =>
    `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${shapes[k]}"/></svg>`;
  document
    .querySelectorAll("[data-icon]")
    .forEach((node) => (node.innerHTML = icon(node.dataset.icon)));
  document
    .querySelectorAll(".scale b")
    .forEach((node, i) => (node.style.background = colors[i]));
  const hours = Array.from({ length: data.hours }, (_, i) => i);
  const dates = hours.map(
    (i) => new Date(Date.parse(data.origin) + i * 3600000),
  );
  const day = (d) =>
    d.toLocaleDateString("en-GB", {
      weekday: "short",
      day: "numeric",
      month: "short",
      timeZone: "UTC",
    });
  const time = (d) => d.toISOString().slice(11, 16);
  const pct = (n) => (n * 100).toFixed(1) + "%";
  const chance = (p) =>
    p < 0.005 ? "<1%" : p >= 0.995 ? ">99%" : Math.round(p * 100) + "%";
  const round = (v) => v.toFixed(1);
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  let mode = "maritime",
    index = 0,
    hour = 8,
    sort = 0,
    timer = null,
    padStatus = "idle";
  const active = () => data.domains[mode];
  const selected = () => active().sectors[index];
  const map = new MapView($("coast"), (j) => select(j));
  const dialog = $("modal");
  $("source").textContent = data.source;
  const forecastHours = hours.map(() => {
    const bar = document.createElement("b");
    $("bars").appendChild(bar);
    return bar;
  });
  function plot() {
    const s = selected(),
      values = s.series;
    const peak = Math.max(s.capacity, ...values.map((v) => v[2]));
    const limit = Math.ceil(peak / 10) * 10;
    const x = (i) => 25 + (i * 283) / 71,
      y = (v) => 83 - (75 * v) / limit;
    const curve = (field, a = hours) =>
      a.map((i) => `${x(i)},${y(values[i][field])}`).join(" ");
    let out = [0, limit / 2, limit]
      .map(
        (t) =>
          `<line x1="25" x2="308" y1="${y(t)}" y2="${y(t)}" stroke="#253b50"/><text x="19" y="${y(t) + 3}" text-anchor="end">${t}</text>`,
      )
      .join("");
    out += `<polygon points="${curve(2)} ${curve(1, hours.slice().reverse())}" fill="var(--accent)" fill-opacity=".16"/>
 <line x1="25" x2="308" y1="${y(s.capacity)}" y2="${y(s.capacity)}" stroke="#ffbd7d" stroke-opacity=".8" stroke-dasharray="4 4"/>
 <polyline points="${curve(0)}" fill="none" stroke="var(--accent)" stroke-width="1.9" stroke-linejoin="round"/>
 <line x1="${x(hour)}" x2="${x(hour)}" y1="5" y2="85" stroke="#ecf6ff" stroke-dasharray="3 3"/>
 <circle cx="${x(hour)}" cy="${y(values[hour][0])}" r="4" fill="var(--accent)" stroke="#fff" stroke-width="1.4"/>`;
    for (const i of [0, 23, 47, 71])
      out += `<text x="${x(i)}" y="101" text-anchor="${!i ? "start" : i === 71 ? "end" : "middle"}">+${i + 1}h</text>`;
    $("chart").innerHTML = out;
  }
  function renderList() {
    const sectors = active().sectors;
    const previousFocus = $("list").contains(document.activeElement)
      ? document.activeElement
      : null;
    const peak = Math.max(...sectors.map((s) => s.series[hour][0]));
    const ranked = sectors.map((s, i) => ({
      s,
      i,
      value: s.series[hour][sort === 1 ? 3 : 0],
    }));
    if (sort !== 2) ranked.sort((a, b) => b.value - a.value);
    $("sort").querySelector("span").textContent = [
      "Traffic",
      "Probability",
      "Sector ID",
    ][sort];
    for (const { s, i, value } of ranked) {
      let el = $("list" + i);
      if (!el) {
        el = document.createElement("button");
        el.id = "list" + i;
        el.innerHTML =
          '<b class="dot"></b><span></span><div class="meter"><b></b></div><strong></strong>';
        el.onclick = () => select(i);
      }
      el.style.setProperty("--c", ink(s.series[hour][3]));
      el.setAttribute("aria-pressed", i === index);
      el.querySelector("span").textContent =
        sort === 2 ? s.code + " · " + s.name : s.name;
      el.querySelector(".meter b").style.width =
        Math.max(1, (value / (sort === 1 ? 1 : peak)) * 100) + "%";
      el.querySelector("strong").textContent =
        sort === 1 ? chance(value) : round(value);
      el.title =
        s.name +
        " · " +
        round(s.series[hour][0]) +
        " / h · " +
        chance(s.series[hour][3]) +
        " at or above capacity";
      $("list").appendChild(el);
    }
    previousFocus?.focus({ preventScroll: true });
  }
  function render() {
    $("hover").hidden = true;
    const s = selected(),
      [mean, lo, hi, p, share] = s.series[hour];
    document.body.dataset.domain = mode;
    for (const k of Object.keys(data.domains))
      $(k).setAttribute("aria-pressed", mode === k);
    $("sectorName").textContent = s.name;
    $("code").textContent = s.code;
    $("mean").textContent = round(mean);
    $("interval").textContent = lo + "–" + hi;
    $("share").textContent = pct(share);
    $("riskLabel").textContent = "At least " + s.capacity + " movements / h";
    $("probability").textContent = chance(p);
    document.querySelector(".risk").style.setProperty("--c", ink(p));
    $("tip").hidden = true;
    map.update(active().sectors, index, hour);
    renderList();
    plot();
    const date = dates[hour];
    $("hour").value = hour + 1;
    $("lead").textContent = "+" + (hour + 1) + "h";
    $("hour").setAttribute(
      "aria-valuetext",
      day(date) + " " + time(date) + " UTC, hour " + (hour + 1),
    );
    $("stamp").textContent = day(date);
    $("time").innerHTML = time(date) + " <span>UTC</span>";
    const totals = active().total,
      [total, low, high] = totals[hour];
    $("total").textContent = round(total);
    $("totalRange").textContent = "90%  ·  " + low + "–" + high;
    $("totalTitle").textContent =
      (mode === "maritime" ? "Maritime" : "Aviation") + " movements";
    const max = Math.max(...totals.map((t) => t[0]));
    forecastHours.forEach((bar, i) => {
      bar.style.height = (100 * totals[i][0]) / max + "%";
      bar.className = i === hour ? "active" : i < hour ? "past" : "";
    });
    $("pointer").style.left = ((hour + 0.5) * 100) / 72 + "%";
    if (!timer)
      $("status").textContent =
        `${s.name}, ${day(date)} ${time(date)} UTC. Expected ${round(mean)} movements, 90 percent interval ${lo} to ${hi}.`;
  }
  function select(j) {
    index = (j + active().sectors.length) % active().sectors.length;
    render();
  }
  function cycle(dir) {
    select(index + dir);
  }
  function change(m) {
    if (mode !== m) {
      mode = m;
      index = 0;
      map.reset();
      render();
    }
  }
  function switchMode() {
    change(mode === "maritime" ? "aviation" : "maritime");
  }
  function pause() {
    clearInterval(timer);
    timer = null;
    $("play").innerHTML = "<i>" + icon("play") + "</i>";
    $("play").setAttribute("aria-label", "Play forecast");
    $("play").title = "Play forecast";
  }
  function seek(i) {
    pause();
    hour = clamp(i, 0, 71);
    render();
  }
  function step(dir) {
    seek(hour + dir);
  }
  function toggle() {
    if (timer) {
      pause();
      return;
    }
    if (hour === 71) seek(0);
    $("play").innerHTML = "<i>" + icon("pause") + "</i>";
    $("play").setAttribute("aria-label", "Pause forecast");
    $("play").title = "Pause forecast";
    timer = setInterval(() => {
      hour++;
      if (hour === 71) pause();
      render();
    }, 850);
  }
  function dialogBox(title, body) {
    pause();
    $("title").textContent = title;
    $("body").innerHTML = body;
    if (!dialog.open) dialog.showModal();
    dialog.scrollTop = 0;
  }
  function table(head, rows) {
    return `<table><thead><tr>${head.map((x) => `<th>${x}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((v) => `<td>${v}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
  }
  function report() {
    const v = active().validation;
    const rows = Object.values(data.domains).map((d) => d.validation);
    dialogBox(
      "Model report",
      `<p>${data.source} · ${data.rows.toLocaleString("en-US")} hourly sector counts. The forecast begins <b>${data.origin.slice(0, 10)} ${time(dates[0])} UTC</b>.</p>
 <h3>How well did it predict?</h3><p>We replayed the last two weeks from ${data.validationStart.slice(0, 10)} in blocks up to 72 hours long. Each forecast used only earlier counts. The comparison repeats the same hour from the previous week.</p>
 ${table(
   ["Test metric", "Maritime", "Aviation"],
   [
     ["Sector-hours", ...rows.map((r) => r.n.toLocaleString("en-US"))],
     ["Mean absolute error", ...rows.map((r) => r.mae.toFixed(2))],
     ["Previous week error", ...rows.map((r) => r.baselineMae.toFixed(2))],
     ["90% interval coverage", ...rows.map((r) => pct(r.coverage))],
     ["Brier score", ...rows.map((r) => r.brier.toFixed(4))],
     ["Calibration error", ...rows.map((r) => pct(r.ece))],
   ],
 )}
 <p>Absolute error is measured in movements per hour. Lower Brier scores and calibration errors indicate better probability forecasts. Count intervals can cover more than 90% because the endpoints are whole numbers.</p>
 <h3>${mode === "maritime" ? "Maritime" : "Aviation"} capacity probabilities</h3>
 <p>Each row groups predictions into a ten-point probability band. Compare mean forecast probability with the observed frequency of reaching capacity.</p>
 ${table(
   ["Band", "Forecast", "Observed", "Samples"],
   v.bins.map((b) => [
     b.bin * 10 + "–" + (b.bin + 1) * 10 + "%",
     pct(b.predicted),
     pct(b.observed),
     b.n,
   ]),
 )}
 <h3>Inputs and model</h3>
 <p>${active().completeHours.toLocaleString("en-US")} complete hours · ${active().missingHours} missing or incomplete hours · ${data.duplicates} duplicate input rows removed.</p>
 <p>Each hour of the week borrows ${data.strength} observations’ worth of information from other days at the same time. A Gamma–Poisson model estimates counts. Sector shares use the corresponding Dirichlet distribution.</p>
 <p>${data.seed !== null ? "This synthetic scenario uses seed " + data.seed + ". Results describe this simulation only." : "This report uses the supplied aggregate data."} The coastline and capacity thresholds are fictional.</p>
 <a href="https://github.com/salemmorelli1/pol-horizon/blob/main/docs/model.md" target="_blank" rel="noopener noreferrer">Read the methodology ↗</a>`,
    );
  }
  function mapHelp() {
    dialogBox(
      "Reading the map",
      `<p>This is a fictional coastal region. Each hexagon represents a sector. Select it to see expected movements during the selected UTC hour.</p>
 <h3>Height and color</h3>
 <p>In 3D, height increases with mean traffic up to 80 movements per hour. The number on top rounds it to a whole movement. Color shows the chance of reaching or exceeding the sector’s capacity.</p>
 <h3>Reading the forecast</h3>
 <p>The shaded band spans the 5th to 95th predictive percentiles. The orange dashed line marks capacity. Share is the sector’s expected proportion of regional activity.</p>
 <p>The timeline displays total hourly movements for the selected domain. Click a bar, drag the slider or press Play. The sector chart can also set the forecast hour.</p>
 <p>Hour +1 is the first hour following the last recorded count. The final forecast is +72. All times are UTC.</p>`,
    );
  }
  const pads = {
    idle: "Connect a gamepad and press a button while this tab is active.",
    active: "A standard gamepad is connected.",
    nintendo: "Nintendo Switch Pro connected. Press − to adjust the bindings.",
    raw: "Raw gamepad input detected. Check the button and stick bindings before exploring.",
  };
  function controls() {
    dialogBox(
      "Controls",
      `<p id="padState">${pads[padStatus]}</p>
 <button id="padConfigure" type="button">Controller settings</button>
 <h3>Mouse and touch</h3>
 <p>Drag to pan. Scroll or pinch to zoom. Right-drag or Shift-drag to rotate and tilt. Select a sector and use Focus sector to center it.</p>
 ${table(
   ["Action", "Keyboard", "Switch Pro", "Xbox / PS"],
   [
     ["Pan", "W A S D", "Left stick", "Left stick"],
     ["Rotate / tilt", "Q E / I K", "Right stick", "Right stick"],
     ["Zoom", "− / +", "D-pad ↑ ↓", "D-pad ↑ ↓"],
     ["Hour", "← →", "ZL / ZR", "LT RT / L2 R2"],
     ["Sector", "[ ]", "L / R", "LB RB / L1 R1"],
     ["Focus", "F", "A", "A / Cross"],
     ["Reset", "R", "B", "B / Circle"],
     ["Play / pause", "Space", "Y", "X / Square"],
     ["Domain", "M", "X", "Y / Triangle"],
     ["2D / 3D", "T", "R3", "R3"],
     ["North up", "N", "L3", "L3"],
     ["Controls", "?", "+", "Menu"],
   ],
 )}
 <p>D-pad left and right also change sectors. Press − to configure the controller, or B / Circle or Escape to close this guide.</p>`,
    );
    $("padConfigure").onclick = pad.open;
  }
  function download() {
    const rows = [
      "timestamp_utc,horizon_hours,domain,sector,sector_name,mean,p05,p95,capacity,p_at_capacity_or_above,mean_share",
    ];
    for (const i of hours)
      for (const s of active().sectors) {
        const [mean, lo, hi, p, share] = s.series[i];
        rows.push(
          [
            dates[i].toISOString(),
            i + 1,
            mode,
            s.code,
            s.name,
            mean,
            lo,
            hi,
            s.capacity,
            p,
            share,
          ].join(","),
        );
      }
    const url = URL.createObjectURL(
      new Blob([rows.join("\r\n") + "\r\n"], {
        type: "text/csv;charset=utf-8",
      }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "pol-horizon-" + mode + "-72h.csv";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
  }
  const command = {
    maritime: () => change("maritime"),
    aviation: () => change("aviation"),
    previous: () => cycle(-1),
    next: () => cycle(1),
    back: () => step(-1),
    forward: () => step(1),
    play: toggle,
    focus: () => map.focus(),
    reset: () => map.reset(),
    north: () => map.camera(0, 0, -map.bearing),
    in: () => map.camera(0, 0, 0, 0, 1.23),
    out: () => map.camera(0, 0, 0, 0, 1 / 1.23),
    tilt: () => map.camera(0, 0, 0, map.pitch ? -map.pitch : 37),
    sort: () => {
      sort = (sort + 1) % 3;
      renderList();
    },
    report,
    controls,
    mapHelp,
    export: download,
    close: () => dialog.close(),
  };
  for (const [key, fn] of Object.entries(command)) $(key).onclick = fn;
  $("hour").oninput = (e) => seek(Number(e.target.value) - 1);
  const chartHour = (e) => {
    const r = $("chart").getBoundingClientRect(),
      w = Math.min(r.width, (r.height * 320) / 109);
    return clamp(
      Math.round(
        ((((e.clientX - r.left - (r.width - w) / 2) / w) * 320 - 25) / 283) *
          71,
      ),
      0,
      71,
    );
  };
  $("chart").onpointermove = (e) => {
    const i = chartHour(e),
      date = dates[i],
      v = selected().series[i],
      box = $("hover");
    box.innerHTML = `<strong>${day(date)} · ${time(date)} UTC</strong>${round(v[0])} / h · 90% range ${v[1]}–${v[2]}`;
    box.hidden = false;
    box.style.left = clamp((i / 71) * 100 - 25, 1, 35) + "%";
  };
  $("chart").onpointerleave = () => {
    $("hover").hidden = true;
  };
  $("chart").onclick = (e) => seek(chartHour(e));
  const keys = {
    arrowleft: command.back,
    arrowright: command.forward,
    "[": command.previous,
    "]": command.next,
    " ": toggle,
    m: switchMode,
    f: command.focus,
    r: command.reset,
    t: command.tilt,
    n: command.north,
    "?": controls,
    "+": command.in,
    "=": command.in,
    "-": command.out,
    a: () => map.camera(-30),
    d: () => map.camera(30),
    w: () => map.camera(0, -30),
    s: () => map.camera(0, 30),
    q: () => map.camera(0, 0, -0.1),
    e: () => map.camera(0, 0, 0.1),
    i: () => map.camera(0, 0, 0, 5),
    k: () => map.camera(0, 0, 0, -5),
  };
  document.addEventListener("keydown", (e) => {
    if (
      dialog.open ||
      $("padPanel")?.open ||
      e.ctrlKey ||
      e.metaKey ||
      e.altKey
    )
      return;
    const key = e.key.toLowerCase();
    if (e.target.tagName === "INPUT" && key.startsWith("arrow")) return;
    if (key === " " && e.target.matches("button,a")) return;
    if (Object.hasOwn(keys, key)) {
      e.preventDefault();
      keys[key]();
    }
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) pause();
  });
  dialog.onclick = (e) => {
    if (e.target === dialog) dialog.close();
  };
  render();

  const pad = window.dashboardPad({
    key: "pol-horizon",
    title: "POL Horizon",
    pause,
    dialog,
    tip: "The left stick pans the map. Use the right stick to rotate or tilt. Press + for all shortcuts.",
    axes: {
      horizontal: "Left → pan right",
      vertical: "Left ↓ pan down",
      turn: "Right → rotate",
      scroll: "Right ↓ tilt",
    },
    actions: {
      ok: "Focus sector",
      back: "Reset / close",
      top: "Switch domain",
      left: "Play / pause",
      prev: "Previous sector",
      next: "Next sector",
      before: "Previous hour",
      after: "Next hour",
      up: "Zoom in",
      down: "Zoom out",
      west: "Previous sector",
      east: "Next sector",
      l3: "North up",
      r3: "2D / 3D",
    },
    status(connected, nintendo, standard) {
      padStatus = !connected
        ? "idle"
        : !standard
          ? "raw"
          : nintendo
            ? "nintendo"
            : "active";
      $("connected").hidden = !connected;
      $("controls").title = "Controls · " + pads[padStatus];
      if ($("padState")) $("padState").textContent = pads[padStatus];
    },
    frame({ tap, down, x, y, rx, ry, dt, repeat }) {
      if (tap("help")) return controls();
      const zoom = Number(down("up")) - Number(down("down"));
      if (x || y || rx || ry || zoom)
        map.camera(
          x * dt * 410,
          y * dt * 410,
          rx * dt * 1.65,
          -ry * dt * 52,
          Math.exp(dt * zoom * 0.84),
        );
      if (tap("prev") || tap("west")) cycle(-1);
      if (tap("next") || tap("east")) cycle(1);
      if (tap("ok")) command.focus();
      if (tap("back")) command.reset();
      if (tap("left")) toggle();
      if (tap("top")) switchMode();
      if (tap("l3")) command.north();
      if (tap("r3")) command.tilt();
      const delta = Number(down("after")) - Number(down("before"));
      if (repeat(delta, 115)) step(delta);
    },
  });
})();
