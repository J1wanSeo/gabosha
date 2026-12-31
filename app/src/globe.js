// A small globe on a canvas: land outline, host cities, and the path from Seoul to the chosen city.
function Globe(canvas, land, onPick) {
  const SEOUL = [126.98, 37.57], RAD = Math.PI / 180, still = matchMedia('(prefers-reduced-motion: reduce)');
  const g = canvas.getContext('2d'), PLANE = new Path2D('M100 0L96.6 16L75 37.7L85.8 88.8L74.6 100L54.1 58.6L42.2 70.5L44.8 88.1L37.3 95.5L25.4 74.6L4.5 62.7L11.9 55.2L29.5 57.8L41.4 45.9L0 25.4L11.2 14.2L62.3 25L84 3.4Z');      // the logo's plane, flying to the upper right
  let lon0 = 150, lat0 = 28, target = null, pins = [], path = 0, frame = 0, size = 0, R = 0;

  const vec = ([lo, la]) => [Math.cos(la * RAD) * Math.cos(lo * RAD), Math.cos(la * RAD) * Math.sin(lo * RAD), Math.sin(la * RAD)];
  const A = vec(SEOUL);
  function project(lo, la, up = 1) {
    const l = (lo - lon0) * RAD, p = la * RAD, q = lat0 * RAD;
    const z = Math.sin(q) * Math.sin(p) + Math.cos(q) * Math.cos(p) * Math.cos(l);
    return [size / 2 + R * up * Math.cos(p) * Math.sin(l), size / 2 - R * up * (Math.cos(q) * Math.sin(p) - Math.sin(q) * Math.cos(p) * Math.cos(l)), z];
  }
  function between(b, t) {                       // point on the great circle from Seoul
    const w = Math.acos(Math.max(-1, Math.min(1, A[0] * b[0] + A[1] * b[1] + A[2] * b[2])));
    if (w < 1e-6) return SEOUL;
    const s = Math.sin((1 - t) * w) / Math.sin(w), e = Math.sin(t * w) / Math.sin(w), v = A.map((x, i) => x * s + b[i] * e);
    return [Math.atan2(v[1], v[0]) / RAD, Math.asin(v[2] / Math.hypot(...v)) / RAD, w];
  }
  function dot(lo, la, r, fill, ring) {
    const [x, y, z] = project(lo, la); if (z < 0.02) return null;
    g.beginPath(); g.arc(x, y, r, 0, 7); g.fillStyle = fill; g.fill();
    if (ring) { g.lineWidth = 2.5; g.strokeStyle = ring; g.stroke(); }
    return [x, y];
  }
  // Land outlines, all turned the same way round so that the land lies on the left of the line.
  const shores = land.map(r => {
    const p = []; let area = 0;
    for (let i = 0; i < r.length; i += 2) { const j = (i + 2) % r.length; p.push([r[i], r[i + 1]]); area += r[i] * r[j + 1] - r[j] * r[i + 1]; }
    return area < 0 ? p.reverse() : p;
  });
  function coast(ring) {                         // cut one outline at the horizon and close it along the rim
    const P = ring.map(q => project(q[0], q[1])), c = size / 2, parts = []; let now = null;
    const rim = (a, b) => { const t = a[2] / (a[2] - b[2]), x = a[0] + (b[0] - a[0]) * t - c, y = a[1] + (b[1] - a[1]) * t - c, d = Math.hypot(x, y) || 1; return [c + x / d * R, c + y / d * R]; };
    const hidden = P.findIndex(q => q[2] < 0);
    if (hidden < 0) { P.forEach((q, i) => i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])); g.closePath(); return; }
    for (let k = 1; k <= P.length; k++) {
      const a = P[(hidden + k - 1) % P.length], b = P[(hidden + k) % P.length];
      if (a[2] < 0 && b[2] >= 0) now = [rim(a, b)];
      if (b[2] >= 0) now.push(b); else if (a[2] >= 0) { now.push(rim(a, b)); parts.push(now); now = null; }
    }
    const angle = q => Math.atan2(q[1] - c, q[0] - c), left = new Set(parts);
    while (left.size) {
      const first = left.values().next().value; let part = first;
      g.moveTo(...first[0]);
      do {
        left.delete(part); for (const q of part) g.lineTo(q[0], q[1]);
        const from = angle(part[part.length - 1]), turn = q => { const d = (from - angle(q[0])) % (2 * Math.PI); return d <= 0 ? d + 2 * Math.PI : d; };
        const next = [first, ...left].reduce((m, q) => turn(q) < turn(m) ? q : m); g.arc(c, c, R, from, angle(next[0]), true); part = next;
      } while (part !== first);
      g.closePath();
    }
  }
  function label(text, at, below) {
    g.font = '600 14px "Wanted Sans", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif'; g.textAlign = 'center';
    const w = g.measureText(text).width / 2 + 4, x = Math.min(size - w, Math.max(w, at[0])), y = at[1] + (below ? 24 : -14);
    g.lineWidth = 4; g.lineJoin = 'round'; g.strokeStyle = 'rgba(255,255,255,.92)'; g.strokeText(text, x, y); g.fillStyle = '#17364a'; g.fillText(text, x, y);
  }
  function draw() {
    const dpr = Math.min(devicePixelRatio || 1, 2.5); size = canvas.clientWidth; if (!size) return;
    const px = Math.round(size * dpr); if (canvas.width !== px || canvas.height !== px) canvas.width = canvas.height = px;      // an untouched canvas is 300 x 150
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, size, size); R = size * 0.455;
    const c = size / 2;
    g.beginPath(); g.arc(c, c, R, 0, 7); g.fillStyle = '#e4f4fc'; g.fill();
    g.save(); g.clip();
    g.beginPath(); for (const ring of shores) coast(ring);
    g.fillStyle = '#fff'; g.fill(); g.strokeStyle = '#a6d7ee'; g.lineWidth = 1; g.stroke();
    g.beginPath();                               // light grid, the same lines as the logo
    for (let lo = -180; lo < 180; lo += 30) { let on = false; for (let la = -80; la <= 80; la += 4) { const [x, y, z] = project(lo, la); if (z < 0) { on = false; continue; } on ? g.lineTo(x, y) : g.moveTo(x, y); on = true; } }
    for (let la = -60; la <= 60; la += 30) { let on = false; for (let lo = -180; lo <= 180; lo += 4) { const [x, y, z] = project(lo, la); if (z < 0) { on = false; continue; } on ? g.lineTo(x, y) : g.moveTo(x, y); on = true; } }
    g.strokeStyle = 'rgba(79,179,217,.28)'; g.lineWidth = 1; g.stroke(); g.restore();
    for (const p of pins) p.at = dot(p.lon, p.lat, 3.6, '#4fb3d9', '#fff');
    if (target) {
      const b = vec([target.lon, target.lat]), [, , far] = between(b, .5), lift = Math.min(.3, (far || 0) * .16);
      if (far > .01) {
        g.beginPath(); let on = false; const air = [];
        for (let i = 0; i <= 90 * path; i++) {
          const t = i / 90, [lo, la] = between(b, t), [x, y, z] = project(lo, la, 1 + lift * Math.sin(Math.PI * t));
          if (z < 0 && Math.hypot(x - c, y - c) < R) { on = false; continue; }
          if (i <= 50) air.push([x, y]);
          on ? g.lineTo(x, y) : g.moveTo(x, y); on = true;
        }
        g.strokeStyle = '#ff5c3e'; g.lineWidth = 3; g.lineCap = 'round'; g.stroke();
        const n = air.length, [px, py] = project(...SEOUL), [qx, qy] = project(target.lon, target.lat);
        if (n > 8 && Math.hypot(qx - px, qy - py) > 70) {      // short hops leave no room for it
          const [x, y] = air[n - 1], [u, v] = air[n - 5];
          g.save(); g.translate(x, y); g.rotate(Math.atan2(y - v, x - u) + Math.PI / 4); g.scale(.25, .25); g.translate(-50, -50);
          g.lineWidth = 16; g.lineJoin = 'round'; g.strokeStyle = '#fff'; g.stroke(PLANE); g.fillStyle = '#ff5c3e'; g.fill(PLANE); g.restore();
        }
      }
      const s = dot(...SEOUL, 5, '#1f4b63', '#fff'); let e = null;
      if (path > .97) e = dot(target.lon, target.lat, 7, '#ff5c3e', '#fff');
      const near = s && e && Math.hypot(s[0] - e[0], s[1] - e[1]) < 60;
      if (s && target.label !== '서울') label('서울', s, near ? s[1] >= e[1] : true);
      if (e) label(target.label, e, near ? s[1] < e[1] : false);
    } else { const s = dot(...SEOUL, 5, '#1f4b63', '#fff'); if (s) label('서울', s, true); }
  }
  function move(toLon, toLat, ms) {
    cancelAnimationFrame(frame);
    const a = lon0, b = lat0; let d = ((toLon - a + 540) % 360) - 180, start = 0;
    if (still.matches || !ms) { lon0 = toLon; lat0 = toLat; path = 1; draw(); return; }
    path = 0;
    const step = now => {
      start = start || now; const t = Math.min(1, (now - start) / ms), k = t < .5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2;
      lon0 = a + d * k; lat0 = b + (toLat - b) * k; path = Math.max(0, Math.min(1, (t - .35) / .65)); draw();
      if (t < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
  }
  let drag = null;
  canvas.addEventListener('pointerdown', e => { drag = { x: e.clientX, y: e.clientY, lon0, lat0, far: 0 }; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener('pointermove', e => {
    if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.far = Math.max(drag.far, Math.hypot(dx, dy)); if (drag.far < 4) return;
    cancelAnimationFrame(frame); path = 1; lon0 = drag.lon0 - dx * 58 / R; lat0 = Math.max(-70, Math.min(80, drag.lat0 + dy * 58 / R)); draw();
  });
  canvas.addEventListener('pointerup', e => {
    if (drag && drag.far < 5) {
      const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top; let best = null, bd = 20;
      for (const p of pins) if (p.at) { const d = Math.hypot(p.at[0] - x, p.at[1] - y); if (d < bd) { bd = d; best = p; } }
      if (best) onPick(best);
    }
    drag = null;
  });
  canvas.addEventListener('pointercancel', () => { drag = null; });
  new ResizeObserver(draw).observe(canvas); if (document.fonts) document.fonts.ready.then(draw);
  return {
    pins(list) { pins = list; draw(); },
    go(p, ms = 900) {
      if (!p || p.lat == null) { target = null; move(SEOUL[0], 25, ms); return; }
      target = p; const b = vec([p.lon, p.lat]), m = between(b, .5), w = m[2] || 0;      // almost opposite cities: look from the exact middle, so both stay in view
      move(m[0], Math.max(-55, Math.min(62, m[1] * (w > 2.4 ? 1 : w > 1.6 ? .72 : .85))), ms);
    }
  };
}
