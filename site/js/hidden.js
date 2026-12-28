// What the houses hide from a camera down in the streets, so that it need not be drawn.
//
// lows() turns the roofs of a square into maps of how high everything within a few metres of a place is at least: only where houses stand without a gap is that more than 0.
// From the camera, rays go out over these maps in all directions. For each, a table keeps up to which slope the houses met so far block it. A box is hidden when every ray towards it is
// blocked higher than its top. When in doubt a box counts as seen, so nothing may go missing. Places are the map's x and y in metres, not the scene's.
const CELL = 2000, RAYS = 1440, TURN = 2 * Math.PI, RINGS = [8, 14, 20, 28, 38, 50, 65, 85, 110, 145, 190, 250, 320, 410, 520, 660, 820], K = RINGS.length, SLACK = 1;   // SLACK: metres the camera may move before the table is worked out again
const LEVELS = [[2.5, 1.25, 250], [5, 2.5, 830]];   // metres to a step of the map, the metres around a place that it speaks for, and up to which distance rays use it: as they fan out they need a coarser one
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
