/* A fictional, procedurally drawn bay. The ground is cached, while the extruded
   forecast cells, labels and hit areas are reprojected as the camera moves. */
"use strict";
window.Coast = (() => {
  const colors = ["#51bdf9", "#51e3c3", "#ffcc69", "#ff9567"];
  const ink = (p) => colors[p >= 0.75 ? 3 : p >= 0.5 ? 2 : p >= 0.25 ? 1 : 0];
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
  const TAU = 2 * Math.PI;
  const land = [
    "M-700 -700H530L550 -100 521 -23 456 3 438 40 402 63 425 84 422 111 376 102 348 124 302 120 288 148 235 186 233 204 178 211 145 235 170 267 149 288 192 300 214 281 262 300 292 278 287 245 309 230 329 249 361 247 365 266 325 283 355 302 402 300 396 322 363 331 342 361 312 360 285 390 265 383 244 398 218 403 210 420 175 431 155 463 191 499 228 497 266 510 263 549 308 572 278 623 259 689 302 717 348 840 300 1300H-700Z",
    "M-155 730L130 714 178 655 235 654 282 591 313 579 338 607 399 610 413 642 482 652 526 688 533 759 584 821 599 915 876 1300H-155Z",
    "M237 460L240 441 274 416 310 404 337 381 384 360 398 385 340 409 328 432 287 447 265 457Z",
    "M411 575L427 521 419 485 449 449 478 448 510 422 544 442 557 493 525 516 512 561 479 569 463 605 440 604Z",
    "M551 595L584 556 633 549 660 567 686 603 743 636 753 671 723 667 671 641 632 634Z",
    "M535 300L579 275 608 225 629 238 623 286 588 310 558 303Z",
    "M336 172L414 126 398 166 387 201 359 222 338 215 361 193Z",
    "M617 -664L596 -28 559 20 530 66 586 87 620 62 662 84 717 65 762 114 799 97 832 140 840 111 891 136 923 104 989 113 1071 76 1110 113 1204 97 1317 110 1440 40 1640 -70 1720 -665Z",
    "M814 215L836 184 887 178 899 207 870 229 846 230Z",
    "M931 145L948 149 955 177 924 196 916 172Z",
    "M1270 -81L1162 168 1090 223 1063 278 1012 321 956 351 958 373 1017 369 1049 331 1101 336 1121 379 1169 401 1263 554 1312 682 1710 648 1720 -66Z",
    "M760 635L810 584 834 561 889 549 932 564 976 523 1026 556 1046 611 1080 638 1120 727 1133 1270 776 1147 807 732Z",
    "M681 367L704 321 721 318 729 341 709 360Z",
    "M723 400L731 374 744 356 761 370 755 394Z",
  ];
  function path(ctx, points) {
    ctx.beginPath();
    points.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
    ctx.closePath();
  }
  function base() {
    const canvas = document.createElement("canvas"),
      res = 1.65;
    canvas.width = 2200 * res;
    canvas.height = 1700 * res;
    const c = canvas.getContext("2d", { alpha: false });
    c.scale(res, res);
    c.translate(600, 525);
    let seed = 931;
    function random() {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      return seed / 4294967296;
    }
    // Slightly irregular banks prevent long straight stretches between vertices.
    const topo = new Path2D();
    for (const outline of land) {
      const numbers = outline
        .replace("H530", "L530 -700")
        .replace("H-700", "L-700 1300")
        .replace("H-155", "L-155 1300")
        .match(/-?\d+/g)
        .map(Number);
      topo.moveTo(numbers[0], numbers[1]);
      for (let i = 2; i < numbers.length; i += 2) {
        const x = numbers[i - 2],
          y = numbers[i - 1],
          dx = numbers[i] - x,
          dy = numbers[i + 1] - y;
        const len = Math.hypot(dx, dy);
        const n = Math.ceil(len / 4);
        for (let k = 1; k < n; k++) {
          const off = (random() - 0.5) * 5 + 1.8 * Math.sin(k * 0.85);
          topo.lineTo(
            x + (dx * k) / n + (dy / len) * off,
            y + (dy * k) / n - (dx / len) * off,
          );
        }
        topo.lineTo(x + dx, y + dy);
      }
      topo.closePath();
    }
    const stroke = (p, color, w) => {
      c.strokeStyle = color;
      c.lineWidth = w;
      c.stroke(p);
    };
    const line = (d, color, w) => stroke(new Path2D(d), color, w);
    const gradient = c.createLinearGradient(-200, 0, 1270, 870);
    gradient.addColorStop(0, "#113646");
    gradient.addColorStop(0.38, "#0c2a40");
    gradient.addColorStop(0.83, "#05182a");
    gradient.addColorStop(1, "#071928");
    c.fillStyle = gradient;
    c.fillRect(-600, -525, 2200, 1700);
    c.lineJoin = "round";
    for (let d = 140; d > 0; d -= 12) {
      stroke(topo, "#1e698609", d);
      if (d < 80) stroke(topo, "#28749412", d - 0.1);
    }
    for (let n = 0; n < 12000; n++) {
      c.fillStyle = random() > 0.5 ? "#4ea9d70e" : "#000e1e18";
      c.fillRect(
        random() * 1500 - 240,
        random() * 1050 - 215,
        random() * 6 + 0.2,
        random() + 0.25,
      );
    }
    c.fillStyle = "#193247";
    c.fill(topo);
    c.save();
    c.clip(topo);
    // Individual blocks, water-side warehouses and two street grids.
    for (let [x0, y0, w, h, a] of [
      [-400, -320, 2000, 1550, 0],
      [10, 345, 410, 665, -0.39],
      [465, 552, 221, 336, 0.44],
      [29, 43, 700, 276, 0.26],
      [830, 47, 620, 360, -0.25],
    ]) {
      c.save();
      c.translate(x0, y0);
      c.rotate(a);
      c.fillStyle = "#132b3e";
      c.fillRect(-w / 2, -h / 2, w, h);
      const palette = [
        "#234054",
        "#20394e",
        "#1b364b",
        "#203b4d",
        "#213c51",
        "#1b354a",
        "#2c4454",
      ];
      for (let x = -w / 2; x < w / 2; x += 19)
        for (let y = -h / 2; y < h / 2; y += 15) {
          const green = random() < 0.12;
          c.fillStyle = green
            ? "#193c40"
            : palette[Math.floor(random() * palette.length)];
          c.fillRect(x + 1, y + 1, 17.5, 13.5);
          if (green) continue;
          for (let j = 0; j < 5; j++) {
            const dx = random() * 12,
              dy = random() * 8,
              ww = 2 + random() * 4,
              hh = 1 + random() * 3;
            c.fillStyle = random() > 0.035 ? "#0e25386e" : "#f3ba714a";
            c.fillRect(x + 1 + dx, y + 2 + dy, ww, hh);
            c.fillStyle = "#9fbdd425";
            c.fillRect(x + 1 + dx, y + 1.6 + dy, ww, 0.7);
          }
        }
      for (let i = 0; i < 15; i++) {
        c.beginPath();
        c.moveTo(-w / 2, i * 60 - h / 2);
        c.lineTo(w / 2, i * 60 - h / 2);
        c.strokeStyle = "#47718f55";
        c.lineWidth = 1.1;
        c.stroke();
      }
      c.restore();
    }
    const roads = [
      "M-33 390 Q112 116 251 100 T433 -40",
      "M-40 100Q87 128 152 241T225 504Q261 549 180 712",
      "M-118 297L133 366Q200 388 339 302T508 74",
      "M11 8Q79 129 265 149T533 26",
      "M65 539L149 388Q171 267 334 243T617 222",
      "M-90 587Q133 487 212 591T449 645",
      "M378 640Q477 501 529 459T715 396",
      "M505 13Q734 2 812 61T1096 22",
      "M775 760Q858 607 965 610T1067 734",
    ];
    for (const d of roads) {
      line(d, "#081f33", 5.2);
      line(d, "#416178", 2.8);
      line(d, "#233d56", 1.3);
    }
    for (const [x, y] of [
      [170, 142],
      [207, 380],
      [213, 242],
      [107, 517],
      [255, 118],
      [225, 580],
    ]) {
      c.beginPath();
      c.arc(x, y, 10, 0, TAU);
      c.strokeStyle = "#477287";
      c.lineWidth = 1.5;
      c.stroke();
    }
    c.restore();
    stroke(topo, "#5286a0", 1.1);
    function bridge(d) {
      line(d, "#040f1f", 6);
      line(d, "#536f83", 3.5);
      line(d, "#27465d", 2);
    }
    bridge("M97 116Q128 189 194 192L345 212Q476 232 516 263T615 261");
    bridge("M104 329L191 363Q246 386 289 426L455 531Q478 555 404 658");
    bridge("M638 62L601 257");
    // A small airport and a deep-water pier complex distinguish the two domains.
    c.save();
    c.translate(74, 279);
    c.rotate(-0.65);
    c.fillStyle = "#152b3c";
    c.fillRect(-92, -37, 184, 69);
    for (const y of [-25, 17]) {
      c.fillStyle = "#091826";
      c.fillRect(-85, y, 170, 8);
      c.strokeStyle = "#597b92";
      c.strokeRect(-85, y, 170, 8);
      c.setLineDash([5, 4]);
      line(`M-82 ${y + 4}h164`, "#a1b3be", 0.85);
      c.setLineDash([]);
    }
    for (let i = -35; i < 42; i += 12) {
      c.fillStyle = "#577181";
      c.fillRect(i, -9, 7, 19);
    }
    c.restore();
    function docks(x, y, angle, w) {
      c.save();
      c.translate(x, y);
      c.rotate(angle);
      for (let j = 0; j < w; j++) {
        const len = 23 + random() * 25;
        c.fillStyle = "#203c51";
        c.fillRect(j * 14, 0, 10, len);
        c.strokeStyle = "#598299";
        c.lineWidth = 0.9;
        c.strokeRect(j * 14, 0, 10, len);
        for (let k = 4; k < len - 3; k += 5) {
          c.fillStyle = random() < 0.33 ? "#b59267" : "#678494";
          c.fillRect(j * 14 + 2, k, 6, 2.5);
        }
      }
      c.restore();
    }
    docks(352, 312, -0.28, 4);
    docks(184, 312, 0.12, 6);
    docks(263, 289, -0.48, 3);
    docks(194, 490, 0.04, 5);
    docks(481, 465, 2.9, 4);
    docks(680, 51, -0.28, 6);
    // Graticule and cartographic place names.
    c.lineWidth = 0.62;
    c.strokeStyle = "#63a2c526";
    for (let x = -600; x <= 1600; x += 60) {
      c.beginPath();
      c.moveTo(x, -525);
      c.lineTo(x, 1175);
      c.stroke();
    }
    for (let y = -480; y <= 1175; y += 60) {
      c.beginPath();
      c.moveTo(-600, y);
      c.lineTo(1600, y);
      c.stroke();
    }
    for (let x = -580; x < 1540; x += 120)
      for (let y = -485; y < 1175; y += 120) {
        c.fillStyle = "#a4cee130";
        c.fillRect(x - 2, y, 5, 0.8);
        c.fillRect(x, y - 2, 0.8, 5);
      }
    for (const [x, y, text, angle] of [
      [129, 81, "A L D E R   H I L L", 0.14],
      [98, 414, "O L D   T O W N", -0.34],
      [186, 592, "C A P E   I V Y", 0.06],
      [753, 58, "N O R T H   B A N K", 0.19],
      [475, 548, "L A R K   I S L E", -0.9],
      [870, 289, "E A S T   S O U N D", -0.48],
      [574, 386, "M E R I D I A N   B A Y", -0.28],
      [966, 618, "G R E Y   P O I N T", 0],
    ]) {
      c.save();
      c.translate(x, y);
      c.rotate(angle);
      c.textAlign = "center";
      c.fillStyle = "#86adc0ad";
      c.font = "bold 11px Arial, sans-serif";
      c.fillText(text, 0, 0);
      c.restore();
    }
    return { canvas, res };
  }
  class MapView {
    constructor(canvas, select) {
      this.canvas = canvas;
      this.c = canvas.getContext("2d", { alpha: false });
      this.select = select;
      this.surface = base();
      this.hits = [];
      this.sectors = [];
      this.index = 0;
      this.frame = 0;
      this.reset();
      this.bind();
      this.observer = new ResizeObserver(() => this.draw());
      this.observer.observe(canvas);
    }
    reset() {
      this.x = 500;
      this.y = 325;
      this.zoom = 1;
      this.bearing = 0;
      this.pitch = 37;
      this.draw();
    }
    update(sectors, index, hour) {
      this.sectors = sectors;
      this.index = index;
      this.hour = hour;
      this.draw();
    }
    draw() {
      if (!this.frame)
        this.frame = requestAnimationFrame(() => {
          this.frame = 0;
          this.paint();
        });
    }
    camera(dx = 0, dy = 0, angle = 0, tilt = 0, zoom = 1) {
      const cos = Math.cos(this.bearing),
        sin = Math.sin(this.bearing);
      const k = this.k || 1,
        yy = dy / Math.cos((this.pitch * Math.PI) / 180);
      this.x = clamp(this.x + (dx * cos + yy * sin) / k, 85, 915);
      this.y = clamp(this.y + (-dx * sin + yy * cos) / k, 90, 560);
      this.bearing = (this.bearing + angle) % TAU;
      this.pitch = clamp(this.pitch + tilt, 0, 60);
      this.zoom = clamp(this.zoom * zoom, 0.72, 3.8);
      this.draw();
    }
    focus() {
      [this.x, this.y] = this.sectors[this.index].center;
      this.zoom = Math.max(1.5, this.zoom);
      this.draw();
    }
    bind() {
      const cv = this.canvas,
        tip = document.getElementById("tip"),
        points = new Map();
      let moved = false,
        start = null;
      function pointer(e) {
        let rect = cv.getBoundingClientRect();
        return [e.clientX - rect.left, e.clientY - rect.top];
      }
      const distance = () => {
        const [a, b] = [...points.values()];
        return Math.hypot(a[0] - b[0], a[1] - b[1]);
      };
      const hit = (x, y) =>
        this.hits
          .slice()
          .reverse()
          .find(
            (h) =>
              (x >= h.left && x <= h.right && y >= h.top && y <= h.bottom) ||
              Math.hypot(h.cx - x, clamp(y, h.cy, h.y) - y) < h.radius,
          );
      cv.addEventListener("contextmenu", (e) => e.preventDefault());
      cv.addEventListener("pointerdown", (e) => {
        cv.setPointerCapture(e.pointerId);
        start = pointer(e);
        points.set(e.pointerId, start);
        moved = points.size > 1;
        tip.hidden = true;
      });
      cv.addEventListener("pointermove", (e) => {
        const [x, y] = pointer(e),
          old = points.get(e.pointerId);
        if (!old) {
          const h = hit(x, y);
          cv.style.cursor = h ? "pointer" : "grab";
          tip.hidden = !h;
          if (h) {
            const s = this.sectors[h.j],
              v = s.series[this.hour];
            tip.innerHTML = `<strong>${s.name}</strong>${v[0].toFixed(1)} per hour · 90% range ${v[1]}–${v[2]}<br>${Math.round(v[3] * 100)}% chance of ${s.capacity} or more`;
            tip.style.left = clamp(x + 14, 4, cv.clientWidth - 234) + "px";
            tip.style.top = clamp(y + 16, 5, cv.clientHeight - 93) + "px";
          }
          return;
        }
        const two = points.size === 2,
          prev = two ? distance() : 0;
        points.set(e.pointerId, [x, y]);
        if (two) {
          if (prev > 0) this.camera(0, 0, 0, 0, distance() / prev);
          moved = true;
          return;
        }
        if (start && Math.hypot(x - start[0], y - start[1]) > 4) moved = true;
        if (!moved) return;
        if (e.buttons === 2 || e.shiftKey)
          this.camera(0, 0, (x - old[0]) * 0.007, (old[1] - y) * 0.25);
        else this.camera(old[0] - x, old[1] - y);
      });
      cv.addEventListener("pointerup", (e) => {
        if (points.has(e.pointerId) && !moved && e.button === 0) {
          const h = hit(...pointer(e));
          if (h) this.select(h.j);
        }
        points.delete(e.pointerId);
      });
      for (const type of ["pointercancel", "lostpointercapture"])
        cv.addEventListener(type, (e) => points.delete(e.pointerId));
      cv.addEventListener("pointerleave", () => {
        tip.hidden = true;
      });
      cv.addEventListener(
        "wheel",
        (e) => {
          e.preventDefault();
          tip.hidden = true;
          this.camera(
            0,
            0,
            0,
            0,
            Math.exp(-0.0018 * clamp(e.deltaY, -240, 240)),
          );
        },
        { passive: false },
      );
    }
    paint() {
      const cv = this.canvas,
        c = this.c,
        w = cv.clientWidth,
        h = cv.clientHeight,
        dpr = Math.min(devicePixelRatio || 1, 2);
      if (!w || !h) return;
      if (
        cv.width !== Math.round(w * dpr) ||
        cv.height !== Math.round(h * dpr)
      ) {
        cv.width = Math.round(w * dpr);
        cv.height = Math.round(h * dpr);
      }
      c.setTransform(dpr, 0, 0, dpr, 0, 0);
      const mobile = w < 580;
      const cos = Math.cos(this.bearing),
        sin = Math.sin(this.bearing),
        pitch = (this.pitch * Math.PI) / 180,
        tilt = Math.cos(pitch);
      const k =
        Math.min(
          w / (mobile ? 952 : 996),
          (h - (mobile ? 76 : 85)) / (518 * tilt + 72),
        ) * this.zoom;
      this.k = k;
      const ox = w * 0.49,
        oy = h * 0.49 + 10;
      const project = ([x, y], z = 0) => [
        ox + k * ((x - this.x) * cos - (y - this.y) * sin),
        oy +
          k * tilt * ((x - this.x) * sin + (y - this.y) * cos) -
          k * z * Math.sin(pitch),
      ];
      c.fillStyle = "#071a2d";
      c.fillRect(0, 0, w, h);
      c.save();
      c.translate(ox, oy);
      c.scale(k, k * tilt);
      c.rotate(this.bearing);
      c.translate(-this.x, -this.y);
      c.drawImage(this.surface.canvas, -600, -525, 2200, 1700);
      c.restore();
      document.querySelector("#north svg").style.transform =
        `rotate(${this.bearing}rad)`;
      document.getElementById("tilt").textContent =
        this.pitch > 0 ? "2D" : "3D";
      const markers = this.sectors
        .map((s, j) => {
          const [mean, lo, hi, p] = s.series[this.hour];
          const color = ink(p),
            active = this.index === j;
          const z = Math.min(185, 20 + 2.05 * mean);
          const base = s.ring.map((v) => project(v)),
            roof = s.ring.map((v) => project(v, z));
          const [x, y] = project(s.center),
            [cx, cy] = project(s.center, z);
          return {
            j,
            s,
            mean,
            lo,
            hi,
            p,
            color,
            active,
            x,
            y,
            cx,
            cy,
            base,
            roof,
          };
        })
        .sort((a, b) => a.y - b.y);
      for (const m of markers) {
        const { base, roof, x, y, cx, cy, color, active, mean } = m;
        const radius = clamp(86 * k, 29, 190);
        const glow = c.createRadialGradient(x, y, 0, x, y, radius);
        glow.addColorStop(0, color + "4d");
        glow.addColorStop(1, color + "00");
        c.fillStyle = glow;
        c.fillRect(x - radius, y - radius, 2 * radius, 2 * radius);
        c.lineWidth = 1;
        path(c, base);
        c.fillStyle = color + "25";
        c.fill();
        c.strokeStyle = color + "b5";
        c.stroke();
        if (active) {
          c.beginPath();
          c.ellipse(x, y, 53 * k, 53 * k * tilt, 0, 0, TAU);
          c.strokeStyle = color + "a6";
          c.setLineDash([3, 4]);
          c.stroke();
          c.setLineDash([]);
          c.beginPath();
          c.ellipse(x, y, 59 * k, 59 * k * tilt, 0, 0, TAU);
          c.strokeStyle = color + "60";
          c.stroke();
        }
        for (let i = 0; i < base.length; i++) {
          const next = (i + 1) % base.length;
          if (base[next][0] > base[i][0]) continue;
          const grad = c.createLinearGradient(cx, cy, x, y + 0.01);
          grad.addColorStop(0, color + "c2");
          grad.addColorStop(1, color + "24");
          path(c, [base[i], base[next], roof[next], roof[i]]);
          c.fillStyle = grad;
          c.fill();
          c.strokeStyle = color + "a0";
          c.stroke();
        }
        path(c, roof);
        c.fillStyle = color + (active ? "d3" : "ad");
        c.fill();
        c.lineWidth = active ? 2 : 1.2;
        c.strokeStyle = active ? "#f1fcff" : color;
        c.shadowColor = color;
        c.shadowBlur = active ? 13 : 4;
        c.stroke();
        c.shadowBlur = 0;
        if (k > 0.29) {
          c.textAlign = "center";
          c.textBaseline = "middle";
          c.fillStyle = "#071c2a";
          c.font = `bold ${clamp(19 * k, 10, 23)}px Arial,sans-serif`;
          c.fillText(Math.round(mean).toString(), cx, cy + 0.2);
        }
      }
      this.hits = [];
      const labels = [];
      for (const m of markers.sort(
        (a, b) => Number(b.active) - Number(a.active),
      )) {
        const { j, s, x, y, cx, cy, color, active } = m;
        const size = w < 350 ? 9 : mobile ? 10 : clamp(w * 0.015, 11.5, 14);
        c.font = `${active ? 650 : 550} ${size}px "Segoe UI",Arial,sans-serif`;
        const text = s.name;
        const labelW = c.measureText(text).width + (mobile ? 12 : 21),
          labelH = mobile ? 19 : 25;
        let left = clamp(x - labelW / 2, 2, w - labelW - 2),
          top = y + Math.max(16, 39 * k * tilt) + 6;
        const above = cy - 37 * k * tilt - labelH - 5;
        if (mobile && j === 1) top = above;
        const overlaps = (a, b) =>
          labels.some(
            (l) =>
              a < l.r + 3 &&
              a + labelW > l.l - 3 &&
              b < l.b + 3 &&
              b + labelH > l.t - 3,
          );
        const blocked = (a, b) =>
          overlaps(a, b) ||
          markers.some(
            (other) =>
              other.j !== j &&
              other.cx + 33 * k > a &&
              other.cx - 33 * k < a + labelW &&
              other.cy - 30 * k * tilt < b + labelH &&
              other.y + 22 * k * tilt > b,
          );
        if (blocked(left, top) || top > h - 74) {
          const candidates = [
            [left, above],
            [x + 37 * k + 4, (y + cy - labelH) / 2],
            [x - labelW - 37 * k - 4, (y + cy - labelH) / 2],
            [left + labelW * 0.45, top],
            [left - labelW * 0.45, top],
            [left, top + labelH + 4],
          ];
          const free = candidates.find(
            ([a, b]) =>
              a >= 3 &&
              a + labelW < w - 3 &&
              b > 5 &&
              b < h - 54 - labelH &&
              !blocked(a, b),
          );
          if (free) [left, top] = free;
        }
        if (x < 0 || x > w || y < -70 || cy > h + 60) continue;
        if (top < 0 || top > h - labelH) top = clamp(top, 4, h - labelH - 4);
        this.hits.push({
          j,
          cx,
          cy,
          y,
          radius: Math.max(14, 36 * k),
          left,
          right: left + labelW,
          top,
          bottom: top + labelH,
        });
        if (overlaps(left, top) && !active) {
          this.hits.at(-1).left = Infinity;
          continue;
        }
        labels.push({ l: left, t: top, r: left + labelW, b: top + labelH });
        c.fillStyle = active ? "#102636f5" : "#071622ed";
        c.strokeStyle = active ? color : "#4c739080";
        c.lineWidth = active ? 1.5 : 1;
        c.beginPath();
        c.roundRect(left, top, labelW, labelH, 5);
        c.fill();
        c.stroke();
        c.fillStyle = active ? "#fff" : "#d5e4f3";
        c.textAlign = "center";
        c.textBaseline = "middle";
        c.fillText(text, left + labelW / 2, top + labelH / 2 + 0.3);
      }
      this.hits.reverse();
    }
  }
  return { MapView, ink, colors };
})();
