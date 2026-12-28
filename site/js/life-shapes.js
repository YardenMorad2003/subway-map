// The bikes that people ride, as one shape whose corners know the part they belong to. life.js draws them and turns the wheels, person-shapes.js puts the riders on them; cars and buses are in car-shapes.js.
// Metres. x points ahead, y up, z to the right.
import * as THREE from 'three';
import { bike } from './bike-shapes.js';

const { max, min } = Math;
/** What a corner of a bike follows. */
export const PART = { TRUNK: 0, WHEEL: 7, CRANK: 8, FOOT: 9 };
/** What it is coloured with. */
export const CLOTH = { BAG: 5, DARK: 6, LIGHT: 9, TAIL: 10 };
/** What only some riders have: bits of a number each one carries. A corner can ask for one and vanishes on everyone else. */
export const HAS = { PACK: 2 };

/** Collects parts into one geometry: `limb` is the part, the colour, what one must have (0 nothing, else 1 + a HAS), and the side (0 left, 255 right). */
/** Collects round and flat parts into one geometry: `limb` is the part, the colour, what one must have (0 nothing, else 1 + a HAS), and the side (0 left, 255 right). */
class Body {
  constructor() { this.P = []; this.N = []; this.L = []; this.I = []; }
  add(P, N, I, part, colour, has, side) { const from = this.P.length / 3; for (let i = 0; i < P.length; i += 3) { this.P.push(P[i], P[i + 1], P[i + 2]); this.N.push(N[i], N[i + 1], N[i + 2]); this.L.push(part, typeof colour === 'function' ? colour(P[i + 1], P[i], P[i + 2]) : colour, has, Math.round(side * 255)); } for (const i of I) this.I.push(from + i); }
  done() { return { position: new THREE.Float32BufferAttribute(this.P, 3), normal: new THREE.BufferAttribute(new Int8Array(this.N.map(v => Math.round(max(-1, min(1, v)) * 127))), 3, true), limb: new THREE.BufferAttribute(new Uint8Array(this.L), 4), index: new THREE.BufferAttribute(new Uint16Array(this.I), 1) }; }
}
const only = k => k + 1;

/** Where things are on a bike: hubs, the middle of the pedals and the hip of the one who rides. */
export const RIDE = { back: [-.50, .335], front: [.54, .335], crank: [-.06, .29], hip: [-.24, .97], arm: .165, r: .335 };
export function cyclist(fine) {
  const b = new Body();
  bike(b, fine, RIDE, PART, CLOTH, only(HAS.PACK));
  return b.done();
}
