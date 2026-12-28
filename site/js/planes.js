// Draws the planes and the ground they use. Where they are comes from flights.js.
import * as THREE from 'three';
import { Flights, WEEK, pairs } from './flights.js';
import { floored, ribbon, ribbonMaterial } from './railway.js';
import { Tiled, within } from './cull.js';
import { breath } from './helper.js';

const LONG = [34, 42, 66];   // metres nose to tail for small, usual and wide-body planes
const planeScale = d => Math.max(1, Math.pow(d / 750, .85));

export class Planes extends Flights {
  constructor(raw) {
    super(raw); this.list = []; this.made = new Map(); this.checked = NaN;
    this.object = new THREE.Group(); this.object.add(this.ground(), ...this.shapes()); this.trail = null;
  }

  // ---- what stands still
  ground() {
    const box = new THREE.Group(), flat = [], roads = [], strips = [], marks = [];
    for (const { raw: a } of Object.values(this.airports)) {
      for (const ring of a.aprons) flat.push(new THREE.Shape(pairs(ring).map(([x, y]) => new THREE.Vector2(x, y))));
      for (const [kind, d] of a.lines) if (kind) roads.push({ pts: pairs(d), half: kind === 1 ? 11.5 : 9 });
      const done = new Set(); for (const [x, y, hx, hy, long, wide] of Object.values(a.runways)) {
        const p = [x / 10, y / 10], q = [p[0] + hx * long, p[1] + hy * long], k = [p, q].map(v => v.map(n => Math.round(n / 60))).sort().join(); if (done.has(k)) continue; done.add(k);
        strips.push({ pts: [p, q], half: wide / 2 }); for (let d = 90; d < long - 90; d += 61) marks.push({ pts: [d, d + 36].map(v => [p[0] + hx * v, p[1] + hy * v]), half: .6 });
        for (const [e, s] of [[p, 1], [q, -1]]) for (let k = 0; k < 8; k++) { const o = (k - 3.5) * wide / 9; marks.push({ pts: [12, 55].map(v => [e[0] + hx * v * s - hy * o, e[1] + hy * v * s + hx * o]), half: wide / 34 }); }
      }
    }
    const apron = new THREE.Mesh(new THREE.ShapeGeometry(flat).rotateX(-Math.PI / 2), this.paving = new THREE.MeshLambertMaterial({ color: '#a29f98' }));
    this.tar = [['#8d8c88', 2e5], ['#4d5055', 5000], ['#f4f2ec', 1e6]].map(([color, min]) => ribbonMaterial({ color, min }));
    // Flat on the ground, so they are painted in order instead of being compared by depth.
    [apron, ...[roads, strips, marks].map((v, i) => ribbon(v, this.tar[i]))].forEach((m, i) => { floored(m.material); m.renderOrder = -12 + i * .1; box.add(m); }); this.marks = box.children[3]; this.tiled = box.children.map(m => new Tiled(m, 3000));
    return box;
  }
  /** One plane of length 1, nose towards +x, built from a tube and flat wings. The tail fin is separate because it carries the airline's colour. */
  shapes() {
    const P = [], C = [], quad = (a, b, c, d, k) => { P.push(...a, ...b, ...c, ...a, ...c, ...d); for (let i = 0; i < 6; i++) C.push(k, k, k * 1.01); };
    const rings = [[-.5, .006, .035], [-.36, .034, .012], [-.24, .05, 0], [.32, .05, 0], [.42, .04, -.004], [.48, .02, -.01], [.5, .002, -.012]], round = 10;
    const point = ([x, r, up], i) => { const a = i / round * 2 * Math.PI; return [x, up + Math.cos(a) * r, Math.sin(a) * r]; };
    for (let j = 1; j < rings.length; j++) for (let i = 0; i < round; i++) quad(point(rings[j - 1], i), point(rings[j - 1], i + 1), point(rings[j], i + 1), point(rings[j], i), .96);
    const slab = (at, k, thick) => { const top = at.map(([x, y, z]) => [x, y + thick, z]); quad(...at, k); quad(...top, k); for (let i = 0; i < 4; i++) quad(at[i], at[(i + 1) % 4], top[(i + 1) % 4], top[i], k * .9); };
    for (const s of [-1, 1]) {
      slab([[.13, -.025, .04 * s], [-.09, -.025, .04 * s], [-.17, .012, .46 * s], [-.12, .012, .46 * s]], .8, .009);
      slab([[-.38, .02, .01 * s], [-.46, .02, .01 * s], [-.5, .028, .17 * s], [-.46, .028, .17 * s]], .8, .006);
      const e = (x, r, i) => { const a = i / 8 * 2 * Math.PI; return [x, -.052 + Math.cos(a) * r, .16 * s + Math.sin(a) * r]; };
      for (let i = 0; i < 8; i++) { quad(e(.0, .02, i), e(.0, .02, i + 1), e(.09, .027, i + 1), e(.09, .027, i), .62); quad(e(.09, .027, i), e(.09, .027, i + 1), [.075, -.052, .16 * s], [.075, -.052, .16 * s], .2); }
    }
    const mesh = (P, C) => {
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); if (C) g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.computeVertexNormals();
      const m = new THREE.InstancedMesh(g, new THREE.MeshLambertMaterial({ vertexColors: !!C, side: THREE.DoubleSide, emissive: '#fff', emissiveIntensity: 0 }), 700); m.count = 0; m.frustumCulled = false; m.castShadow = true; return m;
    };
    this.body = mesh(P, C); P.length = 0; const fin = [[-.36, .035], [-.47, .035], [-.51, .16], [-.46, .16]], side = z => fin.map(([x, y]) => [x, y, z]); quad(...side(.004), 1); quad(...side(-.004), 1); for (let i = 0; i < 4; i++) quad(side(.004)[i], side(.004)[(i + 1) % 4], side(-.004)[(i + 1) % 4], side(-.004)[i], 1);
    this.tail = mesh(P); return [this.body, this.tail];
  }

  /** One plane, kept as the same object while it is on the map. */
  plane(i) { let p = this.made.get(i); if (!p) { const a = this.about(i); this.made.set(i, p = { i, about: a, length: LONG[a.size], pos: {}, color: new THREE.Color(a.color) }); } return p; }

  /** The numbers of the flights that may be on the map at a second of the week. */
  *around(w) { const { at } = this.flights, n = at.length; for (let i = this.first((w - 9000 + WEEK) % WEEK), k = 0; k < n && (at[i] - w + 9000 + 2 * WEEK) % WEEK < 18000; k++, i = (i + 1) % n) yield i; }
  /** Finds the ways across the airports ahead of time, a few at a time: together they take a tenth of a second. */
  async prepare(w) { let from = performance.now(); const spot = {}; for (const i of this.around((w % WEEK + WEEK) % WEEK)) { this.locate(i, w, spot); if (performance.now() - from > 8) { await breath(); from = performance.now(); } } return this; }
  /** Move every plane to a second of the week, and draw those near enough to see. */
  update(w, camera, D, night, chosen, cover = null) {
    w = (w % WEEK + WEEK) % WEEK;
    if (!(Math.abs(w - this.checked) < 1)) {   // which flights are on the map changes slowly, so once a second is enough
      this.checked = w; const old = this.made, list = []; this.made = new Map(); const spot = {};
      for (const i of this.around(w)) if (this.locate(i, w, spot)) { if (old.has(i)) this.made.set(i, old.get(i)); list.push(this.plane(i)); }
      this.list = list;
    }
    const m = new THREE.Matrix4(), e = new THREE.Euler(0, 0, 0, 'YZX'), q = new THREE.Quaternion(), v = new THREE.Vector3(), s = new THREE.Vector3(); let count = 0, close = false; this.marks.visible = D < 9000;
    const { planes } = (this.view ||= new THREE.Frustum()).setFromProjectionMatrix((this.mix ||= new THREE.Matrix4()).multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)), x = camera.position.x, y = -camera.position.z; for (const t of this.tiled) t.pick(b => { const more = 60 + D * .1; return within(planes, b[0] - more, b[1] - more, b[2] + more, b[3] + more, b[4]); });   // the camera is that of the picture before, so there is some room to spare
    for (const p of this.list) {
      const o = p.pos; o.on = this.locate(p.i, w, o); if (!o.on) continue; o.D = v.set(o.x, o.y, o.z).distanceTo(camera.position);
      if (D > 22000 && p !== chosen || o.D > 60000 || count >= 700) continue;   // from further away the labels draw a small plane instead
      const big = o.up > 0 || o.speed ? planeScale(o.D) : Math.min(1.6, planeScale(o.D)), size = p.length * big, wide = size + 60 + o.D * .06; if (o.D > D + 4000 && (!within(planes, o.x - wide, -o.z - wide, o.x + wide, -o.z + wide, o.y + wide) || cover?.box(o.x - wide, -o.z - wide, o.x + wide, -o.z + wide, o.y + size))) continue; close ||= o.D < D + 4000; e.set(o.bank, Math.atan2(o.ty, o.tx), o.pitch); q.setFromEuler(e); m.compose(v.set(o.x, o.y + size * .035, o.z), q, s.setScalar(size));
      this.body.setMatrixAt(count, m); this.tail.setMatrixAt(count, m); this.tail.setColorAt(count++, p.color);
    }
    this.body.count = this.tail.count = count; this.body.visible = this.tail.visible = count > 0; this.body.castShadow = this.tail.castShadow = close; this.body.instanceMatrix.needsUpdate = this.tail.instanceMatrix.needsUpdate = true; if (this.tail.instanceColor) this.tail.instanceColor.needsUpdate = true;
    if (this.night !== night) { this.night = night; this.body.material.emissiveIntensity = night ? .3 : .06; this.tail.material.emissiveIntensity = night ? .08 : 0; this.paving.color.set(night ? '#4a4d52' : '#a29f98'); ['#8d8c88', '#4d5055', '#f4f2ec'].forEach((c, i) => this.tar[i].uniforms.uColor.value.set(night ? ['#3a3d42', '#5d626a', '#d9dad8'][i] : c)); }
  }
  /** Show the whole path of one plane as a line in the sky, or none. */
  follow(p) {
    if (this.trail) { this.object.remove(this.trail); this.trail.geometry.dispose(); this.trail.material.dispose(); this.trail = null; } if (!p) return;
    const { x, y, h } = this.paths[this.flights.path[p.i]], pts = x.map((v, i) => [v, y[i], Math.max(0, h[i] - 4)]);   // just under the plane
    this.trail = ribbon([{ pts, half: 1.5 }], ribbonMaterial({ color: p.about.color, min: 700, opacity: .5, glow: true })); this.trail.material.depthWrite = false; this.object.add(this.trail);
  }
}
