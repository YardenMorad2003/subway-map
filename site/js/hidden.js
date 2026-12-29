// What the houses hide from a camera down in the streets, so that it need not be drawn.
//
// lows() turns the roofs of a square into maps of how high everything within a few metres of a place is at least: only where houses stand without a gap is that more than 0.
// From the camera, rays go out over these maps in all directions. For each, a table keeps up to which slope the houses met so far block it. A box is hidden when every ray towards it is
// blocked higher than its top. When in doubt a box counts as seen, so nothing may go missing. Places are the map's x and y in metres, not the scene's.
import { free } from './bytes.js';
const CELL = 2000, RAYS = 1440, TURN = 2 * Math.PI, RINGS = [8, 14, 20, 28, 38, 50, 65, 85, 110, 145, 190, 250, 320, 410, 520, 660, 820, 1040, 1320, 1660], K = RINGS.length, SLACK = 1;   // SLACK: metres the camera may move before the table is worked out again
const LEVELS = [[2.5, 1.25, 250], [5, 2.5, 830], [10, 5, 1700]];   // metres to a step of the map, the metres around a place that it speaks for, and up to which distance rays use it: as they fan out they need a coarser one
const OPEN = /\barch\b/i;   // drawn towers one can look through
export const FINE = 1600, UNIT = 2;   // the raster that lows() reads: steps to a square's side, and metres to a number

/** Where a line at height y crosses an outline, from left to right in CUTS; says how many places there are. */
export let CUTS = new Float64Array(512);
export function crossed(X, Y, y) {
  const m = X.length; let n = 0; if (m > CUTS.length) CUTS = new Float64Array(m * 2);
  for (let q = 0; q < m; q++) { const e = q + 1 === m ? 0 : q + 1, a = Y[q], b = Y[e]; if (a > y !== b > y) { const x = X[q] + (X[e] - X[q]) * (y - a) / (b - a); let i = n++; while (i && CUTS[i - 1] > x) { CUTS[i] = CUTS[i - 1]; i--; } CUTS[i] = x; } } return n;
}
/** Marks a roof on the raster: X, Y in dm from the square's corner, `low` its lowest edge in dm. */
export function fill(fine, X, Y, low) {
  const k = CELL * 10 / FINE, h = Math.min(255, Math.floor(low / UNIT / 10)); if (h < 1) return; let y0 = Infinity, y1 = -Infinity; for (const y of Y) { if (y < y0) y0 = y; if (y > y1) y1 = y; }
  for (let r = Math.max(0, Math.ceil(y0 / k - .5)); r < FINE && (r + .5) * k <= y1; r++) {
    const n = crossed(X, Y, (r + .5) * k), cuts = CUTS;
    for (let i = 0; i + 1 < n; i += 2) { const to = cuts[i + 1]; for (let c = Math.max(0, Math.ceil(cuts[i] / k - .5)), at = r * FINE; c < FINE && (c + .5) * k <= to; c++) if (fine[at + c] < h) fine[at + c] = h; }
  }
}
/** The maps of LEVELS, from a raster. */
export function lows(fine) {
  const out = []; let from = fine, n = FINE;
  for (let level = 0; level < LEVELS.length; level++) {
    const h = n >> 1, half = new Uint8Array(h * h), wide = new Uint8Array(h * h);   // half: the least of the 2 x 2 steps that make a new one; wide: and of one more on each side
    for (let y = 0, at = 0; y < h; y++) for (let x = 0, p = y * 2 * n; x < h; x++, p += 2, at++) {
      let v = from[p]; if (!v) continue; let w = from[p + 1]; if (w < v) v = w; w = from[p + n]; if (w < v) v = w; w = from[p + n + 1]; if (w < v) v = w; if (!v) continue; half[at] = v; if (!x || !y || x === h - 1 || y === h - 1) continue;
      for (let q = p - n - 1; q < p - n + 3; q++) if (from[q] < v) v = from[q]; if (!v) continue; for (let q = p + 2 * n - 1; q < p + 2 * n + 3; q++) if (from[q] < v) v = from[q];
      if ((w = from[p - 1]) < v) v = w; if ((w = from[p + 2]) < v) v = w; if ((w = from[p + n - 1]) < v) v = w; if ((w = from[p + n + 2]) < v) v = w; wide[at] = v;
    }
    out.push(wide); from = half; n = h;
  }
  return out;
}

/** Only those faces of icons.json that solids() looks at, about a third, for phones, where the list has to wait in memory for its turn. */
export function bones(list, v) {
  const out = new Int16Array(v.length); let from = 0, at = 0; const less = list.map(l => { let kept = 0; for (let f = 0; f < l[4]; f++) {
    const n = v[from + 1], a = from + 2, end = a + n * 3; let nx = 0, ny = 0, nz = 0, low = 1e9, top = -1e9;
    for (let p = a, q; p < end; p += 3) { q = p + 3 < end ? p + 3 : a; const z = v[p + 2]; nx += (v[p + 1] - v[q + 1]) * (z + v[q + 2]); ny += (z - v[q + 2]) * (v[p] + v[q]); nz += (v[p] - v[q]) * (v[p + 1] + v[q + 1]); if (z < low) low = z; if (z > top) top = z; }
    if (Math.abs(nz) > .5 * Math.hypot(nx, ny, nz) ? low > 60 : low < 20 && top > 64) { out.set(v.subarray(from, end), at); at += end - from; kept++; } from = end;
  } return [...l.slice(0, 4), kept]; }); return [less, out.slice(0, at)];
}
/** The same for the towers that are drawn one by one (icons.json), which are not among the houses of a square. Solid is what lies between walls that stand on the ground, up to the lowest roof above it; so nobody
 * looks through under a canopy or an overhang. `v`: their faces, see icons() in city-worker.js. For each square with such towers: { i, j, at, high }, places on the map of LEVELS[1] and their numbers. */
export function solids(list, v) {
  const squares = new Map(), F = FINE / 2, S = CELL * 10 / F, N = CELL / LEVELS[1][0], W = F / N, half = W / 2; let from = 0;   // roofs are read again from v below, instead of keeping lists of them: that took phones 100 MB
  for (const [name, ox, oy, , faces] of list) {
    const edges = [], odd = new Map(), start = from; let roofs = 0, x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (let f = 0; f < faces; f++) {
      const n = v[from + 1], a = from + 2; from = a + n * 3; let nx = 0, ny = 0, nz = 0, low = 1e9, top = -1e9;   // read straight from the list: three small functions for every face, and a fresh list of crossings for every row below, came to 700 MB of waste in this one piece of work
      for (let k = 0; k < n; k++) { const p = a + k * 3, q = a + (k + 1) % n * 3, x = v[p], y = v[p + 1], z = v[p + 2], x2 = v[q], y2 = v[q + 1], z2 = v[q + 2]; nx += (y - y2) * (z + z2); ny += (z - z2) * (x + x2); nz += (x - x2) * (y + y2); if (z < low) low = z; if (z > top) top = z; }
      if (Math.abs(nz) > .5 * Math.hypot(nx, ny, nz)) { if (low > 60) roofs++; continue; }
      if (low < 20 && top > 64) for (let k = 0; k < n; k++) { const p = a + k * 3, q = a + (k + 1) % n * 3; if (!(v[p + 2] < 20 && v[q + 2] < 20 && (v[p] !== v[q] || v[p + 1] !== v[q + 1]))) continue;
        const e = [ox * 10 + v[p] / 2, oy * 10 + v[p + 1] / 2, ox * 10 + v[q] / 2, oy * 10 + v[q + 1] / 2]; for (let s = 0; s < 2; s++) { const r = s ? q : p, id = v[r] * 65536 + v[r + 1]; if (!odd.delete(id)) odd.set(id, s ? [e[2], e[3]] : [e[0], e[1]]); } edges.push(e); x0 = Math.min(x0, e[0], e[2]); x1 = Math.max(x1, e[0], e[2]); y0 = Math.min(y0, e[1], e[3]); y1 = Math.max(y1, e[1], e[3]);
      }
    }
    const loose = [...odd.values()]; while (loose.length) { const [x, y] = loose.pop(); let best = -1, near = 40; loose.forEach((q, k) => { const d = Math.hypot(q[0] - x, q[1] - y); if (d < near) { near = d; best = k; } }); if (best < 0) { loose.push(0); break; } edges.push([x, y, ...loose.splice(best, 1)[0]]); }   // a gap of up to 4 m, such as a doorway
    if (loose.length || !roofs || !edges.length || OPEN.test(name)) continue;   // its walls don't close
    const o = { edges: Float64Array.from(edges.flat()), start, faces, ox, oy, x0, y0, x1, y1 };
    for (let i = Math.floor(x0 / CELL / 10); i <= Math.floor(x1 / CELL / 10); i++) for (let j = Math.floor(y0 / CELL / 10); j <= Math.floor(y1 / CELL / 10); j++) { const k = i + '_' + j; let q = squares.get(k); if (!q) squares.set(k, q = { i, j, own: [] }); q.own.push(o); }
  }
  let some = new Float64Array(1024), cuts = new Float64Array(64); const out = [], fine = new Uint8Array(F * F), touched = new Uint8Array(N * N);
  for (const { i, j, own } of squares.values()) {
    fine.fill(0); touched.fill(0); const X0 = i * CELL * 10, Y0 = j * CELL * 10, clip = (a, b) => [Math.max(0, Math.floor(a / S)), Math.min(F - 1, Math.ceil(b / S))];
    for (const o of own) {
      const [c0, c1] = clip(o.x0 - X0, o.x1 - X0), [r0, r1] = clip(o.y0 - Y0, o.y1 - Y0), w = c1 - c0 + 1, foot = new Uint8Array(w * (r1 - r0 + 1)), up = new Uint8Array(foot.length).fill(255);
      const paint = (e, n, put) => { let lo = 1e9, hi = -1e9; for (let k = 1; k < n; k += 2) { if (e[k] < lo) lo = e[k]; if (e[k] > hi) hi = e[k]; } for (let r = Math.max(r0, Math.floor((lo - Y0) / S)); r <= r1 && r * S + Y0 <= hi; r++) { const y = (r + .5) * S + Y0; let m = 0; for (let k = 0; k < n; k += 4) if (e[k + 1] > y !== e[k + 3] > y) { const x = e[k] + (e[k + 2] - e[k]) * (y - e[k + 1]) / (e[k + 3] - e[k + 1]) - X0; if (m === cuts.length) { const more = new Float64Array(m * 2); more.set(cuts); cuts = more; } let i = m++; while (i > 0 && cuts[i - 1] > x) { cuts[i] = cuts[i - 1]; i--; } cuts[i] = x; } for (let k = 0; k + 1 < m; k += 2) for (let c = Math.max(c0, Math.ceil(cuts[k] / S - .5)); c <= c1 && (c + .5) * S <= cuts[k + 1]; c++) put((r - r0) * w + c - c0); } };
      paint(o.edges, o.edges.length, k => { foot[k] = 1; }); let h = 0, at = o.start; const lower = k => { if (h < up[k]) up[k] = h; };
      for (let f = 0; f < o.faces; f++) {
        const n = v[at + 1], a = at + 2, end = a + n * 3; let nx = 0, ny = 0, nz = 0, low = 1e9; at = end; for (let p = a, q; p < end; p += 3) { q = p + 3 < end ? p + 3 : a; nx += (v[p + 1] - v[q + 1]) * (v[p + 2] + v[q + 2]); ny += (v[p + 2] - v[q + 2]) * (v[p] + v[q]); nz += (v[p] - v[q]) * (v[p + 1] + v[q + 1]); if (v[p + 2] < low) low = v[p + 2]; }
        if (low <= 60 || Math.abs(nz) <= .5 * Math.hypot(nx, ny, nz)) continue; if (n * 4 > some.length) some = new Float64Array(n * 8); for (let k = 0; k < n; k++) { const p = a + k * 3, q = a + (k + 1) % n * 3; some[k * 4] = o.ox * 10 + v[p] / 2; some[k * 4 + 1] = o.oy * 10 + v[p + 1] / 2; some[k * 4 + 2] = o.ox * 10 + v[q] / 2; some[k * 4 + 3] = o.oy * 10 + v[q + 1] / 2; }
        h = Math.min(254, Math.floor(low / 20 / UNIT)); paint(some, n * 4, lower);
      }
      for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) { const k = (r - r0) * w + c - c0; if (foot[k] && up[k] < 255 && fine[r * F + c] < up[k]) { fine[r * F + c] = up[k]; touched[Math.floor(r / W) * N + Math.floor(c / W)] = 1; } }
    }
    const at = [], high = []; for (let y = 1; y < N - 1; y++) for (let x = 1; x < N - 1; x++) if (touched[y * N + x]) { let h = 255; for (let r = y * W - half; r < y * W + W + half && h; r++) for (let c = x * W - half; c < x * W + W + half; c++) { const q = fine[r * F + c]; if (q < h) h = q; } if (h) { at.push(y * N + x); high.push(h); } }
    if (at.length) out.push({ i, j, at: new Uint32Array(at), high: new Uint8Array(high) });
  }
  return out;
}
/** The maps of a square with houses from two files, the city's and New Jersey's; the finest one only if both still have it. */
export function both(a, b) { return a && b ? a.map((v, l) => { const w = b[l]; if (!v || !w) return null; for (let i = 0; i < v.length; i++) if (v[i] < w[i]) v[i] = w[i]; free(w); return v; }) : a || b; }
/** Put the towers of solids() into the maps of their square. */
export function raise(maps, own) {
  if (!own || !maps?.[1]) return; const [fine, mid, wide] = maps, n = CELL / LEVELS[1][0], h = n / 2; for (let q = 0; q < own.at.length; q++) { const i = own.at[q], v = own.high[q]; if (mid[i] < v) mid[i] = v; if (fine) { const x = i % n * 2, y = Math.floor(i / n) * 2; for (const k of [y * n * 2 + x, y * n * 2 + x + 1, (y + 1) * n * 2 + x, (y + 1) * n * 2 + x + 1]) if (fine[k] < v) fine[k] = v; } }
  for (let y = 1; y < h - 1; y++) for (let x = 1; x < h - 1; x++) { const k = y * h + x; let v = 255; for (let r = y * 2 - 1; r < y * 2 + 3 && v > wide[k]; r++) for (let c = x * 2 - 1; c < x * 2 + 3; c++) if (mid[r * n + c] < v) v = mid[r * n + c]; if (v > wide[k]) wide[k] = v; }
}

/** The finest map is thrown away when the camera is far off; until it is loaded again, the next one stands in for it. */
function rough(maps, l) { const n = CELL / LEVELS[l][0], from = maps[l + 1], out = new Uint8Array(n * n); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) out[y * n + x] = from[(y >> 1) * (n >> 1) + (x >> 1)]; return maps[l] = out; }

/** For lists of small things (near trees, street things, stoops): a function that says of a place whether houses hide all that stands there up to `top` metres, asked square by square of 16 m with `room` metres around it and remembered in `memo`. Nothing if `cover` doesn't look from the camera at (x, y, h) just now. */
export function behind(cover, memo, x, y, h, room, top) {
  if (!cover?.on || Math.abs(cover.x - x) + Math.abs(cover.y - y) + Math.abs(cover.h - h) > 1) return null; memo.clear();
  return (X, Y) => { const i = Math.floor(X / 16), j = Math.floor(Y / 16), k = i * 8192 + j; let v = memo.get(k); if (v === undefined) memo.set(k, v = cover.box(i * 16 - room, j * 16 - room, i * 16 + 16 + room, j * 16 + 16 + room, top)); return v; };
}
const ROUGH = 3;   // with hills: a house stands level, so its roof may be this much lower or higher than the ground below a place says
export class Hidden {
  constructor() { this.table = new Float32Array(RAYS * K); this.done = new Uint32Array(RAYS); this.turn = 0; this.on = false; this.x = this.y = this.h = 1e9; this.near = []; }
  /** Look around from (x, y), h metres up. `find(i, j)` gives the maps of a square or nothing, `key` changes when there are new ones. */
  look(x, y, h, find, key) {
    if (this.ground) key += ':' + Math.round(this.ground(x, y) * 2);   // hills (hills.js): `ground` says how much higher than the flat map a place shows, which changes with the place looked at
    if (this.key === key && Math.abs(x - this.x) + Math.abs(y - this.y) + Math.abs(h - this.h) < SLACK * .7) return; this.key = key; this.x = x; this.y = y; this.h = h; this.turn++;   // the rays are worked out when a box asks for them
    const i0 = Math.floor(x / CELL) - 1, j0 = Math.floor(y / CELL) - 1, near = this.near; for (let k = 0; k < 9; k++) near[k] = find(i0 + k % 3, j0 + (k / 3 | 0)) || null;
    this.ox = x - i0 * CELL; this.oy = y - j0 * CELL; const own = near[4]; this.on = near.some(v => v) && !(own && LEVELS.some(([s], l) => own[l] && own[l][Math.floor((this.oy - CELL) / s) * (CELL / s) + Math.floor((this.ox - CELL) / s)] * UNIT > h - 1));   // a camera inside a house sees through its walls
  }
  /** Follow one ray over the maps. */
  ray(a) {
    const { near, table } = this, h = this.h + 1, c = Math.cos(a / RAYS * TURN), s = Math.sin(a / RAYS * TURN); let most = -1e9, at = a * K, r = 2, ring = RINGS[0], up = 0, due = 0; const end = at + K, g = this.ground; this.done[a] = this.turn;
    for (let l = 0; l < LEVELS.length; l++) {
      const [step, , until] = LEVELS[l], n = CELL / step, k = 1 / step, gx = c * k, gy = s * k, x = this.ox * k, y = this.oy * k; let map = null, x0 = -1e6, y0 = -1e6;   // x0, y0: where the square of `map` begins, in steps
      for (; r < until && most * r < 150; r += step) {   // a ray that is blocked this high up needs no more
        while (r > ring) { table[at++] = most; ring = at < end ? RINGS[at - a * K] : 1e9; }
        const i = x + gx * r | 0, j = y + gy * r | 0; if (i - x0 >>> 0 >= n || j - y0 >>> 0 >= n) { const p = i / n | 0, q = j / n | 0, maps = near[q * 3 + p]; x0 = p * n; y0 = q * n; map = maps && (maps[l] || rough(maps, l)); }
        if (map) { const m = map[(j - y0) * n + i - x0]; if (m) { if (g && r >= due) { up = g(this.x + c * r, this.y + s * r) - ROUGH; due = r + 12; } const v = m * UNIT + up; if (v > h + most * r) most = (v - h) / r; } }
      }
    }
    while (at < end) table[at++] = most;
  }
  /** Is nothing to be seen of a box, `top` metres high at most? */
  box(x0, y0, x1, y1, top) {
    if (!this.on) return false; if (this.ground) { const g = this.ground, n = Math.max(1, Math.min(6, Math.ceil(Math.max(x1 - x0, y1 - y0) / 80))); let up = -1e9; for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) up = Math.max(up, g(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * j / n)); top += up + ROUGH; } const { x, y, h, table } = this, dx = Math.max(x0 - x, 0, x - x1), dy = Math.max(y0 - y, 0, y - y1), d = Math.sqrt(dx * dx + dy * dy); if (d <= RINGS[0]) return false;
    let ring = K - 1; while (RINGS[ring] > d) ring--; const slope = top > h ? (top - h) / Math.max(d - SLACK, 1) : (top - h) / (Math.hypot(Math.max(x1 - x, x - x0), Math.max(y1 - y, y - y0)) + SLACK), mid = Math.atan2((y0 + y1) / 2 - y, (x0 + x1) / 2 - x); let lo = 0, hi = 0;
    for (let k = 0; k < 4; k++) { let a = Math.atan2((k & 2 ? y1 : y0) - y, (k & 1 ? x1 : x0) - x) - mid; if (a > Math.PI) a -= TURN; else if (a < -Math.PI) a += TURN; if (a < lo) lo = a; if (a > hi) hi = a; }
    const unit = RAYS / TURN; for (let a = Math.round((mid + lo) * unit - .1), end = Math.round((mid + hi) * unit + .1); a <= end; a++) { const k = (a % RAYS + RAYS) % RAYS; if (this.done[k] !== this.turn) this.ray(k); if (table[k * K + ring] < slope) return false; }
    return true;
  }
}
