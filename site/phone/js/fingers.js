// Two fingers on the map, as in other phone maps: spread to zoom, twist to turn, slide both up or down to tilt.
import * as THREE from 'three';
const TILT = .0065, TWIST = .1, SLOP = 7;   // radians a pixel; radians before a twist counts; pixels before a gesture is recognised
const wrap = a => Math.atan2(Math.sin(a), Math.cos(a));

export class TwoFingers {
  constructor(camera, controls) { this.camera = camera; this.controls = controls; this.at = new Map(); this.kind = null; this.ray = new THREE.Raycaster(); this.plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0); controls.touches.TWO = null; }
  get active() { return this.kind !== null; }

  down(e) {
    this.at.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (this.at.size !== 2) return;
    this.pair = [...this.at.values()]; this.from = this.pair.map(p => ({ ...p })); this.kind = 'wait'; this.since = performance.now(); this.turning = false; this.last = this.read();
    // Stop any glide left over from one finger, and leave one-finger moves off until this gesture ends.
    const c = this.controls; c.enablePan = false; c._panOffset.set(0, 0, 0); c._sphericalDelta.set(0, 0, 0);
  }
  move(e) { const p = this.at.get(e.pointerId); if (p) { p.x = e.clientX; p.y = e.clientY; } }
  up(e) {
    if (!this.at.delete(e.pointerId)) return; const c = this.controls; if (this.at.size >= 2) return; this.kind = null;
    clearTimeout(this.later); if (!this.at.size) { c.enablePan = true; return; }
    // Fingers rarely lift together, so a finger that stays only starts moving the map after a moment.
    this.later = setTimeout(() => { const [id, p] = [...this.at][0] || []; if (this.at.size !== 1) return; c.enablePan = true; c._onTouchStart({ pointerId: id, pageX: p.x, pageY: p.y }); }, 160);
  }
  read() { const [a, b] = this.pair; return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, gap: Math.max(20, Math.hypot(b.x - a.x, b.y - a.y)), angle: Math.atan2(b.y - a.y, b.x - a.x) }; }

  /** Tilting is both fingers sliding the same way, mostly up or down. Anything else is zoom, turn and move together. */
  recognise() {
    const [a, b] = this.pair.map((p, i) => ({ x: p.x - this.from[i].x, y: p.y - this.from[i].y })), far = Math.max(Math.hypot(a.x, a.y), Math.hypot(b.x, b.y)); if (far < SLOP) return;
    const steep = v => Math.abs(v.y) > Math.abs(v.x) * 1.2, least = Math.min(Math.abs(a.y), Math.abs(b.y)), most = Math.max(Math.abs(a.y), Math.abs(b.y));
    if (a.y * b.y > 0 && steep(a) && steep(b) && least > most * .4) this.kind = 'tilt';
    else if (Math.min(Math.hypot(a.x, a.y), Math.hypot(b.x, b.y)) < 2 && far < 16 && performance.now() - this.since < 250) return;   // one finger often starts first
    else this.kind = 'free';
    this.last = this.read();
  }
  ground(x, y) {
    this.plane.constant = -this.controls.target.y; this.camera.updateMatrixWorld(); this.ray.setFromCamera(new THREE.Vector2(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2), this.camera);
    const p = this.ray.ray.intersectPlane(this.plane, new THREE.Vector3()); return p && p.distanceTo(this.camera.position) < this.camera.position.distanceTo(this.controls.target) * 5 ? p : null;
  }

  /** Apply what the fingers did since the last frame. `hold` keeps the centre fixed, for following a train. Returns true when it turned the map. */
  step(hold) {
    if (this.kind === 'wait') this.recognise(); if (this.kind !== 'tilt' && this.kind !== 'free') return false;
    const c = this.controls, cam = this.camera, now = this.read(), was = this.last, s = new THREE.Spherical().setFromVector3(cam.position.clone().sub(c.target)); let turned = false; this.last = now;
    if (this.kind === 'tilt') s.phi -= (now.y - was.y) * TILT;
    const grip = this.kind === 'free' && !hold ? this.ground(was.x, was.y) : null;
    if (this.kind === 'free') {
      s.radius = THREE.MathUtils.clamp(s.radius * was.gap / now.gap, c.minDistance, c.maxDistance);
      if (!this.turning && Math.abs(wrap(now.angle - Math.atan2(this.from[1].y - this.from[0].y, this.from[1].x - this.from[0].x))) > TWIST) this.turning = true;
      else if (this.turning) { s.theta += wrap(now.angle - was.angle); turned = true; }
    }
    s.phi = THREE.MathUtils.clamp(s.phi, .01, c.maxPolarAngle); cam.position.setFromSpherical(s).add(c.target); cam.lookAt(c.target);
    // Keep the spot between the fingers under the fingers.
    const slid = grip && this.ground(now.x, now.y); if (slid) { grip.sub(slid); grip.y = 0; c.target.add(grip); cam.position.add(grip); }
    return turned;
  }
}
