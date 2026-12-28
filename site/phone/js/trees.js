// Trees near the point you are looking at. Data: site/data/t/, made by tools/photo/trees.py.
import * as THREE from 'three';
import { shared } from './railway.js';
import { CELL as HILLS, high } from './island.js';
const CELL = 2000;

export class Trees {
  constructor(base, small) {
    this.base = base; this.small = small; this.object = new THREE.Group(); this.cells = new Map(); this.packs = new Map(); this.most = 1;
    // Each tree is one flat card that always faces you, shaded as the round crown it stands for: millions of real spheres are too much for an ordinary computer.
    this.card = new THREE.BufferGeometry(); this.card.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); this.card.setAttribute('normal', new THREE.Float32BufferAttribute([0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0], 3)); this.card.setIndex([0, 1, 2, 0, 2, 3]);
    this.size = { value: 1 }; const own = (s, eye, back) => {
      s.uniforms.uSize = this.size; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 tree; uniform float uSize; varying vec2 vAt; varying vec3 vFlat; flat varying vec3 vEye, vWide, vLeaf;').replace('#include <begin_vertex>', `
        float big = abs(tree.z) * .88 * uSize, lift = floor(tree.w) * .1; bool fir = tree.z < 0.; vWide = big * (fir ? vec3(.7, 1.7, .7) : vec3(1., 1.12, 1.)); vec3 mid = vec3(tree.x, big * 1.5 + 1.2 + lift, tree.y), toward = ${eye};
        vEye = normalize(toward / vWide); vec3 right = abs(vEye.y) > .999 ? vec3(1., 0., 0.) : normalize(cross(vec3(0., 1., 0.), vEye)), up = cross(vEye, right);
        vAt = position.xy * 1.15; vFlat = right * vAt.x + up * vAt.y; vec3 out3 = vFlat; if (fir) out3.xz *= 1. - .45 * vFlat.y; vLeaf = vec3(fract(tree.w), big, tree.z);
        vec3 transformed = mid + out3 * vWide - normalize(toward) * big * ${back};`); };
    this.material = new THREE.MeshLambertMaterial({ color: '#fff', side: THREE.DoubleSide, alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });   // the canvas itself stays solid, as with the walls
    this.material.onBeforeCompile = s => { own(s, 'cameraPosition - (modelMatrix * vec4(mid, 1.)).xyz', '0.'); s.uniforms.uDay = shared.uDay; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vAt; varying vec3 vFlat; flat varying vec3 vEye, vWide, vLeaf; uniform float uDay;\nfloat speck(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); vec4 a = fract(sin(dot(i, vec3(127.1, 311.7, 74.7)) + vec4(0., 127.1, 311.7, 438.8)) * 43758.5453), b = fract(sin(dot(i, vec3(127.1, 311.7, 74.7)) + 74.7 + vec4(0., 127.1, 311.7, 438.8)) * 43758.5453); vec4 m = mix(a, b, f.z); return mix(mix(m.x, m.y, f.x), mix(m.z, m.w, f.x), f.y); }')
      .replace('#include <color_fragment>', `float own = vLeaf.x * 40.; vec3 lump = sin(vFlat.yzx * vec3(5.1, 6.3, 5.7) + own) * sin(vFlat.zxy * vec3(7.9, 7.1, 8.3) + own * 1.7); float far = length(vAt) * (1.1 + .17 * (lump.x + lump.y + lump.z)), edge = fwidth(far); if (far > 1. + edge * .5) discard; float rim = sqrt(max(1. - far * far, 0.)); vec3 crown = vFlat + vEye * rim, by = crown * vWide;
        vec3 leaf = vLeaf.z < 0. ? vec3(.055, .11, .062) : mix(vec3(.062, .108, .036), vec3(.125, .165, .055), vLeaf.x); float bumpy = 1. - smoothstep(.1, .35, edge), near = 1. - smoothstep(.12, .5, edge * vLeaf.y), leafy = near > 0. ? speck(by / .62 + vLeaf.x * 40.) * .6 + speck(by / .27 + vLeaf.x * 90.) * .4 : .5;
        if (near > 0. && rim < near * .55 * leafy) discard; leaf *= mix(1., .45 + 1.1 * leafy, near);
        diffuseColor.rgb = leaf * (.72 + .38 * smoothstep(-.8, .9, crown.y)) * mix(vec3(.2, .24, .34), vec3(1.), uDay); diffuseColor.a = clamp((1. - far) / edge + .5, 0., 1.);`)
      .replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(mat3(viewMatrix) * ((crown + .55 * sin(crown.yzx * vec3(5.3, 6.1, 5.9) + own) * bumpy) / vWide)), nonPerturbedNormal = normal;'); };
    // In the shadow map the card faces the sun, and stands behind the crown so that a tree never shades itself.
    this.cast = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); this.cast.onBeforeCompile = s => { own(s, 'vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2])', '1.1'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vAt;').replace('#include <alphatest_fragment>', 'if (dot(vAt, vAt) > 1.) discard;'); };
  }
  /** Show the trees around (x, y), all of them close by and a thinner sample of larger ones further out. */
  update(x, y, D, on) {
    this.object.visible = on && D < 4200; if (!this.object.visible || !this.files) return; const reach = Math.min(Math.max(D * 1.4, 700), this.small ? 1500 : 2600), now = performance.now(), n = Math.ceil(reach / CELL), cx = Math.floor(x / CELL), cy = Math.floor(y / CELL);
    const share = Math.min(this.most, (this.small ? 700 : 1300) / Math.max(D, 1)); this.size.value = 1 / Math.sqrt(Math.max(share, .3));
    for (let i = cx - n; i <= cx + n; i++) for (let j = cy - n; j <= cy + n; j++) {
      const d = Math.hypot(Math.max(i * CELL - x, 0, x - (i + 1) * CELL), Math.max(j * CELL - y, 0, y - (j + 1) * CELL)), k = i + '_' + j, file = `${Math.floor(i / 6)}_${Math.floor(j / 6)}`; if (d > reach || !this.files.has(file)) continue;
      let c = this.cells.get(k); if (!c) this.cells.set(k, c = this.load(k, i, j, file)); c.used = now; if (c.mesh) { c.mesh.visible = true; c.mesh.geometry.instanceCount = Math.ceil(c.n * share); c.mesh.castShadow = D < (this.small ? 500 : 1600); }
    }
    for (const [k, c] of this.cells) if (c.used < now) { if (c.mesh) c.mesh.visible = false; if (this.cells.size > (this.small ? 9 : 25)) { this.cells.delete(k); c.dead = true; if (c.mesh) { this.object.remove(c.mesh); c.mesh.geometry.dispose(); } } }
  }
  load(k, i, j, file) {
    const c = { used: 0, n: 0 }; let p = this.packs.get(file); if (!p) { p = fetch(`${this.base}t/${file}.json`).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }); p.catch(() => this.packs.delete(file)); this.packs.set(file, p); if (this.packs.size > 4) this.packs.delete(this.packs.keys().next().value); }
    p.then(async all => {
      const up = k === HILLS && await high(this.base);
      if (c.dead || !all[k]) return; const b = Uint8Array.from(atob(all[k]), v => v.charCodeAt(0)), n = c.n = b.length / 4, t = new Float32Array(n * 4);
      for (let q = 0; q < n; q++) { const o = q * 4, r = (b[o + 3] & 63) / 63 * 5.6 + 1.2; t[o] = (b[o] | (b[o + 1] & 15) << 8) / 4096 * CELL; t[o + 1] = -((b[o + 1] >> 4) | b[o + 2] << 4) / 4096 * CELL; t[o + 2] = b[o + 3] & 64 ? -r : r; t[o + 3] = (q * .618034) % 1; if (up) t[o + 3] += Math.round(up(i * CELL + t[o], t[o + 1] - j * CELL) * 10); }   // on Little Island's hills: tenths of a metre
      const g = new THREE.InstancedBufferGeometry(); for (const a of ['position', 'normal']) g.setAttribute(a, this.card.attributes[a]); g.setIndex(this.card.index); g.setAttribute('tree', new THREE.InstancedBufferAttribute(t, 4)); g.instanceCount = 0; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(CELL / 2, 0, -CELL / 2), CELL * .75);
      const m = c.mesh = new THREE.Mesh(g, this.material); m.customDepthMaterial = this.cast; m.receiveShadow = !this.small; m.position.set(i * CELL, 0, -j * CELL); this.object.add(m); this.changed = true;
    }).catch(() => this.cells.delete(k));
    return c;
  }
}
