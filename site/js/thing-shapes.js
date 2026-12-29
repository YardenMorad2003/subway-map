// The shapes of the things that stand in a street, built from a few numbers each. things.js draws them.
//
// Metres. x points to the front, y up, z to the right of someone looking the way the thing faces. Sizes follow common American ones; no brand's design is copied.
import { list, rgb } from './lists.js';

/** The pictures of thing-prints.js. */
export const TILE = { AD: 0, BOARD: 1, METER: 2, NEWS: 3, DOGS: 4, PRICE: 5, MAP: 6, P: 7, ALARM: 8, PULL: 9, MAIL: 10, TIMES: 11, AD2: 12 };
/** What a face is made of. The shader in things.js looks at this; CROSS added to a light makes it one for the street across. */
export const MADE = { MATT: 0, PAINT: 1, GLASS: 2, LAMP: 3, RED: 4, AMBER: 5, GREEN: 6, HAND: 7, WALK: 8, SCREEN: 9, METAL: 10, STAIRS: 11, GLOBE: 12, CLEAR: 13, SIGN: 14, LENS: 15, TAIL: 16, EXTRA: 17, PRINT: 19, LIT: 20, CHROME: 21, RUBBER: 22, COAT: 23 }, CROSS = 32;
const { MATT, PAINT, GLASS, LAMP, RED, AMBER, GREEN, HAND, WALK, SCREEN, METAL, STAIRS, GLOBE, CLEAR, SIGN, EXTRA, PRINT, LIT } = MADE, { cos, sin, PI, max, min, hypot, abs } = Math;
const STEEL = '#8f9497', YELLOW = '#d9a013';
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = v => { const l = hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l]; }, dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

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
    // Corners that fall together share a place, found by one number (a word only for a shape wider than 100 m).
    const at = new Map(), key = v => { const x = Math.round(v[0] * 2e3), y = Math.round(v[1] * 2e3), z = Math.round(v[2] * 2e3); return max(abs(x), abs(y), abs(z)) < 1e5 ? ((x + 1e5) * 2e5 + y + 1e5) * 2e5 + z + 1e5 : [x, y, z].join(); }, limit = cos(soft * PI / 180), P = [], N = [], C = [], I = [], paints = new Map();
    for (const f of this.list) { f.u = unit(f.n); f.k = f.t.map(key); f.w = f.k.map((k, i) => { const j = f.k.indexOf(k), q = f.t; return j < i ? 0 : Math.acos(max(-1, min(1, dot(unit(sub(q[(j + 1) % 3], q[j])), unit(sub(q[(j + 2) % 3], q[j])))))); }); for (const k of f.k) { let l = at.get(k); if (!l) at.set(k, l = { faces: [], made: [] }); l.faces.push(f); } }
    for (const f of this.list) { const own = Array.isArray(f.colour); f.t.forEach((p, i) => {
      const colour = own ? f.colour[i] : f.colour; let c = paints.get(colour); if (!c) paints.set(colour, c = rgb(colour));
      const n = [0, 0, 0], k = f.k[i], l = at.get(k); for (const o of l.faces) if (dot(o.u, f.u) > limit) { const w = o.w[o.k.indexOf(k)]; for (let d = 0; d < 3; d++) n[d] += o.u[d] * w; }
      const u = unit(n).map(v => Math.round(v * 127)); let v = l.made.find(v => v.x === u[0] && v.y === u[1] && v.z === u[2] && v.colour === colour && v.made === f.made); if (!v) { l.made.push(v = { x: u[0], y: u[1], z: u[2], colour, made: f.made, id: P.length / 3 }); P.push(...p); N.push(...u); C.push(...c, f.made); } I.push(v.id); }); }
    return { position: list(P), normal: list(new Int8Array(N), 3, true), tint: list(new Uint8Array(C), 4), index: list(new Uint16Array(I), 1) };
  }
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
  // From an arm's length: the door one pulls down, a little proud of the body with its hinge, the lock and frame of the door in the back that the carrier opens, a row of rivets along the edges, and the pads the legs are bolted to. By eye after the common street box; no lettering or emblem of the postal service.
  const q = (a, r) => [D * cos(a) * r, y1 + D * sin(a) * r], dark = '#0d1f3b', steel = '#8d9499'; k.face([[...q(.17, 1.03), w - .045], [...q(.17, 1.03), -w + .045], [...q(1.10, 1.03), -w + .045], [...q(1.10, 1.03), w - .045]], '#23508f', PAINT); k.pipe([[...q(.165, 1.035), w - .05], [...q(.165, 1.035), -w + .05]], .009, 5, steel, METAL);
  k.box(-D - .012, -D - .004, .86, .905, -w + .05, w - .05, dark, MATT, 'X'); k.box(-D - .012, -D - .004, .255, .30, -w + .05, w - .05, dark, MATT, 'X'); k.box(-D - .016, -D - .004, .55, .61, -.03, .03, steel, METAL, 'X'); k.box(-D - .02, -D - .016, .57, .59, -.006, .006, '#15171a', MATT, 'X');
  k.both(() => { for (let i = 0; i < 6; i++) for (const x of [-D + .022, D - .022]) k.box(x - .007, x + .007, y0 + .09 + i * .15, y0 + .104 + i * .15, w, w + .004, '#2a5a9c', PAINT, 'z'); }); for (const x of [-D + .03, D - .03]) for (const z of [-w + .03, w - .03]) k.box(x - .05, x + .05, 0, .012, z - .05, z + .05, '#5e6468', METAL, 'y');
  k.face([[D + .006, .515, w - .075], [D + .006, .515, -w + .075], [D + .006, .56, -w + .075], [D + .006, .56, w - .075]], '#1f4a86', MATT); for (let i = 0; i < 4; i++) k.face([[D + .006, .585 + i * .035, w - .085], [D + .006, .585 + i * .035, -w + .085 + (i % 2) * .08], [D + .006, .60 + i * .035, -w + .085 + (i % 2) * .08], [D + .006, .60 + i * .035, w - .085]], '#6f7780', MATT);
}
function entrance(k, fine) {   // you walk in from the front, and the stairs go down towards the back
  const L = 4.6, W = .92, green = '#1f4a35', H = 1.12, stone = '#8d8a84'; k.face([[-L, .03, W], [0, .03, W], [0, .03, -W], [-L, .03, -W]], '#ffffff', STAIRS);
  for (const [a, b, c, d] of [[-L - .16, 0, W, W + .16], [-L - .16, 0, -W - .16, -W], [-L - .16, -L, -W, W]]) k.box(a, b, 0, .16, c, d, stone, MATT, 'y');
  const fence = (a, b, along) => { const n = Math.round(abs(b - a) / (fine ? .125 : .5)), at = (t, y, o = 0) => along ? [t, y, along * (W + .08) + o] : [-L - .08 + o, y, t], bar = (y, h, w) => along ? k.box(a, b, y, y + h, along * (W + .08) - w, along * (W + .08) + w, green, MATT) : k.box(-L - .08 - w, -L - .08 + w, y, y + h, a, b, green, MATT); bar(H - .02, .05, .03); bar(.24, .035, .018); if (fine) bar(H - .20, .025, .015);
    for (let i = 1; i < n; i++) { const t = a + (b - a) * i / n, w = fine ? .009 : .012; along ? k.box(t - w, t + w, .26, H, along * (W + .08) - w, along * (W + .08) + w, green, MATT, 'yY') : k.box(-L - .08 - w, -L - .08 + w, .26, H, t - w, t + w, green, MATT, 'yY'); } };
  fence(-L - .08, 0, 1); fence(-L - .08, 0, -1); fence(-W - .08, W + .08, 0); const stand = (x, z, h, w = .045) => { k.box(x - w, x + w, .16, h, z - w, z + w, green, MATT, 'y'); if (fine) { k.box(x - w * 1.5, x + w * 1.5, .16, .30, z - w * 1.5, z + w * 1.5, green, MATT, 'y'); k.box(x - w * 1.35, x + w * 1.35, h, h + .035, z - w * 1.35, z + w * 1.35, green, MATT); } };
  for (const z of [-W - .08, W + .08]) { for (const x of [-L - .08, -L * 2 / 3, -L / 3]) stand(x, z, H + .06); stand(-.05, z, 2.15, .055); if (fine) k.turned(-.05, z, [[.05, 2.18], [.09, 2.24], [.10, 2.30]], 8, green, MATT, 'b');
    const n = fine ? 16 : 6, R = .205, y = 2.47, ring = t => [R * sin(t), y - R * cos(t)]; k.turned(-.05, z, (fine ? [.35, .6, .85, 1.1, 1.34, PI / 2] : [.5, PI / 2]).map(ring), n, '#eeeadd', GLOBE); k.turned(-.05, z, (fine ? [PI / 2, 1.8, 2.05, 2.3, 2.55, 2.8, 3.0] : [PI / 2, 2.6]).map(ring), n, '#2f8f5a', GLOBE, 'b'); }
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

/** Each kind's detailed and cheap shape, by its number in the data. Cars have theirs in car-shapes.js. */
export const KINDS = [
  { name: 'lamp', draw: lamp }, { name: 'signal', draw: mast }, { name: 'post', draw: post }, { name: 'hydrant', draw: hydrant }, { name: 'basket', draw: basket }, { name: 'shelter', draw: shelter }, { name: 'kiosk', draw: kiosk }, { name: 'bench', draw: bench }, { name: 'mailbox', draw: mailbox },
  { name: 'sedan' }, { name: 'suv' }, { name: 'van' }, { name: 'truck' }, { name: 'taxi' }, { name: 'entrance', draw: entrance }, { name: 'newsstand', draw: newsstand },
];
export function shape(kind, fine) { const k = new Kit(); KINDS[kind].draw(k, fine); return k.done(48); }
