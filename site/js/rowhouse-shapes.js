// The shapes of a row house's front: stoops, door surrounds, stone round the windows, bays, cornices, fences, pots and ivy. rowhouses.js says where they go, fronts.js draws them.
//
// Metres. x points out of the wall, y up, z along the wall. Forms are those of New York's row houses of about 1830 to 1910 in general; no real house is copied.
// Bits of a thing's own number choose between forms (see WHEN in front-kit.js), so that neighbours differ. `fine` is the shape for close by.
import { A, B, C, MADE, NOT_A, NOT_B, NOT_C, arch, ball, bar, dice, leaf, leaves, moulding, panel, shade, slab, strip } from './front-kit.js';

const { MATT, TONE, IRON, LAMP, BARS, DOOR, LEAVES, BUSH, SPRAY, BLOOM, PAVE, IVY, SASH, BRASS, LANTERN, SLATS } = MADE, { cos, sin, PI, max, min, abs } = Math, WHITE = '#ffffff', INK = '#141517';
const UP = 2.2, STEPS = 11, LAND = .95, DEEP = 3.7, RISE = UP / STEPS;   // the parlour floor of facade.js, and the steps up to it

// --- stoops --------------------------------------------------------------------------------------------------------------
const nose = x => x < LAND ? UP : UP * (DEEP - x) / (DEEP - LAND) + RISE * .5;   // the line along the edges of the steps
function flight(k, fine, W) {
  const n = fine ? STEPS : 4, y = i => UP * i / n, x = i => DEEP - (DEEP - LAND) * i / (n - 1), lip = fine ? .032 : 0;
  for (let i = 0; i < n; i++) {
    const a = x(i), b = i === n - 1 ? 0 : x(i + 1), h = y(i + 1); k.face([[a, y(i), W], [a, y(i), -W], [a, h - (fine ? .05 : 0), -W], [a, h - (fine ? .05 : 0), W]], '#c4c4c4', TONE); k.face([[b, h, W], [a + lip, h, W], [a + lip, h, -W], [b, h, -W]], '#f6f6f6', TONE);
    if (fine) { k.face([[a + lip, h - .045, W], [a + lip, h - .045, -W], [a + lip, h, -W], [a + lip, h, W]], WHITE, TONE); k.face([[a, h - .05, W], [a, h - .05, -W], [a + lip, h - .045, -W], [a + lip, h - .045, W]], '#8a8a8a', TONE); }
  }
}
/** The wall beside the steps, `lift` above their edges, from w to o on the side of positive z, with a coping on it. */
function cheek(k, fine, w, o, lift, coping, end = .05) {
  const line = [[0, UP + lift], [LAND, UP + lift], [DEEP + end, RISE * .7 + lift]], at = (i, z, d = 0) => [line[i][0], line[i][1] + d, z];
  k.face([[0, 0, o], [DEEP + end, 0, o], at(2, o), at(1, o), at(0, o)], '#e2e2e2', TONE); k.face([[DEEP + end, 0, o], [DEEP + end, 0, w], at(2, w), at(2, o)], '#ececec', TONE);
  for (let q = 0; q < 2; q++) k.face([at(q, w, -lift - (q ? .12 : .3)), at(q, w), at(q + 1, w), at(q + 1, w, -lift - .1)].reverse(), '#cfcfcf', TONE, [1.5, 1, 9]);
  const e = coping ? .035 : 0, h = coping ? .075 : 0; for (let q = 0; q < 2; q++) {   // its top, a little wider
    const a = z => at(q, z, h), b = z => at(q + 1, z, h); k.face([a(w - e), a(o + e), b(o + e), b(w - e)], WHITE, TONE, [1.5, -9, o]); if (coping && fine) for (const [z, wall] of [[w - e, w], [o + e, o]]) { k.face([at(q, z), at(q, z, h), at(q + 1, z, h), at(q + 1, z)], '#f0f0f0', TONE, [1.5, 1, (w + o) / 2]); k.face([at(q, z), at(q + 1, z), at(q + 1, wall, -.02), at(q, wall, -.02)], '#8a8a8a', TONE, [1.5, 9, (w + o) / 2]); }
  }
  if (coping && fine) k.face([at(2, w - e, -.02), at(2, o + e, -.02), at(2, o + e, h), at(2, w - e, h)], '#f0f0f0', TONE, [1, 1, (w + o) / 2]);
  if (!fine) return;
  // Under the landing a door leads to the low floor; along the foot a course of stone sticks out.
  const D = o + .012; k.face([[.10, .03, D], [.84, .03, D], [.84, 1.62, D], [.47, 1.82, D], [.10, 1.62, D]], '#0a0a0b', MATT); k.box(.06, .11, 0, 1.62, o, o + .05, '#ededed', TONE, 'zyx'); k.box(.83, .88, 0, 1.62, o, o + .05, '#ededed', TONE, 'zy'); for (const [a, b] of [[[.085, 1.62], [.47, 1.86]], [[.47, 1.86], [.855, 1.62]]]) bar(k, [...a, o + .025], [...b, o + .025], .06, '#ededed', TONE, .06);
  for (let q = 0; q < 5; q++) k.box(.18 + q * .13, .198 + q * .13, .05, 1.66, o + .02, o + .04, '#0c0c0d', IRON, 'zyY'); k.box(.1, .84, .92, .95, o + .018, o + .042, '#0c0c0d', IRON, 'zxX');
  k.box(.95, DEEP + end + .03, 0, .16, o, o + .03, '#dadada', TONE, 'zy');
}
/** A cast iron post: a square foot, a turned shaft with rings, and a ball or a cone. */
function newel(k, x, z, fine, made) {
  if (!fine) { k.box(x - .05, x + .05, 0, 1.36, z - .05, z + .05, INK, made, 'y'); return; }
  k.box(x - .11, x + .11, 0, .16, z - .11, z + .11, INK, made, 'y'); k.box(x - .085, x + .085, .16, .24, z - .085, z + .085, INK, made, 'y');
  k.turned(x, z, [[.075, .24], [.095, .27], [.07, .31], [.055, .38], [.068, .62], [.055, .84], [.05, .90], [.082, .94], [.082, .98], [.055, 1.02], [.095, 1.10], [.10, 1.13], [.05, 1.17], [.035, 1.20]], 10, INK, made); ball(k, x, 1.29, z, .095, 4, INK, made); k.turned(x, z, [[.02, 1.37], [.004, 1.44]], 6, INK, made);
}
function railing(k, fine, Z, made) {
  const line = [[.04, UP + .98], [LAND, UP + .98], [DEEP - .30, nose(DEEP - .30) + .90], [DEEP - .02, RISE + 1.02]], low = -.80;
  for (let q = 0; q < 3; q++) { const [a, b] = [line[q], line[q + 1]]; bar(k, [...a, Z], [...b, Z], .06, INK, IRON + made, .045); if (fine) { bar(k, [a[0], a[1] + low, Z], [b[0], b[1] + low, Z], .028, INK, IRON + made); if (q < 2) bar(k, [a[0], a[1] - .14, Z], [b[0], b[1] - .14, Z], .022, INK, IRON + made); } }
  if (!fine) { k.face([[0, UP + .1, Z], [LAND, UP + .1, Z], [DEEP, RISE + .1, Z], [DEEP, RISE + 1, Z], [LAND, UP + .97, Z], [0, UP + .97, Z]], INK, BARS + made, [1, 1, 0]); return; }
  for (let x = .10, q = 0; x < DEEP - .16; x += .15, q++) {   // rods with a knot in the middle, small rings under the rail
    const h = x < LAND ? UP + .98 : x < DEEP - .30 ? UP + .98 + (nose(DEEP - .30) + .90 - UP - .98) * (x - LAND) / (DEEP - .30 - LAND) : nose(DEEP - .30) + .90, foot = nose(max(x, .01)) + .02; k.box(x - .009, x + .009, foot, h - .14, Z - .009, Z + .009, INK, IRON + made, 'yY');
    if (q % 2) k.loft([[.010, 0], [.030, .05], [.010, .10]].map(([r, y]) => [[x + r, h - .52 + y, Z], [x, h - .52 + y, Z - r], [x - r, h - .52 + y, Z], [x, h - .52 + y, Z + r]]), INK, IRON + made); else k.box(x - .030, x + .030, h - .112, h - .052, Z - .006, Z + .006, INK, IRON + made, 'yY');
  }
}
/** Up to the parlour floor between low walls of stone with an iron railing. */
function ironStoop(k, fine) {
  flight(k, fine, .76); k.both(() => { cheek(k, fine, .76, .96, .14, true); railing(k, fine, .86, 0); newel(k, DEEP - .02, .86, fine, IRON); if (fine) { k.box(DEEP - .16, DEEP + .14, 0, .06, .72, 1.02, '#e8e8e8', TONE, 'y'); } });
}
/** The heavy kind, all of stone: a thick sloping rail, on turned posts or solid, that ends in a carved pier. */
function stoneStoop(k, fine) {
  flight(k, fine, .72); k.both(() => {
    cheek(k, fine, .72, 1.0, .12, false); const Z0 = .74, Z1 = .98, line = [[0, UP], [LAND, UP], [DEEP - .30, nose(DEEP - .30) - RISE * .5]], lift = .12, high = .84;
    for (let q = 0; q < 2; q++) {   // the rail: a section carried along the slope
      const s = fine ? [[-.03, -.17], [-.07, -.13], [-.07, -.05], [-.03, 0], [.27, 0], [.31, -.05], [.31, -.13], [.27, -.17]] : [[-.05, -.16], [-.05, 0], [.29, 0], [.29, -.16]], ring = i => s.map(([z, y]) => [line[i][0], line[i][1] + high + y, Z0 + z]), a = ring(q), b = ring(q + 1), core = [(line[q][0] + line[q + 1][0]) / 2, (line[q][1] + line[q + 1][1]) / 2 + high - .08, .86]; for (let i = 0; i < s.length; i++) { const e = (i + 1) % s.length; k.face([a[i], a[e], b[e], b[i]], s[i][1] === 0 && s[e][1] === 0 ? WHITE : '#ededed', TONE, core); }
      // Solid under the rail on some,
      for (const [z, out] of [[Z1, 9], [Z0, -9]]) k.face([[line[q][0], line[q][1] + .1, z], [line[q][0], line[q][1] + high - .15, z], [line[q + 1][0], line[q + 1][1] + high - .15, z], [line[q + 1][0], line[q + 1][1] + .1, z]], '#dcdcdc', TONE + A, [1, 1, .86 - Math.sign(out) * .01]);
    }
    if (fine) for (let q = 0; q < 14; q++) { const x = .14 + q * .232; if (x > DEEP - .5) break; const y = (x < LAND ? UP : nose(x) - RISE * .5) + lift, t = high - lift - .16; k.turned(x, .86, [[.058, 0], [.035, .07], [.068, t * .32], [.030, t * .78], [.058, t]].map(([r, h]) => [r, y + h - (x > LAND ? .02 : 0)]), 6, '#e6e6e6', TONE + NOT_A); }
    else k.face([[0, UP + .1, .86], [LAND, UP + .1, .86], [DEEP - .3, .3, .86], [DEEP - .3, .3 + high - .2, .86], [LAND, UP + high - .15, .86], [0, UP + high - .15, .86]], '#8c8c8c', BARS + NOT_A, [1, 1, 0]);
    const X = DEEP - .16, r = .185, sq = (r, y) => [[X - r, y, .86 + r], [X + r, y, .86 + r], [X + r, y, .86 - r], [X - r, y, .86 - r]].map(([a, b, c]) => [a, b, c]);   // the pier
    if (!fine) { k.loft([sq(r, 0), sq(r, 1.32)], '#f0f0f0', TONE, 'b'); return; }
    k.loft([sq(r + .045, 0), sq(r + .045, .13), sq(r, .17), sq(r, 1.08), sq(r + .03, 1.11), sq(r + .06, 1.17), sq(r + .06, 1.23), sq(r + .02, 1.27), sq(r - .06, 1.36)], '#f0f0f0', TONE, 'b'); panel(k, X + r + .001, .28, .98, .86 - .12, .86 + .12, .03, .022, WHITE, TONE);
    k.put(X, 0, .86, -PI / 2, () => panel(k, r + .001, .28, .98, -.12, .12, .03, .022, WHITE, TONE)); k.turned(X, .86, [[.055, 1.35], [.05, 1.39], [.10, 1.43], [.135, 1.50], [.13, 1.57], [.08, 1.64], [.03, 1.68], [.045, 1.71], [.004, 1.77]], 10, '#f2f2f2', TONE + B); k.loft([sq(.10, 1.36), sq(.14, 1.40), sq(.004, 1.62)], '#f2f2f2', TONE + NOT_B);
  });
}

/** Where the sidewalk is narrow, the climb runs along the wall. */
function sideStoop(k, fine) {
  const X = 1.24, Z = .92; k.put(.66, 0, 0, PI / 2, () => { flight(k, fine, .50); cheek(k, fine, .50, .66, .14, true); railing(k, fine, .58, 0); newel(k, DEEP - .02, .58, fine, IRON); });
  k.box(0, 1.32, 0, UP - .06, 0, Z + .06, '#e2e2e2', TONE, 'xyz'); k.box(0, 1.35, UP - .06, UP, 0, Z + .09, WHITE, TONE, 'xz'); if (fine) k.box(0, 1.35, 0, .16, 0, Z + .09, '#dadada', TONE, 'xyz');
  for (const y of [UP + .98, UP + .12]) { bar(k, [X, y, -.02], [X, y, Z], .045, INK, IRON); bar(k, [0, y, Z], [X, y, Z], .045, INK, IRON); } if (!fine) { k.sheet([[X, UP, 0], [X, UP, Z], [X, UP + .97, Z], [X, UP + .97, 0]], INK, BARS); k.sheet([[0, UP, Z], [X, UP, Z], [X, UP + .97, Z], [0, UP + .97, Z]], INK, BARS); return; }
  for (let z = .1; z < Z; z += .15) k.box(X - .009, X + .009, UP, UP + .97, z - .009, z + .009, INK, IRON, 'yY'); for (let x = .1; x < X; x += .15) k.box(x - .009, x + .009, UP, UP + .97, Z - .009, Z + .009, INK, IRON, 'yY'); k.box(X - .03, X + .03, UP, UP + 1.1, Z - .03, Z + .03, INK, IRON, 'y'); ball(k, X, UP + 1.14, Z, .05, 3, INK, IRON);
}

// --- doors ---------------------------------------------------------------------------------------------------------------
// The opening is 1.30 m wide and 2.75 m high, over the flat door that facade.js draws.
const HALF = .65, HIGH = 2.75;
/** Two leaves with raised panels and glass, a light above. Drawn stretched to the opening. */
function leafs(top) {
  return (k, fine) => {
    const H = 2.20, P = (y0, y1, z0, z1, x, c, m, not = 'x') => k.box(0, x, y0, y1, z0, z1, c, m, not); k.face([[.02, 0, HALF], [.02, 0, -HALF], [.02, HIGH, -HALF], [.02, HIGH, HALF]], '#b8b8b8', DOOR);
    P(H, H + .07, -HALF, HALF, .10, WHITE, DOOR); if (!top) k.face([[.035, H + .10, HALF - .07], [.035, H + .10, -HALF + .07], [.035, HIGH - .06, -HALF + .07], [.035, HIGH - .06, HALF - .07]], '#20262b', SASH);
    if (!fine) { for (const s of [-1, 1]) { const a = s > 0 ? .12 : -.53; k.face([[.03, 1.0, a + .41], [.03, 1.0, a], [.03, 2.02, a], [.03, 2.02, a + .41]], '#1c2226', SASH); } P(0, .06, -HALF, HALF, .10, '#d8d8d8', TONE); return; }
    P(HIGH - .06, HIGH, -HALF, HALF, .10, WHITE, DOOR); for (const s of [-1, 1]) { const z = v => s * v, box = (y0, y1, a, b, x, c = WHITE, m = DOOR) => P(y0, y1, min(z(a), z(b)), max(z(a), z(b)), x, c, m); box(0, HIGH, HALF - .05, HALF, .12);
      box(.03, H, .012, .11, .065); box(.03, H, .50, .60, .065); box(.03, .24, .11, .50, .065); box(.82, .98, .11, .50, .065); box(H - .12, H, .11, .50, .065); const lo = min(z(.13), z(.48)), hi = max(z(.13), z(.48)); panel(k, .035, .26, .80, lo, hi, .05, .02, '#f4f4f4', DOOR);
      const m = (lo + hi) / 2, w = (hi - lo) / 2, crown = 1.90, glass = []; for (let q = 0; q <= 8; q++) { const a = q / 8 * PI; glass.push([.042, crown + w * .9 * sin(a), m + w * cos(a)]); } k.face([[.042, 1.0, m - w], [.042, 1.0, m + w], ...glass], '#1c2226', SASH, [-1, 1.5, m]); arch(k, w - .005, w + .03, .03, .062, crown, 8, WHITE, DOOR, 0, PI, .9, 'fi');
      ball(k, .10, 1.02, z(.06), .032, 3, '#a5834a', BRASS); box(.05, .20, .13, .48, .070, '#8f713c', BRASS); }
    P(1.05, 1.09, .17, .44, .055, '#8f713c', BRASS); k.box(0, .16, 0, .05, -HALF, HALF, '#e4e4e4', TONE, 'xy');
  };
}
/** Light from a small lantern of iron and glass beside the door. */
function lantern(k, fine, z, y, made, from) {
  const X = from + .17, sq = (r, y) => [[X - r, y, z + r], [X + r, y, z + r], [X + r, y, z - r], [X - r, y, z - r]]; if (!fine) { k.loft([sq(.05, y - .16), sq(.08, y + .14), sq(.01, y + .24)], '#e6c68a', LANTERN + made); return; }
  k.loft([sq(.045, y - .17), sq(.078, y + .13)], '#e9cf9a', LANTERN + made); k.loft([sq(.10, y + .13), sq(.105, y + .15), sq(.05, y + .23), sq(.02, y + .25), sq(.012, y + .31)], INK, IRON + made, 'b'); k.loft([sq(.015, y - .25), sq(.05, y - .19), sq(.05, y - .165)], INK, IRON + made, ''); for (const [a, b] of [[-1, -1], [-1, 1], [1, -1], [1, 1]]) bar(k, [X + a * .047, y - .17, z + b * .047], [X + a * .080, y + .13, z + b * .080], .013, INK, IRON + made);
  bar(k, [from, y + .02, z], [X, y - .22, z], .02, INK, IRON + made); bar(k, [from, y + .27, z], [X, y + .27, z], .02, INK, IRON + made); k.box(from, from + .02, y - .1, y + .32, z - .035, z + .035, INK, IRON + made, 'x');
}
const console_ = (k, z, wide, top, tall, out, c, made) => slab(k, [[0, 0], [1, 0], [1, -.10], [.84, -.20], [.48, -.36], [.34, -.52], [.33, -.66], [.42, -.80], [.38, -.93], [.22, -1], [0, -1]].map(([x, y]) => [.02 + x * out, top + y * tall]), z - wide / 2, z + wide / 2, c, made);   // a scroll of stone that carries what is above it
/** Pilasters at the sides of the door, with foot, sunken panel and capital. */
function pilasters(k, fine, a, b, out, top, plain) {
  k.both(() => {
    k.box(0, out, 0, top, a, b, '#ececec', TONE, 'xyY'); if (!fine) return; k.box(0, out + .04, 0, .22, a - .012, b + .03, '#f0f0f0', TONE, 'xy'); strip(k, [[out + .04, .22], [out, .27]], a, b, WHITE, TONE);
    if (!plain) { const y0 = .38, y1 = top - .28, e = .045; for (const [u, v, p, q] of [[y0, y1, a + .02, a + .02 + e], [y0, y1, b - .02 - e, b - .02], [y0, y0 + e, a + .02, b - .02], [y1 - e, y1, a + .02, b - .02]]) k.box(out, out + .02, u, v, p, q, '#f6f6f6', TONE, 'x'); }
    else for (let q = 0; q < 3; q++) { const z = a + (b - a) * (q + .5) / 3; k.box(out, out + .014, .30, top - .22, z - .018, z + .018, '#f8f8f8', TONE, 'x'); }   // flutes
    moulding(k, [[out, top - .18], [out + .025, top - .16], [out + .025, top - .12], [out + .06, top - .06], [out + .06, top]], a, b, WHITE, TONE, 0, 'b');
  });
}
/** Italian style: a pediment, three-cornered or round, on two scrolls. */
function pedimentDoor(k, fine) {
  const a = HALF + .01, b = .93, top = HIGH + .02; pilasters(k, fine, a, b, .15, top, false); k.box(0, .13, top, top + .28, -b, b, '#e6e6e6', TONE, 'xyY');
  if (!fine) { k.box(0, .46, top + .27, top + .42, -1.1, 1.1, WHITE, TONE, 'x'); slab(k, [[0, 0], [.44, 0], [.44, .06], [0, .06]].map(([x, y]) => [x, y + top + .42]), -.9, .9, WHITE, TONE); k.face([[.42, top + .42, 1.08], [.42, top + .42, -1.08], [.42, top + .80, 0]], '#e6e6e6', TONE); k.face([[.44, top + .42, 1.1], [0, top + .42, 1.1], [0, top + .84, 0], [.44, top + .84, 0]].reverse(), WHITE, TONE, [0, 0, 0]); k.face([[.44, top + .42, -1.1], [0, top + .42, -1.1], [0, top + .84, 0], [.44, top + .84, 0]], WHITE, TONE, [0, 0, 0]); lantern(k, fine, .80, 1.95, C, .15); lantern(k, fine, -.80, 1.95, C, .15); return; }
  for (const z of [-.79, .79]) console_(k, z, .17, top + .27, .62, .36, '#efefef', TONE); panel(k, .131, top + .05, top + .24, -.60, .60, .03, .02, WHITE, TONE);
  const y = top + .27, cap = [[.38, 0], [.38, .04], [.42, .06], [.44, .10], [.50, .13], [.50, .17]]; moulding(k, cap.map(([u, v]) => [u, v + y]), -.93, .93, WHITE, TONE); for (let q = 0; q < 11; q++) k.box(.34, .40, y - .045, y, -.86 + q * .172 - .035, -.86 + q * .172 + .035, '#f2f2f2', TONE, 'xY');
  const Y = y + .17, w = 1.05, h = .42; for (const s of [-1, 1]) {   // sloping sides of the pediment, its field set back
    const p = (z, u, x) => [x, Y + u, s * z], e = [[.36, 0], [.40, .015], [.42, .06], [.50, .09], [.50, .13]]; for (let q = 1; q < e.length; q++) { const [x0, u0] = e[q - 1], [x1, u1] = e[q]; k.face([p(w + .02, u0 - .08, x0), p(w + .02, u1 - .08, x1), p(0, h + u1, x1), p(0, h + u0, x0)], WHITE, TONE + A, [0, Y + (u0 > 0 ? .05 : .05), s * .4]); } k.face([p(w + .02, .05, .50), p(w + .02, .05, 0), p(0, h + .13, 0), p(0, h + .13, .50)], WHITE, TONE + A, [0, 0, 0]);
  }
  k.face([[.36, Y, w], [.36, Y, -w], [.36, Y + h + .02, 0]], '#e0e0e0', TONE + A); ball(k, .34, Y + .17, 0, .11, 4, '#f2f2f2', TONE + A, .9);
  // The round one: part of a circle that spans the same width.
  const R = (w * w + h * h) / (2 * h), mid = Y + h - R, from = Math.acos(w / R), ring = (r0, r1, x0, x1) => arch(k, r0, r1, x0, x1, mid, 12, WHITE, TONE + NOT_A, from, PI - from, 1, 'fio'); ring(R - .02, R + .05, 0, .42); ring(R + .05, R + .12, 0, .50); const field = []; for (let q = 0; q <= 12; q++) { const t = from + (PI - 2 * from) * q / 12; field.push([.36, mid + R * sin(t), R * cos(t)]); } k.face(field, '#e0e0e0', TONE + NOT_A, [-1, Y + .1, 0]); arch(k, .10, .14, .36, .40, Y + .02, 8, '#f4f4f4', TONE + NOT_A); ball(k, .35, Y + .08, 0, .08, 4, '#f2f2f2', TONE + NOT_A);
  lantern(k, fine, .79, 1.86, C, .17); lantern(k, fine, -.79, 1.86, C, .17);
}
/** Greek style: fluted pilasters under a plain beam with a cornice. */
function beamDoor(k, fine) {
  const a = HALF + .01, b = .91, top = HIGH + .02; pilasters(k, fine, a, b, .16, top, true); k.box(0, .17, top, top + .16, -b - .02, b + .02, '#ededed', TONE, 'xY'); k.box(0, .19, top + .16, top + .38, -b - .02, b + .02, '#f2f2f2', TONE, 'xY');
  if (!fine) { k.box(0, .38, top + .38, top + .54, -1.10, 1.10, WHITE, TONE, 'x'); lantern(k, fine, .79, 1.95, C, .16); lantern(k, fine, -.79, 1.95, C, .16); return; }
  moulding(k, [[.19, top + .36], [.22, top + .39], [.24, top + .43], [.36, top + .45], [.36, top + .51], [.40, top + .56], [.40, top + .59]], -b - .02, b + .02, WHITE, TONE); for (let q = 0; q < 15; q++) k.box(.19, .25, top + .29, top + .35, -.87 + q * .1243 - .028, -.87 + q * .1243 + .028, WHITE, TONE, 'x'); for (const z of [-.79, .79]) k.put(0, 0, z, 0, () => arch(k, .035, .06, .19, .205, top + .20, 8, WHITE, TONE, 0, 2 * PI));
  // On some a low gable or a raised middle part over the beam.
  slab(k, [[0, top + .59], [.30, top + .59], [.30, top + .74], [0, top + .74]], -.50, .50, '#f0f0f0', TONE + B); moulding(k, [[.30, top + .74], [.34, top + .78], [.34, top + .81]], -.50, .50, WHITE, TONE + B); lantern(k, fine, .80, 1.95, C, .18); lantern(k, fine, -.80, 1.95, C, .18);
}
/** A round arch with a keystone in a flat frame of stone. */
function archDoor(k, fine) {
  const r = HALF - .01, up = HIGH - r, a = HALF, b = 1.0, top = HIGH + .34, n = fine ? 12 : 6; k.both(() => { k.box(0, .20, 0, up, a - .01, b, '#eaeaea', TONE, 'xyY'); if (fine) { k.box(0, .24, 0, .24, a - .02, b + .03, '#f0f0f0', TONE, 'xy'); moulding(k, [[.20, up - .10], [.25, up - .06], [.25, up]], a - .01, b, WHITE, TONE, 0, 'b'); for (let y = .42; y < up - .2; y += .32) k.box(.20, .225, y, y + .27, a + .005, b - .015, '#f2f2f2', TONE, 'x'); } });
  for (let q = 0; q < n; q++) {   // the stone round the arch, up to the straight top
    const t0 = q / n * PI, t1 = (q + 1) / n * PI, e = t => { const c = cos(t), s = sin(t), m = min(abs(c) > 1e-6 ? b / abs(c) : 9, s > 1e-6 ? (top - up) / s : 9); return [.16, up + m * s, m * c]; }, i = t => [.16, up + r * sin(t), r * cos(t)]; k.face([i(t0), e(t0), e(t1), i(t1)], '#e2e2e2', TONE, [0, up + .6, 0]);
    const corner = Math.atan2(top - up, b); for (const c of [corner, PI - corner]) if (c > t0 && c < t1) k.face([e(t0), [.16, top, cos(c) > 0 ? b : -b], e(t1)], '#e2e2e2', TONE, [0, up + .6, 0]);
  }
  for (const s of [-1, 1]) k.face([[0, up, s * b], [.16, up, s * b], [.16, top, s * b], [0, top, s * b]], '#dcdcdc', TONE, [.08, up, 0]); arch(k, r, r + .10, 0, .26, up, n, '#f4f4f4', TONE); arch(k, r + .10, r + .19, 0, .21, up, n, '#ededed', TONE);
  if (!fine) { k.box(0, .40, top, top + .14, -b - .1, b + .1, WHITE, TONE, 'x'); lantern(k, fine, .82, 1.75, C, .2); lantern(k, fine, -.82, 1.75, C, .2); return; }
  slab(k, [[0, HIGH - .06], [.30, HIGH - .06], [.36, HIGH + .30], [0, HIGH + .30]], -.09, .09, WHITE, TONE); console_(k, 0, .13, HIGH + .30, .30, .40, '#f4f4f4', TONE); k.both(() => console_(k, .86, .15, top, .40, .34, '#f0f0f0', TONE + A));
  moulding(k, [[.16, top - .04], [.20, top], [.22, top + .05], [.40, top + .07], [.40, top + .13], [.44, top + .17], [.44, top + .20]], -b, b, WHITE, TONE); lantern(k, fine, .83, 1.72, C, .22); lantern(k, fine, -.83, 1.72, C, .22);
}
/** The light over an arched door: rays of glass. */
function fan(k, fine) {
  const r = HALF - .03, up = HIGH - HALF; if (up < 2.1) k.face([[.03, 2.27, HALF - .05], [.03, 2.27, -HALF + .05], [.03, up + r, -HALF + .05], [.03, up + r, HALF - .05]], '#20262b', SASH); if (!fine) return; for (let q = 1; q < 6; q++) { const a = q / 6 * PI; bar(k, [.05, 2.25, .12 * cos(a)], [.05, up + r * sin(a) * .98, r * cos(a)], .028, WHITE, DOOR); }
}

// --- windows -------------------------------------------------------------------------------------------------------------
const WIDE = .94, TALL = 2.04;
/** Stone round a window: sill, sides, and a lintel with a cap, on scrolls, or with a small gable. Without the head if the third bit is set. */
function surround(k, fine) {
  const w = WIDE / 2, H = TALL; if (!fine) { k.box(0, .15, -.15, .005, -w - .10, w + .10, '#f0f0f0', TONE, 'x'); k.box(0, .20, H + .14, H + .32, -w - .20, w + .20, WHITE, TONE + NOT_C, 'x'); k.box(0, .07, H, H + .14, -w - .12, w + .12, '#e8e8e8', TONE + NOT_C, 'xY'); return; }
  moulding(k, [[.06, -.17], [.08, -.13], [.15, -.11], [.17, -.09], [.17, -.02], [.13, .008], [0, .02]], -w - .06, w + .06, WHITE, TONE); for (const s of [-1, 1]) { k.box(0, .10, -.30, -.15, s * (w - .02) - .05, s * (w - .02) + .05, '#e4e4e4', TONE + A, 'xY');
    const a = s > 0 ? w - .004 : -w - .115, b = a + .119; k.box(0, .055, 0, H, a, b, '#ebebeb', TONE, 'xyY'); const c = s > 0 ? w + .065 : -w - .115; k.box(.055, .085, 0, H, c, c + .05, '#f4f4f4', TONE + A, 'xyY'); }
  k.box(0, .075, H - .004, H + .17, -w - .115, w + .115, '#e8e8e8', TONE + NOT_C, 'xY'); k.box(.075, .10, H + .04, H + .055, -w + .06, w - .06, '#dcdcdc', TONE + NOT_C, 'x');
  moulding(k, [[.07, H + .13], [.10, H + .17], [.12, H + .20], [.20, H + .22], [.20, H + .27], [.235, H + .31], [.235, H + .335], [0, H + .36]], -w - .13, w + .13, WHITE, TONE + NOT_C, 0, '');
}
/** What goes over the grander ones: scrolls under the cap and a low gable on it. */
function gable(k, fine) {
  const w = WIDE / 2, y = .34; if (fine) for (const s of [-1, 1]) console_(k, s * (w + .055), .105, .20, .40, .17, '#f0f0f0', TONE);
  k.face([[.17, y, w + .22], [.17, y, -w - .22], [.17, y + .24, 0]], '#e4e4e4', TONE + B); for (const s of [-1, 1]) { const o = s * (w + .26); k.face([[.23, y, o], [0, y, o], [0, y + .29, 0], [.23, y + .29, 0]], WHITE, TONE + B, [0, 0, 0]); k.face([[.23, y - .01, o], [.23, y + .055, o], [.23, y + .295, 0], [.23, y + .23, 0]], '#f4f4f4', TONE + B, [0, y, 0]); if (fine) k.face([[.23, y - .01, o], [.17, y - .01, o], [.17, y + .23, 0], [.23, y + .23, 0]], '#c4c4c4', TONE + B, [.2, 9, 0]); }
}
/** Over a window whose top is a flat curve: stones that follow it, and a straight cap. From the middle of the opening's top. */
function low(k, fine) {
  const w = WIDE / 2, n = fine ? 8 : 4, at = q => { const t = -1 + 2 * q / n; return [-.13 * (1 - Math.sqrt(max(0, 1 - t * t))), t * w]; }, D = .09; for (let q = 0; q < n; q++) { const [y0, z0] = at(q), [y1, z1] = at(q + 1); k.face([[D, y0, z0], [D, y1, z1], [D, .16, z1], [D, .16, z0]].reverse(), '#ececec', TONE, [-1, 0, 0]); k.face([[0, y0, z0], [D, y0, z0], [D, y1, z1], [0, y1, z1]], '#c9c9c9', TONE, [.04, 5, 0]); }
  k.both(() => k.box(0, D, -.135, .16, w - .002, w + .12, '#ececec', TONE, 'xYz')); if (!fine) { k.box(0, .20, .14, .31, -w - .20, w + .20, WHITE, TONE, 'x'); return; }
  slab(k, [[0, -.02], [.13, -.02], [.15, .17], [0, .17]], -.075, .075, WHITE, TONE); moulding(k, [[.09, .13], [.13, .16], [.20, .19], [.20, .25], [.235, .29], [.235, .315], [0, .335]], -w - .12, w + .12, WHITE, TONE, 0, '');
}
/** A round arch over a window, half a metre high from its springing. */
function round(k, fine) {
  const w = WIDE / 2, n = fine ? 12 : 6; arch(k, w - .004, w + .11, 0, .09, 0, n, '#ededed', TONE); arch(k, w + .11, w + .20, 0, .15, 0, n, WHITE, TONE); if (!fine) return; arch(k, w + .20, w + .24, 0, .11, 0, n, '#e8e8e8', TONE, 0, PI, 1, 'fo');
  slab(k, [[0, w - .05], [.17, w - .05], [.21, w + .27], [0, w + .27]], -.07, .07, WHITE, TONE); k.both(() => moulding(k, [[.06, -.12], [.13, -.07], [.17, -.05], [.17, 0], [0, .015]], w + .02, w + .19, WHITE, TONE, 0, ''));
}
/** Iron bars before a low window: rods, and circles in the middle. Stretched to fit. */
function guard(k, fine) {
  const w = WIDE / 2 + .03, H = 1.2, X = .10; if (!fine) { k.face([[X, 0, w], [X, 0, -w], [X, H, -w], [X, H, w]], INK, BARS); return; }
  for (const y of [.03, H * .40, H * .60, H - .06]) k.box(X - .012, X + .012, y, y + .03, -w, w, INK, IRON, 'zZ'); for (let q = 0; q < 8; q++) { const z = -w + (q + .5) * w / 4; k.box(X - .009, X + .009, -.02, H - .03, z - .009, z + .009, INK, IRON, 'yY'); if (q % 2) k.put(0, 0, z + w / 8, 0, () => arch(k, .050, .068, X - .008, X + .012, H * .5 + .015, 8, INK, IRON, 0, 2 * PI, 1, 'f')); } for (const z of [-w, w]) for (const y of [.045, H - .045]) k.box(0, X, y - .015, y + .015, z - .015, z + .015, INK, IRON, 'xX');
}
function shutters(k, fine) {
  const w = WIDE / 2, H = TALL; k.both(() => { const a = w + .12, b = a + .37; k.box(.02, .065, .01, H - .01, a, b, '#d6d6d6', fine ? SLATS : TONE, 'x'); if (!fine) return; for (const [y0, y1, z0, z1] of [[0, H, a, a + .05], [0, H, b - .05, b], [0, .08, a, b], [H - .07, H, a, b], [H * .48, H * .48 + .07, a, b]]) k.box(.065, .082, y0, y1, z0, z1, WHITE, TONE, 'x'); k.box(.065, .11, .25, .27, b + .01, b + .03, INK, IRON); });
}
/** A box of flowers on the sill, trailing green over its edge. */
function windowBox(k, fine) {
  const w = .46, y = -.02; k.loft([[.05, -w + .02, .23], [.03, -w, .27]].map(([x, z, X], i) => { const Y = i ? y + .19 : y; return [[.03, Y, -z], [X, Y, -z], [X, Y, z], [.03, Y, z]]; }), WHITE, TONE, '', false); k.box(.02, .285, y + .17, y + .20, -w - .012, w + .012, WHITE, TONE, 'xy');
  const r = dice(7), soil = y + .19; if (!fine) { for (let q = 0; q < 5; q++) { const z = -.38 + q * .19; k.put(.15, soil, z, q, () => k.loft([[.12, 0], [.13, .12], [.05, .22]].map(([d, h]) => Array.from({ length: 5 }, (_, i) => [d * cos(-i / 5 * 2 * PI), h, d * sin(-i / 5 * 2 * PI)])), ['#5d8a3a', '#4e7d38'][q % 2], LEAVES, 'b')); leaf(k, [.16, soil + .15, z - .05], [0, .5, .8], [.7, .5, 0], .14, .14, '#ffffff', BLOOM, [.6, .8, 0]); leaf(k, [.24, soil + .10, z + .05], [0, .7, -.6], [.3, .7, .3], .13, .13, '#ffffff', BLOOM, [.9, .4, 0]); } return; }
  for (const s of [-1, 1]) { k.box(0, .20, y - .05, y, s * .33 - .012, s * .33 + .012, INK, IRON, 'xY'); bar(k, [0, y - .22, s * .33], [.20, y - .03, s * .33], .02, INK, IRON); }
  for (const [R, m] of [[.115, BUSH], [.15, SPRAY]]) { const at = (i, j) => { const a = j / 5 * PI, d = R * (1 + .22 * sin(i * 2.3 + j)); return [.15 + d * cos(a), soil + 1.35 * d * sin(a), (i / 7 * 2 - 1) * (w - .02)]; }; for (let i = 0; i < 7; i++) for (let j = 0; j < 5; j++) k.face([at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)], m === BUSH ? '#5f8f3d' : '#7da84e', m, [.15, soil - .05, at(i, j)[2]]); }
  leaves(k, 60, 3, r => { const z = (r() - .5) * 2 * w, a = r() * PI, d = .06 + .10 * r(); return [[.15 + d * cos(a), soil + .02 + d * 1.5 * sin(a), z], [cos(a), sin(a), 0], 1 - d / .16]; }, .065, [34, 58, 24], [112, 158, 72], LEAVES); leaves(k, 42, 5, r => { const z = (r() - .5) * 2 * w, h = r(); return [[.285 + .02 * r(), soil - .30 * h * h, z], [1, .25, 0], h * .4]; }, .055, [44, 74, 34], [122, 166, 88], LEAVES);
  leaves(k, 34, 9, r => { const z = (r() - .5) * 2 * w, a = .15 + r() * 2.2; return [[.15 + .15 * cos(a), soil + .02 + .24 * sin(a), z], [cos(a), sin(a), 0], .2 * r()]; }, .058, [205, 205, 205], [255, 255, 255], BLOOM);
}

// --- bays ----------------------------------------------------------------------------------------------------------------
// Three sides of windows in front of the wall, a floor at a time. Seen from above: [out, along] of its corners.
const BAY = [[0, 1.80], [.78, 1.12], [.78, -1.12], [0, -1.80]], FLOOR = 3.4;
const bayRing = (y, more = 0) => { const s = 1 + more / 1.5; return BAY.map(([x, z]) => [x ? x + more : 0, y, z + Math.sign(z) * more * .9]); };
function belt(k, line, colour, lids = '') { k.loft(line.map(([d, y]) => bayRing(y, d)), colour, TONE, lids, true); }
/** One wall of the bay as if it faced x, its middle at z = 0: `draw(half its width)`. */
function sides(k, draw) { for (let q = 0; q < 3; q++) { const [a, b] = [BAY[q], BAY[q + 1]], dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz), out = [-dz / l, dx / l]; k.put((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2, Math.atan2(-out[1], out[0]), () => draw(l / 2, q)); } }
function bayFloor(k, fine) {
  const y0 = FLOOR * .20, y1 = FLOOR * .82; sides(k, (h, q) => {
    const front = q === 1, posts = front ? [[-h, -h + .16], [-.09, .09], [h - .16, h]] : [[-h, -h + .20], [h - .16, h]]; k.box(-.02, 0, 0, y0, -h, h, '#e2e2e2', TONE, 'xyYzZ'); k.box(-.02, 0, y1, FLOOR, -h, h, '#e6e6e6', TONE, 'xyYzZ'); for (const [a, b] of posts) k.box(-.10, 0, y0, y1, a, b, '#ebebeb', TONE, 'xyY');
    for (let i = 1; i < posts.length; i++) {
      const a = posts[i - 1][1], b = posts[i][0]; k.face([[-.09, y0, b], [-.09, y0, a], [-.09, y1, a], [-.09, y1, b]], '#1d2429', SASH); if (fine) { const m = (y0 + y1) / 2; for (const [u, v, p, r, x] of [[y0, y1, a, a + .05, -.05], [y0, y1, b - .05, b, -.05], [y1 - .06, y1, a, b, -.05], [y0, y0 + .08, a, b, -.05], [m - .03, m + .03, a, b, -.04]]) k.box(-.09, x, u, v, p, r, '#ffffff', DOOR, 'x'); k.box(-.09, 0, y1 - .001, y1, a, b, '#9a9a9a', TONE, 'xXYzZ'); k.box(-.09, 0, y0, y0 + .001, a, b, '#e0e0e0', TONE, 'xXyzZ'); }
      if (!fine) continue; const m = .06; panel(k, .001, .10, y0 - .16, a + (i === 1 ? -.06 : -.02), b + (i === posts.length - 1 ? .06 : .02), m, .025, '#f0f0f0', TONE);
    }
  });
  if (fine) { belt(k, [[0, y0 - .10], [.05, y0 - .07], [.05, y0 - .01], [0, y0 + .01]], WHITE); belt(k, [[0, y1 + .02], [.03, y1 + .05], [.03, y1 + .10], [0, y1 + .11]], '#f4f4f4'); belt(k, [[0, FLOOR - .20], [.04, FLOOR - .16], [.05, FLOOR - .08], [.11, FLOOR - .05], [.11, FLOOR]], WHITE, 'b'); belt(k, [[.11, 0], [.02, .03], [0, .04]], '#f4f4f4'); } else belt(k, [[0, FLOOR - .16], [.09, FLOOR - .06], [.09, FLOOR]], WHITE, 'b');
}
/** Down to the ground, with small windows behind bars. */
function bayFoot(k, fine) {
  const H = UP, y0 = .62, y1 = 1.72; sides(k, (h, q) => { const n = q === 1 ? 2 : 1, w = (2 * h - .2 * (n + 1)) / n; k.box(-.02, 0, 0, y0, -h, h, '#dcdcdc', TONE, 'xyYzZ'); k.box(-.02, 0, y1, H, -h, h, '#e4e4e4', TONE, 'xyYzZ'); for (let i = 0; i <= n; i++) { const a = -h + i * (w + .2); k.box(-.10, 0, y0, y1, a, a + .2, '#e4e4e4', TONE, 'xyY'); if (i === n) break; k.face([[-.09, y0, a + .2 + w], [-.09, y0, a + .2], [-.09, y1, a + .2], [-.09, y1, a + .2 + w]], '#1d2429', SASH); k.face([[-.02, y0, a + .2 + w], [-.02, y0, a + .2], [-.02, y1, a + .2], [-.02, y1, a + .2 + w]], INK, BARS); } });
  if (fine) { belt(k, [[.06, 0], [.06, .30], [.02, .34], [0, .35]], '#e6e6e6'); belt(k, [[0, y0 - .08], [.05, y0 - .05], [.05, y0], [0, y0 + .01]], WHITE); belt(k, [[0, H - .18], [.07, H - .12], [.07, H - .02], [.02, H]], WHITE, 'b'); } else belt(k, [[0, H - .14], [.07, H - .1], [.07, H]], WHITE, 'b');
}
/** What carries a bay that starts above the ground. Its top is at 0. */
function bayUnder(k, fine) { const s = (f, y) => BAY.map(([x, z]) => [x * f, y, z * (.35 + .65 * f)]); k.loft([s(.05, -1.0), s(.12, -.92), s(.35, -.62), s(.42, -.52), s(.75, -.22), s(1, -.12), s(1.06, -.10), s(1.06, 0)], '#e2e2e2', TONE, 'b', true); }
function bayTop(k, fine) {
  if (!fine) { belt(k, [[.02, 0], [.02, .34], [.28, .40], [.28, .56]], WHITE, 'b'); return; }
  belt(k, [[.02, 0], [.02, .30], [.06, .34], [.10, .38], [.26, .42], [.26, .50], [.32, .56], [.32, .60]], WHITE, 'b'); belt(k, [[.10, .60], [-.05, .74], [-.45, .80]], '#7d8a80', 'b'); sides(k, h => { const n = Math.round(h * 2 / .34); for (let q = 0; q < n; q++) { const z = -h + (q + .5) * 2 * h / n; console_(k, z, .09, .39, .26, .19, '#f2f2f2', TONE); } });
}

// --- cornice and fence ---------------------------------------------------------------------------------------------------
const STEP = .82;   // from bracket to bracket, as in facade.js. The top of the wall is at 0.
function cornice(k, fine) {
  const h = STEP / 2; if (!fine) { strip(k, [[.03, -1.02], [.03, -.40], [.52, -.36], [.62, -.10], [.62, .02], [0, .06]], -h, h, WHITE, TONE); k.box(0, .44, -.88, -.36, -.09, .09, '#e8e8e8', TONE, 'xY'); return; }
  strip(k, [[0, -1.06], [.06, -1.04], [.06, -.98], [.03, -.95], [.03, -.46], [.09, -.44], [.12, -.40], [.50, -.38], [.50, -.27], [.54, -.25], [.57, -.18], [.63, -.11], [.65, -.03], [.65, .03], [0, .08]], -h, h, WHITE, TONE); console_(k, 0, .19, -.38, .56, .44, '#efefef', TONE); console_(k, 0, .11, -.38, .50, .47, WHITE, TONE);
  for (const s of [-1, 1]) { panel(k, .031, -.88, -.54, s > 0 ? .13 : -h + .04, s > 0 ? h - .04 : -.13, .035, .02, '#ededed', TONE); for (let q = 0; q < 2; q++) { const z = s * (.17 + q * .145); k.box(.10, .20, -.46, -.385, z - .035, z + .035, '#f0f0f0', TONE, 'xY'); } }
  for (const [s, when] of [[-1, A], [1, B]]) { const z = s * h, end = [[0, -1.06], [.06, -1.04], [.06, -.98], [.03, -.95], [.03, -.40], [.50, -.38], [.50, -.27], [.57, -.18], [.65, -.03], [.65, .03], [0, .08]]; slab(k, [end.at(-1), ...end.slice(0, -1)], z - .004, z + .004, '#e6e6e6', TONE + when); }
}
function railings(k, fine) {   // 1.25 m of iron fence on a low stone
  const L = .625, T = [IRON, WHITE], rail = (y, t = .032) => k.box(-.018, .018, y, y + t, -L, L, T[1], T[0], 'zZ'); k.box(-.10, .10, 0, .15, -L, L, '#9a958c', MATT, 'zZy'); if (!fine) { k.sheet([[0, .13, L], [0, .13, -L], [0, 1.15, -L], [0, 1.15, L]], WHITE, BARS); rail(.98); return; }
  rail(.22); rail(.93); rail(.79, .024); newelSmall(k, -L);
  for (let q = 1; q < 10; q++) {
    const z = -L + q * L / 5, tall = q % 2 ? 1.12 : 1.02; k.box(-.009, .009, .15, tall, z - .009, z + .009, T[1], T[0], 'yY'); const tip = [[.010, 0], [.032, .045], [.012, .10], [.002, .15]].map(([r, y]) => [[-r, tall + y, z], [0, tall + y, z + r], [r, tall + y, z], [0, tall + y, z - r]]); k.loft(tip, T[1], T[0]);   // leaf-shaped points
  }
  for (let q = 0; q < 10; q++) k.put(0, 0, -L + (q + .5) * L / 5, 0, () => arch(k, .030, .046, -.006, .006, .872, 6, T[1], T[0] + B, 0, 2 * PI, 1, 'f'));
}
function newelSmall(k, z) { k.box(-.045, .045, 0, 1.12, z - .045, z + .045, WHITE, IRON + A, 'y'); k.box(-.06, .06, 1.12, 1.16, z - .06, z + .06, WHITE, IRON + A); k.turned(0, z, [[.02, 1.16], [.055, 1.21], [.05, 1.26], [.02, 1.30], [.004, 1.38]], 6, WHITE, IRON + A); }

// --- what grows ----------------------------------------------------------------------------------------------------------
const lump = (k, x, y, z, r, tall, seed, colour, made, when, m = 6, n = 4) => { const w = (i, j) => 1 + .16 * sin(i * 5.1 + (j % m) * 2.7 + seed); k.loft(Array.from({ length: n + 1 }, (_, i) => { const a = (i / n - .5) * PI; return Array.from({ length: m }, (_, j) => { const q = r * max(.03, cos(a)) * w(i, j), b = -j / m * 2 * PI; return [x + q * cos(b), y + r * tall * sin(a), z + q * sin(b)]; }); }), colour, made + when); };
/** A round clay pot with a small bush, a cone of box, grass or flowers in it. */
function pot(k, fine) {
  const line = fine ? [[.13, 0], [.15, .02], [.205, .30], [.225, .31], [.235, .38], [.205, .385], [.195, .34]] : [[.14, 0], [.21, .33], [.235, .38], [.18, .36]]; k.turned(0, 0, line, fine ? 14 : 7, WHITE, TONE); const s = .345; k.face(Array.from({ length: 8 }, (_, i) => { const a = -i / 8 * 2 * PI; return [.196 * cos(a), s, .196 * sin(a)]; }), '#2a1c12', MATT);
  if (!fine) { lump(k, 0, .60, 0, .26, 1.0, 1, '#4f7a35', LEAVES, A); lump(k, 0, .78, 0, .20, 2.1, 5, '#3f6a34', LEAVES, NOT_A); return; }
  const onBall = (y, R, tall) => r => { const u = r() * 2 - 1, a = r() * 2 * PI, c = Math.sqrt(1 - u * u), d = .72 + .28 * Math.sqrt(r()); return [[R * d * c * cos(a), y + R * tall * d * u, R * d * c * sin(a)], [c * cos(a), u * .8 + .2, c * sin(a)], (1 - d) * 2.4]; };
  for (const [r, m] of [[.205, BUSH], [.245, SPRAY], [.275, SPRAY]]) lump(k, 0, .60, 0, r, .97, 1, m === BUSH ? '#5c8a3c' : '#7ba34c', m, A, 9, 6); for (const [r, m] of [[.155, BUSH], [.18, SPRAY]]) lump(k, 0, .755, 0, r, 2.6, 5, m === BUSH ? '#4b7a40' : '#5f8c48', m, NOT_A, 9, 7); leaves(k, 90, 11, onBall(.60, .29, .95), .062, [30, 50, 22], [122, 164, 72], LEAVES + A);
  leaves(k, 70, 13, r => { const h = r(), a = r() * 2 * PI, R = .23 * (1 - h) ** .8 + .02; return [[R * cos(a), .40 + .86 * h, R * sin(a)], [cos(a), .35, sin(a)], .3 * r()]; }, .050, [26, 48, 26], [86, 128, 62], LEAVES + NOT_A);
  leaves(k, 24, 17, onBall(.63, .315, .95), .056, [205, 205, 205], [255, 255, 255], BLOOM + A); leaves(k, 34, 37, r => { const a = r() * 2 * PI, d = .15 + .09 * r(); return [[d * cos(a), .47 - .9 * (d - .15) + .05 * r(), d * sin(a)], [cos(a), .9, sin(a)], .1 * r()]; }, .056, [205, 205, 205], [255, 255, 255], BLOOM + B); leaves(k, 26, 19, r => { const a = r() * 2 * PI; return [[.21 * cos(a), .37 - .10 * r(), .21 * sin(a)], [cos(a), .3, sin(a)], .1]; }, .08, [48, 78, 36], [128, 170, 92], LEAVES + C);
}
/** Low shrubs and flowers in the front yard, 1.25 m along the wall and 0.6 m deep. */
function bed(k, fine) {
  if (!fine) { for (let q = 0; q < 4; q++) lump(k, .02 * q, .18, -.47 + q * .31, .22, .9 + .25 * (q % 2), q, q % 2 ? '#557f38' : '#46703a', LEAVES, 0, 6, 3); return; } k.box(-.32, .32, 0, .05, -.625, .625, '#2b1e14', MATT, 'yzZ');
  for (let q = 0; q < 4; q++) for (const [r, m] of [[.195, BUSH], [.24, SPRAY]]) lump(k, .02 * q, .14, -.47 + q * .31, r, .95 + .28 * (q % 2), q, m === BUSH ? '#5a853a' : '#769d48', m, 0, 7, 4); leaves(k, 80, 23, r => { const q = Math.floor(r() * 3.999), u = r(), a = r() * 2 * PI, c = Math.sqrt(1 - u * u), d = .75 + .3 * r(), R = .25; return [[.02 * q + R * d * c * cos(a), .06 + R * (1.1 + .3 * (q % 2)) * d * u + .03, -.47 + q * .31 + R * d * c * sin(a)], [c * cos(a), u + .1, c * sin(a)], (1.05 - d) * 2]; }, .060, [30, 50, 22], [118, 160, 74], LEAVES);
  leaves(k, 56, 29, r => { const q = Math.floor(r() * 3.999), a = r() * 2 * PI, u = .35 + .65 * r(), c = Math.sqrt(1 - u * u), R = .262; return [[.02 * q + R * c * cos(a), .14 + R * (.95 + .28 * (q % 2)) * u, -.47 + q * .31 + R * c * sin(a)], [c * cos(a), u, c * sin(a)], .1 * r()]; }, .058, [205, 205, 205], [255, 255, 255], BLOOM + A);
}
/** Ivy on the wall, 2 m wide and 3 m high: a dark ragged cover, and close by leaves before it. `size` stretches it. */
function ivy(k, fine) {
  const W = 1.0, H = 3; k.face([[.03, 0, W], [.03, 0, -W], [.03, H, -W], [.03, H, W]], fine ? '#22381a' : '#3f6a2e', IVY); k.face([[.07, .05, W * .9], [.07, .05, -W * .9], [.07, H * .93, -W * .9], [.07, H * .93, W * .9]], fine ? '#335324' : '#4d7c38', IVY);
  if (fine) leaves(k, 420, 31, r => { let y, z, q = 0; do { y = r() ** 1.15; z = r() * 2 - 1; } while (abs(z) > 1.02 - .55 * y + .16 * sin(y * 17) * (z > 0 ? 1 : -.7) && q++ < 6); return [[.05 + .08 * r(), y * H, z * W], [1, .30, z * .2], .5 * r()]; }, .15, [36, 62, 26], [104, 148, 62], LEAVES);
}
/** Stone, brick or concrete on the ground between the wall and the sidewalk. One metre by one, stretched. */
function paving(k) { k.box(0, 1, 0, .035, -.5, .5, WHITE, PAVE, 'yx'); }

const free = null;
/** Joined to KINDS in front-shapes.js, where near, far, size and hold are explained. `both`: seen from both sides. `flat`: throws no shadow of its own, because facade.js draws one there or it would not be seen. `parts`: more shapes with their own way to stretch. */
/** The front porch of a wooden house, 2 m deep and 6 m wide: a floor two steps up, posts, a railing, and a sloping roof. The steps are at the end of positive z. */
function porch(k, fine) {
  const D = 2, Z = 3, F = .30, W = '#f2f2f0', T = TONE, roof = '#6a6967', gate = Z - 1.62, post = (x, z) => { k.box(x - .065, x + .065, F, 2.62, z - .065, z + .065, W, T, 'yY'); if (fine) { k.box(x - .09, x + .09, F, F + .16, z - .09, z + .09, W, T, 'y'); k.box(x - .09, x + .09, 2.50, 2.62, z - .09, z + .09, W, T, 'Y'); } };
  k.box(0, D, 0, F - .05, -Z, Z, '#8d8a84', T, 'xy'); k.box(0, D + .05, F - .05, F, -Z - .03, Z + .03, '#b9b5ac', T, 'x'); k.box(D, D + .34, 0, .15, gate + .1, Z - .1, '#a9a59c', T, 'xy');
  for (const z of [-Z + .08, gate, Z - .08]) post(D - .08, z); if (fine) post(D - .08, (gate - Z) / 2 + .04);
  k.box(D - .16, D, 2.62, 2.84, -Z, Z, W, T); for (const z of [-Z, Z - .12]) k.box(0, D - .16, 2.62, 2.84, z, z + .12, W, T, 'xX');   // the beam on the posts
  const e = D + .28, o = Z + .2; k.face([[0, 3.42, o], [e, 2.90, o], [e, 2.90, -o], [0, 3.42, -o]], roof, MATT, [0, 0, 0]); k.face([[0, 2.83, -o], [e, 2.83, -o], [e, 2.83, o], [0, 2.83, o]], '#d8d8d4', T, [0, 9, 0]); k.face([[e, 2.83, o], [e, 2.83, -o], [e, 2.90, -o], [e, 2.90, o]], W, T, [0, 2.8, 0]);
  for (const z of [-o, o]) { const p = [[0, 2.83, z], [e, 2.83, z], [e, 2.90, z], [0, 3.42, z]]; k.face(z > 0 ? p : p.reverse(), W, T, [0, 3, 0]); }
  const rail = (a, b) => { k.sheet([a, b, [b[0], 1.16, b[2]], [a[0], 1.16, a[2]]], '#ffffff', BARS); if (fine) for (const y of [F + .09, 1.13]) k.box(Math.min(a[0], b[0]) - .025, Math.max(a[0], b[0]) + .025, y, y + .06, Math.min(a[2], b[2]) - .025, Math.max(a[2], b[2]) + .025, W, T); };
  rail([D - .08, F + .1, gate - .06], [D - .08, F + .1, -Z + .14]); for (const z of [-Z + .08, Z - .08]) rail([.05, F + .1, z], [D - .14, F + .1, z]);
}

export const ROWHOUSE = [
  { name: 'iron stoop', draw: ironStoop, near: 38, far: 430, size: [DEEP, 1, 1], hold: { x: free }, foot: [0, 1, 1, .6], long: true, tall: 3, ground: true },
  { name: 'stone stoop', draw: stoneStoop, near: 38, far: 430, size: [DEEP, 1, 1], hold: { x: free }, foot: [0, 1, 1.04, .6], long: true, tall: 3, ground: true },
  { name: 'side stoop', draw: sideStoop, near: 46, far: 400, foot: [0, 1.3, 1, .5], mirror: true, tall: 3, ground: true },
  { name: 'door with pediment', draw: pedimentDoor, parts: [[leafs(false), { y: free, z: free }]], near: 44, far: 210, size: [1, HIGH, 1.3], hold: { y: [0, HIGH], z: [-HALF, HALF] }, tall: 3 },
  { name: 'door with beam', draw: beamDoor, parts: [[leafs(false), { y: free, z: free }]], near: 44, far: 210, size: [1, HIGH, 1.3], hold: { y: [0, HIGH], z: [-HALF, HALF] }, tall: 3 },
  { name: 'arched door', draw: archDoor, parts: [[(k, fine) => { leafs(true)(k, fine); fan(k, fine); }, { y: free, z: free }]], near: 44, far: 210, size: [1, HIGH, 1.3], hold: { y: [0, HIGH], z: [-HALF, HALF] }, tall: 3 },
  { name: 'window stone', draw: surround, flat: true, near: 30, far: 78, size: [1, TALL, WIDE], hold: { y: [0, TALL], z: [-WIDE / 2, WIDE / 2] }, tall: 1 },
  { name: 'window gable', draw: gable, flat: true, near: 34, far: 78, size: [1, 1, WIDE], hold: { z: [-WIDE / 2, 0, WIDE / 2] } },
  { name: 'low arch', draw: low, flat: true, near: 30, far: 78, size: [1, 1, WIDE], hold: { z: free } },
  { name: 'round arch', draw: round, flat: true, near: 34, far: 78, size: [1, WIDE, WIDE], hold: { y: free, z: free } },
  { name: 'window bars', draw: guard, flat: true, near: 24, far: 78, size: [1, 1.2, WIDE], hold: { y: free, z: free } },
  { name: 'shutters', draw: shutters, flat: true, near: 32, far: 78, size: [1, TALL, WIDE], hold: { y: free, z: [-WIDE / 2, WIDE / 2] } },
  { name: 'window box', draw: windowBox, near: 26, far: 78, size: [1, 1, .92], hold: { z: free }, both: true },
  { name: 'bay', draw: bayFloor, near: 48, far: 420, size: [1, FLOOR, 3.6], hold: { y: free, z: free }, tall: 3 },
  { name: 'bay on the ground', draw: bayFoot, near: 40, far: 300, size: [1, 1, 3.6], hold: { z: free }, tall: 2 },
  { name: 'foot of a bay', draw: bayUnder, near: 60, far: 300, size: [1, 1, 3.6], hold: { z: free } },
  { name: 'top of a bay', draw: bayTop, near: 44, far: 420, size: [1, 1, 3.6], hold: { z: free } },
  { name: 'cornice', draw: cornice, flat: true, near: 40, far: 86, size: [1, 1, STEP], hold: { z: [-STEP / 2, 0, STEP / 2] } },
  { name: 'iron fence', draw: railings, near: 25, far: 170, size: [1, 1, 1.25], hold: { z: Array.from({ length: 21 }, (_, q) => q * .0625 - .625) }, ground: true },
  { name: 'pot', draw: pot, near: 24, far: 78, size: [1, 1, 1], hold: { x: free, y: free, z: free }, foot: [-.2, .2, .2, .5], both: true, ground: true },
  { name: 'flower bed', draw: bed, near: 24, far: 78, size: [1, 1, 1], hold: { x: free, y: free, z: free }, both: true, ground: true },
  { name: 'ivy', draw: ivy, near: 34, far: 240, size: [1, 3, 2], hold: { y: free, z: free }, both: true },
  { name: 'paving', draw: paving, flat: true, near: 0, far: 210, size: [1, 1, 1], hold: { x: free, z: free } },
  { name: 'porch', draw: porch, near: 46, far: 330, size: [2, 1, 6], hold: { x: [0, 2], z: [-3, 3] }, foot: [0, 1, 3, .55], long: true, mirror: true, both: true, tall: 3, ground: true },
];
