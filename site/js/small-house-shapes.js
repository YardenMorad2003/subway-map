// What stands on and before the fronts of small houses in the outer boroughs: closed porches, metal awnings, garage doors, fences, hedges and shrubs. small-houses.js says where they go, fronts.js draws them.
//
// Metres. x points out of the wall, y up, z along the wall. Forms are those one sees again and again on the city's tax photos of the 1980s, simplified; no real house is copied.
import { A, B, C, MADE, NOT_A, NOT_B, bar, dice, leaves, panel } from './front-kit.js';

const { MATT, TONE, IRON, CLOTH, BARS, DOOR, LEAVES, BUSH, SPRAY, SASH } = MADE, { cos, sin, PI, sqrt, min, max } = Math, WHITE = '#ffffff', TRIM = '#cfcfcb', STONE = '#8f8b83', ROOF = '#5d5b59', FLOOR = .45;

/** A porch closed in with boards and windows, 2 m deep and 6 m wide, with the door and its steps at the end of positive z. First bit: a gable instead of a sloping roof. Its colour is the wall's. */
function closed(k, fine) {
  const D = 2, Z = 3, F = FLOOR, S = 1.15, T = 2.28, H = 2.62, gate = Z - 1.38, back = D - .07;
  k.box(0, D + .03, 0, F, -Z - .02, Z + .02, STONE, MATT, 'xyY'); k.box(0, D, F, S, -Z, gate, WHITE, TONE, 'xyYZ'); k.box(0, D, T, H, -Z, Z, WHITE, TONE, 'xyY');
  const post = (a, b, y0 = S) => k.box(back - .02, D, y0, T, a, b, WHITE, TONE, 'xyY'), pane = (a, b) => { k.face([[back, S, b], [back, S, a], [back, T, a], [back, T, b]], '#1d2429', SASH); if (!fine) return; for (const [u, v, p, q] of [[S, T, a, a + .05], [S, T, b - .05, b], [T - .05, T, a, b], [S, S + .05, a, b], [(S + T) / 2 - .02, (S + T) / 2 + .02, a, b]]) k.box(back, back + .035, u, v, p, q, TRIM, MATT, 'x'); };
  const at = [-Z, -Z + .22, -1.38, -1.24, -.07, .07, gate - .10, gate]; for (let q = 0; q < 4; q++) post(at[q * 2], at[q * 2 + 1], q === 3 ? F : S); for (let q = 0; q < 3; q++) pane(at[q * 2 + 1], at[q * 2 + 2]); post(Z - .24, Z, F);
  k.face([[back, F, Z - .24], [back, F, gate], [back, T, gate], [back, T, Z - .24]], WHITE, DOOR); if (fine) { k.face([[back + .012, 1.38, Z - .44], [back + .012, 1.38, gate + .2], [back + .012, 2.08, gate + .2], [back + .012, 2.08, Z - .44]], '#1d2429', SASH); for (const [a, b] of [[gate, gate + .07], [Z - .31, Z - .24]]) k.box(back, D + .02, F, T, a, b, TRIM, MATT, 'x'); k.box(D, D + .05, S - .06, S, -Z - .02, gate, TRIM, MATT, 'x'); }
  for (const z of [-Z, Z]) { const e = z > 0 ? 1 : -1, wall = (a, b, y0, y1) => { const p = [[a, y0, z], [b, y0, z], [b, y1, z], [a, y1, z]]; k.face(e > 0 ? p : p.reverse(), WHITE, TONE); }; if (e > 0) wall(0, D, F, S); wall(0, .4, S, T); wall(D - .4, D, S, T); const p = [[.4, S, z - e * .05], [D - .4, S, z - e * .05], [D - .4, T, z - e * .05], [.4, T, z - e * .05]]; k.face(e > 0 ? p : p.reverse(), '#1d2429', SASH); }
  for (let q = 0; q < 2; q++) k.box(D, D + .62 - q * .31, q * .15, .15 + q * .15, gate - .1, Z - .02, '#a39f97', MATT, 'xy');   // two steps up to the door
  if (fine) {   // boards: the shade under each lap, on the low wall and on the band over the windows, in front and at both ends
    const lap = (y, a, b) => k.face([[D + .004, y, b], [D + .004, y, a], [D + .004, y + .018, a], [D + .004, y + .018, b]], '#7d7d7d', TONE), end = (y, z) => { const e = z > 0 ? 1 : -1, p = [[0, y, z + e * .004], [D, y, z + e * .004], [D, y + .018, z + e * .004], [0, y + .018, z + e * .004]]; k.face(e > 0 ? p : p.reverse(), '#7d7d7d', TONE); };
    for (let y = F + .13; y < S - .08; y += .135) { lap(y, -Z, gate); for (const z of [-Z, Z]) end(y, z); } for (let y = T + .10; y < H - .05; y += .135) { lap(y, -Z, Z); for (const z of [-Z, Z]) end(y, z); }
  }
  if (fine) for (const z of [gate - .06, Z - .06]) { bar(k, [D, F + .85, z], [D + .62, .95, z], .035, '#141516', IRON); k.box(D + .59, D + .62, 0, .95, z - .015, z + .015, '#141516', IRON, 'y'); }
  const e = D + .24, o = Z + .18; k.face([[0, 3.34, o], [e, H + .06, o], [e, H + .06, -o], [0, 3.34, -o]], ROOF, MATT + NOT_A, [0, 0, 0]); k.box(D, e, H - .05, H + .06, -o, o, TRIM, MATT + NOT_A, 'x');
  for (const z of [-Z, Z]) { const p = [[0, H, z], [D, H, z], [0, 3.30, z]]; k.face(z > 0 ? p : p.reverse(), WHITE, TONE + NOT_A); }
  const top = 3.52, low = H - .02; for (const s of [-1, 1]) { k.face([[0, top, 0], [0, low, s * o], [e, low, s * o], [e, top, 0]], ROOF, MATT + A, [0, 0, 0]); const p = [[e, low - .02, s * o], [e, top - .02, 0], [e, top - .16, 0], [e, low - .16, s * o]]; k.face(p, TRIM, MATT + A, [0, 2.6, 0]); }
  k.face([[D + .01, H, Z], [D + .01, H, -Z], [D + .01, top - .06, 0]], WHITE, TONE + A, [0, 2.6, 0]); if (fine) k.face([[D + .02, H + .24, .22], [D + .02, H + .24, -.22], [D + .02, H + .56, -.22], [D + .02, H + .56, .22]], TRIM, MATT + A, [0, 2.8, 0]);
}
/** A metal awning over a window or a door, 1.2 m wide; its foot is 0. */
function visor(k, fine) {
  const Z = .6, O = .62, H = -.40, V = -.53; k.face([[0, 0, Z], [O, H, Z], [O, H, -Z], [0, 0, -Z]], WHITE, CLOTH, [0, -2, 0]); k.face([[O, H, Z], [O, V, Z], [O, V, -Z], [O, H, -Z]], WHITE, CLOTH, [0, -.4, 0]); if (!fine) return;
  k.face([[0, -.015, -Z], [O, H - .015, -Z], [O, H - .015, Z], [0, -.015, Z]], '#8a8a8a', TONE, [.4, 5, 0]); for (const z of [-Z, Z]) for (const s of [0, 1]) { const p = [[0, 0, z], [0, H, z], [O, V, z], [O, H, z]]; k.face(z > 0 === !s ? p : p.reverse(), s ? '#8a8a8a' : '#e2e2e2', TONE, [0, -.2, z > 0 === !s ? 0 : z * 2]); }
}
/** A garage door, 2.5 m wide, before the wall. */
function garage(k, fine) {
  const Z = 1.25, H = 2.2; for (const z of [-Z, Z - .1]) k.box(0, .10, 0, H, z, z + .1, TRIM, MATT, 'xy'); k.box(0, .10, H - .1, H, -Z, Z, TRIM, MATT, 'x'); k.face([[.04, 0, Z - .1], [.04, 0, -Z + .1], [.04, H - .1, -Z + .1], [.04, H - .1, Z - .1]], WHITE, TONE);
  const rows = 4, high = (H - .1) / rows; for (let r = 0; r < rows; r++) { if (!fine && r < 3) continue; for (let q = 0; q < 4; q++) { const a = [-1.13, -.56, .02, .59][q], b = a + .54, y = r * high; if (r === 3) k.face([[.055, y + .12, b - .05], [.055, y + .12, a + .05], [.055, y + high - .08, a + .05], [.055, y + high - .08, b - .05]], '#1d2429', SASH + C); else panel(k, .042, y + .06, y + high - .05, a + .03, b - .03, .04, -.02, '#dadada', TONE); } if (fine && r) k.box(.04, .05, r * high - .012, r * high + .006, -Z + .1, Z - .1, '#777777', TONE, 'x'); }
}
/** A fence of 2.4 m: iron pickets if the first bit is set, wire mesh between pipes for the second, a low wall for the third. */
function fence(k, fine) {
  const L = 1.2, black = '#16171a', zinc = '#8c9092'; k.sheet([[0, .08, L], [0, .08, -L], [0, 1.0, -L], [0, 1.0, L]], WHITE, BARS + A); for (const y of [.12, .92]) k.box(-.014, .014, y, y + .03, -L, L, black, IRON + A, 'zZ'); for (const z of [-L, L]) k.box(-.025, .025, 0, 1.1, z - .025, z + .025, black, IRON + A, 'y');
  k.sheet([[0, .05, L], [0, .05, -L], [0, 1.08, -L], [0, 1.08, L]], '#30ffff', BARS + B); k.box(-.02, .02, 1.07, 1.11, -L, L, zinc, MATT + B, 'zZ'); for (const z of [-L, L]) k.box(-.028, .028, 0, 1.14, z - .028, z + .028, zinc, MATT + B, 'y');
  k.box(-.11, .11, 0, .62, -L, L, WHITE, TONE + C, 'yY'); k.box(-.15, .15, .62, .70, -L - .02, L + .02, '#b3aea4', MATT + C); if (!fine) return; for (const z of [-L, L]) k.box(-.15, .15, 0, .84, z - .15, z + .15, WHITE, TONE + C, 'y');
}
/** A hedge of 2.4 m, clipped. */
function hedge(k, fine) {
  const L = 1.2, box = (w, h, e, colour, made) => k.box(-w, w, 0, h, -L - e, L + e, colour, made, 'y'); if (!fine) { box(.27, .92, 0, '#46703a', LEAVES); return; } box(.24, .88, 0, '#4d7836', BUSH); box(.30, .95, .04, '#6b9446', SPRAY);
  leaves(k, 170, 41, r => { const s = r(), z = (r() * 2 - 1) * L; return s < .4 ? [[(r() * 2 - 1) * .28, .93, z], [0, 1, 0], .2 * r()] : [[s < .8 ? .29 : -.29, .08 + .84 * r(), z], [s < .8 ? 1 : -1, .2, 0], .3 * r()]; }, .06, [36, 58, 26], [112, 154, 70], LEAVES);
}
/** A clipped evergreen: a ball if the first bit is set, else a cone. */
function shrub(k, fine) {
  const n = fine ? 10 : 7, ball = (r, colour, made) => k.turned(0, 0, [[.55, .02], [.92, .3], [1, .55], [.78, .85], [.4, 1.02], [.02, 1.08]].map(([a, y]) => [a * r, y * r * 1.55]), n, colour, made), cone = (r, colour, made) => k.turned(0, 0, [[.7, .02], [1, .2], [.72, .9], [.36, 1.6], [.02, 2.1]].map(([a, y]) => [a * r * .8, y * r * 1.7]), n, colour, made);
  if (!fine) { ball(.52, '#46703a', LEAVES + A); cone(.52, '#35592f', LEAVES + NOT_A); return; } ball(.48, '#4d7836', BUSH + A); ball(.56, '#6f9a49', SPRAY + A); cone(.48, '#3b6333', BUSH + NOT_A); cone(.56, '#54803f', SPRAY + NOT_A);
  leaves(k, 90, 43, r => { const a = r() * 2 * PI, u = r(), c = sqrt(1 - (u * 2 - 1) ** 2); return [[.54 * c * cos(a), .06 + .78 * u, .54 * c * sin(a)], [c * cos(a), u, c * sin(a)], .3 * r()]; }, .06, [34, 56, 26], [112, 152, 70], LEAVES + A);
}

/** What carries a measured porch roof (measured.js), 2 m deep and 6 m wide, up to 2.4 m, stretched to the roof's height: three posts; with the first bit also a floor two steps up, a railing, and the steps at the end of positive z. */
function deck(k, fine) {
  const D = 2, Z = 3, F = .30, H = 2.4, W = '#f2f2f0', T = TONE, gate = Z - 1.38, post = (x, z, low, when) => { k.box(x - .06, x + .06, low, H, z - .06, z + .06, W, T + when, 'yY'); if (fine) k.box(x - .085, x + .085, H - .12, H, z - .085, z + .085, W, T + when, 'Y'); };
  for (const z of [-Z + .10, Z - .10]) { post(D - .10, z, F, A); post(D - .10, z, 0, NOT_A); } post(D - .10, gate, F, A); if (fine) post(D - .10, 0, 0, NOT_A);
  k.box(0, D, 0, F - .05, -Z, Z, '#8d8a84', T + A, 'xy'); k.box(0, D + .04, F - .05, F, -Z - .02, Z + .02, '#b9b5ac', T + A, 'x'); k.box(D, D + .34, 0, .15, gate + .1, Z - .1, '#a9a59c', T + A, 'xy');
  const rail = (a, b) => { k.sheet([a, b, [b[0], 1.12, b[2]], [a[0], 1.12, a[2]]], '#ffffff', BARS + A); if (fine) k.box(min(a[0], b[0]) - .025, max(a[0], b[0]) + .025, 1.10, 1.16, min(a[2], b[2]) - .025, max(a[2], b[2]) + .025, W, T + A); };
  rail([D - .10, F + .08, gate - .06], [D - .10, F + .08, -Z + .14]); for (const z of [-Z + .10, Z - .10]) rail([.05, F + .08, z], [D - .16, F + .08, z]);
}
const free = null;
/** Joined to KINDS in front-shapes.js after the shapes of row houses, in the order of their numbers in small-houses.js. */
export const SMALL = [
  { name: 'closed porch', draw: closed, near: 46, far: 380, size: [2, 1, 6], hold: { x: [0, 2], z: [-3, -.5, 3] }, foot: [0, 1, 3, .5], long: true, mirror: true, both: true, tall: 3, ground: true },
  { name: 'metal awning', draw: visor, near: 34, far: 170, size: [1, 1, 1.2], hold: { z: [-.6, .6] }, tall: 1 },
  { name: 'garage door', draw: garage, flat: true, near: 34, far: 240, size: [1, 1, 2.5], hold: { z: [-1.25, 0, 1.25] }, tall: 2 },
  { name: 'low fence', draw: fence, near: 30, far: 190, size: [1, 1, 2.4], hold: { z: [-1.2, 1.2] }, both: true, ground: true },
  { name: 'hedge', draw: hedge, near: 26, far: 240, size: [1, 1, 2.4], hold: { z: free }, both: true, ground: true, foot: [-.35, .35, 1.1, .5] },
  { name: 'shrub', draw: shrub, near: 26, far: 200, size: [1, 1, 1], hold: { x: free, y: free, z: free }, both: true, ground: true, foot: [-.4, .4, .4, .55] },
];
/** The last of KINDS, after those of house-depth-shapes.js, whose numbers must not change. */
export const DECKS = [{ name: 'porch posts', draw: deck, near: 40, far: 260, size: [2, 2.4, 6], hold: { x: [0, 2], y: [0, 2.4], z: [-3, 0, 3] }, foot: [0, 1, 3, .35], long: true, mirror: true, both: true, tall: 3, ground: true }];
