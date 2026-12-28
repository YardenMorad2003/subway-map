// Little Island: a park of hills on 132 concrete pots in the Hudson. Data: site/phone/data/island.json, made by tools/lawns/island.py, whose header says what is real, worked out and made up.
// Its trees are in data/t/ with all others; trees.js asks high() how high each stands.
import * as THREE from 'three';
import { shared } from './railway.js';
import { unzip } from './shapes.js';

export const CELL = '-3_0';   // the square its trees are in
const WIDE = 140, HALF = WIDE / 2, STEP = .07, SMOOTH = 4, WATER = -2.6, X = -5120, Z = -1333;   // the grid of heights in metres, a step of it; the first so many surfaces are ground, whose light runs on from face to face; how deep the pots go; the middle
//             paving bed lawn rock seat stage step edge deck rail hut mast pots
const COLOUR = ['#a59d92', '#46572c', '#607a3c', '#8b8880', '#93785a', '#a58963', '#a39c90', '#a9a59b', '#8f8d88', '#6b706d', '#6b675c', '#565b5b', '#b9b5aa'].map(c => new THREE.Color(c)), POT = 12;
const CUP = [[1, 0], [.93, .32], [.58, .68], [.18, .94], [.14, 1]], { max, min, hypot, floor } = Math;   // a pot from its rim down: how wide, how deep
let file = null;
const data = base => file ||= fetch(base + 'island.json').then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).then(d => unzip(d.data)).then(b => {
  const v = new DataView(b.buffer), [V, T, pots, corners] = [0, 4, 8, 12].map(o => v.getUint32(o, true)); let at = 16; const short = n => { const a = new Int16Array(n); for (let i = 0; i < n; i++, at += 2) a[i] = v.getInt16(at, true); return a; }, bytes = n => b.slice(at, at += n);
  return { place: short(V * 3), index: new Uint16Array(short(T * 3).buffer), what: bytes(T), sides: bytes(pots), rims: short(corners * 3), high: bytes(WIDE * WIDE) };
}).catch(e => { file = null; throw e; });

/** How high the ground is at (x, z), for the trees. If the file does not come, they stand on the water's level. */
export const high = base => data(base).then(({ high }) => (x, z) => { const i = floor(x - X) + HALF, j = floor(Z - z) + HALF; return i >= 0 && j >= 0 && i < WIDE && j < WIDE ? high[j * WIDE + i] * STEP : 0; }, () => () => 0);

export async function island(base) {
  const { place, index, what, sides, rims } = await data(base), P = [], N = [], C = [], I = [], corner = (a, i) => [a[i * 3] / 100, a[i * 3 + 2] / 100, -a[i * 3 + 1] / 100], unit = w => { const l = hypot(...w) || 1; return w.map(v => v / l); };
  const add = (p, w, c) => { P.push(...p); N.push(w[0] * 127, w[1] * 127, w[2] * 127); C.push(c.r * 255, c.g * 255, c.b * 255); return P.length / 3 - 1; }, across = (a, b, c) => { const u = b.map((v, i) => v - a[i]), v = c.map((q, i) => q - a[i]); return [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; };
  const slope = new Float32Array(place.length), seen = new Map(), ways = Array.from(what, (k, t) => { const at = [0, 1, 2].map(e => index[t * 3 + e]), w = across(...at.map(i => corner(place, i))); if (k < SMOOTH) for (const i of at) for (let q = 0; q < 3; q++) slope[i * 3 + q] += w[q]; return w; });
  what.forEach((k, t) => { for (let e = 0; e < 3; e++) { const i = index[t * 3 + e], id = i * 16 + k; let q = k < SMOOTH ? seen.get(id) : undefined; if (q === undefined) seen.set(id, q = add(corner(place, i), unit(k < SMOOTH ? [...slope.subarray(i * 3, i * 3 + 3)] : ways[t]), COLOUR[k])); I.push(q); } });
  let at = 0; for (const m of sides) {   // every side of a pot's outline is a petal that bends inward to the round foot
    const r = Array.from({ length: m }, (_, i) => corner(rims, at + i)); at += m; const x = r.reduce((a, p) => a + p[0], 0) / m, z = r.reduce((a, p) => a + p[2], 0) / m, wide = r.reduce((a, p) => a + hypot(p[0] - x, p[2] - z), 0) / m, foot = max(WATER + .5, min(...r.map(p => p[1])) - max(2.6, wide * 1.15));
    r.forEach((a, i) => {
      const line = [a, r[(i + 1) % m]].map(p => [p[0] - x, p[1], p[2] - z]), grid = [...CUP.map(([w, down]) => line.map(p => { const l = hypot(p[0], p[2]), k = (w * w * l + (1 - w * w) * wide * w) / l; return [x + p[0] * k, p[1] + (foot - p[1]) * down, z + p[2] * k]; })), line.map(p => { const l = hypot(p[0], p[2]); return [x + p[0] / l * .46, WATER, z + p[2] / l * .46]; })];
      const ids = grid.map((g, j) => { let w = unit(across(g[0], g[1], grid[j ? j - 1 : 1][0])); if (w[0] * line[0][0] + w[2] * line[0][2] < 0) w = w.map(c => -c); return g.map(p => add(p, w, COLOUR[POT])); }); for (let j = 1; j < ids.length; j++) I.push(ids[j][0], ids[j - 1][1], ids[j - 1][0], ids[j][0], ids[j][1], ids[j - 1][1]);
    });
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Int8Array(N), 3, true)); g.setAttribute('color', new THREE.BufferAttribute(new Uint8Array(C), 3, true)); g.setIndex(I); g.computeBoundingSphere(); for (const a of [...Object.values(g.attributes), g.index]) a.onUpload(function () { this.array = null; });
  const mat = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide }); mat.onBeforeCompile = s => { s.uniforms.uDay = shared.uDay; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uDay;').replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb *= mix(vec3(.17, .20, .28), vec3(1.), uDay);'); };
  const m = new THREE.Mesh(g, mat); m.position.set(X, 0, Z); m.castShadow = m.receiveShadow = true; return m;
}
