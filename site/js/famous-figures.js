// The carved figures of famous buildings: the lions of the library, Mercury over Grand Central, eagles, robed women. tools/famous/figures.py sculpts and packs them.
import { columns, unzip } from './shapes.js';

const FINE = 32, EVEN = 16, LIGHT = 20;

/** One level (0 = fine, 1 = coarse) of an entry of site/data/figures.json. Places are in metres: x to the right of who stands in front of it, y to the back, z up, nought in the middle of its foot.
 *  Triangles run against the clock seen from outside. `open` tells how much of the sky a corner sees, 0 to 1. */
export async function figure(entry, level = 0) {
  const { n, t, data } = entry.levels[Math.min(level, entry.levels.length - 1)], b = await unzip(data), ops = b[0] | b[1] << 8, many = b[2] | b[3] << 8, c = columns(b, 4), op = c.one(ops), far = c.signed(many), step = c.signed(n * 3), tilt = c.one(n * 2), light = c.one(n);
  const q = new Int32Array(n * 3), index = new Uint16Array(t * 3), after = new Map(), before = new Map(), wait = new Set(), stack = [], key = (a, b) => a * 65536 + b; let corners = 0, laid = 0, k = 0, f = 0;
  const fresh = (a, b, d) => { for (let i = 0; i < 3; i++) q[corners * 3 + i] = step[n * i + corners] + (a < 0 ? 0 : b < 0 ? q[a * 3 + i] : q[a * 3 + i] + q[b * 3 + i] - q[d * 3 + i]); return corners++; };
  const side = (a, b, c) => { if (!wait.delete(key(a, b))) { wait.add(key(b, a)); after.set(b, a); before.set(a, b); stack.push([b, a, c]); } }, lay = (a, b, c) => { index[laid++] = a; index[laid++] = b; index[laid++] = c; };
  // A walk from edge to edge: each step says which corner closes the triangle on the last edge that still waits.
  while (laid < t * 3) {
    if (!stack.length) { const three = [0, 0, 0].map(() => op[k++] ? corners - 1 - far[f++] : fresh(corners - 1, -1)), [a, b, c] = three; lay(a, b, c); side(a, b, c); side(b, c, a); side(c, a, b); continue; }
    const [a, b, d] = stack.pop(); if (!wait.has(key(a, b))) continue; const o = op[k++]; if (o === 3) { wait.delete(key(a, b)); continue; }
    const c = o === 0 ? fresh(a, b, d) : o === 1 ? after.get(b) : o === 2 ? before.get(a) : corners - 1 - far[f++]; lay(a, b, c); wait.delete(key(a, b)); side(b, c, a); side(c, a, b);
  }
  const even = new Float64Array(n * 3), position = new Float32Array(n * 3), normal = new Float32Array(n * 3), open = new Float32Array(n);
  for (let i = 0; i < t * 3; i += 3) {
    const [a, b, c] = [index[i] * 3, index[i + 1] * 3, index[i + 2] * 3], ux = q[b] - q[a], uy = q[b + 1] - q[a + 1], uz = q[b + 2] - q[a + 2], vx = q[c] - q[a], vy = q[c + 1] - q[a + 1], vz = q[c + 2] - q[a + 2];
    for (const p of [a, b, c]) { even[p] += uy * vz - uz * vy; even[p + 1] += uz * vx - ux * vz; even[p + 2] += ux * vy - uy * vx; }
  }
  // What is stored of a normal is how it strays from that of the bare triangles, level (u) and across (c x u): the folds that were thinned away.
  for (let i = 0, l = 0; i < n; i++) {
    const p = i * 3, long = Math.max(Math.hypot(even[p], even[p + 1], even[p + 2]), 1e-9), x = even[p] / long, y = even[p + 1] / long, z = even[p + 2] / long, h = Math.hypot(x, y), ux = h < .02 ? 1 : -y / h, uy = h < .02 ? 0 : x / h, a = (tilt[i] << 24 >> 24) / EVEN, b = (tilt[n + i] << 24 >> 24) / EVEN, d = Math.sqrt(Math.max(0, 1 - a * a - b * b));
    const nx = x * d + ux * a - z * uy * b, ny = y * d + uy * a + z * ux * b, nz = z * d + (x * uy - y * ux) * b, m = Math.hypot(nx, ny, nz) || 1; normal[p] = nx / m; normal[p + 1] = ny / m; normal[p + 2] = nz / m;
    for (let j = 0; j < 3; j++) position[p + j] = q[p + j] * FINE * entry.size; l += light[i] << 24 >> 24; open[i] = l / LIGHT;
  }
  return { position, normal, open, index };
}
