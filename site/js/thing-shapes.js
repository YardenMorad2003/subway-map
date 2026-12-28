// The shapes of the things that stand in a street, built from a few numbers each. things.js draws them.
//
// Metres. x points to the front, y up, z to the right of someone looking the way the thing faces. Sizes follow common American ones; no brand's design is copied.
import * as THREE from 'three';
import { TILE } from './thing-prints.js';

/** What a face is made of. The shader in things.js looks at this; CROSS added to a light makes it one for the street across. */
export const MADE = { MATT: 0, PAINT: 1, GLASS: 2, LAMP: 3, RED: 4, AMBER: 5, GREEN: 6, HAND: 7, WALK: 8, SCREEN: 9, METAL: 10, STAIRS: 11, GLOBE: 12, CLEAR: 13, SIGN: 14, LENS: 15, TAIL: 16, EXTRA: 17, PRINT: 19, LIT: 20 }, CROSS = 32;
const { MATT, PAINT, GLASS, LAMP, RED, AMBER, GREEN, HAND, WALK, SCREEN, METAL, STAIRS, GLOBE, CLEAR, SIGN, LENS, TAIL, EXTRA, PRINT, LIT } = MADE, { cos, sin, PI, max, min, hypot, abs } = Math;
const DARK = '#17181a', RUBBER = '#1c1c1d', STEEL = '#8f9497', CHROME = '#c3c7ca', YELLOW = '#d9a013';
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = v => { const l = hypot(...v) || 1; return v.map(n => n / l); }, dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
/** A value on a line of [x, value] points. */
const on = (line, x) => { if (x <= line[0][0]) return line[0][1]; for (let i = 1; i < line.length; i++) if (x <= line[i][0]) { const [a, u] = line[i - 1], [b, v] = line[i]; return u + (v - u) * (x - a) / (b - a); } return line.at(-1)[1]; };
const step = (a, b, x) => { const t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

/** Collects faces, then turns them into one geometry with soft edges where faces meet at a small angle. */
export class Kit {
  constructor() { this.list = []; this.move = null; }
  /** A flat face, its corners against the clock seen from outside. With `core`, a point inside the thing, the order does not matter. */
  face(points, colour, made = MATT, core) {
    let p = points; if (core) { let n = [0, 0, 0]; for (let i = 1; i < p.length - 1; i++) { const c = cross(sub(p[i], p[0]), sub(p[i + 1], p[0])); n = n.map((v, q) => v + c[q]); } if (dot(n, sub(p[0], core)) < 0) p = [...p].reverse(); }
    if (this.move) p = p.map(this.move); for (let i = 1; i < p.length - 1; i++) { const t = [p[0], p[i], p[i + 1]], n = cross(sub(t[1], t[0]), sub(t[2], t[0])); if (hypot(...n) > 1e-6) this.list.push({ t, n, colour, made }); }
  }
  /** A face with four corners, from the lower left against the clock, that shows a part of the picture of thing-prints.js; `made` is PRINT, or LIT when it shines at night. */
  print(points, tile, made = MADE.PRINT) { const p = this.move ? points.map(this.move) : points, at = [[0, 0], [255, 0], [255, 255], [0, 255]].map(([u, v]) => '#' + [u, v, tile].map(n => n.toString(16).padStart(2, '0')).join('')); for (const q of [[0, 1, 2], [0, 2, 3]]) { const t = q.map(i => p[i]); this.list.push({ t, n: cross(sub(t[1], t[0]), sub(t[2], t[0])), colour: q.map(i => at[i]), made }); } }
  sheet(points, colour, made) { this.face(points, colour, made); this.face([...points].reverse(), colour, made); }
  /** Whatever `draw` adds, moved and turned about the upright axis. */
  put(x, y, z, turn, draw) { const was = this.move, c = cos(turn), s = sin(turn); this.move = ([a, b, d]) => { const v = [x + a * c + d * s, y + b, z - a * s + d * c]; return was ? was(v) : v; }; draw(); this.move = was; }
  /** Whatever `draw` adds, and its mirror image on the other side. */
  both(draw) { const from = this.list.length; draw(); for (const f of this.list.slice(from)) this.list.push({ ...f, colour: Array.isArray(f.colour) ? [0, 2, 1].map(i => f.colour[i]) : f.colour, t: [f.t[0], f.t[2], f.t[1]].map(([x, y, z]) => [x, y, -z]), n: [f.n[0], f.n[1], -f.n[2]] }); }
  /** A box; `not` names faces left out: x X y Y z Z, small letters for the lower side. */
  box(x, X, y, Y, z, Z, colour, made, not = '') {
    const f = (k, ...p) => not.includes(k) || this.face(p, colour, made);
    f('X', [X, y, Z], [X, y, z], [X, Y, z], [X, Y, Z]); f('x', [x, y, z], [x, y, Z], [x, Y, Z], [x, Y, z]); f('Z', [x, y, Z], [X, y, Z], [X, Y, Z], [x, Y, Z]); f('z', [X, y, z], [x, y, z], [x, Y, z], [X, Y, z]); f('Y', [x, Y, Z], [X, Y, Z], [X, Y, z], [x, Y, z]); f('y', [x, y, z], [X, y, z], [X, y, Z], [x, y, Z]);
  }
  /** A skin over rings with equally many points, with or without lids. */
  loft(rings, colour, made, lids = '', open = false, core) {
    const n = rings[0].length; for (let i = 1; i < rings.length; i++) for (let j = 0; j < n - (open ? 1 : 0); j++) { const k = (j + 1) % n; this.face([rings[i - 1][j], rings[i - 1][k], rings[i][k], rings[i][j]], colour, made, core); }
    if (lids.includes('a')) this.face([...rings[0]].reverse(), colour, made, core); if (lids.includes('b')) this.face(rings.at(-1), colour, made, core);
  }
  /** A round shape about the upright axis at (x, z), from [radius, height] points going up. */
  turned(x, z, line, sides, colour, made, lids = '', from = 0) { this.loft(line.map(([r, y]) => Array.from({ length: sides }, (_, i) => { const a = from - i / sides * 2 * PI; return [x + r * cos(a), y, z + r * sin(a)]; })), colour, made, lids); }
  /** A pipe along a path; `thick` is one radius or one for each point. */
  pipe(path, thick, sides, colour, made, lids = '') {
    let side = null; const rings = path.map((p, i) => {
      const t = unit(sub(path[min(i + 1, path.length - 1)], path[max(i - 1, 0)])); side = unit(cross(t, side ? cross(side, t) : abs(t[1]) > .9 ? [0, 0, 1] : [0, 1, 0])); const up = cross(side, t), r = thick[i] ?? thick;
      return Array.from({ length: sides }, (_, q) => { const a = (q + .5) / sides * 2 * PI; return p.map((v, d) => v + r * (cos(a) * side[d] - sin(a) * up[d])); });
    }); this.loft(rings.map(r => r.reverse()), colour, made, lids);
  }
  done(soft = 42) {
    const at = new Map(), key = v => v.map(n => Math.round(n * 2e3)).join(), limit = cos(soft * PI / 180), P = [], N = [], C = [], I = [], seen = new Map();
    for (const f of this.list) { f.u = unit(f.n); for (const p of f.t) { const k = key(p); let l = at.get(k); if (!l) at.set(k, l = []); l.push(f); } }
    for (const f of this.list) { const own = Array.isArray(f.colour), all = (own ? f.colour : [f.colour]).map(v => new THREE.Color(v).convertLinearToSRGB()); f.t.forEach((p, i) => {
      const c = all[own ? i : 0];
      const n = [0, 0, 0], q = f.t; for (const o of at.get(key(p))) if (dot(o.u, f.u) > limit) { const j = o.t.findIndex(v => key(v) === key(p)), a = unit(sub(o.t[(j + 1) % 3], o.t[j])), b = unit(sub(o.t[(j + 2) % 3], o.t[j])), w = Math.acos(max(-1, min(1, dot(a, b)))); for (let d = 0; d < 3; d++) n[d] += o.u[d] * w; }
      const u = unit(n).map(v => Math.round(v * 127)), k = [key(p), u, own ? f.colour[i] : f.colour, f.made].join('|'); let id = seen.get(k); if (id === undefined) { seen.set(k, id = P.length / 3); P.push(...p); N.push(...u); C.push(Math.round(c.r * 255), Math.round(c.g * 255), Math.round(c.b * 255), f.made); } I.push(id); }); }
    return { position: new THREE.Float32BufferAttribute(P, 3), normal: new THREE.BufferAttribute(new Int8Array(N), 3, true), tint: new THREE.BufferAttribute(new Uint8Array(C), 4), index: new THREE.BufferAttribute(new Uint16Array(I), 1) };
  }
}

// --- cars ----------------------------------------------------------------------------------------------------------------
// A body is one skin: how wide it is along its length (plan), how high its shoulder is (top) and its lower edge (low). `side` places the pillars and
// windows: [x at the shoulder, x at the roof, what comes after it going back]. `rail` is the edge of the roof as [x, height, half its width].
// `rows` are the heights where the side changes: sill, bumper, lower and upper edge of the headlights, upper edge of the tail lights.
const SEDAN = {
  r: .335, arch: .38, axles: [-1.40, 1.42], rows: [.28, .47, .625, .725, .90], plan: [[-2.38, .70], [-2.31, .80], [-2.08, .875], [-1.4, .915], [0, .925], [1.4, .91], [1.95, .87], [2.2, .79], [2.32, .67]], top: [[-2.38, .975], [-2.2, 1.03], [-1.2, 1.02], [0, .985], [.9, .955], [1.5, .915], [2.0, .85], [2.32, .755]], low: [[-2.38, .36], [-2.15, .24], [-1.9, .19], [1.95, .18], [2.32, .21]],
  rise: [[-2.38, .02], [-2.1, .045], [-1.6, .05], [.7, .05], [1.6, .06], [2.1, .035], [2.32, .01]], rail: [[-1.3, 1.335, .555], [-.5, 1.395, .60], [.1, 1.365, .59]], crown: .055, side: [[1.04, .14, 'A'], [.80, -.02, 'g'], [-.10, -.27, 'B'], [-.17, -.33, 'g'], [-1.20, -1.02, 'C'], [-1.80, -1.27, '']], front: .10, back: .07, screen: .20, rear: .16, doors: [.84, -.14, -1.08], lights: [2.10, .46], tails: [-2.10, .40], brow: [.93, .90],
};
const SUV = {
  r: .37, arch: .425, axles: [-1.36, 1.38], rows: [.40, .56, .755, .87, 1.02], plan: [[-2.30, .74], [-2.24, .84], [-2.0, .905], [-1.36, .94], [0, .945], [1.38, .93], [1.9, .885], [2.16, .80], [2.27, .69]], top: [[-2.30, 1.10], [-2.1, 1.15], [-1.0, 1.125], [0, 1.09], [.8, 1.065], [1.5, 1.03], [2.0, .975], [2.27, .895]], low: [[-2.30, .42], [-2.05, .30], [-1.8, .23], [1.85, .22], [2.27, .28]],
  rise: [[-2.30, .01], [-2.0, .03], [.7, .05], [1.6, .065], [2.1, .04], [2.27, .01]], rail: [[-2.02, 1.555, .60], [-1.2, 1.615, .645], [-.4, 1.63, .66], [.22, 1.575, .64]], crown: .055, side: [[1.02, .26, 'A'], [.80, .11, 'g'], [-.10, -.20, 'B'], [-.17, -.27, 'g'], [-1.05, -1.04, 'B'], [-1.12, -1.10, 'g'], [-1.72, -1.58, 'C'], [-2.18, -2.02, '']], front: .09, back: .06, screen: .19, rear: .09, doors: [.86, -.13, -1.08], lights: [2.04, .48], tails: [-2.06, .46], brow: [.93, .90], clad: true, rails: true,
};
const VAN = {
  r: .35, arch: .405, axles: [-1.62, 1.95], rows: [.42, .60, .80, .95, 1.10], plan: [[-2.86, .95], [-2.80, .98], [-2.4, .99], [0, .99], [1.9, .97], [2.4, .92], [2.68, .84], [2.80, .72]], top: [[-2.86, 1.25], [0, 1.25], [1.5, 1.20], [2.1, 1.12], [2.5, 1.06], [2.80, .97]], low: [[-2.86, .42], [-2.4, .30], [2.5, .26], [2.80, .30]],
  rise: [[-2.86, 0], [1.4, .02], [2.1, .07], [2.6, .05], [2.80, .01]], rail: [[-2.83, 2.38, .85], [-2.4, 2.41, .86], [.6, 2.39, .85], [1.16, 2.30, .81]], crown: .08, side: [[2.12, 1.16, 'A'], [1.90, 1.0, 'g'], [.88, .86, 'P'], [-2.82, -2.82, '']], front: .10, back: .02, screen: .20, rear: .02, doors: [1.60, .80, -.45], lights: [2.52, .50], tails: [-2.74, .74], brow: [.80, .70], clad: true, cargo: true,
};
export const wheel = (k, x, z, r, wide, fine, rim = .70) => {   // seen from its outer side only
  const n = fine ? 14 : 8, ring = (q, d) => Array.from({ length: n }, (_, i) => { const a = i / n * 2 * PI; return [x + q * cos(a), r + q * sin(a), d]; });
  if (!fine) { k.face(ring(r, z), RUBBER, MATT); k.face(ring(r * rim, z + .008), '#85898c', METAL); return; }
  k.loft([ring(r, z - wide), ring(r, z - .03), ring(r * .95, z), ring(r * rim, z - .006)], RUBBER, MATT); const lip = ring(r * rim, z - .006), hub = [x, r, z - .045]; for (let i = 0; i < n; i++) k.face([lip[i], lip[(i + 1) % n], hub], i % 2 ? '#b4b8bb' : '#1f2021', i % 2 ? METAL : MATT); k.face(ring(r * .16, z - .030).filter((_, i) => i % 2), '#8c9094', METAL);
};
/** A sedan, an SUV or a van. */
function car(k, s, fine) {
  const ends = [s.plan[0][0], s.plan.at(-1)[0]], section = [[.18, .925], [.32, .97], [.5, .995], [.64, 1], [.82, .985], [1, .955], [1.25, .93]], tall = s.top[2][1] / 1.02, [sill, bumper, l0, l1, t1] = s.rows, body = [PAINT, '#ffffff'], glass = [GLASS, '#101417'], black = [MATT, '#1b1d1f'];
  const wide = (x, y) => on(s.plan, x) * on(section, y / tall), nose = [[.2, -.06], [.32, .01], [.5, .025], [.64, .005], [.78, -.035], [1, -.08]], tail = [[.3, .06], [.42, -.01], [.6, -.025], [.8, -.01], [1, .03]];
  /** A place on the skin; f runs from 1 at the right-hand side over 0 in the middle to -1. */
  const skin = (x, y, f = 1, lift = 0) => { const a = step(ends[1] - .5, ends[1], x), b = step(ends[0] + .5, ends[0], x), bend = 1 - f * f; return [x + a * (s.front * bend + on(nose, y / tall)) - b * (s.back * bend - on(tail, y / tall)), y + lift, f * wide(x, y)]; };
  const deck = (x, f) => { const y = on(s.top, x), a = abs(f); return skin(x, y, f, on(s.rise, x) * on([[0, 1], [.5, .85], [.9, .42], [1, 0]], a)); }, core = [0, s.top[2][1] * .75, 0], mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
  const rail = x => [on(s.rail.map(v => [v[0], v[1]]), x), on(s.rail.map(v => [v[0], v[2]]), x)], roof = (x, f, bend) => { const [y, z] = rail(x), a = abs(f); return [x + bend * (1 - f * f), y + s.crown * on([[0, 1], [.45, .88], [.82, .5], [1, 0]], a), f * z]; };
  const A = s.side[0], Z = s.side.at(-1), main = [...new Set(fine ? [...s.top.map(v => v[0]), A[0], Z[0]] : [ends[0], ends[0] + .3, ends[1] - .3, ends[1]])].sort((a, b) => a - b), edge = x => { const i = max(1, main.findIndex(v => v >= x - 1e-6)), a = main[i - 1], b = main[i]; return mix(deck(a, 1), deck(b, 1), (x - a) / (b - a)); };   // the shoulder, straight between the same places for all that meets there
  const paint = (x, y, f = 1) => {
    const front = x > ends[1] - .01, rear = x < ends[0] + .01, z = abs(f) * wide(x, y); if (y < sill) return s.clad || front || rear ? black : [PAINT, '#c9c9c9'];
    if (y > l0 && y < l1 && (front ? z > s.lights[1] : x > s.lights[0])) return [LENS, front && z < s.lights[1] + .10 ? '#33383c' : front ? '#c2ccd1' : '#8f999e']; if (y > l1 && y < t1 && (rear ? z > s.tails[1] : x < s.tails[0])) return [TAIL, rear && z < s.tails[1] + .12 ? '#5e0d10' : '#8e1214'];
    if (front && (y > l0 && y < l1 || y < bumper && z < .56)) return [MATT, '#0e0f10']; if (rear && s.clad && y < bumper) return black; return body; };
  // The sides, cut out round the wheels, with dark gaps round the doors.
  const levels = fine ? [0, ...s.rows, 9] : s.clad ? [0, sill, l0, l1, 9] : [0, l0, l1, 9], mid = (a, b) => fine ? (a + b) / 2 : a > l1 - .01 ? a + .02 : b - .02, clear = x => s.axles.every(a => abs(x - a) > s.arch + .03), cols = (fine ? s.plan.map(v => v[0]) : [ends[0], ends[0] + .3, ends[1] - .3, ends[1]]).filter(x => !fine || clear(x)).map(x => [x, on(s.low, x)]), gap = .007;
  const gone = x => { const a = s.axles.find(a => abs(x - a) < s.arch); return a === undefined ? on(s.low, x) : s.r + Math.sqrt(s.arch ** 2 - (x - a) ** 2); };
  if (fine) { for (const x of [s.lights[0], s.tails[0]]) if (clear(x)) cols.push([x, on(s.low, x)]); for (const x of s.doors) cols.push([x - gap, gone(x - gap)], [x + gap, gone(x + gap)]); for (const a of s.axles) for (let q = 0; q <= 7; q++) { const t = q / 7 * PI, x = a - s.arch * cos(t); if (q === 0) cols.push([x, on(s.low, x)]); cols.push([x + (q === 0 ? 1e-4 : q === 7 ? -1e-4 : 0), s.r + s.arch * sin(t)]); if (q === 7) cols.push([x, on(s.low, x)]); } }
  cols.sort((a, b) => a[0] - b[0]); const ladder = (x, low) => { const top = edge(x)[1]; return levels.map((v, i) => i ? max(low, min(top, v)) : low); }, at = (x, y) => { const e = edge(x); return y > e[1] - 1e-6 ? e : skin(x, y); };
  k.both(() => {
    for (let i = 1; i < cols.length; i++) { const [a, la] = cols[i - 1], [b, lb] = cols[i], p = ladder(a, la), q = ladder(b, lb), seam = fine && s.doors.some(d => abs(d - (a + b) / 2) < 1e-3); if (b - a < .001) continue;
      for (let j = 1; j < levels.length; j++) { if (p[j] - p[j - 1] + q[j] - q[j - 1] < .002) continue; const [made, colour] = seam && j > 1 ? [MATT, '#0a0b0b'] : paint((a + b) / 2, mid(levels[j - 1], min(levels[j], on(s.top, (a + b) / 2)))); k.face([at(a, p[j - 1]), at(b, q[j - 1]), at(b, q[j]), at(a, p[j])], colour, made); } }
    // Front and back.
    for (const x of ends) { const f = fine ? [1, .84, .66, .33, 0] : [1, .64, 0], y = ladder(x, on(s.low, x)); for (let i = 1; i < f.length; i++) for (let j = 1; j < y.length; j++) { const [made, colour] = paint(x, mid(y[j - 1], y[j]), (f[i] + f[i - 1]) / 2), p = (y, f) => y > on(s.top, x) - 1e-6 ? deck(x, f) : skin(x, y, f); k.face([p(y[j - 1], f[i - 1]), p(y[j - 1], f[i]), p(y[j], f[i]), p(y[j], f[i - 1])], colour, made, core); } }
    // Shoulder, bonnet and boot, with the gaps round their lids.
    const lid = f => A[0] + s.screen * (1 - (f / .9) ** 2), foot = f => Z[0] - s.rear * (1 - (f / .9) ** 2), across = fine ? [.9, .885, .45, 0] : [1, 0], dark = [MATT, '#0a0b0b'];
    if (fine) for (let i = 1; i < main.length; i++) k.face([deck(main[i - 1], 1), deck(main[i], 1), deck(main[i], .9), deck(main[i - 1], .9)], '#ffffff', PAINT, core);
    const cover = (xs, end) => { for (let i = 1; i < xs.length; i++) for (let j = 1; j < across.length; j++) { const at = (x, f) => (fine || f < 1 ? deck : edge)(x === null ? end(min(f, .9)) : x, f), [made, colour] = fine && (j === 1 || abs(xs[i] - xs[i - 1]) < .03 && xs[i] !== null) ? dark : body; k.face([at(xs[i - 1], across[j - 1]), at(xs[i], across[j - 1]), at(xs[i], across[j]), at(xs[i - 1], across[j])], colour, made, core); } };
    const ahead = main.filter(x => x > A[0] + s.screen + .05), behind = main.filter(x => x < Z[0] - s.rear - .03), n = ends[1] - .11; cover(fine ? [null, ...ahead.slice(0, -1), n, n + .014, ends[1]] : [null, main[2], main[3]], lid); if (!s.cargo) cover(fine ? [...behind, null] : [main[0], main[1], null], foot);
    // Windows and pillars. The glass stops short of the roof.
    const base = x => fine ? deck(x, .9) : edge(x), head = x => roof(x, 1, 0), brow = fine ? s.brow : [1, 1];
    for (let i = 1; i < s.side.length; i++) { const [xa, ya, what] = s.side[i - 1], [xb, yb] = s.side[i], q = mix(base(xa), head(ya), brow[1]), p = mix(base(xb), head(yb), brow[1]), tone = what === 'g' ? glass : what === 'B' ? [MATT, '#0a0b0c'] : body, n = what === 'P' && fine ? 3 : 1;
      if (n > 1) { for (let c = 0; c < n; c++) { const u = xa + (xb - xa) * c / n, v = xa + (xb - xa) * (c + 1) / n, m = ya + (yb - ya) * c / n, w = ya + (yb - ya) * (c + 1) / n; k.face([base(v), base(u), head(m), head(w)], '#ffffff', PAINT, core); } continue; }
      k.face([base(xb), base(xa), q, p], tone[1], tone[0], core); if (fine) k.face([p, q, head(ya), head(yb)], what === 'B' || what === 'g' && !s.cargo ? '#0d0e0f' : '#ffffff', what === 'B' || what === 'g' && !s.cargo ? MATT : PAINT, core); }
    const u = fine ? [1, .82, .45, 0] : [1, 0], pane = (low, high, tone, t0, t1) => { for (let j = 1; j < u.length; j++) { const p = (f, t) => mix(low(f), high(f), t); k.face([p(u[j - 1], t0), p(u[j], t0), p(u[j], t1), p(u[j - 1], t1)], tone[1], tone[0], core); } }, w0 = f => fine || f < 1 ? deck(lid(f * .9), f * .9) : edge(A[0]), w1 = f => roof(A[1], f, s.screen * .55), r0 = f => fine || f < 1 ? deck(foot(f * .9), f * .9) : edge(Z[0]), r1 = f => roof(Z[1], f, -s.rear * .5);
    if (fine) { pane(w0, w1, [MATT, '#141517'], 0, .05); pane(w0, w1, glass, .05, brow[0]); pane(w0, w1, body, brow[0], 1); if (s.cargo) pane(r0, r1, body, 0, 1); else { pane(r0, r1, glass, .03, .93); pane(r0, r1, body, .93, 1); pane(r0, r1, black, 0, .03); } } else { pane(w0, w1, glass, 0, 1); pane(r0, r1, s.cargo ? body : glass, 0, 1); }
    const rx = fine ? [Z[1], ...s.rail.map(v => v[0]).filter(x => x > Z[1] + .1 && x < A[1] - .1), A[1]] : [Z[1], (Z[1] + A[1]) / 2, A[1]]; for (let i = 1; i < rx.length; i++) for (let j = 1; j < u.length; j++) { const at = (x, f) => roof(x, f, x === A[1] ? s.screen * .55 : x === Z[1] ? -s.rear * .5 : 0); k.face([at(rx[i - 1], u[j - 1]), at(rx[i], u[j - 1]), at(rx[i], u[j]), at(rx[i - 1], u[j])], '#ffffff', PAINT, core); }
    for (const a of s.axles) wheel(k, a, wide(a, .5) - (fine ? .03 : -.012), s.r, .22, fine);
    if (!fine) return;
    // Inside the arches it is dark; some cars have a plastic lip round them.
    for (const a of s.axles) { const ring = (r, lift, inner) => Array.from({ length: 8 }, (_, q) => { const t = q / 7 * PI, x = a - r * cos(t), y = s.r + r * sin(t); return inner ? [x, y, .50] : (p => [p[0], p[1], p[2] + lift])(skin(x, y)); }), rim = ring(s.arch, 0), deep = ring(s.arch, 0, true); for (let q = 1; q < 8; q++) k.face([rim[q - 1], deep[q - 1], deep[q], rim[q]], '#0a0a0b', MATT); k.face(deep.concat([[a + s.arch, .14, .50], [a - s.arch, .14, .50]]).reverse(), '#060606', MATT);
      if (s.clad) { const i = ring(s.arch - .004, .012), o = ring(s.arch + .055, .012); for (let q = 1; q < 8; q++) k.face([i[q - 1], i[q], o[q], o[q - 1]], '#1b1d1f', MATT, [a, .4, 0]); } }
    // Handles, mirrors, rails on the roof.
    const [d0, d1, d2] = s.doors; for (const x of s.cargo ? [d1 + .16, d1 - .16] : [d1 + .17, d2 + .19]) { const y = .845 * tall, p = skin(x, y)[2] - .004; k.face([[x - .10, y - .028, p + .006], [x + .08, y - .028, p + .006], [x + .08, y + .018, p + .006], [x - .10, y + .018, p + .006]], '#0b0c0d', MATT); k.box(x - .11, x + .09, y - .008, y + .016, p, p + .034, '#ffffff', PAINT, 'z'); }
    const m = A[0] - (s.cargo ? .20 : .23), my = on(s.top, m) + (s.cargo ? .22 : .12), mz = wide(m, on(s.top, m)) - .02, h = s.cargo ? .17 : .075, [mm, mc] = s.cargo ? black : body, box = (x, y, d, q) => [[x - .05, y - h * q, mz + d], [x + .07 * q, y - h * .8 * q, mz + d], [x + .07 * q, y + h * .8 * q, mz + d], [x - .05, y + h * q, mz + d]]; k.loft([box(m, my, .05, .85), box(m, my, .15, 1), box(m - .02, my, .23, .8)], mc, mm, 'ab', false, [m, my, mz + .14]); k.face([[m - .054, my - h * .8, mz + .07], [m - .054, my - h * .8, mz + .20], [m - .054, my + h * .8, mz + .20], [m - .054, my + h * .8, mz + .07]], '#1a2024', GLASS, [m, my, mz + .14]); k.box(m - .03, m + .03, my - h - .03, my - h * .5, mz - .05, mz + .10, '#141516', MATT, 'x');
    if (s.rails) { const y = rail(-.8)[0], z = rail(-.8)[1] - .05; k.box(-1.70, -.06, y + .055, y + .08, z - .03, z, '#2b2e31', METAL, 'yz'); for (const x of [-1.70, -.88, -.10]) k.box(x, x + .05, y, y + .06, z - .03, z, '#2b2e31', METAL, 'yYz'); }
    if (s.cargo) { for (const y of [1.55, 1.95]) k.box(-2.55, .55, y, y + .022, .955 - (y - 1.25) * .11, .968 - (y - 1.25) * .11, '#ffffff', PAINT, 'z'); const g = (x, y) => [x, y, .997 - (y - 1.25) * .118]; for (const x of [.80, -.45]) k.face([g(x - gap, 1.25), g(x + gap, 1.25), g(x + gap, 2.28), g(x - gap, 2.28)], '#0a0b0b', MATT); }
  });
  const low = on(s.low, 0) + .01; if (!fine) return; k.face([[ends[0] + .15, low, -.6], [ends[1] - .1, low, -.6], [ends[1] - .1, low, .6], [ends[0] + .15, low, .6]], '#060606', MATT);
  // Number plates and wipers.
  const plate = (x, y, d) => k.face([[x, y - .075, -.155], [x, y - .075, .155], [x - d * .008, y + .075, .155], [x - d * .008, y + .075, -.155]], '#bfc2bf', MATT, core), end = (y, i) => skin(ends[i], y, 0)[0]; plate(end((bumper + l0) / 2, 1) + .012, (bumper + l0) / 2, 1); if (!s.cargo) plate(end((l1 + t1) / 2, 0) - .012, (l1 + t1) / 2, -1); else plate(end(bumper + .09, 0) - .012, bumper + .1, -1);
  const g = (t, z) => { const x0 = A[0] + s.screen, x1 = A[1] + s.screen * .55, y0 = deck(x0, 0)[1], y1 = rail(A[1])[0] + s.crown, b = (z / .8) ** 2 * s.screen * (1 - .45 * t); return [x0 + (x1 - x0) * t - b + .014, y0 + (y1 - y0) * t + .010, z]; }; for (const z of [-.50, .12]) k.face([g(.05, z), g(.075, z), g(.14, z + .5), g(.115, z + .5)], '#08090a', MATT, core);
  if (s.cargo) { const x = ends[0] - .02; k.box(x - .02, x, .5, 2.30, -.010, .010, '#0a0b0b', MATT, 'X'); for (const d of [-1, 1]) { k.box(x - .012, x + .02, 1.42, 1.98, d > 0 ? .10 : -.74, d > 0 ? .74 : -.10, '#101417', GLASS, 'X'); k.box(x - .03, x + .02, 1.1, 1.2, d * .9 - .03, d * .9 + .03, '#6d7276', METAL, 'X'); } k.box(ends[0] - .14, ends[0] + .1, .38, .52, -.90, .90, '#1f2123', MATT); }
}
function taxi(k, fine) { car(k, SEDAN, fine); const y = 1.445, x = -.36; k.loft([[[x - .10, y, .30], [x + .10, y, .30], [x + .10, y, -.30], [x - .10, y, -.30]], [[x - .06, y + .15, .27], [x + .06, y + .15, .27], [x + .06, y + .15, -.27], [x - .06, y + .15, -.27]]], '#f4ecd0', SIGN, 'b'); if (fine) k.box(x - .13, x + .13, y - .02, y + .012, -.34, .34, '#1b1c1e', MATT); }

function truck(k, fine) {   // a small cab-over with a closed box behind it
  const W = 1.02, white = '#ffffff', front = [[3.50, .42], [3.57, .62], [3.57, .98], [3.52, 1.24], [3.50, 1.30], [3.16, 2.14], [3.06, 2.26], [2.90, 2.32]], cols = fine ? [1, .93, .5, 0] : [1, 0], at = ([x, y], f) => [x - .13 * f * f * (y > .5 ? 1 : .6) - (abs(f) > .95 ? .05 : 0), y, f * W * (1 - max(0, y - 1.3) * .055)], core = [2.7, 1.3, 0];
  const what = (y, f) => y > 1.32 && y < 2.12 ? (f > .94 ? [white, PAINT] : ['#0f1316', GLASS]) : y < .62 ? ['#2a2c2f', MATT] : y < .98 && f > .6 ? ['#8b959a', LENS] : y > .98 && y < 1.24 && f < .8 ? ['#17181a', MATT] : [white, PAINT];
  k.both(() => {
    for (let i = 1; i < front.length; i++) for (let j = 1; j < cols.length; j++) k.face([at(front[i - 1], cols[j - 1]), at(front[i - 1], cols[j]), at(front[i], cols[j]), at(front[i], cols[j - 1])], ...what((front[i - 1][1] + front[i][1]) / 2, (cols[j - 1] + cols[j]) / 2), core);
    const e = i => at(front[i], 1), z = W, up = y => W * (1 - max(0, y - 1.3) * .055), B = 1.96, ax = 2.62, R = .50; // the cab's side
    k.face([[B, 1.30, up(1.3)], e(4), e(3), e(2), [B, .98, z]].reverse(), white, PAINT, core); k.face([[B, 2.32, up(2.32)], e(7), e(6), [3.02, 2.12, up(2.12)], [B, 2.12, up(2.12)]], white, PAINT, core); k.face([[B, 1.30, up(1.3)], [2.12, 1.30, up(1.3)], [2.12, 2.12, up(2.12)], [B, 2.12, up(2.12)]], white, PAINT, core);
    k.face([[2.12, 1.30, up(1.3)], [3.30, 1.30, up(1.3)], [3.02, 2.12, up(2.12)], [2.12, 2.12, up(2.12)]], '#0f1316', GLASS, core); k.face([[3.30, 1.30, up(1.3)], e(4), e(5), [3.02, 2.12, up(2.12)]], white, PAINT, core); k.face([[3.02, 2.12, up(2.12)], e(5), e(6)], white, PAINT, core);
    const n = fine ? 8 : 2; for (let q = 1; q <= n; q++) { const p = t => [ax - R * cos(t), .40 + R * sin(t), z], a = p((q - 1) / n * PI), b = p(q / n * PI); k.face([a, b, [b[0], .98, z], [a[0], .98, z]], white, PAINT, core); if (fine) k.face([a, b, [b[0], b[1], .6], [a[0], a[1], .6]], '#0c0c0d', MATT, [ax, 3, .8]); }
    k.face([[B, .55, z], [ax - R, .55, z], [ax - R, .98, z], [B, .98, z]], white, PAINT, core); k.face([[ax + R, .42, z], e(0), e(1), e(2), [ax + R, .98, z]], '#2a2c2f', MATT, core);
    k.face([[B, 2.32, up(2.32)], [B, 2.32, 0], at(front[7], 0), at(front[7], cols[1]), e(7)], white, PAINT, [2.5, 1, 0]); k.face([[B, .55, z], [B, .55, 0], [B, 2.32, 0], [B, 2.32, up(2.32)]], white, PAINT, core);
    wheel(k, ax, W - .02, .40, .26, fine, .62); wheel(k, -2.05, 1.12, .40, .52, fine, .62);
    // The box: a skin of white panels in a metal frame.
    const x0 = -3.62, x1 = 1.78, y0 = .98, y1 = 3.40, w = 1.20; k.face([[x0, y0, w], [x1, y0, w], [x1, y1, w], [x0, y1, w]], '#d9dad6', MATT); if (!fine) k.box(-3.5, 1.9, .55, .98, 0, .75, '#151617', MATT, 'zy');
    if (!fine) return;
    for (const [a, b, c, d] of [[x0, x1, y0, y0 + .10], [x0, x1, y1 - .10, y1], [x0, x0 + .09, y0, y1], [x1 - .09, x1, y0, y1]]) k.box(a, b, c, d, w, w + .018, '#a4a8aa', METAL, 'z'); for (let x = x0 + .75; x < x1 - .4; x += .72) k.box(x, x + .025, y0 + .1, y1 - .1, w, w + .010, '#c4c6c3', MATT, 'zyY');
    k.box(-3.45, 1.95, .62, .84, .32, .42, '#151617', MATT); k.box(.35, 1.35, .45, .85, .55, .98, '#3b3e41', METAL); k.box(-3.05, -2.62, .32, .86, .72, 1.10, '#141414', MATT, 'y');   // frame, tank, mud flap
    k.box(3.0, 3.06, 1.25, 1.32, W - .1, W + .26, DARK, MATT); k.box(2.98, 3.08, 1.36, 1.78, W + .10, W + .32, DARK, MATT); k.box(-3.66, -3.60, .80, .95, .80, 1.05, '#8e1214', TAIL); k.box(3.44, 3.5, 2.20, 2.23, .2, .4, '#c98a1c', LENS);
    for (const [a, b, c, d] of [[2.10, .60, .016, .72], [3.28, 1.0, .016, .30]]) k.box(a, a + c, b, b + d, W, W + .006, '#0d0e0f', MATT, 'z'); k.box(2.2, 2.36, 1.12, 1.16, W, W + .03, DARK, MATT, 'z');
  });
  const x0 = -3.62, x1 = 1.78, w = 1.20; k.face([[x0, 3.40, w], [x1, 3.40, w], [x1, 3.40, -w], [x0, 3.40, -w]], '#cfd1ce', MATT); k.face([[x1, .98, w], [x1, .98, -w], [x1, 3.40, -w], [x1, 3.40, w]], '#d2d3cf', MATT); k.face([[x0, .98, w], [x0, 3.40, w], [x0, 3.40, -w], [x0, .98, -w]].reverse(), '#a4a8aa', METAL, [0, 2, 0]);
  if (fine) { for (let y = 1.10; y < 3.2; y += .30) k.box(x0 - .02, x0, y, y + .285, -1.06, 1.06, '#cbccc8', MATT, 'X'); k.box(x0 - .04, x0, 1.14, 1.20, -.15, .15, DARK, METAL); k.box(x0 - .16, x0 + .05, .55, .66, -1.1, 1.1, '#3b3e41', METAL); k.face([[x0, .98, w], [x0, .98, -w], [x1, .98, -w], [x1, .98, w]], '#0b0b0b', MATT, [0, 3, 0]); }
}

// --- lamps and signals -----------------------------------------------------------------------------------------------------
function lamp(k, fine) {
  const sides = fine ? 8 : 4, grey = '#85898b', arm = [[0, 7.75, 0], [.06, 8.35, 0], [.36, 8.78, 0], [.92, 8.99, 0], [1.62, 9.05, 0], [2.15, 9.03, 0]];
  k.turned(0, 0, fine ? [[.105, .5], [.052, 8.05]] : [[.105, 0], [.052, 7.8]], sides, grey, MATT, 'b', PI / 8); k.pipe(fine ? arm : [arm[0], arm[2], arm[5]], fine ? .034 : .04, fine ? 6 : 3, grey, MATT);
  if (fine) { k.turned(0, 0, [[.215, 0], [.215, .10], [.165, .20], [.15, .55], [.108, .72]], 8, '#7a7e80', MATT, '', PI / 8); k.box(.13, .152, .24, .46, -.05, .05, '#6c7072', MATT, 'x'); k.pipe([[.01, 7.1, 0], [.34, 7.7, 0], [.40, 8.78, 0]], .016, 4, grey, MATT); for (const y of [7.1, 7.75]) k.turned(0, 0, [[.075, y - .06], [.075, y + .06]], 8, '#75797b', MATT, 'ab'); k.turned(1.98, 0, [[.045, 9.10], [.045, 9.19], [.02, 9.21]], 6, '#3b3f43', MATT, 'b'); k.box(.10, .108, 2.2, 2.65, -.15, .15, '#b9bdbd', MATT); k.box(.109, .111, 2.24, 2.61, -.12, .12, '#a33a35', MATT); }
  // The cobra head: a flat, tapering shell with the light under it.
  const ring = (x, w, y, h) => { const n = fine ? 8 : 4; return Array.from({ length: n }, (_, i) => { const a = (i + .5) / n * 2 * PI, u = sin(a); return [x, y + (u > 0 ? h * u : h * .35 * u), w * cos(a)]; }).reverse(); }, head = [[1.92, .05, 9.02, .06], [2.12, .11, 9.02, .09], [2.36, .165, 9.0, .105], [2.60, .15, 8.985, .085], [2.74, .07, 8.98, .04]];
  k.loft((fine ? head : [head[0], head[2], head[4]]).map(v => ring(...v)), '#8d9193', MATT, 'ab'); k.face([[2.14, 8.955, -.10], [2.62, 8.94, -.115], [2.62, 8.94, .115], [2.14, 8.955, .10]], '#e9e4d4', LAMP);
}
/** A housing with three lights, facing x, its middle at (0, 0, 0). */
function head(k, fine, cross = 0) {
  const s = .345, d = .10; if (!fine) { k.box(-d, d, -1.5 * s, 1.5 * s, -s / 2, s / 2, YELLOW, MATT, 'yY'); [RED, AMBER, GREEN].forEach((c, i) => { const y = (1 - i) * s; k.face([[d + .01, y - .13, .13], [d + .01, y - .13, -.13], [d + .01, y + .13, -.13], [d + .01, y + .13, .13]], '#ffffff', c + cross); }); return; }
  for (let i = 0; i < 3; i++) {
    const y = (1 - i) * s, h = s / 2 - .006, n = 12, r = .145, ring = q => Array.from({ length: n }, (_, j) => { const a = j / n * 2 * PI; return [d + .004, y + q * sin(a), -q * cos(a)]; });
    k.loft([[[-d, y - h, h], [-d, y - h, -h], [-d, y + h, -h], [-d, y + h, h]], [[d, y - h, h], [d, y - h, -h], [d, y + h, -h], [d, y + h, h]]].map(v => v.map(p => p)), YELLOW, MATT, 'ab'); k.face(ring(r + .016), '#151617', MATT); k.face(ring(r).map(p => [p[0] + .003, p[1], p[2]]), '#ffffff', [RED, AMBER, GREEN][i] + cross);
    for (let j = 0; j < 6; j++) { const a = j / 6 * PI * 1.24 - .12 * PI, b = (j + 1) / 6 * PI * 1.24 - .12 * PI, q = r + .018, p = (t, x) => [x, y + q * sin(t), q * cos(t)], far = d + .24; k.face([p(a, d), p(a, far - .05), p(b, far), p(b, d)].map((v, m) => m === 1 && j === 5 ? p(a, far) : v), YELLOW, MATT); k.face([p(a, d), p(a, far - .05), p(b, far), p(b, d)].reverse(), '#121314', MATT); }
  }
}
/** The box with the hand and the walking figure, facing x. */
function crossing(k, fine, cross = 0) {
  k.box(-.10, .10, -.23, .23, -.23, .23, YELLOW, MATT); k.face([[.104, -.20, .20], [.104, -.20, -.20], [.104, .20, -.20], [.104, .20, .20]], '#0b0c0c', MATT); const x = .108, draw = (list, made) => { for (const f of list) k.face(f.map(([z, y]) => [x, y, -z]), '#ffffff', made + cross, [0, 0, 0]); };
  if (!fine) { draw([[[-.14, -.13], [.0, -.13], [.0, .13], [-.14, .13]]], HAND); draw([[[.03, -.13], [.13, -.13], [.13, .13], [.03, .13]]], WALK); return; }
  draw([[[-.165, -.14], [-.055, -.14], [-.035, .01], [-.175, .01]], [[-.175, .01], [-.150, .01], [-.152, .13], [-.175, .12]], [[-.143, .01], [-.118, .01], [-.118, .155], [-.143, .155]], [[-.110, .01], [-.085, .01], [-.083, .15], [-.108, .15]], [[-.077, .01], [-.052, .01], [-.046, .12], [-.069, .125]], [[-.045, -.07], [-.005, .0], [-.018, .02], [-.045, -.02]]], HAND);
  draw([[[.085, .105], [.115, .105], [.12, .135], [.10, .155], [.08, .135]], [[.07, -.01], [.115, -.01], [.12, .09], [.075, .09]], [[.07, -.01], [.10, -.02], [.055, -.15], [.03, -.145]], [[.085, -.01], [.115, -.01], [.165, -.13], [.14, -.145]], [[.075, .09], [.075, .06], [.035, .0], [.025, .015]], [[.12, .09], [.115, .06], [.155, .02], [.165, .035]]], WALK);
}
const foot = (k, r) => k.turned(0, 0, [[r * 2.1, 0], [r * 2.1, .08], [r * 1.55, .18], [r * 1.4, .75], [r * 1.02, .92]], 8, '#767b7d', MATT, '', PI / 8);
function mast(k, fine) {   // the arm reaches to the right of someone facing its lights... seen from the car it comes from the right-hand corner
  const sides = fine ? 8 : 4; k.turned(0, 0, [[.10, fine ? .8 : 0], [.075, 6.75]], sides, STEEL, MATT, 'b', PI / 8); k.pipe([[0, 5.55, 0], [0, 5.78, 2.2], [0, 5.88, 6.1]], fine ? [.055, .05, .038] : .05, fine ? 6 : 3, STEEL, MATT, 'b');
  const heads = [[6.0, 5.22], [3.1, 5.17]]; for (const [z, y] of heads) k.put(.02, y, z, 0, () => head(k, fine)); k.put(.24, 3.55, -.02, 0, () => head(k, fine)); k.put(.22, 2.62, 0, 0, () => crossing(k, fine)); k.put(0, 2.62, -.24, PI / 2, () => crossing(k, fine, CROSS));
  if (!fine) { return; }
  foot(k, .105); k.pipe([[0, 6.62, 0], [0, 5.87, 3.3]], .011, 4, '#6f7476', MATT); k.pipe([[0, 6.62, .02], [0, 5.90, 5.4]], .011, 4, '#6f7476', MATT); k.turned(0, 0, [[.09, 6.75], [.10, 6.82], [.05, 6.92]], 8, '#7d8284', MATT, 'b'); k.turned(0, 0, [[.13, 5.42], [.13, 5.68]], 8, '#7d8284', MATT, 'ab');
  for (const [z, y] of heads) k.box(-.02, .02, y + .5, 5.9, z - .02, z + .02, '#6f7476', MATT, 'yY'); for (const y of [3.95, 3.15, 2.78, 2.48]) k.box(0, .2, y - .015, y + .015, -.03, .0, '#6f7476', MATT, 'xX'); k.box(-.27, -.09, 1.35, 2.0, -.17, .17, '#8b9092', MATT);   // the control box
}
function post(k, fine) {
  k.turned(0, 0, [[.075, fine ? .7 : 0], [.06, 3.95]], fine ? 8 : 4, STEEL, MATT, 'b', PI / 8); k.put(.27, 3.42, -.10, 0, () => head(k, fine)); k.put(-.10, 3.42, .27, -PI / 2, () => head(k, fine, CROSS)); k.put(.25, 2.50, -.15, 0, () => crossing(k, fine)); k.put(-.15, 2.50, .25, -PI / 2, () => crossing(k, fine, CROSS));
  if (!fine) { return; } foot(k, .078); k.turned(0, 0, [[.06, 3.95], [.05, 4.62], [.02, 4.68]], 8, STEEL, MATT, 'b'); for (const y of [3.9, 2.95, 2.68, 2.36]) { k.box(0, .2, y - .015, y + .015, -.06, -.02, '#6f7476', MATT, 'xX'); k.box(-.06, -.02, y - .015, y + .015, 0, .2, '#6f7476', MATT, 'zZ'); }
}

// --- on the pavement -------------------------------------------------------------------------------------------------------
function hydrant(k, fine) {
  const iron = '#1f2123', cap = '#a3a7a8', n = fine ? 12 : 6, spout = (dir, y, r, out) => { const ring = (q, d) => Array.from({ length: fine ? 8 : 5 }, (_, i) => { const a = i / (fine ? 8 : 5) * 2 * PI; return dir ? [q * cos(a) * dir, y + q * sin(a), d * dir] : [d, y + q * sin(a), -q * cos(a)]; }); k.loft([ring(r, .08), ring(r, out - .05)], iron, MATT); k.loft([ring(r * 1.22, out - .055), ring(r * 1.22, out)], cap, METAL, fine ? 'ab' : 'b'); if (fine) k.loft([ring(r * .36, out), ring(r * .36, out + .03)], cap, METAL, 'b'); };
  if (!fine) { k.turned(0, 0, [[.13, 0], [.105, .52], [.12, .55], [.07, .72]], n, iron, MATT, 'b'); k.turned(0, 0, [[.124, .55], [.075, .74]], n, cap, METAL, 'b'); spout(0, .42, .06, .21); return; }
  k.turned(0, 0, [[.165, 0], [.165, .045], [.12, .05], [.112, .10], [.105, .46], [.115, .50]], n, iron, MATT); k.turned(0, 0, [[.150, .50], [.150, .545]], n, iron, MATT, 'ab'); k.turned(0, 0, [[.128, .545], [.122, .60], [.095, .665], [.045, .70], [.03, .705]], n, cap, METAL, 'b'); k.turned(0, 0, [[.030, .70], [.026, .76]], 5, cap, METAL, 'b');
  spout(0, .40, .062, .215); spout(1, .41, .042, .19); spout(-1, .41, .042, .19); for (let i = 0; i < 6; i++) { const a = (i + .5) / 6 * 2 * PI; k.put(.137 * cos(a), .545, .137 * sin(a), 0, () => k.box(-.012, .012, 0, .018, -.012, .012, '#4d5052', MATT, 'y')); }
}
function basket(k, fine) {
  const H = .84, r = y => .215 + (y / H) * .075, n = fine ? 14 : 8, wire = '#ffffff', ring = (q, y) => Array.from({ length: n }, (_, i) => { const a = -i / n * 2 * PI; return [q * cos(a), y, q * sin(a)]; }), band = (y, h, w) => { k.loft([ring(r(y), y), ring(r(y + h), y + h)], w, PAINT); k.loft([ring(r(y) - .004, y).reverse(), ring(r(y + h) - .004, y + h).reverse()], w, PAINT); };
  k.turned(0, 0, [[r(0) - .03, .05], [r(.8) - .035, .80]], fine ? 10 : 6, '#3a3c3b', MATT); k.turned(0, 0, [[r(.8) - .035, .78], [.02, .83]], fine ? 10 : 6, '#5b5751', MATT);   // the bag, and what is in it
  if (!fine) { for (const [y, h] of [[0, .05], [.38, .04], [.79, .05]]) k.loft([ring(r(y), y), ring(r(y + h), y + h)], wire, PAINT); for (let i = 0; i < 8; i++) { const a = i / 8 * 2 * PI, c = cos(a), s = sin(a), w = .022; k.face([[r(0) * c + s * w, 0, r(0) * s - c * w], [r(H) * c + s * w, H, r(H) * s - c * w], [r(H) * c - s * w, H, r(H) * s + c * w], [r(0) * c - s * w, 0, r(0) * s + c * w]], wire, PAINT, [0, .4, 0]); } return; }
  for (const [y, h] of [[0, .05], [.20, .014], [.40, .03], [.60, .014], [H - .045, .05]]) band(y, h, wire); k.turned(0, 0, [[r(H) - .002, H + .002], [r(H) + .012, H - .02], [r(H) - .002, H - .05]].reverse(), n, wire, PAINT); k.face(ring(r(0), .03), '#1c2a22', MATT);
  for (let i = 0; i < 28; i++) { const a = i / 28 * 2 * PI, c = cos(a), s = sin(a), w = .0055; k.sheet([[r(0) * c + s * w, 0, r(0) * s - c * w], [r(H) * c + s * w, H, r(H) * s - c * w], [r(H) * c - s * w, H, r(H) * s + c * w], [r(0) * c - s * w, 0, r(0) * s + c * w]], wire, PAINT); }
  const bits = [['#e8e4da', .06, .02, .10], ['#b5432f', -.10, .06, .05], ['#cfd6da', .02, -.12, .07], ['#8a6a45', -.04, -.02, .12], ['#e6c64a', .12, -.07, .045]]; bits.forEach(([c, x, z, s], i) => k.put(x, .80, z, i * 1.3, () => k.box(-s, s, 0, .035 + i % 3 * .03, -s * .7, s * .7, c, MATT, 'y')));
  k.turned(0, 0, [[r(.7) + .004, .70], [r(.8) + .010, .80]], n, '#4a4d4c', MATT);   // the bag folded over the edge
}
function shelter(k, fine) {   // open towards the kerb, the lit panel at one end
  const L = 2.15, D = .72, H = 2.42, steel = '#9ea3a5', p = .04; k.box(-D - .08, D + .22, H, H + .07, -L - .12, L + .12, '#7f8587', METAL, fine ? 'yY' : 'y');
  if (fine) { k.face([[-D - .08, H + .07, L + .12], [D + .22, H + .07, L + .12], [D + .22, H + .07, -L - .12], [-D - .08, H + .07, -L - .12]], '#9fb0b4', CLEAR); k.face([[-D - .08, H, L + .12], [D + .22, H, L + .12], [D + .22, H, -L - .12], [-D - .08, H, -L - .12]].reverse(), '#9fb0b4', CLEAR); for (const z of [-L, -L / 3, L / 3, L]) k.box(-D - .04, D + .18, H - .06, H + .04, z - .03, z + .03, steel, METAL); }
  for (const z of [-L, L]) for (const x of [-D, D - .1]) k.box(x - p, x + p, 0, H, z - p, z + p, steel, METAL, 'yY'); if (fine) for (const z of [-L / 3, L / 3]) k.box(-D - p, -D + p, 0, H, z - p, z + p, steel, METAL, 'yY');
  const glass = pts => fine ? k.sheet(pts, '#9db3b5', CLEAR) : k.sheet(pts, '#8fa3a6', CLEAR); glass([[-D, .18, -L + .05], [-D, .18, L - .05], [-D, H - .1, L - .05], [-D, H - .1, -L + .05]]); glass([[-D + .05, .18, -L], [D - .25, .18, -L], [D - .25, H - .1, -L], [-D + .05, H - .1, -L]]);
  if (fine) for (const y of [.16, H - .10]) { k.box(-D - .015, -D + .015, y, y + .035, -L, L, steel, METAL); k.box(-D, D - .1, y, y + .035, -L - .015, -L + .015, steel, METAL); }
  // The panel: a poster on both sides.
  const a = -.62, b = .60, z0 = L - .10, z1 = L + .10, y0 = .32, y1 = 2.18; k.box(a, b, y0 - .22, y1 + .12, z0, z1, '#4b5053', METAL); for (const [z, d] of [[z1 + .006, 1], [z0 - .006, -1]]) { const [l, r] = d > 0 ? [a + .07, b - .07] : [b - .07, a + .07]; k.print([[l, y0 - .02, z], [r, y0 - .02, z], [r, y1, z], [l, y1, z]], d > 0 ? TILE.AD : TILE.AD2, LIT); }
  if (!fine) { k.box(-.52, -.12, .43, .50, -1.4, .9, '#8f989b', METAL, 'xyz'); return; }
  k.box(-.55, -.14, .44, .48, -1.45, .95, '#a6abac', METAL); k.box(-.60, -.56, .58, .90, -1.45, .95, '#a6abac', METAL); for (const z of [-1.35, -.25, .85]) { k.box(-.40, -.34, 0, .44, z - .03, z + .03, '#7d8385', METAL, 'yY'); k.box(-.55, -.18, .48, .66, z - .015, z + .015, '#7d8385', METAL, 'y'); }
  k.box(-.30, -.20, H - .02, H, -L + .15, L - .2, '#fff3d8', SIGN); k.box(D + .20, D + .24, H - .05, H + .13, -L - .12, L + .12, '#595f61', METAL); k.box(-D + .02, -D + .03, 1.05, 1.95, -L + .35, -L + .95, '#dfe2df', MATT); k.print([[-D + .034, 1.08, -L + .92], [-D + .034, 1.08, -L + .38], [-D + .034, 1.92, -L + .38], [-D + .034, 1.92, -L + .92]], TILE.TIMES, PRINT);
}
function kiosk(k, fine) {   // slim, its narrow side to the kerb, a tall screen on both broad sides
  const w = .455, t = .145, H = 2.90, skin = '#8c9296', oval = (y, a, b) => { const c = .05; return [[a - c, y, b], [a, y, b - c], [a, y, -b + c], [a - c, y, -b], [-a + c, y, -b], [-a, y, -b + c], [-a, y, b - c], [-a + c, y, b]]; };
  if (fine) { k.loft([oval(0, w + .03, t + .03), oval(.06, w + .03, t + .03), oval(.07, w, t), oval(H - .02, w, t), oval(H, w - .02, t - .02)], skin, METAL, 'b'); } else k.box(-w, w, 0, H, -t, t, skin, METAL, 'y');
  for (const d of [-1, 1]) { const f = (x, X, y, Y, o, c, m) => k.face([[x, y, d * (t + o)], [X, y, d * (t + o)], [X, Y, d * (t + o)], [x, Y, d * (t + o)]], c, m, [0, (y + Y) / 2, 0]); f(-w + .02, w - .02, 1.12, H - .05, .004, '#090a0b', GLASS); k.print([[-.36 * d, 1.30, d * (t + .009)], [.36 * d, 1.30, d * (t + .009)], [.36 * d, 2.56, d * (t + .009)], [-.36 * d, 2.56, d * (t + .009)]], d > 0 ? TILE.AD : TILE.AD2, LIT); if (fine) { f(-.40, .40, .16, 1.0, .004, '#a4aaad', METAL); for (let i = 0; i < 7; i++) f(-.34, .34, .25 + i * .1, .275 + i * .1, .007, '#767c80', MATT); } }
  const s = -w - .004, q = (z, Z, y, Y, o, c, m) => k.face([[s - o, y, z], [s - o, y, Z], [s - o, Y, Z], [s - o, Y, z]], c, m, [0, (y + Y) / 2, 0]); q(-.12, .12, .85, 1.62, .0, '#131517', GLASS); if (fine) { k.print([[s - .005, 1.22, -.09], [s - .005, 1.22, .09], [s - .005, 1.50, .09], [s - .005, 1.50, -.09]], TILE.MAP, LIT); q(-.05, .05, .95, 1.06, .005, '#5b6165', MATT); q(.055, .10, 1.09, 1.135, .008, '#b01c1c', MATT); }
  if (fine) k.box(-.30, .30, H, H + .16, -.10, .10, '#6b7175', METAL, 'y');
}
function bench(k, fine) {
  const L = 1.05, metal = '#a9aeaf', seat = [[.27, .435], [.255, .455], [.0, .445], [-.20, .43]], back = [[-.20, .43], [-.265, .50], [-.315, .70], [-.345, .86]], strip = (line, made, gap) => { for (let i = 1; i < line.length; i++) { const [a, b] = [line[i - 1], line[i]]; const n = fine && gap ? 3 : 1; for (let q = 0; q < n; q++) { const z0 = -L + q * 2 * L / n + (n > 1 ? .012 : 0), z1 = -L + (q + 1) * 2 * L / n - (n > 1 ? .012 : 0); k.sheet([[a[0], a[1], z1], [a[0], a[1], z0], [b[0], b[1], z0], [b[0], b[1], z1]], metal, made); } } };
  strip(fine ? seat : [seat[1], seat[3]], METAL, true); strip(fine ? back : [back[0], back[3]], EXTRA, true); for (const z of fine ? [-L, -L / 3, L / 3, L] : [-L, L]) { k.box(-.16, -.10, 0, .43, z - .025, z + .025, '#6e7476', METAL, 'yY'); if (fine) { k.box(.12, .17, 0, .44, z - .02, z + .02, '#6e7476', METAL, 'yY'); k.box(-.24, .25, .625, .65, z - .022, z + .022, '#7f8587', METAL); k.box(.22, .25, .45, .63, z - .018, z + .018, '#7f8587', METAL, 'yY'); k.box(-.18, .19, 0, .015, z - .04, z + .04, '#6e7476', METAL, 'y'); } }
  if (fine) for (let i = 0; i < 12; i++) k.box(-.16, .22, .456, .459, -L + .12 + i * .165, -L + .128 + i * .165, '#6d7375', MATT, 'xXyzZ');
}
function mailbox(k, fine) {
  const w = .265, D = .25, y0 = .14, y1 = 1.0, blue = '#1f4a86', n = fine ? 10 : 4, side = [[D, y0], ...Array.from({ length: n + 1 }, (_, i) => { const a = i / n * PI; return [D * cos(a), y1 + D * sin(a)]; }), [-D, y0]];
  for (let i = 1; i < side.length; i++) k.face([[...side[i - 1], w], [...side[i - 1], -w], [...side[i], -w], [...side[i], w]], blue, PAINT); k.both(() => k.face(side.map(p => [...p, w]), blue, PAINT, [0, .6, 0])); k.face([[-D, y0, w], [D, y0, w], [D, y0, -w], [-D, y0, -w]].reverse(), '#12284a', MATT);
  for (const x of [-D + .03, D - .03]) for (const z of [-w + .03, w - .03]) k.box(x - .025, x + .025, 0, y0, z - .025, z + .025, '#173763', MATT, 'yY'); k.face([[D + .004, .50, w - .06], [D + .004, .50, -w + .06], [D + .004, .74, -w + .06], [D + .004, .74, w - .06]], '#d4d8dc', MATT);
  if (!fine) return; k.box(-D - .008, D + .008, y0, y0 + .035, -w - .008, w + .008, blue, PAINT); const p = a => [D * cos(a) * 1.012, y1 + D * sin(a) * 1.012]; for (const [a, b] of [[.12, .16], [1.12, 1.16]]) k.face([[...p(a), w - .03], [...p(a), -w + .03], [...p(b), -w + .03], [...p(b), w - .03]], '#0d1f3b', MATT); for (const z of [w - .03, -w + .03]) k.face([[...p(.12), z + .006], [...p(.12), z - .006], [...p(.64), z - .006], [...p(.64), z + .006]], '#0d1f3b', MATT); for (const z of [w - .03, -w + .03]) k.face([[...p(.64), z + .006], [...p(.64), z - .006], [...p(1.12), z - .006], [...p(1.12), z + .006]], '#0d1f3b', MATT);
  k.pipe([[D * .99, y1 + .06, .11], [D + .05, y1 + .075, .10], [D + .05, y1 + .075, -.10], [D * .99, y1 + .06, -.11]], .010, 5, '#8d9499', METAL); for (const d of [-1, 1]) k.print([[-.09 * d, .52, d * (w + .003)], [.09 * d, .52, d * (w + .003)], [.09 * d, .88, d * (w + .003)], [-.09 * d, .88, d * (w + .003)]], TILE.MAIL); k.both(() => { k.face([[-.18, .46, w + .003], [.18, .46, w + .003], [.18, .485, w + .003], [-.18, .485, w + .003]], '#b2383a', MATT); }); k.face([[D + .008, .43, w - .06], [D + .008, .43, -w + .06], [D + .008, .455, -w + .06], [D + .008, .455, w - .06]], '#b2383a', MATT); k.face([[-D - .004, .26, -w + .05], [-D - .004, .26, w - .05], [-D - .004, .90, w - .05], [-D - .004, .90, -w + .05]], '#1a4078', PAINT);
}
function entrance(k, fine) {   // you walk in from the front, and the stairs go down towards the back
  const L = 4.6, W = .92, green = '#1f4a35', H = 1.12, stone = '#8d8a84'; k.face([[-L, .03, W], [0, .03, W], [0, .03, -W], [-L, .03, -W]], '#ffffff', STAIRS);
  for (const [a, b, c, d] of [[-L - .16, 0, W, W + .16], [-L - .16, 0, -W - .16, -W], [-L - .16, -L, -W, W]]) k.box(a, b, 0, .16, c, d, stone, MATT, 'y');
  const fence = (a, b, along) => { const n = Math.round(abs(b - a) / (fine ? .125 : .5)), at = (t, y, o = 0) => along ? [t, y, along * (W + .08) + o] : [-L - .08 + o, y, t], bar = (y, h, w) => along ? k.box(a, b, y, y + h, along * (W + .08) - w, along * (W + .08) + w, green, MATT) : k.box(-L - .08 - w, -L - .08 + w, y, y + h, a, b, green, MATT); bar(H - .02, .05, .03); bar(.24, .035, .018); if (fine) bar(H - .20, .025, .015);
    for (let i = 1; i < n; i++) { const t = a + (b - a) * i / n, w = fine ? .009 : .012; along ? k.box(t - w, t + w, .26, H, along * (W + .08) - w, along * (W + .08) + w, green, MATT, 'yY') : k.box(-L - .08 - w, -L - .08 + w, .26, H, t - w, t + w, green, MATT, 'yY'); } };
  fence(-L - .08, 0, 1); fence(-L - .08, 0, -1); fence(-W - .08, W + .08, 0); const stand = (x, z, h, w = .045) => { k.box(x - w, x + w, .16, h, z - w, z + w, green, MATT, 'y'); if (fine) { k.box(x - w * 1.5, x + w * 1.5, .16, .30, z - w * 1.5, z + w * 1.5, green, MATT, 'y'); k.box(x - w * 1.35, x + w * 1.35, h, h + .035, z - w * 1.35, z + w * 1.35, green, MATT); } };
  for (const z of [-W - .08, W + .08]) { for (const x of [-L - .08, -L * 2 / 3, -L / 3]) stand(x, z, H + .06); stand(-.05, z, 2.15, .055); if (fine) k.turned(-.05, z, [[.05, 2.18], [.09, 2.24], [.10, 2.30]], 8, green, MATT, 'b');
    const n = fine ? 12 : 6, R = .205, y = 2.47, ring = t => [R * sin(t), y - R * cos(t)]; k.turned(-.05, z, (fine ? [.35, .7, 1.1, PI / 2] : [.5, PI / 2]).map(ring), n, '#2f8f5a', GLOBE); k.turned(-.05, z, (fine ? [PI / 2, 2.0, 2.45, 2.85] : [PI / 2, 2.6]).map(ring), n, '#eeeadd', GLOBE, 'b'); }
  // The sign: a black board with a white line, the name of the station and its lines.
  const board = (x, y, z, turn, w) => k.put(x, y, z, turn, () => { const h = w / 4; k.box(-.02, .02, -h, h, -w, w, '#101112', MATT); if (!fine) return; for (const d of [-1, 1]) k.print([[d * .023, -h, d * w], [d * .023, -h, -d * w], [d * .023, h, -d * w], [d * .023, h, d * w]], TILE.BOARD); });
  board(-L - .13, .86, 0, 0, .86); for (const d of [-1, 1]) board(-L * .5, .86, d * (W + .13), PI / 2, .98);
}
function newsstand(k, fine) {
  const L = 2.25, D = .92, H = 2.55, steel = '#8f9598', dark = '#2a2d30', core = [0, 1.2, 0]; k.box(-D, D, 0, .12, -L, L, '#4e5356', MATT, 'y'); k.box(-D - .06, D + .55, H, H + .16, -L - .10, L + .10, '#666c6f', METAL); k.box(D + .55, D + .56, H + .02, H + .14, -L, L, '#e8e2cf', SIGN, 'x');
  k.face([[-D, .12, -L], [-D, .12, L], [-D, H, L], [-D, H, -L]], steel, METAL); for (const d of [-1, 1]) k.face([[-D, .12, d * L], [D, .12, d * L], [D, H, d * L], [-D, H, d * L]], steel, METAL, core);
  // Posters on the back and both ends.
  for (const z of [-1.35, .25]) k.print([[-D - .02, .40, z], [-D - .02, .40, z + 1.1], [-D - .02, 2.32, z + 1.1], [-D - .02, 2.32, z]], z > 0 ? TILE.AD : TILE.AD2, LIT); for (const d of [-1, 1]) k.print([[-.55 * d, .40, d * (L + .02)], [.55 * d, .40, d * (L + .02)], [.55 * d, 2.32, d * (L + .02)], [-.55 * d, 2.32, d * (L + .02)]], TILE.AD, LIT);
  // The front: a counter, the opening, and rows of magazines.
  k.face([[D, .12, L], [D, .12, -L], [D, .95, -L], [D, .95, L]], steel, METAL); for (const d of [-1, 1]) k.box(D - .06, D, .95, H, d * L - .28, d * L + .28 > L ? L : d * L + .28, steel, METAL); k.box(D - .5, D + .10, .95, 1.0, -L + .2, L - .2, '#a9aeb0', METAL);
  const deep = -.10; k.face([[deep, 1, L - .28], [deep, 1, -L + .28], [deep, H, -L + .28], [deep, H, L - .28]], '#3a3530', SIGN + CROSS); k.both(() => k.face([[deep, 1, L - .29], [D - .06, 1, L - .29], [D - .06, H, L - .29], [deep, H, L - .29]], '#6b645a', MATT, [0, 1.7, 9])); k.face([[deep, H - .01, L], [D, H - .01, L], [D, H - .01, -L], [deep, H - .01, -L]], '#d8d2c4', SIGN + CROSS, [0, 9, 0]);
  const tones = ['#b8402f', '#e2c04a', '#3b6ea5', '#e9e5da', '#3f8f63', '#d47a3a', '#7d3f73', '#cfd6da', '#222427', '#c95b7b']; let q = 0; const mags = (x, y, h, w, step, slope) => { for (let z = -L + .45; z < L - .5; z += step) k.face([[x, y, z + w], [x, y, z], [x - slope, y + h, z], [x - slope, y + h, z + w]], tones[(q = (q * 7 + 3) % 1009) % 10], MATT, [-9, y, 0]); };
  if (fine) { mags(D + .03, .28, .27, .20, .235, .05); mags(D + .03, .60, .27, .20, .235, .05); mags(.75, 1.005, .16, .15, .185, .12); mags(deep + .03, 1.55, .26, .2, .24, .02); mags(deep + .03, 1.92, .26, .2, .24, .02); } else { for (const y of [.28, .60]) for (let z = -L + .45, i = 0; z < L - .6; z += .62, i++) k.face([[D + .02, y, z + .56], [D + .02, y, z], [D, y + .27, z], [D, y + .27, z + .56]], tones[(i * 3 + (y > .4 ? 5 : 0)) % 10], MATT); return; }
  for (const d of [-1, 1]) for (const x of [-D, D - .05]) k.box(x, x + .05, 0, H, d > 0 ? L - .05 : -L - .01, d > 0 ? L + .01 : -L + .05, '#6f7578', METAL, 'yY'); k.box(-.1, .5, H + .16, H + .44, -1.2, -.5, '#7a8083', METAL, 'y');
}

/** Each kind's detailed and cheap shape, by its number in the data. */
export const KINDS = [
  { name: 'lamp', draw: lamp }, { name: 'signal', draw: mast }, { name: 'post', draw: post }, { name: 'hydrant', draw: hydrant }, { name: 'basket', draw: basket }, { name: 'shelter', draw: shelter }, { name: 'kiosk', draw: kiosk }, { name: 'bench', draw: bench }, { name: 'mailbox', draw: mailbox },
  { name: 'sedan', draw: (k, fine) => car(k, SEDAN, fine) }, { name: 'suv', draw: (k, fine) => car(k, SUV, fine) }, { name: 'van', draw: (k, fine) => car(k, VAN, fine) }, { name: 'truck', draw: truck }, { name: 'taxi', draw: taxi }, { name: 'entrance', draw: entrance }, { name: 'newsstand', draw: newsstand },
];
export function shape(kind, fine) { const k = new Kit(); KINDS[kind].draw(k, fine); return k.done(kind > 8 && kind < 14 ? 38 : 48); }
