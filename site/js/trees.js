// Trees near the point you are looking at. Data: site/data/t/, made by tools/photo/trees.py.
import * as THREE from 'three';
import { shared } from './railway.js';
const CELL = 2000;

export class Trees {
  constructor(base, small) {
    this.base = base; this.small = small; this.object = new THREE.Group(); this.cells = new Map(); this.packs = new Map(); this.amount = 0;
    this.shapes = [0, 1].map(fine => { const g = new THREE.IcosahedronGeometry(1, fine), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const k = 1 + .16 * Math.sin(p.getX(i) * 7.1 + p.getY(i) * 11.3 + p.getZ(i) * 5.7); g.attributes.normal.setXYZ(i, p.getX(i), p.getY(i), p.getZ(i)); p.setXYZ(i, p.getX(i) * k, p.getY(i) * k, p.getZ(i) * k); } g.deleteAttribute('uv'); return g; });
    this.size = { value: 1 }; const place = '#include <begin_vertex>\nfloat big = abs(tree.z) * .88 * uSize, tall = tree.z < 0. ? 1.7 : 1.12; transformed = vec3(tree.x + position.x * big * (tree.z < 0. ? .7 * (1. - .45 * position.y) : 1.), big * 1.5 + 1.2 + position.y * big * tall, tree.y + position.z * big * (tree.z < 0. ? .7 * (1. - .45 * position.y) : 1.)); transformed.y = max(transformed.y, .4);';
    const own = s => { s.uniforms.uSize = this.size; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 tree; uniform float uSize; varying vec3 vLeaf, vBy; varying float vSize;').replace('#include <begin_vertex>', place + '\nvLeaf = vec3(tree.w, position.y, tree.z); vBy = position * big; vSize = big;'); };
    this.material = new THREE.MeshLambertMaterial({ color: '#fff', side: THREE.DoubleSide, alphaToCoverage: true });
    this.material.onBeforeCompile = s => { own(s); s.uniforms.uDay = shared.uDay; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vLeaf, vBy; varying float vSize; uniform float uDay;\nfloat speck(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); vec4 a = fract(sin(dot(i, vec3(127.1, 311.7, 74.7)) + vec4(0., 127.1, 311.7, 438.8)) * 43758.5453), b = fract(sin(dot(i, vec3(127.1, 311.7, 74.7)) + 74.7 + vec4(0., 127.1, 311.7, 438.8)) * 43758.5453); vec4 m = mix(a, b, f.z); return mix(mix(m.x, m.y, f.x), mix(m.z, m.w, f.x), f.y); }')
      .replace('#include <color_fragment>', 'vec3 leaf = vLeaf.z < 0. ? vec3(.055, .11, .062) : mix(vec3(.062, .108, .036), vec3(.125, .165, .055), vLeaf.x); float near = 1. - smoothstep(.12, .5, length(fwidth(vBy))), leafy = near > 0. ? speck(vBy / .62 + vLeaf.x * 40.) * .6 + speck(vBy / .27 + vLeaf.x * 90.) * .4 : .5; float rim = abs(dot(normalize(vNormal), normalize(vViewPosition))); if (near > 0. && rim < near * .55 * leafy) discard; leaf *= mix(1., .45 + 1.1 * leafy, near); diffuseColor.rgb = leaf * (.72 + .38 * smoothstep(-.8, .9, vLeaf.y)) * mix(vec3(.2, .24, .34), vec3(1.), uDay);'); };
    this.cast = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); this.cast.onBeforeCompile = own;
  }
  /** Show the trees around (x, y), all of them close by and a thinner sample of larger ones further out. */
  update(x, y, D, on) {
    this.object.visible = on && D < 4200; if (!this.object.visible || !this.files) return; const reach = Math.min(Math.max(D * 1.4, 700), this.small ? 1500 : 2600), now = performance.now(), n = Math.ceil(reach / CELL), cx = Math.floor(x / CELL), cy = Math.floor(y / CELL);
    const share = Math.min(1, (this.small ? 700 : 1300) / Math.max(D, 1)); this.size.value = 1 / Math.sqrt(Math.max(share, .3));
    for (let i = cx - n; i <= cx + n; i++) for (let j = cy - n; j <= cy + n; j++) {
      const d = Math.hypot(Math.max(i * CELL - x, 0, x - (i + 1) * CELL), Math.max(j * CELL - y, 0, y - (j + 1) * CELL)), k = i + '_' + j, file = `${Math.floor(i / 6)}_${Math.floor(j / 6)}`; if (d > reach || !this.files.has(file)) continue;
      let c = this.cells.get(k); if (!c) this.cells.set(k, c = this.load(k, i, j, file)); c.used = now; if (c.mesh) { c.mesh.visible = true; c.mesh.geometry.instanceCount = Math.ceil(c.n * share); c.mesh.geometry.setAttribute('position', this.shapes[D < (this.small ? 260 : 900) ? 1 : 0].attributes.position); c.mesh.geometry.setAttribute('normal', this.shapes[D < (this.small ? 260 : 900) ? 1 : 0].attributes.normal); c.mesh.castShadow = D < (this.small ? 500 : 1600); }
    }
    for (const [k, c] of this.cells) if (c.used < now) { if (c.mesh) c.mesh.visible = false; if (this.cells.size > (this.small ? 9 : 25)) { this.cells.delete(k); c.dead = true; if (c.mesh) { this.object.remove(c.mesh); c.mesh.geometry.dispose(); } } }
  }
  load(k, i, j, file) {
    const c = { used: 0, n: 0 }; let p = this.packs.get(file); if (!p) { p = fetch(`${this.base}t/${file}.json`).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }); p.catch(() => this.packs.delete(file)); this.packs.set(file, p); if (this.packs.size > 4) this.packs.delete(this.packs.keys().next().value); }
    p.then(all => {
      if (c.dead || !all[k]) return; const b = Uint8Array.from(atob(all[k]), v => v.charCodeAt(0)), n = c.n = b.length / 4, t = new Float32Array(n * 4);
      for (let q = 0; q < n; q++) { const o = q * 4, r = (b[o + 3] & 63) / 63 * 5.6 + 1.2; t[o] = (b[o] | (b[o + 1] & 15) << 8) / 4096 * CELL; t[o + 1] = -((b[o + 1] >> 4) | b[o + 2] << 4) / 4096 * CELL; t[o + 2] = b[o + 3] & 64 ? -r : r; t[o + 3] = (q * .618034) % 1; }
      const g = new THREE.InstancedBufferGeometry(); for (const a of ['position', 'normal']) g.setAttribute(a, this.shapes[0].attributes[a]); g.setAttribute('tree', new THREE.InstancedBufferAttribute(t, 4)); g.instanceCount = 0; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(CELL / 2, 0, -CELL / 2), CELL * .75);
      const m = c.mesh = new THREE.Mesh(g, this.material); m.customDepthMaterial = this.cast; m.receiveShadow = !this.small; m.position.set(i * CELL, 0, -j * CELL); this.object.add(m); this.changed = true;
    }).catch(() => this.cells.delete(k));
    return c;
  }
}
