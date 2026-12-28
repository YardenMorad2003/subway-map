// The keyboard on a computer: W A S D or the arrows move the map, Shift with the arrows turns and tilts it, + and - zoom. Down in a street (`low`), the left and right arrows turn.
import * as THREE from 'three';
// Keys go by their place on the keyboard, so they also work when it is set to Hebrew or another alphabet.
const MOVE = { KeyW: [0, 1], KeyS: [0, -1], KeyA: [-1, 0], KeyD: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] };
const ZOOM = { Equal: -1, NumpadAdd: -1, Minus: 1, NumpadSubtract: 1 };
const PACE = .55, TURN = 1.1, TILT = .7, SCALE = 1.2, EASE = 11;   // a second: share of the distance, radians, radians, zoom steps; how fast each starts and stops
const AXES = ['x', 'y', 'turn', 'tilt', 'zoom'];

export class Keys {
  /** `calm` leaves out the gentle start and stop. */
  constructor(camera, controls, calm) {
    this.camera = camera; this.controls = controls; this.calm = calm; this.held = new Set(); this.shift = false; this.v = { x: 0, y: 0, turn: 0, tilt: 0, zoom: 0 };
    addEventListener('keydown', e => this.down(e)); addEventListener('keyup', e => { this.shift = e.shiftKey; this.held.delete(e.code); });
    // A key let go while another window is in front never reports it.
    addEventListener('blur', () => this.held.clear()); document.addEventListener('visibilitychange', () => this.held.clear());
  }
  get active() { return this.held.size > 0 || AXES.some(k => this.v[k]); }

  down(e) {
    this.shift = e.shiftKey; if (e.ctrlKey || e.metaKey || e.altKey) return this.held.clear();   // the browser's own shortcuts
    if (!(e.code in MOVE || e.code in ZOOM) || document.querySelector('dialog[open]')) return;
    if (e.target.closest?.('input, select, textarea') && (e.target.type !== 'range' || e.code.startsWith('Arrow'))) return;
    e.preventDefault(); this.held.add(e.code);
  }
  wanted() {
    const w = { x: 0, y: 0, turn: 0, tilt: 0, zoom: 0 };
    for (const code of this.held) {
      if (code in ZOOM) { w.zoom += ZOOM[code]; continue; }
      const [x, y] = MOVE[code]; if (this.shift && code.startsWith('Arrow') || this.low && x && code.startsWith('Arrow')) { w.turn += x; w.tilt += y; } else { w.x += x; w.y += y; }
    }
    const far = Math.hypot(w.x, w.y); if (far > 1) { w.x /= far; w.y /= far; } for (const k of ['turn', 'tilt', 'zoom']) w[k] = Math.sign(w[k]); return w;
  }

  /** Move the camera for `dt` seconds. Says whether the map moved and whether it turned, or null when no key is at work. */
  step(dt) {
    if (!this.active) return null; const w = this.wanted(), v = this.v, near = this.calm ? 1 : 1 - Math.exp(-EASE * dt);
    for (const k of AXES) { v[k] += (w[k] - v[k]) * near; if (!w[k] && Math.abs(v[k]) < .01) v[k] = 0; }
    const c = this.controls, cam = this.camera, s = new THREE.Spherical().setFromVector3(cam.position.clone().sub(c.target));
    s.theta -= v.turn * TURN * dt; s.phi = THREE.MathUtils.clamp(s.phi + v.tilt * TILT * dt, .01, c.maxPolarAngle);
    s.radius = THREE.MathUtils.clamp(s.radius * Math.exp(v.zoom * SCALE * dt), c.minDistance, c.maxDistance);
    const go = s.radius * PACE * dt, sin = Math.sin(s.theta), cos = Math.cos(s.theta);   // "forward" is away from the camera, along the ground
    c.target.x += (v.x * cos - v.y * sin) * go; c.target.z -= (v.x * sin + v.y * cos) * go;
    cam.position.setFromSpherical(s).add(c.target); cam.lookAt(c.target);
    return { moved: !!(w.x || w.y), turned: !!(w.turn || w.tilt) };
  }
}
