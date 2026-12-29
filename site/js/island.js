// Little Island: a park of hills on 132 concrete pots in the Hudson. Data: site/data/island.json, made by tools/lawns/island.py, whose header says what is real, worked out and made up.
//
// The land, its stairs, theatre and bridges come as one mesh; the pots are built here from the outline of each. Plants, benches and lamps stand in tiles, detailed near the camera and simple further off.
// The trees are those of site/data/t/; trees.js asks ground() how high each stands.
import * as THREE from 'three';
import { Bed, OF, shape } from './lawn-things.js';
import { BENCH, BUSH, FERN, FLOWERS, LAMP, REEDS } from './lawn-shapes.js';
import { unzip } from './shapes.js';
import { once } from './bytes.js';

const WIDE = 140, HALF = WIDE / 2, STEP = .07, SMOOTH = 4, WATER = -2.6;   // the grid of heights in metres, a step of it; the first so many surfaces are ground, whose light runs on from face to face; how deep the pots go
const TILE = 20, NEAR = 45, FAR = 220, AFAR = 900, LAND = 5200;   // metres: a square of plants; up to where plants are detailed, and seen; from where its pots have few faces; up to where the island is drawn
//             paving bed lawn rock seat stage step edge deck rail hut mast
const COLOUR = ['#aaa195', '#44532a', '#586f38', '#8b8880', '#93785a', '#a58963', '#a39c90', '#a9a59b', '#8f8d88', '#4d5452', '#6b675c', '#565b5b'], MADE = [OF.SLAB, OF.TURF, OF.TURF, OF.ROCK, OF.WOOD, OF.WOOD, OF.SLAB, OF.CONCRETE, OF.PLANKS, OF.METAL, OF.WOOD, OF.METAL], POT = '#b9b5aa';
const { sin, max, min, hypot, floor, PI } = Math, chance = n => { const v = sin(n * 91.7 + 1.3) * 43758.5453; return v - floor(v); };
const CUP = [[1, 0], [.99, .14], [.93, .32], [.80, .50], [.58, .68], [.34, .83], [.18, .94], [.14, 1]];   // a pot from its rim down: how wide, how deep

export class Island {
  /** @param make (kind, on a hill?, for the shadow?) gives a material of lawns.js; kind null is one for all but plants */
  constructor(small, base, make) {
    this.small = small; this.url = base + 'island.json'; this.make = make; this.near = small ? 15 : NEAR; this.far = small ? 70 : FAR; this.reach = small ? 2600 : LAND; this.object = new THREE.Group(); this.object.visible = false; this.looks = new Map(); this.tiles = null; this.cell = '-3_0'; this.x = -5120; this.z = -1333;
  }
  look(kind) { let m = this.looks.get(kind); if (!m) this.looks.set(kind, m = [this.make(kind, kind !== null, false), this.make(kind, kind !== null, true)]); return m; }
  /** The file, read once. */
  data() {
    return this.file ||= fetch(this.url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).then(async d => {
      const b = await unzip(d.data), v = new DataView(b.buffer, b.byteOffset, b.byteLength), [V, T, pots, corners] = [0, 4, 8, 12].map(o => v.getUint32(o, true)); let at = 16; const short = n => { const a = new Int16Array(n); for (let i = 0; i < n; i++, at += 2) a[i] = v.getInt16(at, true); return a; }, bytes = n => b.slice(at, at += n);
      const place = short(V * 3), index = new Uint16Array(short(T * 3).buffer), what = bytes(T), sides = bytes(pots), rims = short(corners * 3), high = bytes(WIDE * WIDE), grows = bytes(WIDE * WIDE); return { place, index, what, sides, rims, high, grows, benches: d.benches, lamps: d.lamps };
    }).catch(e => { this.file = null; throw e; });
  }
  /** How high the ground is at (x, z), for the trees; 0 beside the island. */
  async ground() {
    try { const { high, grows } = await this.data(); return (x, z) => { const i = floor(x - this.x) + HALF, j = floor(this.z - z) + HALF; return i >= 0 && j >= 0 && i < WIDE && j < WIDE && (grows[j * WIDE + i] || hypot(x - this.x, z - this.z) < HALF) ? high[j * WIDE + i] * STEP : 0; }; } catch { return null; }
  }
  /** Show what is near (x, z), h metres up. Builds at most one part a call; returns whether it did. */
  update(x, z, h, on) {
    const far = hypot(max(0, hypot(this.x - x, this.z - z) - 90), h); this.object.visible = on && far < this.reach; if (far > this.reach * 1.3 && this.land) this.letGo(); if (!this.object.visible) return false;
    if (!this.land) { if (!this.asked) { this.asked = true; this.data().then(d => { this.ready = d; }).catch(e => { console.warn('Little Island did not load', e); setTimeout(() => { this.asked = false; }, 2e4); }); } if (!this.ready) return false; this.build(this.ready); return true; }
    this.land.geometry.setDrawRange(...this.ranges[far > AFAR ? 1 : 0]); let built = false;
    for (const t of this.tiles) {
      const d = hypot(max(0, hypot(t.x - x, t.z - z) - TILE * .7), max(0, h - t.y)); if (d < this.far && !t.green && !built) { this.plant(t); built = true; } if (!t.green) continue;
      t.green[0].visible = d < this.near; t.green[1].visible = d >= this.near && d < this.far; if (d > this.far * 2.5) this.bare(t);
    } return built;
  }
  bare(t) { for (const g of t.green || []) { for (const m of g.children) { for (const a of ['position', 'normal', 'tint', 'leaf']) m.geometry.deleteAttribute(a); m.geometry.setIndex(null); m.geometry.dispose(); } this.object.remove(g); } t.green = null; }
  letGo() { for (const t of this.tiles || []) this.bare(t); if (this.land) { this.object.remove(this.land); this.land.geometry.dispose(); } this.land = this.tiles = this.ready = this.file = null; this.asked = false; for (const l of this.looks.values()) l.forEach(m => m.dispose()); this.looks.clear(); }
  mesh(s, kind, spots, x, z, r) {
    const g = new THREE.InstancedBufferGeometry(); for (const a of ['position', 'normal', 'tint', 'leaf']) g.setAttribute(a, s[a]); g.attributes.tint.normalized = true; g.setIndex(s.index); g.setAttribute('spot', new THREE.InstancedBufferAttribute(new Float32Array(spots), 4)); g.instanceCount = spots.length / 4; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 6, 0), r);
    const [look, cast] = this.look(kind), m = new THREE.Mesh(g, look); m.position.set(x, 0, z); m.castShadow = kind !== FLOWERS && kind !== FERN; m.receiveShadow = true; m.customDepthMaterial = cast; return m;
  }
  build(d) {
    const { place, index, what, sides, rims } = d, n = what.length, corner = i => [place[i * 3] / 100, place[i * 3 + 2] / 100, -place[i * 3 + 1] / 100], P = [], N = [], C = [], L = [], I = [], paints = COLOUR.map(c => new THREE.Color(c).convertLinearToSRGB());
    const add = (p, w, c, made) => { P.push(...p); N.push(w[0] * 127, w[1] * 127, w[2] * 127); C.push(c.r * 255, c.g * 255, c.b * 255, made); L.push(p[0], p[2], 0); return P.length / 3 - 1; };
    // The light on the hills runs smoothly over them; everything built has flat sides.
    const slope = new Float32Array(place.length), ways = []; for (let t = 0; t < n; t++) { const [a, b, c] = [0, 1, 2].map(k => corner(index[t * 3 + k])), u = b.map((v, i) => v - a[i]), v = c.map((q, i) => q - a[i]), w = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; ways.push(w); if (what[t] < SMOOTH) for (let k = 0; k < 3; k++) for (let i = 0; i < 3; i++) slope[index[t * 3 + k] * 3 + i] += w[i]; }
    const unit = w => { const l = hypot(...w) || 1; return [w[0] / l, w[1] / l, w[2] / l]; }, seen = new Map();
    for (let t = 0; t < n; t++) { const k = what[t]; for (let e = 0; e < 3; e++) { const i = index[t * 3 + e], id = i * 16 + k; let q = k < SMOOTH ? seen.get(id) : undefined; if (q === undefined) { q = add(corner(i), unit(k < SMOOTH ? [slope[i * 3], slope[i * 3 + 1], slope[i * 3 + 2]] : ways[t]), paints[k], MADE[k]); seen.set(id, q); } I.push(q); } }
    // Pots: every side of the outline is a petal, bulging a little, that bends inward to the round foot.
    const grey = new THREE.Color(POT).convertLinearToSRGB(), rows = this.small ? CUP.filter((_, i) => i % 2 === 0 || i === 7) : CUP, parts = this.small ? 1 : 3; let at = 0; const ground = I.length, bowls = [], plain = [];
    for (const m of sides) {
      const r = Array.from({ length: m }, (_, i) => corner2(rims, at + i)); at += m; const x = r.reduce((a, p) => a + p[0], 0) / m, z = r.reduce((a, p) => a + p[2], 0) / m, wide = r.reduce((a, p) => a + hypot(p[0] - x, p[2] - z), 0) / m, low = min(...r.map(p => p[1])), foot = max(WATER + .5, low - max(2.6, wide * 1.15)), own = .9 + .16 * chance(at);
      r.forEach((a, i) => {
        const b = r[(i + 1) % m], line = Array.from({ length: parts + 1 }, (_, k) => { const s = k / parts, bow = 1 + .07 * sin(s * PI); return [(a[0] + (b[0] - a[0]) * s - x) * bow, a[1] + (b[1] - a[1]) * s + .25 * sin(s * PI), (a[2] + (b[2] - a[2]) * s - z) * bow]; });
        const grid = [...rows.map(([w, down]) => line.map(p => { const l = hypot(p[0], p[2]), round = wide * w, k = (w * w * l + (1 - w * w) * round) / l; return [x + p[0] * k, p[1] + (foot - p[1]) * down, z + p[2] * k]; })), line.map(p => { const l = hypot(p[0], p[2]); return [x + p[0] / l * .46, WATER, z + p[2] / l * .46]; })], ids = grid.map((g, j) => g.map((p, k) => {
          const e = grid[max(0, j - 1)][k], f = grid[min(grid.length - 1, j + 1)][k], o = g[min(parts, k + 1)], q = g[max(0, k - 1)], u = o.map((v, i) => v - q[i]), v = e.map((c, i) => c - f[i]), w = unit([u[2] * v[1] - u[1] * v[2], u[0] * v[2] - u[2] * v[0], u[1] * v[0] - u[0] * v[1]]), s = own * (1 - .22 * (k === 0 || k === parts)), out = w[0] * (p[0] - x) + w[2] * (p[2] - z) < 0 ? w.map(c => -c) : w; return add(p, out, { r: grey.r * s, g: grey.g * s, b: grey.b * s }, OF.CONCRETE);
        })); for (let j = 1; j < ids.length; j++) for (let k = 1; k <= parts; k++) bowls.push(ids[j][k - 1], ids[j - 1][k], ids[j - 1][k - 1], ids[j][k - 1], ids[j][k], ids[j - 1][k]); for (let j = 0, e = ids.length - 1; j < e;) { const o = min(e, j + 3), [a, b, c, d] = [ids[j][0], ids[j][parts], ids[o][0], ids[o][parts]]; plain.push(c, b, a, c, d, b); j = o; }
      });
    }
    // The list: the pots in full, the ground and what is built, the pots with few faces. From AFAR on the first part is left out, nearer the last one.
    const all = new (P.length / 3 > 65535 ? Uint32Array : Uint16Array)(bowls.length + ground + plain.length); all.set(bowls); all.set(I, bowls.length); all.set(plain, bowls.length + ground); this.ranges = [[0, bowls.length + ground], [bowls.length, ground + plain.length]];
    const s = { position: new THREE.BufferAttribute(new Float32Array(P), 3), normal: new THREE.BufferAttribute(new Int8Array(N), 3, true), tint: new THREE.BufferAttribute(new Uint8Array(C), 4), leaf: new THREE.BufferAttribute(new Float32Array(L), 3), index: new THREE.BufferAttribute(all, 1) };
    this.land = this.mesh(s, null, [0, 0, 0, 90], this.x, this.z, 130); for (const a of [...Object.values(s)]) once(a); this.object.add(this.land); this.set(d);
  }
  /** Where things grow and stand, in tiles. */
  set({ high, grows, benches, lamps }) {
    const tiles = new Map(), put = (kind, x, z, turn, own) => {
      const i = min(WIDE - 1, max(0, floor(x) + HALF)), j = min(WIDE - 1, max(0, floor(-z) + HALF)), k = floor(x / TILE) + '_' + floor(z / TILE); let t = tiles.get(k); if (!t) { const cx = (floor(x / TILE) + .5) * TILE, cz = (floor(z / TILE) + .5) * TILE; tiles.set(k, t = { cx, cz, x: this.x + cx, z: this.z + cz, y: high[j * WIDE + i] * STEP, list: {}, green: null }); }
      const h = (i, j) => high[min(WIDE - 1, max(0, j)) * WIDE + min(WIDE - 1, max(0, i))], u = x + HALF - .5, v = -z + HALF - .5, a = u - floor(u), b = v - floor(v), I = floor(u), J = floor(v), y = (h(I, J) * (1 - a) + h(I + 1, J) * a) * (1 - b) + (h(I, J + 1) * (1 - a) + h(I + 1, J + 1) * a) * b; (t.list[kind] ||= []).push(x - t.cx, z - t.cz, turn, own + 256 * floor(y));
    }, by = this.small ? 1.7 : 1.05;
    for (let y = -HALF; y < HALF; y += by) for (let x = -HALF; x < HALF; x += by) {
      const c = chance(x * 7.3 + y * 131.7), d = chance(x * 57.1 + y * 3.9), X = x + (c - .5) * by * .9, Y = y + (d - .5) * by * .9, i = floor(X) + HALF, j = floor(Y) + HALF; if (i < 0 || j < 0 || i >= WIDE || j >= WIDE || grows[j * WIDE + i] !== 1 || c < .07) continue;
      const bed = chance(floor((X + 2 * sin(Y * .5)) / 5) * 3.1 + floor((Y + 2 * sin(X * .4)) / 5) * 17.7); put(d < .16 ? BUSH : bed < .34 ? REEDS : bed < .60 ? FLOWERS : bed < .82 ? BUSH : FERN, X, -Y, d * 6.283, floor(c * 255));
    }
    for (let i = 0; i < benches.length; i += 3) put(BENCH, benches[i] / 10, -benches[i + 1] / 10, benches[i + 2] / 180 * PI, 0); for (let i = 0; i < lamps.length; i += 2) put(LAMP, lamps[i] / 10, -lamps[i + 1] / 10, 0, 0);
    this.tiles = [...tiles.values()];
  }
  plant(t) { t.green = [true, false].map(fine => { const g = new THREE.Group(); for (const [kind, spots] of Object.entries(t.list)) g.add(this.mesh(shape(+kind, fine), +kind, spots, t.x, t.z, TILE)); g.visible = false; this.object.add(g); return g; }); }
}
const corner2 = (a, i) => [a[i * 3] / 100, a[i * 3 + 2] / 100, -a[i * 3 + 1] / 100];
