// The shapes of what moves in the streets: a city bus, people, and people on bikes. life.js draws them; cars come from thing-shapes.js.
// Metres. x points ahead, y up, z to the right. A person stands 1.75 m tall with the arms down, and the shader in life.js bends the limbs, each corner by the part of the body it belongs to.
import * as THREE from 'three';
import { Kit, MADE, wheel } from './thing-shapes.js';

const { sin, cos, PI, max, min, hypot } = Math;
/** What a corner of a body follows. On a bike the legs are drawn from the hip to the pedal, so their corners say how far along the bone they are instead of a height. */
export const PART = { TRUNK: 0, LEG: 1, ARM: 2, HEAD: 3, SKIRT: 4, THIGH: 5, SHIN: 6, WHEEL: 7, CRANK: 8, FOOT: 9 };
/** What it is coloured with. */
export const CLOTH = { TOP: 0, LOW: 1, SKIN: 2, HAIR: 3, SHOE: 4, BAG: 5, DARK: 6, SLEEVE: 7, CALF: 8, LIGHT: 9, TAIL: 10 };
/** What only some people have: bits of a number each person carries. The first eight can also be asked for by a corner, which vanishes on everyone else. */
export const HAS = { LONG: 0, HAT: 1, PACK: 2, BAG: 3, COAT: 4, SKIRT: 5, PHONE: 6, SHORT: 7 };
const { TRUNK, LEG, ARM, HEAD, SKIRT, THIGH, SHIN, WHEEL, CRANK, FOOT } = PART, { TOP, LOW, SKIN, HAIR, SHOE, BAG, DARK, SLEEVE, CALF, LIGHT, TAIL } = CLOTH;

/** Collects round and flat parts into one geometry: `limb` is the part, the colour, what one must have (0 nothing, else 1 + a HAS), and the side (0 left, 255 right). */
class Body {
  constructor() { this.P = []; this.N = []; this.L = []; this.I = []; }
  /** A skin over rings of [height, x, z, half depth, half width]; `fat` squares the outline off, `colour` may depend on the height. */
  tube(rings, n, part, colour, { has = 0, side = .5, fat = 0, lids = '', keep } = {}) {
    const from = this.P.length / 3, pts = rings.map(([y, x, z, a, b]) => Array.from({ length: n }, (_, i) => { const t = (i + .5) / n * 2 * PI, k = 1 + fat * .28 * sin(2 * t) ** 2; return [x + cos(t) * a * k, y, z + sin(t) * b * k]; })), g = new THREE.BufferGeometry(), P = pts.flat(2), I = [];
    for (let r = 1; r < rings.length; r++) for (let i = 0; i < n; i++) { const j = (i + 1) % n, q = [(r - 1) * n + i, (r - 1) * n + j, r * n + j, r * n + i]; if (keep && !keep(pts[r][i], pts[r - 1][j])) continue; I.push(q[0], q[2], q[1], q[0], q[3], q[2]); }
    for (const [l, r] of [['a', 0], ['b', rings.length - 1]]) if (lids.includes(l)) for (let i = 1; i < n - 1; i++) I.push(...(l === 'a' ? [r * n, r * n + i, r * n + i + 1] : [r * n, r * n + i + 1, r * n + i]));
    if (rings[0][0] > rings.at(-1)[0]) for (let i = 0; i < I.length; i += 3) [I[i], I[i + 1]] = [I[i + 1], I[i]];
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); this.add(P, g.attributes.normal.array, I, part, colour, has, side); return from;
  }
  /** Flat faces with hard edges, in the form a Kit makes them. */
  hard(part, colour, draw, { has = 0, side = .5 } = {}) { const k = new Kit(); draw(k); const g = k.done(30); this.add([...g.position.array], [...g.normal.array].map(v => v / 127), [...g.index.array], part, colour, has, side); }
  add(P, N, I, part, colour, has, side) { const from = this.P.length / 3; for (let i = 0; i < P.length; i += 3) { this.P.push(P[i], P[i + 1], P[i + 2]); this.N.push(N[i], N[i + 1], N[i + 2]); this.L.push(part, typeof colour === 'function' ? colour(P[i + 1], P[i], P[i + 2]) : colour, has, Math.round(side * 255)); } for (const i of I) this.I.push(from + i); }
  done() { return { position: new THREE.Float32BufferAttribute(this.P, 3), normal: new THREE.BufferAttribute(new Int8Array(this.N.map(v => Math.round(max(-1, min(1, v)) * 127))), 3, true), limb: new THREE.BufferAttribute(new Uint8Array(this.L), 4), index: new THREE.BufferAttribute(new Uint16Array(this.I), 1) }; }
}
const only = k => k + 1;

/** Trunk, head and arms, alike on foot and on a bike. */
function upper(b, fine, arms = true) {
  const n = fine ? 12 : 5;
  b.tube(fine ? [[.865, 0, 0, .128, .182], [.95, -.004, 0, .126, .176], [1.04, 0, 0, .114, .157], [1.14, .004, 0, .108, .146], [1.26, .008, 0, .120, .160], [1.35, .004, 0, .118, .170], [1.42, -.004, 0, .102, .168], [1.468, -.012, 0, .080, .122], [1.505, -.012, 0, .060, .072]] : [[.88, 0, 0, .125, .175], [1.12, 0, 0, .115, .155], [1.38, 0, 0, .120, .190], [1.50, -.01, 0, .065, .085]], n, TRUNK, TOP, { fat: .35, lids: fine ? 'b' : 'ab' });
  if (fine) b.tube([[1.47, -.012, 0, .054, .054], [1.56, .004, 0, .050, .049]], 8, HEAD, SKIN);
  const c = 1.645, ball = (grow, x, rows, from, to) => Array.from({ length: rows + 1 }, (_, i) => { const t = from + (to - from) * i / rows, y = -cos(t), r = max(.02, sin(t)), jaw = y < 0 ? 1 + y * .16 : 1; return [c + y * (.122 + grow), x + (y < 0 ? .012 * -y : 0), 0, r * (.098 + grow) * jaw, r * (.077 + grow) * jaw]; });
  b.tube(ball(0, 0, fine ? 8 : 3, .25, PI - .1), fine ? 12 : 5, HEAD, fine ? SKIN : (y, x) => y > 1.70 || x < -.03 ? HAIR : SKIN, { lids: fine ? 'b' : 'ab' });
  if (fine) { b.hard(HEAD, SKIN, k => { const p = [[.092, 1.665, 0], [.094, 1.620, .016], [.094, 1.620, -.016], [.120, 1.622, 0]]; k.face([p[0], p[1], p[3]], '#fff', 0, [0, 1.63, 0]); k.face([p[0], p[2], p[3]], '#fff', 0, [0, 1.63, 0]); k.face([p[1], p[2], p[3]], '#fff', 0, [0, 1.7, 0]); }); for (const s of [-1, 1]) b.tube([[1.612, -.004, s * .077, .010, .006], [1.640, -.006, s * .083, .020, .009], [1.665, -.010, s * .081, .016, .008]], 5, HEAD, SKIN, { lids: 'ab' });
    // Hair: a cap that leaves the face free, and for some a length of it down the back.
    b.tube(ball(.014, -.012, 7, PI * .30, PI), 14, HEAD, HAIR, { lids: 'b', keep: p => p[1] > 1.715 || p[0] < .012 + (p[1] - 1.66) * .25 });
    b.tube([[1.745, -.030, 0, .088, .088], [1.64, -.045, 0, .085, .100], [1.54, -.060, 0, .070, .098], [1.44, -.082, 0, .050, .090], [1.38, -.090, 0, .030, .070]], 10, HEAD, HAIR, { has: only(HAS.LONG), lids: 'b', keep: p => p[0] < .005 });
    b.tube([[1.685, -.004, 0, .118, .098], [1.73, -.006, 0, .116, .097], [1.785, -.012, 0, .086, .072], [1.805, -.014, 0, .03, .025]], 12, HEAD, BAG, { has: only(HAS.HAT), lids: 'b' }); b.hard(HEAD, BAG, k => { const r = q => [q === 0 ? .085 : q === 4 ? .085 : .19 - .05 * Math.abs(q - 2) ** 1.5 * .5, 1.700, (q - 2) * .040]; for (let q = 0; q < 4; q++) k.sheet([[.07, 1.712, (q - 2) * .040], r(q), r(q + 1), [.07, 1.712, (q - 1) * .040]], '#fff', 0); }, { has: only(HAS.HAT) });
  }
  if (arms) for (const s of [-1, 1]) {
    const side = (s + 1) / 2, z = s * .205; b.tube(fine ? [[1.452, -.008, s * .140, .040, .030], [1.428, -.008, s * .168, .050, .038], [1.38, -.008, s * .184, .052, .041], [1.30, -.007, s * .191, .048, .040], [1.20, -.006, s * .196, .043, .038], [1.11, -.004, s * .200, .040, .037], [.99, 0, s * .204, .036, .034], [.865, .004, s * .204, .030, .029]] : [[1.44, 0, s * .17, .055, .05], [1.11, 0, z + s * .01, .045, .042], [.80, .01, z + s * .01, .032, .028]], fine ? 8 : 4, ARM, y => y < (fine ? 1.17 : .9) ? fine ? SLEEVE : SKIN : TOP, { side, lids: 'ab' });
    if (fine) b.tube([[.875, .006, z + s * .010, .024, .021], [.83, .012, z + s * .010, .038, .017], [.77, .018, z + s * .008, .034, .015], [.715, .022, z + s * .002, .018, .010]], 7, ARM, SKIN, { side, lids: 'ab' });
  }
}

export function person(fine) {
  const b = new Body(); upper(b, fine); const n = fine ? 9 : 4;
  for (const s of [-1, 1]) {
    const side = (s + 1) / 2, z = s * .088; b.tube(fine ? [[.93, 0, z * .95, .104, .076], [.84, 0, z, .096, .080], [.70, .004, z, .082, .074], [.56, .008, z, .068, .062], [.49, .010, z, .064, .058], [.40, -.004, z, .064, .056], [.28, -.008, z, .058, .052], [.16, -.004, z, .052, .048], [.075, -.002, z, .054, .050]] : [[.92, 0, z, .105, .085], [.50, .005, z, .066, .060], [.06, 0, z, .055, .050]], n, LEG, y => y < .5 ? CALF : LOW, { side, lids: 'a' });
    if (fine) { b.tube([[0, .030, z, .118, .042], [.028, .030, z, .130, .046], [.050, .020, z, .118, .043], [.085, -.020, z, .068, .040], [.115, -.022, z, .050, .038]], 10, LEG, (y, x) => y < .02 ? DARK : SHOE, { side, lids: 'ab' }); } else b.tube([[0, .04, z, .13, .05], [.08, -.01, z, .07, .045]], 4, LEG, SHOE, { side, lids: 'ab' });
  }
  // The lower part of a coat, a skirt, and bags.
  const m = fine ? 14 : 6; b.tube(fine ? [[1.08, 0, 0, .118, .160], [.94, 0, 0, .138, .186], [.78, 0, 0, .150, .196], [.60, 0, 0, .160, .206]] : [[1.05, 0, 0, .125, .17], [.60, 0, 0, .165, .21]], m, SKIRT, TOP, { has: only(HAS.COAT), fat: .2 });
  b.tube(fine ? [[1.03, 0, 0, .118, .160], [.92, 0, 0, .136, .184], [.74, 0, 0, .152, .200], [.54, 0, 0, .178, .222]] : [[1.02, 0, 0, .125, .17], [.54, 0, 0, .178, .225]], m, SKIRT, LOW, { has: only(HAS.SKIRT), fat: .1 });
  if (fine) {
    b.tube([[1.02, -.185, 0, .062, .135], [1.06, -.195, 0, .085, .150], [1.24, -.195, 0, .088, .150], [1.38, -.180, 0, .070, .135], [1.44, -.165, 0, .035, .09]], 10, TRUNK, BAG, { has: only(HAS.PACK), fat: .8, lids: 'ab' });
    for (const s of [-1, 1]) b.hard(TRUNK, BAG, k => { const p = [[-.10, 1.45], [-.01, 1.487], [.085, 1.42], [.128, 1.28], [.105, 1.14]]; for (let i = 1; i < p.length; i++) k.sheet([[...p[i - 1], s * .080], [...p[i], s * .092], [...p[i], s * .128], [...p[i - 1], s * .116]], '#fff', 0); }, { has: only(HAS.PACK) });
    b.hard(TRUNK, BAG, k => { k.box(-.15, .13, .72, .96, .235, .325, '#fff', 0); k.sheet([[-.10, .96, .28], [-.02, 1.475, .135], [.02, 1.475, .135], [.09, .96, .28], [.07, .96, .28], [0, 1.45, .14], [-.08, .96, .28]], '#fff', 0); }, { has: only(HAS.BAG) });
    b.hard(ARM, DARK, k => k.box(.035, .044, .70, .84, .175, .245, '#fff', 0), { has: only(HAS.PHONE), side: 1 });
  } else { b.tube([[1.03, -.19, 0, .08, .14], [1.42, -.18, 0, .07, .13]], 4, TRUNK, BAG, { has: only(HAS.PACK), lids: 'ab' }); b.tube([[.72, 0, .28, .13, .05], [.96, 0, .28, .12, .04]], 4, TRUNK, BAG, { has: only(HAS.BAG), lids: 'ab' }); }
  return b.done();
}

/** Where things are on a bike: hubs, the middle of the pedals and the hip of the one who rides. */
export const RIDE = { back: [-.50, .335], front: [.54, .335], crank: [-.06, .29], hip: [-.24, .97], arm: .165, r: .335 };
export function cyclist(fine) {
  const b = new Body(), lean = .42, { back, front, crank, hip } = RIDE, bent = ([x, y, z]) => { const dy = y - .93; return [hip[0] + x * cos(lean) + dy * sin(lean), hip[1] + dy * cos(lean) - x * sin(lean), z]; };
  // The body leans over the bars; the head stays upright.
  const start = b.P.length; upper(b, fine, false); const neck = bent([0, 1.5, 0]); for (let i = start; i < b.P.length; i += 3) { const p = b.P.slice(i, i + 3), k = b.L[i / 3 * 4] === HEAD; const q = k ? [neck[0] + p[0] + .035, neck[1] + p[1] - 1.5, p[2]] : bent(p); for (let d = 0; d < 3; d++) b.P[i + d] = q[d]; if (!k) { const [x, y] = b.N.slice(i, i + 2); b.N[i] = x * cos(lean) + y * sin(lean); b.N[i + 1] = y * cos(lean) - x * sin(lean); } b.L[i / 3 * 4] = TRUNK; }
  const pipe = (pts, r, colour, part = TRUNK, sides = fine ? 6 : 3, o = {}) => b.hard(part, colour, k => k.pipe(pts, r, sides, '#fff', 0, 'ab'), o), sh = bent([0, 1.42, 0]);
  for (const s of [-1, 1]) {
    const side = (s + 1) / 2, elbow = [sh[0] + .20, sh[1] - .20, s * .27], hand = [.40, 1.045, s * .25]; pipe([[sh[0], sh[1], s * .17], [(sh[0] + elbow[0]) / 2, (sh[1] + elbow[1]) / 2, s * .225]], [.056, .048], TOP); pipe([[(sh[0] + elbow[0]) / 2, (sh[1] + elbow[1]) / 2, s * .225], elbow, hand], [.048, .042, .030], SLEEVE); if (fine) pipe([[.36, 1.05, s * .25], [.43, 1.04, s * .25]], .034, SKIN);
    // Bones: x is ahead of the bone, y runs from 0 at its top to 1 at its foot, z across.
    const n = fine ? 8 : 4, z = s * .095; b.tube([[0, 0, z, .088, .076], [.5, 0, z, .074, .066], [1, 0, z, .058, .054]], n, THIGH, LOW, { side, lids: 'ab' }); b.tube([[0, 0, z, .058, .054], [.35, -.006, z, .058, .050], [1, 0, z, .040, .036]], n, SHIN, CALF, { side, lids: 'ab' });
    b.hard(FOOT, SHOE, k => k.loft([[[-.09, -.03, z + .032], [.15, -.03, z + .034], [.15, -.03, z - .034], [-.09, -.03, z - .032]], [[-.09, 0, z + .032], [.15, -.008, z + .030], [.15, -.008, z - .030], [-.09, 0, z - .032]], [[-.08, .045, z + .028], [.02, .035, z + .028], [.02, .035, z - .028], [-.08, .045, z - .028]]], '#fff', 0, 'ab'), { side }); pipe([[0, 0, s * .055], [0, -1, s * .055]], .014, DARK, CRANK, 3, { side });
  }
  const N = fine ? 20 : 8, tyre = fine ? .018 : .022; for (const [x, y] of [back, front]) {
    b.hard(WHEEL, DARK, k => { const ring = (r, z) => Array.from({ length: N }, (_, i) => [x + r * cos(i / N * 2 * PI), y + r * sin(i / N * 2 * PI), z]), rs = [ring(RIDE.r, 0), ring(RIDE.r - tyre, tyre), ring(RIDE.r - tyre * 2.4, 0), ring(RIDE.r - tyre, -tyre)]; for (let j = 0; j < 4; j++) for (let i = 0; i < N; i++) { const a = rs[j], c = rs[(j + 1) % 4], q = (i + 1) % N; k.face([a[i], a[q], c[q], c[i]], '#fff', 0); } }, { side: x > 0 ? 1 : 0 });
    if (fine) b.hard(WHEEL, LIGHT, k => { for (let i = 0; i < 12; i++) { const a = i / 12 * 2 * PI, u = cos(a), v = sin(a), w = .0022, z = i % 2 ? .02 : -.02; k.sheet([[x + v * w, y - u * w, z], [x + u * .30 + v * w, y + v * .30 - u * w, 0], [x + u * .30 - v * w, y + v * .30 + u * w, 0], [x - v * w, y + u * w, z]], '#fff', 0); } }, { side: x > 0 ? 1 : 0 });
  }
  const seat = [-.24, .90, 0], head = [.36, .88, 0], low = [.40, .74, 0], c = [...crank, 0]; pipe([seat, c], .016, BAG); pipe([[-.215, .80, 0], head], .016, BAG); pipe([low, c], .019, BAG); pipe([[...back, .03], c], .011, BAG); pipe([[...back, .03], [-.215, .80, 0]], .010, BAG); if (fine) { pipe([[...back, -.03], c], .011, BAG); pipe([[...back, -.03], [-.215, .80, 0]], .010, BAG); }
  pipe([head, low, [front[0] - .07, .52, .0], [...front, .045]], .015, BAG); if (fine) pipe([low, [front[0] - .07, .52, 0], [...front, -.045]], .013, BAG); pipe([[.35, 1.0, 0], head], .014, DARK); pipe([[.36, 1.04, -.30], [.39, 1.02, -.10], [.39, 1.02, .10], [.36, 1.04, .30]], .013, DARK);
  b.hard(TRUNK, DARK, k => k.loft([[[-.38, .915, .075], [-.38, .915, -.075], [-.10, .915, -.02], [-.10, .915, .02]], [[-.38, .95, .075], [-.38, .95, -.075], [-.10, .935, -.02], [-.10, .935, .02]]].map(r => r.reverse()), '#fff', 0, 'ab')); if (fine) { b.hard(TRUNK, LIGHT, k => k.box(.40, .44, .93, .97, -.02, .02, '#fff', 0)); b.hard(TRUNK, TAIL, k => k.box(-.30, -.27, .80, .84, -.02, .02, '#fff', 0)); }
  // Those who deliver food carry a box over the back wheel.
  b.hard(TRUNK, DARK, k => k.box(-.86, -.42, .86, 1.24, -.21, .21, '#fff', 0), { has: only(HAS.PACK) }); if (fine) b.hard(TRUNK, LIGHT, k => { k.box(-.862, -.418, 1.16, 1.175, -.212, .212, '#fff', 0, 'yY'); }, { has: only(HAS.PACK) });
  return b.done();
}

export const LED = 18;   // one more material for things.js: the lit sign of a bus
/** A 12 m city bus with doors on its right-hand side. */
function bus(k, fine) {
  const L = 6.08, W = 1.28, blue = '#1c4c9c', pale = '#d5d9dc', gold = '#d8a11c', dark = '#121416', { MATT, PAINT, GLASS, METAL, LENS, TAIL, CLEAR, EXTRA } = MADE, core = [0, 1.5, 0], gap = .012, axles = [3.55, -2.75], R = .50, arch = .60;
  // The section across: straight up to the windows, leaning in a little above them, with a rounded edge to the roof.
  const side = [[.34, W - .03], [.62, W], [1.12, W], [1.20, W], [2.36, W - .035], [2.62, W - .05], [2.86, W - .14], [2.96, W - .34]], z = y => { for (let i = 1; i < side.length; i++) if (y <= side[i][0]) { const [a, u] = side[i - 1], [b, v] = side[i]; return u + (v - u) * (y - a) / (b - a); } return side.at(-1)[1]; };
  const wall = (s, x0, x1, y0, y1, colour, made, out = 0) => k.face([[x0, y0, s * (z(y0) + out)], [x1, y0, s * (z(y0) + out)], [x1, y1, s * (z(y1) + out)], [x0, y1, s * (z(y1) + out)]], colour, made, core);
  const doors = [[4.42, 5.52], [-1.20, .02]];   // front and back door, on the right
  for (const s of [-1, 1]) {
    const own = s > 0 ? doors : [], low = -L + .04, high = L - .10, bands = [[.62, 1.12, blue], [1.12, 1.20, gold]];
    // Skirt and lower panels, cut out round the wheels and the doors.
    const cuts = [low, ...axles.flatMap(a => [a - arch, a + arch]), ...own.flat(), high].sort((a, b) => a - b); for (let i = 1; i < cuts.length; i++) {
      const [a, b] = [cuts[i - 1], cuts[i]], m = (a + b) / 2, ax = axles.find(v => Math.abs(m - v) < arch), door = own.some(d => m > d[0] && m < d[1]); if (door) continue;
      if (ax === undefined) { wall(s, a, b, .34, .62, pale, PAINT); for (const [y0, y1, c] of bands) wall(s, a, b, y0, y1, c, MATT); }
      else { const n = fine ? 10 : 4; for (let q = 0; q < n; q++) { const p = q / n * PI, t = (q + 1) / n * PI, xa = ax - arch * cos(p), xb = ax - arch * cos(t), ya = R + arch * sin(p), yb = R + arch * sin(t); k.face([[xa, min(ya, 1.12), s * W], [xb, min(yb, 1.12), s * W], [xb, 1.12, s * W], [xa, 1.12, s * W]], blue, MATT, core); if (fine) k.face([[xa, ya, s * W], [xb, yb, s * W], [xb, yb, s * .8], [xa, ya, s * .8]], '#0a0a0b', MATT, [ax, R, s * 1]); } k.face([[ax - arch, .2, s * .8], [ax + arch, .2, s * .8], [ax + arch, 1.12, s * .8], [ax - arch, 1.12, s * .8]], '#070708', MATT, core); wall(s, a, b, 1.12, 1.20, gold, MATT); }
    }
    // The band of windows.
    const spans = own.length ? [[low, doors[1][0]], [doors[1][1], doors[0][0]], [doors[0][1], high]] : [[low, high]]; for (const [a, b] of spans) {
      const start = max(a, low + .75); if (a < start) wall(s, a, min(start, b), 1.20, 2.36, blue, MATT); if (b <= start) continue; const n = fine ? max(1, Math.round((b - start) / 1.36)) : 1, w = (b - start) / n; for (let q = 0; q < n; q++) { const x0 = start + q * w, x1 = x0 + w; if (fine) { wall(s, x0, x0 + .05, 1.20, 2.36, dark, MATT); wall(s, x1 - .05, x1, 1.20, 2.36, dark, MATT); wall(s, x0 + .05, x1 - .05, 1.20, 1.25, dark, MATT); wall(s, x0 + .05, x1 - .05, 2.30, 2.36, dark, MATT); wall(s, x0 + .05, x1 - .05, 1.25, 1.92, '#1b2327', GLASS); wall(s, x0 + .05, x1 - .05, 1.92, 1.95, dark, MATT); wall(s, x0 + .05, x1 - .05, 1.95, 2.30, '#1b2327', GLASS); } else wall(s, x0, x1, 1.20, 2.36, '#171d20', GLASS); }
    }
    wall(s, low, high, 2.36, 2.62, blue, MATT); wall(s, low, high, 2.62, 2.86, blue, MATT); wall(s, low, high, 2.86, 2.96, pale, MATT);
    for (const [a, b] of own) { wall(s, a, b, .34, .40, '#5c6164', METAL); const half = (a + b) / 2; for (const [x0, x1] of [[a, half], [half, b]]) { if (fine) { wall(s, x0, x1, .40, 2.36, '#0c0d0e', MATT, -.012); wall(s, x0 + .06, x1 - .06, .52, 2.26, '#1d272b', GLASS, .002); } else wall(s, x0, x1, .40, 2.36, '#14191b', GLASS); } }
    if (own.length) wall(s, 2.0, 4.0, 2.40, 2.58, '#000000', LED, .006);
    for (const a of axles) { k.put(0, 0, 0, 0, () => { const from = k.list.length; wheel(k, a, W - .035, R, .30, fine, .60); if (s < 0) for (const f of k.list.slice(from)) { f.t = [f.t[0], f.t[2], f.t[1]].map(([x, y, d]) => [x, y, -d]); f.n = [f.n[0], f.n[1], -f.n[2]]; } }); }
    // Mirrors on arms.
    if (fine) { k.pipe([[L - .05, 2.42, s * (W - .15)], [L + .22, 2.40, s * (W + .02)], [L + .24, 2.22, s * (W + .08)]], .018, 5, dark, MATT); k.box(L + .20, L + .29, 1.82, 2.24, s > 0 ? W - .01 : -W - .19, s > 0 ? W + .19 : -W + .01, dark, MATT); }
  }
  // Roof, with the cooling box and a hatch.
  k.face([[-L + .04, 2.96, .94], [L - .1, 2.96, .94], [L - .1, 3.0, 0], [-L + .04, 3.0, 0]], pale, MATT, core); k.face([[-L + .04, 2.96, -.94], [L - .1, 2.96, -.94], [L - .1, 3.0, 0], [-L + .04, 3.0, 0]], pale, MATT, core); k.box(-5.1, -2.5, 2.96, 3.24, -.82, .82, '#c9cdd0', MATT, 'y'); if (fine) { for (let x = -4.9; x < -2.7; x += .28) k.box(x, x + .16, 3.24, 3.25, -.6, .6, '#3b3f42', MATT, 'y'); k.box(.6, 1.4, 2.97, 3.06, -.4, .4, '#b9bdc0', MATT, 'y'); }
  // The front: a tall windscreen in two halves, the sign over it, lights and a bumper. It bulges a little towards the middle.
  const cols = fine ? [-1, -.82, -.45, -.02, .02, .45, .82, 1] : [-1, -.5, .5, 1], bend = f => L + .04 - .14 * f * f, lean = y => y > 1.3 ? (y - 1.3) * -.055 : 0, face = (d, y0, y1, colour, made, f0 = -1, f1 = 1, out = 0) => { const cut = side.find(([h]) => h > y0 + .01 && h < y1 - .01); if (cut) { face(d, y0, cut[0], colour, made, f0, f1, out); face(d, cut[0], y1, colour, made, f0, f1, out); return; } for (let i = 1; i < cols.length; i++) { const a = max(f0, cols[i - 1]), b = min(f1, cols[i]); if (b - a < .005) continue; const p = (f, y) => d > 0 ? [bend(f) + lean(y) + out, y, f * z(y)] : [-L - .02 + .06 * f * f - out, y, f * z(y)]; k.face([p(a, y0), p(b, y0), p(b, y1), p(a, y1)], colour, made, core); } };
  face(1, .30, .58, '#1d1f21', MATT); face(1, .58, .98, blue, MATT); face(1, .98, 1.06, gold, MATT); face(1, 1.06, 1.20, blue, MATT); face(1, 1.20, 2.34, '#12181b', GLASS); face(1, 2.34, 2.40, dark, MATT); face(1, 2.40, 2.72, '#0b0c0c', MATT); face(1, 2.72, 2.96, blue, MATT); face(1, 2.44, 2.70, '#000000', LED, -.72, .72, .006);
  for (const s of [-1, 1]) face(1, .66, .88, '#c4ced3', LENS, s > 0 ? .60 : -.93, s > 0 ? .93 : -.60, .008); if (fine) { face(1, 1.20, 2.34, dark, MATT, -.012, .012, .004); face(1, .66, .84, '#101112', MATT, -.42, .42, .005); k.face([[bend(0) + .012, .40, -.155], [bend(0) + .012, .40, .155], [bend(0) + .012, .54, .155], [bend(0) + .012, .54, -.155]], '#d2ccae', MATT, core); for (const s of [-1, 1]) k.pipe([[bend(s * .5) + .015, 1.18, s * .62], [bend(s * .2) + lean(1.9) + .02, 1.9, s * .22]], .010, 4, '#08090a', MATT); }
  // The back: a dark grille over the engine, lights in the corners.
  face(-1, .30, .56, '#1d1f21', MATT); face(-1, .56, 1.62, blue, MATT); face(-1, 1.62, 1.70, gold, MATT); face(-1, 1.70, 2.96, blue, MATT); face(-1, .72, 1.46, '#1a1c1e', MATT, -.62, .62, .006); if (fine) for (let y = .78; y < 1.42; y += .11) face(-1, y, y + .03, '#3c4043', METAL, -.60, .60, .014); for (const s of [-1, 1]) for (const y of [.70, 1.02, 2.62]) face(-1, y, y + (y > 2 ? .10 : .24), '#8e1214', TAIL, s > 0 ? .74 : -.93, s > 0 ? .93 : -.74, .010); face(-1, 2.10, 2.32, '#000000', LED, -.30, .30, .008);
  k.face([[-L, .33, -W + .05], [L - .1, .33, -W + .05], [L - .1, .33, W - .05], [-L, .33, W - .05]], '#060606', MATT, core);
}
export const BUS = { axles: [3.55, -2.75], r: .50, half: [6.12, 1.30], draw: bus };
export function busShape(fine) { const k = new Kit(); bus(k, fine); return k.done(34); }
