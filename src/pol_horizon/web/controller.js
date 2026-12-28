/* Input adapter for a standard-mapped Gamepad API device. No identifiers are stored. */
"use strict";
window.listenForGamepad = (actions) => {
  let previous = [],
    previousIndex = -1,
    last = 0,
    next = 0,
    direction = 0,
    connection = "";
  function axis(value = 0) {
    const v = Number.isFinite(value) ? Math.max(-1, Math.min(value, 1)) : 0;
    return Math.sign(v) * Math.max(0, (Math.abs(v) - 0.17) / 0.83);
  }
  function poll(t) {
    requestAnimationFrame(poll);
    const dt = Math.min(0.05, (t - last) / 1000);
    last = t;
    if (document.hidden) {
      previous = [];
      return;
    }
    let pads = [];
    try {
      if (navigator.getGamepads)
        pads = Array.from(navigator.getGamepads()).filter(
          (p) => p && p.connected,
        );
    } catch {}
    const gp = pads.find((p) => p.mapping === "standard");
    const current = gp ? "active" : pads.length ? "unmapped" : "idle";
    if (connection !== current) {
      actions.status(current);
      connection = current;
    }
    if (!gp) {
      previous = [];
      previousIndex = -1;
      direction = 0;
      return;
    }
    if (previousIndex !== gp.index) {
      previous = [];
      previousIndex = gp.index;
      direction = 0;
    }
    const keys = gp.buttons.map((b) => b.pressed || b.value > 0.55),
      tap = (i) => keys[i] && !previous[i];
    if (actions.inDialog()) {
      if (tap(1) || tap(9)) actions.close();
      previous = keys;
      return;
    }
    const [x = 0, y = 0, spin = 0, pitch = 0] = gp.axes.map(axis);
    const zoom = Number(!!keys[12]) - Number(!!keys[13]);
    if (x || y || spin || pitch || zoom)
      actions.camera(
        x * dt * 410,
        y * dt * 410,
        spin * dt * 1.65,
        -pitch * dt * 52,
        Math.exp(dt * zoom * 0.84),
      );
    if (tap(4) || tap(14)) actions.cycle(-1);
    if (tap(5) || tap(15)) actions.cycle(1);
    if (tap(0)) actions.focus();
    if (tap(1)) actions.reset();
    if (tap(2)) actions.toggle();
    if (tap(3)) actions.mode();
    if (tap(9)) actions.controls();
    const d = Number(!!keys[7]) - Number(!!keys[6]);
    if (d && (d !== direction || t >= next)) {
      actions.step(d);
      next = t + (d === direction ? 115 : 320);
    }
    direction = d;
    previous = keys;
  }
  requestAnimationFrame(poll);
};
