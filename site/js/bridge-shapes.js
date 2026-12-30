// Builds the bridges and raised highways from site/data/bridges.json (tools/bridges/pack.py describes it). Runs in city-worker.js; bridges.js draws the result.
//
// Two kinds: the great bridges, each made from a row of numbers (towers, cables, trusses, arches) along a straight line, in pieces of about 150 m with a plain and a detailed form;
// and all other raised decks, which follow the city's outlines, in squares of 1000 m. Heights are measured; members, columns, lamps and lanes are ours, after photographs and published sizes.
import earcut from '../vendor/earcut.js';
import { finer } from './great-bridges.js';

/** What a face is made of. The shader in bridges.js looks at this. */
/** What the corners of a bank say in the third number of `at`: between .1 and .5 the ground shows the photo from above (bridges.js), here from near by too. */
export const BANKED = .4;
export const MADE = { STEEL: 0, CONCRETE: 1, STONE: 2, ROAD: 3, WOOD: 4, PATH: 5, RAILING: 6, TRUSS: 7, LAMP: 8, UNDER: 9, SIGN: 10, LACE: 11, FENCE: 12, MARKS: 13, GREEN: 14, TRACK: 15, BEACON: 16, CABLE: 17, WIRE: 18 };   // WIRE: hangers and stays, which may fade more than a cable from afar
const { STEEL, CONCRETE, STONE, ROAD, WOOD, PATH, RAILING, TRUSS, LAMP, UNDER, SIGN, LACE, FENCE, MARKS, GREEN, TRACK, BEACON, CABLE } = MADE, { min, max, abs, hypot, floor, ceil, round, sqrt, sign, cos, sin, PI } = Math;
export const TILE = 1000;
const chance = (x, y) => { const v = sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - floor(v); }, sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = v => { const l = hypot(...v) || 1; return v.map(q => q / l); };
const on = (line, x) => { if (x <= line[0][0]) return line[0][1]; for (let i = 1; i < line.length; i++) if (x <= line[i][0]) { const [a, u] = line[i - 1], [b, v] = line[i]; return u + (v - u) * (x - a) / (b - a); } return line.at(-1)[1]; };

/** Collects faces. `fat` is how far a corner of a thin bar is from its middle, so that the shader can keep bars from getting thinner than a pixel. */
class Bag {
  constructor() { this.p = []; this.n = []; this.t = []; this.a = []; this.f = []; this.i = []; this.lights = []; this.small = []; this.color('#888888', STEEL); }
  /** What `make` adds is too small to be seen from far off: it goes to the end of the list, see geometry(). */
  close(make, really = true) { const from = this.i.length; make(); if (really) this.small.push(from, this.i.length); }
  /** What `make` adds stands in for all the rest from far off, see geometry(). */
  apart(make) { const from = this.i.length; make(); this.away = this.i.splice(from); }
  color(c, made, shade = 1) { const v = parseInt(c.slice(1), 16), k = q => max(0, min(255, q * shade | 0)); this.tint = [k(v >> 16), k(v >> 8 & 255), k(v & 255), made]; return this; }
  corner(p, n, at, fat) { this.p.push(p[0], p[1], p[2]); this.n.push(n[0], n[1], n[2]); this.t.push(...this.tint); this.a.push(at[0], at[1], at[2] || 0); if (fat) this.f.push(fat[0], fat[1], fat[2]); else this.f.push(0, 0, 0); return this.p.length / 3 - 1; }
  /** A flat face with its corners in turn, facing n; at: what the shader draws by. */
  face(q, n, at, tall = 0, fat) {
    const u = sub(q[1], q[0]), v = sub(q[2], q[0]), c = cross(u, v), out = c[0] * n[0] + c[1] * n[1] + c[2] * n[2] > 0, k = q.map((p, j) => this.corner(p, n, [at[j][0], at[j][1], tall], fat?.[j]));
    for (let j = 1; j < k.length - 1; j++) if (out) this.i.push(k[0], k[j], k[j + 1]); else this.i.push(k[0], k[j + 1], k[j]);
  }
  /** A bar between two places, w wide (towards `side`) and t thick. */
  bar(a, b, w, t, side, ends = false, thin = true) {
    const d = sub(b, a), L = hypot(...d); if (L < .01) return; const f = d.map(v => v / L); let r = side || (abs(f[1]) > .95 ? [1, 0, 0] : unit([-f[2], 0, f[0]])); const k0 = r[0] * f[0] + r[1] * f[1] + r[2] * f[2]; r = unit(r.map((v, i) => v - f[i] * k0)); const u = cross(f, r), o = (i, j) => [0, 1, 2].map(k => r[k] * w / 2 * i + u[k] * t / 2 * j), add = (p, q) => [p[0] + q[0], p[1] + q[1], p[2] + q[2]];
    for (const [i, j, k, l, n, wide] of [[1, -1, 1, 1, r, t], [-1, -1, -1, 1, r.map(v => -v), t], [-1, 1, 1, 1, u, w], [-1, -1, 1, -1, u.map(v => -v), w]]) { const p = o(i, j), q = o(k, l); this.face([add(a, p), add(b, p), add(b, q), add(a, q)], n, [[0, 0], [L, 0], [L, wide], [0, wide]], wide, thin ? [p, p, q, q] : null); }
    if (ends) for (const [p, n] of [[a, f.map(v => -v)], [b, f]]) this.face([o(-1, -1), o(1, -1), o(1, 1), o(-1, 1)].map(q => add(p, q)), n, [[0, 0], [w, 0], [w, t], [0, t]], t);
  }
  /** A rope: a pipe through places, r thick. */
  rope(path, r, sides = 6) {
    let along = 0, was; path.forEach((p, i) => {
      const t = unit(sub(path[min(i + 1, path.length - 1)], path[max(0, i - 1)])), side = unit([-t[2], 0, t[0]]), up = cross(side, t); if (i) along += hypot(...sub(p, path[i - 1]));
      const row = Array.from({ length: sides + 1 }, (_, k) => { const a = k / sides * 2 * PI, n = [0, 1, 2].map(q => side[q] * cos(a) + up[q] * sin(a)), f = n.map(v => v * r); return this.corner([p[0] + f[0], p[1] + f[1], p[2] + f[2]], n, [along, k / sides, r], f); });
      if (was) for (let k = 0; k < sides; k++) this.i.push(was[k], row[k], was[k + 1], was[k + 1], row[k], row[k + 1]); was = row;
    });
  }
  /** Turn faces of a rope or a polygon the right way out later: three.js draws both sides here, normals decide the light. */
  geometry() {
    const { small } = this, first = [], last = []; let from = 0; for (let k = 0; k < small.length; k += 2) { for (let i = from; i < small[k]; i++) first.push(this.i[i]); for (let i = small[k]; i < small[k + 1]; i++) last.push(this.i[i]); from = small[k + 1]; } const light = first.length + this.i.length - from; if (small.length) this.i = first.concat(this.i.slice(from), last);   // `light`: so much of the list is enough from far off
    const far = this.away?.length ? [this.i.length, this.away.length] : undefined; if (far) this.i = this.i.concat(this.away);   // `far`: where in the list what stands in for the rest from further off begins, and how long it is
    const n = this.p.length / 3, wide = v => max(-32767, min(32767, round(v * 2048)));
    return { position: Float32Array.from(this.p), normal: Int8Array.from({ length: n * 4 }, (_, k) => k % 4 === 3 ? 0 : round(max(-1, min(1, this.n[(k >> 2) * 3 + k % 4])) * 127)), tint: Uint8Array.from(this.t), at: Float32Array.from(this.a), fat: Int16Array.from({ length: n * 4 }, (_, k) => k % 4 === 3 ? 0 : wide(this.f[(k >> 2) * 3 + k % 4])), index: n > 65535 ? Uint32Array.from(this.i) : Uint16Array.from(this.i), lights: Float32Array.from(this.lights), light, far };
  }
}

/** One of the great bridges: s metres along it, o across, h up. */
class Bridge extends Bag {
  constructor(b) { super(); this.b = b; const l = hypot(...b.way); this.u = [b.way[0] / l, b.way[1] / l]; this.v = [-this.u[1], this.u[0]]; }
  spot(s, o, h) { return [this.u[0] * s + this.v[0] * o, h, -(this.u[1] * s + this.v[1] * o)]; }
  get S() { return [this.u[0], 0, -this.u[1]]; } get O() { return [this.v[0], 0, -this.v[1]]; }
  /** The deck's height. `out` is where the map knows nothing of a bridge's far end: from there its road comes down to the ground, made up. */
  high(s) { const { high, s: [a, b], out } = this.b; if (out && (s < a) === out[0] < 0 && (s < a || s > b)) { const t = min(1, (s < a ? a - s : s - b) / out[1]), h = s < a ? high[0] : high.at(-1); return max(.2, h * (1 - t * t * (3 - 2 * t))); } return this.known(s); }
  known(s) { const { high, s: [a, b] } = this.b, n = high.length - 1, x = max(0, min(n, (s - a) / 20)), i = min(n - 1, floor(x)); if (i === n - 1) { const from = a + i * 20; return high[i] + (high[n] - high[i]) * max(0, min(1, (s - from) / (b - from || 1))); } return high[i] + (high[i + 1] - high[i]) * (x - i); }
  beam(a, b, w, t, side, thin = true, ends = false) { this.bar(this.spot(...a), this.spot(...b), w, t, side, ends, thin); }
  /** A block standing on a rectangle, narrower at the top if s2, o2 are given. */
  block(s, o, h0, h1, ds, do_, ds2 = ds, do2 = do_, lid = true, o2 = o, s2 = s) {
    const c = (i, j, k) => k ? this.spot(s2 + i * ds2 / 2, o2 + j * do2 / 2, h1) : this.spot(s + i * ds / 2, o + j * do_ / 2, h0), T = h1 - h0;
    for (const [i, j, k, l, n, w] of [[1, -1, 1, 1, this.S, do_], [-1, 1, -1, -1, this.S.map(v => -v), do_], [-1, 1, 1, 1, this.O, ds], [1, -1, -1, -1, this.O.map(v => -v), ds]]) this.face([c(i, j, 0), c(k, l, 0), c(k, l, 1), c(i, j, 1)], n, [[0, h0], [w, h0], [w, h1], [0, h1]], T);
    if (lid) { this.face([c(-1, -1, 1), c(1, -1, 1), c(1, 1, 1), c(-1, 1, 1)], [0, 1, 0], [[0, 0], [ds2, 0], [ds2, do2], [0, do2]], ds2); this.face([c(-1, -1, 0), c(1, -1, 0), c(1, 1, 0), c(-1, 1, 0)], [0, -1, 0], [[0, 0], [ds, 0], [ds, do_], [0, do_]], ds); }
  }
  /** A wall with openings: outline and holes as [o, h], between s - deep/2 and s + deep/2. `across` false: the wall runs along the bridge, outline as [s, h], and `s` is its o. */
  wall(outline, holes, s, deep, across = true, reveal = .82) {
    const at = (a, h, d) => across ? this.spot(s + d, a, h) : this.spot(a, s + d, h), N = across ? this.S : this.O, flat = [], start = []; for (const [a, h] of outline) flat.push(a, h); for (const r of holes) { start.push(flat.length / 2); for (const [a, h] of r) flat.push(a, h); }
    const tri = earcut(flat, start); for (const d of [-1, 1]) { const n = N.map(v => v * d), k = []; for (let i = 0; i < flat.length; i += 2) k.push(this.corner(at(flat[i], flat[i + 1], d * deep / 2), n, [flat[i], flat[i + 1], 9])); for (const t of tri) this.i.push(k[t]); }
    const was = this.tint; for (const [q, r] of [outline, ...holes].entries()) { this.tint = q ? [...was.slice(0, 3).map(v => v * reveal | 0), was[3]] : was; for (let i = 0; i < r.length; i++) { const a = r[i], b = r[(i + 1) % r.length], l = hypot(b[0] - a[0], b[1] - a[1]); if (l < .02) continue; let da = (b[1] - a[1]) / l, dh = -(b[0] - a[0]) / l; const area = r.reduce((v, c, j) => { const e = r[(j + 1) % r.length]; return v + c[0] * e[1] - e[0] * c[1]; }, 0), out = (area > 0 ? 1 : -1) * (q ? -1 : 1); da *= out; dh *= out; const A = across ? this.O : this.S, n = [A[0] * da, dh, A[2] * da];
      this.face([at(a[0], a[1], -deep / 2), at(b[0], b[1], -deep / 2), at(b[0], b[1], deep / 2), at(a[0], a[1], deep / 2)], n, [[0, a[1]], [0, b[1]], [deep, b[1]], [deep, a[1]]], 9); } } this.tint = was;
  }
  /** An arch of [across, height] corners; pointed like a church window if `point`. */
  arch(mid, half, foot, spring, crown, point = false, n = 10) { const r = [[mid - half, foot], [mid + half, foot]]; for (let k = 0; k <= n; k++) { const t = k / n, x = 1 - 2 * t, y = point ? 1 - abs(x) ** 1.55 : sqrt(max(0, 1 - x * x)); r.push([mid + half * x, spring + (crown - spring) * y]); } return r; }
}

const steps = (a, b, d) => { const n = max(1, round((b - a) / d)); return Array.from({ length: n + 1 }, (_, k) => a + (b - a) * k / n); };

/** Height of the main cable at s, or null where there is none. */
function cable(b, g) {
  const [[t0, H0], [t1, H1]] = b.towers, [e0, e1] = b.ends, mid = (t0 + t1) / 2, top = min(H0, H1) - (b.tower === 'stone' ? 3.5 : 1.5), curve = (top - b.hang) / ((t1 - t0) / 2) ** 2, h0 = g.high(e0) + .6, h1 = g.high(e1) + .6;
  const side = (s, e, h, t) => { const L = abs(t - e), x = abs(s - e) / L, sag = b.straight ? .004 * L : curve * L * L / 4; return h + (top - h) * x - 4 * sag * x * (1 - x); };
  return s => s < e0 || s > e1 ? null : s < t0 ? side(s, e0, h0, t0) : s > t1 ? side(s, e1, h1, t1) : b.hang + curve * (s - mid) ** 2;
}

/** A truss standing along the bridge at o, from s0 to s1, its lower and upper edge low(s) and top(s). In detail made of bars, else one sheet on which the shader draws them. */
function truss(g, o, s0, s1, low, top, panel, fine, size = .5, how = 'warren', color = g.b.paint) {
  const at = steps(s0, s1, fine ? panel : max(panel, g.coarse || 0)), many = steps(s0, s1, panel).length - 1; if (!fine) { const k = many / (at.length - 1); g.color(color, TRUSS); for (let i = 1; i < at.length; i++) { const a = at[i - 1], b = at[i], n = g.O; for (const q of [1, -1]) g.face([g.spot(a, o + q * .01, low(a)), g.spot(b, o + q * .01, low(b)), g.spot(b, o + q * .01, top(b)), g.spot(a, o + q * .01, top(a))], n.map(v => v * q), [[(i - 1) * k, 0], [i * k, 0], [i * k, 1], [(i - 1) * k, 1]], size / ((top(a) + top(b) - low(a) - low(b)) / 2 || 1)); } return; }
  g.color(color, STEEL); for (let i = 1; i < at.length; i++) {
    const a = at[i - 1], b = at[i], m = (a + b) / 2; g.beam([a, o, low(a)], [b, o, low(b)], size, size * 1.1, g.O); g.beam([a, o, top(a)], [b, o, top(b)], size, size * 1.1, g.O); const w = size * .62;
    g.beam([b, o, low(b)], [b, o, top(b)], w, w, g.O);
    if (how === 'warren') { g.beam([a, o, low(a)], [m, o, top(m)], w, w, g.O); g.beam([m, o, top(m)], [b, o, low(b)], w, w, g.O); g.beam([m, o, low(m)], [m, o, top(m)], w * .7, w * .7, g.O); }
    else if (how === 'cross') { g.beam([a, o, low(a)], [b, o, top(b)], w * .8, w * .8, g.O); g.beam([a, o, top(a)], [b, o, low(b)], w * .8, w * .8, g.O); }
    else if (i % 2) g.beam([a, o, low(a)], [b, o, top(b)], w, w, g.O); else g.beam([a, o, top(a)], [b, o, low(b)], w, w, g.O);
    if (how !== 'cross') for (const [s, h] of [[a, low(a)], [a, top(a)]]) g.block(s, o, h - size * .9, h + size * .9, size * 2.4, size * 1.15, undefined, undefined, false);   // plates at the joints
  }
}

/** A row of lamps, on posts that stand at o and lean over the road towards `to`. */
function lamp(g, s, o, h, to, tall = 9, fine = true) {
  const q = sign(to - o) || 1; if (fine) { g.color('#8b9195', STEEL); g.beam([s, o, h], [s, o, h + tall], .16, .16, g.O); g.beam([s, o, h + tall], [s, o + q * 2, h + tall + .5], .09, .09, g.S); g.color('#f4ead2', LAMP); g.beam([s, o + q * 1.8, h + tall + .42], [s, o + q * 2.6, h + tall + .5], .28, .12, g.S, false, true); }
  g.lights.push(...g.spot(s, o + q * 2.2, h + tall + .3), 1);
}

/** The colour of a road that is this light in the aerial photo: asphalt is dark and cool, old concrete light and a little yellow. */
const soft = tone => 102 + (max(102, tone || 118) - 102) * .55;   // great bridges as dark as the raised roads that lead to them (second judge: "road deck pale")
const pavement = (grey, dim = 1) => { const v = max(102, grey || 118), k = max(0, min(1, (v - 100) / 70)); return '#' + [1 + .02 * k, 1, 1 - .045 * k].map(q => round(v * .82 * dim * q).toString(16).padStart(2, '0')).join(''); };   // darker than 102 is only shade in the photo, as around Grand Central
/** The roads, tracks and walkways of a great bridge between s0 and s1. */
function lanes(g, s0, s1, fine) {
  const { b } = g, at = steps(s0, s1, 20).flatMap(s => [s]), seen = new Set(); for (const s of at) seen.add(s);
  for (const [o0, o1, kind, dh, n, way] of b.decks) {
    if (dh < 0 && (s1 <= b.s[0] || s0 >= b.s[1])) continue;
    const w = o1 - o0, made = [ROAD, TRACK, b.name === 'Brooklyn' ? WOOD : PATH][kind], thick = kind === 2 ? .3 : .7, tint = [pavement(soft(b.tone), .84), '#5b5650', b.name === 'Brooklyn' ? '#81786b' : '#83807a'][kind], look = n + w / 100 + (way ? 0 : 100), from = way > 0 ? w : 0;   // the yellow line is to the left of the drivers
    for (let i = 1; i < at.length; i++) {
      const a = at[i - 1], c = at[i], ha = g.high(a) + dh, hc = g.high(c) + dh; g.color(tint, made); g.face([g.spot(a, o0, ha), g.spot(c, o0, hc), g.spot(c, o1, hc), g.spot(a, o1, ha)], [0, 1, 0], [[a, from], [c, from], [c, w - from], [a, w - from]], look);
      g.color(b.paint, UNDER, .8); g.face([g.spot(a, o0, ha - thick), g.spot(c, o0, hc - thick), g.spot(c, o1, hc - thick), g.spot(a, o1, ha - thick)], [0, -1, 0], [[a, 0], [c, 0], [c, w], [a, w]], w);
      for (const [o, q] of [[o0, -1], [o1, 1]]) { g.color(b.paint, STEEL); const n = g.O.map(v => v * q); g.face([g.spot(a, o, ha - thick), g.spot(c, o, hc - thick), g.spot(c, o, hc), g.spot(a, o, ha)], n, [[a, 0], [c, 0], [c, thick], [a, thick]], thick);
        const tall = kind === 2 ? 1.25 : 1.05, high = kind === 2 && abs(o) > 13 && dh === 0 && abs(o) === max(...b.decks.map(d => max(abs(d[0]), abs(d[1])))) ? 2.6 : tall;
        if (kind === 1 || finer.rail(g, a, c, o, dh, kind)) continue; g.color(kind === 2 ? b.name === 'Williamsburg' ? '#8f4b50' : '#7c868b' : '#9a9d9c', kind === 2 ? high > 2 ? FENCE : RAILING : RAILING); for (const e of [1, -1]) g.face([g.spot(a, o + e * .01, ha), g.spot(c, o + e * .01, hc), g.spot(c, o + e * .01, hc + high), g.spot(a, o + e * .01, ha + high)], g.O.map(v => v * e), [[a, 0], [c, 0], [c, high], [a, high]], high);
        if (kind === 0) { g.color('#8f9291', CONCRETE); const O = o - q * .22; for (const e of [1, -1]) g.face([g.spot(a, O + e * .16, ha), g.spot(c, O + e * .16, hc), g.spot(c, O + e * .08, hc + .82), g.spot(a, O + e * .08, ha + .82)], g.O.map(v => v * e), [[a, 0], [c, 0], [c, .82], [a, .82]], .82); g.face([g.spot(a, O - .08, ha + .82), g.spot(c, O - .08, hc + .82), g.spot(c, O + .08, hc + .82), g.spot(a, O + .08, ha + .82)], [0, 1, 0], [[a, 0], [c, 0], [c, .2], [a, .2]], .2); }
      }
    }
  }
  const main = b.decks.filter(d => d[2] === 0).sort((a, c) => c[3] - a[3]), up = main[0]?.[3] ?? 0, edge = main.filter(d => d[3] === up), o0 = min(...edge.map(d => d[0])), o1 = max(...edge.map(d => d[1]));
  for (let s = ceil(s0 / 42) * 42; s < s1; s += 42) { if (b.towers?.some(t => abs(t[0] - s) < 9)) continue; const list = main.length ? [[o0 + .1, 0], [o1 - .1, 0]] : b.kind === 'stone' ? [[-2.8, 0]] : []; for (const [o, to] of list) lamp(g, s + (o > 0 ? 21 : 0) > s1 ? s : s + (o > 0 ? 21 : 0), o, g.high(s) + up, to, main.length ? 8.5 : 4, fine); }
  if (!fine) return; g.color(b.paint, STEEL, .85); const low = s1 <= b.s[0] || s0 >= b.s[1] ? 0 : min(...b.decks.map(d => d[3])), a = min(...b.decks.map(d => d[0])), c = max(...b.decks.map(d => d[1]));   // beams under the road, and stringers between them
  for (const s of steps(s0, s1, b.every > 5 && b.every < 9 ? b.every : 6)) for (const dh of new Set([low, up])) { const h = g.high(s) + dh - 1.15; g.beam([s, dh === low ? a : o0, h], [s, dh === low ? c : o1, h], .32, .95, g.S, false); }
  for (const dh of new Set([low, up])) for (let o = (dh === low ? a : o0) + 1.4; o < (dh === low ? c : o1); o += 2.9) for (let i = 1; i < at.length; i++) g.beam([at[i - 1], o, g.high(at[i - 1]) + dh - .95], [at[i], o, g.high(at[i]) + dh - .95], .24, .5, g.O, false);
}

/** Two legs with struts between them, for a tower of steel: `legs` [o at the foot, o at the top, width, depth at the foot, depth at the top], `struts` [height of the lower edge, upper edge, rise of the arch under it]. */
function portal(g, s, foot, top, legs, struts, made = STEEL, extra = {}) {
  const { b } = g, [o0, o1, w, d0, d1] = legs, at = h => { const t = (h - foot) / (top - foot); return [o0 + (o1 - o0) * t, d0 + (d1 - d0) * t]; }; g.color(b.paint, made);
  for (const q of [-1, 1]) { g.block(s, q * o0, foot, top, d0, w, d1, w * .88, true, q * o1); if (extra.ribs) for (const e of [-1, 1]) { g.block(s + e * d0 * .28, q * o0, foot, top, d0 * .18, w + .5, d1 * .18, w * .88 + .5, false, q * o1, s + e * d1 * .28); } }
  for (const [h0, h1, rise = 0] of struts) { const [o, d] = at((h0 + h1) / 2), inner = o - w * .42, deep = d * .72; if (rise) { const r = [[-inner, h1], [inner, h1]], n = 14; for (let k = 0; k <= n; k++) { const x = 1 - 2 * k / n; r.push([inner * x, h0 - rise + rise * sqrt(max(0, 1 - abs(x) ** 2.4))]); } g.wall(r, [], s, deep); } else g.wall([[-inner, h0], [inner, h0], [inner, h1], [-inner, h1]], [], s, deep); }
  if (extra.cap) { g.color(b.paint, made, 1.05); for (const q of [-1, 1]) { g.block(s, q * o1, top, top + extra.cap, d1 * 1.08, w * 1.05, d1 * .7, w * .7); } }
  g.color('#c0392b', BEACON); for (const q of [-1, 1]) { g.block(s, q * o1, top + (extra.cap || 0), top + (extra.cap || 0) + 1.2, .7, .7); g.lights.push(...g.spot(s, q * o1, top + (extra.cap || 0) + 1.4), 3); }
}
/** Crossed bars that fill a frame of [o0, o1] x [h0, h1] at s. */
function crossed(g, s, o0, o1, h0, h1, w, fine = true, o2 = o0, o3 = o1) { g.beam([s, o0, h0], [s, o3, h1], w, w, g.S); g.beam([s, o1, h0], [s, o2, h1], w, w, g.S); if (fine) { g.beam([s, o0, h0], [s, o1, h0], w * 1.2, w * 1.2, g.S); g.beam([s, o2, h1], [s, o3, h1], w * 1.2, w * 1.2, g.S); } }

const TOWERS = {
  /** Brooklyn: limestone and granite, two pointed arches. */
  stone(g, s, H, deck) {
    const stone = '#86878a', light = '#97979a', foot = 5.5; g.color('#747577', STONE); g.block(s, 0, -1, foot, 20.5, 45.5, 19, 44); g.color(stone, STONE); g.block(s, 0, foot, deck - 1.2, 17.6, 43, 16, 41.4, false); g.color(light, STONE); g.block(s, 0, deck - 1.6, deck - .4, 17.4, 43.4, 17.4, 43.4);
    g.color(stone, STONE); const y0 = deck - .5, arches = [-8.05, 8.05].map(o => g.arch(o, 5.15, y0 + .02, deck + 19.5, deck + 35.2, true, 16)), h1 = H - 7.5; g.wall([[-20.3, y0], [20.3, y0], [20, h1], [-20, h1]], arches, s, 13.6);
    for (const q of [-1, 1]) for (const [o, w] of [[-17.6, 5.4], [0, 4.6], [17.6, 5.4]]) { g.block(s + q * 7.3, o, y0, h1 - 1.2, 1.7, w, 1.2, w * .94, true); g.color(light, STONE); g.block(s + q * 7.3, o, h1 - 1.2, h1 - .2, 2.2, w + .5); g.color(stone, STONE); }   // buttresses
    for (const q of [-1, 1]) { g.block(s, q * 21.2, foot, deck - 1.6, 8.6, 1.6, 7.6, 1.5); g.block(s, q * 20.6, deck - .4, h1 - 1.2, 6.8, 1.9, 5.6, 1.7); g.color(light, STONE); g.block(s, q * 20.6, h1 - 1.2, h1, 7.6, 2.5); g.block(s, q * 20.4, deck + 19, deck + 19.8, 14.6, 1.2); g.color(stone, STONE); }   // and those on its narrow sides, with a ledge where the arches begin
    for (const [a, h, d, w] of [[h1, 1.3, 15.6, 41.8], [h1 + 1.3, 3.4, 14.2, 40.4], [h1 + 4.7, .9, 15.4, 41.6], [h1 + 5.6, 1.0, 16.6, 42.8], [h1 + 6.6, .9, 15.2, 41.4]]) { g.color(h < 1.4 ? light : stone, STONE); g.block(s, 0, a, a + h, d, w); }
    g.color('#8d9298', STEEL); g.beam([s, 0, H], [s, 0, H + 11], .16, .16, g.S);
    const wave = [0, .5, -.25, .3], cloth = (from, to, a, c) => { for (let k = from; k < to; k++) { const p = (i, h) => g.spot(s + .1 + i * 2, wave[i], H + h - i * .12); for (const q of [-1, 1]) g.face([p(k, a), p(k + 1, a), p(k + 1, c), p(k, c)], g.O.map(v => v * q), [[0, 0], [2, 0], [2, c - a], [0, c - a]]); } };   // the flag
    for (let k = 0; k < 7; k++) { g.color(k % 2 ? '#d9d8d4' : '#a02a35', STEEL, 1.1); cloth(k < 4 ? 1 : 0, 3, 10.9 - k * .5 - .5, 10.9 - k * .5); } g.color('#2b3558', STEEL); cloth(0, 1, 8.9, 10.9);
  },
  steel(g, s, H, deck, fine) {   // Manhattan: four slender legs under the four cables
    const up = deck + 6.3, top = H - 5; g.color('#8a8780', STONE); g.block(s, 0, -1, 5, 27, 42, 25, 40); g.block(s, 0, 5, 13, 22, 38, 17, 36); g.color(g.b.paint, STEEL);
    for (const o of [-14.6, -6.1, 6.1, 14.6]) { g.block(s, o, 13, deck - 3, 7.6, 1.9, 6.2, 1.9, false); g.block(s, o, deck - 3, top, 6.2, 1.9, 4.4, 1.7); g.color(g.b.paint, STEEL, 1.12); for (const e of [-1, 1]) g.block(s + e * 2.4, o, deck - 3, top, .5, 2.3, .5, 2.0, false, o, s + e * 1.7); g.color(g.b.paint, STEEL); }
    for (const e of [-1, 1]) { for (const q of [-1, 1]) { const n = 5, a = up + 6, h = (top - 7 - a) / n; for (let k = 0; k < n; k++) crossed(g, s + e * 2, q * 6.1, q * 14.6, a + k * h, a + k * h + h, .42, fine); const l = (deck - 5 - 13) / 2; for (let k = 0; k < 2; k++) crossed(g, s + e * 2.8, q * 6.1, q * 14.6, 13 + k * l, 13 + k * l + l, .5, fine); }
      crossed(g, s + e * 2.8, -6.1, 6.1, 14, deck - 5, .55, fine); }
    g.wall([[-14.6, top - 6], [14.6, top - 6], [14.6, top], [-14.6, top]], [], s, 4.2); g.wall([[-5.2, top], ...Array.from({ length: 13 }, (_, k) => { const x = -1 + k / 6; return [5.2 * x, top - 14 + 6.5 * sqrt(max(0, 1 - x * x))]; }), [5.2, top]], [], s, 3.6); g.wall([[-14.6, up + 4.6], [14.6, up + 4.6], [14.6, up + 6.2], [-14.6, up + 6.2]], [], s, 3.4);
    g.color(g.b.paint, STEEL, 1.1); g.block(s, 0, top, top + 1.1, 7, 33); g.block(s, 0, top + 1.1, top + 2.4, 5.4, 31.6); for (const o of [-14.6, -6.1, 6.1, 14.6]) { g.block(s, o, top + 2.4, top + 4.6, 5.2, 2.6, 3.6, 1.8); g.block(s, o, top + 4.6, top + 7.4, 1.3, 1.3, .2, .2); }
    g.color('#c0392b', BEACON); g.block(s, 0, top + 2.4, top + 3.4, .7, .7); g.lights.push(...g.spot(s, 0, top + 4), 3);
  },
  lattice(g, s, H, deck, fine) {   // Williamsburg: two braced frames that lean on each other
    const top = H - 3, paint = g.b.paint; g.color('#8a8780', STONE); for (const q of [-1, 1]) g.block(s, q * 14, -1, 7, 24, 15, 21, 13); const leg = h => { const t = (h - 7) / (top - 7); return [8.6 - 5.0 * t ** .85, h < deck ? 16.4 - 6.6 * (h - 7) / (deck - 7) : 9.8]; }, at = [7, 16, 25, deck - 2, deck + 13, deck + 27, deck + 42, top];
    for (let i = 1; i < at.length; i++) { const [a, c] = leg(at[i - 1]), [d, e] = leg(at[i]); for (const q of [-1, 1]) for (const p of [-1, 1]) { g.color(paint, fine ? LACE : LACE); g.block(s + p * a, q * c, at[i - 1], at[i], 1.7, 1.7, 1.6, 1.6, false, q * e, s + p * d); }
      g.color(paint, STEEL); for (const p of [-1, 1]) { const open = at[i - 1] >= deck - 3 && at[i] < deck + 20; if (!open) crossed(g, s + p * (a + d) / 2, -c, c, at[i - 1], at[i], .7, fine, -e, e); else g.wall([[-e, at[i] - 1.6], [e, at[i] - 1.6], [e, at[i]], [-e, at[i]]], [], s + p * d, .8); }
      for (const q of [-1, 1]) { g.beam([s - a, q * c, at[i - 1]], [s + d, q * e, at[i]], .45, .45, g.O); g.beam([s + a, q * c, at[i - 1]], [s - d, q * e, at[i]], .45, .45, g.O); g.beam([s - d, q * e, at[i]], [s + d, q * e, at[i]], .6, .6, g.O); } }
    g.color(paint, STEEL, 1.08); g.block(s, 0, top, top + 1.2, 10, 23); for (const q of [-1, 1]) g.block(s, q * 9.6, top + 1.2, top + 3.6, 7, 4.6, 5, 3.4); for (const q of [-1, 1]) g.block(s, q * 9.6, top + 3.6, top + 8, .5, .5, .1, .1); g.color('#c0392b', BEACON); for (const q of [-1, 1]) g.lights.push(...g.spot(s, q * 9.6, top + 4.4), 3);
  },
  gwb(g, s, H, deck, fine) {   // George Washington: the bare steel frame that was to be covered with stone
    const top = H - 4, O = [-24.5, -19.5, -14.2, -7.1, 0, 7.1, 14.2, 19.5, 24.5], lean = h => 1 - .16 * max(0, h) / top, D = h => 9.4 - 2.2 * h / top, rows = []; g.color('#8f8b82', CONCRETE); for (const q of [-1, 1]) g.block(s, q * 19, -2, 4.5, 26, 17, 24, 15.5);
    for (let k = 0; k <= 14; k++) rows.push(4.5 + (top - 4.5) * k / 14); const arch = (h, o) => { const a = abs(o); if (h < deck - 10) { const c = deck - 13; return a < 13.4 && h < c - 9 * (1 - sqrt(max(0, 1 - (a / 14) ** 2))) - 3; } const c = top - 27; return a < 13.4 && h > deck - 2 && h < c - 15 * (1 - sqrt(max(0, 1 - (a / 14.2) ** 2))); };
    g.color(g.b.paint, STEEL); for (const p of [-1, 1]) for (let r = 1; r < rows.length; r++) {
      const a = rows[r - 1], c = rows[r], la = lean(a), lc = lean(c), sa = s + p * D(a), sc = s + p * D(c);
      for (let i = 0; i < O.length; i++) { const l = i && !arch((a + c) / 2, (O[i - 1] + O[i]) / 2), m = i < O.length - 1 && !arch((a + c) / 2, (O[i] + O[i + 1]) / 2); if (l || m) g.beam([sa, O[i] * la, a], [sc, O[i] * lc, c], i % 8 ? 1.05 : 1.5, 1.3, g.S); }
      for (let i = 1; i < O.length; i++) { if (arch((a + c) / 2, (O[i - 1] + O[i]) / 2)) continue; const o0 = O[i - 1] * la, o1 = O[i] * la, o2 = O[i - 1] * lc, o3 = O[i] * lc; g.beam([sa, o0, a], [sc, o3, c], .55, .55, g.S); g.beam([sa, o1, a], [sc, o2, c], .55, .55, g.S); g.beam([sc, o2, c], [sc, o3, c], .8, .9, g.S); } }
    for (let r = 1; r < rows.length; r++) for (const o of [-24.5, -14.2, 14.2, 24.5]) { const a = rows[r - 1], c = rows[r], la = lean(a), lc = lean(c); if (arch((a + c) / 2, o * .9) && abs(o) < 14) continue; g.beam([s - D(a), o * la, a], [s + D(c), o * lc, c], .5, .5, g.O); g.beam([s + D(a), o * la, a], [s - D(c), o * lc, c], .5, .5, g.O); g.beam([s - D(c), o * lc, c], [s + D(c), o * lc, c], .8, .8, g.O); }
    for (const p of [-1, 1]) for (const [c, rise, y] of [[top - 27, 15, deck + 14], [deck - 13, 9, 8]]) { let was = null; for (let k = 0; k <= 16; k++) { const x = -1 + k / 8, o = 13.6 * x * lean(c), h = c - rise * (1 - sqrt(max(0, 1 - x * x))), q = [s + p * D(c), o, h]; if (was) g.beam(was, q, 1.3, 1.6, g.S); was = q; } }
    g.color(g.b.paint, STEEL, 1.05); g.block(s, 0, top, top + 1.6, 16.5, 44); for (const q of [-1, 1]) g.block(s, q * 15.6, top + 1.6, top + 5, 11, 7, 7, 5); g.color('#c0392b', BEACON); for (const q of [-1, 1]) g.lights.push(...g.spot(s, q * 15.6, top + 6.5), 3);
  },
  steel2(g, s, H, deck) { g.color('#a9a59b', CONCRETE); for (const q of [-1, 1]) g.block(s, q * 20, -2, 6, 30, 22, 28, 20); const top = H - 6; portal(g, s, 6, top, [18.6, 15.4, 8.6, 15.5, 12.2], [[top - 17, top - 1.5, 7], [deck - 24, deck - 13, 8]], STEEL, { ribs: 1, cap: 5 }); },
  triborough(g, s, H, deck) { g.color('#99968f', CONCRETE); for (const q of [-1, 1]) { g.block(s, q * 15.6, -1, 8, 17, 12, 15, 10); g.block(s, q * 15.6, 8, 17, 12, 9, 10, 8); } const top = H - 4; portal(g, s, 17, top, [15.6, 14.9, 3.6, 7, 5.2], [[top - 9, top - 2.4, 0], [top - 20, top - 14.5, 0], [deck - 9.6, deck - 4.6, 0]], STEEL, { ribs: 1, cap: 6 }); g.color(g.b.paint, STEEL); for (const p of [-1, 1]) { crossed(g, s + p * 1.8, -13.6, 13.6, top - 14.5, top - 9, .8); crossed(g, s + p * 2.4, -13.8, 13.8, 18, deck - 9.6, .9); } },
  smooth(g, s, H, deck) { g.color('#99968f', CONCRETE); g.block(s, 0, -1, 7, 15, 38, 13, 36); const o = max(...g.b.cables), top = H - 1.5; portal(g, s, 7, top, [o + .9, o, 4.6, 6.4, 4.8], [[top - 9, top - 1.6, 9], [deck - (g.b.truss || 3) - 8.5, deck - (g.b.truss || 3) - 3, 5]], STEEL, { cap: 1.6 }); },
};

finer.kit = { MADE, TOWERS, portal, crossed, steps, cable };   // great-bridges.js builds with these
/** The big parts of a great bridge, always drawn: towers, piers, cables, hangers and anchorages. */
function frame(g, fine) {
  const { b } = g, deck = s => g.high(s), low = b.truss ? b.truss * (1 - (b.trussup ?? { stone: .62, steel: .95, triborough: .35 }[b.tower] ?? 0)) : 3.4;
  finer.more(g, fine);
  if (b.kind === 'hung') {
    for (const [s, H] of b.towers) (finer.tower(b) || TOWERS[b.tower])(g, s, H, deck(s), fine); const at = cable(b, g), [e0, e1] = b.ends;
    for (const o of b.cables) { g.color(b.rope?.[0] || (b.tower === 'stone' ? '#9b8f86' : b.paint), CABLE, 1.02); for (const [a, c] of [[e0, b.towers[0][0]], [b.towers[0][0], b.towers[1][0]], [b.towers[1][0], e1]]) g.rope(steps(a, c, fine ? 9 : 20).map(s => g.spot(s, o, at(s))), b.thick / 2, fine ? 8 : 5); }
    const every = b.every < 5 && !fine ? b.every * 2 : b.every; g.color(b.rope?.[1] || (b.tower === 'stone' ? '#a5968b' : '#8d9291'), MADE.WIRE); for (const o of b.cables) for (let s = ceil(e0 / every) * every; s < e1; s += every) {
      if (b.straight && (s < b.towers[0][0] || s > b.towers[1][0]) || b.towers.some(t => abs(t[0] - s) < 5)) continue; const h = at(s), d = deck(s) + (b.truss ? b.truss - low : 0) - .2; if (h === null || h < d + .6) continue; g.beam([s, o, d], [s, o, h], fine ? .07 : .09, fine ? .07 : .09, g.O); }
    if (b.stays) for (const [t, H] of b.towers) for (const o of b.cables) for (const q of [-1, 1]) for (let k = 2; k < 27; k += fine ? 1 : 2) { const s = t + q * k * 4.6; g.beam([t + q * 5, o, H - 4.5 - k * .1], [s, o, deck(s) + 1.5], .06, .06, g.O); }
    if (b.slant) for (const [t, H] of b.towers) for (const o of b.cables) for (const q of [-1, 1]) g.beam([t, o, H - 4], [t + q * 95, o, deck(t + q * 95) + .5], .16, .16, g.O);
    for (const o of [b.cables[0], b.cables.at(-1)]) for (let s = e0 + 8; s < e1; s += 13) { const h = at(s); if (h !== null) g.lights.push(...g.spot(s, o, h + .5), 2); }
    const rock = b.tower === 'stone' || b.tower === 'steel' || b.tower === 'lattice'; for (const [s, q] of [[b.s[0], -1], [b.s[1], 1]]) { const h = deck(s) - low - .3; if (h < 6 || finer.anchor(g, s, q, h)) continue; g.color(rock ? '#8c8780' : '#a5a198', rock ? STONE : CONCRETE); const L = b.tower === 'stone' ? 34 : 46, m = s + q * (L / 2 - 14), w = b.half * 2 + 5; if (rock) for (const e of [-1, 1]) { const arches = [-1, 1].map(k => g.arch(m + k * L * .24, L * .13, 0, h * .42, h * .62)); g.wall([[m - L / 2, 0], [m + L / 2, 0], [m + L / 2, h], [m - L / 2, h]], arches, e * (w / 2 - 2), 4, false); }
      g.block(m, 0, -.2, h, L - (rock ? 1 : 0), w - (rock ? 8 : 0), L - (rock ? 1 : 0), w - (rock ? 8 : 0)); if (rock) { g.color('#a09a90', STONE); g.block(m, 0, h - 1.4, h - .1, L + 1.4, w + 1.4); } }
    for (const s of b.piers || []) { const h = deck(s) - low; g.color(b.paint, STEEL); for (const q of [-1, 1]) for (const e of [-1, 1]) g.beam([s + e * 2.4, q * 10, 0], [s + e * 1.5, q * 9.4, h], .9, .9, g.O); for (let k = 0; k < 3; k++) { crossed(g, s, -9.7, 9.7, k * h / 3, (k + 1) * h / 3, .4); for (const q of [-1, 1]) g.beam([s - 2.2, q * 9.8, k * h / 3], [s + 1.8, q * 9.8, (k + 1) * h / 3], .35, .35, g.O); } }
  }
  if (b.kind === 'lever') for (const [s, H] of b.towers) {
    const w = b.panels[1], T = on(b.top, s), h = deck(s) - 2.2; if (h > 4) { if (b.plain) { g.color('#a39e94', CONCRETE); for (const q of [-1, 1]) g.block(s, q * w, -1, h, 6, 4.6, 4.4, 3.6); g.wall([[-w, h - 5], [w, h - 5], [w, h], [-w, h]], [], s, 3); } else { g.color('#8f8a82', STONE); g.wall([[-15.5, -1], [15.5, -1], [14.4, h - 1.6], [-14.4, h - 1.6]], [g.arch(0, 5.4, .5, h * .5, h * .72)], s, 9.5); g.color('#a19b91', STONE); g.block(s, 0, h - 1.6, h, 11, 31); } }
    g.color(b.paint, STEEL); for (const q of b.panels) { for (const e of [-1, 1]) g.beam([s + e * 1.6, q, h], [s + e * .9, q, T], .9, 1.1, g.O); for (let y = h + 5; y < T - 3 && !g.coarse; y += 6) { g.beam([s - 1.4, q, y], [s + 1.4, q, y + 3], .3, .3, g.O); g.beam([s + 1.4, q, y], [s - 1.4, q, y + 3], .3, .3, g.O); } if (!b.plain) { g.block(s, q, T, T + 3, 2.6, 2.2, 1.6, 1.4); g.block(s, q, T + 3, H, .9, .9, .12, .12); } }
    const clear = deck(s) + (b.plain ? 6.4 : 13); for (let k = 0, n = g.coarse ? 1 : 3; k < n; k++) crossed(g, s, -w, w, clear + (T - clear) * k / n, clear + (T - clear) * (k + 1) / n, .55); g.color('#c0392b', BEACON); g.lights.push(...g.spot(s, b.panels[0], H + .6), 3, ...g.spot(s, w, H + .6), 3);
  }
  if (b.kind === 'lift') for (const [s, H] of b.towers) {   // a span that is pulled up between two towers: weights hang behind them (by eye)
    const w = b.panels[1] + 1.6, h = deck(s), e = sign(s); g.color('#a39e94', CONCRETE); for (const q of [-1, 1]) g.block(s, q * w, -1.5, h - 1, 9, 6, 7, 4.6); g.wall([[-w, h - 6], [w, h - 6], [w, h - 2], [-w, h - 2]], [], s, 4);
    g.color(b.paint, STEEL); for (const q of [-1, 1]) { g.block(s, q * w, h - 1, H, 5.4, 2.6, 4.6, 2.3); g.block(s, q * w, H, H + 3.2, 6.4, 3, 5, 2.2); } g.block(s, 0, H - 4.5, H, 4.6, w * 2, 4.6, w * 2); g.color('#6b6f70', CONCRETE); g.block(s + e * 3.4, 0, H - 17, H - 7, 2.6, w * 2 - 5); g.color('#c0392b', BEACON); for (const q of [-1, 1]) g.lights.push(...g.spot(s, q * w, H + 3.8), 3);
  }
  if (b.tower === 'hell') for (const [s, q] of [[b.feet[0] - 14, -1], [b.feet[1] + 14, 1]]) {
    const h = deck(s); g.color('#948f87', STONE); g.block(s, 0, -1, 9, 25, 47, 23, 45); g.block(s, 0, 9, h - 2, 19.5, 41, 18, 38, false); g.wall([[-18.6, h - 2], [18.6, h - 2], [18, 68], [-18, 68]], [g.arch(-7, 5.6, h - 1.2, h + 9, h + 14.5), g.arch(7, 5.6, h - 1.2, h + 9, h + 14.5)], s, 17); g.color('#a5a097', STONE); g.block(s, 0, 68, 69.4, 19.6, 38.6); g.color('#948f87', STONE); g.block(s, 0, 69.4, 72, 16, 34); g.color('#a5a097', STONE); g.block(s, 0, 72, 73, 17.6, 36); for (const e of [-1, 1]) { g.color('#948f87', STONE); g.block(s, e * 13.6, 73, 76.5, 12, 8, 11, 7); }
  }
  if (b.kind === 'under' && b.pier) for (const [i, s] of b.feet.entries()) { const h = deck(s) - 1.4; g.color(b.pier, STONE); g.wall([[-b.half - 1.5, -1], [b.half + 1.5, -1], [b.half + .8, h], [-b.half - .8, h]], [g.arch(-b.half * .45, b.half * .26, 14, h * .55, h * .72), g.arch(b.half * .45, b.half * .26, 14, h * .55, h * .72)], s, 11); g.color(b.pier, STONE, 1.1); g.block(s, 0, h - 1.4, h, 12.5, b.half * 2 + 4); }
  if (b.kind === 'stayed') for (const [s, H] of b.towers) {
    const h = deck(s), w = b.half + 1.5, v = b.legs === 'v', out = v ? 2.6 : -1.6; g.color('#a7a59e', CONCRETE); g.block(s, 0, -1.5, 3.5, 17, w * 2 + 10, 16, w * 2 + 9); g.color(b.paint, CONCRETE); for (const q of [-1, 1]) { g.block(s, q * (w - (v ? 1.6 : 0)), 3.5, h - 2, 7, 4.2, 5.8, 3.4, false, q * w); g.block(s, q * w, h - 2, H, 5.8, 3.4, 3.8, 2.6, true, q * (w + out)); }
    g.wall([[-w, h - 5.5], [w, h - 5.5], [w, h - 2.4], [-w, h - 2.4]], [], s, 4.6); if (!v) { g.wall([[-w + 1, H - 24], [w - 1, H - 24], [w - 1, H - 20.5], [-w + 1, H - 20.5]], [], s, 3); }
    g.color('#e2e4e4', CABLE); const n = 14; for (const q of [-1, 1]) for (const e of [-1, 1]) for (let k = 1; k <= n; k++) { const far = e < 0 ? max(b.fan[0], s - (b.reach || 137)) : min(b.fan[1], s + (b.reach || 137)), x = s + (far - s) * (.10 + .90 * k / n), y = h + (H - h) * (.42 + .55 * k / n), t = (y - h) / (H - h); g.beam([s + e * 1.6, q * (w + out * t), y], [x, q * (b.half + .1), deck(x) + .3], .2, .2, g.O); if (k % 2) g.lights.push(...g.spot(x, q * b.half, deck(x) + 1), 2); }
    g.color('#c0392b', BEACON); for (const q of [-1, 1]) g.lights.push(...g.spot(s, q * (w + out), H + 1), 3);
  }
  if (b.kind === 'stone') {
    g.color('#928c82', STONE); const list = b.piers, w = b.half * 2; for (let i = 1; i < list.length; i++) { const a = list[i - 1], c = list[i], h = deck((a + c) / 2) - .8, r = (c - a) / 2 - 2.4, foot = max(0, h - 40), top = h - 2.2; g.wall([[a, foot], [c, foot], [c, h], [a, h]], [[[a + 2.4, foot + .01], [c - 2.4, foot + .01], ...Array.from({ length: 15 }, (_, k) => { const x = 1 - 2 * k / 14; return [(a + c) / 2 + r * x, top - r + r * sqrt(max(0, 1 - x * x))]; })]], 0, w, false); }
    for (const s of [b.feet[0] - 5, b.feet[1] + 4]) { g.color('#928c82', STONE); g.block(s, 0, -1, deck(s) - .8, 11, w + 3, 9.5, w + 1.4); } g.block((b.s[0] + b.feet[0]) / 2 - 5, 0, 0, deck(b.s[0]) - .8, abs(b.feet[0] - b.s[0]), w); g.block((b.s[1] + list.at(-1)) / 2, 0, 0, deck(b.s[1]) - .8, b.s[1] - list.at(-1), w); g.color('#a39d92', STONE); g.block((b.s[1] + b.feet[1]) / 2, 0, 0, .5, 4, w + 2);
  }
  if (b.kind === 'stone' || b.kind === 'under') {   // steel arches under the deck
    const feet = b.feet, ribs = b.ribs || [-2.6, 2.6]; for (let i = 1; i < feet.length; i++) {
      const pad = b.pier ? 5.5 : 0, a = feet[i - 1] + pad, c = feet[i] - pad, m = (a + c) / 2, R = (c - a) / 2, y = s => b.low + (b.crown - b.low) * (1 - ((s - m) / R) ** 2), deep = b.deep || 2; const at = steps(a, c, fine ? 6 : 12), panel = g.coarse || b.step || 9;
      for (const o of ribs) { if (deep > 3 && b.pier === undefined || deep > 3.8) truss(g, o, a, c, y, s => y(s) + deep * (1 + .35 * abs((s - m) / R)), 6, fine, .55, 'cross'); else { g.color(b.paint, STEEL); for (let k = 1; k < at.length; k++) g.beam([at[k - 1], o, y(at[k - 1]) + deep / 2], [at[k], o, y(at[k]) + deep / 2], .8, deep, g.O, false); }
        g.color(b.paint, STEEL); for (const s of steps(a, c, panel)) { const top = deck(s) - 1.2 - (b.decks.length > 1 && b.decks[1][3] < 0 ? 7 : 0), foot = y(s) + deep; if (top > foot + .8) g.beam([s, o, foot], [s, o, top], .55, .55, g.O); } }
      if (fine) for (const s of steps(a, c, panel)) for (let k = 1; k < ribs.length; k++) { g.beam([s, ribs[k - 1], y(s) + deep * .5], [s, ribs[k], y(s) + deep * .5], .35, .35, g.S); const top = deck(s) - 2; if (top > y(s) + 9) crossed(g, s, ribs[k - 1], ribs[k], y(s) + deep, top, .22, false); }
    }
    for (const s of b.posts || []) for (const o of ribs) { g.color(b.paint, STEEL); const h = deck(s) - 8; g.block(s, o, 0, h, 2.2, 1.6, 1.8, 1.4); } if (b.posts?.length) for (const s of b.feet) { g.color('#a39e94', CONCRETE); g.block(s, 0, -1, b.low + 2, 12, b.half * 2 + 3, 9, b.half * 2 + 1); }
  }
}

/** The long parts of a great bridge between s0 and s1: decks and trusses. */
function stretch(g, s0, s1, fine) {
  const { b } = g, deck = s => g.high(s); if (!g.coarse) { lanes(g, s0, s1, fine); finer.along(g, s0, s1, fine); }
  if (s1 <= b.s[0] || s0 >= b.s[1]) {   // the made-up way down
    const w = max(...b.decks.map(d => d[1])) - 1, v = min(...b.decks.map(d => d[0])) + 1, m = (v + w) / 2; for (const s of steps(s0, s1, 37.5).slice(0, -1)) { const h = deck(s) - 1.6; if (h < 5) continue; g.color('#a19d94', CONCRETE); g.block(s, m, h - 1.7, h, 2, w - v); for (const o of w - v > 16 ? [v + 3, m, w - 3] : [v + 2.5, w - 2.5]) g.block(s, o, -.3, h - 1.7, 1.7, 1.9); }
    g.color('#a19c91', CONCRETE); for (let s = s0; s < s1; s += 10) { const h = min(deck(s), deck(s + 10)); if (h > .8 && h < 7) g.block(s + 5, m, -.3, h - .6, 10, w - v + 1.4); }
    for (const o of [v, w]) { g.color(b.paint, STEEL); for (const s of steps(s0, s1, 20).slice(0, -1)) { const e = s + 20 > s1 ? s1 : s + 20; if (deck(e) > 5) g.beam([s, o, deck(s) - 1.2], [e, o, deck(e) - 1.2], .4, 1.2, g.O, false); } } return;
  }
  if (b.kind === 'hung') {
    const up = b.trussup ?? { stone: .62, steel: .95, triborough: .35 }[b.tower] ?? 0, T = b.truss; if (T) for (const o of b.tower === 'lattice' ? [-9.2, 9.2] : b.tower === 'gwb' || b.tower === 'steel2' ? [b.cables[0] + .9, b.cables.at(-1) - .9] : b.cables) truss(g, o, s0, s1, s => deck(s) - T * (1 - up) - .2, s => deck(s) + T * up - .2, b.tower === 'stone' ? 2.3 * (fine ? 2 : 2) : b.tower === 'lattice' ? 6.1 : max(b.every, 7), fine, b.tower === 'stone' ? .28 : b.tower === 'lattice' ? .42 : .55, b.tower === 'stone' || b.tower === 'lattice' ? 'cross' : 'warren');
    if (b.girder) { g.color(b.paint, STEEL); const at = steps(s0, s1, g.coarse || 20); for (const o of [-b.half + .6, b.half - .6]) for (let i = 1; i < at.length; i++) g.beam([at[i - 1], o, deck(at[i - 1]) - b.girder / 2 + .3], [at[i], o, deck(at[i]) - b.girder / 2 + .3], .5, b.girder, g.O, false); }
  }
  if (b.kind === 'lever') {
    const [t0, t1] = [b.towers[0][0], b.towers[1][0]], up = s => b.rise && s > t0 && s < t1 ? b.rise * (1 - ((s * 2 - t0 - t1) / (t1 - t0)) ** 2) : 0, low = s => deck(s) - 1.6 + up(s), top = s => on(b.top, s), at = steps(s0, s1, b.step);   // rise: between the towers the lower edge is an arch, too, and the road hangs from it
    if (b.rise) { g.color(b.paint, STEEL); for (const o of b.panels) { for (const s of at) if (up(s) > 3) g.beam([s, o, deck(s) - 1], [s, o, low(s)], .3, .3, g.O); for (let i = 1; i < at.length; i++) if (up((at[i - 1] + at[i]) / 2) > .1) g.beam([at[i - 1], o, deck(at[i - 1]) - 1.2], [at[i], o, deck(at[i]) - 1.2], .7, 1.6, g.O, false); } }
    for (const o of b.panels) {
      if (!fine) { truss(g, o, s0, s1, low, top, b.step, false, 1); continue; }
      g.color(b.paint, STEEL); for (let i = 1; i < at.length; i++) { const a = at[i - 1], c = at[i], left = b.towers.reduce((v, t) => abs(t[0] - (a + c) / 2) < abs(v - (a + c) / 2) ? t[0] : v, 1e9) < (a + c) / 2, tall = top(a) - low(a) > 26; g.beam([a, o, low(a)], [c, o, low(c)], .9, 1.1, g.O); g.beam([a, o, top(a)], [c, o, top(c)], .8, 1.0, g.O); g.beam([c, o, low(c)], [c, o, top(c)], .55, .6, g.O); if (left) g.beam([a, o, top(a)], [c, o, low(c)], .6, .6, g.O); else g.beam([a, o, low(a)], [c, o, top(c)], .6, .6, g.O);
        if (tall) { const m = (a + c) / 2, ym = left ? (top(a) + low(c)) / 2 : (low(a) + top(c)) / 2; g.beam([m, o, ym], [left ? a : c, o, low(left ? a : c)], .35, .35, g.O); g.beam([a, o, (low(a) + top(a)) / 2], [c, o, (low(c) + top(c)) / 2], .3, .3, g.O); }
        for (const [s, h] of [[a, low(a)], [a, top(a)]]) g.block(s, o, h - .9, h + .9, 2.2, 1.05, undefined, undefined, false); }
    }
    if (fine) { const [p, q] = b.panels, clear = b.plain ? 6.4 : 13; g.color(b.paint, STEEL); for (let i = 0; i < at.length; i++) { const s = at[i], T = top(s); g.beam([s, p, T], [s, q, T], .5, .6, g.S); if (i) { g.beam([at[i - 1], p, top(at[i - 1])], [s, q, T], .28, .28); g.beam([at[i - 1], q, top(at[i - 1])], [s, p, T], .28, .28); } if (T - deck(s) > clear + 3) crossed(g, s, p, q, max(deck(s) + clear, low(s), T - 9), T, .3, false); } }
  }
  if (b.kind === 'arch') {
    const m = (b.feet[0] + b.feet[1]) / 2, R = (b.feet[1] - b.feet[0]) / 2, y = s => b.low + (b.crown - b.low) * (1 - ((s - m) / R) ** 2), top = s => max(on(b.top, s), y(s) + 5), a = max(s0, b.feet[0]), c = min(s1, b.feet[1]); if (c - a > 4) {
      const at = steps(a, c, b.step); for (const o of b.panels) { truss(g, o, a, c, y, top, b.step, fine, b.tower === 'hell' ? 1.3 : 1.05, 'pratt'); g.color(b.paint, STEEL); for (const s of at) { const h = deck(s), l = y(s), t = top(s); if (l > h + 1.5) g.beam([s, o, h - 1], [s, o, l], .4, .4, g.O); else if (t < h - 2) g.beam([s, o, t], [s, o, h - 1], .5, .5, g.O); } }
      if (fine) { const [p, q] = b.panels; for (let i = 0; i < at.length; i++) for (const f of [y, top]) { const s = at[i], h = f(s); if (abs(h - deck(s) - 3) < 5) continue; g.beam([s, p, h], [s, q, h], .5, .5, g.S); if (i && abs(f(at[i - 1]) - deck(at[i - 1]) - 3) >= 5) { g.beam([at[i - 1], p, f(at[i - 1])], [s, q, h], .3, .3); g.beam([at[i - 1], q, f(at[i - 1])], [s, p, h], .3, .3); } } }
    }
    for (const q of [b.s[0], b.s[1]]) if (!b.tower && q >= s0 - 1 && q <= s1 + 1) { g.color('#a39e94', CONCRETE); for (const e of [-1, 1]) g.block(q > m ? b.feet[1] + 2 : b.feet[0] - 2, e * 12, -1, b.low + 3, 13, 9, 10, 7); g.block(q, -8, 0, deck(q) - 1.5, 4, 5, 3, 4); g.block(q, 8, 0, deck(q) - 1.5, 4, 5, 3, 4); }
  }
  if (b.kind === 'lift') { const a = max(s0, b.towers[0][0] + 3), c = min(s1, b.towers[1][0] - 3); if (c - a > 4) for (const o of b.panels) truss(g, o, a, c, s => deck(s) - 1.8, s => deck(s) + 9 + 3 * (1 - (s / 50) ** 2), b.step, fine, .8); }
  if (b.kind === 'stayed') { g.color(b.paint, STEEL, .9); const at = steps(s0, s1, g.coarse || 20); for (const o of [-b.half, b.half]) for (let i = 1; i < at.length; i++) g.beam([at[i - 1], o, deck(at[i - 1]) - 1.1], [at[i], o, deck(at[i]) - 1.1], .8, 2, g.O, false); }
}

/** A whole great bridge in about a thousand triangles, for phones as long as the camera is high up: decks, legs, cables and trusses, no hangers and no lamps. */
function afar(b) {
  const g = new Bridge(b), deck = s => g.high(s); g.coarse = b.kind === 'hung' ? 60 : 30;
  for (const dh of new Set(b.decks.map(d => d[3]))) {
    const own = b.decks.filter(d => d[3] === dh), at = steps(...span(b, dh), 45), o0 = min(...own.map(d => d[0])), o1 = max(...own.map(d => d[1])), T = own[0][2] === 2 ? .4 : 2.2;
    for (let i = 1; i < at.length; i++) {
      const a = at[i - 1], c = at[i], h = deck(a) + dh, k = deck(c) + dh, sheet = (p, q, x, y, n) => g.face([g.spot(a, p, h + x), g.spot(c, p, k + x), g.spot(c, q, k + y), g.spot(a, q, h + y)], n, [[a, 0], [c, 0], [c, 1], [a, 1]]);
      for (const [p, q, kind] of own) { g.color([pavement(soft(b.tone), .84), '#5b5650', b.name === 'Brooklyn' ? '#81786b' : '#83807a'][kind], [ROAD, TRACK, PATH][kind]); sheet(p, q, 0, 0, [0, 1, 0]); }
      g.color(b.paint, STEEL); sheet(o0, o1, -T, -T, [0, -1, 0]); sheet(o0, o0, -T, .9, g.O.map(v => -v)); sheet(o1, o1, -T, .9, g.O);
    }
  }
  if (b.kind !== 'hung') { frame(g, false); stretch(g, ...b.s, false); return g.geometry(); } stretch(g, ...b.s, false); const at = cable(b, g), [e0, e1] = b.ends, wide = max(...b.cables.map(abs));
  for (const [s, H] of b.towers) {
    const h = deck(s); if (b.tower === 'stone') { g.color(b.stone?.[0] || '#86878a', STONE); g.block(s, 0, -1, h - .5, 18, 43); g.wall([[-20.3, h - .5], [20.3, h - .5], [20, H], [-20, H]], [-8.05, 8.05].map(o => g.arch(o, 5.15, h - .4, h + 19.5, h + 35.2, true, 6)), s, 14); continue; }
    const w = { steel: 8.5, lattice: 4, gwb: 16, triborough: 4 }[b.tower] || 5, o = b.tower === 'gwb' ? 23.5 : b.tower === 'steel' ? 10.3 : wide, deep = b.tower === 'gwb' ? 15 : 7, t = H - 4; g.color('#99968f', CONCRETE); g.block(s, 0, -1, 6, deep * 1.8, o * 2 + w * 1.6);
    g.color(b.paint, STEEL); for (const q of [-1, 1]) g.block(s, q * o, 6, t, deep, w, deep * .75, w * .9); for (const [y, d] of [[t, 7], [(t + h) / 2 + 6, 4], [h - 4, 5], [h / 2, 3]]) g.block(s, 0, y - d, y, deep * .6, o * 2);
  }
  for (const o of b.cables) { g.color(b.tower === 'stone' ? '#9b8f86' : b.paint, CABLE); for (const [a, c] of [[e0, b.towers[0][0]], [b.towers[0][0], b.towers[1][0]], [b.towers[1][0], e1]]) g.rope(steps(a, c, 45).map(s => g.spot(s, o, at(s))), b.thick / 2, 3); }
  return g.geometry();
}
/** The great bridges for phones, from site/data/bridges-far.json: what plan() says, and the shape of each. */
export function distant(file) { return { ...plan({ ...file, tiles: {}, signs: [] }), shapes: file.great.map(b => afar(finer.fix(b))) }; }

/** Where someone can stand on a great bridge, as [from, to, height above the deck] across it: its walkways, else the edges of its upper road. */
function ledges(b) {
  const own = b.decks.filter(d => d[2] === 2); if (own.length) return own.map(d => [d[0] + .5, d[1] - .5, d[3]]); const top = max(...b.decks.map(d => d[3])), up = b.decks.filter(d => d[3] === top); return [[min(...up.map(d => d[0])) + .6, min(...up.map(d => d[0])) + 1.3, top], [max(...up.map(d => d[1])) - 1.3, max(...up.map(d => d[1])) - .6, top]];
}
const PIECE = 150;
/** Everything there is to build: of each great bridge its frame, and its stretches. */
export function plan(file) { return { great: file.great.map(b => { const [a, c] = b.s, reach = b.out ? b.out[0] * b.out[1] : 0, at = [...(reach < 0 ? steps(a + reach, a, PIECE).slice(0, -1) : []), ...steps(a, c, PIECE), ...(reach > 0 ? steps(c, c + reach, PIECE).slice(1) : [])]; return { name: b.name, x: b.at[0], y: b.at[1], way: b.way, half: b.half, s: b.s, wet: b.wet, paths: ledges(b), long: [at[0], at.at(-1)], high: b.high, top: max(...b.high, ...(b.towers || []).map(t => t[1]), b.crown || 0), pieces: at.slice(1).map((v, i) => [at[i], v]) }; }), tiles: Object.keys(file.tiles), above: file.above, signs: file.signs }; }
const SLICE = 40;
/** Sorts the triangles of a bridge's towers and cables into stretches of SLICE metres along it, so that a shadow map draws only the stretch that shows in it (seen() in light.js, which says what `parts` and `starts` are). */
function sliced({ position: P, index: I }, [u, v], [x, y]) {
  const n = I.length / 3, at = new Float32Array(n); if (!n) return {}; let lo = Infinity, hi = -Infinity; for (let t = 0; t < n; t++) { let s = 0; for (let k = 0; k < 3; k++) { const c = I[t * 3 + k] * 3; s += P[c] * u - P[c + 2] * v; } at[t] = s /= 3; if (s < lo) lo = s; if (s > hi) hi = s; }
  const m = floor((hi - lo) / SLICE) + 1, of = s => min(m - 1, floor((s - lo) / SLICE)), starts = new Uint32Array(m + 1), parts = new Float32Array(m * 5), out = new I.constructor(I.length); for (let t = 0; t < n; t++) starts[of(at[t]) + 1] += 3; for (let k = 0; k < m; k++) { starts[k + 1] += starts[k]; parts.set([1e9, 1e9, -1e9, -1e9, 0], k * 5); }
  const next = starts.slice(); for (let t = 0; t < n; t++) { const k = of(at[t]), b = k * 5; for (let c = 0; c < 3; c++) { const i = out[next[k]++] = I[t * 3 + c], X = P[i * 3] + x, Y = y - P[i * 3 + 2]; parts[b] = min(parts[b], X); parts[b + 1] = min(parts[b + 1], Y); parts[b + 2] = max(parts[b + 2], X); parts[b + 3] = max(parts[b + 3], Y); parts[b + 4] = max(parts[b + 4], P[i * 3 + 1]); } }
  return { index: out, parts, starts };
}
/** How far a deck goes. */
const span = ({ s: [a, c], out }, dh) => out && dh >= 0 ? out[0] < 0 ? [a - out[1], c] : [a, c + out[1]] : [a, c];
export function great(file, k, piece, fine) {
  const g = new Bridge(finer.fix(file.great[k])); if (piece) { stretch(g, ...piece, fine); return g.geometry(); } frame(g, fine); const whole = g.geometry();
  const traffic = g.b.decks.filter(d => d[2] === 0).map(([o0, o1, , dh, lanes, way]) => ({ lanes, wide: o1 - o0, way, path: steps(...span(g.b, dh), 20).flatMap(s => { const [x, h, z] = g.spot(s, (o0 + o1) / 2, g.high(s) + dh); return [x, -z, h]; }) })); return Object.assign(whole, { traffic }, sliced(whole, g.u, file.great[k].at));
}

/** Swaps the shared side of two triangles of `tri` (corners in `flat`) wherever that makes them less thin. Earcut's long splinters join corners far apart, so a deck that climbs would sag between them, below its own lanes. */
function plump(flat, tri) {
  const N = flat.length / 2, X = i => flat[i * 2], Y = i => flat[i * 2 + 1], turn = (a, b, c) => (X(b) - X(a)) * (Y(c) - Y(a)) - (Y(b) - Y(a)) * (X(c) - X(a)), sides = new Map(), set = t => { for (let k = 0; k < 3; k++) sides.set(tri[t + k] * N + tri[t + (k + 1) % 3], t + k); };
  for (let t = 0; t < tri.length; t += 3) set(t);
  const bend = (a, b, c) => { const x = X(a) - X(c), y = Y(a) - Y(c), u = X(b) - X(c), v = Y(b) - Y(c); return Math.atan2(abs(x * v - y * u), x * u + y * v); };   // the corner at c between a and b
  for (let round_ = 0, busy = true; busy && round_ < 12; round_++) { busy = false;
    for (let e = 0; e < tri.length; e++) { const t = e - e % 3, a = tri[e], b = tri[t + (e + 1) % 3], c = tri[t + (e + 2) % 3], f = sides.get(b * N + a); if (f === undefined) continue; const u = f - f % 3, d = tri[u + (f + 2) % 3];
      if (u === t || bend(a, b, c) + bend(a, b, d) < PI + 1e-3 || turn(c, a, d) * turn(c, d, b) <= 0 || turn(c, a, d) * turn(a, b, c) <= 0 || sides.has(c * N + d) || sides.has(d * N + c)) continue;
      sides.delete(a * N + b); sides.delete(b * N + a); tri[t] = c; tri[t + 1] = a; tri[t + 2] = d; tri[u] = c; tri[u + 1] = d; tri[u + 2] = b; set(t); set(u); busy = true; } }
  return tri;
}
/** Where tracks in the open lie below a deck that comes down to the ground beside them, because this map has no hills: the deck stays above the trains here. Per square, tracks as x, y, x, y ... in metres from its corner. */
const OVER = { '-11_-10': [[555, 422, 547, 410, 538, 399, 531, 388, 524, 375, 517, 364, 510, 352, 504, 340, 499, 329, 493, 316, 489, 304, 484, 292, 480, 280, 477, 268, 474, 250]] };   // St George, Staten Island
const mean = (a, b) => '#' + [1, 3, 5].map(i => (parseInt(a.slice(i, i + 2), 16) + parseInt(b.slice(i, i + 2), 16) >> 1).toString(16).padStart(2, '0')).join('');
const EMPTY = 3000;   // square metres of a deck without lanes from which on it shows the photo from above, if that is much of it
const within = (rings, x, y) => { let odd = false; for (const r of rings) for (let i = 0, j = r.length - 1; i < r.length; j = i++) if (r[i][1] > y !== r[j][1] > y && x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]) odd = !odd; return odd; };
const FREE = 6.2;   // metres from the rails to the top of such a deck
/** How high a deck has to be at a place, for the trains below. */
function above(tracks, x, y) {
  let d = 1e9; for (const t of tracks) for (let i = 2; i < t.length; i += 2) { const ax = t[i - 2], ay = t[i - 1], dx = t[i] - ax, dy = t[i + 1] - ay, k = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy))); d = min(d, hypot(ax + dx * k - x, ay + dy * k - y)); }
  const t = max(0, min(1, (d - 9) / 26)); return FREE * (1 - t * t * (3 - 2 * t));
}
/** The same for the shadow of a square of raised decks, across which roads run any way: in strips along its longer side. Its own list of triangles stays as it is, with the small parts last. */
export function strips(g, key) {
  const [i, j] = key.split('_').map(Number), P = g.position, b = [1e9, 1e9, -1e9, -1e9]; for (let k = 0; k < P.length; k += 3) { b[0] = min(b[0], P[k]); b[1] = min(b[1], P[k + 2]); b[2] = max(b[2], P[k]); b[3] = max(b[3], P[k + 2]); }
  const { index: cast, parts, starts } = sliced(g, b[2] - b[0] > b[3] - b[1] ? [1, 0] : [0, 1], [i * TILE, j * TILE]); return cast && { cast, parts, starts };
}
/** The banks that highways run on, as the laser scan of 2014 found them (tools/bridges/measured.py): a net of 8 m with the photo from above on it, and how much it looks like a wall (steeper than any slope of earth). b: heights in 10 cm, 0 where the ground is flat, row by row to the north, each less the one before. */
const NET = 8, SIDE = TILE / NET + 1;
function bank(g, b, P) {
  const h = new Float32Array(SIDE * SIDE), at = (i, j) => h[max(0, min(SIDE - 1, i)) * SIDE + max(0, min(SIDE - 1, j))], known = new Map(), corner = (i, j) => { const k = i * SIDE + j; if (!known.has(k)) { const x = (max(0, at(i - 1, j)) - max(0, at(i + 1, j))) / NET / 2, y = (max(0, at(i, j - 1)) - max(0, at(i, j + 1))) / NET / 2, l = hypot(x, y, 1), X = (i + .5) * NET, Y = (j + .5) * NET; const z = max(0, h[k]), step = max(...[[1, 0], [-1, 0], [0, 1], [0, -1]].map(([a, b]) => abs(max(0, at(i + a, j + b)) - z))) / NET; known.set(k, g.corner(P(X, Y, h[k]), [x / l, 1 / l, -y / l], [max(0, min(1, (step - .5) / .2)), 0, BANKED])); } return known.get(k); };
  for (let i = 0, k = 0; i < SIDE; i++) for (let j = 0, v = 0; j < SIDE; j++, k++) { v = v + b[k] & 255; h[k] = v ? v / 10 : -.4; }
  g.color('#6a6b52', ROAD); for (let i = 0; i < SIDE - 1; i++) for (let j = 0; j < SIDE - 1; j++) { const a = at(i, j), c = at(i + 1, j), d = at(i + 1, j + 1), e = at(i, j + 1); if (max(a, c, d, e) < .2) continue; const k = [corner(i, j), corner(i + 1, j), corner(i + 1, j + 1), corner(i, j + 1)]; if (abs(a - d) < abs(c - e)) g.i.push(k[0], k[1], k[2], k[0], k[2], k[3]); else g.i.push(k[0], k[1], k[3], k[1], k[2], k[3]); }
}
/** Which corners of an outline [x, y, h, wall] are worth keeping from kilometres away: without the others no edge moves by more than `off` metres, and none gets longer than 80 m, or hills would lift it unlike the ground. */
function spare(r, off = 1.5) {
  const n = r.length, keep = new Uint8Array(n); if (n < 5) return r; let far = 0, most = -1; for (let i = 0; i < n; i++) { const d = hypot(r[i][0] - r[0][0], r[i][1] - r[0][1]); if (d > most) { most = d; far = i; } if (!r[i][3] !== !r[(i + n - 1) % n][3]) keep[i] = 1; } keep[0] = keep[far] = 1;
  const go = (a, c) => {
    const A = r[a], C = r[c % n], x = C[0] - A[0], y = C[1] - A[1], l = x * x + y * y || 1; let worst = 0, at = -1;
    for (let i = a + 1; i < c; i++) { const p = r[i], dx = p[0] - A[0], dy = p[1] - A[1], t = max(0, min(1, (dx * x + dy * y) / l)), d = hypot(dx - x * t, dy - y * t, (p[2] - A[2] - (C[2] - A[2]) * t) * 1.5); if (d > worst) { worst = d; at = i; } }
    if (at > 0 && (worst > off || l > 6400)) { if (worst <= off) at = (a + c) >> 1; keep[at] = 1; go(a, at); go(at, c); }
  };
  let last = 0; for (let i = 1; i <= n; i++) if (i === n || keep[i]) { go(last, i); last = i; } return r.filter((_, i) => keep[i]);
}
/** A square of raised decks. Of the decks, sort 1 is green and sort 2 is a road on a bank, with no underside and no walls. Lanes with 4 in their flags run on a bank too. */
export function raised(b, fine, key, tones = '', black = false, banks = null, away = false) {
  const g = new Bag(), [ti, tj] = key.split('_').map(Number), over = OVER[key], bare = []; let at = 0; const u = () => { let v = 0, k = 1, c; do { c = b[at++]; v += (c & 127) * k; k *= 128; } while (c > 127); return v; }, n = () => { const v = u(); return v & 1 ? -(v + 1) / 2 : v / 2; };
  const line = (m, flags) => { const out = []; let x = 0, y = 0, h = 0; for (let i = 0; i < m; i++) { x += n(); y += n(); h += n(); out.push([x / 10, y / 10, over ? max(h / 10, above(over, x / 10, y / 10)) : h / 10, flags ? n() : 0]); } return out; };
  const plain = [], X = ti * TILE, Y = tj * TILE, steel = black || X < -2600 && Y < -3500 && X > -6500 || X < -1500 && Y > -3500 && Y < 500 && X > -5200, dam = '#a19c91', paint = black ? '#3c4143' : steel ? '#7f8a80' : '#8c9290', under = black ? 3.2 : steel ? 1.7 : 1.5, P = (x, y, h) => [x, h, -y];
  for (let d = n(), nth = 0; d > 0; d--) {
    const sort = n(), kind = sort === 1 ? 1 : 0, solid = sort === 2, rings = [], flat = [], holes = []; for (let r = n(); r > 0; r--) rings.push(line(n(), true)); rings.forEach((r, k) => { if (k) holes.push(flat.length / 2); for (const p of r) flat.push(p[0], p[1]); }); const all = rings.flat(), size = Math.abs(rings.reduce((t, r) => t + r.reduce((v, p, i) => { const q = r[(i + 1) % r.length]; return v + (p[0] * q[1] - q[0] * p[1]) / 2; }, 0), 0));
    if (over) for (const t of over) for (let i = 0; i < t.length; i += 2) if (within(rings, t[i], t[i + 1])) { holes.push(flat.length / 2); flat.push(t[i], t[i + 1]); all.push([t[i], t[i + 1], max(FREE, above(over, t[i], t[i + 1])), 0]); }   // a corner of its own above each bend of the track
    const tri = plump(flat, earcut(flat, holes)), up = [0, 1, 0], mine = kind ? null : finer.ends.tint(all, X, Y);   // mine: the paint of a great bridge whose approach this is
    g.color(kind ? '#7f7a6c' : solid ? '#595a5c' : banks ? '#6a6964' : pavement(102 + (max(102, parseInt(tones.substr(nth++ * 2, 2), 16) || 118) - 102) * .55), kind ? GREEN : ROAD); const k0 = g.p.length / 3; let k = all.map(p => g.corner(P(p[0], p[1], p[2]), up, [p[0] + X, p[1] + Y, 0])); for (let i = 0; i < tri.length; i += 3) g.i.push(k[tri[i]], k[tri[i + 1]], k[tri[i + 2]]); if (solid) { g.close(() => { g.color('#918c82', CONCRETE); for (const r of rings) for (let i = 0; i < r.length; i++) { const a = r[i], c = r[(i + 1) % r.length], l = hypot(c[0] - a[0], c[1] - a[1]); if (l > .3) g.face([P(a[0], a[1], max(-.3, a[2] - 1.4)), P(c[0], c[1], max(-.3, c[2] - 1.4)), P(c[0], c[1], c[2]), P(a[0], a[1], a[2])], [(c[1] - a[1]) / l, 0, (c[0] - a[0]) / l], [[0, 0], [l, 0], [l, 1.4], [0, 1.4]], 1.4); } }); continue; }   /* its edge, down to the bank */ if (!kind) bare.push({ rings, size, whole: size, from: k[0], n: k.length });
    if (all.some(p => p[2] > 3)) g.close(() => { g.color(mine || (steel ? '#6d7570' : '#8b877e'), UNDER, .8); k = all.map(p => g.corner(P(p[0], p[1], max(-.3, p[2] - (kind ? .9 : .5))), [0, -1, 0], [p[0], p[1], 0])); for (let i = 0; i < tri.length; i += 3) if (all[tri[i]][2] + all[tri[i + 1]][2] + all[tri[i + 2]][2] > 7) g.i.push(k[tri[i]], k[tri[i + 2]], k[tri[i + 1]]); });
    if (away && (kind || size > 40)) plain.push({ rings, kind, mine, from: k0 });
    for (const r of rings) {
      let area = 0; for (let i = 0; i < r.length; i++) { const a = r[i], c = r[(i + 1) % r.length]; area += a[0] * c[1] - c[0] * a[1]; } const turn = (area > 0) === (r === rings[0]) ? 1 : -1, N = r.length, side = i => { const a = r[(i + N) % N], c = r[(i + 1 + N) % N], x = c[0] - a[0], y = c[1] - a[1], l = hypot(x, y) || 1; return [y / l * turn, -x / l * turn, l]; }, miter = i => { const a = side(i - 1), c = side(i), x = a[0] + c[0], y = a[1] + c[1], l = max(.6, (x * x + y * y) / 2); return [x / l, y / l]; }; let along = 0;
      for (let i = 0; i < N; i++) {
        const a = r[i], c = r[(i + 1) % N], s = side(i), nn = [s[0], 0, -s[1]], back = nn.map(v => -v), l = s[2]; if (!a[3] || l < .02) { along += l; continue; } const m0 = miter(i), m1 = miter(i + 1), t = kind ? .25 : .38, A = [a[0] - m0[0] * t, a[1] - m0[1] * t], C = [c[0] - m1[0] * t, c[1] - m1[1] * t], tall = kind ? .5 : .92, f0 = a[2] < 3.4 ? -.2 : a[2] - under, f1 = c[2] < 3.4 ? -.2 : c[2] - under, ground = a[2] < 3.4 || c[2] < 3.4;
        const uv = [[along, 0], [along + l, 0], [along + l, c[2] + tall - f1], [along, a[2] + tall - f0]];
        if ((steel || mine) && !ground && !kind) { g.color(mine || paint, STEEL); g.face([P(a[0], a[1], f0), P(c[0], c[1], f1), P(c[0], c[1], c[2] - .3), P(a[0], a[1], a[2] - .3)], nn, uv, under); g.color('#a29e95', CONCRETE); g.face([P(a[0], a[1], a[2] - .3), P(c[0], c[1], c[2] - .3), P(c[0], c[1], c[2] + tall), P(a[0], a[1], a[2] + tall)], nn, [[along, 0], [along + l, 0], [along + l, tall], [along, tall]], tall); }
        else { g.color(ground ? dam : kind ? '#5d6664' : '#a6a299', kind && !ground ? STEEL : CONCRETE); g.face([P(a[0], a[1], f0), P(c[0], c[1], f1), P(c[0], c[1], c[2] + tall), P(a[0], a[1], a[2] + tall)], nn, uv, 4); }
        g.close(() => { g.color('#aaa69d', CONCRETE); g.face([P(A[0], A[1], a[2]), P(C[0], C[1], c[2]), P(C[0], C[1], c[2] + tall), P(A[0], A[1], a[2] + tall)], back, [[along, 0], [along + l, 0], [along + l, tall], [along, tall]], tall); g.color('#b3afa6', CONCRETE); g.face([P(a[0], a[1], a[2] + tall), P(c[0], c[1], c[2] + tall), P(C[0], C[1], c[2] + tall), P(A[0], A[1], a[2] + tall)], up, [[along, 0], [along + l, 0], [along + l, t], [along, t]], t); });
        if (fine || kind) { g.color('#8d9396', RAILING); const e = [(a[0] + A[0]) / 2, (a[1] + A[1]) / 2], q = [(c[0] + C[0]) / 2, (c[1] + C[1]) / 2], top = kind ? .75 : .42; for (const z of [1, -1]) g.face([P(e[0], e[1], a[2] + tall), P(q[0], q[1], c[2] + tall), P(q[0], q[1], c[2] + tall + top), P(e[0], e[1], a[2] + tall + top)], nn.map(v => v * z), [[along, 0], [along + l, 0], [along + l, top], [along, top]], top); }
        along += l;
      }
    }
  }
  const traffic = [];
  for (let w = n(); w > 0; w--) {
    const many = n(), wide = n() / 10, way = n(), flags = n(), sign_ = n(), pts = line(n()), N = pts.length, sides = pts.map((p, i) => { const a = pts[max(0, i - 1)], c = pts[min(N - 1, i + 1)], x = c[0] - a[0], y = c[1] - a[1], l = hypot(x, y) || 1; return [y / l, -x / l]; }); let along = chance(pts[0][0], pts[0][1]) * 12; const look = many + wide / 100 + (way ? 0 : 100); g.color(way < 0 ? '#ffffff' : '#eeeeee', MARKS); let was, next = 20 + 25 * chance(pts[0][1], pts[0][0]), path = [];
    for (let i = 0; i < N; i++) {
      const p = pts[i], s = sides[i], d = i ? hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) : 0; along += d; const row = [-1, 1].map(q => g.corner(P(p[0] + s[0] * q * wide / 2, p[1] + s[1] * q * wide / 2, p[2] + .03), [0, 1, 0], [along, wide / 2 + (way < 0 ? -q : q) * wide / 2, look])); if (was) g.i.push(was[0], was[1], row[0], row[0], was[1], row[1]); was = row; path.push(p[0], p[1], p[2]);
      if (i) while (next < d && flags & 3) { const t = next / d, a = pts[i - 1], x = a[0] + (p[0] - a[0]) * t, y = a[1] + (p[1] - a[1]) * t, h = a[2] + (p[2] - a[2]) * t, q = flags & 2 ? 1 : -1, ox = s[0] * q, oy = s[1] * q, e = wide / 2 + .7, bx = x + ox * e, by = y + oy * e; next += 44; if (h < 1.4) continue; const T = 9.5, S = [-s[1], 0, -s[0]];
        if (fine) { const was = g.tint; g.color('#8b9195', STEEL); g.bar(P(bx, by, h), P(bx, by, h + T), .16, .16); g.bar(P(bx, by, h + T), P(bx - ox * 2.4, by - oy * 2.4, h + T + .5), .09, .09, S); g.color('#f4ead2', LAMP); g.bar(P(bx - ox * 2.2, by - oy * 2.2, h + T + .42), P(bx - ox * 3, by - oy * 3, h + T + .5), .28, .12, S, true, false); g.tint = was; }
        g.lights.push(...P(bx - ox * 2.6, by - oy * 2.6, h + T + .3), 1); } next -= d;
    }
    if (sign_ && fine && N > 1) {   // the exit's number, beside the ramp
      const e = way < 0 ? N - 1 : 0, p = pts[e], q = pts[way < 0 ? N - 2 : 1], l = hypot(q[0] - p[0], q[1] - p[1]) || 1, fx = (q[0] - p[0]) / l, fy = (q[1] - p[1]) / l, rx = fy, ry = -fx, cx = p[0] + rx * (wide / 2 + .9), cy = p[1] + ry * (wide / 2 + .9), h = p[2] + 2.1, W = 2.5, H = 1.9; g.color('#8b9195', STEEL); for (const k of [-.8, .8]) g.bar(P(cx + rx * k, cy + ry * k, p[2] - .2), P(cx + rx * k, cy + ry * k, h + H), .12, .12);
      g.color('#1c5c3a', SIGN); g.face([P(cx - rx * W / 2 - fx * .1, cy - ry * W / 2 - fy * .1, h), P(cx + rx * W / 2 - fx * .1, cy + ry * W / 2 - fy * .1, h), P(cx + rx * W / 2 - fx * .1, cy + ry * W / 2 - fy * .1, h + H), P(cx - rx * W / 2 - fx * .1, cy - ry * W / 2 - fy * .1, h + H)], [-fx, 0, fy], [[0, 0], [1, 0], [1, 1], [0, 1]], sign_); g.color('#777c7e', STEEL); g.face([P(cx - rx * W / 2, cy - ry * W / 2, h), P(cx + rx * W / 2, cy + ry * W / 2, h), P(cx + rx * W / 2, cy + ry * W / 2, h + H), P(cx - rx * W / 2, cy - ry * W / 2, h + H)], [fx, 0, -fy], [[0, 0], [1, 0], [1, 1], [0, 1]], 1);
    }
    traffic.push({ lanes: many, wide, way, path, bank: !!(flags & 4) }); { let long = 0; for (let i = 1; i < N; i++) long += hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); const m = pts[N >> 1], b = N > 1 && bare.find(b => within(b.rings, (m[0] + pts[(N >> 1) - 1][0]) / 2, (m[1] + pts[(N >> 1) - 1][1]) / 2)); if (b) b.size -= long * (wide + 3); }
    if (fine && !(flags & 4)) { const mine = finer.ends.paint(X + pts[N >> 1][0], Y + pts[N >> 1][1]); g.color(mine || (steel ? '#6f7a72' : '#8d8a82'), steel || mine ? STEEL : CONCRETE, .86); const c = max(2, round(wide / 2.7)); for (let k = 0; k < c; k++) { const o = -wide / 2 + wide * (k + .5) / c; for (let i = 1; i < N; i++) { const a = pts[i - 1], p = pts[i], s = sides[i - 1], t = sides[i]; if (min(a[2], p[2]) < 3.4) continue; g.bar(P(a[0] + s[0] * o, a[1] + s[1] * o, a[2] - .5 - under * .3), P(p[0] + t[0] * o, p[1] + t[1] * o, p[2] - .5 - under * .3), .34, under * .6, null, false, false); } }
      const own = many > 0 && N > 1 && bare.find(b => within(b.rings, (pts[N >> 1][0] + pts[(N >> 1) - 1][0]) / 2, (pts[N >> 1][1] + pts[(N >> 1) - 1][1]) / 2)); if (own) (own.runs ??= []).push({ pts, sides, half: wide / 2, tint: g.tint, steel: steel || mine });
      g.close(() => { let run = 3.75; if (c > 1) for (let i = 1; i < N; i++) { const a = pts[i - 1], p = pts[i], d = hypot(p[0] - a[0], p[1] - a[1]), s = sides[i - 1], e = wide / 2 - wide / c / 2, long = P(p[0] - a[0], p[1] - a[1], 0).map(v => v / (d || 1)); for (; run < d; run += 7.5) { const q = run / d, h = a[2] + (p[2] - a[2]) * q, x = a[0] + (p[0] - a[0]) * q, y = a[1] + (p[1] - a[1]) * q; if (h < 4.4) continue;   // between the girders, every 7.5 m, a row of cross beams
        g.bar(P(x - s[0] * e, y - s[1] * e, h - .52 - under * .28), P(x + s[0] * e, y + s[1] * e, h - .52 - under * .28), steel || mine ? .1 : .28, under * (steel || mine ? .36 : .46), long, false, false); } run -= d; } }); }   // girders
  }
  // Where a deck is wider than its lanes, as between the two halves of a highway, girders lie under the rest of it too.
  for (const { rings, runs } of bare) if (runs) { const laid = []; g.close(() => { for (const { pts, sides, half, tint, steel } of runs) { g.tint = tint; for (let i = 1; i < pts.length; i++) { const a = pts[i - 1], p = pts[i], s = sides[i - 1], t = sides[i]; if (min(a[2], p[2]) < 4.4 || hypot(p[0] - a[0], p[1] - a[1]) < 1) continue;
    for (const q of [-1, 1]) for (let j = 1, was = half - 1.35; j < 6; j++) { const o = q * (half + 1.35 + (j - 1) * 2.7), A = [a[0] + s[0] * o, a[1] + s[1] * o], C = [p[0] + t[0] * o, p[1] + t[1] * o], m = [(A[0] + C[0]) / 2, (A[1] + C[1]) / 2]; if (![A, C, m].every(v => within(rings, v[0] + s[0] * q * .7, v[1] + s[1] * q * .7)) || laid.some(v => hypot(v[0] - m[0], v[1] - m[1]) < 1.9) || runs.some(r => r.pts !== pts && r.pts.some((e, k) => { if (!k) return false; const b = r.pts[k - 1], x = e[0] - b[0], y = e[1] - b[1], l = x * x + y * y || 1, u = max(0, min(1, ((m[0] - b[0]) * x + (m[1] - b[1]) * y) / l)); return hypot(b[0] + x * u - m[0], b[1] + y * u - m[1]) < r.half; }))) break;
      laid.push(m); g.bar(P(A[0], A[1], a[2] - .5 - under * .3), P(C[0], C[1], p[2] - .5 - under * .3), .34, under * .6, null, false, false); const L = hypot(p[0] - a[0], p[1] - a[1]), long = P(p[0] - a[0], p[1] - a[1], 0).map(v => v / L); for (let r = 3.75; r < L; r += 7.5) { const k = r / L, h = a[2] + (p[2] - a[2]) * k - .52 - under * .28, x = a[0] + (p[0] - a[0]) * k, y = a[1] + (p[1] - a[1]) * k; g.bar(P(x + s[0] * q * was, y + s[1] * q * was, h), P(x + s[0] * o, y + s[1] * o, h), steel ? .1 : .28, under * (steel ? .36 : .46), long, false, false); } was = abs(o); } } } }); }
  for (const b of bare) if (b.size > EMPTY && b.size > b.whole * .4) for (let i = b.from; i < b.from + b.n; i++) g.a[i * 3 + 2] = .25;   // squares, bus stations and the like: no lanes are known, so the photo shows them (bridges.js)
  for (let c = n(); c > 0; c--) {
    const x = n() / 10, y = n() / 10, turn = n() / 128 * PI, h = n() / 10, half = n() / 10, water = n(), k = n(), spots = Array.from({ length: k }, () => n() / 10), ox = cos(turn), oy = sin(turn), side = [ox, 0, -oy], along = [-oy, 0, -ox], top = h - under, P2 = (o, h) => P(x + ox * o, y + oy * o, h), r = min(half, 40);
    if (finer.ends.solid(X + x, Y + y)) continue; const mine = finer.ends.paint(X + x, Y + y), paint_ = mine || paint;   // no posts inside a stone approach
    // What hangs on the posts, all made up: a rain pipe beside every second row, boards with yellow and black stripes towards the traffic, and lamps below the cross beam. e: from the middle of a post to its face.
    const hung = e => { const nth = round(x / 7 + y / 11), at = (o, h, d) => P2(o, h).map((v, i) => v + along[i] * d), o = spots[nth & 1 ? 0 : k - 1]; if (top > 16) return; if (!(nth % 2)) { g.color('#5a605e', STEEL); g.bar(at(o + e * .4, .5, e + .08), at(o + e * .4, top - .2, e + .08), .15, .15, side, false, false); }
      if ((nth + 1) % 3) for (const d of [-1, 1]) for (const [h0, h1, c] of [[1.0, 2.05, '#d8a812'], [1.12, 1.30, '#171716'], [1.48, 1.66, '#171716'], [1.84, 1.98, '#171716']]) { g.color(c, WOOD); const p = at(o, h0, d * (e + (c === '#171716' ? .05 : .04))), q = at(o, h1, d * (e + (c === '#171716' ? .05 : .04))), w = .17; g.face([p.map((v, i) => v - side[i] * w), p.map((v, i) => v + side[i] * w), q.map((v, i) => v + side[i] * w), q.map((v, i) => v - side[i] * w)], along.map(v => v * d), [[.03, .2], [.05, .2], [.05, .3], [.03, .3]], .1); }
      for (let s = 1; s < k; s++) { const m = (spots[s] + spots[s - 1]) / 2; g.color('#3d4140', STEEL); g.bar(P2(m - .4, top - 1.42), P2(m + .4, top - 1.42), .34, .14, along, true, false); g.color('#fff6e0', LAMP); g.bar(P2(m - .33, top - 1.51), P2(m + .33, top - 1.51), .24, .05, along, true, false); } };
    g.close(() => { if ((steel || mine) && !water) { g.color(paint_, STEEL, .95); g.bar(P2(-r, top - .65), P2(r, top - .65), .5, 1.3, along, true, false); g.bar(P2(-r, top - .05), P2(r, top - .05), .8, .08, along, false, false); g.bar(P2(-r, top - 1.3), P2(r, top - 1.3), .8, .08, along, false, false); for (const o of spots) { g.color(paint_, STEEL); if (fine) { for (const e of [-1, 1]) g.bar([P2(o, 0)[0] + along[0] * e * .3, .6, P2(o, 0)[2] + along[2] * e * .3], [P2(o, 0)[0] + along[0] * e * .3, top - 1.3, P2(o, 0)[2] + along[2] * e * .3], .7, .07, side, false, false); g.bar(P2(o, .6), P2(o, top - 1.3), .08, .6, side, false, false); for (const e of [-1, 1]) if (abs(o + e * 1.6) < r) g.bar(P2(o + e * .2, top - 3.1), P2(o + e * 1.6, top - 1.35), .3, .22, along, false, false); } else g.bar(P2(o, 0), P2(o, top - 1.3), .7, .6, side, false, false); g.color('#8d8a83', CONCRETE); g.bar(P2(o, -.2), P2(o, .7), 1.1, 1.1, side, true, false); } if (fine) hung(.34); }
    else { g.color('#a19d94', CONCRETE); const w = water ? 2.2 : 1.35, cap = water ? 1.7 : 1.35; g.bar(P2(-r, top - cap / 2), P2(r, top - cap / 2), w + .25, cap, along, true, false); if (k === 1 && !water) { g.bar(P2(spots[0], -.2), P2(spots[0], top - cap), 2.6, w, side, false, false); } else for (const o of spots) { g.bar(P2(o, -.3), P2(o, top - cap), w, w, side, false, false); if (fine) g.bar(P2(o, -.3), P2(o, .5), w + .5, w + .5, side, true, false); } if (fine && !water && k > 1) hung(w / 2 + .02); if (water) { g.color('#8f8b82', CONCRETE); g.bar(P2(-r, .4), P2(r, .4), 4.6, 2.4, along, true, false); } } }, !water && top < 15);
  }
  if (banks?.length) bank(g, banks, P); finer.ends.under(g, key, fine, MADE, P, X, Y);
  if (away) g.apart(() => { for (const { rings, kind, mine, from } of plain) {   // from 2 km on: the deck and one wall below it, with few corners
    const few = rings.map(r => spare(r)).filter(r => r.length > 2), flat = [], holes = []; few.forEach((r, k) => { if (k) holes.push(flat.length / 2); for (const p of r) flat.push(p[0], p[1]); }); const all = few.flat(), tri = plump(flat, earcut(flat, holes));
    g.tint = g.t.slice(from * 4, from * 4 + 4); const k = all.map(p => g.corner(P(p[0], p[1], p[2]), [0, 1, 0], [p[0] + X, p[1] + Y, g.a[from * 3 + 2]])); for (const t of tri) g.i.push(k[t]);
    for (const r of few) {
      let area = 0; const N = r.length; for (let i = 0; i < N; i++) { const a = r[i], c = r[(i + 1) % N]; area += a[0] * c[1] - c[0] * a[1]; } const turn = (area > 0) === (r === few[0]) ? 1 : -1;
      for (let i = 0; i < N; i++) { const a = r[i], c = r[(i + 1) % N], l = hypot(c[0] - a[0], c[1] - a[1]); if (!a[3] || l < .5) continue; const tall = kind ? .9 : .92, ground = a[2] < 3.4 || c[2] < 3.4, f0 = a[2] < 3.4 ? -.2 : a[2] - under, f1 = c[2] < 3.4 ? -.2 : c[2] - under;
        g.color(ground ? dam : kind ? '#5d6664' : steel || mine ? mean(mine || paint, '#a29e95') : '#a6a299', kind && !ground ? STEEL : CONCRETE); g.face([P(a[0], a[1], f0), P(c[0], c[1], f1), P(c[0], c[1], c[2] + tall), P(a[0], a[1], a[2] + tall)], [(c[1] - a[1]) / l * turn, 0, (c[0] - a[0]) / l * turn], [[0, 0], [l, 0], [l, c[2] + tall - f1], [0, a[2] + tall - f0]], 4); }
    }
  } });
  return Object.assign(g.geometry(), { traffic });
}
