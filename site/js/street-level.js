// Down in the streets: the way there, looking around and walking by dragging, and walls that stop the visitor and the camera.
import * as THREE from 'three';
export const LOW = 45;   // metres from the camera to the middle of the view, below which the view belongs to someone standing in the street
const STAND = 17, TURN = .0045, WALK = .0038, GLIDE = 14, EYE = 2.1, LEAST = 1.7;   // metres to the middle of the view for someone who stands in the street; radians a pixel; metres a pixel for each metre of distance; how quickly a drag is followed; heights
const NOT = /tunnel|bridge|expressway|viaduct|thruway|turnpike/i;

export class StreetLevel {
  constructor(canvas, camera, controls, city) {
    Object.assign(this, { camera, controls, city, on: false, eye: null, turn: 0, walk: 0, was: null, part: 1, ground: 0, top: 0, deck: null, want: null, real: new THREE.Vector3(), roads: null });   // ground: how high the visitor's feet are, more than 0 on a bridge; top: how high they look out from the bridge they are on or on the way to or from; deck: the bridge they stand on; want: the one that goal() chose
      // roads is site/data/streets.json: for each square, [major, name, x, y, steps ...] in tenths of a metre
    const held = new Map(); canvas.addEventListener('pointerdown', e => held.set(e.pointerId, e.button === 0 && !e.ctrlKey && !e.metaKey && !e.shiftKey ? { x: e.clientX, y: e.clientY } : null));
    for (const k of ['pointerup', 'pointercancel']) addEventListener(k, e => held.delete(e.pointerId));
    addEventListener('pointermove', e => { const p = held.get(e.pointerId); if (!p) return; if (this.on && held.size === 1) { this.turn += e.clientX - p.x; this.walk += e.clientY - p.y; } p.x = e.clientX; p.y = e.clientY; });
  }

  /** The nearest spot in the middle of a street with no building over it: { x, y, az }, with the direction the street runs in. */
  nearest(x, y, far = 500) {
    if (!this.roads) return null; const near = [];
    for (let i = Math.floor((x - far) / 2000); i <= Math.floor((x + far) / 2000); i++) for (let j = Math.floor((y - far) / 2000); j <= Math.floor((y + far) / 2000); j++) for (const [, name, ...q] of this.roads[i + '_' + j] || []) {
      if (NOT.test(name)) continue; let ax = q[0] / 10, ay = q[1] / 10;
      for (let k = 2; k < q.length; k += 2) {
        const dx = q[k] / 10, dy = q[k + 1] / 10, l = dx * dx + dy * dy || 1, t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / l)), px = ax + t * dx, py = ay + t * dy, d = Math.hypot(px - x, py - y); ax += dx; ay += dy;
        if (d < far) near.push([d, px, py, Math.atan2(-dx, dy)]);
      }
    }
    const at = near.sort((a, b) => a[0] - b[0]).slice(0, 60).find(v => !this.city.over(v[1], v[2])); return at ? { x: at[1], y: at[2], az: at[3] } : null;
  }

  /** Where the button takes you: the nearest street, or a great bridge if that is nearer, seen lengthways, facing about the way the view faces now. */
  goal(x, y, az) {
    const road = this.nearest(x, y), up = this.want = this.city.bridges.ledge(x, y, Math.min(150, road ? Math.hypot(road.x - x, road.y - y) : 150)), p = up ? { ...up } : road; this.top = up ? up.h + EYE - 1.2 : 0; if (!p) return null; if (Math.cos(p.az - az) < 0) p.az += Math.PI; return { x: p.x - Math.sin(p.az) * STAND, y: p.y + Math.cos(p.az) * STAND, az: p.az, h: (up ? up.h : 0) + EYE - 1.2, D: STAND, polar: 1.5 };
  }

  /** How far the visitor is on the way from the ground to the deck of a great bridge, 0 to 1, for hills.js. */
  get aloft() { return this.eye && this.camera.position.distanceTo(this.controls.target) < LOW ? +!!this.deck : this.top ? THREE.MathUtils.clamp(this.controls.target.y / this.top, 0, 1) : 0; }
  /** Before each picture. `free` is false while the view follows something. Moves camera and target together; says whether anything moved. */
  step(dt, free) {
    const c = this.controls, cam = this.camera, t = c.target, D = cam.position.distanceTo(t), low = free && D < LOW; if (low !== this.on) { this.on = low; this.eye = null; this.turn = this.walk = 0; this.was = this.deck = null; if (!low) this.want = null; c.enablePan = !low; }
    if (!this.eye) this.ground = !free ? 0 : this.want && Math.hypot(this.want.x - t.x, this.want.y + t.z) < 60 ? this.want.h : D < 140 ? this.city.bridges.ledge(t.x, -t.z)?.h || 0 : 0;
    if (this.eye ? this.deck : this.ground) this.top = this.ground + EYE - 1.2; else if (!this.want && t.y < 1) this.top = 0;
    if (!low) return false; c.enablePan = false; const k = 1 - Math.exp(-GLIDE * dt), turn = this.turn * k, walk = this.walk * k, s = new THREE.Spherical().setFromVector3(cam.position.clone().sub(t)); this.turn -= turn; this.walk -= walk; if (Math.abs(this.turn) + Math.abs(this.walk) < .3) this.turn = this.walk = 0;
    if (this.eye && Math.hypot(t.x - this.at[0], t.z - this.at[1]) > 60) this.eye = this.was = null;   // set down somewhere else, not walked there
    if (this.was && Math.hypot(t.x - this.was[0], t.z + this.was[1]) > 60) this.was = null;   // the same for a view from a little higher: slide() would throw it a kilometre away
    if (D < STAND + 3) return this.stand(dt, s, turn, walk); this.eye = null;
    s.theta -= turn * TURN; const go = walk * WALK * D; let x = t.x - Math.sin(s.theta) * go, y = -t.z + Math.cos(s.theta) * go;
    if (this.city.over(x, y)) { if (this.was) [x, y] = this.slide(this.was, x, y); else [x, y] = this.out(x, y, dt); } else { this.was = [x, y]; this.busy = false; }
    if (this.was) this.was = [x, y]; const moved = Math.abs(x - t.x) + Math.abs(y + t.z) > 1e-4; t.x = x; t.z = -y;
    t.y = Math.max(t.y, this.ground + LEAST - Math.cos(s.phi) * D);   // looking up: the camera stays at the height of the eyes and what it looks at rises
    cam.position.setFromSpherical(s).add(t); cam.lookAt(t); return moved || turn !== 0 || !!this.busy;
  }
  /** Standing in the street: the head turns on the spot, a drag pulls the ground along, and coming closer means walking on. */
  stand(dt, s, turn, walk) {
    const cam = this.camera, t = this.controls.target, first = !this.eye; if (first) { const p = cam.position.clone().sub(t).multiplyScalar(this.part).add(t); this.eye = [p.x, -p.z]; this.at = [t.x, t.z]; this.free = false; const w = this.want, [x, y] = this.eye; this.deck = w && Math.hypot(w.x - x, w.y - y) < 60 ? w : this.city.bridges.ledge(x, y); }
    s.theta += turn * TURN; const go = walk * WALK * STAND + Math.max(0, STAND - s.radius) * 1.2, [ex, ey] = this.eye; s.radius = Math.max(STAND, s.radius);
    let x = ex + t.x - this.at[0] - Math.sin(s.theta) * go, y = ey - t.z + this.at[1] + Math.cos(s.theta) * go; const far = Math.hypot(x - ex, y - ey), on = far > 1e-4 ? .7 / far : 0;
    if (this.deck) { [x, y, this.ground] = this.city.bridges.keep(this.deck, x, y); this.busy = false; } else if (!this.city.over(x + (x - ex) * on, y + (y - ey) * on)) { this.free = true; this.busy = false; } else if (this.free) [x, y] = this.slide(this.eye, x, y, .7); else [x, y] = this.out(x, y, dt);
    this.eye = [x, y]; cam.position.set(x, this.ground + EYE, -y); t.copy(cam.position).sub(new THREE.Vector3().setFromSpherical(s)); this.at = [t.x, t.z]; cam.lookAt(t); return first || turn !== 0 || !!this.busy || Math.hypot(x - ex, y - ey) > 1e-4;
  }
  /** From inside a building towards the nearest street, a little with each picture. */
  out(x, y, dt) {
    const p = this.nearest(x, y); this.busy = !!p; if (!p) return [x, y]; const e = Math.hypot(p.x - x, p.y - y) < .5 ? 1 : Math.min(1, dt * 3); return [x + (p.x - x) * e, y + (p.y - y) * e];
  }
  /** A step that would end in a building goes along its wall instead. */
  slide([x, y], u, v, room = 0) {
    const dx = u - x, dy = v - y, on = room / (Math.hypot(dx, dy) || 1); for (const a of [.35, -.35, .7, -.7, 1.05, -1.05, 1.4, -1.4]) { const c = Math.cos(a), px = x + (dx * c - dy * Math.sin(a)) * c, py = y + (dx * Math.sin(a) + dy * c) * c; if (!this.city.over(px + (px - x) * on, py + (py - y) * on)) return [px, py]; }
    return [x, y];
  }

  /** Bring the camera in front of any wall between it and what it looks at, for one picture; back() undoes it. */
  come(dt, free) {
    const cam = this.camera, t = this.controls.target, d = cam.position.clone().sub(t), D = d.length(), near = free ? 1 - THREE.MathUtils.smoothstep(D, LOW, LOW * 1.6) : 0; this.real.copy(cam.position); if (!near || this.eye || this.ground || this.city.over(t.x, -t.z)) { this.part = 1; return false; }
    let open = D; for (let m = 2; m < D; m += 1) if (this.city.over(t.x + d.x * m / D, -(t.z + d.z * m / D)) > t.y + d.y * m / D) { open = Math.max(1.5, m - 2.5); break; }
    const want = 1 - near * (1 - open / D); this.part = want < this.part ? want : Math.min(want, this.part + dt * .8); cam.position.copy(t).addScaledVector(d, this.part); return this.part < 1;
  }
  back() { this.camera.position.copy(this.real); }
}
