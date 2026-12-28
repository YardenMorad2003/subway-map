// The shapes of what stands in parks and yards: fences, benches, lamps, play equipment, hoops, nets, plants and boulders. lawns.js draws them.
//
// Metres. x points to the front, y up, z to the right of someone looking the way the thing faces. A piece of fence runs along z from its post at 0 to 1; the shader stretches it to its real length.
import * as THREE from 'three';
import { Kit, shape as street } from './thing-shapes.js';
import { IVY } from './trees-near.js';
import { BACKSTOP, BENCH, BOARDS, BOULDER, BUSH, CLIMBER, FERN, FLOWERS, GOAL, GUARD, HEDGE, HOOP, HOOPS, IRON, KINDS, LAMP, LOW_MESH, MESH, REEDS, SEESAW, SPRING, STONE, SWINGS, TABLE, TENNIS_NET, VOLLEY_NET, WALL } from './lawn-shapes.js';

/** What a face is made of; the shader in lawns.js looks at this. */
export const OF = { MATT: 0, PAINT: 1, METAL: 2, LINKS: 3, PICKETS: 4, LEAVES: 5, WOOD: 6, MASONRY: 7, NET: 8, LIGHT: 9, PETALS: 10, CONCRETE: 11, REED: 12, PAINT2: 13, ROCK: 14 };
const { MATT, PAINT, METAL, LINKS, PICKETS, LEAVES, WOOD, MASONRY, NET, LIGHT, PETALS, CONCRETE, REED, PAINT2, ROCK } = OF, { cos, sin, PI, max, min, hypot, abs, floor } = Math;
const STEEL = '#8d9395', BLACK = '#17191a', TIMBER = '#8a6a48', chance = n => { const v = sin(n * 127.1 + 3.7) * 43758.5453; return v - floor(v); };

/** A kit that also takes flat cards with a picture of leaves on them. */
class Bed extends Kit {
  constructor() { super(); this.cards = []; }
  /** A card from `foot`, `up` long and `wide` broad; light falls on it as if it faced `normal`. */
  card(foot, up, wide, layer, colour, made, normal) { this.cards.push({ foot, up, wide, layer, colour, made, normal }); }
  done(soft) {
    const s = super.done(soft), n = s.position.count, k = this.cards.length, P = new Float32Array((n + k * 4) * 3), N = new Int8Array(P.length), C = new Uint8Array((n + k * 4) * 4), L = new Float32Array(P.length), I = [...s.index.array]; P.set(s.position.array); N.set(s.normal.array); C.set(s.tint.array);
    this.cards.forEach(({ foot, up, wide, layer, colour, made, normal }, q) => { const c = new THREE.Color(colour).convertLinearToSRGB(), a = n + q * 4, l = hypot(...normal) || 1; [[-.5, 0], [.5, 0], [.5, 1], [-.5, 1]].forEach(([u, v], i) => { const o = (a + i) * 3; for (let d = 0; d < 3; d++) { P[o + d] = foot[d] + up[d] * v + wide[d] * u; N[o + d] = normal[d] / l * 127; } L.set([u + .5, 1 - v, layer], o); C.set([c.r * 255, c.g * 255, c.b * 255, made], (a + i) * 4); }); I.push(a, a + 1, a + 2, a, a + 2, a + 3); });
    return { position: new THREE.BufferAttribute(P, 3), normal: new THREE.BufferAttribute(N, 3, true), tint: new THREE.BufferAttribute(C, 4), leaf: new THREE.BufferAttribute(L, 3), index: new THREE.BufferAttribute(new Uint16Array(I), 1) };
  }
}
/** An upright sheet along z that is seen from both sides. */
const sheet = (k, z, Z, y, Y, colour, made, x = 0) => k.sheet([[x, y, Z], [x, y, z], [x, Y, z], [x, Y, Z]], colour, made);
const post = (k, z, y, r, colour, made, fine, x = 0) => fine ? k.turned(x, z, [[r, 0], [r, y]], 6, colour, made, 'b') : k.box(x - r, x + r, 0, y, z - r, z + r, colour, made, 'yY');

// --- fences, each a post and what hangs between it and the next
const links = (high, rails) => (k, fine) => { post(k, 0, high, .032, STEEL, METAL, fine); sheet(k, .0, 1, .03, high - .02, '#9aa0a2', LINKS); for (const y of fine ? rails : []) k.box(-.022, .022, y - .022, y + .022, .02, .98, STEEL, METAL, 'zZ'); };
function iron(k, fine) { k.box(-.03, .03, 0, 1.17, -.03, .03, BLACK, METAL, 'y'); if (fine) k.turned(0, 0, [[.045, 1.17], [.05, 1.21], [0, 1.26]], 6, BLACK, METAL); for (const x of fine ? [-.007, .007] : [0]) sheet(k, .03, .97, .10, 1.10, BLACK, PICKETS, x); for (const y of [.13, .98]) k.box(-.016, .016, y - .016, y + .016, .03, .97, BLACK, METAL, fine ? 'zZ' : 'zZy'); }
function hoops(k, fine) { const line = Array.from({ length: fine ? 9 : 5 }, (_, i, a = i / (fine ? 8 : 4) * PI) => [0, .42 * sin(a) ** .6, .5 - .48 * cos(a)]); k.pipe(line, .016, 4, '#1d2422', METAL); }
function boards(k, fine) { k.box(-.05, .05, 0, 1.75, -.05, .05, '#6f5a43', WOOD, 'y'); sheet(k, .05, .98, .06, 1.7, '#8b7355', WOOD, .03); if (fine) for (const y of [.35, 1.4]) k.box(-.03, .02, y - .04, y + .04, .05, .97, '#6f5a43', WOOD, 'zZ'); }
function masonry(k) { k.box(-.20, .20, 0, .78, 0, .999, '#8d877b', MASONRY, 'yYzZ'); k.box(-.26, .26, .78, .90, 0, .999, '#a29c8f', CONCRETE, 'zZ'); }
function guard(k, fine) { k.box(-.03, .03, 0, 1.07, -.03, .03, '#4a5254', METAL, 'y'); for (const y of fine ? [.18, .36, .54, .72, .90] : [.36, .72]) k.box(-.010, .010, y - .010, y + .010, .03, .97, '#6b7375', METAL, 'zZ'); k.box(-.045, .045, 1.05, 1.10, 0, 1, '#5d4a36', WOOD, 'zZ'); }
function hedge(k, fine) { k.box(-.30, .30, 0, .82, 0, 1, '#1b2a10', MATT, 'yzZ'); const n = fine ? 7 : 3; for (let i = 0; i < n; i++) { const z = (i + .5) / n * .9 + .05; for (const s of [-1, 1]) k.card([s * .30, .02, z], [s * .10, .92, 0], [0, 0, fine ? .55 : .9], 4, '#5a7a32', LEAVES, [s, .4, 0]); k.card([-.42, .86, z], [.84, .06 * (i % 2), 0], [0, 0, fine ? .55 : .9], 4, '#6b8c3c', LEAVES, [0, 1, 0]); } }

// --- things
function lamp(k, fine) {
  const n = fine ? 10 : 5, green = '#1b2520'; k.turned(0, 0, [[.20, 0], [.20, .10], [.15, .22], [.12, .62], [.075, .78], [.06, 1.1], [.045, 3.0], [.075, 3.05], [.05, 3.12]].filter((_, i) => fine || [0, 3, 6].includes(i)), n, green, METAL);
  k.turned(0, 0, [[.06, 3.12], [.17, 3.28], [.21, 3.5], [.19, 3.72], [.11, 3.86]], n, '#f2ead6', LIGHT); k.turned(0, 0, [[.13, 3.84], [.16, 3.88], [.05, 4.02], [.0, 4.14]], n, green, METAL); if (fine) for (let i = 0; i < 4; i++) { const a = i * PI / 2; k.pipe([[.06, 3.1, 0], [.18, 3.28, 0], [.22, 3.5, 0], [.20, 3.72, 0], [.12, 3.87, 0]].map(([r, y]) => [r * 1.02 * cos(a), y, r * 1.02 * sin(a)]), .009, 3, green, METAL); }
}
function climber(k, fine) {
  const deck = (x, z, h, roof) => { for (const [a, b] of [[-.75, -.75], [.75, -.75], [.75, .75], [-.75, .75]]) post(k, z + b, roof ? 3.3 : h + 1.05, .055, '#ffffff', PAINT, fine, x + a); k.box(x - .75, x + .75, h - .06, h, z - .75, z + .75, '#3c4145', MATT); if (roof) { const y = 3.2, e = .95; for (const [a, b] of [[[-e, -e], [e, -e]], [[e, -e], [e, e]], [[e, e], [-e, e]], [[-e, e], [-e, -e]]]) k.sheet([[x + b[0], y, z + b[1]], [x + a[0], y, z + a[1]], [x, y + .75, z]], '#ffffff', PAINT2); } };
  const panel = (x, X, z, Z, h) => { if (!fine) { k.sheet([[x, h, z], [X, h, Z], [X, h + .8, Z], [x, h + .8, z]], '#ffffff', PAINT2); return; } for (let i = 0; i <= 8; i++) { const t = i / 8; post(k, z + (Z - z) * t, 0, .001, STEEL, METAL, false, x); k.pipe([[x + (X - x) * t, h, z + (Z - z) * t], [x + (X - x) * t, h + .82, z + (Z - z) * t]], .012, 3, STEEL, METAL); } k.pipe([[x, h + .82, z], [X, h + .82, Z]], .022, 4, '#ffffff', PAINT); };
  deck(-1.5, 0, 1.45, true); deck(1.5, 0, 1.1, false); k.box(-.75, .75, 1.2, 1.26, -.42, .42, '#3c4145', MATT); panel(-.75, .75, -.42, -.42, 1.26); panel(-.75, .75, .42, .42, 1.26); panel(-2.25, -2.25, -.75, .75, 1.45); panel(-2.25, -.75, -.75, -.75, 1.45); panel(.75, 2.25, .75, .75, 1.1);
  const slide = (x, z, h, long, way) => { const n = fine ? 9 : 4, at = i => { const t = i / n; return [x + way[0] * long * t, max(.22, h * (1 - t) ** 1.25 + .16 * t), z + way[1] * long * t]; }, s = [-way[1] * .27, way[0] * .27]; for (let i = 0; i < n; i++) { const [a, b] = [at(i), at(i + 1)]; k.sheet([[a[0] - s[0], a[1], a[2] - s[1]], [a[0] + s[0], a[1], a[2] + s[1]], [b[0] + s[0], b[1], b[2] + s[1]], [b[0] - s[0], b[1], b[2] - s[1]]], '#ffffff', PAINT2); for (const q of [-1, 1]) k.sheet([[a[0] + q * s[0], a[1], a[2] + q * s[1]], [b[0] + q * s[0], b[1], b[2] + q * s[1]], [b[0] + q * s[0], b[1] + .2, b[2] + q * s[1]], [a[0] + q * s[0], a[1] + .2, a[2] + q * s[1]]], '#ffffff', PAINT2); } };
  slide(-1.5, .75, 1.45, 2.9, [0, 1]); slide(2.25, 0, 1.1, 2.2, [1, 0]); for (let i = 1; i < 5; i++) k.box(1.1, 1.9, i * .22 - .04, i * .22, -.75 - (5 - i) * .28, -.47 - (5 - i) * .28, '#565d61', METAL); for (const x of [1.08, 1.92]) k.pipe([[x, .75, -1.95], [x, 1.9, -.75]], .02, 4, '#ffffff', PAINT);
  if (fine) for (let i = 0; i < 6; i++) k.pipe([[-2.95 + i * .13, .2 + i * .25, -.55], [-2.95 + i * .13, .2 + i * .25, .55]], .018, 4, '#ffffff', PAINT); for (const z of [-.55, .55]) k.pipe([[-3.0, 0, z], [-2.25, 1.5, z]], .024, 4, '#ffffff', PAINT);
}
function swings(k, fine) {
  const H = 2.45, L = 3.4; k.pipe([[0, H, -L], [0, H, L]], .045, fine ? 6 : 4, '#ffffff', PAINT); for (const z of [-L, 0, L]) for (const x of [-1, 1]) k.pipe([[x * .95, 0, z], [0, H, z]], .038, fine ? 6 : 3, '#ffffff', PAINT);
  for (const [i, z] of [-2.5, -1.0, 1.0, 2.5].entries()) { const o = .12 * (i % 3 - 1); for (const s of [-.23, .23]) k.pipe([[0, H, z + s], [o, .52, z + s]], fine ? .008 : .012, 3, STEEL, METAL); if (i < 2) k.box(o - .09, o + .09, .47, .51, z - .24, z + .24, '#1d1e20', MATT); else { k.box(o - .15, o + .15, .42, .46, z - .17, z + .17, '#1d1e20', MATT); k.box(o - .15, o - .12, .42, .72, z - .17, z + .17, '#1d1e20', MATT); k.box(o + .12, o + .15, .52, .68, z - .17, z + .17, '#1d1e20', MATT); } }
}
function spring(k, fine) { if (fine) k.pipe(Array.from({ length: 25 }, (_, i) => [.09 * cos(i * .9), .02 + i * .017, .09 * sin(i * .9)]), .014, 4, STEEL, METAL); else k.turned(0, 0, [[.10, 0], [.10, .43]], 5, STEEL, METAL); const side = [[-.42, .55], [-.36, .43], [.30, .43], [.42, .62], [.55, .82], [.48, 1.0], [.32, .98], [.24, .74], [-.18, .70], [-.40, .78]]; for (const z of [-.11, .11]) { k.face(side.map(([x, y]) => [x, y, z]), '#ffffff', PAINT2, [0, .7, 0]); } k.loft([side.map(([x, y]) => [x, y, -.11]), side.map(([x, y]) => [x, y, .11])], '#ffffff', PAINT, '', false, [0, .7, 0]); k.box(-.22, .14, .70, .74, -.17, .17, '#26282a', MATT); k.pipe([[.27, .92, -.25], [.27, .92, .25]], .016, 4, '#26282a', MATT); }
function seesaw(k, fine) { k.box(-.12, .12, 0, .52, -.16, .16, '#3b4043', METAL); k.pipe([[-1.75, .32, 0], [0, .58, 0], [1.75, .84, 0]], .05, fine ? 6 : 4, '#ffffff', PAINT, 'ab'); for (const s of [-1, 1]) { const y = .58 + s * .24; k.box(s * 1.55 - .17, s * 1.55 + .17, y + .05, y + .09, -.15, .15, '#ffffff', PAINT2); k.pipe([[s * 1.22, y, -.2], [s * 1.22, y + .32, -.2], [s * 1.22, y + .32, .2], [s * 1.22, y, .2]], .016, 4, STEEL, METAL); } }
function hoop(k, fine) {
  k.pipe([[-.75, 0, 0], [-.75, 2.7, 0], [-.45, 3.15, 0], [.62, 3.25, 0]], .065, fine ? 8 : 4, STEEL, METAL); k.box(.62, .66, 2.9, 3.97, -.91, .91, '#cfd3d4', METAL); if (fine) { for (const [z, Z, y, Y] of [[-.30, .30, 3.09, 3.13], [-.30, .30, 3.5, 3.54], [-.30, -.26, 3.09, 3.54], [.26, .30, 3.09, 3.54], [-.91, .91, 2.9, 2.95], [-.91, .91, 3.92, 3.97]]) k.face([[.664, y, Z], [.664, y, z], [.664, Y, z], [.664, Y, Z]], '#c4481f', MATT); }
  const n = fine ? 14 : 6; k.pipe(Array.from({ length: n + 1 }, (_, i) => [.90 + .23 * cos(i / n * 2 * PI + PI), 3.05, .23 * sin(i / n * 2 * PI + PI)]), .012, 3, '#d1501c', METAL); const r = (R, y) => Array.from({ length: n }, (_, i) => [.90 + R * cos(i / n * 2 * PI), y, R * sin(i / n * 2 * PI)]); k.loft([r(.14, 2.62), r(.225, 3.04)], '#e6e6e2', NET); k.loft([r(.225, 3.04), r(.14, 2.62)], '#e6e6e2', NET);
}
const net = (half, low, high, posts) => (k, fine) => { for (const z of [-half, half]) post(k, z, posts, .045, '#27352d', METAL, fine); sheet(k, -half, half, low, high - .06, '#23282a', NET); sheet(k, -half, half, high - .06, high, '#e8e8e4', MATT, .004); };
function wall(k) { k.box(-.16, .16, 0, 4.9, -.5, .5, '#a9a69e', CONCRETE, 'y'); }   // the shader stretches it to the court's width
function goal(k, fine) { const W = 3.66, H = 2.44, D = -1.9, n = fine ? 6 : 4; k.pipe([[0, 0, -W], [0, H, -W], [0, H, W], [0, 0, W]], .06, n, '#eef0f0', METAL); for (const z of [-W, W]) k.pipe([[0, H, z], [-.8, H, z], [D, 0, z]], .03, 4, '#d8dbdb', METAL); k.pipe([[D, .03, -W], [D, .03, W]], .03, 4, '#d8dbdb', METAL); k.sheet([[-.8, H, -W], [-.8, H, W], [D, 0, W], [D, 0, -W]], '#e9ebea', NET); k.sheet([[0, H, -W], [0, H, W], [-.8, H, W], [-.8, H, -W]], '#e9ebea', NET); for (const z of [-W, W]) k.sheet([[0, 0, z], [0, H, z], [-.8, H, z], [D, 0, z]], '#e9ebea', NET); }
function backstop(k, fine) { const H = 5.5, pts = [[4.2, -6.2], [0, -3], [0, 3], [4.2, 6.2]]; for (let i = 0; i < 3; i++) { const [a, b] = [pts[i], pts[i + 1]], n = i === 1 ? 3 : 2; k.sheet([[a[0], 0, a[1]], [b[0], 0, b[1]], [b[0], H, b[1]], [a[0], H, a[1]]], '#8f9597', LINKS); for (let q = 0; q <= n; q++) { const t = q / n; post(k, a[1] + (b[1] - a[1]) * t, H, .05, STEEL, METAL, fine, a[0] + (b[0] - a[0]) * t); } for (const y of [2.6, H - .03]) k.pipe([[a[0], y, a[1]], [b[0], y, b[1]]], .03, 4, STEEL, METAL); } k.sheet([[0, H, -3], [0, H, 3], [1.6, H + .7, 3], [1.6, H + .7, -3]], '#8f9597', LINKS); }
function table(k) { k.box(-.38, .38, .72, .77, -.95, .95, TIMBER, WOOD); for (const x of [-.72, .72]) k.box(x - .14, x + .14, .42, .46, -.95, .95, TIMBER, WOOD); for (const z of [-.6, .6]) { k.pipe([[-.7, 0, z], [-.2, .72, z]], .04, 4, TIMBER, WOOD); k.pipe([[.7, 0, z], [.2, .72, z]], .04, 4, TIMBER, WOOD); k.box(-.8, .8, .36, .42, z - .03, z + .03, TIMBER, WOOD); } }

// --- plants: sprays of leaves on flat cards, lit like the round shape they make up
function bush(k, fine) {
  const n = fine ? 16 : 5; for (let i = 0; i < n; i++) { const a = i * 2.39996, up = fine ? .12 + .85 * (i + .5) / n : .5, r = Math.sqrt(1 - up * up), out = [cos(a) * r, up, sin(a) * r], s = fine ? .60 : 1.15, foot = [out[0] * .10, .04 + up * .22, out[2] * .10], lean = fine ? out : [out[0] * .3, 1, out[2] * .3]; k.card(foot, lean.map((v, d) => v * (fine ? .72 : .95) * (d === 1 ? .9 : 1)), [-sin(a) * s, .1 * (chance(i) - .5), cos(a) * s], i % 2 ? 4 : IVY, i % 3 ? '#5f7f35' : '#4c6b2b', LEAVES, [out[0], up + .35, out[2]]); }
}
function flowers(k, fine) {
  const n = fine ? 9 : 3; for (let i = 0; i < n; i++) { const a = i * 2.39996, r = .42 * Math.sqrt((i + .5) / n), x = r * cos(a), z = r * sin(a), h = .26 + .16 * chance(i), w = fine ? .34 : .75; k.card([x, 0, z], [.10 * cos(a), h, .10 * sin(a)], [-sin(a) * w, 0, cos(a) * w], IVY, '#4f7a30', LEAVES, [cos(a) * .4, 1, sin(a) * .4]); if (fine || i < 2) k.card([x * .9 - .13, h * .86, z * .9], [.26, .07, 0], [0, .03, .26], 9, '#ffffff', PETALS, [0, 1, 0]); }
}
function reeds(k, fine) { const n = fine ? 7 : 3; for (let i = 0; i < n; i++) { const a = i * 2.39996, w = fine ? .5 : .8, h = .75 + .4 * chance(i + 5); k.card([.10 * cos(a), 0, .10 * sin(a)], [.30 * cos(a), h, .30 * sin(a)], [-sin(a) * w, 0, cos(a) * w], 9, i % 2 ? '#8d8a4c' : '#75803d', REED, [cos(a) * .5, 1, sin(a) * .5]); } }
function fern(k, fine) { const n = fine ? 7 : 3; for (let i = 0; i < n; i++) { const a = i * 2.39996; k.card([0, .02, 0], [.42 * cos(a), .20 + .1 * chance(i), .42 * sin(a)], [-sin(a) * .34, 0, cos(a) * .34], 4, '#55752f', LEAVES, [cos(a) * .3, 1, sin(a) * .3]); } }
function boulder(k, fine) { const n = fine ? 9 : 6, rows = [[.95, -.1], [1.0, .18], [.82, .44], [.45, .62]]; k.loft(rows.map(([r, y], j) => Array.from({ length: n }, (_, i) => { const a = -i / n * 2 * PI, q = r * (.74 + .42 * chance(i * 3 + j * .7)); return [q * cos(a), y * (.8 + .4 * chance(i + j * 9)), q * .8 * sin(a)]; })), '#837f78', ROCK, 'b'); }

const DRAW = []; Object.entries({ [LAMP]: lamp, [CLIMBER]: climber, [SWINGS]: swings, [SPRING]: spring, [SEESAW]: seesaw, [HOOP]: hoop, [TENNIS_NET]: net(6.4, .02, 1.0, 1.07), [VOLLEY_NET]: net(4.75, 1.35, 2.35, 2.5), [WALL]: wall, [GOAL]: goal, [BACKSTOP]: backstop, [TABLE]: table,
  [MESH]: links(3, [.05, 2.96]), [LOW_MESH]: links(1.5, [1.46]), [IRON]: iron, [HOOPS]: hoops, [BOARDS]: boards, [STONE]: masonry, [HEDGE]: hedge, [GUARD]: guard, [BUSH]: bush, [FLOWERS]: flowers, [REEDS]: reeds, [FERN]: fern, [BOULDER]: boulder }).forEach(([i, f]) => DRAW[i] = f);
/** The detailed or the cheap shape of a kind. */
export function shape(kind, fine) {
  if (kind === BENCH) { const s = street(7, fine), t = s.tint.array; s.leaf = new THREE.BufferAttribute(new Float32Array(s.position.count * 3), 3); for (let i = 3; i < t.length; i += 4) if (t[i] === 10) t[i] = METAL; else { if (t[i] === 17) t.set([112, 84, 56], i - 3); t[i] = t[i] === 17 ? WOOD : MATT; } return s; }
  const k = new Bed(); DRAW[kind](k, fine); return k.done(kind === BOULDER ? 20 : 44);
}
export { KINDS };
