// Machines for large flat roofs that the laser scan left bare: rows of cooling units, a large unit, a cooling tower, a stair or machine house, skylights.
//
// All of it is made up. What a roof gets goes by the kind of its building and by chance, so that neighbours differ; about one roof in eight stays bare.
// city() in shapes.js draws the larger ones as plain boxes for afar, tops() in roof-shapes.js hands the same list to roof-things.js for close by: both must call crowd() with the same numbers.
import { SORT } from './roof-models.js';

const chance = (x, y) => { const v = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - Math.floor(v); };
const inside = (X, Y, x, y) => { let on = false; for (let q = 0, m = X.length, e = m - 1; q < m; e = q++) if (Y[q] > y !== Y[e] > y && x < X[q] + (X[e] - X[q]) * (y - Y[q]) / (Y[e] - Y[q])) on = !on; return on; };
const area = (X, Y) => { let a = 0; for (let q = 0, m = X.length; q < m; q++) { const e = (q + 1) % m; a += X[q] * Y[e] - X[e] * Y[q]; } return Math.abs(a) / 200; };
const facing = (X, Y) => { let best = -1, a = 0; for (let q = 0, m = X.length; q < m; q++) { const e = (q + 1) % m, dx = X[e] - X[q], dy = Y[e] - Y[q], d = dx * dx + dy * dy; if (d > best) { best = d; a = Math.atan2(dy, dx); } } return a; };

export const LEAST = 300;   // square metres: smaller roofs get nothing from here
const GREYS = [[150, 150, 146], [128, 130, 128], [168, 164, 152], [104, 108, 106]];
// What stands on a roof by the kind of its walls (facade.js): shares of [row of units, large unit, cooling tower, stair house, skylights], and square metres of roof to one group.
const MIX = { 2: [.40, .28, .12, .12, .08, 110], 3: [.42, .30, .14, .08, .06, 100], 8: [.42, .30, .10, .10, .08, 110], 6: [.24, .16, 0, .10, .50, 140], 4: [.26, .14, 0, .42, .18, 190], 0: [.26, .14, 0, .25, .35, 180], 7: [.22, .10, 0, .22, .46, 170] }, OTHER = [.5, 0, 0, .1, .4, 220];

/** roofs: [{ X, Y, top, flat }] of one building, in steps of 0.1 m. scan: [[x, y, half size]] of what the laser scan found on it. bx, by: the building's place. kind: that of its walls.
 *  Returns [sort, x, y, top, half width, half depth, turn, height in metres, colour] for each made-up thing. */
export function crowd(roofs, scan, bx, by, kind) {
  const out = [], own = chance(bx * .0131, by * .0173); if (own < .12) return out; const mix = MIX[kind] || OTHER;
  for (let r = 0; r < roofs.length; r++) {
    const R = roofs[r], { X, Y } = R; if (!R.flat || R.top < 60) continue; const size = area(X, Y); if (size < LEAST) continue;
    let have = 0; for (const s of scan) if (inside(X, Y, s[0], s[1])) have++;
    const n = Math.min(12, Math.floor(size / mix[5] * (.6 + .8 * chance(own * 91, r + 1)))) - have; if (n <= 0) continue;
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (let q = 0; q < X.length; q++) { x0 = Math.min(x0, X[q]); x1 = Math.max(x1, X[q]); y0 = Math.min(y0, Y[q]); y1 = Math.max(y1, Y[q]); }
    const way = facing(X, Y), taken = scan.map(s => [s[0], s[1], s[2] + 25]), grey = GREYS[Math.floor(chance(own * 7, 3) * GREYS.length)];
    const free = (x, y) => inside(X, Y, x, y) && !roofs.some((o, i) => i !== r && inside(o.X, o.Y, x, y));
    /** Is there room for a box and a walk of 1.5 m around it? */
    const fits = (x, y, w, d, c, s) => { for (const [i, j] of [[-1, -1], [1, -1], [1, 1], [-1, 1], [0, 0], [1, 0], [-1, 0]]) if (!free(x + (w + 15) * i * c - (d + 15) * j * s, y + (w + 15) * i * s + (d + 15) * j * c)) return false; return !taken.some(o => Math.hypot(o[0] - x, o[1] - y) < o[2] + Math.max(w, d)); };
    for (let k = 0, done = 0; k < n * 3 && done < n; k++) {
      const x = x0 + (x1 - x0) * chance(x0 + k * 7.1 + own, y1 + k * 3.7), y = y0 + (y1 - y0) * chance(y0 + k * 5.3, x1 - k * 2.9 + own), a = chance(x * 1.7, y * 2.3), b = chance(y, x), b2 = chance(x * .37, y * .91), turn = way + (b2 < .5 ? 0 : Math.PI / 2), c = Math.cos(turn), s = Math.sin(turn);
      let t = 0, sum = mix[0]; while (a > sum && t < 4) sum += mix[++t]; if (t === 2 && R.top < 300) t = 1;
      const [sort, w, d, h, many] = t === 0 ? [SORT.UNIT, 12 + 4 * b, 9 + 2 * b2, 1.5 + .4 * b, 2 + Math.floor(b2 * 3.99)] : t === 1 ? [SORT.UNIT, 22 + 16 * b, 13 + 6 * b2, 1.7 + .3 * b, 1] : t === 2 ? [SORT.COOLER, 20 + 9 * b, 18 + 6 * b2, 3 + b, 1 + Math.floor(b2 * 1.99)] : t === 3 ? [SORT.HOUSE, 16 + 8 * b, 13 + 4 * b2, 2.7 + .5 * b, 1] : [SORT.SKYLIGHT, kind === 6 ? 20 + 6 * b : 11 + 6 * b, kind === 6 ? 9 : 7.5, .5, 2 + Math.floor(b2 * (kind === 6 ? 4.99 : 2.99))];
      // A row runs across the short side of its boxes.
      const step = d * 2 + (sort === SORT.SKYLIGHT ? 12 : 8), made = [];
      for (let i = 0; i < many; i++) { const o = (i - (many - 1) / 2) * step, px = x - s * o, py = y + c * o; if (!fits(px, py, w, d, c, s)) break; made.push([px, py]); }
      if (made.length < Math.min(many, 2)) continue;
      done++; for (const [px, py] of made) { taken.push([px, py, Math.max(w, d) + (sort === SORT.SKYLIGHT || many > 1 ? 0 : 20)]); out.push([sort, px, py, R.top, w, d, turn, h, sort === SORT.HOUSE ? null : grey]); }
    }
  }
  return out;
}
