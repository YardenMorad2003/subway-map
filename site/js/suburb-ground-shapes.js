// The shapes of sports fields, running tracks, pools and the stalls of parking lots in the suburbs (suburb-grounds.js draws them). No three.js here, so that tests can run it.
// Outlines, sports and aisles are OpenStreetMap's (tools/suburbs/grounds.py); the lines of tennis and basketball courts are worked out from outline and sport; fields of grass are left to the photo, islands and their trees are made up.
import earcut from '../vendor/earcut.js';

// dark, as lawns and roofs beside them are in the sun
const COURT = [.08, .2, .25], APRON = [.09, .19, .11], HARD = [.24, .23, .22], TRACK = [.36, .13, .1], WATER = [.09, .33, .47], EDGE = [.5, .49, .46], LINE = [.7, .7, .68], CURB = [.42, .42, .4], BED = [.07, .09, .045], LEAF = [[.045, .085, .04], [.055, .095, .04], [.04, .075, .04]];
const FILL = [null, null, null, null, APRON, HARD, null, null],   /* grass is left to the photo, which has the real lawn and the real infield */ STALL = { wide: 2.7, deep: 5.2, lane: 3.3 }, LOW = .05, MID = .09, HIGH = .13;
const lot = v => { v = Math.abs(Math.sin(v * 12.9898) * 43758.5453); return v - Math.floor(v); };

/** What tools/suburbs/grounds.py packed for a square: areas as [kind, [x, y, ...]] and rows of stalls as [bits, x, y, x, y], in metres from the square's corner. */
export function read(b) {
  let at = 0; const number = () => { let v = 0, m = 1, c; do { c = b[at++]; v += (c & 127) * m; m *= 128; } while (c & 128); return v % 2 ? -(v + 1) / 2 : v / 2; }, areas = [], rows = [];
  for (let n = number(); n > 0; n--) { const kind = b[at++], m = number(), r = [number() / 4, number() / 4]; for (let i = 1; i < m; i++) r.push(r[i * 2 - 2] + number() / 4, r[i * 2 - 1] + number() / 4); areas.push([kind, r]); }
  for (let n = number(); n > 0; n--) { const bits = b[at++], x = number() / 4, y = number() / 4; rows.push([bits, x, y, x + number() / 4, y + number() / 4]); }
  return { areas, rows };
}

/** The narrowest box around an outline: its middle, the unit vector along its long side, half its length and half its width. */
export function box(r) {
  let best = null; const n = r.length / 2;
  for (let i = 0; i < n; i++) {
    const j = (i + 1) % n, dx = r[j * 2] - r[i * 2], dy = r[j * 2 + 1] - r[i * 2 + 1], d = Math.hypot(dx, dy); if (d < .5) continue; const ux = dx / d, uy = dy / d; let a = 1e9, b = -1e9, c = 1e9, e = -1e9;
    for (let k = 0; k < n; k++) { const s = r[k * 2] * ux + r[k * 2 + 1] * uy, t = r[k * 2 + 1] * ux - r[k * 2] * uy; a = Math.min(a, s); b = Math.max(b, s); c = Math.min(c, t); e = Math.max(e, t); }
    const size = (b - a) * (e - c); if (!best || size < best.size) best = { size, ux, uy, a, b, c, e };
  }
  if (!best) return null; let { ux, uy, a, b, c, e } = best; const s = (a + b) / 2, t = (c + e) / 2, x = s * ux - t * uy, y = s * uy + t * ux; let l = (b - a) / 2, w = (e - c) / 2; if (w > l) { [l, w] = [w, l]; [ux, uy] = [-uy, ux]; }
  return { x, y, ux, uy, l, w, size: best.size };
}

/** Everything of one square as corners, directions of light and colours, in lists by quarter of `part` metres. */
export function shapes({ areas, rows }, part = 1000, across = 2) {
  const out = Array.from({ length: across * across }, () => ({ P: [], N: [], C: [], x0: 1e9, x1: -1e9, y0: 1e9, y1: -1e9 })), of = (x, y) => { const q = out[Math.min(across - 1, Math.max(0, Math.floor(x / part))) + across * Math.min(across - 1, Math.max(0, Math.floor(y / part)))]; q.x0 = Math.min(q.x0, x); q.x1 = Math.max(q.x1, x); q.y0 = Math.min(q.y0, y); q.y1 = Math.max(q.y1, y); return q; };
  for (const [kind, r] of areas) {
    const q = of(r[0], r[1]), { P, N, C } = q, put = (x, y, z, rgb, nx = 0, ny = 1, nz = 0) => { P.push(x, z, -y); N.push(nx, ny, -nz); C.push(rgb[0], rgb[1], rgb[2]); }, flat = (ring, z, rgb) => { for (const t of earcut(ring)) put(ring[t * 2], ring[t * 2 + 1], z, rgb); };
    const f = box(r); if (!f) continue; const { x, y, ux, uy, l, w } = f, vx = -uy, vy = ux, full = Math.abs(f.size - area(r)) < .2 * f.size;   // full: the outline is about a rectangle
    const at = (s, t) => [x + ux * s + vx * t, y + uy * s + vy * t], quad = (a, b, c, d, z, rgb) => { for (const p of [a, b, c, a, c, d]) put(p[0], p[1], z, rgb); };
    const line = (s0, t0, s1, t1, wide = .22, z = MID, rgb = LINE) => { const d = Math.hypot(s1 - s0, t1 - t0) || 1, ps = -(t1 - t0) / d * wide / 2, pt = (s1 - s0) / d * wide / 2; quad(at(s0 - ps, t0 - pt), at(s1 - ps, t1 - pt), at(s1 + ps, t1 + pt), at(s0 + ps, t0 + pt), z, rgb); };
    const rect = (s0, t0, s1, t1, wide) => { line(s0, t0, s1, t0, wide); line(s1, t0, s1, t1, wide); line(s1, t1, s0, t1, wide); line(s0, t1, s0, t0, wide); }, ring = (s, t, rad, wide, from = 0, to = 2 * Math.PI) => { const n = Math.max(6, Math.round(14 * (to - from) / 2 / Math.PI)); for (let i = 0; i < n; i++) { const a = from + (to - from) * i / n, b = from + (to - from) * (i + 1) / n; line(s + rad * Math.cos(a), t + rad * Math.sin(a), s + rad * Math.cos(b), t + rad * Math.sin(b), wide); } };
    if (kind === 6) {   // a running track: a band along the outline, which volunteers draw down its middle
      const n = r.length / 2, half = 4.4, side = k => { const a = (k - 1 + n) % n, b = (k + 1) % n; let dx = r[b * 2] - r[a * 2], dy = r[b * 2 + 1] - r[a * 2 + 1]; const d = Math.hypot(dx, dy) || 1; return [-dy / d, dx / d]; };
      for (let k = 0; k < n; k++) { const j = (k + 1) % n, [ax, ay] = side(k), [bx, by] = side(j), p = [r[k * 2], r[k * 2 + 1]], o = [r[j * 2], r[j * 2 + 1]]; quad([p[0] - ax * half, p[1] - ay * half], [o[0] - bx * half, o[1] - by * half], [o[0] + bx * half, o[1] + by * half], [p[0] + ax * half, p[1] + ay * half], LOW + .01, TRACK); for (const t of [-half + .15, -1.5, 1.5, half - .15]) quad([p[0] + ax * (t - .1), p[1] + ay * (t - .1)], [o[0] + bx * (t - .1), o[1] + by * (t - .1)], [o[0] + bx * (t + .1), o[1] + by * (t + .1)], [p[0] + ax * (t + .1), p[1] + ay * (t + .1)], MID, LINE); }
      continue;
    }
    if (kind === 7) {   // a pool: water with an edge of stone around it
      const n = r.length / 2, wide = [], m = [0, 0]; for (let k = 0; k < n; k++) { m[0] += r[k * 2] / n; m[1] += r[k * 2 + 1] / n; }
      for (let k = 0; k < n; k++) { const a = (k - 1 + n) % n, b = (k + 1) % n, dx = r[b * 2] - r[a * 2], dy = r[b * 2 + 1] - r[a * 2 + 1], d = Math.hypot(dx, dy) || 1; wide.push(r[k * 2] + dy / d * .8, r[k * 2 + 1] - dx / d * .8); }   // outlines run against the clock, so this is outwards
      flat(wide, LOW, EDGE); flat(r, MID, WATER); continue;
    }
    if (kind < 4) continue;   // fields of grass: the photo has the real lawn and the real lines, and drawn lines beside them look doubled
    if (FILL[kind]) flat(r, LOW, FILL[kind]);
    if (!full) continue;
    if (kind === 4) { const many = Math.max(1, Math.round(w / 9)), pitch = 2 * w / many, L = Math.min(11.885, l - 2), W = Math.min(5.485, pitch / 2 - 1.2), S = W * .75; for (let c = 0; c < many; c++) { const t = -w + pitch * (c + .5); quad(at(-L, t - W), at(L, t - W), at(L, t + W), at(-L, t + W), LOW + .02, COURT); for (const p of [[-L, t - W, L, t - W], [L, t - W, L, t + W], [L, t + W, -L, t + W], [-L, t + W, -L, t - W], [-L, t - S, L, t - S], [-L, t + S, L, t + S], [-L * .54, t - S, -L * .54, t + S], [L * .54, t - S, L * .54, t + S], [-L * .54, t, L * .54, t], [0, t - W - .6, 0, t + W + .6]]) line(...p, .16); } }
    else if (kind === 5 && l > 8) { const L = Math.min(14, l - .8), W = Math.min(7.5, w - .8); rect(-L, -W, L, W, .16); line(0, -W, 0, W, .16); ring(0, 0, Math.min(1.8, W * .4), .16); for (const e of [-1, 1]) { rect(e * L, -2.45, e * (L - 5.8), 2.45, .16); ring(e * (L - 5.8), 0, 1.8, .16, e > 0 ? Math.PI / 2 : -Math.PI / 2, e > 0 ? Math.PI * 1.5 : Math.PI / 2); } }
  }
  for (const [bits, ax, ay, bx, by] of rows) {
    const q = of(ax, ay), { P, N, C } = q, d = Math.hypot(bx - ax, by - ay) || 1, ux = (bx - ax) / d, uy = (by - ay) / d, n = Math.round(d / STALL.wide), put = (p, rgb, nx = 0, ny = 1, nz = 0) => { P.push(p[0], p[2], -p[1]); N.push(nx, ny, -nz); C.push(rgb[0], rgb[1], rgb[2]); };
    for (const [bit, sign] of [[1, 1], [2, -1]]) {
      if (!(bits & bit)) continue; const vx = -uy * sign, vy = ux * sign, at = (s, t, z) => [ax + ux * s + vx * t, ay + uy * s + vy * t, z], quad = (a, b, c, e, rgb) => { for (const p of sign > 0 ? [a, b, c, a, c, e] : [a, c, b, a, e, c]) put(p, rgb); };
      const first = bits & 4 ? 1 : 0, last = n - (bits & 8 ? 1 : 0); for (let k = first; k <= last; k++) quad(at(k * STALL.wide - .09, STALL.lane, MID), at(k * STALL.wide + .09, STALL.lane, MID), at(k * STALL.wide + .09, STALL.lane + STALL.deep, MID), at(k * STALL.wide - .09, STALL.lane + STALL.deep, MID), LINE);
      for (const [has, s0] of [[bits & 4, 0], [bits & 8, (n - 1) * STALL.wide]]) {   // an island in place of the last stall: a curb, a bed and a shrub
        if (!has || lot(ax * 3.1 + ay * 7.3 + s0 + sign) >= .5) continue; const s1 = s0 + STALL.wide, t0 = STALL.lane + .2, t1 = STALL.lane + STALL.deep, seed = lot(ax * 3.1 + ay * 7.3 + s0 + sign), wall = (a, b, nx, nz) => { const p = at(...a, 0), o = at(...b, 0), p1 = [p[0], p[1], .15], o1 = [o[0], o[1], .15]; for (const c of [p, o, o1, p, o1, p1]) put(c, CURB, nx, .4, nz); };
        wall([s0, t0], [s1, t0], -vx, -vy); wall([s1, t0], [s1, t1], ux, uy); wall([s1, t1], [s0, t1], vx, vy); wall([s0, t1], [s0, t0], -ux, -uy); quad(at(s0, t0, .15), at(s1, t0, .15), at(s1, t1, .15), at(s0, t1, .15), CURB); quad(at(s0 + .25, t0 + .25, .16), at(s1 - .25, t0 + .25, .16), at(s1 - .25, t1 - .25, .16), at(s0 + .25, t1 - .25, .16), BED);
        { const [cx, cy] = at((s0 + s1) / 2, (t0 + t1) / 2, 0), rad = .9 + .5 * seed, top = .9 + .6 * seed, leaf = LEAF[Math.floor(seed * 97) % 3];   // a shrub, low and round
          for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3, b = a + Math.PI / 3, nx = Math.cos(a + Math.PI / 6), nz = Math.sin(a + Math.PI / 6); for (const p of [[cx + rad * Math.cos(a), cy + rad * Math.sin(a), .16], [cx + rad * Math.cos(b), cy + rad * Math.sin(b), .16], [cx, cy, top]]) put(p, leaf, nx * .45, .8, nz * .45); } }
      }
    }
  }
  return out;
}

function area(r) { let s = 0; for (let i = 0, n = r.length; i < n; i += 2) s += r[i] * r[(i + 3) % n] - r[(i + 2) % n] * r[i + 1]; return s / 2; }
