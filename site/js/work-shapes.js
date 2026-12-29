// The shapes of harbours, rail yards, airports, power stations and water works, built in code by maker-worker.js for works.js. +x is ahead, y up, in metres.
//
// Every corner has a colour, what it is MADE of, and its place on its face (metres along, metres up), from which the shader draws ribs, windows, rungs and lattices, so that a crane costs a few hundred triangles.
import { list, rgb } from './lists.js';

export const MADE = { PAINT: 0, OWN: 1, GLASS: 2, STACK: 3, LATTICE: 4, TANK: 5, LID: 6, WATER: 7, CAR: 8, CARTOP: 9, BUS: 10, BUSTOP: 11, HEAP: 12, WINDOWS: 13, TUNNEL: 14, LAMP: 15, CONCRETE: 16, RED: 17, GRID: 18, PAD: 19, BANDS: 20, WIRE: 21, WOOD: 22 };
const M = MADE, { cos, sin, PI, hypot, abs, max, min } = Math, minus = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = a => { const l = hypot(...a) || 1; return a.map(v => v / l); };

export class Kit {
  constructor(fine = true) { this.fine = fine; this.P = []; this.N = []; this.T = []; this.U = []; this.I = []; }
  point(p, n, c, made, u = 0, v = 0) { this.P.push(p[0], p[1], p[2]); this.N.push(n[0], n[1], n[2]); this.T.push(c[0], c[1], c[2], made); this.U.push(u, v); return this.P.length / 3 - 1; }
  /** Four corners in turn, seen from outside against the clock. */
  quad(a, b, c, d, colour, made = 0, uv = null) {
    const n = unit(cross(minus(c, a), minus(d, b))), k = rgb(colour), l = hypot(...minus(b, a)), h = hypot(...minus(d, a)), t = uv || [0, 0, l, 0, l, h, 0, h], q = [a, b, c, d].map((p, i) => this.point(p, n, k, made, t[i * 2], t[i * 2 + 1])); this.I.push(q[0], q[1], q[2], q[0], q[2], q[3]);
  }
  /** `top`: colour and make of the upper side; `below`: has a lower side, too. */
  box(x0, x1, y0, y1, z0, z1, colour, made = 0, { top = colour, lid = made, below = false, ends = made } = {}) {
    this.quad([x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], colour, made); this.quad([x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], colour, made); this.quad([x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], colour, ends); this.quad([x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], colour, ends);
    if (top) this.quad([x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], top, lid); if (below) this.quad([x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], colour, made);
  }
  /** A beam with four sides from a to b, w wide and h high. */
  beam(a, b, w, h, colour, made = 0) {
    const d = unit(minus(b, a)), up = abs(d[1]) > .95 ? [1, 0, 0] : [0, 1, 0], s = unit(cross(d, up)), t = cross(s, d), at = (p, i, j) => [0, 1, 2].map(k => p[k] + s[k] * w / 2 * i + t[k] * h / 2 * j), c = [[1, -1], [1, 1], [-1, 1], [-1, -1]], l = hypot(...minus(b, a));
    for (let i = 0; i < 4; i++) { const [p, q] = [c[i], c[(i + 1) % 4]], wide = i % 2 ? w : h; this.quad(at(b, ...p), at(a, ...p), at(a, ...q), at(b, ...q), colour, made, [l, 0, 0, 0, 0, wide, l, wide]); }
  }
  /** A round thing from its rings [height, radius]; uv: metres around, metres up. */
  round(x, z, rings, colour, made = 0, sides = this.fine ? 20 : 10, top = null, lid = made) {
    const k = rgb(colour), row = rings.map(([y, r], j) => { const a = rings[max(0, j - 1)], b = rings[min(rings.length - 1, j + 1)], lean = -(b[1] - a[1]) / ((b[0] - a[0]) || 1), l = hypot(1, lean); return Array.from({ length: sides + 1 }, (_, i) => { const t = i / sides * 2 * PI; return this.point([x + cos(t) * r, y, z + sin(t) * r], [cos(t) / l, lean / l, sin(t) / l], k, made, i / sides * 2 * PI * max(rings[0][1], .1), y); }); });
    for (let j = 1; j < row.length; j++) for (let i = 0; i < sides; i++) this.I.push(row[j - 1][i], row[j][i + 1], row[j - 1][i + 1], row[j - 1][i], row[j][i], row[j][i + 1]);
    if (top) this.disc(x, z, rings.at(-1)[0], rings.at(-1)[1], top, lid, sides);
  }
  disc(x, z, y, r, colour, made = 0, sides = this.fine ? 20 : 10, rise = 0) { const k = rgb(colour), mid = this.point([x, y + rise, z], [0, 1, 0], k, made, 0, 0), e = Array.from({ length: sides + 1 }, (_, i) => { const t = i / sides * 2 * PI; return this.point([x + cos(t) * r, y, z + sin(t) * r], unit([cos(t) * rise, r, sin(t) * rise]), k, made, cos(t) * r, sin(t) * r); }); for (let i = 0; i < sides; i++) this.I.push(mid, e[i + 1], e[i]); }
  done() { return { position: list(new Float32Array(this.P)), normal: list(new Float32Array(this.N)), tint: list(new Uint8Array(this.T), 4, true), own: list(new Float32Array(this.U), 2), index: list(new Uint16Array(this.I), 1), faces: this.I.length / 3 }; }
}
const DARK = '#23272a', STEEL = '#8d9293';

const SHAPES = {
  /** A crane that lifts containers off ships: x runs along the quay, +z out over the water. Portal of 27 m, boom of about 62 m beyond it, 80 m to the top of the mast; its colour is its own. The boom is down. */
  crane(k) {
    const O = '#ffffff', own = M.OWN, H = 44, w = 13.5, leg = k.fine ? 1.7 : 2.2, zs = [-27, 0];
    for (const x of [-w, w]) { for (const z of zs) { k.beam([x, .6, z], [x, H + 6, z], leg, leg, O, own); k.box(x - 4.6, x + 4.6, .0, 1.9, z - .8, z + .8, DARK); } k.beam([x, 15, zs[0]], [x, 15, zs[1]], 1.5, 2, O, own); k.beam([x, H + 5, zs[0] - 1], [x, H + 5, zs[1] + 1], 1.4, 1.8, O, own); if (k.fine) k.beam([x, 16, zs[0]], [x, H + 4, zs[1]], .8, .8, O, own); k.beam([x, H + 6, 0], [x * .45, 76, -3], 1.3, 1.3, O, own); k.beam([x, H + 6, zs[0]], [x * .45, 76, -3], .9, .9, O, own); }
    for (const z of zs) { k.beam([-w, 15, z], [w, 15, z], 1.5, 2, O, own); k.beam([-w, H + 5, z], [w, H + 5, z], 1.6, 2.2, O, own); if (k.fine) k.beam([-w, 3, z], [w, 3, z], 1.4, 1.8, O, own); } k.beam([-w * .45, 76, -3], [w * .45, 76, -3], 1.2, 1.2, O, own);
    for (const x of [-3.4, 3.4]) { k.beam([x, H, -46], [x, H, 62], 1.1, 2.4, O, own); if (k.fine) for (const [z, y] of [[34, 76], [60, 76], [-44, 76]]) k.beam([x * .9, H + 1.4, z], [x * .6, y, -3], .35, .35, O, own); }
    if (!k.fine) for (const z of [34, 60, -44]) k.beam([0, H + 1.4, z], [0, 76, -3], .5, .5, O, own); for (let z = -40; z < 62; z += k.fine ? 9 : 25) k.beam([-3.4, H - .4, z], [3.4, H - .4, z], .6, .8, O, own);
    k.box(-4.2, 4.2, H + 1.6, H + 7.4, -39, -26, '#d9dcd8', M.PAINT, { top: '#c3c6c2', below: true }); k.box(-2.2, 2.2, H - 4.6, H - 1.4, 22, 27, '#dfe3e0', M.WINDOWS, { top: '#b8bcb8', below: true }); if (k.fine) { for (const x of [-1.5, 1.5]) k.beam([x, H - 2, 24], [x, 25, 24], .12, .12, DARK); k.box(-6.1, 6.1, 24, 25, 22.8, 25.2, '#d8a21c', 0, { below: true }); for (const x of [-w, w]) k.box(x - .3, x + .3, H + 7, H + 7.7, -.3, .3, '#ff2a1c', M.RED); }
    k.box(-.5, .5, 77, 77.8, -3.5, -2.5, '#ff2a1c', M.RED);
  },
  /** A gantry on rubber wheels over six rows of boxes and a lane, 26 m wide and 21 m high. x: along the rows. */
  gantry(k) {
    const O = '#ffffff', own = M.OWN; for (const z of [-12.2, 12.2]) { for (const x of [-4.4, 4.4]) k.beam([x, 1.4, z], [x * .8, 20, z], .9, .9, O, own); k.beam([-6.2, 1.9, z], [6.2, 1.9, z], .9, 1.1, O, own); if (k.fine) for (const x of [-5.6, -3.6, 3.6, 5.6]) k.box(x - .8, x + .8, 0, 1.6, z - .35, z + .35, '#17191a'); else k.box(-6.4, 6.4, 0, 1.3, z - .3, z + .3, '#17191a'); k.box(-3.9, 3.9, 19.4, 20.4, z - .5, z + .5, O, own); }
    for (const x of [-3.2, 3.2]) k.beam([x, 20.8, -13], [x, 20.8, 13], .9, 1.7, O, own); k.box(-3, 3, 21.7, 23.2, 2, 6, '#c9cdca', 0); k.box(1.2, 3.2, 17.4, 19.8, 2.6, 5, '#dde1de', M.WINDOWS, { below: true }); if (k.fine) for (const x of [-2, 2]) k.beam([x, 21, 4], [x, 12, 4], .1, .1, DARK); k.box(-6.1, 6.1, 11.2, 12, 2.8, 5.2, '#d8a21c', 0, { below: true }); k.box(-3.2, 3.2, 2.6, 4.6, -13.3, -12.6, '#c9cdca', 0);
  },
  /** Containers, one metre in each direction: scaled to length, height and width. */
  stack(k) { k.box(-.5, .5, 0, 1, -.5, .5, '#ffffff', M.STACK, { ends: M.STACK }); },
  /** A tank, one metre in radius and one high. */
  tank(k) {
    const n = k.fine ? 32 : 16; k.round(0, 0, [[0, 1], [1, 1]], '#ffffff', M.TANK, n); k.disc(0, 0, 1, 1, '#ffffff', M.LID, n);
    if (k.fine) { const m = 14; for (let i = 0; i < m; i++) { const a = [i, i + 1].map(j => .3 + j / m * 2.1), y = [i, i + 1].map(j => .02 + j / m * .98); const at = (j, r, up) => [cos(a[j]) * r, y[j] + up, sin(a[j]) * r]; k.quad(at(0, 1.045, 0), at(1, 1.045, 0), at(1, 1, 0), at(0, 1, 0), '#9a9c98'); k.quad(at(1, 1.045, 0), at(0, 1.045, 0), at(0, 1.045, .05), at(1, 1.045, .05), '#9a9c98', M.GRID); } }   // stairs around it
  },
  /** A round basin of a sewage works, one metre in radius; heights in metres. */
  basin(k) { const n = k.fine ? 40 : 20; k.round(0, 0, [[0, 1], [1, 1]], '#b9b6ab', M.CONCRETE, n); const a = rgb('#c6c3b8'); let was; for (let i = 0; i <= n; i++) { const t = i / n * 2 * PI, q = [1, .955].map(r => k.point([cos(t) * r, 1, sin(t) * r], [0, 1, 0], a, M.CONCRETE, i, r)); if (was) k.I.push(was[0], was[1], q[1], was[0], q[1], q[0]); was = q; } k.disc(0, 0, .62, .96, '#4a5140', M.WATER, n); k.box(-.96, .06, 1, 1.5, -.018, .018, '#a9aca8', 0); k.round(0, 0, [[.6, .05], [2, .05]], '#9da09c', 0, 8, '#8d908c'); },
  /** A basin with straight sides, one metre long and wide: a rim, a wall in the middle, water. */
  pool(k) { for (const s of [-1, 1]) { k.box(-.5, .5, 0, 1, s > 0 ? .478 : -.5, s > 0 ? .5 : -.478, '#b9b6ab', M.CONCRETE); k.box(s > 0 ? .492 : -.5, s > 0 ? .5 : -.492, 0, 1, -.478, .478, '#b9b6ab', M.CONCRETE); } k.quad([-.492, .55, .478], [.492, .55, .478], [.492, .55, -.478], [-.492, .55, -.478], '#3f463a', M.WATER); },
  /** A railcar, one metre long, 3.05 wide: ends dark, sides of steel. The colour is that of its stripe; blue-white ones and red ones come from the same shape. */
  car(k) {
    const s = 1.525, r = [[-s, 1.12], [-s, 3.15], [-s * .86, 3.62], [-s * .45, 3.88], [s * .45, 3.88], [s * .86, 3.62], [s, 3.15], [s, 1.12]], roof = k.fine ? r : [r[0], r[1], [-s * .6, 3.86], [s * .6, 3.86], r[6], r[7]]; let u = 0;
    for (let i = 0; i + 1 < roof.length; i++) { const a = roof[i], b = roof[i + 1], side = i === 0 || i === roof.length - 2, l = hypot(b[0] - a[0], b[1] - a[1]), up = [side && i ? 3.15 : side ? 1.12 : u, side && i ? 1.12 : side ? 3.15 : u + l]; k.quad([-.495, a[1], a[0]], [-.495, b[1], b[0]], [.495, b[1], b[0]], [.495, a[1], a[0]].slice(), '#c9cccd', side ? M.CAR : M.CARTOP, [0, up[0], 0, up[1], 1, up[1], 1, up[0]]); u += side ? 0 : l; }
    for (const e of [-.495, .495]) { const c = roof.map(([z, y]) => [e, y, z]), n = [Math.sign(e), 0, 0], q = c.map(p => k.point(p, n, rgb('#3c4043'), 0, p[2], p[1])); for (let i = 1; i + 1 < q.length; i++) e < 0 ? k.I.push(q[0], q[i], q[i + 1]) : k.I.push(q[0], q[i + 1], q[i]); }
    k.box(-.49, .49, .45, 1.12, -1.25, 1.25, '#1c1e20', 0, { top: null });
  },
  /** A box car or tank car's box: freight. */
  wagon(k) { k.box(-.485, .485, 1.15, 4.4, -1.5, 1.5, '#ffffff', M.BANDS, { lid: M.OWN }); k.box(-.45, .45, .3, 1.15, -1.1, 1.1, '#1a1b1c', 0, { top: null }); },
  tanker(k) { const n = k.fine ? 12 : 7, c = rgb('#ffffff'); let was; for (let i = 0; i <= n; i++) { const t = i / n * 2 * PI, q = [-.44, .44].map(x => k.point([x, 2.75 + sin(t) * 1.5, cos(t) * 1.5], [0, sin(t), cos(t)], c, M.OWN, x, t)); if (was) k.I.push(was[0], was[1], q[1], was[0], q[1], q[0]); was = q; } for (const x of [-.44, .44]) { const m = k.point([x, 2.75, 0], [Math.sign(x), 0, 0], c, M.OWN), e = Array.from({ length: n + 1 }, (_, i) => k.point([x, 2.75 + sin(i / n * 2 * PI) * 1.5, cos(i / n * 2 * PI) * 1.5], [Math.sign(x), 0, 0], c, M.OWN)); for (let i = 0; i < n; i++) x < 0 ? k.I.push(m, e[i], e[i + 1]) : k.I.push(m, e[i + 1], e[i]); } k.box(-.49, .49, .5, 1.15, -1.2, 1.2, '#1a1b1c', 0); k.box(-.05, .05, 4.2, 4.9, -.6, .6, '#2a2c2e', 0); },
  /** A diesel or electric engine, 21 m. */
  engine(k) { k.box(-10.4, 10.4, .5, 1.5, -1.4, 1.4, '#1b1d1f'); k.box(-9.6, 5.6, 1.5, 4.5, -1.1, 1.1, '#ffffff', M.BANDS, { lid: M.OWN }); k.box(5.6, 8.4, 1.5, 4.75, -1.5, 1.5, '#ffffff', M.WINDOWS, { top: '#8a8d8d' }); k.box(8.4, 10.2, 1.5, 3.1, -1.1, 1.1, '#ffffff', M.OWN); if (k.fine) for (const x of [-7, -4, -1]) k.round(x, 0, [[4.5, .75], [4.75, .75]], '#2c2f31', 0, 10, '#17191a'); },
  /** A city bus of 12.2 m, blue with a white roof. */
  bus(k) { k.box(-6.1, 6.1, .32, 2.95, -1.28, 1.28, '#ffffff', M.BUS, { lid: M.BUSTOP, top: '#dfe2e2' }); if (k.fine) { k.box(-5.4, -3.4, 2.95, 3.3, -.95, .95, '#c9cdce'); k.box(-1.2, 1.6, 2.95, 3.25, -.9, .9, '#d5d8d8'); k.box(-5.9, 5.9, .05, .32, -1.1, 1.1, '#111213', 0, { top: null }); } },
  /** A tractor-trailer's trailer or a box truck, one metre long. */
  trailer(k) { k.box(-.5, .5, 1.25, 4.05, -1.28, 1.28, '#ffffff', M.OWN); k.box(-.46, -.16, 0, 1.25, -1.15, 1.15, '#17181a', 0, { top: null }); if (k.fine) k.box(.28, .32, .1, 1.25, -1, 1, '#2a2c2e', 0, { top: null }); },
  /** What serves a plane: a tug with three carts of bags; a lorry whose box is lifted to the door; a tanker. */
  carts(k) { k.box(3.2, 6, .3, 1.15, -.75, .75, '#e2e4e2'); k.box(3.4, 4.4, 1.15, 1.75, -.6, .6, '#24292c'); for (let i = 0; i < 3; i++) { const x = 1.2 - i * 3.4; k.box(x - 1.45, x + 1.45, .35, .6, -.8, .8, '#3f4447'); k.box(x - 1.4, x + 1.4, .6, 1.5, -.72, .72, ['#6b5646', '#3f5267', '#77736a'][i], M.HEAP); if (k.fine) k.box(x - 1.45, x + 1.45, 2, 2.1, -.8, .8, '#b9bdbd', 0, { below: true }); } },
  lift(k) { k.box(-4, 4, .5, 1.1, -1.15, 1.15, '#202325'); k.box(2.4, 4.2, .6, 2.6, -1.15, 1.15, '#e8eaea', M.WINDOWS); if (k.fine) for (const s of [-1, 1]) { k.beam([-2.5, 1.1, s], [1.5, 2.9, s], .15, .15, '#5b6063'); k.beam([1.5, 1.1, s], [-2.5, 2.9, s], .15, .15, '#5b6063'); } k.box(-3.9, 2.2, 2.9, 5.3, -1.2, 1.2, '#ffffff', M.OWN, { below: true, lid: 0, top: '#dfe2e2' }); },
  fuel(k) { k.box(-5, 5, .5, 1.1, -1.15, 1.15, '#202325'); k.box(3.2, 5.1, .6, 2.7, -1.2, 1.2, '#e8eaea', M.WINDOWS); const n = 8, c = rgb('#d4d7d6'); let was; for (let i = 0; i <= n; i++) { const t = i / n * 2 * PI, q = [-4.9, 2.9].map(x => k.point([x, 2.1 + sin(t) * 1.05, cos(t) * 1.25], [0, sin(t), cos(t)], c, 0)); if (was) k.I.push(was[0], was[1], q[1], was[0], q[1], q[0]); was = q; } k.quad([-4.9, 1.1, -1.2], [-4.9, 1.1, 1.2], [-4.9, 3, .8], [-4.9, 3, -.8], '#b9bdbc'); },
  /** A chimney of one metre radius at its foot and one metre height, narrower at the top; ladder and lamps by the shader. */
  chimney(k) { k.round(0, 0, [[0, 1], [.5, .87], [1, .76]], '#ffffff', M.BANDS, k.fine ? 18 : 10, '#1a1a19'); },
  /** A heap of sand, stone or salt, one metre in radius and height. */
  heap(k) { const n = k.fine ? 18 : 9, rings = [[1, 0], [.8, .23], [.5, .62], [.2, .93], [0, 1]], c = rgb('#ffffff'); let was; rings.forEach(([r, y], j) => { const row = Array.from({ length: n + 1 }, (_, i) => { const t = (i % n) / n * 2 * PI, wob = 1 + .11 * sin(t * 3 + 1) + .07 * sin(t * 5 + j); return k.point([cos(t) * r * wob, y, sin(t) * r * wob], unit([cos(t) * .75, .66, sin(t) * .75]), c, M.HEAP, i, y); }); if (was) for (let i = 0; i < n; i++) k.I.push(was[i], row[i + 1], was[i + 1], was[i], row[i], row[i + 1]); was = row; }); },
  /** A small helicopter, 11 m, on its skids. */
  copter(k) {
    const n = k.fine ? 10 : 6, ring = [[2.6, .1, 1.1], [2.2, .55, 1.25], [1.2, .85, 1.45], [-.4, .9, 1.5], [-1.5, .55, 1.65], [-2.2, .24, 1.85], [-6.2, .13, 2.1]], c = rgb('#ffffff'); let was;
    ring.forEach(([x, r, y], j) => { const row = Array.from({ length: n + 1 }, (_, i) => { const t = i / n * 2 * PI; return k.point([x, y + sin(t) * r, cos(t) * r], [j < 2 ? .6 : 0, sin(t), cos(t)], c, j < 3 && sin(t) > -.2 ? M.GLASS : M.OWN, x, t); }); if (was) for (let i = 0; i < n; i++) k.I.push(was[i], row[i + 1], was[i + 1], was[i], row[i], row[i + 1]); was = row; });
    k.quad([-5.6, 2.1, 0], [-6.4, 2.1, 0], [-6.9, 3.4, 0], [-6.3, 3.4, 0], '#ffffff', M.OWN); k.box(-.9, .5, 2.3, 2.75, -.4, .4, '#ffffff', M.OWN); k.box(-.1, .1, 2.7, 3.05, -.1, .1, '#2b2e30'); for (const [a, b] of [[5.2, .16], [.16, 5.2]]) k.box(-a, a, 3.05, 3.1, -b, b, '#26292b', 0, { below: true }); for (const s of [-1, 1]) { k.box(-1.6, 1.9, .05, .13, s * 1.05 - .05, s * 1.05 + .05, '#33373a'); for (const x of [-.8, 1]) k.beam([x, .1, s * 1.05], [x, .9, s * .5], .08, .08, '#33373a'); }
  },
  /** The marked square of a helipad, one metre wide. */
  pad(k) { k.quad([-.5, .06, .5], [.5, .06, .5], [.5, .06, -.5], [-.5, .06, -.5], '#6f7274', M.PAD, [-.5, -.5, .5, -.5, .5, .5, -.5, .5]); },
  /** A transformer with its coolers and three insulators. */
  transformer(k) { k.box(-2.4, 2.4, .3, 3.4, -1.4, 1.4, '#8d9492', M.BANDS); for (const s of [-1, 1]) k.box(-2, 2, .6, 3, s * 1.9 - .4, s * 1.9 + .4, '#7b8280', M.GRID); for (const x of [-1.5, 0, 1.5]) k.round(x, 0, [[3.4, .22], [5.2, .12]], '#6b4a3c', 0, 6, '#6b4a3c'); },
  /** Steel gates of a switchyard, 14 m wide and 11 m high, with their wires. */
  gate(k) { for (const z of [-7, 7]) k.beam([0, 0, z], [0, 11, z], .8, .8, '#8b908f', M.LATTICE); k.beam([0, 10.4, -7], [0, 10.4, 7], .9, .9, '#8b908f', M.LATTICE); for (const z of [-4.5, 0, 4.5]) { k.beam([0, 9.8, z], [0, 7.8, z], .22, .22, '#6b4a3c'); } }
  ,
  /** A lattice mast of a high-voltage line, 34 m high, its arms across the line. */
  pylon(k) {
    const C = '#ffffff', L = M.OWN, t = k.fine ? .28 : .42, foot = 3.4, neck = .8; for (const a of [-1, 1]) for (const b of [-1, 1]) k.beam([a * foot, 0, b * foot], [a * neck, 21, b * neck], t, t, C, L); for (const a of [-1, 1]) for (const b of k.fine ? [-1, 1] : [0]) k.beam([a * neck, 21, b * neck], [a * .3, 34, b * .3], t, t, C, L);
    for (const [y, w] of [[21.5, 7.6], [25.5, 6.4], [29.5, 5.2]]) for (const s of [-1, 1]) { k.beam([0, y, s * .6], [0, y + .3, s * w], t * .9, t * .9, C, L); k.beam([0, y + 2, s * .5], [0, y + .4, s * w], t * .6, t * .6, C, L); if (k.fine) k.beam([0, y + .2, s * w], [0, y - 1.6, s * w], .16, .16, '#5d4a40'); }
    if (k.fine) for (const [y0, y1] of [[0, 7], [7, 13], [13, 17.5], [17.5, 21]]) { const r = y => foot + (neck - foot) * y / 21, [p, q] = [r(y0), r(y1)]; for (const s of [-1, 1]) { k.beam([-p, y0, s * p], [q, y1, s * q], .15, .15, C, L); k.beam([p, y0, s * p], [-q, y1, s * q], .15, .15, C, L); k.beam([s * p, y0, -p], [s * q, y1, q], .15, .15, C, L); k.beam([s * p, y0, p], [s * q, y1, -q], .15, .15, C, L); } }
  },
  /** Six wires from mast to mast, one metre long, hanging one metre; how much higher than the lowest two each pair is stands in `own`, since the sag is stretched. */
  wire(k) { const n = k.fine ? 10 : 5; for (const [y, w] of [[0, 7.6], [4, 6.4], [8, 5.2]]) for (const z of [-w, w]) for (let i = 0; i < n; i++) { const [a, b] = [i, i + 1].map(j => { const t = j / n; return [t - .5, 1 - 4 * t * (1 - t), z]; }); k.quad([a[0], a[1], a[2] - .06], [b[0], b[1], b[2] - .06], [b[0], b[1], b[2] + .06], [a[0], a[1], a[2] + .06], '#33373a', M.WIRE, [y, 0, y, 0, y, 0, y, 0]); } },
  /** A wall of wooden piles at a ferry slip, one metre long, high and wide. */
  rack(k) { k.box(-.5, .5, 0, 1, -.5, .5, '#ffffff', M.WOOD); },
  /** A harbour crane on a portal that turns: 9 m to the platform, a jib of 34 m. */
  jib(k) {
    const O = '#ffffff', own = M.OWN, t = k.fine ? .7 : .9; for (const x of [-4.2, 4.2]) { for (const z of [-4.2, 4.2]) { k.beam([x, .4, z], [x * .55, 9, z * .55], t, t, O, own); k.box(x - 1, x + 1, 0, .9, z - .5, z + .5, DARK); } k.beam([x * .85, 2.6, -4], [x * .85, 2.6, 4], .5, .6, O, own); }
    k.box(-2.9, 2.9, 8.7, 9.5, -2.9, 2.9, O, own, { below: true }); k.box(-5.2, 1.8, 9.9, 13.4, -1.8, 1.8, O, own, { below: true, top: '#a8aba6' }); k.box(1.8, 3.4, 10.4, 13, -1.8, -.2, '#dfe3e0', M.WINDOWS, { below: true }); k.box(-6.8, -5.2, 9.9, 12.2, -1.6, 1.6, '#55595a', M.CONCRETE, { below: true });
    for (const z of [-1.2, 1.2]) { k.beam([-2.6, 13.4, z], [-1, 21, z * .4], .45, .45, O, own); k.beam([1.6, 13, z], [-1, 21, z * .4], .4, .4, O, own); k.beam([2, 11.6, z], [25, 34, z * .25], .55, .7, O, own); } if (k.fine) for (let i = 1; i < 9; i++) { const u = i / 9, w = 1.2 * (1 - .75 * u); k.beam([2 + 23 * u, 11.6 + 22.4 * u, -w], [2 + 23 * (u + .08), 11.6 + 22.4 * (u + .08), w], .22, .22, O, own); }
    k.beam([-1, 21, 0], [25, 34, 0], .14, .14, DARK); k.beam([25, 34, 0], [25, 12, 0], .12, .12, DARK); k.box(24.5, 25.5, 11, 12, -.5, .5, '#d8a21c', 0, { below: true });
  },
  /** A water tower: a ball on a stem that widens at the foot; one metre in radius and height. */
  ball(k) { k.round(0, 0, [[0, .55], [.10, .28], [.55, .22], [.62, .5], [.70, .86], [.81, 1], [.90, .86], [.97, .5], [1, .02]], '#ffffff', M.OWN, k.fine ? 20 : 10); },
  /** A cabin of the tramway, red, hung from its trolley 7 m above. */
  cabin(k) { k.box(-3.3, 3.3, -9.2, -8.4, -1.95, 1.95, '#a8201f'); k.box(-3.3, 3.3, -8.4, -6.9, -1.95, 1.95, '#2a3338', M.GLASS); k.box(-3.3, 3.3, -6.9, -6.2, -1.95, 1.95, '#b3231f', 0, { below: true, top: '#d9dcd9' }); for (const s of [-1, 1]) k.beam([0, -6.2, s * .5], [0, -.3, s * .3], .28, .28, '#8c9192'); k.box(-2.9, 2.9, -.5, .2, -.95, .95, '#54595b'); }
};
/** One shape as lists for maker.js. */
export function workShape(name, fine) { const k = new Kit(fine); SHAPES[name](k); return k.done(); }

/** Jet bridges: [[plane's end first?, [x, y, ...]], ...] as in works.json, in metres of the map. Each goes from the terminal on posts to a round neck, then as a tunnel on wheels to the plane's door. */
export function jetBridges(all) {
  const k = new Kit(), W = 1.55; let n = 0;
  for (const [flip, pts] of all) {
    const p = flip ? pts.slice().reverse() : pts, end = p.length - 1; if (end < 1) continue; const L = [0]; for (let i = 1; i <= end; i++) L.push(L[i - 1] + hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); const long = L[end], tone = ['#d6d8d5', '#c3c8c9', '#dcd9cf', '#b4bbbf'][n++ % 4];
    for (let i = 0; i < end; i++) {
      const [x0, y0] = p[i], [x1, y1] = p[i + 1], l = L[i + 1] - L[i]; if (l < .6) continue; const dx = (x1 - x0) / l, dy = (y1 - y0) / l, at = (s, side, up) => [x0 + dx * s - dy * side, up, -(y0 + dy * s + dx * side)], low = s => 4.5 - 1.0 * max(0, (L[i] + s) / long - .35), a = 0, b = l, w = i === end - 1 ? W : W + .15, main = l > 9;
      for (const [f, t, wide, tall] of main && i === end - 1 ? [[0, l * .5, W + .2, 3.0], [l * .5, l, W, 2.7]] : [[a, b, w, 2.9]]) {
        const [u, v] = [low(f), low(t)], c = tone; k.quad(at(f, -wide, u), at(t, -wide, v), at(t, -wide, v + tall), at(f, -wide, u + tall), c, M.TUNNEL); k.quad(at(t, wide, v), at(f, wide, u), at(f, wide, u + tall), at(t, wide, v + tall), c, M.TUNNEL); k.quad(at(f, -wide, u + tall), at(t, -wide, v + tall), at(t, wide, v + tall), at(f, wide, u + tall), '#c9ccca', M.TUNNEL, [0, 9, t - f, 9, t - f, 9, 0, 9]); k.quad(at(f, wide, u), at(t, wide, v), at(t, -wide, v), at(f, -wide, u), '#6d7274'); k.quad(at(t, -wide, v), at(t, wide, v), at(t, wide, v + tall), at(t, -wide, v + tall), DARK); k.quad(at(f, wide, u), at(f, -wide, u), at(f, -wide, u + tall), at(f, wide, u + tall), c);
      }
      const post = (s, r) => k.round(at(s, 0, 0)[0], at(s, 0, 0)[2], [[0, r], [low(s) + .1, r]], '#8f9492', 0, 7); if (i && L[i] < long - 4) { k.round(at(0, 0, 0)[0], at(0, 0, 0)[2], [[low(0) - .2, 2.3], [low(0) + 3.2, 2.3]], tone, 0, 10, '#c9ccca'); post(0, .45); }
      if (main) { const s = i === end - 1 ? l * .72 : l * .5; if (i === end - 1) { k.beam(at(s, -2.0, .55), at(s, 2.0, .55), .6, .5, '#5b6063'); for (const e of [-1.9, 1.9]) { k.beam(at(s, e, .3), at(s, e, low(s) + 2.2), .35, .35, '#a9adab'); k.box(at(s, e, 0)[0] - .5, at(s, e, 0)[0] + .5, 0, 1, at(s, e, 0)[2] - .5, at(s, e, 0)[2] + .5, '#17191a'); } } else post(s, .4); }
      if (i === end - 1) { const q = at(l, 0, 0), h = low(l); k.round(q[0], q[2], [[h - .1, 2.1], [h + 2.9, 2.1]], tone, M.WINDOWS, 8, '#b9bdbb'); }
    }
  } const out = k.done(); if (k.P.length / 3 > 65535) out.index = list(new Uint32Array(k.I), 1); return out;
}

/** The aerial tramway to Roosevelt Island: towers and ropes. pts: its stations and towers from OpenStreetMap; high: metres above the ground of the ropes there. Towers are two leaning legs with a head on which the ropes lie; their shape is by eye. */
export function tramway(pts, high) {
  const k = new Kit(), C = '#c9c0ad', n = pts.length, TRACK = 4.6;
  for (let i = 1; i < n - 1; i++) {
    const [x, y] = pts[i], a = pts[i - 1], b = pts[i + 1], l = hypot(b[0] - a[0], b[1] - a[1]), dx = (b[0] - a[0]) / l, dy = (b[1] - a[1]) / l, H = high[i], at = (s, side, up) => [x + dx * s - dy * side, up, -(y + dy * s + dx * side)], foot = H * .115;
    for (const e of [-1, 1]) { for (const f of [-1, 1]) k.beam(at(f * foot, e * 7.4, 0), at(f * 1.3, e * 2.9, H - 3.4), 1.7, 1.7, C); for (const t of [.38, .70]) { const r = foot + (1.3 - foot) * t, w = 7.4 + (2.9 - 7.4) * t, h = (H - 3.4) * t; k.beam(at(-r, e * w, h), at(r, e * w, h), .9, .9, C); } }
    for (const t of [.38, .70]) { const r = foot + (1.3 - foot) * t, w = 7.4 + (2.9 - 7.4) * t, h = (H - 3.4) * t; for (const f of [-1, 1]) k.beam(at(f * r, -w, h), at(f * r, w, h), .8, .9, C); }
    for (const f of [-1.4, 1.4]) k.beam(at(f, -8.2, H - 2.6), at(f, 8.2, H - 2.6), 1.1, 1.9, C); for (const e of [-1, 1]) for (const g of [-.75, .75]) k.beam(at(-5.2, e * TRACK + g, H - .3), at(5.2, e * TRACK + g, H - .3), .4, .8, '#5c6164'); k.beam(at(-3.5, 0, H - 1.4), at(3.5, 0, H - 1.4), 9.8, .25, '#777c7d', M.GRID); k.box(...[at(0, 0, 0)[0] - .3, at(0, 0, 0)[0] + .3, H + .4, H + 1.1, at(0, 0, 0)[2] - .3, at(0, 0, 0)[2] + .3], '#ff2a1c', M.RED);
    for (const e of [-1, 1]) k.box(at(0, e * 7.4, 0)[0] - 7, at(0, e * 7.4, 0)[0] + 7, 0, 1.2, at(0, e * 7.4, 0)[2] - 2.4, at(0, e * 7.4, 0)[2] + 2.4, '#a9a69c', M.CONCRETE);
  }
  for (let i = 0; i + 1 < n; i++) { const [a, b] = [pts[i], pts[i + 1]], l = hypot(b[0] - a[0], b[1] - a[1]), dx = (b[0] - a[0]) / l, dy = (b[1] - a[1]) / l, m = max(2, Math.round(l / 30)); for (const e of [-1, 1]) for (const g of [-.75, .75, 0]) for (let j = 0; j < m; j++) { const p = [j, j + 1].map(q => { const t = q / m, side = e * TRACK + g; return [a[0] + dx * l * t - dy * side, high[i] + (high[i + 1] - high[i]) * t - sag(l, t) - (g ? 0 : 1.2), -(a[1] + dy * l * t + dx * side)]; }); k.beam(p[0], p[1], .11, .11, '#3b3f41', M.LATTICE); } }
  return k.done();
}
/** How far a rope hangs down between two towers l metres apart, at the share t of the way. */
export const sag = (l, t) => 4 * t * (1 - t) * l * l / 9500;
