// What lies where in a square of the city, for tools that set things into its streets: roads, buildings, crosswalks and curbs, read from site/data as the page draws them.
import fs from 'fs'; import zlib from 'zlib'; import { FACE, LADDER, LINES, ROAD, ZEBRA, streets } from '../../site/js/street-shapes.js'; import { city, felled, read } from '../../site/js/shapes.js';
export const CELL = 2000, KX = 84478, KY = 111049, LON = -73.95, LAT = 40.73, IN_ROAD = 1, IN_HOUSE = 2, ON_WALK = 4;
const PX = .4, N = CELL / PX, G = 25, { floor, ceil, min, max, hypot, abs, cos, sin, atan2, PI } = Math;
export const site = new URL('../../site/data/', import.meta.url).pathname, raw = s => new Uint8Array(zlib.inflateRawSync(Buffer.from(s, 'base64'))), deflate = b => zlib.deflateRawSync(b, { level: 9 }).toString('base64'), json = f => JSON.parse(fs.readFileSync(f)), flat = (lon, lat) => [(+lon - LON) * KX, (+lat - LAT) * KY];
export const chance = (x, y) => { const v = sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - floor(v); };
const open = (dir, k, n) => { const [i, j] = k.split('_').map(Number), f = `${dir}/${floor(i / n)}_${floor(j / n)}.json`; if (open[dir]?.f !== f) open[dir] = { f, v: fs.existsSync(site + f) ? json(site + f) : {} }; return open[dir].v[k]; };
function fill(map, v, ax, ay, bx, by, cx, cy) {
  const y0 = max(0, ceil(min(ay, by, cy) / PX - .5)), y1 = min(N - 1, floor(max(ay, by, cy) / PX - .5));
  for (let y = y0; y <= y1; y++) { const Y = (y + .5) * PX; let lo = 1e9, hi = -1e9; for (const [px, py, qx, qy] of [[ax, ay, bx, by], [bx, by, cx, cy], [cx, cy, ax, ay]]) if (py > Y !== qy > Y) { const x = px + (qx - px) * (Y - py) / (qy - py); lo = min(lo, x); hi = max(hi, x); } for (let x = max(0, ceil(lo / PX - .5)), e = min(N - 1, floor(hi / PX - .5)); x <= e; x++) map[y * N + x] |= v; }
}

/** Everything about one square, places in metres from its corner; null where the city has no streets. */
export function ground(k) {
  const text = open('g', k, 3); if (!text) return null; const map = new Uint8Array(N * N), s = streets(raw(text)), P = s.position, A = s.about, I = s.index, net = new Map(), walls = new Map(), taken = new Map(), things = [];
  for (let t = 0; t < I.length; t += 3) { const [a, b, c] = [I[t], I[t + 1], I[t + 2]]; if (A[a * 4] === ROAD) fill(map, IN_ROAD, P[a * 3], -P[a * 3 + 2], P[b * 3], -P[b * 3 + 2], P[c * 3], -P[c * 3 + 2]); }
  const add = (m, e) => { let last; for (let f = 0, n = ceil(e[4] / 12) || 1; f <= n; f++) { const q = floor((e[0] + e[2] * e[4] * f / n) / G) * 1000 + floor((e[1] + e[3] * e[4] * f / n) / G); if (q !== last) { (m.get(q) || m.set(q, []).get(q)).push(e); last = q; } } };
  for (let v = 0; v < A.length / 4; v++) if (A[v * 4] === FACE) { const x = P[v * 3], y = -P[v * 3 + 2], x2 = P[v * 3 + 3], y2 = -P[v * 3 + 5], l = hypot(x2 - x, y2 - y); v += 3; if (l >= .3) add(net, [x, y, (x2 - x) / l, (y2 - y) / l, l]); }
  const d = open('d', k, 3); if (d) for (const g of Object.values(city(read(raw(d)), [[196, 188, 176, 0]], CELL))) {
    const p = g.position, q = g.index; if (p && q) for (let t = 0; t < q.length; t += 3) {
      const [a, b, c] = [q[t] * 3, q[t + 1] * 3, q[t + 2] * 3]; if (max(p[a + 1], p[b + 1], p[c + 1]) > 3) fill(map, IN_HOUSE, p[a], -p[a + 2], p[b], -p[b + 2], p[c], -p[c + 2]);
      const low = [a, b, c].filter(o => p[o + 1] < 1); if (low.length === 2 && max(p[a + 1], p[b + 1], p[c + 1]) > 2.3) {   // the foot of a wall; which side is outside is seen from the map
        const [o, e] = low, x = p[o], y = -p[o + 2], x2 = p[e], y2 = -p[e + 2], l = hypot(x2 - x, y2 - y); if (l > 1.2) add(walls, [x, y, (x2 - x) / l, (y2 - y) / l, l]); }
    } }
  for (let q = 0; q < s.place.length; q += 4) if ([ZEBRA, LINES, LADDER].includes(s.sort[q])) { const [x, y, turn, long] = s.place.slice(q, q + 4), w = s.sort[q + 1] / 2 + .4, c = cos(turn), n = sin(turn), l = long / 2, p = (a, b) => [x + c * a - n * b, y + n * a + c * b]; fill(map, ON_WALK, ...p(-l, -w), ...p(l, -w), ...p(l, w)); fill(map, ON_WALK, ...p(-l, -w), ...p(l, w), ...p(-l, w)); }
  const see = (x, y) => x < 0 || y < 0 || x >= CELL || y >= CELL ? IN_HOUSE : map[floor(y / PX) * N + floor(x / PX)], hold = (x, y, r) => { const q = floor(x / 6) * 1000 + floor(y / 6); (taken.get(q) || taken.set(q, []).get(q)).push([x, y, r]); };
  const clear = (x, y, r) => { const n = ceil((r + 3) / 6); for (let a = -n; a <= n; a++) for (let b = -n; b <= n; b++) for (const [u, v, w] of taken.get((floor(x / 6) + a) * 1000 + floor(y / 6) + b) || []) if (hypot(u - x, v - y) < r + w) return false; return true; };
  const nearest = (m, x, y, far, least, test) => { let best = far, got = null; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const e of m.get((floor(x / G) + a) * 1000 + floor(y / G) + b) || []) { if (e[4] < least || test && !test(e)) continue; const t = max(0, min(e[4], (x - e[0]) * e[2] + (y - e[1]) * e[3])), px = e[0] + e[2] * t, py = e[1] + e[3] * t, h = hypot(px - x, py - y); if (h < best) { best = h; got = [px, py, e[2], e[3], e[3], -e[2], t, e[4]]; } } return got; };
  // What stands there already: 8 bytes a record (pack.py), trees, and the lamps and parked cars that the page works out itself.
  const o = open('o', k, 3), b = o ? raw(o) : new Uint8Array(0), n = b.length / 8, two = (q, c) => (b[n * c + q] | b[n * (c + 1) + q] << 8) / 65536 * CELL; for (let q = 0; q < n; q++) things.push([b[q], two(q, 2), two(q, 4), b[n * 6 + q] / 128 * PI, b[n + q]]);
  const wood = open('t', k, 6); if (wood) { const t = felled(raw(wood)); for (let q = 0; q < t.n; q++) hold(t.x[q] / 4096 * CELL, t.y[q] / 4096 * CELL, .45); } const cars = []; for (let q = 0; q < s.along.length; q += 5) if (s.along[q] === 0) hold(s.along[q + 1], s.along[q + 2], .35); else if (s.along[q] > 8 && s.along[q] < 14) cars.push([s.along[q + 1], s.along[q + 2]]);
  return { see, hold, clear, things, cars, free: (x, y, r) => see(x, y) === 0 && [[r, 0], [-r, 0], [0, r], [0, -r]].every(([a, b]) => !(see(x + a, y + b) & 3)),
    /** The nearest curb: x, y of the place on it, the way along it, the way off the road, how far along that piece, and its length. */ curb: (x, y, far = 16, least = 0) => nearest(net, x, y, far, least),
    /** The nearest wall of a house, in the same form; the third pair of numbers leads away from the house. */ wall: (x, y, far = 15) => { const w = nearest(walls, x, y, far, 1.6); if (!w) return null; const q = (f) => see(w[0] + w[4] * f, w[1] + w[5] * f) & IN_HOUSE, mid = w[7] / 2 - w[6]; w[0] += w[2] * mid * .5; w[1] += w[3] * mid * .5; if (q(1) && !q(-1)) { w[4] *= -1; w[5] *= -1; } else if (q(1) || !q(-1)) return null; return w; } };
}
