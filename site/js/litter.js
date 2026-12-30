// Autumn on the ground: leaves under the trees that dropped them, thickest along the curb, and a few in the air. Nothing here costs anything in summer (shared.uFall is 0).
//
// A small map around the camera holds, seen from above, how many leaves lie where and in what colour; it is drawn here from the trees nearby. The ground's shaders lay the leaves out with it, from the tile of fallen leaves in data/leaves.webp.
// Which leaves have fallen where is made up; where the trees stand and of what kind they are is not (see README).
import * as THREE from 'three';
import { shared } from './railway.js';
import { FALL, KINDS, LITTER, NEEDLE, READ, wider } from './trees-near.js';

const SIDE = 256, BOX = 34, MANY = 220;   // pixels of the map; metres around the camera in which leaves fall, and how many
Object.assign(shared, { uLitter: { value: new THREE.DataTexture(new Uint8Array(4), 1, 1) }, uLitterBox: { value: new THREE.Vector4(0, 0, 1, 0) }, uLeaves: { value: null } });

/** Shader code. litter(p, world, w, more): colour of the leaves at a place, and how much of it they cover. p are metres in any grid, w is the width of a pixel in metres, more: how readily they gather there. */
export const FALLEN = `
  uniform float uFall; uniform sampler2D uLitter; uniform vec4 uLitterBox; uniform lowp sampler2DArray uLeaves; ${READ}
  vec4 litter(vec2 p, vec2 world, float w, float more) {
    vec2 q = (world - uLitterBox.xy) * uLitterBox.z; vec4 m = textureLod(uLitter, q, 0.); vec2 e = abs(q - .5); float many = m.a * more * uLitterBox.w * (1. - smoothstep(.42, .5, max(e.x, e.y))); if (many <= .004) return vec4(0.);
    many *= .35 + .65 * smoothstep(-.9, 1.3, sin(p.x * .83 + 1.7 * sin(p.y * .57)) + sin(p.y * 1.13 + 1.3 * sin(p.x * .71)));   // the wind sweeps them together
    vec4 t = texture(uLeaves, vec3(p / 1.9, ${LITTER}.)); vec3 l = readLeaf(t.rgb); float near = 1. - smoothstep(.012, .05, w), one = fract(l.y * 57.3), lies = smoothstep(.35, .65, t.a) * smoothstep(0., .05, many - l.y);
    vec3 c = m.rgb * m.rgb; c = mix(c, vec3(.42, .27, .05), .65 * step(one, .22)) * mix(1., l.x, near); vec3 dry = vec3(.17, .095, .045) * l.x; c = mix(c * (.75 + .5 * one), dry, near * step(.74, one)); return vec4(c, mix(min(many, 1.) * .55, lies, near)); }
  /** The ground was photographed in summer: this turns the crowns that show in the photo. */
  vec3 turnedPhoto(vec3 c, vec2 world) {
    if (uFall <= 0.) return c; float green = clamp((c.g - max(c.r, c.b)) / max(c.g, .02) * 7., 0., 1.), tone = dot(c, vec3(.3, .59, .11)); return mix(c, tone * mix(vec3(1.75, .95, .30), vec3(1.55, 1.15, .32), fract(world.x * .013 + sin(world.y * .021))), green * uFall * (1. - smoothstep(.10, .20, tone)) * .8); }
  /** Leaves laid over it. */
  vec3 strewn(vec3 c, vec2 world, float w) { if (uFall <= 0.) return c; vec4 l = litter(world, world, w, 1.); return mix(c, l.rgb, l.a); }`;

const colour = v => v.split(',').map(Number), PALETTE = FALL.map(colour), { max, min, floor, sqrt } = Math, part = v => v - floor(v);

export class Litter {
  constructor(trees) {
    this.trees = trees; this.none = shared.uLitter.value; this.key = '';
    const g = new THREE.InstancedBufferGeometry(), own = new Float32Array(MANY * 4); for (let i = 0; i < MANY * 4; i++) own[i] = part(Math.sin(i * 12.9898 + 4.1) * 43758.5453); g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, -1, .75, .35, -.1, -.75, .35, -.1, 0, 0, 1.1], 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(Array(4).fill([0, 1, 0]).flat(), 3)); g.setIndex([0, 1, 2, 1, 3, 2]); g.setAttribute('own', new THREE.InstancedBufferAttribute(own, 4));
    const m = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide }); m.onBeforeCompile = s => {
      Object.assign(s.uniforms, { uLitter: shared.uLitter, uLitterBox: shared.uLitterBox, uDay: shared.uDay, uWind: trees.near.wind }); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 own; uniform sampler2D uLitter; uniform vec4 uLitterBox; uniform float uWind; varying vec3 vLeaf;').replace('#include <begin_vertex>', `
        vec2 eye = cameraPosition.xz - modelMatrix[3].xz, at = own.xy * ${BOX}.; float fast = .7 + .6 * own.w, fallen = uWind * fast + own.z * 47.; at += vec2(.8, .55) * uWind * .25 + .5 * vec2(sin(fallen * 1.7), cos(fallen * 1.3 + own.x * 9.)); at += floor((eye - at) / ${BOX}. + .5) * ${BOX}.;
        vec4 many = textureLod(uLitter, (at + modelMatrix[3].xz - uLitterBox.xy) * uLitterBox.z, 0.); float a = fallen * 2.1 + own.x * 40., b = fallen * 1.4 + own.y * 40., here = step(own.w, many.a * uLitterBox.w * .9) * smoothstep(1., 2.5, distance(eye, at)); vec3 p = position * (.035 + .035 * own.y) * here;
        p.yz = mat2(cos(a), sin(a), -sin(a), cos(a)) * p.yz; p.xz = mat2(cos(b), sin(b), -sin(b), cos(b)) * p.xz; vec3 transformed = vec3(at.x, 9. - mod(fallen, 9.), at.y) + p; vLeaf = many.rgb * many.rgb * (.8 + .5 * own.z);`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uDay; varying vec3 vLeaf;').replace('#include <color_fragment>', 'diffuseColor.rgb = vLeaf * mix(vec3(.2, .24, .34), vec3(1.), uDay);'); };
    this.object = new THREE.Mesh(g, m); this.object.frustumCulled = false; this.object.visible = false; g.instanceCount = trees.small ? MANY / 2 : MANY;
  }
  /** The map exists only while leaves lie about. */
  start() { const map = this.map = shared.uLitter.value = new THREE.DataTexture(new Uint8Array(SIDE * SIDE * 4), SIDE, SIDE); map.minFilter = map.magFilter = THREE.LinearFilter; this.sum = new Float32Array(SIDE * SIDE * 4); }
  release() { shared.uLitterBox.value.w = 0; this.object.visible = false; this.key = ''; if (this.map) { this.map.dispose(); shared.uLitter.value = this.none; this.map = this.sum = null; } }
  /** Draw the map again when the camera has moved on, other trees have come, or the season has changed. */
  update(camera) {
    const fall = shared.uFall.value, p = camera.position, box = shared.uLitterBox.value; if (fall <= 0 || !this.trees.near.ready) return this.release();
    const side = p.y < 70 ? 320 : min(320 * 2 ** Math.ceil(Math.log2(p.y / 70)), 2560), step = side / 8, X = Math.round(p.x / step) * step, Z = Math.round(p.z / step) * step, key = [side, X, Z, fall.toFixed(2), this.trees.loaded].join(); this.object.visible = p.y < 40; this.object.position.set(Math.round(p.x / BOX) * BOX, 0, Math.round(p.z / BOX) * BOX);
    if (key === this.key) return; this.key = key; if (!this.map) this.start(); box.set(X - side / 2, Z - side / 2, 1 / side, 1); const { sum, map } = this, k = SIDE / side, out = map.image.data; sum.fill(0);
    for (const c of this.trees.cells.values()) for (const t of c.parts) {
      const mx = t.mesh.position.x - box.x, mz = t.mesh.position.z - box.y; if (t.x - box.x > side || t.x + t.side < box.x || -t.y - box.y < 0 || -t.y - t.side - box.y > side) continue;
      for (let i = 0; i < t.n; i++) {
        const x = (t.t[i * 4] + mx) * k, z = (t.t[i * 4 + 1] + mz) * k, w = t.t[i * 4 + 3], sort = w | 0, own = w % 1; if (sort === NEEDLE || sort > 7 || x < -9 || z < -9 || x > SIDE + 9 || z > SIDE + 9) continue;
        const late = part(own * 5.7 + sort * .23), down = min(max(fall * 1.7 - .25 - late * .8, 0), 1); if (down <= 0) continue; const r = max(Math.abs(t.t[i * 4 + 2]) * .88 * KINDS.uniform.value[sort].x * wider(t.crowns[i]) * 1.7 * k, .8), hue = min(max(part(own * 3.1) * .8 + .1, 0), 1), a = PALETTE[sort * 2], b = PALETTE[sort * 2 + 1];
        for (let v = max(Math.ceil(z - r), 0); v <= min(z + r, SIDE - 1); v++) for (let u = max(Math.ceil(x - r), 0); u <= min(x + r, SIDE - 1); u++) { const d = ((u - x) ** 2 + (v - z) ** 2) / (r * r); if (d >= 1) continue; const f = (1 - d) * down, o = (v * SIDE + u) * 4; for (let q = 0; q < 3; q++) sum[o + q] += (a[q] + (b[q] - a[q]) * hue) * f; sum[o + 3] += f; }
      }
    }
    for (let o = 0; o < sum.length; o += 4) { const f = sum[o + 3]; if (!f) { out[o + 3] = 0; continue; } for (let q = 0; q < 3; q++) out[o + q] = 255 * min(sqrt(sum[o + q] / f * .85), 1); out[o + 3] = 255 * min(f * 1.2, 1); } map.needsUpdate = true;
  }
}
