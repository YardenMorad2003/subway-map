// The High Line: a park on an old railway, one storey above the streets of Chelsea. Its outline is real, from tools/lawns/highline.py, whose header says what is worked out and what is made up.
//
// It is cut into pieces of about 60 m. Each piece has its deck, and the plants, benches and lamps on it from lawn-things.js: detailed ones near the camera, simple ones further off, none far away.
import * as THREE from 'three';
import { Bed, OF, shape } from './lawn-things.js';
import { BENCH, BUSH, FERN, FLOWERS, REEDS } from './lawn-shapes.js';

const EACH = 30, NEAR = 45, FAR = 200, DECK = 2600, PLAIN = 420, PATH = 1.75;   // places in a piece; metres from which it is simpler, without plants, and gone; from where it has no rails and long pieces; half the width of the path
const { METAL, CONCRETE, PLANKS, SOIL, LINKS } = OF, { sin, max, min, hypot, atan2 } = Math, chance = n => { const v = sin(n * 91.7 + 1.3) * 43758.5453; return v - Math.floor(v); };

export class HighLine {
  /** @param make (kind, how high, for the shadow?) gives the material of things that stand so high */
  constructor(small, make) { this.small = small; this.make = make; this.deck = small ? 700 : DECK; this.near = small ? 15 : NEAR; this.far = small ? 90 : FAR; this.object = new THREE.Group(); this.object.visible = false; this.pieces = []; this.looks = new Map(); }
  look(kind) { let m = this.looks.get(kind); if (!m) this.looks.set(kind, m = [this.make(kind, kind === null ? 0 : this.high, false), this.make(kind, kind === null ? 0 : this.high, true)]); return m; }
  async load(url) {
    const d = await (await fetch(url)).json(); this.high = d.high;
    for (const [n, l] of d.lines.entries()) {
      const p = []; let x = 0, y = 0; for (let i = 0; i < l.length; i += 5) { x += l[i]; y += l[i + 1]; p.push({ x: x / 10, z: -y / 10, left: l[i + 2] / 10, right: l[i + 3] / 10, free: l[i + 4] }); }
      p.forEach((q, i) => { const a = p[max(0, i - 1)], b = p[min(p.length - 1, i + 1)], long = hypot(b.x - a.x, b.z - a.z); q.sx = (b.z - a.z) / long; q.sz = -(b.x - a.x) / long; q.i = i; q.off = max(-1, min(1, 1.5 * sin(i * .061 + n) + .8 * sin(i * .023))) * max(0, min(q.left, q.right) - PATH - 1.3); });   // s points to the left; the path winds between the beds
      for (let i = 0; i + 1 < p.length; i += EACH) this.pieces.push({ at: p.slice(i, i + EACH + 1), ends: [i === 0, i + EACH + 1 >= p.length], x: p[min(p.length - 1, i + EACH / 2)].x, z: p[min(p.length - 1, i + EACH / 2)].z });
    }
  }
  /** Show what is near (x, z), h metres up. Builds at most one piece a call. */
  update(x, z, h, on) {
    this.object.visible = on; if (!on) return false; let built = false;
    for (const p of this.pieces) {
      const far = hypot(max(0, hypot(p.x - x, p.z - z) - 30), h); if (far < this.deck && !p.deck && !built) { this.build(p); built = true; } if (!p.deck) continue; p.deck.visible = far < PLAIN; p.plain.visible = far >= PLAIN && far < this.deck; if (far > this.deck * 1.3) { this.drop(p); continue; }
      if (far < this.far && !p.green && !built) { this.plant(p); built = true; } if (p.green) { p.green[0].visible = far < this.near; p.green[1].visible = far >= this.near && far < this.far; }
    } return built;
  }
  drop(p) { const gone = m => { const g = m.geometry; if (m !== p.deck && m !== p.plain) { for (const a of ['position', 'normal', 'tint', 'leaf']) g.deleteAttribute(a); g.setIndex(null); } g.dispose(); }; for (const g of p.green || []) { g.children.forEach(gone); this.object.remove(g); } for (const m of [p.deck, p.plain]) if (m) { gone(m); this.object.remove(m); } p.deck = p.plain = p.green = null; }
  letGo() { this.pieces.forEach(p => this.drop(p)); for (const l of this.looks.values()) l.forEach(m => m.dispose()); this.looks.clear(); }
  mesh(s, kind, spots, p) {
    const g = new THREE.InstancedBufferGeometry(); for (const a of ['position', 'normal', 'tint', 'leaf']) g.setAttribute(a, s[a]); g.attributes.tint.normalized = true; g.setIndex(s.index); g.setAttribute('spot', new THREE.InstancedBufferAttribute(new Float32Array(spots), 4)); g.instanceCount = spots.length / 4; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 5, 0), 55);
    const [look, cast] = this.look(kind), m = new THREE.Mesh(g, look); m.position.set(p.x, 0, p.z); m.castShadow = kind !== FLOWERS && kind !== FERN; m.receiveShadow = true; m.customDepthMaterial = cast; return m;
  }
  build(p) { p.deck = this.shape(p, 1); p.plain = this.shape(p, 4); this.object.add(p.deck, p.plain); }
  /** The bridge itself. `step`: 1 for all of it, more for as many places in one piece, without rails and edges. */
  shape(p, step) {
    const k = new Bed(), H = this.high, B = H - 1.35, on = (q, s, y) => [q.x - p.x + q.sx * s, y, q.z - p.z + q.sz * s], strip = (a, b, s, S, y, Y, colour, made, up = [0, 1, 0]) => k.cards.push({ p: [on(a, s[0], y), on(b, s[1], y), on(b, S[1], Y), on(a, S[0], Y)], n: Array(4).fill(up), uv: [[s[0], a.i * 2], [s[1], b.i * 2], [S[1], b.i * 2], [S[0], a.i * 2]], shade: [1, 1, 1, 1], layer: 0, colour, made });
    for (let i = 0; i + 1 < p.at.length; i += step) {
      const a = p.at[i], b = p.at[min(i + step, p.at.length - 1)], L = [a.left, b.left], R = [-a.right, -b.right], l = [min(a.off + PATH, a.left - .5), min(b.off + PATH, b.left - .5)], r = [max(a.off - PATH, .5 - a.right), max(b.off - PATH, .5 - b.right)], out = [a.sx, 0, a.sz], back = [-a.sx, 0, -a.sz], near = v => v.map(q => q - Math.sign(q) * .12);
      strip(a, b, l, near(L), H, H + .08, '#4a3a2b', SOIL); strip(a, b, r, near(R), H, H + .08, '#4a3a2b', SOIL); strip(a, b, l, r, H + .02, H + .02, '#84878a', PLANKS); strip(a, b, L, R, B, B, '#6d7573', METAL, [0, -1, 0]);
      for (const [e, way, inside] of [[L, out, back], [R, back, out]]) {
        if (step > 1) { strip(a, b, e, e, B, H + .28, '#39423f', METAL, way); continue; }
        strip(a, b, e, e, B, H + .28, '#39423f', METAL, way); strip(a, b, near(e), near(e), H, H + .28, '#39423f', METAL, inside); strip(a, b, e, near(e), H + .28, H + .28, '#4b5551', METAL); strip(a, b, e.map(q => q * 1.012), e.map(q => q * 1.012), B, B + .14, '#4b5551', METAL, way); strip(a, b, e.map(q => q * 1.012), e.map(q => q * 1.012), H - .10, H + .06, '#4b5551', METAL, way);
        for (const y of [.52, .70, .88, 1.06]) strip(a, b, near(e), near(e), H + y, H + y + (y > 1 ? .05 : .022), y > 1 ? '#5a625f' : '#767e7c', METAL, way); const c = on(a, near(e)[0], 0); k.box(c[0] - .025, c[0] + .025, H + .2, H + 1.1, c[2] - .025, c[2] + .025, '#4b5551', METAL, 'yY'); const o = on(a, e[0] * 1.012, 0); k.box(o[0] - .05, o[0] + .05, B, H + .1, o[2] - .05, o[2] + .05, '#434c49', METAL, 'yY');
      }
    }
    for (const a of p.at.slice(0, -1)) {
      if (a.i % 7 === 3 && a.free) for (const s of [max(1.2, a.left - 1.3), -max(1.2, a.right - 1.3)]) { const c = on(a, s, 0), t = .19; k.box(c[0] - t, c[0] + t, 0, B, c[2] - t, c[2] + t, '#343c3a', METAL, 'yY'); if (step > 1) continue; k.box(c[0] - .34, c[0] + .34, 0, .32, c[2] - .34, c[2] + .34, '#7d7a72', CONCRETE, 'y'); k.box(c[0] - .32, c[0] + .32, B - .4, B, c[2] - .32, c[2] + .32, '#3e4744', METAL, 'Y'); }
      if (a.i % 7 === 3) { const c = [on(a, a.left, 0), on(a, -a.right, 0)]; for (const y of [[B - .5, B]]) k.sheet([[c[0][0], y[0], c[0][2]], [c[1][0], y[0], c[1][2]], [c[1][0], y[1], c[1][2]], [c[0][0], y[1], c[0][2]]], '#2f3735', METAL); }
    }
    p.ends.forEach((e, i) => { if (!e) return; const a = p.at.at(i ? -1 : 0), [c, d] = [on(a, a.left, 0), on(a, -a.right, 0)]; k.sheet([[c[0], B, c[2]], [d[0], B, d[2]], [d[0], H + 1.1, d[2]], [c[0], H + 1.1, c[2]]], '#39423f', METAL); });
    return this.mesh(k.done(20), null, [0, 0, 0, 90], p);
  }
  plant(p) {
    const list = {}, put = (kind, q, s, turn, own) => (list[kind] ||= []).push(q.x - p.x + q.sx * s, q.z - p.z + q.sz * s, turn, own);
    p.at.slice(0, -1).forEach(q => {
      const seat = q.i % 11 === 5; for (const side of [1, -1]) {
        const edge = side > 0 ? q.left : q.right, from = side * q.off + PATH, bed = chance(Math.floor(q.i / 6) * 2 + side); if (seat && side > 0 === chance(q.i) > .5) { put(BENCH, q, q.off + side * (PATH - .55), atan2(q.sz * side, -q.sx * side), 0); continue; }
        for (let s = from + .4, n = 0; s < edge - .35; s += .85, n++) for (const half of [0, 1]) { const c = chance(q.i * 31 + n * 7 + side * 3 + half * 13), f = { ...q, x: q.x + q.sz * (half - .5 + c * .5), z: q.z - q.sx * (half - .5 + c * .5) }; if (c < .10 || this.small && (n + half + q.i) % 2) continue; put(c < .56 ? REEDS : bed < .35 ? FLOWERS : bed < .7 ? FERN : c < .75 ? BUSH : FLOWERS, f, side * (s + .3 * (c - .5)), c * 40, Math.floor(c * 9973) % 256); }
      }
    });
    p.green = [true, false].map(fine => { const g = new THREE.Group(); for (const [kind, spots] of Object.entries(list)) g.add(this.mesh(shape(+kind, fine), +kind, spots, p)); g.visible = false; this.object.add(g); return g; });
  }
}
