// Elevated lines from close by: steel columns and cross beams, girders, ties and rails with the sky between them, and the stations up there.
//
// railway.js draws the same lines as plain strips. Within `reach` metres of the camera this file takes over: in pieces of about 100 m, each with a simple shape, and
// a detailed one for what is closest. Every shape fades out by its distance while the next one is already there, so nothing jumps.
// Known: where the lines run, how many tracks they have, about how high they are, how long the trains are, and where the stairs of the subway's stations meet the
// street (tools/trains/stairs.py). Made up: the shapes of beams and platforms, the colour of the paint, and that platforms always lie outside the tracks.
import * as THREE from 'three';
import { bullet, at, under } from './network.js';
import { islands, moved, rows, RAMP } from './islands.js';
import { floored } from './railway.js';
import { light } from './light.js';
import { WORN } from './worn.js';

const MADE = { STEEL: 0, CONCRETE: 1, WOOD: 2, RAIL: 3, DECK: 4, ROOF: 5, TACTILE: 6, LAMP: 7, SIGN: 8, PLATFORM: 9, PANEL: 10, RAILING: 11, BED: 12, HOUSE: 13, STEPS: 14, COAT: 15 };
const { STEEL, CONCRETE, WOOD, RAIL, DECK, ROOF, TACTILE, LAMP, SIGN, PLATFORM, PANEL, RAILING, BED, HOUSE, STEPS, COAT } = MADE, { min, max, abs, hypot, floor, ceil, round, sign, sqrt } = Math;
const PIECE = 100, SPAN = 15, TIE = .6, FLOOR = 1.22;   // metres: length of a piece, from column to column, from tie to tie, and how high a platform lies above the rails
const PAINT = { 7: '#7b8b85', N: '#aaa79b', W: '#aaa79b', J: '#869288', Z: '#869288', M: '#869288', 1: '#909087', 2: '#99968b', 5: '#99968b', 3: '#949890', 4: '#87918d', 6: '#969890', D: '#a1a198', F: '#8a968e', L: '#909894', A: '#939189', Q: '#999f9a', B: '#999f9a' };
const railroad = route => /^(LI|MN|PA|NJ|AM)/.test(route);
/** How a stretch of line is built, from the line and the place. Where network.json says so (tools/trains/banks.py), it is a bank between two walls instead. */
export function build(routes, x, y, h) {
  const r = routes[0]; if (r.startsWith('MN') && x > 440 && x < 1300 && y > 7390 && y < 8990) return 'steel';   // Park Avenue's viaduct, from 111th Street to the Harlem River
  if (routes.every(railroad) || r === 'SI') return 'plain';
  if (r[0] === '7' && x > 1480 && x < 2900 && y < 1700 || r === 'H' || r === 'A' && y < -14000 || (r === 'F' || r === 'G') && h > 9.6 && y > -8000) return 'arch';
  return 'steel';
}
export const paint = routes => PAINT[routes[0][0]] || '#8f9385';
/** Where the columns stand, off the middle of the line. */
export const footing = half => half > 6 ? 7.2 : 3.4;
/** Where a great bridge carries the tracks, so that no columns stand below them: the Manhattan, Williamsburg and Hell Gate bridges, as in tools/bridges/great.py. Middle, direction, how far to either side along and across. */
const CARRIED = [[-3418, -2558, .391, -.92, 445, 22], [-1870, -1824, .929, -.371, 423, 22], [2365, 5835, .713, -.701, 180, 22]];
/** Steel arches that carry a station over a street: 125th Street on the 1 line. Middle and half the span; the shape is made up. */
const ARCHES = [[-707, 9504, 25.5]], arched = (x, y) => ARCHES.find(([a, b, r]) => hypot(x - a, y - b) < r + 2);
/** Stations that stand under a hall or shed that is drawn as a building, so they get no roof of their own. */
/** Stations with a second level of tracks above the first. The upper level is scenery: no train runs up there. */
const UPPER = new Set(['Queensboro Plaza']);
// Metro-North's Harlem-125th Street: the house below its tracks, on the north side of 125th Street. street: the middle of the crossing, from and to: metres from there along the line, read off the city's aerial photo of 2024 (the blocks, not the house itself, which the tracks hide); the look is from memory.
const HOUSES = { 'Harlem-125 St': { street: [926.5, 8340.5], from: 15.5, to: 51, roof: .36 } };
const SHEDS = new Set(['Coney Island-Stillwell Av', 'St George', 'Hoboken', 'Jamaica', 'Newark Penn Station']);
export const carried = (x, y) => !!arched(x, y) || CARRIED.some(([a, b, u, v, long, wide]) => abs((x - a) * u + (y - b) * v) < long && abs((y - b) * u - (x - a) * v) < wide);

/** A line cut out of the map, which can be walked along: s in metres from its start, `off` metres to the right. */
export class Way {
  constructor(pts) {
    const n = pts.length; this.pts = pts; this.cum = new Float64Array(n); this.side = [];
    for (let i = 1; i < n; i++) this.cum[i] = this.cum[i - 1] + hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); this.length = this.cum[n - 1];
    for (let i = 0; i < n; i++) {   // as in ribbon()
      const p = pts[i], a = pts[max(0, i - 1)], b = pts[min(n - 1, i + 1)]; let ux = p[0] - a[0], uy = p[1] - a[1], vx = b[0] - p[0], vy = b[1] - p[1]; const l = hypot(ux, uy), k = hypot(vx, vy); if (l) { ux /= l; uy /= l; } if (k) { vx /= k; vy /= k; }
      let tx = ux + vx, ty = uy + vy; const q = hypot(tx, ty) || 1; tx /= q; ty /= q; const m = min(1.8, 1 / max(.4, l && k ? tx * ux + ty * uy : 1)); this.side.push([ty * m, -tx * m]);
    }
  }
  find(s) { let lo = 0, hi = this.cum.length - 2; while (lo < hi) { const m = lo + hi + 1 >> 1; if (this.cum[m] <= s) lo = m; else hi = m - 1; } return lo; }
  /** [x, y, h, right x, right y] */
  at(s) { const i = this.find(s), L = this.cum[i + 1] - this.cum[i] || 1, t = max(0, min(1, (s - this.cum[i]) / L)), a = this.pts[i], b = this.pts[i + 1], u = this.side[i], v = this.side[i + 1]; return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t, s]; }
  /** Places between s0 and s1 where the line bends enough to need corners. */
  bends(s0, s1) {
    const out = [s0]; let was = this.at(s0); for (let i = this.find(s0) + 1; i < this.cum.length && this.cum[i] < s1 - .5; i++) {
      const s = this.cum[i]; if (s < out.at(-1) + .5) continue; const p = this.at(s), e = this.at(min(s1, this.cum[i + 1] ?? s1)), L = e && hypot(e[0] - was[0], e[1] - was[1]) || 1; const off = abs((p[0] - was[0]) * (e[1] - was[1]) - (p[1] - was[1]) * (e[0] - was[0])) / L, up = abs(p[2] - was[2] - (e[2] - was[2]) * (s - out.at(-1)) / max(1, min(s1, this.cum[i + 1] ?? s1) - out.at(-1)));
      if (off > .02 || up > .02 || abs(p[3] * was[4] - p[4] * was[3]) > .006) { out.push(s); was = p; }
    } out.push(s1); return out;
  }
}

/** Collects faces. Places are [x, height, z] in the scene, from the middle of the piece. */
class Frame {
  constructor(way, ox, oy) { this.way = way; this.ox = ox; this.oy = oy; this.p = []; this.n = []; this.t = []; this.a = []; this.i = []; this.color('#808080', STEEL); }
  color(c, made, shade = 1) { const v = parseInt(c.slice(1), 16); this.tint = [(v >> 16) * shade | 0, (v >> 8 & 255) * shade | 0, (v & 255) * shade | 0, made]; return this; }
  /** Four corners in turn, facing n. at: along and up of each, and the height of the whole face. */
  face(q, n, at, tall = 0) {
    const [a, b, c] = q, ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2], out = (uy * vz - uz * vy) * n[0] + (uz * vx - ux * vz) * n[1] + (ux * vy - uy * vx) * n[2] > 0, k = this.p.length / 3;
    for (let j = 0; j < 4; j++) { this.p.push(...q[j]); this.n.push(n[0], n[1], n[2]); this.t.push(...this.tint); this.a.push(at[j][0], at[j][1], tall); }
    if (out) this.i.push(k, k + 1, k + 2, k, k + 2, k + 3); else this.i.push(k, k + 2, k + 1, k, k + 3, k + 2);
  }
  /** A place on the line: s along it, off to the right, up above the rails. */
  spot(s, off, up, w) { const v = w || this.way.at(s); if (this.isle) off = moved(this.isle.of, off, v[5], this.isle.mid); return [v[0] + v[3] * off - this.ox, v[2] + up, -(v[1] + v[4] * off) + this.oy]; }
  /** Pull an outline of [off, up] along the line. Its corners go round against the clock, seen looking along the line; `open`: no face from the last to the first. */
  /** Bends, and where the tracks part round a platform in the middle (this.isle, see islands.js) a place every 6 m, so that the curve is followed. */
  bent(s0, s1) { const b = this.way.bends(s0, s1); if (!this.isle) return b; const { mid, of } = this.isle, out = []; b.forEach((s, k) => { out.push(s); if (k + 1 < b.length) for (let q = ceil(s / 6 + 1e-6) * 6; q < b[k + 1] - .5; q += 6) { const e = abs(q - mid) - of.half; if (e > -6 && e < RAMP + 6) out.push(q); } }); return out; }
  pull(ring, s0, s1, open = false, bends = this.bent(s0, s1)) {
    const w = bends.map(s => this.way.at(s)); for (let e = 0; e < ring.length - (open ? 1 : 0); e++) {
      const a = ring[e], b = ring[(e + 1) % ring.length], dx = b[0] - a[0], dy = b[1] - a[1], l = hypot(dx, dy); if (!l) continue;
      const flat = this.tint[3] === DECK || this.tint[3] === BED;
      for (let k = 0; k + 1 < w.length; k++) { const u = w[k], v = w[k + 1], r = hypot(u[3] + v[3], u[4] + v[4]) || 1, n = [dy / l * (u[3] + v[3]) / r, -dx / l, -dy / l * (u[4] + v[4]) / r], p0 = flat ? a[0] : 0, p1 = flat ? b[0] : l;
        this.face([this.spot(0, a[0], a[1], u), this.spot(0, a[0], a[1], v), this.spot(0, b[0], b[1], v), this.spot(0, b[0], b[1], u)], n, [[bends[k], p0], [bends[k + 1], p0], [bends[k + 1], p1], [bends[k], p1]], l); }
    }
  }
  /** The same for a plain box. sides: 1 bottom, 2 right, 4 top, 8 left. */
  run(x0, x1, y0, y1, s0, s1, sides = 15) { const c = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]; if (sides === 15) return this.pull(c, s0, s1); for (let k = 0; k < 4; k++) if (sides >> k & 1) this.pull([c[k], c[(k + 1) % 4]], s0, s1, true); }
  /** A bar between two places, w wide and t thick; `side` is the direction of its width. */
  bar(a, b, w, t, side, ends = false) {
    const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], L = hypot(...d) || 1, f = d.map(v => v / L); let r = side || [-f[2], 0, f[0]]; const m = hypot(...r) || 1; r = r.map(v => v / m); const u = [f[1] * r[2] - f[2] * r[1], f[2] * r[0] - f[0] * r[2], f[0] * r[1] - f[1] * r[0]];
    const c = (p, i, j) => [p[0] + r[0] * w / 2 * i + u[0] * t / 2 * j, p[1] + r[1] * w / 2 * i + u[1] * t / 2 * j, p[2] + r[2] * w / 2 * i + u[2] * t / 2 * j];
    for (const [i, j, k, l, n, wide] of [[1, -1, 1, 1, r, t], [-1, -1, -1, 1, r.map(v => -v), t], [-1, 1, 1, 1, u, w], [-1, -1, 1, -1, u.map(v => -v), w]]) this.face([c(a, i, j), c(b, i, j), c(b, k, l), c(a, k, l)], n, [[0, 0], [L, 0], [L, wide], [0, wide]], wide);
    if (ends) for (const [p, n] of [[a, f.map(v => -v)], [b, f]]) this.face([c(p, -1, -1), c(p, 1, -1), c(p, 1, 1), c(p, -1, 1)], n, [[0, 0], [w, 0], [w, t], [0, t]], t);
  }
  /** A flat sheet standing up between two places, seen from both sides. */
  sheet(a, b, y0, y1, lift = 0) { const dx = b[0] - a[0], dz = b[2] - a[2], L = hypot(dx, dz) || 1, n = [-dz / L, 0, dx / L]; for (const s of [1, -1]) this.face([[a[0], a[1] + y0, a[2]], [b[0], b[1] + y0, b[2]], [b[0], b[1] + y1, b[2]], [a[0], a[1] + y1, a[2]]].map(p => [p[0] + n[0] * s * .012, p[1] + lift, p[2] + n[2] * s * .012]), n.map(v => v * s), [[0, 0], [L, 0], [L, y1 - y0], [0, y1 - y0]], y1 - y0); }
  /** An upright box on the ground, turned as the line is there. */
  post(s, off, y0, y1, wide, deep, sides = 15) { const w = this.way.at(s); if (this.isle) off = moved(this.isle.of, off, s, this.isle.mid); const l = hypot(w[3], w[4]), rx = w[3] / l, rz = -w[4] / l, x = w[0] + w[3] * off - this.ox, z = -(w[1] + w[4] * off) + this.oy; this.pillar(x, z, rx, rz, y0, y1, wide, deep, sides); }
  pillar(x, z, rx, rz, y0, y1, wide, deep, sides = 15) {
    const c = (i, j, y) => [x + rx * wide / 2 * i - rz * deep / 2 * j, y, z + rz * wide / 2 * i + rx * deep / 2 * j], T = y1 - y0;
    for (const [i, j, k, l, n, w] of [[1, -1, 1, 1, [rx, 0, rz], deep], [-1, 1, -1, -1, [-rx, 0, -rz], deep], [1, 1, -1, 1, [-rz, 0, rx], wide], [-1, -1, 1, -1, [rz, 0, -rx], wide]]) this.face([c(i, j, y0), c(k, l, y0), c(k, l, y1), c(i, j, y1)], n, [[0, 0], [w, 0], [w, T], [0, T]], T);
    if (sides > 15) this.face([c(-1, -1, y1), c(1, -1, y1), c(1, 1, y1), c(-1, 1, y1)], [0, 1, 0], [[0, 0], [wide, 0], [wide, deep], [0, deep]], deep);
  }
  geometry() {
    const g = new THREE.BufferGeometry(), n = this.p.length / 3; g.setAttribute('position', new THREE.BufferAttribute(Float32Array.from(this.p), 3)); g.setAttribute('normal', new THREE.BufferAttribute(Int8Array.from(this.n, v => round(max(-1, min(1, v)) * 127)), 3, true));
    g.setAttribute('tint', new THREE.BufferAttribute(Uint8Array.from(this.t), 4, true)); g.setAttribute('at', new THREE.BufferAttribute(Float32Array.from(this.a), 3)); g.setIndex(new THREE.BufferAttribute(n > 65535 ? Uint32Array.from(this.i) : Uint16Array.from(this.i), 1)); g.computeBoundingSphere(); return g;
  }
}

/** The line itself, from s0 to s1. */
function line(f, c, s0, s1, fine, shift) {
  const { half, kind, steel } = c, tracks = half > 6 ? [-6, -2, 2, 6] : [-2, 2], foot = footing(half), way = f.way, edge = half - .1, dark = fine ? .8 : .85;
  // the columns: one frame every SPAN metres, moved aside where a street passes below; none under a short bridge from bank to bank
  const frames = [], bank = kind === 'bank', ground = kind === 'ground', wired = c.routes.every(r => /^(NJ|AM)/.test(r)), free = way.pts[0][3] && way.pts.at(-1)[3] && way.length < 60; if (!bank && !free && !ground) for (let k = ceil(s0 / SPAN - .5); (k + .5) * SPAN < s1; k++) frames.push(shift((k + .5) * SPAN)); const low = [];   // low: stretches that come down to the street
  const bends = way.bends(s0, s1); for (let k = 0; k + 1 < bends.length; k++) if (bank || min(way.at(bends[k])[2], way.at(bends[k + 1])[2]) < 3.6) low.push([bends[k], bends[k + 1]]);
  if (kind === 'steel') {
    f.color(steel, STEEL); for (const s of [-1, 1]) if (fine) { const x = s * (edge - .16); f.run(x - .02, x + .02, -1.30, .04, s0, s1, 10); f.run(x - .17, x + .17, .02, .07, s0, s1); f.run(x - .17, x + .17, -1.34, -1.29, s0, s1); } else f.run(min(s * edge, s * (edge - .3)), max(s * edge, s * (edge - .3)), -1.34, .06, s0, s1);
    if (!fine) { f.color('#4d463f', DECK); f.pull([[edge - .3, -.02], [-edge + .3, -.02]], s0, s1, true); f.pull([[-edge + .3, -.05], [edge - .3, -.05]], s0, s1, true); f.color(steel, STEEL, dark); for (const t of tracks) for (const r of [-.72, .72]) f.run(t + r - .06, t + r + .06, -.95, -.26, s0, s1, 11); }   // the girders under each track, which also throw a shadow
    else {
      for (let k = ceil(s0 / 1.5); k * 1.5 < s1; k++) for (const s of [-1, 1]) { const w = way.at(k * 1.5); f.bar(f.spot(0, s * (edge - .09), -1.29, w), f.spot(0, s * (edge - .09), .02, w), .10, .02, [w[3] * s, 0, -w[4] * s]); }   // stiffeners
      f.color(steel, STEEL, dark); for (const t of tracks) for (const r of [-.72, .72]) { f.run(t + r - .015, t + r + .015, -.95, -.26, s0, s1, 10); f.run(t + r - .14, t + r + .14, -.99, -.95, s0, s1); f.run(t + r - .14, t + r + .14, -.29, -.25, s0, s1, 11); }
      for (let k = ceil(s0 / 5); k * 5 < s1 - 5; k++) for (const t of tracks) f.bar(f.spot(k * 5, t - .72 * (k % 2 ? 1 : -1), -.9), f.spot(k * 5 + 5, t + .72 * (k % 2 ? 1 : -1), -.9), .10, .08);
    }
    for (const s of frames) { const w = way.at(s), h = w[2]; if (h < 3.6) continue; const len = hypot(w[3], w[4]), rx = w[3] / len, rz = -w[4] / len, along = [-rz, 0, rx], bare = h > 36 || carried(w[0], w[1]);   // on the great bridges the bridge carries the tracks
      f.color(steel, STEEL, .93); if (fine) { f.bar(f.spot(0, -edge + .2, -.70, w), f.spot(0, edge - .2, -.70, w), .03, 1.0, along); for (const u of [-.22, -1.20]) f.bar(f.spot(0, -edge + .2, u, w), f.spot(0, edge - .2, u, w), .36, .05, along); } else f.bar(f.spot(0, -edge + .2, -.72, w), f.spot(0, edge - .2, -.72, w), .34, 1.02, along);
      if (fine && h < 14 && !bare) for (const o of half > 6 ? [-4, 4] : [0]) { f.color('#3d4140', STEEL); f.bar(f.spot(0, o - .32, -1.33, w), f.spot(0, o + .32, -1.33, w), .3, .14, along, true); f.color('#fff6e0', LAMP); f.bar(f.spot(0, o - .27, -1.42, w), f.spot(0, o + .27, -1.42, w), .22, .05, along, true); }   // street lamps below the cross girder
      if (bare) continue; f.color(steel, STEEL);
      for (const q of [-1, 1]) {
        const x = q * foot; if (!fine) { f.post(s, x, 0, h - 1.2, .44, .44); f.bar(f.spot(0, x, -2.5, w), f.spot(0, x - q * 1.4, -1.2, w), .2, .2); f.bar(f.spot(0, x, -2.5, w), f.spot(0, x + q * .75, -1.2, w), .2, .2); continue; }
        for (const j of [-1, 1]) f.post(s + j * .20, x, .45, h - 1.2, .44, .04); f.post(s, x, .45, h - 1.2, .03, .38);   // an I, as seen from above
        for (let y = 1.2; y < h - 2.4; y += .62) for (const e of [-1, 1]) { const a = f.spot(s - .2, x + e * .2, 0), b = f.spot(s + .2, x + e * .2, 0), up = round(y / .62) % 2; a[1] = y + (up ? .5 : 0); b[1] = y + (up ? 0 : .5); f.bar(a, b, .07, .02, [0, 1, 0]); }   // lacing
        f.bar(f.spot(0, x - q * .2, -3.0, w), f.spot(0, x - q * 1.75, -1.24, w), .22, .10); f.bar(f.spot(0, x + q * .2, -2.4, w), f.spot(0, x + q * 1.0, -1.24, w), .22, .10); for (const j of [-1, 1]) f.bar(f.spot(s + j * .2, x, -2.7), f.spot(s + j * 1.7, x, -1.32), .18, .10);   // braces
        f.color('#8d8a83', CONCRETE); f.post(s, x, -.2, .45, .78, .78, 31);
        const n = round(s / SPAN) + round(w[0] / 7), band = (y0, y1, c, g = 0) => { f.color(c, COAT); for (const j of [-1, 1]) f.post(s + j * .20, x, y0, y1, .46 + g, .055 + g); f.post(s, x, y0, y1, .045 + g, .37); };   // what hangs on a column in a street: warning paint, a rain pipe, a parking sign (all made up)
        if (h < 14) { band(.46, 1.55, '#cfa81b'); if (n % 2) for (const y0 of [.72, 1.12]) band(y0, y0 + .2, '#1b1b1a', .012); }
        if ((n + (q > 0)) % 2 === 0) { f.color('#4f5552', STEEL); f.post(s - .31, x - q * .1, .45, h - 1.25, .1, .1); }
        if (n % 3 === 0 && q > 0 && h < 14) { const y0 = 2.2 - h, a = f.spot(s + .27, x - .2, y0), b = f.spot(s + .27, x + .2, y0), c = f.spot(s + .285, x - .2, y0), d = f.spot(s + .285, x + .2, y0); f.color('#e6e4dc', COAT); f.sheet(a, b, 0, .62); f.color(n % 2 ? '#b3261e' : '#1d6b3a', COAT); f.sheet(c, d, .44, .62); }
        f.color(steel, STEEL);
      }
      if (h > 13) for (let y = 3; y < h - 5; y += 6) { const a = f.spot(0, -foot, 0, w), b = f.spot(0, foot, 0, w), at = (p, y) => [p[0], y, p[2]]; f.bar(at(a, y), at(b, y + 5.4), .16, .12, along); f.bar(at(b, y), at(a, y + 5.4), .16, .12, along); f.bar(at(a, y - .3), at(b, y - .3), .22, .2, along); }
    }
  } else {
    const concrete = '#aea89c', arch = kind === 'arch'; f.color(concrete, CONCRETE); if (ground) { f.color('#6b655d', BED); f.pull([[half - .28, -.10], [half + .5, -.42]], s0, s1, true); f.pull([[-half - .5, -.42], [-half + .28, -.10]], s0, s1, true); }   // on the ground: a bed of ballast with sloping shoulders, no walls
    else { f.pull([[-half, -1.25], [half, -1.25], [half, .85], [half - .28, .85], [half - .28, -.12]], s0, s1, true); f.pull([[-half + .28, -.12], [-half + .28, .85], [-half, .85], [-half, -1.25]], s0, s1, true); }
    if (fine && !ground) for (const s of [-1, 1]) f.run(min(s * (half + .08), s * (half - .34)), max(s * (half + .08), s * (half - .34)), .85, .97, s0, s1);
    f.color('#6b655d', BED); f.pull([[half - .28, -.10], [-half + .28, -.10]], s0, s1, true); f.color(concrete, CONCRETE);
    for (let j = 0; j < frames.length; j++) { const s = frames[j], w = way.at(s), h = w[2]; if (h < 3.6 || h > 36) continue; const len = hypot(w[3], w[4]), along = [w[4] / len, 0, w[3] / len];
      if (wired && h > 9 && hypot(w[0] - 2365, w[1] - 5835) < 2900) {   // Hell Gate's approach (job 213): tall concrete piers 30 m apart, each two legs joined by a round arch below the deck
        if (round(s / SPAN - .5) % 2) continue; const leg = half - 1.5, rise = min(5, h * .22), open = leg - 1.3;
        for (const q of [-1, 1]) { f.post(s, q * leg, 0, h - 2.2, 2.6, 2.4); if (fine) f.post(s, q * leg, 0, 1.2, 3.2, 3.0, 31); for (let i = 0; i < 5; i++) { const x = open * sqrt(1 - ((i + .5) / 5) ** 2), y = -2.5 - rise * (1 - (i + .5) / 5); if (leg - 1.2 - x > .15) f.bar(f.spot(0, q * x, y, w), f.spot(0, q * (leg - 1.2), y, w), 2.2, rise / 5, along, true); } }
        f.bar(f.spot(0, -half - .3, -2.0, w), f.spot(0, half + .3, -2.0, w), 2.9, 1.0, along, true); continue; }
      f.bar(f.spot(0, -half + .25, -1.65, w), f.spot(0, half - .25, -1.65, w), 1.25, .85, along, true); for (const q of half > 6 ? [-1, 0, 1] : [-1, 1]) f.post(s, q * (half - 1.25), 0, h - 2.0, 1.15, 1.0);
      if (fine) for (const q of half > 6 ? [-1, 0, 1] : [-1, 1]) { f.post(s, q * (half - 1.25), 0, .5, 1.45, 1.3, 31); }
    }
    if (arch) for (let k = ceil(s0 / SPAN - .5) - 1; (k + .5) * SPAN < s1; k++) { const a = shift((k + .5) * SPAN), b = shift((k + 1.5) * SPAN), N = 10; if (way.at(max(0, min(way.length, a)))[2] > 36) continue;   // round arches between the piers, as on Queens Boulevard
      for (let j = 0; j < N; j++) { const u = a + (b - a) * j / N, v = a + (b - a) * (j + 1) / N, mid = (u + v) / 2; if (mid < s0 || mid >= s1 || u < 0 || v > way.length) continue; const deep = s => -1.25 - 2.3 * (1 - sqrt(max(0, 1 - (abs((s - a) / (b - a) * 2 - 1)) ** 2.4))), p = way.at(u), q = way.at(v), y0 = deep(u), y1 = deep(v); if (p[2] < 4.6) continue;
        for (const x of [half - .06, half - .55, -half + .06, -half + .55]) { const out = (abs(x) > half - .3 ? 1 : -1) * sign(x), l = hypot(p[3], p[4]); f.face([f.spot(0, x, y0, p), f.spot(0, x, y1, q), f.spot(0, x, -1.2, q), f.spot(0, x, -1.2, p)], [p[3] / l * out, 0, -p[4] / l * out], [[u, y0 + 4], [v, y1 + 4], [v, 2.8], [u, 2.8]], 3); }
        for (const x of [-1, 1]) f.face([f.spot(0, x * (half - .55), y0, p), f.spot(0, x * (half - .55), y1, q), f.spot(0, x * (half - .06), y1, q), f.spot(0, x * (half - .06), y0, p)], [0, -1, 0], [[u, 0], [v, 0], [v, .5], [u, .5]], .5); } }
  }
  if (wired && kind !== 'steel') {   // NJ Transit and Amtrak run under wires: a steel portal every 55 m, and over each track a carrying wire with the contact wire below (made up, as all of this)
    f.color('#59605f', STEEL); const x = half + (ground ? .9 : .15), top = 8.3;
    for (let k = ceil(s0 / 55); k * 55 < s1; k++) { const w = way.at(k * 55), l = hypot(w[3], w[4]), along = [w[4] / l, 0, w[3] / l]; for (const q of [-1, 1]) f.post(k * 55, q * x, w[2] + (ground ? -.3 : .8), w[2] + top, .26, .22, 31); f.bar(f.spot(0, -x, top - .25, w), f.spot(0, x, top - .25, w), .14, .30, along); if (fine) { f.bar(f.spot(0, -x, top - 1.15, w), f.spot(0, x, top - 1.15, w), .08, .10, along); for (const t of tracks) f.bar(f.spot(0, t, top - 1.15, w), f.spot(0, t, 6.02, w), .05, .05, along); } }
    if (fine) { f.color('#3a3d3d', RAIL); for (const t of tracks) for (let a = floor(s0 / 55) * 55; a < s1; a += 55) for (let j = 0; j < 4; j++) { const u = max(s0, a + j * 13.75), v = min(s1, a + (j + 1) * 13.75); if (v - u < .5) continue; const sag = e => 6.75 + 1.1 * (2 * (e - a) / 55 - 1) ** 2 * .5; f.bar(f.spot(u, t, sag(u)), f.spot(v, t, sag(v)), .035, .035); f.bar(f.spot(u, t, 5.95), f.spot(v, t, 5.95), .03, .03); if (j) f.bar(f.spot(u, t, 5.95), f.spot(u, t, sag(u)), .02, .02, [1, 0, 0]); } }
  }
  if (fine) {
    const ballast = kind !== 'steel', rail = tracks.length;
    for (const t of tracks) {
      f.color('#54493f', WOOD); for (let k = ceil(s0 / TIE); k * TIE < s1; k++) { const w = way.at(k * TIE), len = hypot(w[3], w[4]), along = [w[4] / len, 0, w[3] / len], long = !ballast && k % 6 === 0 && abs(t) > rail - 1 ? sign(t) * .45 : 0, tone = .82 + .3 * ((k * 37 + round(t) * 11 & 15) / 15); f.color(ballast ? '#8b867d' : '#5a4e43', ballast ? CONCRETE : WOOD, tone); f.bar(f.spot(0, t - 1.28 + min(0, long), ballast ? -.12 : -.15, w), f.spot(0, t + 1.28 + max(0, long), ballast ? -.12 : -.15, w), .23, .2, along, true); }
      f.color('#77716c', RAIL); for (const r of [-.7175 - .035, .7175 + .035]) { f.run(t + r - .036, t + r + .036, .055, .10, s0, s1, 14); f.run(t + r - .012, t + r + .012, -.03, .055, s0, s1, 10); } f.color('#4a3a30', CONCRETE); for (const r of [-.7525, .7525]) f.run(t + r - .07, t + r + .07, -.05, -.03, s0, s1, 14);
      if (kind !== 'plain' && !bank && !ground) { f.color('#51483f', WOOD); for (const r of [-1.12, 1.12]) f.run(t + r - .08, t + r + .08, -.05, .08, s0, s1, 14); }
      const x = t + sign(t) * (abs(t) > 4 || rail < 3 ? -1.46 : 1.46) * (rail < 3 ? 1 : 1); if (wired) continue; f.color('#6a625c', RAIL); f.run(x - .05, x + .05, .04, .16, s0, s1); f.color('#7a6c56', WOOD); f.run(x - .14, x + .14, .24, .28, s0, s1);   // the third rail under its board
    }
    if (!ballast) { 
      for (const s of [-1, 1]) for (const [a, b] of c.open(s0, s1, s)) { f.color('#6d6255', WOOD); f.run(min(s * (edge - .1), s * (edge - .95)), max(s * (edge - .1), s * (edge - .95)), .07, .12, a, b); f.color(c.steel, STEEL); for (const y of [.62, 1.12]) { f.run(s * edge - .022, s * edge + .022, y, y + .045, a, b); } for (let k = ceil(a / 2); k * 2 < b; k++) f.post(k * 2, s * edge, way.at(k * 2)[2] + .05, way.at(k * 2)[2] + 1.15, .05, .05); } }
  }
  for (const [a, b] of low) { f.color('#a39d92', CONCRETE); const u = way.at(a), v = way.at(b), n = hypot(u[3] + v[3], u[4] + v[4]) || 1; for (const s of [-1, 1]) { const x = s * (half - .02), p = f.spot(0, x, -.2, u), q = f.spot(0, x, -.2, v); f.face([[p[0], -.3, p[2]], [q[0], -.3, q[2]], [q[0], max(-.2, q[1]), q[2]], [p[0], max(-.2, p[1]), p[2]]], [(u[3] + v[3]) / n * s, 0, -(u[4] + v[4]) / n * s], [[a, 0], [b, 0], [b, v[2]], [a, u[2]]], 3);
      if (bank && max(u[2], v[2]) > 4.5) { const out = [(u[3] + v[3]) / n * s, 0, -(u[4] + v[4]) / n * s]; f.bar([p[0], p[1] - .35, p[2]], [q[0], q[1] - .35, q[2]], .3, .5, out); f.color('#958f84', CONCRETE); f.bar([p[0], .45, p[2]], [q[0], .45, q[2]], .36, 1.5, out); for (let k = ceil(a / 9); k * 9 < b; k++) { const w = way.at(k * 9); if (w[2] > 4.5) f.post(k * 9, s * (half + .1), 0, w[2] - .2, .9, .4); } f.color('#a39d92', CONCRETE); } } }   // a high wall of a bank: a coping, a darker foot and piers every 9 m, so that it is not one blank sheet (made up)
}

/** Where a platform begins beside a line of this half width, and how wide it is. */
const edge = half => half > 6 ? [7.62, 2.7] : [3.62, 3.1];
/** Platforms in the middle (islands.js): one between two tracks, or one on each side between the local and the express track. Offsets here are real ones, the tracks have already moved out. */
function isles(f, c, fine) {
  const { way, mid, long, steel, stone, slot, island } = c, frame = stone ? '#8f959a' : steel, y = FLOOR, was = f.isle, a = 0, b = way.length, covered = s => !c.shed && abs(s - mid) < long * c.roof; f.isle = null;
  for (const [m, e] of rows(island)) {
    f.color('#b3aea4', PLATFORM); f.run(m - e + .5, m + e - .5, y - .22, y, a, b, 4); f.color('#77736c', CONCRETE); f.run(m - e, m + e, y - .22, y - .02, a, b, 11); f.color('#d8ab1c', TACTILE); for (const q of [-1, 1]) f.run(min(m + q * e, m + q * (e - .5)), max(m + q * e, m + q * (e - .5)), y - .02, y + .003, a, b, 4);
    f.color(stone ? '#a39d92' : frame, stone ? CONCRETE : STEEL); for (const q of [-1, 1]) f.run(m + q * (e - .55) - .14, m + q * (e - .55) + .14, y - 1.25, y - .22, a, b);
    f.color('#5d6468', RAILING); for (const s of [a + .05, b - .05]) f.sheet(f.spot(s, m - e + .3, y), f.spot(s, m + e - .3, y), 0, 1.25);
    const u = max(a, mid - long * c.roof), v = min(b, mid + long * c.roof), r = e - .15;   // a roof like a shallow V, with its gutter in the middle
    if (c.upper) upper(f, c, m, e, fine); else if (!c.shed) { f.color('#7d8583', ROOF); f.pull([[m + r, y + 3.42], [m, y + 3.12], [m - r, y + 3.42]], u, v, true); f.color('#9da39f', ROOF, .8); f.pull([[m - r, y + 3.32], [m, y + 3.02], [m + r, y + 3.32]], u, v, true); f.color(frame, STEEL); for (const q of [-1, 1]) f.run(m + q * r - .03, m + q * r + .03, y + 3.22, y + 3.46, u, v); f.run(m - .07, m + .07, y + 2.9, y + 3.12, u, v); }
    for (let s = ceil((a + 1) / 6) * 6; s < b - 1; s += 6) { const w = way.at(s), up = w[2] + y, len = hypot(w[3], w[4]), along = [w[4] / len, 0, w[3] / len], turn = round(s / 6) % 6;
      if (covered(s)) {
        f.color(frame, STEEL); for (const x of e > 3 ? [m - .95, m + .95] : [m]) f.post(s, x, up, up + 3.0, .15, .15); for (const q of [-1, 1]) f.bar(f.spot(0, m + q * (r - .05), y + 3.28, w), f.spot(0, m, y + 2.98, w), .09, .16, along);
        f.color('#fff6e0', LAMP); for (const q of [-1, 1]) f.bar(f.spot(s + 2.2, m + q * e * .5, y + 3.0), f.spot(s + 3.8, m + q * e * .5, y + 3.0), .16, .07, null, true);
        if (slot && (turn === 1 || turn === 4)) { f.color('#101112', SIGN); const l = f.spot(0, m - .85, y, w), p = f.spot(0, m + .85, y, w); for (const g of [-1, 1]) f.face([[l[0], l[1] + 2.38, l[2]], [p[0], p[1] + 2.38, p[2]], [p[0], p[1] + 2.61, p[2]], [l[0], l[1] + 2.61, l[2]]].map(k => [k[0] + along[0] * g * .03, k[1], k[2] + along[2] * g * .03]), along.map(k => k * g), (g > 0 ? [[0, 0], [1, 0], [1, 1], [0, 1]] : [[1, 0], [0, 0], [0, 1], [1, 1]]), slot); }
        if (fine && turn === 3) for (const q of [-1, 1]) { f.color('#7b5b3a', WOOD); const x = m + q * .3, p = f.spot(s - .9, x, y + .45), k = f.spot(s + .9, x, y + .45); f.bar(p, k, .42, .06, null, true); if (q > 0) { const o = f.spot(s - .9, m, y + .83), n = f.spot(s + .9, m, y + .83); f.bar(o, n, .05, .32, null, true); } f.color('#33373a', STEEL); for (const j of [-.8, .8]) f.bar(f.spot(s + j, x, y), f.spot(s + j, x, y + .44), .06, .06, [1, 0, 0]); }
      } else if (turn % 3 === 0) { f.color('#5b6164', STEEL); f.post(s, m, up, up + 3.7, .1, .1); f.color('#fff6e0', LAMP); f.bar(f.spot(0, m - .95, y + 3.68, w), f.spot(0, m + .95, y + 3.68, w), .22, .09, along, true); }
    }
    if (fine) for (const g of c.hall || []) { f.color('#2a2a2a', STEPS); f.run(m - .6, m + .6, y, y + .012, g.s - 2.4, g.s + 2.4, 4); f.color('#5d6468', RAILING); for (const x of [m - .6, m + .6]) f.sheet(f.spot(g.s - 2.4, x, y), f.spot(g.s + 2.4, x, y), 0, 1.1); f.sheet(f.spot(g.s - 2.4, m - .6, y), f.spot(g.s - 2.4, m + .6, y), 0, 1.1); }   // stairs down to the hall
  }
  f.isle = was;
}

/** A second level above an island station: girders, a deck with rails, a platform and its roof, on columns that stand outside the lower tracks. */
function upper(f, c, m, e, fine) {
  const { way, mid, long, steel } = c, U = 5.7, W = c.half + (c.island?.B || 0) + .5, a = max(0, mid - long * .46), b = min(way.length, mid + long * .46), y = U + FLOOR, r = e - .15;
  f.color(steel, STEEL); for (const q of [-1, 1]) { f.run(q * W - .25, q * W + .25, U - 1.35, U + .05, a, b); f.run(m + q * (e - .7) - .2, m + q * (e - .7) + .2, U - 1.1, U - .1, a, b); }
  f.color('#4d463f', DECK); f.pull([[W, U - .08], [-W, U - .08]], a, b, true); f.pull([[-W, U - .14], [W, U - .14]], a, b, true);
  f.color('#6b6259', RAIL); for (const q of [-1, 1]) for (const g of [-.72, .72]) f.run(m + q * (e + 1.62) + g - .04, m + q * (e + 1.62) + g + .04, U - .08, U + .08, a, b, 14);
  f.color('#b3aea4', PLATFORM); f.run(m - e + .5, m + e - .5, y - .22, y, a, b, 4); f.color('#77736c', CONCRETE); f.run(m - e, m + e, U - .08, y - .02, a, b, 14); f.color('#d8ab1c', TACTILE); for (const q of [-1, 1]) f.run(min(m + q * e, m + q * (e - .5)), max(m + q * e, m + q * (e - .5)), y - .02, y + .003, a, b, 4);
  const u = mid - long * .3, v = mid + long * .3; f.color('#7d8583', ROOF); f.pull([[m + r, y + 3.42], [m, y + 3.12], [m - r, y + 3.42]], u, v, true); f.color('#9da39f', ROOF, .8); f.pull([[m - r, y + 3.32], [m, y + 3.02], [m + r, y + 3.32]], u, v, true);
  f.color('#5d6468', RAILING); for (const q of [-1, 1]) f.sheet(f.spot(a, q * W, U), f.spot(b, q * W, U), 0, 1.1); for (const s of [a, b]) f.sheet(f.spot(s, -W, U), f.spot(s, W, U), 0, 1.1);
  f.color(steel, STEEL); for (let s = a + 3; s < b; s += 12) { const w = way.at(s), up = w[2]; for (const q of [-1, 1]) f.post(s, q * W, 0, up + U - 1.3, .5, .5); f.post(s, m, up + FLOOR, up + U - 1.1, .3, .3); if (s > u && s < v) f.post(s, m, up + y, up + y + 3.05, .15, .15); f.bar(f.spot(0, -W, U - .7, w), f.spot(0, W, U - .7, w), .3, 1.1, [w[4], 0, w[3]]); }
}
/** The station house under the tracks: brick with green iron, doors and the name towards the street at its south end. */
function house(f, c, fine) {
  const { way, slot } = c, { street: [X, Y], from, to } = c.house, was = f.isle; f.isle = null; let s0 = 0, best = 1e9; for (let s = 0; s <= way.length; s++) { const w = way.at(s), d = hypot(w[0] - X, w[1] - Y); if (d < best) { best = d; s0 = s; } }
  const w0 = way.at(s0), ahead = way.at(min(way.length, s0 + 5)), north = ahead[1] > w0[1] ? 1 : -1, a = s0 + north * from, b = s0 + north * to, lo = min(a, b), hi = max(a, b), W = 8.4, top = -1.5, H = way.at(a)[2] + .15, brick = '#775547', iron = '#465a4d', len = hypot(w0[3], w0[4]), front = [ahead[0] - w0[0], 0, w0[1] - ahead[1]].map((v, i, l) => -v / hypot(...l) * north);
  f.color(brick, CONCRETE); f.run(-W, W, -H, top, lo, hi, 10); for (const s of [a, b]) f.sheet(f.spot(s, -W, -H), f.spot(s, W, -H), 0, H + top); f.color('#8d877c', CONCRETE); f.run(-W - .08, W + .08, -H, -H + .75, lo - .08, hi + .08, 10); f.color(iron, STEEL);
  for (const [y0, y1, out] of [[top - .55, top, .28], [-H + 4.0, -H + 4.3, .14]]) { f.run(-W - out, W + out, y0, y1, lo - out, hi + out); for (const s of [lo - out, hi + out]) f.sheet(f.spot(s, -W - out, y0), f.spot(s, W + out, y0), 0, y1 - y0); }
  const n = round((hi - lo) / 4.8); for (let k = 0; k <= n; k++) { const s = lo + (hi - lo) * k / n; for (const q of [-1, 1]) f.post(s, q * (W + .04), way.at(s)[2] - H, way.at(s)[2] + top, .22, .42); if (k < n) for (const q of [-1, 1]) for (const [y0, y1] of [[1.1, 3.6], [4.7, H - 2.4]]) if (y1 - y0 > .5) for (const [g, d, paint, made] of [[0, .03, '#b9ac93', CONCRETE], [.14, .05, '#2a3134', COAT]]) {   // two rows of windows in light frames
    const u = s + 1.2 + g, v = s + (hi - lo) / n - 1.2 - g, x = q * (W + d), y = -H; f.color(paint, made); f.face([f.spot(u, x, y + y0 + g), f.spot(v, x, y + y0 + g), f.spot(v, x, y + y1 - g), f.spot(u, x, y + y1 - g)], [w0[3] / len * q, 0, -w0[4] / len * q], [[0, 0], [v - u, 0], [v - u, y1 - y0], [0, y1 - y0]], 3); } }
  const at = (o, y, d) => { const p = f.spot(a, o, y - H); return p.map((v, i) => v + front[i] * d); }, wall = (o0, o1, y0, y1, d) => f.face([at(o0, y0, d), at(o1, y0, d), at(o1, y1, d), at(o0, y1, d)], front, [[0, 0], [abs(o1 - o0), 0], [abs(o1 - o0), y1 - y0], [0, y1 - y0]], y1 - y0);
  for (const o of [-5.6, 0, 5.6]) { f.color(iron, STEEL); wall(o - 1.65, o + 1.65, .15, 3.55, .10); f.color('#22282a', COAT); for (const e of [-.75, .75]) { wall(o + e - .66, o + e + .66, .25, 2.55, .13); wall(o + e - .66, o + e + .66, 2.7, 3.4, .13); } if (fine) { f.color('#fff6e0', LAMP); f.bar(at(o - 2.1, 2.7, .2), at(o - 2.1, 3.05, .2), .2, .2, null, true); } }
  f.color(iron, ROOF); f.bar(at(-W, 3.8, 1.0), at(W, 3.8, 1.0), 2.0, .14, front, true); if (fine) for (const o of [-8, -2.8, 2.8, 8]) { f.color(iron, STEEL); f.bar(at(o, 5.2, .1), at(o, 3.9, 1.8), .05, .05); }
  if (slot) { f.color('#101112', SIGN); const p = at(-2.2 * north, 4.5, .32), q = at(2.2 * north, 4.5, .32), up = v => [v[0], v[1] + .86, v[2]]; f.face([p, q, up(q), up(p)], front, [[0, 0], [.46, 0], [.46, 1], [0, 1]], slot); }
  f.isle = was;
}
/** A steel arch below a station, from one side of the street to the other: three ribs, posts up to the girders, struts between the ribs, stone feet. */
function arch(f, c, fine) {
  const { way, mid, steel } = c, R = c.arch, h = way.at(mid)[2], top = -1.5, n = fine ? 12 : 6, offs = [-(c.half - .7), 0, c.half - .7], y = u => top - .5 - (h + top - 1.6) * (u / R) ** 2, w0 = way.at(mid), len = hypot(w0[3], w0[4]), across = [w0[3] / len, 0, -w0[4] / len], along = [w0[4] / len, 0, w0[3] / len];
  f.color(steel, STEEL); for (const o of offs) for (let k = -n; k < n; k++) { const a = k / n * R, b = (k + 1) / n * R; f.bar(f.spot(mid + a, o, y(a)), f.spot(mid + b, o, y(b)), .5, fine ? .95 : 1.1, across, true); if (fine) f.bar(f.spot(mid + a, o, y(a) - .55), f.spot(mid + b, o, y(b) - .55), .62, .08, across, true); }
  for (let k = -n + 1; k < n; k++) { const u = k / n * R, s = mid + u; if (y(u) < top - .9) for (const o of offs) f.bar(f.spot(s, o, y(u)), f.spot(s, o, top), .3, .3, across); if (fine || k % 2 === 0) { f.bar(f.spot(s, offs[0], y(u)), f.spot(s, offs[2], y(u)), .24, .3, along); if (k < n - 1 && fine) { const v = (k + 1) / n * R; for (const [p, q] of [[0, 1], [1, 2]]) f.bar(f.spot(s, offs[k & 1 ? p : q], y(u)), f.spot(mid + v, offs[k & 1 ? q : p], y(v)), .12, .14, [0, 1, 0]); } } }
  f.color('#8d877c', CONCRETE); for (const q of [-1, 1]) for (const o of offs) f.post(mid + q * (R + .4), o, 0, 2.3, 2.4, 2.6);
}
/** A station: two platforms with roofs, the hall below them, and its stairs. */
function station(f, c, fine) {
  if (c.island) isles(f, c, fine); if (c.arch) arch(f, c, fine); if (c.house) house(f, c, fine);
  const { way, mid, long, cells, steel, stone, hall, slot } = c, frame = stone ? '#8f959a' : steel, y = FLOOR, roof = c.shed ? 0 : c.roof, covered = s => abs(s - mid) < long * roof, step = 5;
  for (const q of c.island ? [] : [-1, 1]) {
    // stretches where nothing is in the way
    const runs = []; for (let k = 0; k < cells.n; k++) if (cells[q][k]) { if (runs.length && runs.at(-1)[1] === cells.from + k * step && runs.at(-1)[2] === cells.half[k]) runs.at(-1)[1] += step; else runs.push([cells.from + k * step, cells.from + (k + 1) * step, cells.half[k]]); }
    const X = (a, b) => [min(q * a, q * b), max(q * a, q * b)];
    for (const [a, b, half] of runs) {
      const [out, wide] = edge(half), back = out + wide; if (b - a < 8) continue; f.color('#b3aea4', PLATFORM); f.run(...X(out + .5, back), y - .22, y, a, b, 4); f.color('#77736c', CONCRETE); f.run(...X(out, back), y - .22, y - .02, a, b, 1 + (q > 0 ? 8 : 2) + (q > 0 ? 2 : 8)); f.color('#d8ab1c', TACTILE); f.run(...X(out, out + .5), y - .02, y + .003, a, b, 4);
      f.color(stone ? '#a39d92' : frame, stone ? CONCRETE : STEEL); f.run(...X(back - .3, back - .02), y - 1.25, y - .22, a, b); if (fine) f.run(...X(out + .15, out + .4), y - .6, y - .22, a, b);
      for (const s of [a, b]) { const w = way.at(s), p = f.spot(0, q * (out + .3), y, w), r = f.spot(0, q * back, y, w); f.color('#5d6468', RAILING); f.sheet(p, r, 0, 1.25); }
      const spans = []; for (let s = a; s < b; s += step) { const on = covered(s + step / 2); if (spans.length && spans.at(-1)[2] === on) spans.at(-1)[1] = s + step; else spans.push([s, s + step, on]); }
      for (const [u, v, on] of spans) {
        const bends = way.bends(u, v); for (let k = 0; k + 1 < bends.length; k++) { const p = f.spot(bends[k], q * (back - .1), y), r = f.spot(bends[k + 1], q * (back - .1), y); f.color(on ? frame : '#6b7276', on ? PANEL : RAILING); f.sheet(p, r, 0, on ? 2.3 : 1.35); }
        if (on) { const lo = 3.0, hi = 3.35, A = out + .15, B = back + .25; f.color('#7d8583', ROOF); f.pull(q > 0 ? [[B, y + lo + .10], [A, y + hi + .10]] : [[-A, y + hi + .10], [-B, y + lo + .10]], u, v, true); f.color('#9da39f', ROOF, .8); f.pull(q > 0 ? [[A, y + hi], [B, y + lo]] : [[-B, y + lo], [-A, y + hi]], u, v, true); f.color(frame, STEEL); f.run(...X(A - .03, A + .03), y + hi - .12, y + hi + .14, u, v); f.run(...X(B - .03, B + .03), y + lo - .1, y + lo + .14, u, v); }
      }
      f.color(frame, STEEL); for (let s = ceil(a / 6) * 6; s < b; s += 6) { const w = way.at(s), up = w[2] + y, len = hypot(w[3], w[4]), along = [w[4] / len, 0, w[3] / len];
        if (covered(s)) { f.color(frame, STEEL); f.post(s, q * (back - .45), up, up + 3.08, .14, .14); f.bar(f.spot(0, q * (back + .2), y + 2.96, w), f.spot(0, q * (out + .2), y + 3.28, w), .09, .16, along); if (fine) f.bar(f.spot(0, q * (back - .45), y + 2.3, w), f.spot(0, q * (back - 1.35), y + 3.06, w), .07, .07, along); f.color('#fff6e0', LAMP); f.bar(f.spot(s + 2.2, q * (out + wide * .45), y + 2.98), f.spot(s + 3.8, q * (out + wide * .45), y + 2.98), .16, .07, null, true); }
        else if (round(s / 6) % 3 === 0) { f.color('#5b6164', STEEL); f.post(s, q * (back - .3), up, up + 3.6, .09, .09); f.bar(f.spot(0, q * (back - .3), y + 3.6, w), f.spot(0, q * (back - 1.4), y + 3.7, w), .06, .06, along); f.color('#fff6e0', LAMP); f.bar(f.spot(0, q * (back - 1.3), y + 3.63, w), f.spot(0, q * (back - 1.9), y + 3.66, w), .22, .09, along, true); }
        if (!stone && fine && w[2] > 3.6) { f.color(steel, STEEL, .9); f.bar(f.spot(0, q * (half - .15), -1.2, w), f.spot(0, q * (back - .25), y - 1.1, w), .14, .16, along); f.bar(f.spot(0, q * out, y - .34, w), f.spot(0, q * (back - .2), y - .34, w), .16, .24, along); }
        const turn = round(s / 6) % 6; if (slot && (turn === 1 || turn === 4) && (fine || covered(s))) {   // the name, on the wall and across the platform
          f.color('#101112', SIGN); const wd = 2.6, u = f.spot(s - wd / 2, q * (back - .16), y), v = f.spot(s + wd / 2, q * (back - .16), y), n = [-w[3] / len * q, 0, w[4] / len * q], ends = q > 0 ? [1, 0] : [0, 1]; f.face([[u[0], u[1] + 1.62, u[2]], [v[0], v[1] + 1.62, v[2]], [v[0], v[1] + 1.97, v[2]], [u[0], u[1] + 1.97, u[2]]], n, [[ends[0], 0], [ends[1], 0], [ends[1], 1], [ends[0], 1]], slot);
          if (turn === 4 && covered(s)) { const l = f.spot(0, q * (out + .75), y, w), r = f.spot(0, q * (out + 2.35), y, w); for (const g of [-1, 1]) f.face([[l[0], l[1] + 2.42, l[2]], [r[0], r[1] + 2.42, r[2]], [r[0], r[1] + 2.64, r[2]], [l[0], l[1] + 2.64, l[2]]].map(p => [p[0] + along[0] * g * .03, p[1], p[2] + along[2] * g * .03]), along.map(v => v * g), (g * q > 0 ? [[0, 0], [1, 0], [1, 1], [0, 1]] : [[1, 0], [0, 0], [0, 1], [1, 1]]), slot); }
        }
        if (fine && turn === 3 && covered(s)) { f.color('#7b5b3a', WOOD); const u = f.spot(s - .9, q * (back - .55), y + .45), v = f.spot(s + .9, q * (back - .55), y + .45); f.bar(u, v, .42, .06, null, true); f.bar([u[0], u[1] + .38, u[2]], [v[0], v[1] + .38, v[2]], .05, .3, null, true); f.color('#33373a', STEEL); for (const j of [-.8, .8]) f.bar(f.spot(s + j, q * (back - .75), y), f.spot(s + j, q * (back - .75), y + .44), .06, .06, [1, 0, 0]); }
      }
    }
  }
  if (!hall) return;
  const deep = 4.35, W = min(c.half - .5, 5.6); for (const g of hall) {
    const w = way.at(g.s), h = w[2], floor_ = h - deep; if (floor_ < 3.4) continue; f.color(frame, HOUSE); f.run(-W, W, -deep, -1.36, g.a, g.b, 10); f.color('#6f6b64', CONCRETE); f.run(-W - .15, W + .15, -deep - .25, -deep, g.a - .1, g.b + .1, 11);
    for (const s of [g.a, g.b]) { const v = way.at(s), p = f.spot(0, -W, -deep, v), r = f.spot(0, W, -deep, v); f.color(frame, HOUSE); f.sheet(p, r, 0, deep - 1.36); }
    if (fine) { f.color(frame, STEEL, .85); for (const x of [-W + .4, W - .4]) f.run(x - .14, x + .14, -deep - .8, -deep - .25, g.a, g.b); for (let s = g.a + .4; s < g.b; s += 2.6) { const v = way.at(s); f.bar(f.spot(0, -W + .4, -deep - .47, v), f.spot(0, W - .4, -deep - .47, v), .16, .42, [v[4], 0, v[3]]); } }   // girders and joists under the hall's floor
    if (fine && !c.island) for (const q of [-1, 1]) if (cells[q][floor((g.s - cells.from) / step)]) {   // stairs up to the platform
      const [out] = edge(cells.half[floor((g.s - cells.from) / step)]), x0 = q * (out + 1.0), x1 = q * (out + 2.2); f.color('#2a2a2a', STEPS); f.run(min(x0, x1), max(x0, x1), y, y + .012, g.s - 2.4, g.s + 2.4, 4); f.color('#5d6468', RAILING); for (const x of [x0, x1]) f.sheet(f.spot(g.s - 2.4, x, y), f.spot(g.s + 2.4, x, y), 0, 1.1); f.sheet(f.spot(g.s - 2.4, x0, y), f.spot(g.s - 2.4, x1, y), 0, 1.1); }
    for (const d of g.doors) {
      const p = way.at(d.s), l = hypot(p[3], p[4]), rx = p[3] / l, ry = p[4] / l, fx = -ry * d.dir, fy = rx * d.dir, X = d.x - f.ox, Z = -d.y + f.oy, to = (a, b, h) => [X + fx * a + rx * b, h, Z - fy * a - ry * b], side = [rx, 0, -ry], inner = -sign(d.off) * max(0, abs(d.off) - W);
      if (d.kind === 1) { f.color('#7d8a90', HOUSE); f.pillar(X, Z, rx, -ry, -.15, h + 4.4, 2.3, 2.5); f.color('#6b7074', STEEL); f.pillar(X, Z, rx, -ry, h + 4.4, h + 4.55, 2.6, 2.8, 31); continue; }
      if (floor_ > 9 || d.kind === 2) { if (floor_ > 9 || abs(d.off) > W + 1) { const top_ = floor_ > 9 ? floor_ + 3 : 4.2; f.color(stone ? '#a39d92' : '#8f8577', HOUSE); f.pillar(X, Z, rx, -ry, -.15, top_, 5, 6); f.color('#77736c', CONCRETE); f.pillar(X, Z, rx, -ry, top_, top_ + .3, 5.4, 6.4, 31); } if (abs(inner) > 1 && floor_ > 9) { f.color(frame, HOUSE); f.bar(to(0, 0, floor_ + 1.4), to(0, inner, floor_ + 1.4), 2.6, 2.8); } continue; }
      const run = floor_ / .64, n = round(floor_ / .18), wd = 1.7, slope = hypot(run, floor_);
      if (fine) for (let k = 0; k < n; k++) { const a = run * k / n, u = floor_ * (k + 1) / n; f.color('#77756f', CONCRETE, k % 2 ? 1 : .95); f.bar(to(a + .16, -wd / 2, u - .03), to(a + .16, wd / 2, u - .03), .34, .06, [fx, 0, -fy]); }
      else { f.color('#6b6a66', STEPS); f.face([to(0, -wd / 2, 0), to(run, -wd / 2, floor_), to(run, wd / 2, floor_), to(0, wd / 2, 0)], [0, 1, 0], [[0, 0], [slope, 0], [slope, wd], [0, wd]], wd); f.color('#4b4b49', CONCRETE); f.face([to(0, -wd / 2, -.1), to(run, -wd / 2, floor_ - .1), to(run, wd / 2, floor_ - .1), to(0, wd / 2, -.1)], [0, -1, 0], [[0, 0], [slope, 0], [slope, wd], [0, wd]], wd); }
      f.color(frame, STEEL); for (const e of [-1, 1]) { const b = e * (wd / 2 + .05); f.bar(to(-.1, b, -.05), to(run, b, floor_ - .05), .32, .08, [0, 1, 0]); f.color('#5f676b', RAILING); const a0 = to(0, b, 0), a1 = to(run, b, floor_); f.sheet(a0, a1, .12, 1.05); f.color(frame, STEEL); f.bar(to(0, b, 1.05), to(run, b, floor_ + 1.05), .06, .06); f.bar(to(.05, b, -.15), to(.05, b, 2.6), .1, .1, side); f.bar(to(run / 2, b, floor_ / 2), to(run / 2, b, floor_ / 2 + 2.45), .08, .08, side); }
      f.color(steel, ROOF); for (const [o, dn] of [[.06, 1], [0, -1]]) f.face([to(-.3, -wd / 2 - .3, 2.42 + o), to(run, -wd / 2 - .3, floor_ + 2.55 + o), to(run, wd / 2 + .3, floor_ + 2.55 + o), to(-.3, wd / 2 + .3, 2.42 + o)], [0, dn, 0], [[0, 0], [slope, 0], [slope, wd], [0, wd]], wd);
      if (fine && slot) { f.color('#101112', SIGN); const L = to(-.36, -d.dir * (wd / 2 + .25), 2.13), R = to(-.36, d.dir * (wd / 2 + .25), 2.13), up = (p, h) => [p[0], p[1] + h, p[2]]; f.face([L, R, up(R, .23), up(L, .23)], [-fx, 0, fy], [[0, 0], [1, 0], [1, 1], [0, 1]], slot); f.face([R, L, up(L, .23), up(R, .23)].map(p => [p[0] + fx * .03, p[1], p[2] - fy * .03]), [fx, 0, -fy], [[0, 0], [1, 0], [1, 1], [0, 1]], slot); }   // the station's name over the foot of the stairs
      f.color(frame, STEEL); f.bar(to(-.3, -wd / 2 - .3, 2.42), to(-.3, wd / 2 + .3, 2.42), .05, .2, [fx, 0, -fy]); f.color('#fff6e0', LAMP); f.bar(to(run * .5, -.3, floor_ / 2 + 2.3), to(run * .5, .3, floor_ / 2 + 2.3), .16, .06, [fx, 0, -fy], true); f.color(frame, HOUSE);   // roof, light, and the way across to the hall
      const top = run + 1.1; f.color('#6f6b64', CONCRETE); f.bar(to(top, -wd / 2 * sign(inner || 1), floor_ - .12), to(top, inner, floor_ - .12), 2.2, .24, [fx, 0, -fy], true); if (abs(inner) > 1.2) { f.color(frame, PANEL); for (const j of [0, 2.2]) f.sheet(to(run + j, (j ? -1 : 1) * wd / 2 * sign(inner), floor_), to(run + j, inner, floor_), 0, 2.4); f.color(steel, ROOF); f.bar(to(top, -wd / 2 * sign(inner) * 1.1, floor_ + 2.55), to(top, inner, floor_ + 2.55), 2.5, .12, [fx, 0, -fy], true); }
      if (abs(d.off) > c.half + 1.4) { f.color(frame, STEEL); f.pillar(to(top, 0, 0)[0], to(top, 0, 0)[2], rx, -ry, -.1, floor_ - .2, .3, .3); }
    }
  }
}

const LOOK = `uniform float uDay, uIn, uOut; uniform vec3 uHaze; uniform sampler2D uNames; varying vec4 vTint; varying vec3 vAt, vPlace; varying float vFar;
  float chance(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
  float cloud(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(chance(i), chance(i + vec2(1., 0.)), f.x), mix(chance(i + vec2(0., 1.)), chance(i + 1.), f.x), f.y); }
${WORN}  /** A row of bars, w of every p metres, evened out when they get too fine to see. */
  float bars(float x, float p, float w, float a) { float d = abs(mod(x, p) - p * .5), k = smoothstep(.25, .6, a / p); return mix(1. - smoothstep(w * .5 - a * .5, w * .5 + a * .5, d), w / p, k); }`;

/** The stations' names, white on black, with the letters of their lines. */
class Names {
  constructor(net) { this.net = net; this.free = Array.from({ length: 42 }, (_, k) => 42 - k); if (typeof document === 'undefined') return; const c = Object.assign(document.createElement('canvas'), { width: 1024, height: 1024 }); this.pen = c.getContext('2d'); this.pen.fillStyle = '#0b0c0d'; this.pen.fillRect(0, 0, 1024, 1024); this.texture = new THREE.CanvasTexture(c); this.texture.colorSpace = THREE.SRGBColorSpace; this.texture.anisotropy = 4; this.texture.flipY = false; }
  take(s) {
    const g = this.pen, k = g && this.free.pop(); if (!k) return 0; const x = (k - 1) % 2 * 512, y = floor((k - 1) / 2) * 48, face = '"Helvetica Neue", Helvetica, Arial, sans-serif'; g.fillStyle = '#0b0c0d'; g.fillRect(x, y, 512, 48); g.fillStyle = '#e9e9e6'; g.fillRect(x, y + 5, 512, 2); g.textBaseline = 'middle';
    const seen = [...new Map(s.group.routes.map(l => [l, Object.entries(this.net.routes).find(([id]) => bullet(id).letter === l)?.[1]])).entries()].filter(([l, r]) => r && l.length < 2).slice(0, 5); g.textAlign = 'left'; g.font = `600 27px ${face}`; g.fillText(s.name, x + 16, y + 28, 480 - seen.length * 36); const w = min(g.measureText(s.name).width, 480 - seen.length * 36);
    g.textAlign = 'center'; g.font = `bold 22px ${face}`; seen.forEach(([l, r], q) => { const X = x + 16 + w + 26 + q * 35; g.fillStyle = r.color; g.beginPath(); g.arc(X, y + 27, 15, 0, 7); g.fill(); g.fillStyle = r.text; g.fillText(l, X, y + 29); }); this.texture.needsUpdate = true; return k;
  }
  give(k) { if (k) this.free.push(k); }
}

export class Viaduct {
  constructor(net, shared, small) {
    this.net = net; this.small = small; this.object = new THREE.Group(); this.object.visible = false; this.reach = small ? 380 : 750; this.near = small ? 70 : 115; this.names = new Names(net); this.pieces = []; this.stations = []; this.doors = {}; this.roads = null; this.crossings = new Map(); this.was = new THREE.Vector3(1e9, 0, 0);
    this.gone = { value: 0 };   // up to this distance from the camera the plain lines of railway.js leave the place to these
    const make = (from, to) => this.material(shared, { value: from }, { value: to }); this.full = make(0, this.reach); this.far = make(this.near, this.reach); this.close = make(0, this.near); this.wide = make(0, small ? 700 : 1300); this.wideFar = make(this.near, small ? 700 : 1300);
    islands(net); this.lines();
    if (!small) this.dim(shared);
  }
  /** The street under the tracks is dimmer than beside them, whatever the sun does: less sky reaches it. One flat sheet for all lines, soft at its edges, laid over the ground like the shade of light.js. The amount is chosen by eye. */
  dim(shared) {
    const P = [], D = [], I = [], Q = [], U = [], J = [];   // Q, U, J: pools of lamp light on the road at night, one below each lamp under the cross girders
    for (const t of this.net.tracks) { const half = t.lanes === 4 ? 8.6 : 4.4; let run = []; const end = () => { if (run.length > 1) { const way = new Way(run), at = P.length / 3; for (let s = SPAN / 2; s < way.length; s += SPAN) { const w = way.at(s), l = hypot(w[3], w[4]) || 1; if (w[2] < 3.6 || w[2] > 14) continue; for (const o of [0]) { const x = w[0] + w[3] * o, y = w[1] + w[4] * o, r = (4.2 + w[2] * .4) * (half > 6 ? 1.5 : 1), b = Q.length / 3; for (const [u, v] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { Q.push(x + u * r, .035, -(y + v * r)); U.push(u, v); } J.push(b, b + 1, b + 2, b, b + 2, b + 3); } } run.forEach((p, i) => { const [sx, sy] = way.side[i], k = max(0, min(1, 1.6 - p[2] / 11)) * min(1, max(0, (p[2] - 2.5) / 2)) * (i === 0 || i === run.length - 1 ? 0 : 1); for (const [o, a] of [[-half - 3, 0], [-half + 1.2, 1], [half - 1.2, 1], [half + 3, 0]]) { P.push(p[0] + sx * o, .03, -(p[1] + sy * o)); D.push(a * k); } if (i) { const b = at + i * 4; for (let j = 0; j < 3; j++) I.push(b - 4 + j, b + j, b - 3 + j, b - 3 + j, b + j, b + 1 + j); } }); } run = []; };
      for (const p of t.pts) { if (p[2] > 2.5 && p[2] < 26 && !p[3] && !carried(p[0], p[1])) { if (!run.length || hypot(p[0] - run.at(-1)[0], p[1] - run.at(-1)[1]) > .05) run.push(p); } else end(); } end(); }
    if (!I.length) return; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('dim', new THREE.Float32BufferAttribute(D, 1)); const squares = new Map(); for (let i = 0; i < I.length; i += 3) { const k = floor(P[I[i] * 3] / 4000) + '_' + floor(P[I[i] * 3 + 2] / 4000); let l = squares.get(k); if (!l) squares.set(k, l = []); l.push(I[i], I[i + 1], I[i + 2]); }   // by squares of 4 km, so that only those in sight are drawn
    g.setIndex([...squares.values()].flat()); let from = 0;
    const m = floored(new THREE.ShaderMaterial({ side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: { uDay: shared.uDay }, vertexShader: 'attribute float dim; varying float vDim; void main() { vDim = dim; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'uniform float uDay; varying float vDim; void main() { float k = vDim * vDim * (3. - 2. * vDim); gl_FragColor = vec4(vec3(1. - k * mix(.04, .34, uDay)), 1.); }' }));
    for (const l of squares.values()) {
      const part = new THREE.BufferGeometry(), box = new THREE.Box3(), at = new THREE.Vector3(); for (const k in g.attributes) part.setAttribute(k, g.attributes[k]); part.setIndex(g.index); part.setDrawRange(from, l.length); from += l.length; for (const i of l) box.expandByPoint(at.fromArray(P, i * 3)); part.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
      const o = new THREE.Mesh(part, m); o.renderOrder = -10.4; this.object.add(o);
    }
    if (!J.length) return; const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute(Q, 3)); q.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); q.setIndex(J); this.day = shared.uDay;
    const glow = floored(new THREE.ShaderMaterial({ side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: { uDay: shared.uDay }, vertexShader: 'varying vec2 vU; void main() { vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'uniform float uDay; varying vec2 vU; void main() { float k = max(0., 1. - dot(vU, vU)); gl_FragColor = vec4(vec3(.39, .29, .16) * k * k * (1. - uDay), 1.); }' }));
    this.pools = new THREE.Mesh(q, glow); this.pools.renderOrder = -10.3; this.pools.frustumCulled = false; this.pools.visible = false; this.object.add(this.pools);
  }
  /** What throws the shadow: the simple shape, but between ties and between tracks the sun comes through. A tie is .2 m thick, so a low sun along the line finds no way between two of them. */
  sieve() {
    const m = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); m.onBeforeCompile = s => { s.uniforms.uSunWay = light.uSunWay;
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 tint; attribute vec3 at; varying float vMade; varying vec3 vAt, vPlace;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvMade = tint.a * 255.; vAt = at; vPlace = (modelMatrix * vec4(position, 1.)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 uSunWay; varying float vMade; varying vec3 vAt, vPlace;').replace('void main() {', `void main() {
        vec2 px = dFdx(vPlace.xz), py = dFdy(vPlace.xz); float sx = dFdx(vAt.x), sy = dFdy(vAt.x);
        if (abs(vMade - ${DECK}.) < .5) { float t = abs(mod(vAt.y, 4.) - 2.), side = abs(vAt.y), det = px.x * py.y - px.y * py.x; if (side < vAt.z * .5 - .66) { if (t > 1.28) discard;
          if (abs(sx) + abs(sy) < .2 && abs(t - .752) > .06 && abs(det) > 1e-9) { vec2 along = vec2(sx * py.y - sy * px.y, sy * px.x - sx * py.x) / det; float low = dot(along, -uSunWay.xz / max(uSunWay.y, .04)) * .2, u = mod(vAt.x, ${TIE}), v = u + low; if (min(u, v) > .115 && max(u, v) < ${TIE - .115}) discard; } } }`); };
    return m;
  }
  material(shared, uIn, uOut) {
    const m = new THREE.MeshLambertMaterial({ alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }), uniforms = { uDay: shared.uDay, uHaze: shared.uHaze, uIn, uOut, uNames: { value: this.names.texture } };
    m.onBeforeCompile = s => { Object.assign(s.uniforms, uniforms);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 tint; attribute vec3 at; varying vec4 vTint; varying vec3 vAt, vPlace; varying float vFar;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvTint = vec4(tint.rgb, tint.a * 255.); vAt = at; vPlace = (modelMatrix * vec4(position, 1.)).xyz; vFar = distance(vPlace, cameraPosition);');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${LOOK}`).replace('#include <color_fragment>', `
        int made = int(vTint.a + .5); float solid = 1. - smoothstep(uOut - (uOut < 200. ? 14. : 60.), uOut, vFar); if (uIn > 0.) solid = min(solid, smoothstep(uIn - 32., uIn - 14., vFar)); if (solid < .02) discard;
        vec3 base = pow(vTint.rgb, vec3(2.2)), glow = vec3(0.); vec2 q = vAt.xy, fw = fwidth(q); float a = max(max(fw.x, fw.y), .002), tall = vAt.z, night = 1. - uDay, shine = 0., grime = a < .4 ? cloud(vec2(vPlace.x + vPlace.z, vPlace.y) * vec2(.8, .5)) : .5; vec3 way = normalize(cross(dFdx(vPlace), dFdy(vPlace)));
        if (made == ${STEEL}) { float streak = a < .15 ? cloud(vec2((vPlace.x + vPlace.z) * 3.1, vPlace.y * .55)) : .5; base *= .80 + .30 * grime; base = mix(base, vec3(.16, .065, .03), smoothstep(.72, .98, streak) * .38); base = worn(base, q, tall, a, way); base *= mix(.72, 1., smoothstep(-.9, .4, way.y + .5));
          if (a < .02 && tall > .3) { vec2 r = vec2(mod(q.x, .17) - .085, min(q.y, tall - q.y) - .07); float d = length(r), k = 1. - smoothstep(.008, .02, a); base *= 1. + k * (.45 * (1. - smoothstep(.010, .022, length(r - vec2(0., .006)))) - .40 * (1. - smoothstep(.014, .030, length(r + vec2(0., .008))))); } }
        else if (made == ${CONCRETE}) { float streak = a < .2 ? cloud(vec2((vPlace.x + vPlace.z) * 1.7, vPlace.y * .22)) : .5; base *= .82 + .28 * grime; base *= 1. - .30 * smoothstep(.55, .95, streak); base *= 1. - .35 * (1. - smoothstep(.01, .01 + a, abs(mod(q.x, 6.) - 3.))) * step(a, .08) * step(1., tall); base *= mix(.72, 1., smoothstep(-.9, .4, way.y + .5)); }
        else if (made == ${WOOD}) { base *= .75 + .5 * cloud(vec2(q.x * 1.3, q.y * 22.) + floor(vPlace.xz * 2.)) * (1. - smoothstep(.02, .08, a)) + .25 * smoothstep(.02, .08, a); }
        else if (made == ${RAIL}) { base = mix(base, vec3(.42, .43, .44), step(.5, way.y)); shine = .35 * step(.5, way.y); }
        else if (made == ${DECK} || made == ${BED}) {   // ties and rails from further off, with the gaps between them
          float t = abs(mod(q.y, 4.) - 2.), tie = bars(q.x, ${TIE}, .25, fw.x) * (1. - smoothstep(1.28, 1.28 + a, t)), k = 1. - smoothstep(.10, .5, fw.y); float walk = max(smoothstep(tall * .5 - .66 - a, tall * .5 - .66, abs(q.y)) * .8, step(0., way.y) * smoothstep(1.32, 1.32 + a, t) * .72);   /* from the air the gaps between the tracks look dark: the girders in them lie in the shade */ vec3 wood = base * (.8 + .4 * chance(vec2(floor(q.x / ${TIE}), floor(q.y / 4.))) * (1. - smoothstep(.2, .6, fw.x)) + .2 * smoothstep(.2, .6, fw.x));
          float rail = (1. - smoothstep(.04, .04 + fw.y, abs(t - .752))) * min(1., .08 / max(fw.y, .08) + .15); if (made == ${BED}) { base = base * (.75 + .5 * chance(floor(q * 9.))) * (1. - smoothstep(.05, .2, a)) + base * smoothstep(.05, .2, a); base = mix(base, vec3(.27, .26, .24), tie * .6); } else { base = mix(wood * .45, wood, max(tie, walk)); solid *= max(max(tie, walk), max(rail, .06)); }
          base = mix(base, mix(vec3(.10, .085, .075), vec3(.40, .41, .42), step(.3, way.y)), rail); shine = .3 * rail * step(.3, way.y); if (way.y < 0.) base *= .5; }
        else if (made == ${ROOF}) { float k = 1. - smoothstep(.03, .12, fw.x); base *= .86 + .14 * grime + .22 * k * sin(q.x * 6.2832 / .22); base = mix(base, vec3(.15, .07, .035), smoothstep(.72, .95, grime) * .4); glow = base * vec3(1., .84, .6) * night * step(way.y, 0.) * .5; }
        else if (made == ${TACTILE}) { vec2 g = mod(q, .10) - .05; base *= 1. - .28 * smoothstep(.022, .034, length(g)) * (1. - smoothstep(.02, .06, a)) - .10 * grime; glow = base * vec3(1., .84, .6) * night * .30; }
        else if (made == ${PLATFORM}) { base *= .84 + .22 * grime; base *= 1. - .35 * (1. - smoothstep(.006, .006 + a, min(abs(mod(q.x, 1.8) - .9), abs(q.y - 1.3)))) * (1. - smoothstep(.04, .12, a)); glow = base * vec3(1., .84, .6) * night * (.18 + .24 * (.5 + .5 * cos((q.x - 3.) * 6.2832 / 6.))); }
        else if (made == ${LAMP}) glow = mix(vec3(.55), vec3(1.9, 1.62, 1.15), night);
        else if (made == ${SIGN}) { float k = floor(tall + .5) - 1.; vec3 c = texture2D(uNames, vec2((mod(k, 2.) + clamp(q.x, .003, .997)) / 2., (floor(k / 2.) + clamp(1. - q.y, .03, .97)) * 48. / 1024.)).rgb; base = c * .8; glow = c * night * .7; }
        else if (made == ${PANEL}) { float post = bars(q.x, 1.5, .07, fw.x), glass = step(1.05, q.y) * step(q.y, tall - .22) * (1. - post), rail = (1. - smoothstep(.03, .03 + a, abs(q.y - 1.05))); base *= .84 + .24 * grime; base *= 1. - .25 * post; base *= 1. - .10 * bars(q.x, .19, .05, fw.x) * step(q.y, 1.0); base = mix(base, base * .55, rail);
          base = mix(base, vec3(.36, .41, .41), glass); solid *= 1. - .42 * glass; glow = vec3(.60, .52, .38) * night * mix(.045, .30, glass); shine = .12 * glass; }
        else if (made == ${RAILING}) { float bar = max(bars(q.x, .14, .022, fw.x), bars(q.x, 2., .055, fw.x)); bar = max(bar, max(1. - smoothstep(.02, .02 + a, abs(q.y - tall + .03)), 1. - smoothstep(.015, .015 + a, abs(q.y - .10)))); solid *= bar; }
        else if (made == ${HOUSE}) { float post = bars(q.x, 2.4, .12, fw.x), glass = smoothstep(1.0, 1.0 + a, mod(q.y, 3.)) * (1. - smoothstep(2.05, 2.05 + a, mod(q.y, 3.))) * (1. - post), mull = bars(q.x, .6, .05, fw.x); base *= .82 + .26 * grime; base *= 1. - .22 * post - .10 * bars(q.x, .3, .04, fw.x) * (1. - glass); vec3 pane = mix(vec3(.10, .12, .13), vec3(.30, .34, .35), chance(floor(vec2(q.x / .6, q.y))) * .5); base = mix(base, pane, glass * (1. - mull)); glow = vec3(.95, .80, .55) * night * glass * (1. - mull) * .8; shine = .2 * glass; }
        else if (made == ${STEPS}) base *= mix(1., .35 + .9 * fract(q.x / .3), 1. - smoothstep(.06, .2, fw.x));
        base *= mix(vec3(.10, .115, .155) * (way.y < -.5 ? .55 : 1.), vec3(1.), uDay); glow += base * vec3(1., .66, .34) * night * .35 * smoothstep(8., 1., vPlace.y) * (.5 + .5 * cos((vPlace.x + vPlace.z) * .21));   // the light of the street lamps from below, in pools: light.js lights everything low down already
        diffuseColor.rgb = base; diffuseColor.a = solid;`)
        .replace('#include <opaque_fragment>', `if (shine > 0.) { vec3 v = normalize(vPlace - cameraPosition); float e = pow(1. - abs(dot(v, way)), 3.); outgoingLight = mix(outgoingLight, uHaze * mix(.6, 1., uDay), clamp(shine * (.5 + e), 0., 1.)); }\noutgoingLight += glow;\n#include <opaque_fragment>`); };
    return m;
  }

  /** Cut all raised lines into pieces, and find the stations on them. */
  lines() {
    const near = this.grid = new Map(), put = this.put = (t, a, b) => { const n = ceil(hypot(b[0] - a[0], b[1] - a[1]) / 20) || 1; let was; for (let k = 0; k <= n; k++) { const key = floor((a[0] + (b[0] - a[0]) * k / n) / 25) * 65536 + floor((a[1] + (b[1] - a[1]) * k / n) / 25); if (key !== was) { if (!near.has(key)) near.set(key, []); near.get(key).push([t, a, b]); was = key; } } };
    for (const t of this.net.tracks) {
      let run = null; let bank = false; const half = t.lanes === 4 ? 8.6 : 4.4, end = () => { if (run) this.cut(run, half, t.routes, bank); run = null; };
      const { pts } = t; for (let i = 1; i < pts.length; i++) { const a = pts[i - 1], b = pts[i], on = a[3] && b[3]; if (on !== bank) { end(); bank = on; } if (max(a[2], b[2]) > .4) { run ||= [a]; if (hypot(b[0] - run.at(-1)[0], b[1] - run.at(-1)[1]) > .05) run.push(b); put(t, a, b); } else end(); } end();
    }
    const seen = new Set(); for (const p of this.net.patterns) p.stops.forEach((i, k) => { const s = this.net.stations[i]; if (s.h > .4 && s.name !== '~edge' && !seen.has(i)) { seen.add(i); this.stations.push({ s, p, pos: p.pos[k], x: s.x, y: s.y, h: s.h, r: 100, long: 0 }); } });
    const longest = new Map(); for (const p of this.net.patterns) for (const i of p.stops) longest.set(i, max(longest.get(i) || 0, p.length)); for (const v of this.stations) v.long = min(210, longest.get(v.s.i) + 4);
    this.all = [...this.pieces, ...this.stations];
  }
  /** Tracks and stations on the ground. Which stretches lie in a tunnel is known only when under.json has come (tunnels() in network.js), so they are cut then, a few milliseconds' worth with each picture (all at once took a tenth of a second). Not on phones. Returns whether more is to come. */
  ground(most) {
    if (this.grounded || this.small || !this.net.patterns.some(p => p.under)) return false; const work = this.laying ||= this.lay(), from = performance.now();
    while (!work.next().done) if (performance.now() - from > most) return true; this.grounded = true; this.laying = null; return false;
  }
  *lay() {
    const hid = new Map(), p = {}, n = this.pieces.length; let steps = 0;
    for (const t of this.net.patterns) for (const [a, b] of t.under || []) for (let s = a; s <= b; s += 25) { at(t.shape, s, p); const k = floor(p.x / 50) * 65536 + floor(p.y / 50); let g = hid.get(k); if (!g) hid.set(k, g = new Set()); g.add(t.route); if (!(++steps & 1023)) yield; }
    const below = (t, x, y) => { const i = floor(x / 50), j = floor(y / 50); for (let u = -1; u < 2; u++) for (let v = -1; v < 2; v++) { const g = hid.get((i + u) * 65536 + j + v); if (g && t.routes.some(r => g.has(r))) return true; } return false; };
    for (const t of this.net.tracks) {
      let run = null; const half = t.lanes === 4 ? 8.6 : 4.4, end = () => { if (run) this.cut(run, half, t.routes, false, 'ground'); run = null; };
      const { pts } = t; for (let i = 1; i < pts.length; i++) { const a = pts[i - 1], b = pts[i]; if (max(a[2], b[2]) <= .4 && min(a[2], b[2]) > -.3 && !a[3] && !b[3] && !below(t, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)) { run ||= [a]; if (hypot(b[0] - run.at(-1)[0], b[1] - run.at(-1)[1]) > .05) run.push(b); this.put(t, a, b); } else end(); if (!(++steps & 63)) yield; } end();
    }
    yield; const seen = new Set(this.stations.map(v => v.s.i)), longest = new Map(); for (const q of this.net.patterns) for (const i of q.stops) longest.set(i, max(longest.get(i) || 0, q.length));
    for (const q of this.net.patterns) q.stops.forEach((i, k) => { const s = this.net.stations[i]; if (s.h <= .4 && s.h > -.3 && s.name !== '~edge' && !seen.has(i) && !under(q, q.pos[k])) { seen.add(i); this.stations.push({ s, p: q, pos: q.pos[k], x: s.x, y: s.y, h: s.h, r: 100, long: min(210, longest.get(i) + 4), low: true }); } });
    this.laid = this.pieces.length - n; this.all = [...this.pieces, ...this.stations]; this.was.x = 1e9;
  }
  cut(pts, half, routes, bank, kind = null) {
    if (pts.length < 2) return; const way = new Way(pts), n = max(1, round(way.length / PIECE)); if (!way.length) return;
    for (let k = 0; k < n; k++) { const s0 = way.length * k / n, s1 = way.length * (k + 1) / n, m = way.at((s0 + s1) / 2), e = way.at(s0); this.pieces.push({ way, s0, s1, half, routes, kind: bank ? 'bank' : kind, x: m[0], y: m[1], h: m[2], r: max((s1 - s0) / 2, hypot(e[0] - m[0], e[1] - m[1])) + half }); }
  }
  /** Middle lines of the streets near a place, if they are known. */
  streets(x, y) {
    if (!this.roads) return []; const i = floor(x / 2000), j = floor(y / 2000), k = i + '_' + j; let g = this.crossings.get(k); if (!g) { this.crossings.set(k, g = new Map()); if (this.crossings.size > 12) this.crossings.delete(this.crossings.keys().next().value);
      for (const [kind, , ...v] of this.roads[k] || []) { let px = 0, py = 0; for (let q = 0; q < v.length; q += 2) { const nx = px + v[q] / 10, ny = py + v[q + 1] / 10; if (q) { const n = ceil(hypot(nx - px, ny - py) / 20) || 1; let was; for (let m = 0; m <= n; m++) { const c = floor((px + (nx - px) * m / n) / 40) * 1000 + floor((py + (ny - py) * m / n) / 40); if (c !== was) { if (!g.has(c)) g.set(c, []); g.get(c).push([i * 2000 + px, j * 2000 + py, i * 2000 + nx, j * 2000 + ny, [9, 7, 4.5][kind] ?? 4.5]); was = c; } } } px = nx; py = ny; } } }
    return g.get(floor((x - i * 2000) / 40) * 1000 + floor((y - j * 2000) / 40)) || [];
  }
  /** Where a column really stands: beside a street that crosses there, not in it. */
  shift(way, s) {
    if (s < 0 || s > way.length) return s; const p = way.at(s), tx = -p[4], ty = p[3], l = hypot(tx, ty); for (const [ax, ay, bx, by, w] of this.streets(p[0], p[1])) {
      const dx = bx - ax, dy = by - ay, L = hypot(dx, dy) || 1, cross = abs(tx * dy - ty * dx) / L / l; if (cross < .5) continue; const d = ((ax - p[0]) * dy - (ay - p[1]) * dx) / ((tx * dy - ty * dx) / l), u = ((p[0] + tx / l * d - ax) * dx + (p[1] + ty / l * d - ay) * dy) / L; if (u < -8 || u > L + 8) continue;
      const room = w / cross * .8 + .6; if (abs(d) < room) return max(0, min(way.length, s + d + (d > 0 ? -room : room))); }
    return s;
  }
  /** The plan of a station: which stretches of its platforms are free, and its halls. */
  plan(v) {
    if (v.plan !== undefined) return v.plan; const { cum, pts } = v.p.shape, from = v.pos - v.long / 2, to = v.pos + v.long / 2, line = [], put = (x, y, h) => { const e = line.at(-1); if (!e || hypot(e[0] - x, e[1] - y) > .05) line.push([x, y, h]); };
    const pt = d => { let i = 0; while (i < cum.length - 2 && cum[i + 1] <= d) i++; const L = cum[i + 1] - cum[i] || 1, t = (d - cum[i]) / L, c = max(0, min(1, t)); return [pts[i * 3] + (pts[i * 3 + 3] - pts[i * 3]) * t, pts[i * 3 + 1] + (pts[i * 3 + 4] - pts[i * 3 + 1]) * t, pts[i * 3 + 2] + (pts[i * 3 + 5] - pts[i * 3 + 2]) * c]; };
    put(...pt(from)); for (let i = 0; i < cum.length; i++) if (cum[i] > from && cum[i] < to) put(pts[i * 3], pts[i * 3 + 1], pts[i * 3 + 2]); put(...pt(to)); const way = new Way(line);
    const own = this.around(v.x, v.y).sort((a, b) => a.d - b.d)[0]; if (!own) return v.plan = null; const routes = own.t.routes, half = own.t.lanes === 4 ? 8.6 : 4.4, n = floor(way.length / 5), cells = { n, from: (way.length - n * 5) / 2, 1: [], '-1': [], half: [] }, mid = way.length / 2;
    for (let k = 0; k < n; k++) { const w = way.at(cells.from + k * 5 + 2.5), here = this.around(w[0], w[1]).sort((a, b) => a.d - b.d)[0], wide_ = cells.half[k] = here ? here.t.lanes === 4 ? 8.6 : 4.4 : half, [out, wide] = edge(wide_); for (const q of [-1, 1]) { let free = w[2] > 3 || !!v.low; if (free) for (const x of [out + .2, out + wide / 2, out + wide]) { const X = w[0] + w[3] * x * q, Y = w[1] + w[4] * x * q; for (const { t, a, b } of this.around(X, Y)) { const dx = b[0] - a[0], dy = b[1] - a[1], L = hypot(dx, dy) || 1, off = abs((X - a[0]) * dy - (Y - a[1]) * dx) / L, u = ((X - a[0]) * dx + (Y - a[1]) * dy) / L; if (u < -1 || u > L + 1) continue; for (const m of t.lanes === 4 ? [2, 6] : [2]) if (abs(off - m) < (x < out + .3 ? 1.55 : 1.7)) free = false; } if (!free) break; } cells[q].push(free); } }
    const kind = build(routes, v.x, v.y, v.h), doors = [], raw = this.doors[v.s.id] || []; for (let k = 0; k < raw.length; k += 3) { const x = v.s.x + raw[k + 1] / 10, y = v.s.y + raw[k + 2] / 10; let best = 1e9, s = 0; for (let u = 0; u <= way.length; u += 2) { const w = way.at(u), d = (w[0] - x) ** 2 + (w[1] - y) ** 2; if (d < best) { best = d; s = u; } } const w = way.at(s); doors.push({ kind: raw[k], x, y, s, off: ((x - w[0]) * w[3] + (y - w[1]) * w[4]) / hypot(w[3], w[4]) }); }
    doors.sort((a, b) => a.s - b.s); const hall = []; for (const d of doors) if (abs(d.off) < 34 && d.s > 1 && d.s < way.length - 1) { const g = hall.at(-1); if (g && d.s - g.doors.at(-1).s < 45) g.doors.push(d); else hall.push({ doors: [d] }); }
    for (const g of hall) { const m = g.doors.reduce((a, d) => a + d.s, 0) / g.doors.length, floor_ = way.at(m)[2] - 4.35, tops = []; for (const d of g.doors) { d.dir = abs(m - d.s) > 4 ? sign(m - d.s) : sign(mid - d.s) || 1; tops.push(d.kind || floor_ > 9 ? d.s : max(2, min(way.length - 2, d.s + d.dir * (floor_ / .64 + 1.1)))); } g.a = max(1, min(...tops, m - 5) - 1.6); g.b = min(way.length - 1, max(...tops, m + 5) + 1.6); g.s = (g.a + g.b) / 2; }
    return v.plan = { upper: UPPER.has(v.s.name), shed: SHEDS.has(v.s.name), arch: arched(v.x, v.y)?.[2] || 0, island: v.s.island || null, way, mid, long: way.length, half, cells, stone: kind !== 'steel' || !!v.low, steel: paint(routes), house: HOUSES[v.s.name], roof: HOUSES[v.s.name]?.roof || (railroad(routes[0]) ? .22 : .30), hall: hall.length && v.h > 7 ? hall : null };
  }
  /** Raised tracks within reach of a place. */
  around(x, y) { const out = [], i = floor(x / 25), j = floor(y / 25), seen = new Set(); for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const e of this.grid.get((i + a) * 65536 + j + b) || []) { if (seen.has(e[1])) continue; seen.add(e[1]); const [t, p, q] = e, dx = q[0] - p[0], dy = q[1] - p[1], u = max(0, min(1, ((x - p[0]) * dx + (y - p[1]) * dy) / (dx * dx + dy * dy || 1))), d = hypot(p[0] + dx * u - x, p[1] + dy * u - y); if (d < 26) out.push({ t, a: p, b: q, d }); } return out; }

  make(v, fine) {
    if (v.s) { const c = this.plan(v); if (!c) return null; v.slot ??= this.names.take(v.s); c.slot = v.slot; const f = new Frame(c.way, v.x, v.y); if (c.island) f.isle = { of: c.island, mid: c.mid }; station(f, c, fine); return this.mesh(f, v); }
    v.kind ||= build(v.routes, v.x, v.y, v.h); v.steel ||= paint(v.routes); v.open ||= (a, b, q) => this.open(v, a, b, q); const f = new Frame(v.way, v.x, v.y); if (v.isle === undefined) v.isle = this.isle(v); f.isle = v.isle; line(f, v, v.s0, v.s1, fine, s => this.shift(v.way, s)); return this.mesh(f, v);
  }
  /** The station with a platform in the middle that makes the tracks of this piece part, if there is one: { of, mid }, mid in metres along the piece's line. */
  isle(v) {
    for (const t of this.stations) { const o = t.s.island; if (!o || !t.low !== (v.kind !== 'ground') || hypot(t.x - v.x, t.y - v.y) > v.r + o.half + RAMP + 30) continue; const key = t.s.i; v.way.near ||= new Map(); let hit = v.way.near.get(key);
      if (hit === undefined) { let best = 1e9, mid = 0; for (let s = 0; s <= v.way.length; s += 3) { const w = v.way.at(s), d = hypot(w[0] - t.x, w[1] - t.y); if (d < best) { best = d; mid = s; } } v.way.near.set(key, hit = best < 14 ? mid : null); }
      if (hit !== null && v.s1 > hit - o.half - RAMP - 8 && v.s0 < hit + o.half + RAMP + 8) return { of: o, mid: hit }; }
    return null;
  }
  /** Stretches of one side of a piece that have a railing: those without a platform beside them or another line running through. */
  open(v, a, b, q) {
    const out = []; for (let s = a; s < b - .01; s += 5) {
      const w = v.way.at(s + 2.5), e = min(b, s + 5), X = w[0] + w[3] * q * (v.half - .3), Y = w[1] + w[4] * q * (v.half - .3); if (this.stations.some(t => !t.low === (v.kind !== 'ground') && hypot(t.x - w[0], t.y - w[1]) < t.long / 2 + 3)) continue;
      if (this.around(X, Y).some(({ t, a, b }) => { const dx = b[0] - a[0], dy = b[1] - a[1], L = hypot(dx, dy) || 1, u = ((X - a[0]) * dx + (Y - a[1]) * dy) / L, off = abs((X - a[0]) * dy - (Y - a[1]) * dx) / L; return u > -1 && u < L + 1 && (t.lanes === 4 ? [2, 6] : [2]).some(m => abs(off - m) < 1.9); })) continue;
      if (out.length && out.at(-1)[1] === s) out.at(-1)[1] = e; else out.push([s, e]);
    } return out;
  }
  mesh(f, v) { const m = new THREE.Mesh(f.geometry(), this.full); m.position.set(v.x, 0, -v.y); m.receiveShadow = !this.small; if (!this.small) m.customDepthMaterial = this.cast ??= this.sieve(); this.object.add(m); return m; }
  drop(v, k) { if (!v[k]) return; this.object.remove(v[k]); v[k].geometry.dispose(); v[k] = null; if (!v.simple && !v.fine) this.live?.delete(v); }
  /** The pieces an update has to look at: those in squares of 1 km around the camera, and those that have a shape, which may have to go. Looking at all 28,000 for every picture took 4 ms of each. */
  nearby(p) {
    if (this.sorted !== this.all) { this.sorted = this.all; this.squares = new Map(); this.widest = 0; this.live = new Set(); for (const v of this.all) { const k = floor(v.x / 1000) + '_' + floor(v.y / 1000); let l = this.squares.get(k); if (!l) this.squares.set(k, l = []); l.push(v); this.widest = max(this.widest, v.r || 0); if (v.simple || v.fine) this.live.add(v); } }
    const R = max(this.reach, this.small ? 700 : 1300) + 120 + this.widest, out = [], mark = this.round = (this.round || 0) + 1;
    for (let i = floor((p.x - R) / 1000); i <= floor((p.x + R) / 1000); i++) for (let j = floor((-p.z - R) / 1000); j <= floor((-p.z + R) / 1000); j++) for (const v of this.squares.get(i + '_' + j) || []) { v.round = mark; out.push(v); }
    for (const v of this.live) if (v.round !== mark) out.push(v); return out;
  }

  /** Bring in what is near the camera and let go of the rest. Builds a few pieces each time, the closest first; returns whether more are to come. */
  update(camera, on, budget = 3) {
    this.object.visible = on; if (!on) { this.gone.value = 0; return false; } if (this.pools) this.pools.visible = this.day.value < .7 && camera.position.y < 500; const more = this.ground(budget < 9 ? 5 : Infinity), p = camera.position; if (!this.busy && p.distanceToSquared(this.was) < 16) return more; this.was.copy(p); const want = []; let hole = this.reach;
    for (const v of this.nearby(p)) {
      const d = max(0, hypot(v.x - p.x, v.y + p.z) - (v.r || 0)), D = hypot(d, max(0, p.y - v.h - 6)), to = v.s ? (this.small ? 700 : 1300) : this.reach;
      if (D < to + 120) { if (!v.simple && !v.none) { want.push([D, v, false]); if (!v.s) hole = min(hole, D); } } else if (v.simple && D > to + 400) { this.drop(v, 'simple'); if (v.slot) { this.names.give(v.slot); v.slot = undefined; } }
      if (D < this.near + 40) { if (!v.fine && !v.none) want.push([D + 60, v, true]); } else if (v.fine && D > this.near + 160) this.drop(v, 'fine');
      if (v.simple) { v.simple.visible = D < to; v.simple.castShadow = D < 600; v.simple.material = v.fine ? v.s ? this.wideFar : this.far : v.s ? this.wide : this.full; } if (v.fine) v.fine.visible = D < this.near;
    }
    want.sort((a, b) => a[0] - b[0]); const start = performance.now(); for (const [k, [, v, fine]] of want.slice(0, budget).entries()) { if (k && budget < 9 && performance.now() - start > 5) break; const m = this.make(v, fine); if (!m) { v.none = true; continue; } v[fine ? 'fine' : 'simple'] = m; this.live.add(v); if (fine) m.material = this.close; }
    this.busy = want.length > 0; this.gone.value = max(0, hole - 60); return this.busy || more;
  }
}
export { edge, FLOOR };
