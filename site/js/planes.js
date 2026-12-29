// Draws the planes and the ground they use. Where they are comes from flights.js.
import * as THREE from 'three';
import { Flights, WEEK, pairs } from './flights.js';
import { floored, ribbon, ribbonMaterial, shared } from './railway.js';
import { Tiled, within } from './cull.js';
import { planePaint, planeShape } from './plane-shapes.js';
import { small } from './small.js';
import { breath } from './helper.js';

const LONG = [32, 40, 66], MOST = 900, CLOSE = 1300;   // metres nose to tail for small, usual and wide-body planes; how many can be drawn; how near the detailed shape is used
const planeScale = d => Math.max(1, Math.pow(d / 2500, .5));   /* near true size: 1.4 times at 5 km, 2.8 times at 20 km (it was 5 and 16 times, and at dusk a plane was as long as a tower is high); a tap still finds a plane within 14 to 30 pixels, see labels.js */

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
  /** All planes in two forms, detailed and plain. */
  shapes() {
    const paint = planePaint({ uDay: shared.uDay }), mesh = fine => { const m = new THREE.InstancedMesh(planeShape(fine), paint, fine ? 160 : MOST); m.setColorAt(0, new THREE.Color()); m.count = 0; m.frustumCulled = false; m.castShadow = true; m.receiveShadow = true; return m; };
    this.fine = small ? null : mesh(true); this.plain = mesh(false); return small ? [this.plain] : [this.plain, this.fine];
  }
  /** Real ground for the airports. `fields`: from works.json, whose stands must be settled first. */
  async dress(fields) { const { airfield } = await import('./airfield.js'), all = new THREE.Group(); for (const _ of airfield(fields, this.raw.airports, all)) await breath(); all.visible = false; this.object.add(this.field = all); }
  /** Planes on stands that the timetable leaves empty: made up, so nothing can be asked about them. */
  park() {
    this.parked = [];
    const luck = (a, b) => { const v = Math.sin(a * 12.9898 + b * 78.233) * 43758.5453; return v - Math.floor(v); }, f = this.flights;
    for (const a of Object.values(this.airports)) {
      const own = []; for (let i = 0; i < f.at.length; i += 7) if (this.paths[f.path[i]].airport === a.code) own.push(f.airline[i]); const put = (stand, gate, i) => {
        const [x, y] = stand.line.at(-1), [u, v] = stand.line.at(-2), l = Math.hypot(x - u, y - v), hx = (x - u) / l, hy = (y - v) / l, long = LONG[stand.size] * (.94 + .10 * luck(x, y)), cargo = gate < 0 && stand.size === 2 && luck(y, x) < .4; if (gate < 0 && luck(x, y) > .66) return;
        this.parked.push({ x: x - hx * long * .43, y: y - hy * long * .43, turn: Math.atan2(hy, hx), long, gate, a, i, color: new THREE.Color(cargo ? ['#55595f', '#7d2b2b', '#2b4a7d', '#b88a2e'][i % 4] : this.raw.airlines[own[Math.floor(luck(x, i) * own.length)]][2]) }); };
      a.spare.forEach((s, i) => put(s, -1, i)); a.stands.forEach((s, i) => s && put(s, i, i));
    }
    this.seen = NaN; this.checked = NaN;
  }
  /** Which of them are there just now: a gate has one while no flight needs it for a good hour, and then not always. */
  idle(w) {
    if (!this.parked || Math.abs(w - this.seen) < 30) return; this.seen = w; const day = Math.floor(w / 21600);
    for (const p of this.parked) p.here = p.gate < 0 || (p.i * 37 + day * 11) % 10 < 8 && !this.taken(p.a)[p.gate].some(([from, to]) => { const a = ((from - w) % WEEK + WEEK) % WEEK, long = to - from; return a < 2400 || a > WEEK - long - 600; });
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
    this.idle(w); const m = new THREE.Matrix4(), e = new THREE.Euler(0, 0, 0, 'YZX'), q = new THREE.Quaternion(), v = new THREE.Vector3(), s = new THREE.Vector3(); let count = 0, near = 0, close = false; this.marks.visible = D < 9000;
    const put = (color, d) => { if (this.fine && d < CLOSE && near < 160) { this.fine.setMatrixAt(near, m); this.fine.setColorAt(near++, color); } else if (count < MOST) { this.plain.setMatrixAt(count, m); this.plain.setColorAt(count++, color); } };
    const { planes } = (this.view ||= new THREE.Frustum()).setFromProjectionMatrix((this.mix ||= new THREE.Matrix4()).multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)), x = camera.position.x, y = -camera.position.z; for (const t of this.tiled) t.pick(b => { const more = 60 + D * .1; return within(planes, b[0] - more, b[1] - more, b[2] + more, b[3] + more, b[4]); });   // the camera is that of the picture before, so there is some room to spare
    for (const p of this.list) {
      const o = p.pos; o.on = this.locate(p.i, w, o); if (!o.on) continue; o.D = v.set(o.x, o.y, o.z).distanceTo(camera.position);
      if (D > 22000 && p !== chosen || o.D > 60000 ) continue;   // from further away the labels draw a small plane instead
      const big = o.up > 0 || o.speed ? planeScale(o.D) : Math.min(1.6, planeScale(o.D)), size = p.length * big, wide = size + 60 + o.D * .06; if (o.D > D + 4000 && (!within(planes, o.x - wide, -o.z - wide, o.x + wide, -o.z + wide, o.y + wide) || cover?.box(o.x - wide, -o.z - wide, o.x + wide, -o.z + wide, o.y + size))) continue; close ||= o.D < D + 4000; e.set(o.bank, Math.atan2(o.ty, o.tx), o.pitch); q.setFromEuler(e); m.compose(v.set(o.x, o.y + size * .035, o.z), q, s.setScalar(size));
      put(p.color, o.D);
    }
    if (this.parked && this.field?.visible && D < 15000) for (const p of this.parked) {
      if (!p.here) continue; const d = v.set(p.x, 0, -p.y).distanceTo(camera.position), wide = p.long; if (d > 14000 || !within(planes, p.x - wide, p.y - wide, p.x + wide, p.y + wide, 20)) continue; close ||= d < D + 4000;
      e.set(0, p.turn, 0); q.setFromEuler(e); m.compose(v.set(p.x, 2.2 + p.long * .035, -p.y), q, s.setScalar(p.long)); put(p.color, d);
    }
    for (const [mesh, n] of [[this.plain, count], [this.fine, near]]) if (mesh) { mesh.count = n; mesh.visible = n > 0; mesh.castShadow = close; if (!n) continue; for (const a of [mesh.instanceMatrix, mesh.instanceColor]) { a.clearUpdateRanges(); a.addUpdateRange(0, n * a.itemSize); a.needsUpdate = true; } }
    if (this.night !== night) { this.night = night; this.paving.color.set(night ? '#4a4d52' : '#a29f98'); ['#8d8c88', '#4d5055', '#f4f2ec'].forEach((c, i) => this.tar[i].uniforms.uColor.value.set(night ? ['#3a3d42', '#5d626a', '#d9dad8'][i] : c)); }
  }
  /** The real ground instead of the plain one, in the realistic look. */
  real(on, camera, height) {
    if (!this.field) return; const show = on && this.object.visible; this.field.visible = show; for (const m of this.object.children[0].children) m.visible = !show && (m !== this.marks || m.visible); this.field.material.uniforms.uPixel.value = 2 * Math.tan(camera.fov * Math.PI / 360) / height;
  }
  /** Show the whole path of one plane as a line in the sky, or none. */
  follow(p) {
    if (this.trail) { this.object.remove(this.trail); this.trail.geometry.dispose(); this.trail.material.dispose(); this.trail = null; } if (!p) return;
    const { x, y, h } = this.paths[this.flights.path[p.i]], pts = x.map((v, i) => [v, y[i], Math.max(0, h[i] - 4)]);   // just under the plane
    this.trail = ribbon([{ pts, half: 1.5 }], ribbonMaterial({ color: p.about.color, min: 700, opacity: .5, glow: true })); this.trail.material.depthWrite = false; this.object.add(this.trail);
  }
}
