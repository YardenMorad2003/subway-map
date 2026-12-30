// The city's billboards, signs of shops on posts, and where its highway signs stand, on computers. Real: every place, length and direction, and how many faces (tools/opendata/signs.py, from the city's own outlines).
// Made up: heights, sizes and all pictures and names on them, which are those of screens.js; none of it exists.
import * as THREE from 'three';

const CELL = 3000, WIDE = 52, REACH = [1500, 4600]; let asked = null;   // metres: a square of boards; dm: from this length on a board is a large one; how far the small and the large ones show
/** {boards, gantries, tiles} of site/data/y/signs.json; asked for once. */
export const listed = (base = 'data/') => asked ||= fetch(base + 'y/signs.json').then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).catch(e => { asked = null; throw e; });
/** Is the place (x, y) one where the city's list counts? */
export function covered({ tiles }) { const all = new Set(); for (const [j, ...runs] of tiles) for (let k = 0; k < runs.length; k += 2) for (let i = 0; i < runs[k + 1]; i++) all.add((runs[k] + i) + '_' + j); return (x, y) => all.has(Math.floor(x / 500) + '_' + Math.floor(y / 500)); }

/** Boards as one piece, around (mx, my). `about` of a corner: its number, the kind, and 0 a picture, 2 the back of a board, 3 steel. */
export function posters(rows, mx, my) {
  const P = [], A = [], S = [], B = [], I = [], none = [[0, 0], [0, 0], [0, 0], [0, 0]], quad = (p, at, size, about) => { const n = P.length / 3; for (const [x, y, z] of p) P.push(x - mx, z, -(y - my)); for (const v of at) A.push(...v); for (let i = 0; i < 4; i++) { S.push(...size); B.push(...about); } I.push(n, n + 1, n + 2, n, n + 2, n + 3); };
  for (const [a, b, c, d, low_, high, kind, how, roof_, seed] of rows) {
    const ax = a / 10, ay = b / 10, w = Math.hypot(c - a, d - b) / 10, h = high / 10, low = low_ / 10, roof = roof_ / 10, both = how > 9, stand = how % 10, ux = (c - a) / 10 / w, uy = (d - b) / 10 / w, nx = uy, ny = -ux, T = stand === 0 ? .2 : w > 5 ? .5 : .3, steel = [seed, kind, 3], at = (u, v, o) => [ax + ux * u + nx * o, ay + uy * u + ny * o, low + v];
    const full = [[0, 0], [w, 0], [w, h], [0, h]]; quad([at(0, 0, 0), at(w, 0, 0), at(w, h, 0), at(0, h, 0)], full, [w, h], [seed, kind, 0]);
    if (stand) quad([at(w, 0, -T), at(0, 0, -T), at(0, h, -T), at(w, h, -T)], full, [w, h], [seed + (kind === 3 ? 0 : 500), kind, both ? 0 : 2]);
    /** A box without its ends' insides: u to U along the board, v to V up, o to O outwards, with a lid. */
    const box = (u, U, v, V, o, O, lid) => { quad([at(u, v, o), at(u, v, O), at(u, V, O), at(u, V, o)], none, [1, 1], steel); quad([at(U, v, O), at(U, v, o), at(U, V, o), at(U, V, O)], none, [1, 1], steel); if (lid !== 2) { quad([at(u, v, O), at(U, v, O), at(U, V, O), at(u, V, O)], none, [1, 1], steel); quad([at(U, v, o), at(u, v, o), at(u, V, o), at(U, V, o)], none, [1, 1], steel); } if (lid) quad([at(u, V, O), at(U, V, O), at(U, V, o), at(u, V, o)], none, [1, 1], steel); };
    box(-.06, w + .06, -.06, h + .06, -T + .01, -.01, 2);   // the edge around the board
    const g = .16; if (stand === 1) for (let n = Math.max(2, Math.round(w / 3.6)), i = 0; i < n; i++) { const u = w * (i + .5) / n, foot = roof - low - .2, back = Math.min(3, .6 * (h - foot)), top = h * .85, r = w > 5 ? .09 : .05; box(u - r, u + r, foot, .1, -T, -T + 2 * r); for (const o of [-r, r]) quad(o > 0 ? [at(u + o, foot, -T - back), at(u + o, foot, -T - back + g), at(u + o, top, -T), at(u + o, top - g * 1.6, -T)] : [at(u + o, top - g * 1.6, -T), at(u + o, top, -T), at(u + o, foot, -T - back + g), at(u + o, foot, -T - back)], none, [1, 1], steel); }
    else if (stand === 2) { const r = w > 8.5 ? .48 : .16, N = w > 8.5 ? 8 : 4, m = w / 2, ring = (k, v) => at(m + r * Math.cos(k / N * 2 * Math.PI + .8), v, -T / 2 + r * Math.sin(k / N * 2 * Math.PI + .8)); for (let k = 0; k < N; k++) quad([ring(k + 1, -low), ring(k, -low), ring(k, .1), ring(k + 1, .1)], none, [1, 1], steel); }
    else if (stand === 3) for (const u of w > 9 ? [.12, .5, .88] : [.14, .86]) box(w * u - .1, w * u + .1, -low, .1, -T / 2 - .1, -T / 2 + .1);
    if (w > 8.5 && stand) for (const [o, O] of both ? [[.06, .9], [-T - .9, -T - .06]] : [[.06, .9]]) box(0, w, -.34, -.24, o, O, true);   // the gangway of those who paste the pictures
  }
  const g = new THREE.BufferGeometry(); for (const [k, v, n] of [['position', P, 3], ['at', A, 2], ['size', S, 2], ['about', B, 3]]) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(v), n)); g.setIndex(new THREE.BufferAttribute(new (P.length < 196605 ? Uint16Array : Uint32Array)(I), 1)); g.computeBoundingSphere(); return g;
}

/** All boards, square by square, the small ones apart; a square is built when the camera first comes near it. */
export class CitySigns {
  constructor(material, rows) {
    this.object = new THREE.Group(); this.material = material; const all = new Map();
    rows.forEach((r, n) => { const i = Math.floor(r[0] / 10 / CELL), j = Math.floor(r[1] / 10 / CELL), big = Math.hypot(r[2] - r[0], r[3] - r[1]) > WIDE ? 1 : 0, k = `${i}_${j}_${big}`; if (!all.has(k)) all.set(k, { i, j, big, rows: [], mesh: null }); all.get(k).rows.push([...r, 2000 + n]); }); this.squares = [...all.values()];
  }
  update(p) {
    for (const s of this.squares) {
      const far = Math.hypot(Math.max(s.i * CELL - p.x, 0, p.x - (s.i + 1) * CELL), Math.max(-(s.j + 1) * CELL - p.z, 0, p.z + s.j * CELL), p.y), on = far < REACH[s.big];
      if (on && !s.mesh) { const mx = (s.i + .5) * CELL, my = (s.j + .5) * CELL; s.mesh = new THREE.Mesh(posters(s.rows, mx, my), this.material); s.mesh.position.set(mx, 0, -my); s.mesh.updateMatrix(); s.mesh.matrixAutoUpdate = false; s.rows = null; this.object.add(s.mesh); } if (s.mesh) s.mesh.visible = on;
    }
  }
}
