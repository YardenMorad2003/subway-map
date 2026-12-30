// What the federal laser scan saw on the large flat roofs outside the city (300 m2 and more: malls, schools, warehouses, offices): wings that are higher or lower than the rest, and the machines.
// tools/suburbs/roof-tops.mjs reads them and packs them into site/data/q/ beside the houses' shapes. Measured: where each stands, how large and how high it is, to about half a metre. Made up: that every machine is a plain box, and its grey.
import { block, frame } from './low-houses.js';
const { min, max, abs, floor } = Math, area = r => { let A = 0; for (let q = 0, n = r.length / 2; q < n; q++) { const e = (q + 1) % n; A += r[q * 2] * r[e * 2 + 1] - r[e * 2] * r[q * 2 + 1]; } return A / 2; }, lot = v => { v = abs(v); return v - floor(v); };

/** What roof-tops.mjs packs, for each house in the order of blocks() in shapes.js: null where nothing was read, or { roof: its height, lows, steps, machines }, each of these [middle across and along (parts of the outline's box), half its size (metres), height above the ground]. */
export function onRoof(b) {
  const n = b[0] | b[1] << 8 | b[2] << 16, out = Array(n).fill(null); let k = 0;
  for (let at = 4; at < b.length;) {
    const gap = b[at++]; k += gap; if (gap === 255) continue; const lows = b[at++], steps = b[at++], few = b[at++], high = () => (b[at++] | b[at++] << 8) / 10, roof = high(), one = m => { const v = [(b[at] | (b[at + 1] & 15) << 8) / 4095, (b[at + 1] >> 4 | b[at + 2] << 4) / 4095, b[at + 3] / m, b[at + 4] / m]; at += 5; v.push(high()); return v; };
    out[k++] = { roof, lows: Array.from({ length: lows }, () => one(2)), steps: Array.from({ length: steps }, () => one(2)), machines: Array.from({ length: few }, () => one(4)) };
  }
  return out;
}
/** The part of a ring inside a box [from x, to x, from y, to y]. */
export function clip(ring, [a, b, c, d]) {
  for (const [o, at, way] of [[0, a, 1], [0, b, -1], [1, c, 1], [1, d, -1]]) {
    const n = ring.length / 2, out = [], put = (x, y) => { const m = out.length; if (m && abs(out[m - 2] - x) + abs(out[m - 1] - y) < .02) return; out.push(x, y); };
    for (let i = 0; i < n; i++) { const e = (i + 1) % n, p = (ring[i * 2 + o] - at) * way, q = (ring[e * 2 + o] - at) * way; if (p >= 0) put(ring[i * 2], ring[i * 2 + 1]); if (p >= 0 !== q >= 0) { const t = p / (p - q); put(ring[i * 2] + (ring[e * 2] - ring[i * 2]) * t, ring[i * 2 + 1] + (ring[e * 2 + 1] - ring[i * 2 + 1]) * t); } }
    ring = out; if (ring.length < 6) return null;
  }
  return ring;
}
/** A ring that turns left without what lies in a box; `from`: for each wall the number it had, or -1 for the new ones. Null where the box doesn't cut off one piece at the edge. */
export function notch(ring, from, box) {
  const [a, b, c, d] = box, n = ring.length / 2, out = []; let ins = 0, outs = 0, first = null, last = null;   // the walk along the ring, only what lies outside: [x, y, wall]
  const walk = []; for (let i = 0; i < n; i++) {
    const e = (i + 1) % n, x = ring[i * 2], y = ring[i * 2 + 1], X = ring[e * 2] - x, Y = ring[e * 2 + 1] - y; let t0 = 0, t1 = 1; for (const [p, q] of [[-X, x - a], [X, b - x], [-Y, y - c], [Y, d - y]]) { if (abs(p) < 1e-9) { if (q < 0) t0 = 2; } else if (p < 0) t0 = max(t0, q / p); else t1 = min(t1, q / p); }
    const hit = t1 - t0 > 1e-6, start = !hit || t0 > 1e-6, end = !hit || t1 < 1 - 1e-6; if (start) walk.push(['', x, y, from[i]]); if (hit && start) { walk.push(['in', x + X * t0, y + Y * t0]); ins++; } if (hit && end) { walk.push(['out', x + X * t1, y + Y * t1, from[i]]); outs++; }
  }
  if (ins !== 1 || outs !== 1) return null; const at = walk.findIndex(w => w[0] === 'out'), way = [...walk.slice(at), ...walk.slice(0, at)]; if (way[way.length - 1][0] !== 'in') return null; [last, first] = [way[way.length - 1], way[0]];
  // Back along the box, which lies to the right of the new walls: so round it with the clock.
  const W = b - a, H = d - c, all = 2 * (W + H), round = (x, y) => { const g = [abs(x - a), abs(y - d), abs(x - b), abs(y - c)], k = g.indexOf(min(...g)); return k === 0 ? y - c : k === 1 ? H + x - a : k === 2 ? H + W + d - y : H + W + H + b - x; }, s = round(last[1], last[2]); let e = round(first[1], first[2]); if (e < s) e += all;
  const corners = [[0, a, c], [H, a, d], [H + W, b, d], [H + W + H, b, c]], turn = []; for (const [q, x, y] of corners) for (const w of [q, q + all]) if (w > s + .02 && w < e - .02) turn.push([w, x, y]); turn.sort((p, q) => p[0] - q[0]);
  for (const [k, x, y, wall] of way) out.push([x, y, k === 'in' ? -1 : wall]); for (const [, x, y] of turn) out.push([x, y, -1]);
  const R = [], F = []; out.forEach(([x, y, w], i) => { const [X, Y] = out[(i + 1) % out.length]; if (abs(x - X) + abs(y - Y) < .02) return; R.push(x, y); F.push(w); }); return R.length > 5 ? { ring: R, from: F } : null;
}
/** The house on its outline `r` with the roof at `h`: { ring: the outline without the lower wings, turning left, from: the number of each of its walls in `r`, wings: [{ ring, low, top }], those that are lower from the ground and those that are higher from the roof up, bits: the machines, as pitched() gives its bits }. */
export function stepped(r, t, h, seed) {
  const f = frame(r), { c, s, box: [a, b, d, e] } = f, n = r.length / 2, put = ring => { const o = []; for (let i = 0; i < ring.length; i += 2) o.push(ring[i] * c - ring[i + 1] * s, ring[i] * s + ring[i + 1] * c); return o; }, box = ([u, v, x, y]) => { u = a + (b - a) * u; v = d + (e - d) * v; return [u - x, u + x, v - y, v + y]; };
  let ring = [], from = []; for (let i = 0; i < n; i++) { ring.push(f.U[i], f.V[i]); from.push(i); } if (area(ring) < 0) { const o = []; for (let i = n - 1; i >= 0; i--) o.push(f.U[i], f.V[i]); ring = o; from = from.map(i => (2 * n - 2 - i) % n); }
  const all = abs(area(ring)), whole = ring, wings = [], lows = []; for (const l of t.lows) { const at = box(l), top = l[4]; if (top > h - .5) continue; const rest = notch(ring, from, at); if (!rest || abs(area(rest.ring)) < all * .3) continue; const own = clip(ring, at); ring = rest.ring; from = rest.from; lows.push([at, top]); if (own && top > 1.8 && abs(area(own)) > 12) wings.push({ ring: put(own), low: 0, top }); }
  for (const l of [...t.steps].sort((p, q) => q[4] - p[4])) { const own = l[4] > h + .5 && clip(whole, box(l)); if (own && abs(area(own)) > 8) wings.push({ ring: put(own), low: h, top: l[4] }); }
  const bits = t.machines.map(([u, v, x, y, top], i) => { u = a + (b - a) * u; v = d + (e - d) * v; const in_ = q => u > q[0] && u < q[1] && v > q[2] && v < q[3], on = lows.find(([q]) => in_(q)), under = max(h, ...t.steps.filter(l => l[4] < top && in_(box(l))).map(l => l[4])), g = 138 + 66 * lot(seed * 57.3 + i * .618), warm = lot(seed * 13.7 + i * .377) < .2 ? .9 : .985; return block(u * c - v * s, u * s + v * c, (on && under === h ? on[1] : under) - .1, top, x, y, c, s, [g, g * (warm + 1) / 2, g * warm]); });
  return { ring: put(ring), from, wings, bits };
}
