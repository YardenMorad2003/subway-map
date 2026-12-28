// What the houses hide from a camera down in the streets, so that it need not be drawn.
//
// lows() turns the roofs of a square into maps of how high everything within a few metres of a place is at least: only where houses stand without a gap is that more than 0.
// From the camera, rays go out over these maps in all directions. For each, a table keeps up to which slope the houses met so far block it. A box is hidden when every ray towards it is
// blocked higher than its top. When in doubt a box counts as seen, so nothing may go missing. Places are the map's x and y in metres, not the scene's.
const CELL = 2000, RAYS = 1440, TURN = 2 * Math.PI, RINGS = [8, 14, 20, 28, 38, 50, 65, 85, 110, 145, 190, 250, 320, 410, 520, 660, 820, 1040, 1320, 1660], K = RINGS.length, SLACK = 1;   // SLACK: metres the camera may move before the table is worked out again
const LEVELS = [[2.5, 1.25, 250], [5, 2.5, 830], [10, 5, 1700]];   // metres to a step of the map, the metres around a place that it speaks for, and up to which distance rays use it: as they fan out they need a coarser one
const OPEN = /\barch\b/i;   // drawn towers one can look through
export const FINE = 1600, UNIT = 2;   // the raster that lows() reads: steps to a square's side, and metres to a number

/** Marks a roof on the raster: X, Y in dm from the square's corner, `low` its lowest edge in dm. */
export function fill(fine, X, Y, low) {
  const m = X.length, k = CELL * 10 / FINE, h = Math.min(255, Math.floor(low / UNIT / 10)); if (h < 1) return; let y0 = Infinity, y1 = -Infinity; for (const y of Y) { if (y < y0) y0 = y; if (y > y1) y1 = y; } const cuts = [];
  for (let r = Math.max(0, Math.ceil(y0 / k - .5)); r < FINE && (r + .5) * k <= y1; r++) {
    const y = (r + .5) * k; cuts.length = 0; for (let q = 0; q < m; q++) { const e = q + 1 === m ? 0 : q + 1; if (Y[q] > y !== Y[e] > y) cuts.push(X[q] + (X[e] - X[q]) * (y - Y[q]) / (Y[e] - Y[q])); } if (cuts.length > 2) cuts.sort((a, b) => a - b);
    for (let i = 0; i + 1 < cuts.length; i += 2) for (let c = Math.max(0, Math.ceil(cuts[i] / k - .5)), at = r * FINE; c < FINE && (c + .5) * k <= cuts[i + 1]; c++) if (fine[at + c] < h) fine[at + c] = h;
  }
}
/** The maps of LEVELS, from a raster. */
export function lows(fine) {
  const out = []; let from = fine, n = FINE;
  for (let level = 0; level < LEVELS.length; level++) {
    const h = n >> 1, rows = new Uint8Array(n * h), wide = new Uint8Array(h * h);   // the least of 4 x 4 steps: the 2 x 2 of the new step, and one more on each side
    for (let y = 0; y < n; y++) for (let x = 1, at = y * n + 1; x < h - 1; x++) { const p = at + x * 2 - 2; rows[y * h + x] = Math.min(from[p], from[p + 1], from[p + 2], from[p + 3]); }
    for (let y = 1; y < h - 1; y++) for (let x = 1, p = (y * 2 - 1) * h; x < h - 1; x++) wide[y * h + x] = Math.min(rows[p + x], rows[p + h + x], rows[p + 2 * h + x], rows[p + 3 * h + x]);
    out.push(wide); if (level === LEVELS.length - 1) break;
    const half = new Uint8Array(h * h); for (let y = 0; y < h; y++) for (let x = 0; x < h; x++) { const p = y * 2 * n + x * 2; half[y * h + x] = Math.min(from[p], from[p + 1], from[p + n], from[p + n + 1]); } from = half; n = h;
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
  const squares = new Map(), F = FINE / 2, S = CELL * 10 / F, N = CELL / LEVELS[1][0], W = F / N, half = W / 2; let from = 0;
  for (const [name, ox, oy, , faces] of list) {
    const edges = [], roofs = [], odd = new Map(); let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (let f = 0; f < faces; f++) {
      const n = v[from + 1], a = from + 2, X = k => v[a + k % n * 3], Y = k => v[a + k % n * 3 + 1], Z = k => v[a + k % n * 3 + 2]; from = a + n * 3; let nx = 0, ny = 0, nz = 0, low = 1e9, top = -1e9;
      for (let k = 0; k < n; k++) { nx += (Y(k) - Y(k + 1)) * (Z(k) + Z(k + 1)); ny += (Z(k) - Z(k + 1)) * (X(k) + X(k + 1)); nz += (X(k) - X(k + 1)) * (Y(k) + Y(k + 1)); low = Math.min(low, Z(k)); top = Math.max(top, Z(k)); }
      if (Math.abs(nz) > .5 * Math.hypot(nx, ny, nz)) { if (low > 60) roofs.push([Array.from({ length: n }, (_, k) => ox * 10 + X(k) / 2), Array.from({ length: n }, (_, k) => oy * 10 + Y(k) / 2), low / 20]); continue; }
      if (low < 20 && top > 64) for (let k = 0; k < n; k++) if (Z(k) < 20 && Z(k + 1) < 20 && (X(k) !== X(k + 1) || Y(k) !== Y(k + 1))) {
        const e = [ox * 10 + X(k) / 2, oy * 10 + Y(k) / 2, ox * 10 + X(k + 1) / 2, oy * 10 + Y(k + 1) / 2]; for (const q of [k, k + 1]) { const id = X(q) * 65536 + Y(q); if (!odd.delete(id)) odd.set(id, q === k ? [e[0], e[1]] : [e[2], e[3]]); } edges.push(e); x0 = Math.min(x0, e[0], e[2]); x1 = Math.max(x1, e[0], e[2]); y0 = Math.min(y0, e[1], e[3]); y1 = Math.max(y1, e[1], e[3]);
      }
    }
    const loose = [...odd.values()]; while (loose.length) { const [x, y] = loose.pop(); let best = -1, near = 40; loose.forEach((q, k) => { const d = Math.hypot(q[0] - x, q[1] - y); if (d < near) { near = d; best = k; } }); if (best < 0) { loose.push(0); break; } edges.push([x, y, ...loose.splice(best, 1)[0]]); }   // a gap of up to 4 m, such as a doorway
    if (loose.length || !roofs.length || !edges.length || OPEN.test(name)) continue;   // its walls don't close
    for (let i = Math.floor(x0 / CELL / 10); i <= Math.floor(x1 / CELL / 10); i++) for (let j = Math.floor(y0 / CELL / 10); j <= Math.floor(y1 / CELL / 10); j++) { const k = i + '_' + j; let q = squares.get(k); if (!q) squares.set(k, q = { i, j, own: [] }); q.own.push({ edges, roofs, x0, y0, x1, y1 }); }
  }
  const out = [], fine = new Uint8Array(F * F), touched = new Uint8Array(N * N);
  for (const { i, j, own } of squares.values()) {
    fine.fill(0); touched.fill(0); const X0 = i * CELL * 10, Y0 = j * CELL * 10, clip = (a, b) => [Math.max(0, Math.floor(a / S)), Math.min(F - 1, Math.ceil(b / S))];
    for (const o of own) {
      const [c0, c1] = clip(o.x0 - X0, o.x1 - X0), [r0, r1] = clip(o.y0 - Y0, o.y1 - Y0), w = c1 - c0 + 1, foot = new Uint8Array(w * (r1 - r0 + 1)), up = new Uint8Array(foot.length).fill(255);
      const paint = (edges, put) => { let lo = 1e9, hi = -1e9; for (const e of edges) { lo = Math.min(lo, e[1], e[3]); hi = Math.max(hi, e[1], e[3]); } for (let r = Math.max(r0, Math.floor((lo - Y0) / S)); r <= r1 && r * S + Y0 <= hi; r++) { const y = (r + .5) * S + Y0, cuts = []; for (const [ax, ay, bx, by] of edges) if (ay > y !== by > y) cuts.push(ax + (bx - ax) * (y - ay) / (by - ay) - X0); cuts.sort((a, b) => a - b); for (let k = 0; k + 1 < cuts.length; k += 2) for (let c = Math.max(c0, Math.ceil(cuts[k] / S - .5)); c <= c1 && (c + .5) * S <= cuts[k + 1]; c++) put((r - r0) * w + c - c0); } };
      paint(o.edges, k => { foot[k] = 1; }); for (const [X, Y, low] of o.roofs) { const h = Math.min(254, Math.floor(low / UNIT)); paint(X.map((x, k) => { const e = (k + 1) % X.length; return [x, Y[k], X[e], Y[e]]; }), k => { if (h < up[k]) up[k] = h; }); }
      for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) { const k = (r - r0) * w + c - c0; if (foot[k] && up[k] < 255 && fine[r * F + c] < up[k]) { fine[r * F + c] = up[k]; touched[Math.floor(r / W) * N + Math.floor(c / W)] = 1; } }
    }
    const at = [], high = []; for (let y = 1; y < N - 1; y++) for (let x = 1; x < N - 1; x++) if (touched[y * N + x]) { let h = 255; for (let r = y * W - half; r < y * W + W + half && h; r++) for (let c = x * W - half; c < x * W + W + half; c++) { const q = fine[r * F + c]; if (q < h) h = q; } if (h) { at.push(y * N + x); high.push(h); } }
    if (at.length) out.push({ i, j, at: new Uint32Array(at), high: new Uint8Array(high) });
  }
  return out;
}
/** Put the towers of solids() into the maps of their square. */
export function raise(maps, own) {
  if (!own || !maps?.[1]) return; const [fine, mid, wide] = maps, n = CELL / LEVELS[1][0], h = n / 2; for (let q = 0; q < own.at.length; q++) { const i = own.at[q], v = own.high[q]; if (mid[i] < v) mid[i] = v; if (fine) { const x = i % n * 2, y = Math.floor(i / n) * 2; for (const k of [y * n * 2 + x, y * n * 2 + x + 1, (y + 1) * n * 2 + x, (y + 1) * n * 2 + x + 1]) if (fine[k] < v) fine[k] = v; } }
  for (let y = 1; y < h - 1; y++) for (let x = 1; x < h - 1; x++) { const k = y * h + x; let v = 255; for (let r = y * 2 - 1; r < y * 2 + 3 && v > wide[k]; r++) for (let c = x * 2 - 1; c < x * 2 + 3; c++) if (mid[r * n + c] < v) v = mid[r * n + c]; if (v > wide[k]) wide[k] = v; }
}

/** The finest map is thrown away when the camera is far off; until it is loaded again, the next one stands in for it. */
function rough(maps, l) { const n = CELL / LEVELS[l][0], from = maps[l + 1], out = new Uint8Array(n * n); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) out[y * n + x] = from[(y >> 1) * (n >> 1) + (x >> 1)]; return maps[l] = out; }

export class Hidden {
  constructor() { this.table = new Float32Array(RAYS * K); this.done = new Uint32Array(RAYS); this.turn = 0; this.on = false; this.x = this.y = this.h = 1e9; this.near = []; }
  /** Look around from (x, y), h metres up. `find(i, j)` gives the maps of a square or nothing, `key` changes when there are new ones. */
  look(x, y, h, find, key) {
    if (this.key === key && Math.abs(x - this.x) + Math.abs(y - this.y) + Math.abs(h - this.h) < SLACK * .7) return; this.key = key; this.x = x; this.y = y; this.h = h; this.turn++;   // the rays are worked out when a box asks for them
    const i0 = Math.floor(x / CELL) - 1, j0 = Math.floor(y / CELL) - 1, near = this.near; for (let k = 0; k < 9; k++) near[k] = find(i0 + k % 3, j0 + (k / 3 | 0)) || null;
    this.ox = x - i0 * CELL; this.oy = y - j0 * CELL; const own = near[4]; this.on = near.some(v => v) && !(own && LEVELS.some(([s], l) => own[l] && own[l][Math.floor((this.oy - CELL) / s) * (CELL / s) + Math.floor((this.ox - CELL) / s)] * UNIT > h - 1));   // a camera inside a house sees through its walls
  }
  /** Follow one ray over the maps. */
  ray(a) {
    const { near, table } = this, h = this.h + 1, c = Math.cos(a / RAYS * TURN), s = Math.sin(a / RAYS * TURN); let most = -1e9, at = a * K, r = 2, ring = RINGS[0]; const end = at + K; this.done[a] = this.turn;
    for (let l = 0; l < LEVELS.length; l++) {
      const [step, , until] = LEVELS[l], n = CELL / step, k = 1 / step, gx = c * k, gy = s * k, x = this.ox * k, y = this.oy * k; let map = null, x0 = -1e6, y0 = -1e6;   // x0, y0: where the square of `map` begins, in steps
      for (; r < until && most * r < 150; r += step) {   // a ray that is blocked this high up needs no more
        while (r > ring) { table[at++] = most; ring = at < end ? RINGS[at - a * K] : 1e9; }
        const i = x + gx * r | 0, j = y + gy * r | 0; if (i - x0 >>> 0 >= n || j - y0 >>> 0 >= n) { const p = i / n | 0, q = j / n | 0, maps = near[q * 3 + p]; x0 = p * n; y0 = q * n; map = maps && (maps[l] || rough(maps, l)); }
        if (map) { const v = map[(j - y0) * n + i - x0] * UNIT; if (v > h + most * r && v) most = (v - h) / r; }
      }
    }
    while (at < end) table[at++] = most;
  }
  /** Is nothing to be seen of a box, `top` metres high at most? */
  box(x0, y0, x1, y1, top) {
    if (!this.on) return false; const { x, y, h, table } = this, dx = Math.max(x0 - x, 0, x - x1), dy = Math.max(y0 - y, 0, y - y1), d = Math.sqrt(dx * dx + dy * dy); if (d <= RINGS[0]) return false;
    let ring = K - 1; while (RINGS[ring] > d) ring--; const slope = top > h ? (top - h) / Math.max(d - SLACK, 1) : (top - h) / (Math.hypot(Math.max(x1 - x, x - x0), Math.max(y1 - y, y - y0)) + SLACK), mid = Math.atan2((y0 + y1) / 2 - y, (x0 + x1) / 2 - x); let lo = 0, hi = 0;
    for (let k = 0; k < 4; k++) { let a = Math.atan2((k & 2 ? y1 : y0) - y, (k & 1 ? x1 : x0) - x) - mid; if (a > Math.PI) a -= TURN; else if (a < -Math.PI) a += TURN; if (a < lo) lo = a; if (a > hi) hi = a; }
    const unit = RAYS / TURN; for (let a = Math.round((mid + lo) * unit - .1), end = Math.round((mid + hi) * unit + .1); a <= end; a++) { const k = (a % RAYS + RAYS) % RAYS; if (this.done[k] !== this.turn) this.ray(k); if (table[k * K + ring] < slope) return false; }
    return true;
  }
}
