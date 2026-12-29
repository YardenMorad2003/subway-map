// Corners of flat pieces for signs and shop names. They are written straight into lists of fixed kind that double when full, and the outgrown list is given back at once:
// collecting them in plain lists first made about 500 bytes of waste for every corner on the page, 80 MB on the way over Midtown, which a phone clears up late (see README, memory on phones).
import * as THREE from 'three';
import { free, lean } from './bytes.js';

export class Flat {
  constructor(room = 256) { this.n = 0; this.room = room; this.P = new Float32Array(room * 3); this.N = new Float32Array(room * 3); this.U = new Float32Array(room * 2); this.C = new Float32Array(room * 3); this.G = new Float32Array(room); this.S = new Float32Array(room * 3); }
  /** As many corners of triangles as there are, for whoever counts them. */
  get I() { return { length: this.n / 4 * 6 }; }
  grow() { this.room *= 2; for (const [k, w] of [['P', 3], ['N', 3], ['U', 2], ['C', 3], ['G', 1], ['S', 3]]) { const old = this[k], now = new Float32Array(this.room * w); now.set(old); this[k] = now; free(old); } }
  /** Four corners against the clock, their place in the picture, the way they face, a colour, how much of it shines at night, and the place whose distance decides if it is drawn: [x, z, 1 to fold up near the camera, 0 never, -1 far away]. */
  quad(p, [u, v, w, h], n, colour, shade, glow, spot) {
    if (this.n + 4 > this.room) this.grow(); const { P, N, U, C, G, S } = this, k = this.n, r = colour.r * shade, g = colour.g * shade, b = colour.b * shade, s2 = spot.length > 2 ? spot[2] : 0;
    for (let i = 0; i < 4; i++) { const c = p[i], o = (k + i) * 3; P[o] = c[0]; P[o + 1] = c[1]; P[o + 2] = c[2]; N[o] = n[0]; N[o + 1] = n[1]; N[o + 2] = n[2]; C[o] = r; C[o + 1] = g; C[o + 2] = b; S[o] = spot[0]; S[o + 1] = spot[1]; S[o + 2] = s2; G[k + i] = glow; }
    const t = k * 2; U[t] = u; U[t + 1] = v + h; U[t + 2] = u + w; U[t + 3] = v + h; U[t + 4] = u + w; U[t + 5] = v; U[t + 6] = u; U[t + 7] = v; this.n = k + 4;
  }
  mesh(material) {
    const g = new THREE.BufferGeometry(), n = this.n, index = new (n > 65535 ? Uint32Array : Uint16Array)(n / 4 * 6); for (let q = 0, k = 0; k < n; k += 4) { index[q++] = k; index[q++] = k + 1; index[q++] = k + 2; index[q++] = k; index[q++] = k + 2; index[q++] = k + 3; }
    for (const [name, k, w] of [['position', 'P', 3], ['normal', 'N', 3], ['uv', 'U', 2], ['color', 'C', 3], ['glow', 'G', 1], ['spot', 'S', 3]]) { g.setAttribute(name, new THREE.BufferAttribute(this[k].slice(0, n * w), w)); free(this[k]); this[k] = null; }
    g.setIndex(new THREE.BufferAttribute(index, 1)); return new THREE.Mesh(lean(g), material);
  }
}
