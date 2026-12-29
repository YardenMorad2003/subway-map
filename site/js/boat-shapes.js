// The shapes of boats, drawn in code: +x is ahead, y up from the water, in metres. boats.js puts them on the water.
//
// Every corner has a colour, what it is MADE of, and its place on its wall (metres along, metres up), from which the shader draws windows, railings and containers, so that a deck house costs a few triangles.
import * as THREE from 'three';

export const MADE = { PAINT: 0, GLASS: 1, WHITE: 2, RED: 3, GREEN: 4, OWN: 5, RAIL: 6, PANES: 7, TALL: 8, SAIL: 9, BOXES: 10, DECK: 11, RUBBER: 12, HULL: 13, PORTS: 14, NET: 15 };
const M = MADE, rgb = c => { const v = parseInt(c.length < 7 ? c.slice(1).replace(/./g, '$&$&') : c.slice(1), 16); return [v >> 16, v >> 8 & 255, v & 255]; };

class Kit {
  constructor(fine) { this.fine = fine; this.P = []; this.N = []; this.T = []; this.U = []; this.I = []; }
  point(p, n, c, made, u = 0, v = 0) { this.P.push(...p); this.N.push(...n); this.T.push(...c, made * 16 + 4); this.U.push(u, v); return this.P.length / 3 - 1; }
  /** Four corners in turn, seen from outside against the clock. */
  quad(a, b, c, d, colour, made = 0, uv = null) {
    const n = new THREE.Vector3().subVectors(new THREE.Vector3(...c), new THREE.Vector3(...a)).cross(new THREE.Vector3().subVectors(new THREE.Vector3(...d), new THREE.Vector3(...b))).normalize().toArray(), k = rgb(colour), l = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]), h = Math.hypot(d[0] - a[0], d[1] - a[1], d[2] - a[2]), t = uv || [0, 0, l, 0, l, h, 0, h];
    const q = [a, b, c, d].map((p, i) => this.point(p, n, k, made, t[i * 2], t[i * 2 + 1])); this.I.push(q[0], q[1], q[2], q[0], q[2], q[3]);
  }
  box(x0, x1, y0, y1, z0, z1, colour, made = 0, floor = false) {
    this.quad([x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], colour, made); this.quad([x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], colour, made); this.quad([x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], colour, made); this.quad([x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], colour, made);
    this.quad([x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], colour, made); if (floor) this.quad([x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], colour, made);
  }
  /** Walls along an outline [[x, z], ...] on the right-hand side, mirrored to the left, with a roof. `lean`: how far the top is drawn in. */
  house(half, y0, y1, colour, { made = 0, roof = colour, lean = 0, front = made, over = 0 } = {}) {
    const all = [...half, ...half.slice().reverse().map(([x, z]) => [x, -z])].filter(([x, z], i, a) => i === 0 || Math.hypot(x - a[i - 1][0], z - a[i - 1][1]) > .01), n = all.length, mid = (half[0][0] + half[half.length - 1][0]) / 2, top = all.map(([x, z]) => [x - Math.sign(x - mid) * lean, z - Math.sign(z) * Math.min(lean, Math.abs(z)) * .4]); let u = 0;
    for (let i = 0; i < n; i++) { const j = (i + 1) % n, a = all[i], b = all[j], c = top[j], d = top[i], l = Math.hypot(b[0] - a[0], b[1] - a[1]), steep = Math.abs(b[0] - a[0]) < Math.abs(b[1] - a[1]); if (l < .02) continue; this.quad([b[0], y0, b[1]], [a[0], y0, a[1]], [d[0], y1, d[1]], [c[0], y1, c[1]], colour, steep ? front : made, [u + l, 0, u, 0, u, y1 - y0, u + l, y1 - y0]); u += l; }
    if (roof) this.deck(over ? top.slice(0, half.length).map(([x, z]) => [x + Math.sign(x - mid) * over, z + over]) : top.slice(0, half.length), y1, roof, over ? .16 : 0);
  }
  /** A flat deck by the right half of its outline, from stern to bow; `thick` gives it an edge. */
  deck(half, y, colour, thick = 0, made = 0) {
    const k = rgb(colour), row = half.map(([x, z]) => [this.point([x, y + thick, z], [0, 1, 0], k, made, x, z), this.point([x, y + thick, -z], [0, 1, 0], k, made, x, -z)]); for (let i = 0; i + 1 < row.length; i++) this.I.push(row[i][0], row[i + 1][0], row[i + 1][1], row[i][0], row[i + 1][1], row[i][1]);
    if (thick) { const o = [...half, ...half.slice().reverse().map(([x, z]) => [x, -z])]; o.forEach(([x, z], i) => { const [a, b] = o[(i + 1) % o.length]; if (Math.hypot(x - a, z - b) > .02) this.quad([a, y, b], [x, y, z], [x, y + thick, z], [a, y + thick, b], colour); }); this.under(half, y, colour); }
  }
  under(half, y, colour) { const k = rgb(colour), row = half.map(([x, z]) => [this.point([x, y, z], [0, -1, 0], k, 0), this.point([x, y, -z], [0, -1, 0], k, 0)]); for (let i = 0; i + 1 < row.length; i++) this.I.push(row[i][0], row[i + 1][1], row[i + 1][0], row[i][0], row[i][1], row[i + 1][1]); }
  /** A hull through its ribs [x, half width at the water, half width at the deck, height of the deck], from stern to bow. */
  hull(ribs, colour, { deck = '#8d9294', bulwark = 0, z = 0, stripe = null } = {}) {
    const k = rgb(colour), cols = ribs.map(([x, w, d, h], i) => { const a = ribs[Math.max(0, i - 1)], b = ribs[Math.min(ribs.length - 1, i + 1)], lean = -(b[2] - a[2]) / Math.max(b[0] - a[0], .1); return [[-1, w * .86], [0, w], [h * .55, w + (d - w) * .62], [h + bulwark, d]].map(([y, half]) => [1, -1].map(s => { const n = new THREE.Vector3(Math.max(lean, -.2), -(d - w) / Math.max(h, 1) * .7, s).normalize().toArray(); return this.point([x + (i === ribs.length - 1 ? y / Math.max(h, 1) * (ribs.rake || 0) : 0), y, z + half * s], n, k, M.HULL, x, y); })); });
    for (let i = 0; i + 1 < cols.length; i++) for (let j = 0; j < 3; j++) { const [a, b, c, d] = [cols[i][j], cols[i + 1][j], cols[i + 1][j + 1], cols[i][j + 1]]; this.I.push(a[0], b[0], c[0], a[0], c[0], d[0], a[1], c[1], b[1], a[1], d[1], c[1]); }
    const [x, w, d, h] = ribs[0]; this.quad([x, -1, z - w * .86], [x, -1, z + w * .86], [x, h + bulwark, z + d], [x, h + bulwark, z - d], colour, M.HULL, [0, -1, 1, -1, 1, h, 0, h]); const e = ribs[ribs.length - 1]; if (e[2] > .3) this.quad([e[0], -1, z + e[1]], [e[0], -1, z - e[1]], [e[0] + (ribs.rake || 0), e[3] + bulwark, z - e[2]], [e[0] + (ribs.rake || 0), e[3] + bulwark, z + e[2]], colour, M.HULL, [0, -1, 1, -1, 1, h, 0, h]);
    const kd = rgb(deck), row = ribs.map(([x, , d, h]) => [1, -1].map(s => this.point([x, h, z + s * Math.max(d - (bulwark ? .12 : .01), 0)], [0, 1, 0], kd, M.DECK, x, s * d))); for (let i = 0; i + 1 < row.length; i++) this.I.push(row[i][0], row[i + 1][0], row[i + 1][1], row[i][0], row[i + 1][1], row[i][1]);
    if (bulwark) for (let i = 0; i + 1 < ribs.length; i++) for (const s of [1, -1]) { const a = ribs[i], b = ribs[i + 1], p = (r, y) => [r[0], y, z + s * Math.max(r[2] - .12, 0)], q = [p(a, a[3]), p(b, b[3]), p(b, b[3] + bulwark), p(a, a[3] + bulwark)]; if (s > 0) q.reverse(); this.quad(...q, colour); }
    if (stripe) for (let i = 0; i + 1 < ribs.length; i++) for (const s of [1, -1]) { const a = ribs[i], b = ribs[i + 1], p = (r, y) => [r[0], r[3] + bulwark - y, z + s * (r[2] + .05)], q = [p(a, stripe[1]), p(b, stripe[1]), p(b, stripe[2]), p(a, stripe[2])]; if (s < 0) q.reverse(); this.quad(...q, stripe[0]); }
  }
  tube(x, z, y0, y1, r0, r1, colour, made = 0, sides = this.fine ? 8 : 4) {
    const k = rgb(colour), row = []; for (let i = 0; i <= sides; i++) { const a = i / sides * 2 * Math.PI, c = Math.cos(a), s = Math.sin(a); row.push([this.point([x + c * r0, y0, z + s * r0], [c, 0, s], k, made), this.point([x + c * r1, y1, z + s * r1], [c, 0, s], k, made)]); }
    const top = this.point([x, y1, z], [0, 1, 0], k, made); for (let i = 0; i < sides; i++) this.I.push(row[i][0], row[i][1], row[i + 1][1], row[i][0], row[i + 1][1], row[i + 1][0], row[i][1], top, row[i + 1][1]);
  }
  /** A thin bar between two points. */
  bar(a, b, r, colour, made = 0) {
    const d = new THREE.Vector3(...b).sub(new THREE.Vector3(...a)).normalize(), u = new THREE.Vector3(0, 1, 0); if (Math.abs(d.y) > .9) u.set(1, 0, 0); const s = new THREE.Vector3().crossVectors(d, u).normalize(), t = new THREE.Vector3().crossVectors(s, d), k = rgb(colour), row = [0, 1, 2, 3].map(i => { const n = s.clone().multiplyScalar(Math.cos(i * Math.PI / 2)).addScaledVector(t, Math.sin(i * Math.PI / 2)), o = n.clone().multiplyScalar(r); return [a, b].map(p => this.point([p[0] + o.x, p[1] + o.y, p[2] + o.z], n.toArray(), k, made)); });
    for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; this.I.push(row[i][0], row[j][1], row[i][1], row[i][0], row[j][0], row[j][1]); }
  }
  /** A railing along points [x, z], on both sides of the boat. */
  rail(points, y, h = 1.05, colour = '#e8ebec') { if (this.fine) for (const s of [1, -1]) { let u = 0; for (let i = 0; i + 1 < points.length; i++) { const [a, b] = points.slice(i, i + 2), l = Math.hypot(b[0] - a[0], b[1] - a[1]); this.quad([a[0], y, a[1] * s], [b[0], y, b[1] * s], [b[0], y + h, b[1] * s], [a[0], y + h, a[1] * s], colour, M.RAIL, [u, 0, u + l, 0, u + l, h, u, h]); u += l; } } }
  lamps(x, y, z, mast) { this.box(x - .15, x + .15, y, y + .3, z, z + .2, '#30c060', M.GREEN); this.box(x - .15, x + .15, y, y + .3, -z - .2, -z, '#e03020', M.RED); if (mast) this.box(mast[0] - .12, mast[0] + .12, mast[1], mast[1] + .28, -.12, .12, '#ffffff', M.WHITE); }
  done() {
    const g = { position: new THREE.Float32BufferAttribute(this.P, 3), normal: new THREE.Float32BufferAttribute(this.N, 3), tint: new THREE.Uint8BufferAttribute(this.T, 4, true), own: new THREE.Float32BufferAttribute(this.U, 2) }; g.index = new THREE.Uint16BufferAttribute(this.I, 1); return g;
  }
}
const mirror = v => [...v.map(([x, z]) => [-x, z]).reverse()];

const SHAPES = {
  /** A harbour catamaran of 26 m with two decks, as NYC Ferry has. */
  nyc(k) {
    for (const s of [1, -1]) k.hull([[-12.6, 1.05, 1.15, 1.7], [-4, 1.15, 1.3, 1.7], [5, 1.0, 1.3, 1.9], [9.5, .5, 1.1, 2.2], [12.6, .06, .35, 2.6]], '#f3f5f5', { z: s * 2.95 });
    k.deck([[-12.8, 4.2], [8.5, 4.2], [11.4, 3.6], [13.1, 2.0]], 1.7, '#9aa1a4', .35); k.box(-12, 8, .75, 1.7, -2.2, 2.2, '#24323b');
    k.house([[-10.4, 3.9], [7.4, 3.9], [10.6, 2.7], [11.2, 1.2]], 2.05, 4.55, '#f4f6f6', { made: M.PANES, lean: .5, roof: '#d9dedf', over: .25 }); k.box(-10.4, 7.2, 2.2, 2.85, 3.9, 3.96, '#1c62a8'); k.box(-10.4, 7.2, 2.2, 2.85, -3.96, -3.9, '#1c62a8');
    k.house([[1.2, 3.0], [6.2, 3.0], [8.4, 1.9]], 4.7, 6.9, '#f4f6f6', { made: M.PANES, lean: .5, roof: '#eef1f1', over: .3 }); k.deck([[-9.6, 3.2], [1.4, 3.2]], 6.95, '#eef1f1', .14);   // the wheelhouse, and the roof over the open deck
    if (k.fine) for (const x of [-9.3, -5.8, -2.3]) for (const z of [3.0, -3.0]) k.bar([x, 4.6, z], [x, 6.95, z], .05, '#d4d9da'); k.rail([[1.2, 3.75], [-10.2, 3.75], [-10.2, 0]], 4.7); k.rail([[-10.4, 4.05], [-12.7, 4.05]], 2.05); k.rail([[8.4, 4.05], [11.3, 3.5], [12.9, 1.9]], 2.05);
    if (k.fine) for (let x = -8.8; x < .8; x += 1.05) k.box(x, x + .45, 4.75, 5.4, -2.5, 2.5, '#2d5f94'); k.box(-11.9, -10.6, 2.05, 5.2, 2.5, 3.7, '#dfe4e5'); k.box(-11.9, -10.6, 2.05, 5.2, -3.7, -2.5, '#dfe4e5');
    k.bar([3.2, 6.9, 0], [2.6, 10.2, 0], .09, '#e8ebec'); k.bar([2.9, 8.6, -1.1], [2.9, 8.6, 1.1], .05, '#e8ebec'); k.box(3.0, 4.2, 7.0, 7.5, -.9, .9, '#eef1f1'); k.lamps(6.0, 6.5, 3.0, [2.6, 10.2]);
  },
  /** The Staten Island Ferry: 95 m, orange, alike at both ends. */
  big(k) {
    const O = '#f0641e', half = [[0, 10.4], [26, 10.4], [38, 8.6], [44, 6.2], [47.2, 3.4]]; k.hull([[-47, .8, 3.4, 4.6], [-40, 5.2, 8.2, 4.5], [-28, 8.6, 10.2, 4.4], [0, 9.4, 10.5, 4.3], [28, 8.6, 10.2, 4.4], [40, 5.2, 8.2, 4.5], [47, .8, 3.4, 4.6]], O, { deck: '#5b6164' });
    const main = [...mirror([[31, 10.3], [40.5, 7.6]]), [31, 10.3], [40.5, 7.6]], up = [...mirror([[30, 10.2], [38.5, 7.4]]), [30, 10.2], [38.5, 7.4]], top = [...mirror([[24, 9.4], [31.5, 6.6]]), [24, 9.4], [31.5, 6.6]];
    k.house(main, 4.5, 8.7, O, { made: M.PORTS, front: 0, roof: '#c9cdcd', over: .5 }); k.house(up, 8.9, 12.6, O, { made: M.TALL, front: M.TALL, roof: '#c9cdcd', over: .7 }); k.house(top, 12.8, 16.0, O, { made: M.TALL, front: M.TALL, roof: '#b9bebe', over: .5 });
    for (const s of [1, -1]) {   // the openings for cars and people at the ends, wheelhouses, funnels
      k.box(s > 0 ? 40.5 : -40.9, s > 0 ? 40.9 : -40.5, 4.6, 8.1, -5.2, 5.2, '#15181a'); const w = [[25.5, 3.6], [30.2, 3.6], [32.2, 2.2]].map(([x, z]) => [x * s, z]); if (s < 0) w.reverse(); k.house(w, 16.2, 19.2, O, { made: M.PANES, lean: .4, roof: '#e6e8e6', over: .4 });
      k.box(s * 28 - 1, s * 28 + 1, 19.2, 19.8, -1, 1, '#d8dcdb'); k.bar([s * 27, 19.2, 0], [s * 27, 24.5, 0], .16, '#e5e8e7'); k.house([[s * 9 - 2.8, 2.3], [s * 9 + 2.8, 2.3]], 16.1, 21.2, O, { roof: '#26292b' }); k.box(s * 9 - 3, s * 9 + 3, 20.2, 21.3, -2.4, 2.4, '#1b1d1f');
      k.rail([[s * 24, 9.6], [s * 38.9, 7.3], [s * 39.4, 0]], 12.9, 1.1, '#f0f1ef'); k.rail([[s * 41, 7.4], [s * 46.8, 3.4], [s * 47, 0]], 4.6, 1.2, '#f0f1ef'); if (k.fine) for (let i = 0; i < 4; i++) for (const z of [9.0, -9.0]) k.box(s * (3 + i * 5.4) - 2, s * (3 + i * 5.4) + 2, 16.6, 17.8, z - .9, z + .9, '#e8782f');
    }
    k.lamps(24, 14.5, 9.6, [27, 24.5]); k.box(-27.15, -26.85, 24.4, 24.8, -.15, .15, '#ffffff', M.WHITE);
  },
  /** A commuter ferry of 24 m, white and blue. */
  way(k) {
    k.hull([[-11.5, 3.3, 3.7, 1.7], [0, 3.6, 3.9, 1.8], [6, 2.8, 3.6, 2.2], [10, 1.2, 2.4, 2.7], [12.2, .1, .5, 3.1]], '#f1f3f3', { stripe: ['#23508f', .75, .15] }); k.house([[-9.6, 3.4], [5.4, 3.4], [8.2, 2.2]], 1.9, 4.4, '#f3f5f5', { made: M.PANES, lean: .5, roof: '#dde1e2', over: .2 });
    k.house([[2.0, 2.2], [5.0, 2.2], [6.4, 1.3]], 4.5, 6.6, '#f3f5f5', { made: M.PANES, lean: .4, roof: '#eef0f0', over: .25 }); k.rail([[2, 3.2], [-9.4, 3.2], [-9.4, 0]], 4.5); if (k.fine) for (let x = -8.6; x < 1.2; x += 1.1) k.box(x, x + .45, 4.55, 5.2, -2.4, 2.4, '#3d6fa8'); k.rail([[5.8, 3.5], [9.8, 2.4], [12, .5]], 2.6); k.bar([2.6, 6.6, 0], [2.2, 9.2, 0], .08, '#e8ebec'); k.box(-9.2, -8.2, 4.5, 6.0, -.8, .8, '#23508f'); k.lamps(4.6, 6.1, 2.2, [2.2, 9.2]);
  },
  /** A sightseeing boat of 42 m with three decks, the top one open. */
  tour(k) {
    k.hull([[-20, 4.4, 5.0, 2.3], [-6, 5.2, 5.5, 2.3], [8, 4.8, 5.4, 2.6], [15, 2.6, 4.2, 3.2], [21, .15, .8, 4.0]], '#f2f4f2', { stripe: ['#ffffff', .9, .3] }); k.box(-19, 9, 1.35, 1.8, 5.32, 5.6, '#b9283a', M.OWN); k.box(-19, 9, 1.35, 1.8, -5.6, -5.32, '#b9283a', M.OWN);
    k.house([[-18.5, 4.8], [9, 4.8], [13.5, 3.2]], 2.5, 5.2, '#f3f5f3', { made: M.TALL, roof: '#d5dada', over: .35 }); k.house([[-15, 4.5], [7.5, 4.5], [11, 3.0]], 5.4, 8.0, '#f3f5f3', { made: M.TALL, roof: '#c9cfcf', over: .5 }); k.house([[5.4, 2.6], [8.6, 2.6], [10, 1.5]], 8.2, 10.4, '#f3f5f3', { made: M.PANES, lean: .3, roof: '#eef0ef', over: .3 });
    k.rail([[5.4, 4.7], [-15.2, 4.7], [-15.2, 0]], 8.15); k.rail([[-15, 4.9], [-18.6, 4.9], [-18.6, 0]], 5.4); k.rail([[10, 4.9], [15, 4.1], [20.6, .8]], 3.1); if (k.fine) for (let x = -14; x < 4; x += 1.2) k.box(x, x + .5, 8.2, 8.85, -3.6, 3.6, '#c9ced0'); k.house([[-12, 1.0], [-9.4, 1.0]], 8.2, 11.0, '#b9283a', { made: M.OWN, roof: '#222426' }); k.bar([6.4, 10.4, 0], [6, 14, 0], .1, '#e8ebec'); k.lamps(8, 9.8, 2.7, [6, 14]);
  },
  /** The car ferry to Governors Island: 45 m, open deck in the middle, alike at both ends. */
  car(k) {
    k.hull([[-23, 4, 6, 2.6], [-14, 6.6, 7.6, 2.5], [14, 6.6, 7.6, 2.5], [23, 4, 6, 2.6]], '#1f3a5f', { deck: '#5d6366' }); for (const s of [1, -1]) { k.box(-15, 15, 2.6, 6.4, s > 0 ? 5.4 : -7.4, s > 0 ? 7.4 : -5.4, '#eef0ee', M.PORTS); k.house([[s * 6 - 1.8, 2], [s * 6 + 1.8, 2]], 6.9, 9.4, '#eef0ee', { made: M.PANES, roof: '#dfe3e2', over: .4 }); }
    k.deck([[-15, 7.6], [15, 7.6]], 6.4, '#cfd4d4', .4); k.rail([[0, 7.4], [14.9, 7.4], [14.9, 0]], 6.8); k.rail([[0, 7.4], [-14.9, 7.4], [-14.9, 0]], 6.8); k.house([[-1.2, 1], [1.2, 1]], 6.8, 10.6, '#d79a2b', { roof: '#222' }); k.bar([0, 10, 0], [0, 14, 0], .1, '#ddd'); k.lamps(6, 8.8, 2.1, [0, 14]);
  },
  /** A harbour tug of 28 m. */
  tug(k) {
    k.hull([[-14, 3.0, 4.0, 1.7], [-6, 4.3, 4.7, 1.6], [4, 4.2, 4.7, 2.2], [9.5, 2.6, 3.9, 3.3], [13.4, .3, 1.5, 4.2]], '#23262a', { deck: '#6d4a3c', bulwark: .8, stripe: ['#ffffff', .25, 0] }); k.house([[-5, 3.2], [6.4, 3.2], [8.6, 1.9]], 2.4, 5.2, '#b03a2a', { made: M.OWN, roof: '#d8d2c4', over: .25 }); k.box(-4, 6, 3.6, 4.2, 3.2, 3.24, '#101416', M.GLASS); k.box(-4, 6, 3.6, 4.2, -3.24, -3.2, '#101416', M.GLASS);
    k.house([[.6, 2.4], [5, 2.4], [6.6, 1.4]], 5.4, 7.7, '#ece7da', { made: M.OWN, roof: '#d8d2c4' }); k.house([[2, 1.8], [4.6, 1.8], [5.8, 1.0]], 7.8, 10.0, '#ece7da', { made: M.PANES, lean: -.2, roof: '#c43', over: .3 }); for (const z of [1.7, -1.7]) { k.tube(-2.6, z, 5.2, 8.8, .75, .65, '#1c1d1f'); k.tube(-2.6, z, 7.2, 8.0, .8, .78, '#d9a62e', M.OWN); }
    k.bar([1.2, 7.7, 0], [.6, 14.5, 0], .12, '#dcd6c6'); k.box(-9.4, -7.4, 1.7, 3.2, -1.2, 1.2, '#3a3d40'); k.tube(12.6, 0, 1.2, 4.6, 1.5, 1.7, '#17181a', M.RUBBER); if (k.fine) for (let x = -11; x < 8; x += 2.4) for (const s of [1, -1]) k.box(x, x + 1.1, .7, 1.8, s > 0 ? 4.5 : -5.05, s > 0 ? 5.05 : -4.5, '#3a3c3f', M.RUBBER); k.lamps(4.4, 9.4, 1.9, [.6, 14.5]);
    k.box(2.7, 3.9, 10.0, 12.3, -.65, .65, '#ece7da', M.OWN); k.house([[1.9, 1.35], [4.3, 1.35], [5.0, .8]], 12.3, 14.3, '#ece7da', { made: M.PANES, lean: -.15, roof: '#c43', over: .25 });   // the upper wheelhouse, from which the master sees over a loaded barge
    if (k.fine) { k.box(3.0, 3.25, 14.75, 14.95, -1.0, 1.0, '#f0f0ee'); k.bar([3.1, 14.4, 0], [3.1, 14.8, 0], .08, '#d8d8d4'); for (const z of [3.26, -3.26]) { k.box(-1.2, -.5, 3.3, 4.0, z - .06, z + .06, '#e8641c'); k.box(4.2, 4.9, 6.0, 6.7, z * .75 - .06, z * .75 + .06, '#e8641c'); }   // radar, life rings
      for (const z of [.7, -.7]) k.tube(-11.6, z, 1.7, 2.7, .22, .22, '#2a2c2e'); k.bar([-11.6, 2.4, -1.0], [-11.6, 2.4, 1.0], .13, '#2a2c2e'); k.tube(-8.4, 0, 3.2, 3.7, .55, .55, '#55504a'); k.bar([-.9, 5.2, -3.0], [-.9, 6.3, -3.0], .05, '#dcd6c6'); k.bar([-.9, 5.2, 3.0], [-.9, 6.3, 3.0], .05, '#dcd6c6'); k.rail([[-4.8, 3.0], [.6, 3.0]], 5.2, .95, '#dcd6c6'); }
  },
  /** A barge of 76 m, heaped with gravel, or with containers. */
  heap(k) {
    k.hull([[-38, 8.4, 8.6, 2.6], [-36, 8.6, 8.6, 2.6], [36, 8.6, 8.6, 2.6], [38, 8.2, 8.6, 2.6]], '#4b3b33', { deck: '#6a5e54' }); k.box(-34, 34, 2.6, 4.0, 7.6, 7.9, '#5b4a3e'); k.box(-34, 34, 2.6, 4.0, -7.9, -7.6, '#5b4a3e'); if (k.fine) fittings(k); const c = '#8b8378', rows = [-33, -25, -14, -3, 8, 19, 28, 33], high = [2.8, 5.6, 4.6, 6.2, 5.0, 6.0, 4.8, 2.8];
    for (let i = 0; i + 1 < rows.length; i++) for (const s of [1, -1]) { const a = [rows[i], 2.8, 7.4 * s], b = [rows[i + 1], 2.8, 7.4 * s], d = [rows[i], high[i], 0], e = [rows[i + 1], high[i + 1], 0]; s > 0 ? k.quad(a, b, e, d, c, M.DECK) : k.quad(b, a, d, e, c, M.DECK); }
  },
  crates(k) { if (k.fine) fittings(k); k.hull([[-38, 8.4, 8.6, 2.6], [-36, 8.6, 8.6, 2.6], [36, 8.6, 8.6, 2.6], [38, 8.2, 8.6, 2.6]], '#2f3b46', { deck: '#6a6e70' }); for (let i = 0; i < 5; i++) k.box(-32.5 + i * 13, -20.3 + i * 13, 2.7, 2.7 + 2.6 * [2, 3, 3, 2, 3][i], -7.3, 7.3, '#a0a4a6', M.BOXES); },
  /** A container ship of 290 m. */
  ship(k) {
    const h = 13; k.hull([[-145, 8, 18, h], [-120, 17, 20, h], [-60, 20, 20, h], [70, 20, 20, h], [110, 11, 18, h + 1], [134, 3, 11, h + 3], [145, .3, 3, h + 5]], '#2a4a6b', { deck: '#7a4a3e' }); const tall = [3, 5, 5, 6, 6, 6, 5, 6, 6, 5, 5, 4, 3]; tall.forEach((t, i) => { const x = -112 + i * 17.6 + (i > 3 ? 14 : 0); if (x < 128) k.box(x, x + 13, h + .8, h + .8 + t * 2.6, -Math.min(19.4, i > 10 ? 13 : 19.4), Math.min(19.4, i > 10 ? 13 : 19.4), '#a0a4a6', M.BOXES); });
    k.box(-42, -30, h, h + 27, -15, 15, '#eceeec', M.PANES); k.box(-41, -31, h + 27, h + 30, -20, 20, '#eceeec', M.PANES); k.box(-138, -126, h, h + 15, -7, 7, '#eceeec'); k.box(-136, -129, h + 15, h + 22, -4, 4, '#2a4a6b'); k.bar([-36, h + 30, 0], [-36, h + 39, 0], .5, '#ddd'); k.lamps(-34, h + 28, 20, [-36, h + 39]); k.bar([136, h + 3, 0], [136, h + 14, 0], .4, '#ddd');
  },
  /** A cruise ship of 292 m, as lies at the piers on the Hudson: white, a dozen decks of cabins with balconies, boats along the sides, one funnel aft. No line's colours or name. */
  cruise(k) {
    const h = 9, W = '#f5f6f4'; k.hull([[-146, 10, 17, h], [-126, 17, 19, h], [-60, 19, 19, h], [70, 19, 19, h], [110, 13, 18, h + 1], [134, 5, 12, h + 2.5], [146, .4, 3, h + 4]], W, { deck: '#b9b3a6', stripe: ['#1c3f73', 1.7, .5] });
    k.house([[-130, 18.6], [96, 18.6], [116, 10.5]], h, h + 12, W, { made: M.PANES, front: M.PANES, roof: '#b9b3a6' }); k.house([[-122, 17.8], [90, 17.8], [106, 10]], h + 12, h + 21, W, { made: M.PANES, front: M.PANES, roof: '#b9b3a6', over: .8 });
    k.house([[-104, 16.4], [72, 16.4], [86, 9.5]], h + 21, h + 27, W, { made: M.PANES, front: M.TALL, roof: '#c8c2b4', over: .6 }); k.box(84, 91, h + 21, h + 24.6, -21.5, 21.5, W, M.PANES);   // the bridge, with its wings out over the sides
    k.house([[-68, 6], [-48, 6], [-42, 3]], h + 27, h + 41, '#1c3f73', { lean: 1.6, roof: '#15181a' }); k.box(-66, -45, h + 37, h + 39, -6.2, 6.2, '#f5f6f4'); k.bar([44, h + 27, 0], [41, h + 43, 0], .5, '#e6e8e6'); k.tube(22, 0, h + 27, h + 31.5, 3.2, 2.4, '#f2f3f1'); k.tube(-20, 0, h + 27, h + 30.5, 2.6, 2.0, '#f2f3f1');
    k.box(-34, 8, h + 27, h + 27.3, -9, 9, '#58b3c8'); k.box(-36, 10, h + 27, h + 27.25, -11, 11, '#d9d2bd');   // the pool on the top deck
    for (let x = -92; x < 64; x += 14) for (const s of [1, -1]) { k.box(x, x + 10.5, h + 3.4, h + 5.9, s > 0 ? 18.7 : -21.2, s > 0 ? 21.2 : -18.7, '#e8782f'); if (k.fine) k.box(x + .5, x + 10, h + 5.9, h + 6.5, s > 0 ? 18.9 : -21.0, s > 0 ? 21.0 : -18.9, '#f2f3f1'); }
    if (k.fine) { k.rail([[-104, 16.9], [72, 16.9], [86, 10]], h + 27.1, 1.2); k.rail([[-146, 16.8], [-131, 18.4]], h, 1.2); k.rail([[116, 17.6], [134, 11.6], [145, 3]], h + 1.4, 1.2); for (let x = -98; x < 66; x += 9) k.box(x, x + 5, h + 27.3, h + 27.9, 11.5, 15.5, x % 2 ? '#2d6fa8' : '#f0e6c8'); }
    k.lamps(88, h + 25, 21.5, [41, h + 43]);
  },
  /** Not a boat, but it stands with its feet at the water: one of the two black steel gantries of Gantry Plaza in Long Island City, which lifted the bridges to the railway's car floats. +x looks out over the river; the ground is 1.7 m above the water.
   *  By eye after free photos: two braced towers, a deep truss across, the machine house on top. The red letters it carries are left out. */
  gantry(k) {
    const B = '#17191b', G = 1.7, T = 19.5; for (const z of [11, -11]) { for (const x of [-2.2, 2.2]) for (const w of [-2.2, 2.2]) k.box(x - .3, x + .3, G, T, z + w - .3, z + w + .3, B);
      for (let y = G; y < T - 1; y += 4.4) { k.box(-2.5, 2.5, y + 4.1, y + 4.4, z - 2.5, z + 2.5, B); if (k.fine) for (const w of [-2.2, 2.2]) { k.bar([-2.2, y, z + w], [2.2, y + 4.2, z + w], .09, B); k.bar([2.2, y, z + w], [-2.2, y + 4.2, z + w], .09, B); k.bar([w, y, z - 2.2], [w, y + 4.2, z + 2.2], .09, B); k.bar([w, y, z + 2.2], [w, y + 4.2, z - 2.2], .09, B); } }
      k.box(-3, 3, G - .2, G + .5, z - 3, z + 3, '#6f6c66'); }
    k.box(-2.8, 2.8, T, T + .5, -14, 14, B); k.box(-2.8, 2.8, T + 4.3, T + 4.8, -14, 14, B); for (const x of [-2.7, 2.7]) { for (let z = -14; z <= 14; z += 3.5) k.box(x - .12, x + .12, T, T + 4.8, z - .15, z + .15, B); if (k.fine) for (let z = -14; z < 14; z += 3.5) k.bar([x, T + .4, z], [x, T + 4.4, z + 3.5], .09, B); else k.box(x - .05, x + .05, T + 1.6, T + 3.2, -14, 14, B); }
    k.house([[-2.4, 4.6], [2.4, 4.6]], T + 4.8, T + 8.2, '#1d1f21', { roof: '#26292b', over: .4 }); k.box(-2.5, 2.5, T + 5.9, T + 7.0, -4.66, -4.6, '#0c0d0e', M.GLASS); k.box(-2.5, 2.5, T + 5.9, T + 7.0, 4.6, 4.66, '#0c0d0e', M.GLASS);
    for (const z of [6.5, -6.5]) { k.box(2.8, 9.5, T + 3.6, T + 4.2, z - .25, z + .25, B); k.bar([9.2, T + 3.8, z], [2.8, T + .3, z], .12, B); if (k.fine) { k.bar([9.2, T + 3.6, z], [9.2, 4.2, z], .05, '#2c2c2c'); k.bar([5.5, T + 3.6, z], [5.5, 4.2, z], .05, '#2c2c2c'); } }   // the arms out over the water, and the cables that held the bridge
    k.box(2.5, 11, 3.6, 4.2, -7.5, 7.5, '#3a352f', M.DECK);
  },
  /** The golf range on its pier at Chelsea Piers: turf, the stalls one hits from, and the tall nets around it. By eye; x runs out along the pier. */
  range(k) {
    const G = 1.75, T = G + 43, S = '#2b2e30', X0 = -79, X1 = 89, Z = 17; k.box(X0, X1, G - .4, G + .45, -Z, Z, '#35592e', M.DECK); for (let x = X0 + 30; x < X1 - 10; x += 34) k.box(x, x + .8, G + .45, G + .48, -Z + 1, Z - 1, '#6d8f62');   /* turf, and pale lines every so many yards */
    for (const [x, z, r] of [[-30, 6, 3.2], [8, -7, 3.6], [48, 4, 4]]) { k.box(x - r, x + r, G + .45, G + .5, z - r, z + r, '#b9b5a2'); k.box(x - r * .55, x + r * .55, G + .5, G + .53, z - r * .55, z + r * .55, '#9c3628'); }   /* targets */
    for (let f = 0; f < 4; f++) { const y = G + f * 3.4; k.box(-91, X0, y + 3.1, y + 3.4, -Z - 1, Z + 1, '#8d8f8d'); if (k.fine) for (let z = -Z; z <= Z; z += 3.4) k.box(X0 - .5, X0 - .35, y, y + 3.1, z - .08, z + .08, '#55585a'); k.box(-91, -90.6, y, y + 3.1, -Z - 1, Z + 1, '#6c6f70'); } k.box(-91, X0, G + 13.6, G + 14.4, -Z - 1.5, Z + 1.5, '#3b4a63');
    const posts = []; for (let x = X0; x <= X1 + .1; x += (X1 - X0) / 8) posts.push([x, Z], [x, -Z]); posts.push([X1, 0]); for (const [x, z] of posts) k.box(x - .28, x + .28, G, T, z - .28, z + .28, S);
    for (const z of [Z, -Z]) { k.quad([X0, G + 1, z], [X1, G + 1, z], [X1, T, z], [X0, T, z], '#565c5a', M.NET); k.box(X0, X1, T - .15, T + .15, z - .12, z + .12, S); } k.quad([X1, G + 1, -Z], [X1, G + 1, Z], [X1, T, Z], [X1, T, -Z], '#565c5a', M.NET); k.box(X1 - .12, X1 + .12, T - .15, T + .15, -Z, Z, S);
  },
  /** A tanker of 180 m, at anchor. */
  tanker(k) {
    const h = 8; k.hull([[-90, 5, 13, h], [-74, 13, 16, h], [55, 16, 16, h], [74, 9, 14, h + 1], [90, .3, 3, h + 3]], '#7c2f28', { deck: '#8c4a40' }); k.box(-84, -66, h, h + 17, -13, 13, '#eceeec', M.PANES); k.box(-80, -70, h + 17, h + 20, -16, 16, '#eceeec', M.PANES); k.box(-88, -82, h, h + 21, -4, 4, '#2b3038'); k.box(-60, 62, h + 1.4, h + 2.4, -2, 2, '#a9998c'); for (const x of [-30, 6]) k.bar([x, h, 0], [x, h + 14, 0], .5, '#d9d4c8'); if (k.fine) for (let x = -56; x < 60; x += 14) k.box(x, x + .6, h + 1, h + 1.9, -14, 14, '#a9998c'); k.lamps(-72, h + 18, 16, [-75, h + 24]); k.bar([-75, h + 20, 0], [-75, h + 24, 0], .3, '#ddd');
  },
  /** A sloop of 10 m under sail. */
  sail(k) { hullOf(k, 5, 1.55, 1.05, '#f4f5f3'); k.house([[-2.2, .95], [.9, .8], [2, .35]], 1.05, 1.5, '#eceeec', { made: 0 }); k.bar([.6, 1.1, 0], [.6, 14, 0], .07, '#d8dadb'); k.bar([.6, 2.1, 0], [-4, 2.0, .5], .06, '#d8dadb'); const c = '#f3f1ea'; sheet(k, [.5, 2.3, 0], [-4, 2.2, .5], [.5, 13.6, 0], .55, c); sheet(k, [4.7, 1.6, 0], [.4, 1.8, .9], [.7, 12.2, 0], .45, '#dcdcd6'); },
  /** The same at its mooring, sails down. */
  mast(k) { hullOf(k, 5, 1.55, 1.05, '#eef0ee'); k.house([[-2.2, .95], [.9, .8], [2, .35]], 1.05, 1.5, '#eceeec', { made: 0 }); k.bar([.6, 1.1, 0], [.6, 13, 0], .06, '#c9ccce'); k.bar([.6, 2.1, 0], [-4, 2.05, 0], .14, '#2b4a7a', M.OWN); if (k.fine) { k.bar([4.7, 1.4, 0], [.6, 12.8, 0], .02, '#8a8d8f'); k.bar([-4.8, 1.2, 0], [.6, 12.9, 0], .02, '#8a8d8f'); k.bar([.6, 7, -.9], [.6, 7, .9], .03, '#c9ccce'); k.rail([[4.4, .5], [1, 1.45], [-4.6, 1.25]], 1.05, .6); } },
  /** A motor boat of 10 m; smaller and larger ones are the same shape in another size. */
  motor(k) { hullOf(k, 5, 1.6, 1.15, '#f6f7f6'); k.house([[-1.6, 1.25], [1.4, 1.2], [3.2, .4]], 1.15, 1.75, '#f0f2f1', { lean: .3 }); k.house([[-1.2, 1.15], [.5, 1.15], [1.3, .8]], 1.75, 2.55, '#f4f6f5', { made: M.GLASS, lean: .35, roof: '#f4f6f5', over: .12 }); if (k.fine) { k.box(-4.2, -1.8, 1.15, 1.5, -1.1, 1.1, '#d8cdb8'); k.bar([-.6, 2.6, 0], [-.9, 3.8, 0], .04, '#dfe2e3'); k.rail([[4.5, .3], [2.6, 1.25], [.6, 1.45]], 1.15, .6); } k.box(-5.3, -4.8, .2, 1.3, -.35, .35, '#24282b'); },
};
/** What every barge has: bitts at the corners, a rubbing strake of steel along each side, tyres hung over it, and draught marks' pale patch at the ends. Made up. */
function fittings(k) {
  for (const x of [-36.6, -18, 0, 18, 36.6]) for (const z of [8.1, -8.1]) { k.tube(x - .35, z, 2.6, 3.35, .16, .16, '#1e2022'); k.tube(x + .35, z, 2.6, 3.35, .16, .16, '#1e2022'); }
  for (const s of [1, -1]) { k.box(-37.5, 37.5, 1.5, 1.8, s > 0 ? 8.6 : -8.78, s > 0 ? 8.78 : -8.6, '#2b2623'); for (let x = -33; x <= 33; x += 11) k.box(x - .45, x + .45, .9, 1.9, s > 0 ? 8.62 : -9.0, s > 0 ? 9.0 : -8.62, '#232426', M.RUBBER); }
  for (const x of [-38.06, 38.06]) k.box(Math.min(x, x + Math.sign(x) * .08), Math.max(x, x + Math.sign(x) * .08), .4, 2.3, -3.2, 3.2, '#3c3936');
}
function hullOf(k, l, w, h, colour) { k.hull([[-l, w * .72, w * .86, h * .92], [-l * .2, w * .84, w, h * .95], [l * .4, w * .5, w * .8, h * 1.1], [l * .8, w * .12, w * .36, h * 1.25], [l, .02, .04, h * 1.35]], colour, { deck: '#d9d5c9' }); }
/** A sail between three points, bulging. */
function sheet(k, a, b, top, belly, colour) {
  const n = k.fine ? 5 : 1, c = rgb(colour), rows = [], at = (u, v) => { const p = [0, 1, 2].map(i => (a[i] * (1 - u) + b[i] * u) * (1 - v) + top[i] * v); p[2] += belly * Math.sin(Math.PI * u) * (1 - v) * (.4 + v); return p; };
  for (let j = 0; j <= n; j++) { rows.push([]); for (let i = 0; i <= n; i++) { const u = i / n, v = j / n, p = at(u, v * .995), x = new THREE.Vector3(...at(u + .02, v * .97)).sub(new THREE.Vector3(...at(u - .02, v * .97))), y = new THREE.Vector3(...at(u, v * .97 + .02)).sub(new THREE.Vector3(...at(u, v * .97 - .02))); rows[j].push(k.point(p, x.cross(y).normalize().toArray(), c, M.SAIL, u * 4, v * 12)); } }
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) k.I.push(rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j][i], rows[j + 1][i + 1], rows[j + 1][i]);
}
/** Half length and half width of each, for wakes. */
export const SIZE = { nyc: [13, 4.2], big: [47, 10], way: [12, 3.7], tour: [21, 5.4], car: [23, 7.5], tug: [14, 4.6], heap: [38, 8.6], crates: [38, 8.6], ship: [145, 20], tanker: [90, 16], cruise: [146, 19], gantry: [16, 14], range: [91, 19], sail: [5, 1.5], mast: [5, 1.5], motor: [5, 1.6] };
/** @param fine with railings, seats and small parts */
export function boat(kind, fine) { const k = new Kit(fine); SHAPES[kind](k); return k.done(); }
/** A floating landing with its roof, bridge to the shore and posts: x along the quay, the bridge runs to -z, `out` metres long. */
export function landing(fine, out) {
  const k = new Kit(fine); k.box(-13, 13, -.6, 1.0, -4.5, 4.5, '#5d6467', M.DECK); k.box(-13.1, 13.1, .55, 1.02, 4.5, 4.62, '#1b1c1e', M.RUBBER); k.box(-13.1, 13.1, .55, 1.02, -4.62, -4.5, '#1b1c1e', M.RUBBER); for (const x of [-7.5, 0, 7.5]) for (const z of [-1.6, 1.6]) k.bar([x, 1, z], [x, 4.0, z], .09, '#dfe3e4'); k.box(-9, 9, 4.0, 4.22, -2.6, 2.6, '#eef1f1', 0, true); k.box(-8, 8, 1.2, 3.2, -1.72, -1.66, '#8fa3ad', M.PANES); k.box(-3, -1, 4.22, 5.0, 2.45, 2.55, '#1c62a8');
  for (const [x, z] of [[-13.8, -5], [-13.8, 5], [13.8, -5], [13.8, 5]]) { k.tube(x, z, -2, 5.4, .45, .45, '#3a3532'); k.tube(x, z, 5.4, 6.0, .5, .1, '#e8eaea'); }
  if (out > 4) { k.quad([-1.3, 1.05, -4.5], [1.3, 1.05, -4.5], [1.3, 1.75, -4.5 - out], [-1.3, 1.75, -4.5 - out], '#7b8285', M.DECK); for (const x of [-1.3, 1.3]) { k.quad([x, 1.05, -4.5], [x, 1.75, -4.5 - out], [x, 2.95, -4.5 - out], [x, 2.25, -4.5], '#d5dadb', M.RAIL, [0, 0, out, 0, out, 1.15, 0, 1.15]); } k.box(-1.4, 1.4, .65, 1.05, -5, -4.5, '#5d6467'); } k.rail([[-12.8, 4.3], [-4, 4.3]], 1.0); k.rail([[4, 4.3], [12.8, 4.3]], 1.0); return k.done();
}
/** Six metres of a floating dock in a marina, with a post at one end. */
export function dock() { const k = new Kit(false); k.box(-3.05, 3.05, -.3, .5, -1, 1, '#8b8478', M.DECK); k.tube(2.6, 1.1, -2, 2.1, .14, .14, '#4a4038'); return k.done(); }
/** The posts beside a berth: the boat lies at 0, the pier to its right. */
export function posts() { const k = new Kit(true); for (const x of [-9.5, 9.5]) { k.tube(x, 5.0, -2, 5.6, .42, .42, '#35312e'); k.tube(x, 5.0, 5.6, 6.2, .46, .08, '#e8eaea'); } return k.done(); }
