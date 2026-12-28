// The cars and trucks on bridges and raised highways. Invented: how many there are does not follow any count.
//
// Each stretch of road is a row of a small table of places in a picture; every car has a row, a start and a speed, and the shader finds where it is, so a frame costs no JavaScript.
import * as THREE from 'three';
import { shared } from './railway.js';

const STEPS = 64, ROWS = 512, { max, min, hypot, floor } = Math, chance = n => { const v = Math.sin(n * 12.9898) * 43758.5453; return v - floor(v); };
const PAINT = ['#d9dadb', '#e8e8e6', '#1a1b1d', '#24262a', '#5c6166', '#8d9296', '#23344f', '#6d1f22', '#2d3b36', '#e0a80c', '#c9c4b8'];

/** A plain car, van and truck of a few faces, one metre long, wide and high each, stretched to size by the shader. */
function body() {
  const P = [], N = [], K = [], I = []; const quad = (a, b, c, d, k) => { const u = b.map((v, i) => v - a[i]), w = c.map((v, i) => v - a[i]), n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]], l = hypot(...n) || 1, q = P.length / 3; for (const p of [a, b, c, d]) { P.push(...p); N.push(...n.map(v => v / l)); K.push(k); } I.push(q, q + 1, q + 2, q, q + 2, q + 3); };
  const ring = (z, l0, l1, w) => [[l1, z, w], [l1, z, -w], [l0, z, -w], [l0, z, w]], skin = (a, b, k, front = k, back = k) => { for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; quad(a[i], a[j], b[j], b[i], i === 0 ? front : i === 2 ? back : k); } };
  const r0 = ring(.14, -.5, .5, .47), r1 = ring(.40, -.5, .5, .5), r2 = ring(.58, -.49, .47, .48), r3 = ring(.60, -.40, .23, .46), r4 = ring(1, -.27, .06, .36); skin(ring(.02, -.42, .42, .44), r0, 3); skin(r0, r1, 0, 4, 5); skin(r1, r2, 0, 2, 5); quad(r2[0], r2[1], r2[2], r2[3], 0); skin(r3, r4, 1); quad(r4[0], r4[1], r4[2], r4[3], 0);
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('part', new THREE.Float32BufferAttribute(K, 1)); g.setIndex(I); return g;
}

export class Flow {
  constructor(small, uReal) {
    this.most = small ? 700 : 2400; this.object = new THREE.Group(); this.key = ''; this.data = new Float32Array(STEPS * ROWS * 4); this.map = new THREE.DataTexture(this.data, STEPS, ROWS, THREE.RGBAFormat, THREE.FloatType); this.map.needsUpdate = true; this.time = { value: 0 }; const g = this.shape = body(); this.a = new THREE.InstancedBufferAttribute(new Float32Array(this.most * 4), 4); this.c = new THREE.InstancedBufferAttribute(new Float32Array(this.most * 4), 4); g.setAttribute('ride', this.a); g.setAttribute('look', this.c); g.instanceCount = 0;
    const m = this.material = new THREE.MeshLambertMaterial(); m.onBeforeCompile = s => { Object.assign(s.uniforms, { uDay: shared.uDay, uHaze: shared.uHaze, uPath: { value: this.map }, uTime: this.time, uReal });
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute float part; attribute vec4 ride, look; uniform highp sampler2D uPath; uniform float uTime; varying float vPart; varying vec3 vPaint, vSize; vec3 ahead; mat3 turned;
        vec3 place(float s) { float k = clamp(s, 0., 1.) * ${STEPS - 1}., i = min(floor(k), ${STEPS - 2}.); int r = int(ride.x + .5); return mix(texelFetch(uPath, ivec2(int(i), r), 0).xyz, texelFetch(uPath, ivec2(int(i) + 1, r), 0).xyz, k - i); }`)
        .replace('#include <beginnormal_vertex>', `float kind = floor(look.w), long_ = kind < .5 ? 4.6 : kind < 1.5 ? 4.9 : kind < 2.5 ? 6.2 : 11.5, high = kind < .5 ? 1.45 : kind < 1.5 ? 1.8 : kind < 2.5 ? 2.5 : 3.7, wide = kind < .5 ? 1.84 : kind < 1.5 ? 1.98 : kind < 2.5 ? 2.1 : 2.55;
          float whole = texelFetch(uPath, ivec2(0, int(ride.x + .5)), 0).w, s = fract(ride.y + uTime * ride.w / whole); vec3 here = place(s), a0 = place(s - 6. / whole), a1 = place(s + 6. / whole); ahead = normalize(a1 - a0); vec3 rightward = normalize(vec3(-ahead.z, 0., ahead.x)); turned = mat3(ahead, cross(rightward, ahead), rightward);
          vec3 shape = position; if (kind > 1.5) { shape.x = part > .5 && part < 1.5 && shape.y > .8 ? (shape.x > 0. ? .36 : -.5) : part > .5 && part < 1.5 ? (shape.x > 0. ? .42 : -.5) : shape.y > .99 ? (shape.x > 0. ? .36 : -.5) : shape.x; shape.z = shape.y > .59 ? sign(shape.z) * .49 : shape.z; }
          vec3 objectNormal = turned * normal;`)
        .replace('#include <begin_vertex>', `vec3 off = shape * vec3(long_, high, wide); float gone = smoothstep(0., 8. / whole, s) * smoothstep(0., 8. / whole, 1. - s); vec3 transformed = here + turned * (off * step(.5, gone)) + rightward * ride.z; vPart = part; vPaint = look.rgb; vSize = vec3(shape.x, shape.y, kind);`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uDay, uReal; uniform vec3 uHaze; varying float vPart; varying vec3 vPaint, vSize;').replace('#include <color_fragment>', `int part = int(vPart + .5); vec3 base = pow(vPaint, vec3(2.2)), glow = vec3(0.); float night = 1. - uDay;
          if (part == 1) base = vSize.z > 1.5 && vSize.x < .30 ? base * .96 : mix(vec3(.022, .026, .03), uHaze, .16 * uDay); else if (part == 3) base = vec3(.012); else if (part == 4) { base = mix(base, vec3(.35), .3); glow = vec3(1.9, 1.75, 1.45) * night; } else if (part == 5) { base = mix(base, vec3(.30, .015, .012), .6); glow = vec3(1.1, .04, .03) * night; } else base *= mix(.75, 1.05, vSize.y);
          diffuseColor.rgb = base * mix(vec3(.17, .20, .28), vec3(1.), uDay);`).replace('#include <opaque_fragment>', 'outgoingLight += glow;\n#include <opaque_fragment>'); };
    const mesh = this.mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.renderOrder = -37; this.object.add(mesh); this.object.visible = false;
  }
  /** New places for the cars when other roads have come near. */
  fill(items, p) {
    const roads = []; for (const v of items) if (v.traffic && v.d < 2600) for (const r of v.traffic) { const m = floor(r.path.length / 6) * 3, d = hypot(v.x + r.path[m] - p.x, v.y + r.path[m + 1] + p.z); let long = 0; for (let i = 3; i < r.path.length; i += 3) long += hypot(r.path[i] - r.path[i - 3], r.path[i + 1] - r.path[i - 2]); if (long > 45 && d < 2600) roads.push([d, r, v, long]); }
    roads.sort((a, b) => a[0] - b[0]); let n = 0, row = 0; for (const [d, r, v, long] of roads) {
      if (row > ROWS - 3 || n > this.most - 60) break; const q = r.path, N = q.length / 3, cum = [0]; for (let i = 1; i < N; i++) cum.push(cum[i - 1] + hypot(q[i * 3] - q[i * 3 - 3], q[i * 3 + 1] - q[i * 3 - 2]));
      for (const way of r.way ? [r.way] : [1, -1]) {
        for (let k = 0, i = 0; k < STEPS; k++) { const s = long * k / (STEPS - 1); while (i < N - 2 && cum[i + 1] < s) i++; const t = max(0, min(1, (s - cum[i]) / (cum[i + 1] - cum[i] || 1))), at = (row * STEPS + (way > 0 ? k : STEPS - 1 - k)) * 4, o = c => q[i * 3 + c] + (q[i * 3 + 3 + c] - q[i * 3 + c]) * t; this.data[at] = v.x + o(0); this.data[at + 1] = o(2) + .04; this.data[at + 2] = -(v.y + o(1)); this.data[at + 3] = long; }
        const lanes = r.way ? r.lanes : max(1, floor(r.lanes / 2)), w = min(3.65, (r.wide - 1) / r.lanes); for (let l = 0; l < lanes; l++) { const off = r.way ? (l - (lanes - 1) / 2) * w : (l + .5) * w, gap = 34 + 22 * chance(row * 3.7 + l), many = floor(long / gap); for (let k = 0; k < many && n < this.most; k++) { const one = chance(n * 1.37 + l), kind = one < .42 ? 0 : one < .80 ? 1 : one < .92 ? 2 : 3, tint = new THREE.Color(kind > 1 ? '#dcdcd8' : PAINT[floor(chance(n * 3.1) * PAINT.length)]).convertLinearToSRGB(); this.a.setXYZW(n, row, (k + .3 + .5 * chance(n * 7.7)) / many, off, 15.5 - 1.5 * l); this.c.setXYZW(n, tint.r, tint.g, tint.b, kind + .1); n++; } }
        row++;
      }
    }
    this.shape.instanceCount = n; this.map.needsUpdate = this.a.needsUpdate = this.c.needsUpdate = true;
  }
  update(items, p, on, time) { this.object.visible = on && this.shape.instanceCount > 0; this.time.value = time % 3600; if (!on) return; const key = items.reduce((a, v) => a + (v.traffic && v.d < 2600 ? 1 : 0), 0); if (key !== this.key || !this.at || p.distanceToSquared(this.at) > 90000) { this.key = key; (this.at ||= new THREE.Vector3()).copy(p); this.fill(items, p); this.object.visible = this.shape.instanceCount > 0; } }
}
