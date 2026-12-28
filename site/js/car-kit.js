// A small modelling helper for bodies with curved skins: car-shapes.js builds cars, trucks and buses with it.
//
// A skin is a function that gives a place for two numbers. It is laid out as a net of flat pieces whose corners know the true direction of the surface, so light runs smoothly over it however few pieces there are.
// Then shapes are cut into the skin as on a drawing seen from the side, the front or above: a window, a lamp, the hole for a wheel. Thin lines, such as the gaps round doors, are laid on top.
//
// Metres. x points to the front, y up, z to the right. Only the right half is built; done() adds its mirror image.
import * as THREE from 'three';

const { cos, sin, PI, max, min, hypot, abs, sqrt } = Math;
/** What a corner is, as places in its list of numbers: where, which way it faces, how much light reaches it (0 to 1), metres round the body, place in the painted sheet, and the wheel it belongs to (0 none, else 1 + its number). */
const [NX, NY, NZ, SHADE, ROUND, U, V, WHEEL] = [3, 4, 5, 6, 7, 8, 9, 10];
/** The ways to look at a body when cutting it. ROUNDABOUT unrolls the skin: metres along its outline from the middle of the front (or, for the back, from the middle of the back), and the height. */
export const SIDE = v => [v[0], v[1]], FRONT = v => [v[2], v[1]], TOP = v => [v[0], v[2]], ROUNDABOUT = v => [v[ROUND], v[1]];

/** A smooth curve through [x, value] points that never swings beyond them. */
export function curve(p) {
  const n = p.length, d = [], m = []; for (let i = 0; i < n - 1; i++) d.push((p[i + 1][1] - p[i][1]) / (p[i + 1][0] - p[i][0]));
  for (let i = 0; i < n; i++) m.push(i === 0 ? d[0] : i === n - 1 ? d[n - 2] : d[i - 1] * d[i] <= 0 ? 0 : 2 * d[i - 1] * d[i] / (d[i - 1] + d[i]));
  return x => { if (x <= p[0][0]) return p[0][1]; if (x >= p[n - 1][0]) return p[n - 1][1]; let i = 0; while (x > p[i + 1][0]) i++; const h = p[i + 1][0] - p[i][0], t = (x - p[i][0]) / h, s = 1 - t; return p[i][1] * (1 + 2 * t) * s * s + m[i] * h * t * s * s + p[i + 1][1] * t * t * (3 - 2 * t) - m[i + 1] * h * t * t * s; };
}
/** A smooth line through points of the plane. at(u) runs from 0 at the first to 1 at the last, each step between two points alike; way(u) is the direction there. */
export function line(p) {
  const n = p.length - 1, get = i => i < 0 ? [p[0][0], -p[1][1]] : i > n ? [p[n][0], -p[n - 1][1]] : p[i];   // both ends lie on the middle of the car, beyond which the line goes on as in a mirror
  const at = u => { const f = max(0, min(n, u * n)), i = min(n - 1, Math.floor(f)), t = f - i, [a, b, c, d] = [get(i - 1), get(i), get(i + 1), get(i + 2)]; return [0, 1].map(k => .5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t * t * t)); };
  const steps = 240, far = [0]; for (let i = 1; i <= steps; i++) { const a = at((i - 1) / steps), b = at(i / steps); far.push(far[i - 1] + hypot(b[0] - a[0], b[1] - a[1])); }
  const run = u => { const f = max(0, min(1, u)) * steps, i = min(steps - 1, Math.floor(f)); return far[i] + (far[i + 1] - far[i]) * (f - i); };
  /** The number for a length along the line. */
  const from = s => { let a = 0, b = steps; while (b - a > 1) { const m = a + b >> 1; if (far[m] <= s) a = m; else b = m; } return (a + (s - far[a]) / (far[b] - far[a] || 1)) / steps; };
  return { at, run, from, length: far[steps], way: u => { const a = at(max(0, u - .004)), b = at(min(1, u + .004)), l = hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; } };
}
export const smooth = (a, b, x) => { const t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const unit = (x, y, z) => { const l = hypot(x, y, z) || 1; return [x / l, y / l, z / l]; }, blend = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const colours = new Map(), rgb = c => { let v = colours.get(c); if (!v) { const n = parseInt(c.slice(1), 16); colours.set(c, v = [n >> 16, n >> 8 & 255, n & 255]); } return v; };

export class Body {
  constructor() { this.list = []; this.alone = []; this.wheel = 0; }   // pieces of the right half, and those that have no mirror image: { v: corners, of: what it is made of, c: colour, tag }
  add(v, of, c, tag = '') { (this.single ? this.alone : this.list).push({ v, of, c, tag }); }
  corner(p, n, shade = 1, u = 0, v = 0, round = 0) { return [...p, ...n, shade, round, u, v, this.wheel]; }

  /** A net over a skin. `at(u, t)` gives [x, y, z, light, metres round]; `out` is a place inside, away from which the skin faces. */
  net(at, us, ts, { of, c = '#ffffff', tag = '', out = [0, .6, 0], hard = [], skip } = {}) {
    const e = 1e-3, place = new Map(), corner = (u, t, side) => {
      const key = u * 1e4 + t * 13.7 + side * 1e7; let v = place.get(key); if (v) return v; const p = at(u, t), a = at(max(us[0], u - e), t), b = at(min(us.at(-1), u + e), t), lo = side > 0 ? t : max(ts[0], t - e * 2), hi = side < 0 ? t : min(ts.at(-1), t + e * 2), g = at(u, side > 0 ? t + e : lo), h = at(u, side < 0 ? t - e : hi), d = side < 0 ? -1 : 1;
      let q = abs(p[2]) < 1e-4 && (u === us[0] || u === us.at(-1)) ? [0, 0, 1] : [b[0] - a[0], b[1] - a[1], b[2] - a[2]], r = side < 0 ? [p[0] - h[0], p[1] - h[1], p[2] - h[2]] : side > 0 ? [g[0] - p[0], g[1] - p[1], g[2] - p[2]] : [h[0] - g[0], h[1] - g[1], h[2] - g[2]], n = unit(q[1] * r[2] - q[2] * r[1], q[2] * r[0] - q[0] * r[2], q[0] * r[1] - q[1] * r[0]);
      if (hypot(...n) < .5) n = [0, 1, 0]; if (n[0] * (p[0] - out[0]) + n[1] * (p[1] - out[1]) + n[2] * (p[2] - out[2]) < 0) n = n.map(v => -v); if (abs(p[2]) < 1e-4) n = unit(n[0], n[1], 0); place.set(key, v = [p[0], p[1], p[2], ...n, p[3] ?? 1, p[4] ?? 0, 0, 0, this.wheel]); return v;
    };
    for (let i = 1; i < us.length; i++) for (let j = 1; j < ts.length; j++) {
      const lo = hard.includes(ts[j - 1]) ? 1 : 0, hi = hard.includes(ts[j]) ? -1 : 0, q = [corner(us[i - 1], ts[j - 1], lo), corner(us[i], ts[j - 1], lo), corner(us[i], ts[j], hi), corner(us[i - 1], ts[j], hi)]; if (skip?.(q)) continue; this.face(q, of, c, tag);
    }
  }
  /** A piece whose corners are known, turned so that it faces the way they do. */
  face(q, of, c, tag) {
    const f = q.filter((v, i) => { const w = q[(i + 1) % q.length]; return abs(v[0] - w[0]) + abs(v[1] - w[1]) + abs(v[2] - w[2]) > 1e-5; }); if (f.length < 3) return; let x = 0, y = 0, z = 0; for (let i = 1; i < f.length - 1; i++) { const [a, b, d] = [f[0], f[i], f[i + 1]], p = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], r = [d[0] - a[0], d[1] - a[1], d[2] - a[2]]; x += p[1] * r[2] - p[2] * r[1]; y += p[2] * r[0] - p[0] * r[2]; z += p[0] * r[1] - p[1] * r[0]; }
    let s = 0; for (const v of f) s += v[NX] * x + v[NY] * y + v[NZ] * z; this.add(s < 0 ? f.reverse() : f, of, c, tag);
  }
  /** A flat face from places alone. `uv` are places in the painted sheet, `shade` one number or one for each corner. */
  flat(p, of, c, { uv, shade = 1, tag = '', way } = {}) {
    let x = 0, y = 0, z = 0; for (let i = 1; i < p.length - 1; i++) { const a = p[0], b = p[i], d = p[i + 1], q = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], r = [d[0] - a[0], d[1] - a[1], d[2] - a[2]]; x += q[1] * r[2] - q[2] * r[1]; y += q[2] * r[0] - q[0] * r[2]; z += q[0] * r[1] - q[1] * r[0]; }
    let n = unit(x, y, z); if (way && n[0] * way[0] + n[1] * way[1] + n[2] * way[2] < 0) n = n.map(v => -v); this.face(p.map((q, i) => this.corner(q, n, shade[i] ?? shade, ...(uv?.[i] || [0, 0]))), of, c, tag);
  }
  /** A box; `not` names faces left out: x X y Y Z z, small letters for the lower side. `edge` rounds off the look of its edges by a slim slanted face. */
  box(x, X, y, Y, z, Z, of, c, { not = '', shade = 1, edge = 0, tag } = {}) {
    const e = edge, inn = not.includes('z') ? z : z + e, o = { shade, tag }, f = (k, w, ...p) => not.includes(k) || this.flat(p, of, c, { ...o, way: w });
    f('X', [1, 0, 0], [X, y + e, Z - e], [X, y + e, inn], [X, Y - e, inn], [X, Y - e, Z - e]); f('x', [-1, 0, 0], [x, y + e, inn], [x, y + e, Z - e], [x, Y - e, Z - e], [x, Y - e, inn]); f('Z', [0, 0, 1], [x + e, y + e, Z], [X - e, y + e, Z], [X - e, Y - e, Z], [x + e, Y - e, Z]); f('z', [0, 0, -1], [X - e, y + e, z], [x + e, y + e, z], [x + e, Y - e, z], [X - e, Y - e, z]); f('Y', [0, 1, 0], [x + e, Y, Z - e], [X - e, Y, Z - e], [X - e, Y, inn], [x + e, Y, inn]); f('y', [0, -1, 0], [x + e, y, inn], [X - e, y, inn], [X - e, y, Z - e], [x + e, y, Z - e]);
    if (!e) return; const s = (k, w, ...p) => [...k].some(l => not.includes(l)) || this.flat(p, of, c, { ...o, way: w });
    for (const [a, A, i] of [[X, X - e, 'X'], [x, x + e, 'x']]) { const d = i === 'X' ? 1 : -1; s(i + 'Y', [d, 1, 0], [a, Y - e, inn], [a, Y - e, Z - e], [A, Y, Z - e], [A, Y, inn]); s(i + 'y', [d, -1, 0], [a, y + e, inn], [a, y + e, Z - e], [A, y, Z - e], [A, y, inn]); s(i + 'Z', [d, 0, 1], [a, y + e, Z - e], [a, Y - e, Z - e], [A, Y - e, Z], [A, y + e, Z]); s(i + 'z', [d, 0, -1], [a, y + e, inn], [a, Y - e, inn], [A, Y - e, z], [A, y + e, z]); }
    s('YZ', [0, 1, 1], [x + e, Y, Z - e], [X - e, Y, Z - e], [X - e, Y - e, Z], [x + e, Y - e, Z]); s('Yz', [0, 1, -1], [x + e, Y, inn], [X - e, Y, inn], [X - e, Y - e, z], [x + e, Y - e, z]); s('yZ', [0, -1, 1], [x + e, y, Z - e], [X - e, y, Z - e], [X - e, y + e, Z], [x + e, y + e, Z]);
  }
  /** A round shape about an axis along z through (x, y): [radius, z, light] from the inside out. `sheet(cos, sin, radius)` gives places in the painted sheet. */
  turned(x, y, rings, sides, of, c, { sheet, soft = false, from = 0 } = {}) {
    for (let k = 1; k < rings.length; k++) {
      const [r0, z0, s0 = 1] = rings[k - 1], [r1, z1, s1 = 1] = rings[k], slope = (a, b) => { const l = hypot(b[0] - a[0], b[1] - a[1]) || 1; return [-(b[1] - a[1]) / l, (b[0] - a[0]) / l]; }, own = slope(rings[k - 1], rings[k]), avg = i => { if (!soft || i <= 0 || i >= rings.length - 1) return own; const a = slope(rings[i - 1], rings[i]), b = slope(rings[i], rings[i + 1]), l = hypot(a[0] + b[0], a[1] + b[1]) || 1; return [(a[0] + b[0]) / l, (a[1] + b[1]) / l]; }, n0 = avg(k - 1), n1 = avg(k);
      for (let i = 0; i < sides; i++) { const p = (j, r, z, n, s) => { const a = (from + j / sides) * 2 * PI, u = cos(a), v = sin(a); return this.corner([x + r * u, y + r * v, z], [n[0] * u, n[0] * v, n[1]], s, ...(sheet ? sheet(u, v, r) : [0, 0])); }; this.face([p(i, r0, z0, n0, s0), p(i + 1, r0, z0, n0, s0), p(i + 1, r1, z1, n1, s1), p(i, r1, z1, n1, s1)], of, c, 'wheel'); }
    }
  }
  /** An egg with flattened sides: for mirrors, handles and cushions. `keep` leaves some of it out. */
  egg(x, y, z, a, b, d, of, c, { sides = 10, rows = 5, square = .6, shade = 1, tag = '', keep, lean = 0 } = {}) {
    const p = v => Math.sign(v) * abs(v) ** square, at = (u, t) => { const q = u * 2 * PI, h = (t - .5) * PI, w = p(cos(h)), k = p(sin(h)) * b; return [x + a * w * p(cos(q)) + lean * k, y + k, z + d * w * p(sin(q)), shade]; };
    this.net(at, Array.from({ length: sides + 1 }, (_, i) => i / sides), Array.from({ length: rows + 1 }, (_, i) => i / rows), { of, c, tag, out: [x, y, z], skip: keep && (q => !keep([0, 1, 2].map(k => (q[0][k] + q[2][k]) / 2))) });
  }

  /** Cut a shape out of the pieces for which `where` holds. `ring` are its corners in the given view; it must not be hollow anywhere. `change` gets each piece inside and gives back what to keep of it, or nothing. */
  cut(where, view, ring, change) {
    const n = ring.length; let area = 0; for (let i = 0; i < n; i++) { const a = ring[i], b = ring[(i + 1) % n]; area += a[0] * b[1] - b[0] * a[1]; } const r = area < 0 ? [...ring].reverse() : ring, xs = r.map(p => p[0]), ys = r.map(p => p[1]), x0 = min(...xs), x1 = max(...xs), y0 = min(...ys), y1 = max(...ys), out = [];
    for (const f of this.list) {
      if (!where(f)) { out.push(f); continue; } let lx = 1e9, hx = -1e9, ly = 1e9, hy = -1e9; for (const v of f.v) { const [a, b] = view(v); lx = min(lx, a); hx = max(hx, a); ly = min(ly, b); hy = max(hy, b); } if (hx <= x0 || lx >= x1 || hy <= y0 || ly >= y1) { out.push(f); continue; }
      let rest = f.v; const left = []; for (let i = 0; i < n && rest; i++) {
        const a = r[i], b = r[(i + 1) % n], l = hypot(b[0] - a[0], b[1] - a[1]) || 1, dx = (b[0] - a[0]) / l, dy = (b[1] - a[1]) / l, d = rest.map(v => { const p = view(v), q = dx * (p[1] - a[1]) - dy * (p[0] - a[0]); return abs(q) < 1e-5 ? 0 : q; }); if (d.every(q => q >= 0)) continue; if (d.every(q => q <= 0)) { rest = null; break; }
        const inside = [], outside = []; for (let k = 0; k < rest.length; k++) { const p = rest[k], q = rest[(k + 1) % rest.length], u = d[k], v = d[(k + 1) % rest.length]; if (u >= 0) inside.push(p); if (u <= 0) outside.push(p); if (u * v < 0) { const m = blend(p, q, u / (u - v)); inside.push(m); outside.push(m); } }
        if (outside.length > 2) left.push({ ...f, v: outside }); rest = inside.length > 2 ? inside : null;
      }
      if (!rest) { out.push(f); continue; } out.push(...left); const kept = change({ ...f, v: rest }); if (kept) out.push(...[kept].flat());
    }
    this.list = out;
  }
  /** Give what lies inside a shape another surface. `sheet` is the frame [u0, v0, u1, v1] of the painted sheet that is stretched over the shape's own frame. */
  paint(where, view, ring, of, c, { sheet, tag, sink = 0, shade } = {}) {
    const xs = ring.map(p => p[0]), ys = ring.map(p => p[1]), x0 = min(...xs), x1 = max(...xs), y0 = min(...ys), y1 = max(...ys);
    this.cut(where, view, ring, f => ({ ...f, of, c, tag: tag ?? f.tag, v: f.v.map(v => { const w = [...v]; if (sheet) { const [a, b] = view(v); w[U] = sheet[0] + (sheet[2] - sheet[0]) * (a - x0) / (x1 - x0); w[V] = sheet[3] + (sheet[1] - sheet[3]) * (b - y0) / (y1 - y0); } if (sink) for (let k = 0; k < 3; k++) w[k] -= v[NX + k] * sink; if (shade !== undefined) w[SHADE] = shade; return w; }) }));
  }
  drop(where, view, ring) { this.cut(where, view, ring, () => null); }
  /** What a view shows, with the frame of each piece; the last answer is kept, as thin lines ask for the same again and again. */
  seen(where, view) {
    const l = this.last; if (l && l.where === where && l.view === view && l.list === this.list && l.n === this.list.length) return l.out; const out = []; for (const f of this.list) { if (!where(f)) continue; const q = f.v.map(view); let lx = 1e9, hx = -1e9, ly = 1e9, hy = -1e9; for (const [a, b] of q) { lx = min(lx, a); hx = max(hx, a); ly = min(ly, b); hy = max(hy, b); } out.push([f, q, lx, hx, ly, hy]); }
    this.last = { where, view, list: this.list, n: this.list.length, out }; return out;
  }
  /** The place on the skin that a point of a view stands for. */
  on(where, view, [px, py]) {
    const near = view === TOP ? 1 : view === FRONT ? 0 : 2; let best = null; for (const [f, q, lx, hx, ly, hy] of this.seen(where, view)) {
      if (px < lx - 1e-6 || px > hx + 1e-6 || py < ly - 1e-6 || py > hy + 1e-6) continue;
      for (let i = 1; i < q.length - 1; i++) { const [a, b, c] = [q[0], q[i], q[i + 1]], d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]); if (abs(d) < 1e-9) continue; const s = ((px - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (py - a[1])) / d, t = ((b[0] - a[0]) * (py - a[1]) - (px - a[0]) * (b[1] - a[1])) / d; if (s < -1e-4 || t < -1e-4 || s + t > 1.0002) continue;
        const v = f.v[0].map((v0, k) => v0 * (1 - s - t) + f.v[i][k] * s + f.v[i + 1][k] * t); if (!best || v[near] > best[near]) best = v; }
    } return best;
  }
  /** A thin line laid on the skin through points of a view, such as the gap round a door. */
  thread(where, view, points, wide, of, c, { lift = .0035, step = .08, shade = 1 } = {}) {
    const run = []; for (let i = 1; i < points.length; i++) { const [a, b] = [points[i - 1], points[i]], n = max(1, Math.ceil(hypot(b[0] - a[0], b[1] - a[1]) / step)); for (let k = i > 1 ? 1 : 0; k <= n; k++) run.push(this.on(where, view, blend(a, b, k / n))); }
    let last = null; run.forEach((v, i) => { if (!v) { last = null; return; } const a = run[i - 1] || v, b = run[i + 1] || v, t = unit(b[0] - a[0], b[1] - a[1], b[2] - a[2]), n = unit(v[NX], v[NY], v[NZ]), s = unit(t[1] * n[2] - t[2] * n[1], t[2] * n[0] - t[0] * n[2], t[0] * n[1] - t[1] * n[0]), at = d => { const w = [...v]; for (let k = 0; k < 3; k++) w[k] += n[k] * lift + s[k] * d * wide / 2; w[SHADE] = shade; return w; }, now = [at(-1), at(1)]; if (last) this.face([last[0], last[1], now[1], now[0]], of, c, 'line'); last = now; });
  }

  /** Both halves as one geometry: position, normal, shade (how much light gets there), tint (colour, and what it is made of), art (place in the painted sheet), spin (the wheel's middle, see `hubs`). */
  done(hubs = []) {
    const P = [], N = [], T = [], A = [], S = [], I = [], seen = new Map(), put = (v, m, c, of) => {
      const z = m * v[2], key = `${Math.round(v[0] * 4e3)},${Math.round(v[1] * 4e3)},${Math.round(z * 4e3)},${Math.round(v[NX] * 60)},${Math.round(v[NY] * 60)},${Math.round(m * v[NZ] * 60)},${c},${of},${Math.round(v[U] * 2e3)},${Math.round(v[V] * 2e3)},${Math.round(v[SHADE] * 40)}`; let id = seen.get(key); if (id !== undefined) return id; seen.set(key, id = P.length / 3);
      P.push(v[0], v[1], z); const n = unit(v[NX], v[NY], m * v[NZ]), h = v[WHEEL] ? hubs[v[WHEEL] - 1] : [0, 0]; N.push(...n.map(q => Math.round(q * 127)), Math.round(max(0, min(1, v[SHADE])) * 127)); T.push(...rgb(c), of); A.push(Math.round(v[U] * 65535), Math.round(v[V] * 65535)); S.push(h[0], h[1]); return id;
    };
    for (const [list, sides] of [[this.list, [1, -1]], [this.alone, [1]]]) for (const f of list) for (const m of sides) { const q = f.v.map(v => put(v, m, f.c, f.of)); for (let i = 1; i < q.length - 1; i++) { const t = m > 0 ? [q[0], q[i], q[i + 1]] : [q[0], q[i + 1], q[i]]; if (t[0] !== t[1] && t[1] !== t[2] && t[0] !== t[2]) I.push(...t); } }
    const both = new THREE.InterleavedBuffer(new Int8Array(N), 4); return { position: new THREE.Float32BufferAttribute(P, 3), normal: new THREE.InterleavedBufferAttribute(both, 3, 0, true), shade: new THREE.InterleavedBufferAttribute(both, 1, 3, true), tint: new THREE.BufferAttribute(new Uint8Array(T), 4, true), art: new THREE.BufferAttribute(new Uint16Array(A), 2, true), spin: new THREE.Float32BufferAttribute(S, 2), index: new THREE.BufferAttribute(P.length > 196605 ? new Uint32Array(I) : new Uint16Array(I), 1) };
  }
}
