// The shapes of what sticks out of the fronts of buildings. front-places.js says where they go, fronts.js draws them.
//
// Metres. x points out of the wall, y up, z along the wall. A shape is built at a common size and stretched to fit its house: `hold` names the places, for each direction, that parts keep
// their distance to, so that a longer awning gets no thicker poles. Without `hold` a direction isn't stretched at all; what is drawn in loose() stretches evenly.
import * as THREE from 'three';
import { Kit } from './thing-shapes.js';

/** What a face is made of; the shader in fronts.js looks at this. TONE and what follows it have the colour of their own thing. */
export const MADE = { MATT: 0, TONE: 1, IRON: 2, CLOTH: 3, METAL: 4, PLY: 5, BAG: 6, LEAF: 7, LAMP: 8, GLASS: 9, RIBS: 10, BARS: 11, GRATE: 12, MARK: 13 }, WHEN = 16;   // + WHEN * g: only on some, by the bits of the thing's own number: 1 if the first is set, 2 if not, 3 and 4 the second, 5 and 6 the third
const { MATT, TONE, IRON, CLOTH, METAL, PLY, BAG, LEAF, LAMP, GLASS, RIBS, BARS, GRATE, MARK } = MADE, [A, NOT_A, B, NOT_B, C, NOT_C] = [1, 2, 3, 4, 5, 6].map(g => g * WHEN), { cos, sin, PI, max, min, abs, hypot } = Math, WHITE = '#ffffff', DARK = '#17181a';

/** A straight bar between two places, square or flat. */
function bar(k, a, b, wide, colour, made, thick = wide, sides = '') {
  const d = b.map((v, i) => v - a[i]), l = hypot(...d), t = d.map(v => v / l), s = abs(t[1]) > .95 ? [0, 0, 1] : (h => [t[2] / h, 0, -t[0] / h])(hypot(t[0], t[2])), u = [s[1] * t[2] - s[2] * t[1], s[2] * t[0] - s[0] * t[2], s[0] * t[1] - s[1] * t[0]], at = (p, i, j) => p.map((v, q) => v + s[q] * i * wide / 2 + u[q] * j * thick / 2), core = a.map((v, i) => (v + b[i]) / 2);
  const f = [[-1, -1], [1, -1], [1, 1], [-1, 1]]; for (let i = 0; i < 4; i++) { const p = f[i], q = f[(i + 1) % 4]; k.face([at(a, ...p), at(a, ...q), at(b, ...q), at(b, ...p)], colour, made, core); } if (sides.includes('a')) k.face(f.map(p => at(a, ...p)), colour, made, core); if (sides.includes('b')) k.face(f.map(p => at(b, ...p)), colour, made, core);
}
/** A round pipe along a path; `r` is one radius, or one for each point. */
function tube(k, path, r, n, colour, made, lid) {
  const rings = path.map((p, i) => { const a = path[max(0, i - 1)], b = path[min(path.length - 1, i + 1)], l = hypot(b[0] - a[0], b[2] - a[2]) || 1, s = [(b[2] - a[2]) / l, 0, (a[0] - b[0]) / l], R = r[i] ?? r; return Array.from({ length: n }, (_, q) => { const w = q / n * 2 * PI; return [p[0] + s[0] * R * cos(w), p[1] + R * sin(w), p[2] + s[2] * R * cos(w)]; }); });
  for (let i = 1; i < rings.length; i++) for (let q = 0; q < n; q++) { const e = (q + 1) % n; k.face([rings[i - 1][q], rings[i - 1][e], rings[i][e], rings[i][q]], colour, made, path[i].map((v, d) => (v + path[i - 1][d]) / 2)); } if (lid) k.face(rings.at(-1), colour, made, path[0]);
}
const ball = (k, x, y, z, r, n, colour, made, flat = 1) => k.turned(x, z, Array.from({ length: n + 1 }, (_, i) => { const a = (i / n - .5) * PI; return [max(.002, r * cos(a)), y + r * flat * sin(a)]; }), n * 2, colour, made);

const UP = 2.2, STEPS = 11, LAND = .95;   // the parlour floor of facade.js
/** Steps up to the parlour floor between two low walls, with an iron railing or a heavy one of stone. */
function stoop(k, fine) {
  const D = 3.7, rise = UP / STEPS, n = fine ? STEPS : 4, W = .74, O = .95, y = i => UP * i / n, x = i => D - (D - LAND) * i / (n - 1);
  for (let i = 0; i < n; i++) { const a = x(i), b = i === n - 1 ? 0 : x(i + 1), h = y(i + 1); k.face([[a, y(i), W], [a, y(i), -W], [a, h, -W], [a, h, W]], fine ? '#c9c9c9' : '#b5b5b5', TONE); k.face([[b, h, W], [a + (fine ? .025 : 0), h, W], [a + (fine ? .025 : 0), h, -W], [b, h, -W]], WHITE, TONE); if (fine) k.face([[a + .025, h - .045, W], [a + .025, h - .045, -W], [a + .025, h, -W], [a + .025, h, W]], '#efefef', TONE); }
  const line = x => x < LAND ? UP : UP * (D - x) / (D - LAND) + rise * .5;
  k.both(() => {
    const top = (lift, out = 0) => [[0, UP + lift], [LAND, UP + lift], [D + out, rise * .6 + lift]], side = (z, lift, to, colour, made) => { const t = top(lift, to); k.face([[0, 0, z], [D + to, 0, z], [D + to, t[2][1], z], [LAND, t[1][1], z], [0, t[0][1], z]], colour, made, [1, .5, 0]); };
    for (const [when, lift] of [[A, .16], [NOT_A, .72]]) {   // the walls beside the steps
      side(O, lift, .05, '#dedede', TONE + when); const t = top(lift, .05), i = z => t.map(([x, y]) => [x, y, z]), a = i(W), b = i(O + .03); for (let q = 0; q < 2; q++) { k.face([a[q], a[q + 1], b[q + 1], b[q]], WHITE, TONE + when, [1.5, -9, .85]); k.face([[a[q][0], a[q][1] - lift - .3, W], a[q], a[q + 1], [a[q + 1][0], a[q + 1][1] - lift - .1, W]], '#d2d2d2', TONE + when, [1.5, 1, 3]); } k.face([[D + .05, 0, W], [D + .05, 0, O], b[2], a[2]], '#e6e6e6', TONE + when, [0, .3, .85]);
    }
    // Under the landing the door to the low floor.
    k.face([[.12, .05, O + .012], [.80, .05, O + .012], [.80, 1.75, O + .012], [.12, 1.75, O + .012]], '#0d0d0e', MATT, [.5, 1, 0]); if (fine) for (let q = 0; q < 5; q++) k.box(.18 + q * .135, .20 + q * .135, .05, 1.75, O + .012, O + .035, '#060606', IRON, 'zyY');
    const post = (x, base, tall, r, when, made, colour) => { k.box(x - r, x + r, base, base + tall, .845 - r, .845 + r, colour, made + when, 'y'); if (fine) { k.box(x - r - .03, x + r + .03, base + tall, base + tall + .05, .845 - r - .03, .845 + r + .03, colour, made + when); if (made === TONE) ball(k, x, base + tall + .16, .845, .12, 4, colour, made + when); } };
    post(D - .08, 0, 1.35, .13, NOT_A, TONE, '#f2f2f2'); post(D - .02, 0, 1.22, .05, A, MATT, '#0e0f10');
    const rail = [[.02, UP + 1.02], [LAND, UP + 1.02], [D - .02, rise + 1.0]]; for (let q = 0; q < 2; q++) { bar(k, [rail[q][0], rail[q][1], .845], [rail[q + 1][0], rail[q + 1][1], .845], .055, '#101112', IRON + A, .04); if (fine) bar(k, [rail[q][0], rail[q][1] - .82, .845], [rail[q + 1][0], rail[q + 1][1] - .82, .845], .03, '#101112', IRON + A); }
    if (fine) for (let x = .08; x < D - .1; x += .165) { const h = x < LAND ? UP : UP - (UP - rise) * (x - LAND) / (D - LAND); k.box(x - .010, x + .010, h + .14, h + 1.02, .835, .855, '#101112', IRON + A, 'yY'); } else k.face([[0, UP + .16, .845], [LAND, UP + .16, .845], [D, rise + .16, .845], [D, rise + 1, .845], [LAND, UP + 1, .845], [0, UP + 1, .845]], '#101112', BARS + A, [1, 1, 0]);
  });
}
/** The same climb along the wall, where the sidewalk is narrow. */
function side(k, fine) {
  const D = 1.25, L = 3.9, n = fine ? STEPS : 5, run = (L - .95) / (n - 1), up = i => UP * i / n, z = i => i === n - 1 ? .95 : L - (i + 1) * run; k.box(0, D, 0, UP, -.95, .95, '#dedede', TONE, 'xy');
  for (let i = 0; i < n - 1; i++) k.box(0, D, 0, up(i + 1), L - (i + 1) * run, L - i * run, i % 2 ? '#e8e8e8' : '#d8d8d8', TONE, 'xyz');
  const rail = [[.95, UP], [L - .1, UP / n]], X = D - .06; bar(k, [X, UP + 1, -.93], [X, UP + 1, .95], .05, '#101112', IRON); bar(k, [X, UP + 1, .95], [X, UP / n + 1, L - .1], .05, '#101112', IRON); bar(k, [0, UP + 1, -.92], [X, UP + 1, -.92], .05, '#101112', IRON); k.box(X - .04, X + .04, 0, 1.3, L - .14, L - .06, '#101112', IRON, 'y');
  if (fine) { for (let q = -.88; q < L - .2; q += .165) { const h = q < .95 ? UP : UP - (UP - UP / n) * (q - .95) / (L - 1.05); k.box(X - .01, X + .01, h, h + 1, q - .01, q + .01, '#101112', IRON, 'yY'); } for (let x = .1; x < D - .1; x += .165) k.box(x - .01, x + .01, UP, UP + 1, -.93, -.91, '#101112', IRON, 'yY'); }
  else { k.sheet([[X, UP, -.93], [X, UP, .95], [X, UP + 1, .95], [X, UP + 1, -.93]], '#101112', BARS); k.sheet([[X, UP, .95], [X, UP / n, L - .1], [X, UP / n + 1, L - .1], [X, UP + 1, .95]], '#101112', BARS); }
}
function step(k, fine) {
  k.box(0, .82, 0, .15, -.75, .75, '#ececec', TONE, 'xy'); k.box(0, .46, .15, .30, -.75, .75, WHITE, TONE, 'xy');
  if (fine) for (const z of [-.70, .70]) { k.box(.76, .80, .15, 1.05, z - .02, z + .02, '#141516', IRON + A, 'y'); bar(k, [0, 1.18, z], [.80, 1.05, z], .04, '#141516', IRON + A); for (let x = .15; x < .75; x += .15) k.box(x - .008, x + .008, .3, 1.14, z - .008, z + .008, '#141516', IRON + A, 'yY'); }
}
/** A small roof of stone over a door, on two brackets; stretched outwards it is a porch roof. */
function hood(k, fine) {
  k.box(0, .42, .20, .30, -.98, .98, WHITE, TONE, 'x'); k.box(0, .34, .08, .20, -.90, .90, '#dcdcdc', TONE, 'xY'); if (!fine) return; k.box(0, .47, .30, .335, -1.03, 1.03, '#f4f4f4', TONE, 'x');
  for (const z of [-.80, .80]) k.loft([[[0, -.42], [.07, -.42]], [[0, -.2], [.15, -.2]], [[0, .08], [.30, .08]]].map(([a, b]) => [[a[0], a[1], z - .08], [b[0], b[1], z - .08], [b[0], b[1], z + .08], [a[0], a[1], z + .08]]), '#e4e4e4', TONE, 'a', false, [.05, 0, z]);
}
function fence(k, fine) {   // 1.25 m of it
  const L = .625, T = [IRON, WHITE], rail = y => k.box(-.018, .018, y, y + .035, -L, L, T[1], T[0], 'zZ'); k.box(-.09, .09, 0, .13, -L, L, '#8f8b84', MATT, 'zZy');
  if (!fine) { k.sheet([[0, .13, L], [0, .13, -L], [0, 1.12, -L], [0, 1.12, L]], WHITE, BARS); rail(.98); return; }
  rail(.24); rail(.95); k.box(-.026, .026, 0, 1.20, -L - .026, -L + .026, T[1], T[0] + A, 'y'); ball(k, 0, 1.24, -L, .045, 3, T[1], T[0] + A);
  for (let q = 1; q < 10; q++) { const z = -L + q * L / 5; k.box(-.009, .009, .13, 1.08, z - .009, z + .009, T[1], T[0], 'yY'); k.loft([[[-.02, 1.07, z], [0, 1.07, z + .02], [.02, 1.07, z], [0, 1.07, z - .02]], [[0, 1.17, z], [0, 1.17, z], [0, 1.17, z], [0, 1.17, z]]], T[1], T[0], '', false, [0, 1.1, z]); }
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

/** By their number in front-places.js. near, far: metres to which the detailed and the cheap shape are drawn; size, hold: see above; foot: the dark spot under it, from x to x and half its width along the wall, and how dark; mirror: drawn both ways round. */
export const KINDS = [
  { name: 'stoop', draw: stoop, near: 62, far: 430, size: [3.7, 1, 1], hold: { x: null }, foot: [0, 1, .98, .6], long: true, tall: 3 },
  { name: 'side stoop', draw: side, near: 60, far: 400, size: [1.25, 1, 1], foot: [0, 1.25, 1, .6], mirror: true, tall: 3 },
  { name: 'step', draw: step, near: 38, far: 190 },
  { name: 'hood', draw: hood, near: 40, far: 230, size: [1, 1, 1], hold: { x: null }, tall: 1 },
  { name: 'fence', draw: fence, near: 36, far: 170, size: [1, 1, 1.25], hold: { z: Array.from({ length: 11 }, (_, q) => q * .125 - .625) } }, // each bar keeps its width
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
];

/** The detailed or cheap shape of a kind: corners with, besides their place, how far each moves when the thing is stretched (`pull`). */
export function shape(q, fine) {
  const { draw, loose, size = [1, 1, 1], hold = {} } = KINDS[q], make = (draw, all) => {
    const k = new Kit(); draw(k, fine); const s = k.done(40), p = s.position.array, pull = new Float32Array(p.length);
    for (let i = 0; i < p.length; i += 3) for (let d = 0; d < 3; d++) { const h = all ? 'xyz'[d] in hold ? null : undefined : hold['xyz'[d]]; if (h === undefined) continue; const at = h ? h.reduce((a, b) => abs(b - p[i + d]) < abs(a - p[i + d]) ? b : a) : p[i + d]; pull[i + d] = at / size[d]; p[i + d] -= at; }
    return { p, pull, n: s.normal.array, t: s.tint.array, i: s.index.array };
  }, parts = [make(draw, false), ...loose ? [make(loose, true)] : []], join = key => { const a = parts.map(v => v[key]), out = new a[0].constructor(a.reduce((n, v) => n + v.length, 0)); let at = 0; for (const v of a) { out.set(v, at); at += v.length; } return out; }, index = []; let from = 0; for (const v of parts) { for (const i of v.i) index.push(i + from); from += v.p.length / 3; }
  return { position: new THREE.BufferAttribute(join('p'), 3), pull: new THREE.BufferAttribute(join('pull'), 3), normal: new THREE.BufferAttribute(join('n'), 3, true), tint: new THREE.BufferAttribute(join('t'), 4, true), index: new THREE.BufferAttribute(new Uint16Array(index), 1) };
}
