// Tools to model what sticks out of the fronts of buildings; front-shapes.js and rowhouse-shapes.js use them.
//
// Metres. x points out of the wall, y up, z along the wall. Faces are given against the clock, seen from outside.
import { Kit } from './thing-shapes.js';

/** What a face is made of; the shader in fronts.js looks at this. TONE and what follows it up to MARK have the colour of their own thing. */
export const MADE = { MATT: 0, TONE: 1, IRON: 2, CLOTH: 3, METAL: 4, PLY: 5, BAG: 6, LEAF: 7, LAMP: 8, GLASS: 9, RIBS: 10, BARS: 11, GRATE: 12, MARK: 13, DOOR: 14, LEAVES: 15, BLOOM: 16, PAVE: 17, IVY: 18, SASH: 19, BRASS: 20, LANTERN: 21, SLATS: 22, BUSH: 23, SPRAY: 24 };
/** + WHEN * g: only on some, by the bits of the thing's own number: 1 if the first is set, 2 if not, 3 and 4 the second, 5 and 6 the third. */
export const WHEN = 32, [A, NOT_A, B, NOT_B, C, NOT_C] = [1, 2, 3, 4, 5, 6].map(g => g * WHEN);
const { cos, sin, PI, max, min, abs, hypot, floor, sqrt } = Math, dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

/** A straight bar between two places, square or flat. */
export function bar(k, a, b, wide, colour, made, thick = wide, sides = '') {
  const d = b.map((v, i) => v - a[i]), l = hypot(...d), t = d.map(v => v / l), s = abs(t[1]) > .95 ? [0, 0, 1] : (h => [t[2] / h, 0, -t[0] / h])(hypot(t[0], t[2])), u = [s[1] * t[2] - s[2] * t[1], s[2] * t[0] - s[0] * t[2], s[0] * t[1] - s[1] * t[0]], at = (p, i, j) => p.map((v, q) => v + s[q] * i * wide / 2 + u[q] * j * thick / 2), core = a.map((v, i) => (v + b[i]) / 2);
  const f = [[-1, -1], [1, -1], [1, 1], [-1, 1]]; for (let i = 0; i < 4; i++) { const p = f[i], q = f[(i + 1) % 4]; k.face([at(a, ...p), at(a, ...q), at(b, ...q), at(b, ...p)], colour, made, core); } if (sides.includes('a')) k.face(f.map(p => at(a, ...p)), colour, made, core); if (sides.includes('b')) k.face(f.map(p => at(b, ...p)), colour, made, core);
}
/** A round pipe along a path; `r` is one radius, or one for each point. */
export function tube(k, path, r, n, colour, made, lid) {
  const rings = path.map((p, i) => { const a = path[max(0, i - 1)], b = path[min(path.length - 1, i + 1)], l = hypot(b[0] - a[0], b[2] - a[2]) || 1, s = [(b[2] - a[2]) / l, 0, (a[0] - b[0]) / l], R = r[i] ?? r; return Array.from({ length: n }, (_, q) => { const w = q / n * 2 * PI; return [p[0] + s[0] * R * cos(w), p[1] + R * sin(w), p[2] + s[2] * R * cos(w)]; }); });
  for (let i = 1; i < rings.length; i++) for (let q = 0; q < n; q++) { const e = (q + 1) % n; k.face([rings[i - 1][q], rings[i - 1][e], rings[i][e], rings[i][q]], colour, made, path[i].map((v, d) => (v + path[i - 1][d]) / 2)); } if (lid) k.face(rings.at(-1), colour, made, path[0]);
}
export const ball = (k, x, y, z, r, n, colour, made, flat = 1) => k.turned(x, z, Array.from({ length: n + 1 }, (_, i) => { const a = (i / n - .5) * PI; return [max(.002, r * cos(a)), y + r * flat * sin(a)]; }), n * 2, colour, made);

/** A moulding along the wall from z0 to z1. `line` is its outline as [out, up] from the bottom to the top; it turns back to the wall at both ends, as masons do. */
export function moulding(k, line, z0, z1, colour, made, back = 0, lids = 'ab') {
  const r0 = line[0][0]; k.loft(line.map(([x, y]) => { const e = x - r0; return [[back, y, z1 + e], [x, y, z1 + e], [x, y, z0 - e], [back, y, z0 - e]]; }), colour, made, lids, true);
}
/** The same without its ends, for something that goes on to both sides. */
export const strip = (k, line, z0, z1, colour, made) => k.loft(line.map(([x, y]) => [[x, y, z1], [x, y, z0]]), colour, made, '', true);
/** A flat outline of [out, up] points given a thickness along the wall. All of it must be in sight of its first point, which lies on the wall. */
export function slab(k, line, z0, z1, colour, made, wall = 0) {
  let turn = 0; line.forEach(([x, y], i) => { const [u, v] = line[(i + 1) % line.length]; turn += x * v - u * y; }); const p = turn > 0 ? line : [line[0], ...line.slice(1).reverse()];
  k.face(p.map(([x, y]) => [x, y, z1]), colour, made); k.face([...p].reverse().map(([x, y]) => [x, y, z0]), colour, made);
  p.forEach(([x, y], i) => { const [u, v] = p[(i + 1) % p.length]; if (x <= wall && u <= wall) return; k.face([[x, y, z0], [u, v, z0], [u, v, z1], [x, y, z1]], colour, made); });
}
/** Part of a ring in the plane of the wall, from x0 out to x1, round (y, z) = (up, 0); angles count from the side of positive z. `tall` flattens or raises it. */
export function arch(k, inner, outer, x0, x1, up, n, colour, made, from = 0, to = PI, tall = 1, what = 'fio') {
  const at = (r, a, x) => [x, up + r * tall * sin(a), r * cos(a)]; for (let i = 0; i < n; i++) {
    const a = from + (to - from) * i / n, b = from + (to - from) * (i + 1) / n, core = at((inner + outer) / 2, (a + b) / 2, (x0 + x1) / 2);
    if (what.includes('f')) k.face([at(inner, a, x1), at(outer, a, x1), at(outer, b, x1), at(inner, b, x1)], colour, made, core); if (what.includes('i')) k.face([at(inner, a, x0), at(inner, a, x1), at(inner, b, x1), at(inner, b, x0)], colour, made, core); if (what.includes('o')) k.face([at(outer, a, x0), at(outer, a, x1), at(outer, b, x1), at(outer, b, x0)], colour, made, core); }
}
/** Flat panel with a sloping edge, raised (deep > 0) or sunk; it faces along x. */
export function panel(k, x, y0, y1, z0, z1, edge, deep, colour, made) {
  const o = [[x, y0, z1], [x, y0, z0], [x, y1, z0], [x, y1, z1]], i = [[x + deep, y0 + edge, z1 - edge], [x + deep, y0 + edge, z0 + edge], [x + deep, y1 - edge, z0 + edge], [x + deep, y1 - edge, z1 - edge]]; for (let q = 0; q < 4; q++) { const e = (q + 1) % 4; k.face([o[q], o[e], i[e], i[q]], colour, made); } k.face(i, colour, made);
}

/** Numbers that look random but are the same each time. */
export const dice = seed => () => { seed = (seed * 16807 + 11) % 2147483647; return seed / 2147483647; };
/** Shades of a colour, from `a` to `b`, in 0 to 255. */
export const shade = (a, b, t) => '#' + a.map((v, i) => max(0, min(255, Math.round(v + (b[i] - v) * t))).toString(16).padStart(2, '0')).join('');
/** One leaf or petal: two triangles folded along the middle. It is lit as the plant's round shape would be, by `out`. */
export function leaf(k, at, way, side, long, wide, colour, made, out) {
  const l = hypot(...out) || 1, n = out.map(v => v / l), tip = at.map((v, i) => v + way[i] * long), mid = at.map((v, i) => v + way[i] * long * .45), a = mid.map((v, i) => v + side[i] * wide / 2), b = mid.map((v, i) => v - side[i] * wide / 2);
  for (const t of [[at, a, tip], [at, tip, b]]) k.list.push({ t: k.move ? t.map(k.move) : t, n: k.turn ? k.turn(n) : n, colour, made });
}
/** `n` leaves on what `spot(random)` gives: a place, the way out of the plant there, and how deep inside it is, 0 to 1. */
export function leaves(k, n, seed, spot, size, dark, light, made) {
  const r = dice(seed); for (let i = 0; i < n; i++) {
    const [p, out, deep] = spot(r), l = hypot(...out) || 1, o = out.map(v => v / l), t = [r() - .5, r() - .5, r() - .5], g = dot(t, o), u = t.map((v, d) => v - o[d] * g * .55), ul = hypot(...u) || 1, way = u.map(v => v / ul), s = [way[1] * o[2] - way[2] * o[1], way[2] * o[0] - way[0] * o[2], way[0] * o[1] - way[1] * o[0]], sl = hypot(...s) || 1, big = size * (.7 + .6 * r());
    leaf(k, p, way, s.map(v => v / sl), big, big * .62, shade(dark, light, (1 - deep) * (.45 + .55 * r())), made, o.map((v, d) => v + (d === 1 ? .35 : 0) + (r() - .5) * .5));
  }
}

/** Darkens the corners of a shape where the shape itself, the wall behind it or the ground keep the sky's light away. Goes on for `ms` milliseconds at a time: call it until it returns true. */
export class Corners {
  constructor(shape, { wall = true, ground = false, far = .55, rays = 11 } = {}) {
    Object.assign(this, { shape, wall, ground, far, at: 0 }); const { p, i } = shape, size = far * .6, net = this.net = new Map(); this.size = size; this.ways = Array.from({ length: rays }, (_, q) => { const u = (q + .5) / rays, a = q * 2.39996; return [sqrt(u) * cos(a), sqrt(u) * sin(a), sqrt(1 - u)]; });
    for (let f = 0; f < i.length; f += 3) { const lo = [0, 1, 2].map(d => floor(min(p[i[f] * 3 + d], p[i[f + 1] * 3 + d], p[i[f + 2] * 3 + d]) / size)), hi = [0, 1, 2].map(d => floor(max(p[i[f] * 3 + d], p[i[f + 1] * 3 + d], p[i[f + 2] * 3 + d]) / size)); for (let x = lo[0]; x <= hi[0]; x++) for (let y = lo[1]; y <= hi[1]; y++) for (let z = lo[2]; z <= hi[2]; z++) { const key = x * 65536 + y * 256 + z; let l = net.get(key); if (!l) net.set(key, l = []); l.push(f); } }
  }
  step(ms) {
    const { shape: { p, n, t, i }, ways, far, size, net } = this, end = performance.now() + ms, count = p.length / 3, seen = this.seen ||= new Int32Array(i.length / 3).fill(-1);
    for (; this.at < count; this.at++) {
      if ((this.at & 15) === 0 && performance.now() > end) return false; const v = this.at, made = t[v * 4 + 3], kind = made % WHEN, g = floor(made / WHEN); if (kind === MADE.IRON || kind === MADE.LEAVES || kind === MADE.BLOOM || kind === MADE.LAMP || kind === MADE.LANTERN || kind === MADE.IVY || kind === MADE.PAVE) continue;
      const N = [n[v * 3] / 127, n[v * 3 + 1] / 127, n[v * 3 + 2] / 127], ox = p[v * 3] + N[0] * .012, oy = p[v * 3 + 1] + N[1] * .012, oz = p[v * 3 + 2] + N[2] * .012, s = abs(N[1]) > .9 ? [1, 0, 0] : [0, 1, 0], a = [s[1] * N[2] - s[2] * N[1], s[2] * N[0] - s[0] * N[2], s[0] * N[1] - s[1] * N[0]], al = hypot(...a); for (let d = 0; d < 3; d++) a[d] /= al; const b = [N[1] * a[2] - N[2] * a[1], N[2] * a[0] - N[0] * a[2], N[0] * a[1] - N[1] * a[0]];
      const near = [], X = floor(ox / size), Y = floor(oy / size), Z = floor(oz / size); for (let x = X - 1; x <= X + 1; x++) for (let y = Y - 1; y <= Y + 1; y++) for (let z = Z - 1; z <= Z + 1; z++) for (const f of net.get(x * 65536 + y * 256 + z) || []) { if (seen[f / 3] === v) continue; seen[f / 3] = v; const h = floor(t[i[f] * 4 + 3] / WHEN); if (h && h !== g) continue; near.push(f); }
      let open = 0; for (const w of ways) {
        const dx = a[0] * w[0] + b[0] * w[1] + N[0] * w[2], dy = a[1] * w[0] + b[1] * w[1] + N[1] * w[2], dz = a[2] * w[0] + b[2] * w[1] + N[2] * w[2]; let hit = far; if (this.wall && dx < -1e-3) hit = min(hit, max(0, ox) / -dx); if (this.ground && dy < -1e-3) hit = min(hit, max(0, oy) / -dy);
        for (const f of near) {
          const i0 = i[f] * 3, i1 = i[f + 1] * 3, i2 = i[f + 2] * 3, ax = p[i0], ay = p[i0 + 1], az = p[i0 + 2], e1x = p[i1] - ax, e1y = p[i1 + 1] - ay, e1z = p[i1 + 2] - az, e2x = p[i2] - ax, e2y = p[i2 + 1] - ay, e2z = p[i2 + 2] - az, hx = dy * e2z - dz * e2y, hy = dz * e2x - dx * e2z, hz = dx * e2y - dy * e2x, det = e1x * hx + e1y * hy + e1z * hz; if (abs(det) < 1e-9) continue;
          const q = 1 / det, sx = ox - ax, sy = oy - ay, sz = oz - az, u = q * (sx * hx + sy * hy + sz * hz); if (u < 0 || u > 1) continue; const qx = sy * e1z - sz * e1y, qy = sz * e1x - sx * e1z, qz = sx * e1y - sy * e1x, w2 = q * (dx * qx + dy * qy + dz * qz); if (w2 < 0 || u + w2 > 1) continue; const d = q * (e2x * qx + e2y * qy + e2z * qz); if (d > .001 && d < hit) hit = d;
        }
        open += hit / far;
      }
      const k = (.32 + .68 * min(1, open / ways.length * 1.12)) ** (1 / 2.2); for (let d = 0; d < 3; d++) t[v * 4 + d] *= k;
    }
    return true;
  }
}
export { Kit };
