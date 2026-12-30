// The shapes of what sticks out of the fronts of buildings. front-places.js says where they go, fronts.js draws them.
//
// Metres. x points out of the wall, y up, z along the wall. A shape is built at a common size and stretched to fit its house: `hold` names the places, for each direction, that parts keep
// their distance to, so that a longer awning gets no thicker poles. Without `hold` a direction isn't stretched at all; what is drawn in loose() stretches evenly.
import { A, B, C, Corners, Kit, MADE, NOT_A, NOT_B, NOT_C, WHEN, ball, bar, tube } from './front-kit.js';
import { list } from './lists.js';
import { ROWHOUSE } from './rowhouse-shapes.js';
import { DECKS, SMALL } from './small-house-shapes.js';
import { HOUSE_KINDS } from './house-depth-shapes.js';

export { MADE, WHEN };
const { MATT, TONE, IRON, CLOTH, METAL, PLY, BAG, LEAF, LAMP, RIBS, BARS, GRATE, MARK } = MADE, { cos, sin, PI, max, abs } = Math, WHITE = '#ffffff';

function step(k, fine) {
  k.box(0, .82, 0, .15, -.75, .75, '#ececec', TONE, 'xy'); k.box(0, .46, .15, .30, -.75, .75, WHITE, TONE, 'xy');
  if (fine) for (const z of [-.70, .70]) { k.box(.76, .80, .15, 1.05, z - .02, z + .02, '#141516', IRON + A, 'y'); bar(k, [0, 1.18, z], [.80, 1.05, z], .04, '#141516', IRON + A); for (let x = .15; x < .75; x += .15) k.box(x - .008, x + .008, .3, 1.14, z - .008, z + .008, '#141516', IRON + A, 'yY'); }
}
/** A small roof of stone over a door, on two brackets; stretched outwards it is a porch roof. */
function hood(k, fine) {
  k.box(0, .42, .20, .30, -.98, .98, WHITE, TONE, 'x'); k.box(0, .34, .08, .20, -.90, .90, '#dcdcdc', TONE, 'xY'); if (!fine) return; k.box(0, .47, .30, .335, -1.03, 1.03, '#f4f4f4', TONE, 'x');
  for (const z of [-.80, .80]) k.loft([[[0, -.42], [.07, -.42]], [[0, -.2], [.15, -.2]], [[0, .08], [.30, .08]]].map(([a, b]) => [[a[0], a[1], z - .08], [b[0], b[1], z - .08], [b[0], b[1], z + .08], [a[0], a[1], z + .08]]), '#e4e4e4', TONE, 'a', false, [.05, 0, z]);
}
function awning(k, fine) {   // 5 m wide, a metre out
  const Z = 2.5, O = 1.05, H = -.58, V = -.80, cloth = (p, c = WHITE) => { k.face(p, c, CLOTH, [0, -1.2, 0]); k.face([...p].reverse(), '#8a8a8a', CLOTH, [0, 9, 0]); };
  k.face([[0, 0, Z], [O, H, Z], [O, H, -Z], [0, 0, -Z]], WHITE, CLOTH, [0, -2, 0]); k.face([[0, -.012, -Z], [O, H - .012, -Z], [O, H - .012, Z], [0, -.012, Z]], '#6e6e6e', CLOTH, [.5, 5, 0]);
  if (fine) { const n = 20; for (let q = 0; q < n; q++) { const a = -Z + 2 * Z * q / n, b = a + 2 * Z / n, m = (a + b) / 2, p = [[O, H, a], [O, V + .035, a], [O, V, m], [O, V + .035, b], [O, H, b]]; k.sheet(p.reverse(), '#e4e4e4', CLOTH); } } else k.sheet([[O, V + .015, Z], [O, V + .015, -Z], [O, H, -Z], [O, H, Z]], '#e4e4e4', CLOTH);
  for (const z of [-Z, Z]) { k.sheet([[0, 0, z], [O, H, z], [0, H, z]], '#d0d0d0', CLOTH); if (fine) { bar(k, [.02, V, z * .985], [O - .02, H - .03, z * .985], .025, '#b9bcbe', METAL); bar(k, [.02, -.05, z * .985], [O - .02, H - .02, z * .985], .025, '#b9bcbe', METAL); } } if (fine) { k.box(O - .035, O - .01, H - .035, H - .01, -Z, Z, '#b9bcbe', METAL, 'zZ'); k.box(0, .05, -.03, .02, -Z, Z, '#77797a', METAL, 'x'); }
}
/** A canopy from the door to the curb, on brass poles. */
function canopy(k, fine) {
  const D = 4, Z = 1.25, n = fine ? 8 : 4, arch = Array.from({ length: n + 1 }, (_, i) => { const a = i / n * PI; return [3.05 + .36 * sin(a), Z * cos(a)]; }), low = 2.72;
  for (let i = 0; i < n; i++) { const [a, z] = arch[i], [b, w] = arch[i + 1]; k.face([[0, a, z], [D, a, z], [D, b, w], [0, b, w]], WHITE, CLOTH, [2, 2, 0]); k.face([[0, a - .02, z], [D, a - .02, z], [D, b - .02, w], [0, b - .02, w]], '#7a7a7a', CLOTH, [2, 9, 0]); }
  k.face([[D, 3.05, -Z], ...[...arch].reverse().map(([y, z]) => [D, y, z])], '#f0f0f0', CLOTH, [0, 3, 0]); for (const z of [-Z, Z]) k.sheet([[0, low, z], [D, low, z], [D, 3.05, z], [0, 3.05, z]], '#eeeeee', CLOTH); k.sheet([[D, low, Z], [D, low, -Z], [D, 3.05, -Z], [D, 3.05, Z]], '#eeeeee', CLOTH);
  for (const z of [-Z, Z]) { k.box(0, D + .012, low, low + .035, z - .012, z + .012, '#cfc4a0', MATT, 'x'); if (!fine) { k.box(D - .16, D - .11, 0, low, z - .025 - Math.sign(z) * .05, z + .025 - Math.sign(z) * .05, '#a3813a', METAL + NOT_A, 'yY'); continue; } const c = z - Math.sign(z) * .06; k.turned(D - .14, c, [[.075, 0], [.075, .04], [.028, .07], [.028, low + .2]], 8, '#b08d3f', METAL + NOT_A); }
  k.box(D, D + .012, low, low + .035, -Z, Z, '#cfc4a0', MATT, 'x'); if (fine) for (const x of [.6, D - .6]) k.face([[x - .12, 3.0, -.12], [x + .12, 3.0, -.12], [x + .12, 3.0, .12], [x - .12, 3.0, .12]], '#ffe2b0', LAMP, [x, 4, 0]);
}
/** One bay of a sidewalk shed: steel posts, a deck, and painted boards round its edge. */
function shed(k, fine) {   // 4 m deep, 2.44 m wide
  const D = 4, Z = 1.22, H = 2.75, S = '#8b8f90', T = H + .26, P = T + 1.08;
  k.box(0, D, H + .16, T, -Z, Z, '#6d5a3f', MATT, 'zZy'); k.face([[0, H + .155, -Z], [D, H + .155, -Z], [D, H + .155, Z], [0, H + .155, Z]], '#4b4234', MATT, [2, 9, 0]);
  k.box(D - .02, D + .03, H + .02, P, -Z, Z, WHITE, PLY, 'zZ'); for (const z of [-Z, Z]) k.box(0, D, H + .02, P, z - .02, z + .02, WHITE, PLY + (z < 0 ? B : C), 'y');
  for (const x of [.22, D - .14]) { k.box(x - .045, x + .045, 0, H, -Z - .045, -Z + .045, S, METAL, 'yY'); k.box(x - .16, x + .16, 0, .05, -Z - .16, -Z + .16, '#5d4c36', MATT, 'y'); k.box(x - .05, x + .05, H, H + .16, -Z, Z, S, METAL, 'zZY'); }
  if (!fine) return;
  for (const z of [-Z, -.41, .41]) k.box(0, D, H + .02, H + .16, z - .035, z + .035, '#7f8385', METAL, 'xXY');
  for (const x of [.22, D - .14]) { bar(k, [x, H - .75, -Z], [x, H, -Z + .75], .04, S, METAL); bar(k, [x, H - .75, Z], [x, H, Z - .75], .04, S, METAL); } bar(k, [.22, H - .8, -Z], [1.02, H, -Z], .04, S, METAL); bar(k, [D - .14, H - .8, -Z], [D - .94, H, -Z], .04, S, METAL);
  bar(k, [.22, .25, -Z], [.22, H - .3, Z], .035, S, METAL + A); bar(k, [.22, H - .3, -Z], [.22, .25, Z], .035, S, METAL + A);   // braces against the wall in every other bay
  k.box(D - .02, D + .055, P - .05, P, -Z, Z, WHITE, PLY, 'zZ'); k.box(D + .03, D + .05, T - .12, T - .07, -Z, Z, '#cfd0cc', MATT, 'zZ'); for (const z of [-.61, .61]) k.box(D - .10, D - .02, T, P - .05, z - .04, z + .04, '#8a744f', MATT, 'yX');
  k.box(D * .5 - .07, D * .5 + .07, H - .04, H + .08, -.08, .08, '#2a2c2d', MATT); k.box(D * .5 - .055, D * .5 + .055, H - .12, H - .04, -.055, .055, '#fff0d0', LAMP, 'Y');
}
/** A floor of a fire escape: the platform, its railing, and the stairs to the next. Unstretched, floors are 3.1 m high and two bays 5.4 m wide. */
const ESC = { D: .92, Z: 2.7, H: 3.1 };
function escape(k, fine) {
  const { D, Z } = ESC, z0 = -Z + .12, z1 = Z - .12, T = [WHITE, IRON];
  k.box(.02, D, -.03, 0, z0, z1, WHITE, GRATE, 'xXzZ'); k.box(D - .02, D + .02, -.07, .01, z0, z1, ...T, 'zZ'); for (const z of [z0, z1]) k.box(0, D, -.07, .01, z - .02, z + .02, ...T, 'xX');
  const railing = y => { k.box(D - .012, D + .012, y, y + .03, z0, z1, ...T, 'zZ'); for (const z of [z0, z1]) k.box(0, D, y, y + .03, z - .012, z + .012, ...T, 'xX'); };
  railing(.90); if (!fine) { k.sheet([[D, 0, z1], [D, 0, z0], [D, .9, z0], [D, .9, z1]], WHITE, BARS); for (const z of [z0, z1]) k.sheet([[0, 0, z], [D, 0, z], [D, .9, z], [0, .9, z]], WHITE, BARS); return; }
  railing(.45); for (const z of [z0, 0, z1]) { k.box(D - .02, D + .02, 0, .96, z - .02, z + .02, ...T, 'y'); bar(k, [.0, -.55, z], [D * .85, -.05, z], .035, ...T); }
}
function escapeLoose(k, fine) {   // the railing's bars, and the stairs
  const { D, Z, H } = ESC, T = [WHITE, IRON]; if (fine) { for (let i = 1; i < 36; i++) { const z = -Z + .12 + i * (2 * Z - .24) / 36; k.box(D - .008, D + .008, .0, .90, z - .008, z + .008, ...T, 'yY'); } }
  const a = [-Z + 1.0, 0], b = [Z - 1.0, H], n = fine ? 10 : 0, X = [.22, .74]; for (const x of X) bar(k, [x, a[1], a[0]], [x, b[1], b[0]], .02, WHITE, IRON + NOT_A, .13); for (let i = 1; i < n; i++) { const t = i / n, z = a[0] + (b[0] - a[0]) * t, y = H * t; k.box(X[0], X[1], y - .012, y + .012, z - .10, z + .10, WHITE, IRON + NOT_A, 'xX'); }
  if (!fine) k.sheet([[.48, a[1] - .1, a[0]], [.48, b[1] - .1, b[0]], [.48, b[1] + .1, b[0]], [.48, a[1] + .1, a[0]]], WHITE, BARS + NOT_A);
}
function ladder(k, fine) { for (const z of [-.2, .2]) k.box(.80, .83, -2.0, .9, z - .015, z + .015, WHITE, IRON); if (fine) for (let y = -1.9; y < .1; y += .3) k.box(.80, .82, y, y + .02, -.2, .2, WHITE, IRON, 'zZ'); else k.sheet([[.81, -2, .2], [.81, -2, -.2], [.81, 0, -.2], [.81, 0, .2]], WHITE, BARS); }
/** A sign that sticks out over the sidewalk, without words. */
function blade(k, fine) {
  k.box(.18, .92, 0, .74, -.05, .05, WHITE, TONE); for (const z of [-.056, .056]) { const s = Math.sign(z), at = (d, c, made, ...p) => k.face(p.map(([x, y]) => [x, y, z + s * d]), c, made, [.55, .37, 0]), pale = '#e9e4d6';   // a frame, and some shapes in it
    at(0, pale, MARK + A, [.24, .06], [.86, .06], [.86, .20], [.24, .20]); at(0, pale, MARK + B, [.55, .27], [.72, .45], [.55, .63], [.38, .45]); at(0, pale, MARK + NOT_B, [.30, .32], [.80, .32], [.80, .40], [.30, .40]); if (fine) at(0, pale, MARK + NOT_B, [.30, .48], [.66, .48], [.66, .56], [.30, .56]); }
  k.box(0, 1.0, .79, .83, -.02, .02, '#1a1b1c', IRON, 'x'); if (!fine) return; k.box(0, .025, .55, 1.0, -.05, .05, '#1a1b1c', IRON, 'x'); for (const x of [.28, .82]) k.box(x - .01, x + .01, .74, .79, -.01, .01, '#1a1b1c', IRON, 'yY'); bar(k, [0, .98, 0], [.7, .82, 0], .02, '#1a1b1c', IRON);
}
/** The box a shop's shutter rolls into, and the rails at the sides. */
function housing(k, fine) { const Z = 2.4; k.box(0, .27, -.30, .04, -Z, Z, WHITE, RIBS, 'x'); for (const z of [-Z + .04, Z - .04]) k.box(0, .07, -3.3, -.30, z - .04, z + .04, '#d0d0d0', TONE, 'xyY'); if (fine) k.box(.05, .09, -.38, -.30, -Z + .08, Z - .08, '#8d8d8d', TONE, 'zZY'); }
function pipe(k, fine) {   // where the fire brigade's hoses connect
  const n = fine ? 10 : 6; k.turned(.26, 0, [[.05, 0], [.05, .48]], n, '#6e6e6e', METAL); tube(k, [[.0, .50, 0], [.28, .50, 0]], .055, n, WHITE, METAL, 1); for (const s of [-1, 1]) { tube(k, [[.24, .50, 0], [.34, .52, s * .13], [.44, .52, s * .16]], [.06, .065, .07], n, WHITE, METAL); if (fine) { tube(k, [[.44, .52, s * .16], [.50, .52, s * .17]], .078, n, '#d8c27a', METAL, 1); } } k.box(0, .012, .72, .92, -.13, .13, '#8f1d18', MATT + A, 'x');
}
function cooler(k, fine) {   // the wall's own drawing of it is .24 m deep, seen from the front
  k.box(0, .52, 0, .42, -.32, .32, WHITE, TONE, 'x'); if (!fine) return; k.face([[.523, .05, .29], [.523, .05, -.29], [.523, .37, -.29], [.523, .37, .29]], '#77776f', RIBS); for (const z of [-.323, .323]) k.face([[.18, .10, z], [.46, .10, z], [.46, .32, z], [.18, .32, z]], '#77776f', RIBS, [.3, .2, 0]); for (const z of [-.24, .24]) bar(k, [.22, -.24, z], [.48, 0, z], .025, '#55585a', METAL);
}
function plant(k, fine) {
  k.loft([[-.19, 0], [-.25, .46]].map(([r, y]) => [[-r, y, -r], [r, y, -r], [r, y, r], [-r, y, r]]), WHITE, TONE, '', false, [0, .2, 0]); k.box(-.27, .27, .42, .48, -.27, .27, '#f2f2f2', TONE, 'y'); k.face([[-.22, .485, .22], [.22, .485, .22], [.22, .485, -.22], [-.22, .485, -.22]], '#241a12', MATT);
  const lump = (x, y, z, r, tall, seed, c, when) => { const n = fine ? 6 : 3, m = fine ? 10 : 6, w = (i, j) => 1 + (fine ? .22 : .1) * (sin(i * 12.9 + (j % m) * 78.2 + seed) * 43758.5 % 1); k.loft(Array.from({ length: n + 1 }, (_, i) => { const a = (i / n - .5) * PI; return Array.from({ length: m }, (_, j) => { const q = r * max(.02, cos(a)) * w(i, j), b = -j / m * 2 * PI; return [x + q * cos(b), y + r * tall * sin(a) * w(i + 9, j), z + q * sin(b)]; }); }), c, LEAF + when); };
  lump(0, .82, 0, .34, 1.02, 1, '#3f6330', A); lump(0, 1.02, 0, .24, 2.1, 5, '#2f5130', NOT_A); if (fine) { lump(.13, .62, .13, .15, .8, 3, '#5f7f3c', NOT_A); lump(-.14, .60, -.1, .14, .8, 7, '#a8485a', NOT_A); }
}
function bags(k, fine) {   // a heap of filled bags, tied at the top
  const one = (x, z, r, tall, lean, seed, when = 0) => { const n = fine ? 7 : 4, m = fine ? 12 : 6, w = (i, j) => 1 + .10 * sin(j / m * 2 * PI * 3 + seed + i) + .05 * sin(j / m * 2 * PI * 5 + seed * 3 + i * 2), line = [[.62, 0], [.96, .13], [1.05, .32], [.95, .55], [.66, .76], [.26, .88], [.10, .94], [.17, 1]], pick = i => line[Math.round(i / n * 7)]; k.loft(Array.from({ length: n + 1 }, (_, i) => { const [q, y] = pick(i); return Array.from({ length: m }, (_, j) => { const b = -j / m * 2 * PI, g = r * q * w(i, j); return [x + g * cos(b) + lean * y, tall * y, z + g * sin(b)]; }); }), WHITE, BAG + when, 'b'); };
  one(0, 0, .36, .74, .05, 1); one(.05, .66, .33, .66, -.08, 2); one(-.10, -.60, .31, .60, .10, 3, A); one(-.42, .28, .28, .55, .05, 4, B); if (fine) one(.40, .30, .22, .40, .02, 5, C);
  if (fine) { k.put(.42, 0, -.35, .4, () => { for (let q = 0; q < 4; q++) k.box(-.20, .20, .02 + q * .06, .07 + q * .06, -.3 + q * .02, .3 - q * .015, q % 2 ? '#8a6a45' : '#9b7a52', MATT + NOT_C, 'y'); }); }   // flattened boxes
}
function bin(k, fine) {   // a bin on two wheels
  const s = (x, y, z) => [[-x, y, -z], [x, y, -z], [x, y, z], [-x, y, z]]; k.loft([s(.21, .06, .20), s(.27, .92, .26)], WHITE, TONE, '', false, [0, .5, 0]); k.loft([s(.30, .92, .28), s(.31, .97, .29), s(.24, 1.04, .24)], '#e2e2e2', TONE, 'b', false, [0, .9, 0]); if (!fine) return; k.box(-.36, -.30, .90, .94, -.22, .22, WHITE, TONE); for (const z of [-.24, .24]) { for (const e of [-1, 1]) tube(k, [[-.22, .11, z - e * .03], [-.22, .11, z + e * .03]], .11, 10, '#101011', MATT, 1); } k.face([[.265, .55, .10], [.265, .55, -.10], [.276, .72, -.10], [.276, .72, .10]], '#c9cccb', MATT, [0, .6, 0]);
}
function hatch(k) { for (const z of [-.72, .02]) k.box(-.62, .62, 0, .022, z, z + .70, WHITE, GRATE, 'y'); for (const z of [-.12, .12]) k.box(-.1, .1, .022, .034, z - .015, z + .015, '#3a3c3d', METAL, 'y'); }
function table(k, fine) {   // two chairs at a small round table
  const n = fine ? 14 : 8; k.turned(0, 0, [[.31, .72], [.31, .745]], n, '#c9c6bd', METAL, 'ab'); if (fine) { k.turned(0, 0, [[.20, 0], [.18, .02], [.022, .05], [.022, .72]], 8, '#1a1b1c', IRON); } else k.box(-.03, .03, 0, .72, -.03, .03, '#1a1b1c', IRON, 'yY');
  for (const s of [-1, 1]) k.put(0, 0, s * .56, s > 0 ? PI / 2 : -PI / 2, () => { k.box(-.19, .19, .43, .46, -.19, .19, WHITE, TONE); k.box(-.21, -.18, .60, .84, -.18, .18, WHITE, TONE); for (const z of [-.17, .17]) { k.box(-.20, -.175, 0, .84, z - .012, z + .012, '#cfcfcf', TONE, 'y'); k.box(.165, .19, 0, .44, z - .012, z + .012, '#cfcfcf', TONE, 'yY'); } });
}

/** By their number in front-places.js. near, far: metres to which the detailed and the cheap shape are drawn; size, hold: see above; both: seen from both sides; foot: the dark spot under it, from x to x and half its width along the wall, and how dark; mirror: drawn both ways round. */
export const KINDS = [
  { name: 'step', draw: step, near: 38, far: 190 },
  { name: 'hood', draw: hood, near: 40, far: 230, size: [1, 1, 1], hold: { x: null }, tall: 1 },
  { name: 'awning', draw: awning, near: 60, far: 430, size: [1, 1, 5], hold: { z: null }, cast: true },
  { name: 'canopy', draw: canopy, near: 75, far: 430, size: [4, 1, 1], hold: { x: [0, 4] }, tall: 3 },
  { name: 'shed', draw: shed, near: 80, far: 620, size: [4, 1, 2.44], hold: { x: [0, 2, 4], z: [-1.22, 0, 1.22] }, foot: [0, 1, 1.22, .5], long: true, tall: 4 },
  { name: 'fire escape', draw: escape, loose: escapeLoose, near: 62, far: 320, size: [1, 3.1, 5.4], hold: { y: [0], z: [-2.7, 0, 2.7] }, mirror: true, tall: 3 },
  { name: 'ladder', draw: ladder, near: 40, far: 160 },
  { name: 'blade sign', draw: blade, near: 45, far: 260 },
  { name: 'shutter box', draw: housing, near: 34, far: 160, size: [1, 1, 4.8], hold: { z: [-2.4, 2.4] } },
  { name: 'hose pipe', draw: pipe, near: 24, far: 70 },
  { name: 'air conditioner', draw: cooler, near: 34, far: 130 },
  { name: 'plant', draw: plant, near: 34, far: 170, size: [1, 1, 1], hold: { x: null, y: null }, foot: [-.3, .3, .3, .5] },
  { name: 'bags', draw: bags, near: 38, far: 210, size: [1, 1, 1], hold: { x: null, y: null, z: null }, foot: [-.5, .4, .9, .6] },
  { name: 'bin', draw: bin, near: 34, far: 180, foot: [-.3, .3, .28, .5] },
  { name: 'cellar doors', draw: hatch, near: 0, far: 75 },
  { name: 'table', draw: table, near: 36, far: 170, foot: [-.4, .4, .8, .35] },
  ...ROWHOUSE, ...SMALL, ...HOUSE_KINDS, ...DECKS,
];

/** The detailed or cheap shape of a kind: corners with, besides their place, how far each moves when the thing is stretched (`pull`). `plain` are the same corners before that, for Corners in front-kit.js. */
export function shape(q, fine) {
  const { draw, loose, parts: more = [], size = [1, 1, 1], hold = {} } = KINDS[q], even = Object.fromEntries(Object.keys(hold).map(d => [d, null])), make = (draw, hold) => {
    const k = new Kit(); draw(k, fine); const s = k.done(40), p = s.position.array, whole = p.slice(), pull = new Float32Array(p.length);
    for (let i = 0; i < p.length; i += 3) for (let d = 0; d < 3; d++) { const h = hold['xyz'[d]]; if (h === undefined) continue; const at = h ? h.reduce((a, b) => abs(b - p[i + d]) < abs(a - p[i + d]) ? b : a) : p[i + d]; pull[i + d] = at / size[d]; p[i + d] -= at; }
    return { p, whole, pull, n: s.normal.array, t: s.tint.array, i: s.index.array };
  }, parts = [make(draw, hold), ...loose ? [make(loose, even)] : [], ...more.map(([draw, hold]) => make(draw, hold))], join = key => { const a = parts.map(v => v[key]), out = new a[0].constructor(a.reduce((n, v) => n + v.length, 0)); let at = 0; for (const v of a) { out.set(v, at); at += v.length; } return out; }, index = []; let from = 0; for (const v of parts) { for (const i of v.i) index.push(i + from); from += v.p.length / 3; }
  const n = join('n'), t = join('t'); return { position: list(join('p')), pull: list(join('pull')), normal: list(n, 3, true), tint: list(t, 4, true), index: list(new Uint16Array(index), 1), plain: { p: join('whole'), n, t, i: index } };
}
/** The same with dark corners, where the shape itself, the wall or the ground keep the light of the sky away. */
export function front(q, fine) {
  const { plain, ...s } = shape(q, fine), { ground, foot, name } = KINDS[q]; new Corners(plain, { ground: ground || foot, wall: !['iron fence', 'pot', 'flower bed', 'bags', 'bin', 'table', 'plant'].includes(name) }).step(Infinity); return s;
}
