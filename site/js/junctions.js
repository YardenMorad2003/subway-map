// Junctions on their posts: where two highways cross on the map's flat ground, one of them goes over in reality. tools/bridges/junctions.py says which and how high (site/data/junctions.json);
// here that road gets a deck with low walls, posts below it where it is high and closed sides where it is low, and the cars of bridge-traffic.js climb it (`risen`).
// Measured: the crossing and which road is above (see junctions.py). Made up: the height where the ground is level, ramps of 5 %, posts, walls and the look, which is that of the cuts (cuts.js).
import * as THREE from 'three';
import { Faces, KINDS, opening } from './cuts.js';
const { max, min, hypot, abs, floor } = Math, { WALL, PARAPET, UNDER, ROAD } = KINDS, DEEP = 1.0, RAIL = .9, THICK = .25, POSTS = 24, SOLID = 2.6, CELL = 32;
let known;
/** Comes true when the raised pieces are known: a function that says how high a road lies at a place of the map that runs about the way (dx, dy), or null without them. */
export const risen = new Promise(r => { known = r; });
export class Junctions {
  /** `cuts`: the cuts, whose material and group these decks share, so that they come and go with them. */
  constructor(cuts) { this.cuts = cuts; this.ways = []; }
  none() { known(null); }
  build(data) {
    const grid = new Map(), up = [0, 0, 1];
    for (const [lanes, wide10, ...v] of data.ways) {
      const wide = wide10 / 10, half = wide / 2 + .6, P = []; let x = 0, y = 0, h = 0; for (let i = 0; i < v.length; i += 3) P.push([(x += v[i]) / 10, (y += v[i + 1]) / 10, (h += v[i + 2]) / 10]);
      const n = P.length, f = new Faces(P[0][0], P[0][1]), side = P.map((p, i) => { const a = P[max(0, i - 1)], b = P[min(n - 1, i + 1)], l = hypot(b[0] - a[0], b[1] - a[1]) || 1; return [-(b[1] - a[1]) / l, (b[0] - a[0]) / l]; }), run = [0]; for (let i = 1; i < n; i++) run.push(run[i - 1] + hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
      const at = (i, off, z) => [P[i][0] + side[i][0] * off, P[i][1] + side[i][1] * off, z], c = [0, wide, 0, 0], road = [c, c, c, c]; let next = 6;
      for (let i = 0; i + 1 < n; i++) { const j = i + 1, a = P[i][2], b = P[j][2], s0 = run[i], s1 = run[j], rl = z => RAIL * min(1, z / .8), low = z => max(0, z - DEEP), foot = z => z < SOLID ? 0 : z - DEEP;
        f.face([at(i, half, a), at(j, half, b), at(j, -half, b), at(i, -half, a)], up, [[half, s0], [half, s1], [-half, s1], [-half, s0]], ROAD, lanes, road);
        if (max(a, b) >= SOLID) f.face([at(i, half, low(a)), at(j, half, low(b)), at(j, -half, low(b)), at(i, -half, low(a))], [0, 0, -1], [[0, 0], [0, 0], [0, 0], [0, 0]], UNDER);
        for (const q of [1, -1]) { const out = [side[i][0] * q, side[i][1] * q, 0], back = [-out[0], -out[1], 0], o = q * half, in_ = q * (half - THICK);
          f.face([at(i, o, foot(a)), at(j, o, foot(b)), at(j, o, b + rl(b)), at(i, o, a + rl(a))], out, [[s0, 0], [s1, 0], [s1, b + rl(b) - foot(b)], [s0, a + rl(a) - foot(a)]], WALL, DEEP + RAIL);   // the deck's edge and its low wall, down to the ground where the road is low
          f.face([at(i, in_, a), at(j, in_, b), at(j, in_, b + rl(b)), at(i, in_, a + rl(a))], back, [[s0, 0], [s1, 0], [s1, RAIL], [s0, RAIL]], PARAPET, RAIL); f.face([at(i, o, a + rl(a)), at(j, o, b + rl(b)), at(j, in_, b + rl(b)), at(i, in_, a + rl(a))], up, [[s0, RAIL], [s1, RAIL], [s1, RAIL], [s0, RAIL]], PARAPET, RAIL); }
        if (s0 >= next && a >= SOLID) { next = s0 + POSTS; const t = [-side[i][1], side[i][0]], w = .55, top = a - DEEP;   // a post, or two under a wide road
          for (const o of half > 5 ? [-half * .55, half * .55] : [0]) { const m = at(i, o, 0), k = (u, v, z) => [m[0] + t[0] * u * w + side[i][0] * v * w, m[1] + t[1] * u * w + side[i][1] * v * w, z];
            for (const [u0, v0, u1, v1, to] of [[-1, -1, 1, -1, [-side[i][0], -side[i][1], 0]], [1, -1, 1, 1, [t[0], t[1], 0]], [1, 1, -1, 1, [side[i][0], side[i][1], 0]], [-1, 1, -1, -1, [-t[0], -t[1], 0]]]) f.face([k(u0, v0, 0), k(u1, v1, 0), k(u1, v1, top), k(u0, v0, top)], to, [[0, 0], [2 * w, 0], [2 * w, top], [0, top]], WALL, top); } }
      }
      const g = f.geometry(), m = new THREE.Mesh(g, this.cuts.material); m.position.set(P[0][0], 0, -P[0][1]); g.boundingSphere.radius += 80; m.castShadow = m.receiveShadow = !this.cuts.small; m.matrixAutoUpdate = false; m.updateMatrix(); this.cuts.object.add(m); this.ways.push(m);
      P.forEach((p, i) => { const k = floor(p[0] / CELL) * 8192 + floor(p[1] / CELL); if (!grid.has(k)) grid.set(k, []); grid.get(k).push([P, i, wide / 2 + 2, side[i]]); });
    }
    opening.below = (x, y) => { for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const [P, i, reach, s] of grid.get((floor(x / CELL) + a) * 8192 + floor(y / CELL) + b) || []) {
      const p = P[i], X = x - p[0], Y = y - p[1]; if (abs(X * s[0] + Y * s[1]) < reach - .4 && abs(X * s[1] - Y * s[0]) < 7 && p[2] < 14) return true; } return false; };
    known(grid.size ? (x, y, dx = 0, dy = 0) => { let high = 0; const l = hypot(dx, dy); for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const [P, i, reach, s] of grid.get((floor(x / CELL) + a) * 8192 + floor(y / CELL) + b) || []) {
      const p = P[i], off = (x - p[0]) * s[0] + (y - p[1]) * s[1], along = (x - p[0]) * s[1] - (y - p[1]) * s[0]; if (abs(off) > reach || abs(along) > 2.6 || (l && abs(dx * s[1] - dy * s[0]) < .8 * l)) continue;   // a road that crosses stays below
      const o = P[along < 0 ? max(0, i - 1) : min(P.length - 1, i + 1)], d = hypot(o[0] - p[0], o[1] - p[1]) || 1; high = max(high, p[2] + (o[2] - p[2]) * min(1, abs(along) / d)); } return high; } : null);
    return this;
  }
}
