// Down in the streets: the way there, walking about by dragging, and walls that stop the visitor and the camera.
import * as THREE from 'three';
export const LOW = 45;   // metres from the camera to the middle of the view, below which the view belongs to someone standing in the street
const TURN = .0045, WALK = .0038, GLIDE = 14, EYE = 2.1, LEAST = 1.7;   // radians a pixel; metres a pixel for each metre of distance; how quickly a drag is followed; heights
const NOT = /tunnel|bridge|expressway|viaduct|thruway|turnpike/i;

export class StreetLevel {
  constructor(canvas, camera, controls, city) {
    Object.assign(this, { camera, controls, city, on: false, turn: 0, walk: 0, was: null, part: 1, real: new THREE.Vector3(), roads: null });   // roads is site/data/streets.json: for each square, [major, name, x, y, steps ...] in tenths of a metre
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

  /** Where the button takes you: the nearest street, seen lengthways, facing about the way the view faces now. */
  goal(x, y, az) {
    const p = this.nearest(x, y); if (!p) return null; if (Math.cos(p.az - az) < 0) p.az += Math.PI; return { ...p, h: EYE, D: 17, polar: 1.5 };
  }

  /** Before each picture. `free` is false while the view follows something. Moves camera and target together; says whether anything moved. */
  step(dt, free) {
    const c = this.controls, cam = this.camera, t = c.target, D = cam.position.distanceTo(t), low = free && D < LOW; if (low !== this.on) { this.on = low; this.turn = this.walk = 0; this.was = null; c.enablePan = !low; }
    if (!low) return false; c.enablePan = false; const k = 1 - Math.exp(-GLIDE * dt), turn = this.turn * k, walk = this.walk * k, s = new THREE.Spherical().setFromVector3(cam.position.clone().sub(t)); this.turn -= turn; this.walk -= walk; if (Math.abs(this.turn) + Math.abs(this.walk) < .3) this.turn = this.walk = 0;
    s.theta -= turn * TURN; const go = walk * WALK * Math.max(D, 12); let x = t.x - Math.sin(s.theta) * go, y = -t.z + Math.cos(s.theta) * go;
    if (this.city.over(x, y)) {
      if (this.was) [x, y] = this.slide(this.was, x, y); else { const out = this.nearest(x, y); if (out) { const e = Math.min(1, dt * 3), f = Math.hypot(out.x - x, out.y - y); x += (out.x - x) * (f < .5 ? 1 : e); y += (out.y - y) * (f < .5 ? 1 : e); this.busy = true; } }
    } else { this.was = [x, y]; this.busy = false; }
    if (this.was) this.was = [x, y]; const moved = Math.abs(x - t.x) + Math.abs(y + t.z) > 1e-4; t.x = x; t.z = -y;
    t.y = Math.max(t.y, LEAST - Math.cos(s.phi) * D);   // looking up: the camera stays at the height of the eyes and what it looks at rises
    cam.position.setFromSpherical(s).add(t); cam.lookAt(t); return moved || turn !== 0 || !!this.busy;
  }
  /** A step that would end in a building goes along its wall instead. */
  slide([x, y], u, v) {
    const dx = u - x, dy = v - y; for (const a of [.35, -.35, .7, -.7, 1.05, -1.05, 1.4, -1.4]) { const c = Math.cos(a), px = x + (dx * c - dy * Math.sin(a)) * c, py = y + (dx * Math.sin(a) + dy * c) * c; if (!this.city.over(px, py)) return [px, py]; }
    return [x, y];
  }

  /** Bring the camera in front of any wall between it and what it looks at, for one picture; back() undoes it. */
  come(dt, free) {
    const cam = this.camera, t = this.controls.target, d = cam.position.clone().sub(t), D = d.length(), near = free ? 1 - THREE.MathUtils.smoothstep(D, LOW, LOW * 1.6) : 0; this.real.copy(cam.position); if (!near) { this.part = 1; return false; }
    let open = D; for (let m = 2; m < D; m += 1) if (this.city.over(t.x + d.x * m / D, -(t.z + d.z * m / D)) > t.y + d.y * m / D) { open = Math.max(1.5, m - 2.5); break; }
    const want = 1 - near * (1 - open / D); this.part = want < this.part ? want : Math.min(want, this.part + dt * .8); cam.position.copy(t).addScaledVector(d, this.part); return this.part < 1;
  }
  back() { this.camera.position.copy(this.real); }
}
