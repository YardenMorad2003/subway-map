// What sticks out of the fronts of buildings near the camera: stoops, fences, awnings, canopies, fire escapes, sidewalk sheds, bins and bags.
// Where it all goes is worked out in the worker by front-places.js, the shapes are those of front-shapes.js.
//
// As with the things in the street, each kind has a detailed shape for nearby and a cheap one further out, each drawn in one go from a list that is written anew when the camera has moved a few metres.
import * as THREE from 'three';
import { shared } from './railway.js';
import { AWNING, ESCAPE, ROW, SHED } from './front-places.js';
import { KINDS, MADE, shape } from './front-shapes.js';

const CELL = 2000, PATCH = 100, SIDE = CELL / PATCH, SHORT = 235;   // metres; kinds drawn no further than SHORT are kept apart, so that they cost nothing further out
const MOST = { near: 900, far: 5200 };

const PLACE = `attribute vec4 tint, spot, size, tone; attribute vec3 pull; varying vec4 vTint, vTone; varying vec3 vOwn; varying float vSeed, vHigh;
  bool shown(float made) { float g = floor(made / 16.); if (g < .5) return true; float bit = floor(mod(size.w / (g < 2.5 ? 128. : g < 4.5 ? 64. : 32.), 2.)); return mod(g, 2.) > .5 ? bit > .5 : bit < .5; }
  vec3 turned(vec3 p) { float c = cos(spot.w), s = sin(spot.w); return vec3(p.x * c + p.z * s, p.y, p.z * c - p.x * s); }`;
const LOOK = `varying vec4 vTint, vTone; varying vec3 vOwn; varying float vSeed, vHigh; uniform float uDay; uniform vec3 uHaze;
  float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); vec4 h = fract(sin(vec4(dot(i, vec2(127.1, 311.7)), dot(i + vec2(1, 0), vec2(127.1, 311.7)), dot(i + vec2(0, 1), vec2(127.1, 311.7)), dot(i + 1., vec2(127.1, 311.7)))) * 43758.5453); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }
  /** Thin bars at every "every" metres, "wide" wide: how much of a pixel of size w they cover. */
  float bars(float x, float every, float wide, float w) { float f = abs(fract(x / every) - .5) * every, h = wide * .5; w = max(w * .5, .001); return mix(1. - smoothstep(h - w, h + w, f), wide / every, smoothstep(every * .3, every * .8, w)); }
  vec3 sky(vec3 r) { vec3 up = mix(uHaze, vec3(.24, .38, .58), 1. - exp(-max(r.y, 0.) * 2.4)); return mix(vec3(.02, .024, .034), mix(vec3(.10, .10, .098), up, smoothstep(-.10, .10, r.y)), uDay); }`;

function placed(m, uniforms) {
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms); const own = m.isMeshDepthMaterial;
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${PLACE}`).replace('#include <beginnormal_vertex>', own ? '' : 'vec3 objectNormal = turned(vec3(normal.xy, size.z < 0. ? -normal.z : normal.z));')
      .replace('#include <begin_vertex>', `float made = floor(tint.a * 255. + .5); vec3 own = position + pull * size.xyz; if (size.z < 0.) own.z -= 2. * position.z;   // mirrored
        vec3 transformed = turned(own) + spot.xyz; if (!shown(made)) transformed = spot.xyz; vTint = vec4(tint.rgb, mod(made, 16.)); vTone = tone; vOwn = own; vSeed = size.w; vHigh = spot.y + own.y;`);
    if (own) { s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vTint; varying vec3 vOwn;').replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>\nif (vTint.a > ${MADE.BARS}. - .5 && vTint.a < ${MADE.GRATE}. + .5 && fract(vOwn.z / .13) > .4) discard;`); return; }
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${LOOK}`).replace('#include <normal_fragment_begin>', 'float faceDirection = 1.; vec3 normal = normalize(vNormal), nonPerturbedNormal = normal;')   // mirrored shapes have their faces the wrong way round, but not their normals
      .replace('#include <color_fragment>', `
        int made = int(vTint.a + .5); vec3 base = pow(vTint.rgb, vec3(2.2)), own = pow(vTone.rgb, vec3(2.2)), glow = vec3(0.), ddx = dFdx(vOwn), ddy = dFdy(vOwn); float shine = 0., clear = 1., night = 1. - uDay, fine = length(abs(ddx) + abs(ddy)) * .7;   // metres to a pixel
        vec3 way = normalize(cross(ddx, ddy) + 1e-12); vec2 flat_ = abs(way.y) > .7 ? vOwn.xz : vec2(vOwn.x + vOwn.z, vOwn.y);
        if (made == ${MADE.TONE}) { base *= own; if (fine < .05) base *= .80 + .26 * noise(flat_ * 3.1 + vSeed) + .18 * noise(flat_ * 37.) * (1. - smoothstep(.008, .03, fine)); }
        else if (made == ${MADE.IRON}) { base *= vTint.r > .9 ? own : vec3(1.); shine = .22; }
        else if (made == ${MADE.CLOTH}) { base *= own; if (vSeed < 127.5 && abs(way.z) < .8) base = mix(base, vec3(.62, .60, .54) * vTint.r * vTint.r, mix(step(.5, fract(vOwn.z / .5)), .5, smoothstep(.15, .5, fine))); if (fine < .06) base *= .88 + .2 * noise(vOwn.xz * vec2(1.3, 3.)); }
        else if (made == ${MADE.METAL}) { base *= vTint.r > .9 ? own : vec3(1.); shine = .5; }
        else if (made == ${MADE.PLY}) { base *= own; if (fine < .12) base *= 1. - .45 * bars(vOwn.z + .61, 1.22, .012, fine); if (fine < .06) base *= .84 + .3 * noise(flat_ * vec2(1.1, 2.3) + vSeed); }
        else if (made == ${MADE.BAG}) { base *= own; shine = .42; }
        else if (made == ${MADE.LEAF}) { if (fine < .03) base *= .5 + .55 * (noise(vOwn.xy * 38.) + noise(vOwn.zy * 41. + 7.)); base *= .7 + .45 * clamp(vOwn.y - .5, 0., 1.); }
        else if (made == ${MADE.LAMP}) glow = base * mix(1.5, .25, uDay);
        else if (made == ${MADE.RIBS}) { base *= own * (1. - .45 * bars(vOwn.y, .07, .02, fine)); shine = .2; }
        else if (made == ${MADE.BARS}) { base *= own; clear = max(.26, bars(vOwn.z + vOwn.x, .13, .024, fine)); }
        else if (made == ${MADE.GRATE}) { base *= own; if (vOwn.y < .1) base *= .8 + .4 * step(.5, fract((vOwn.x + vOwn.z) * 14.)) * (1. - smoothstep(.01, .03, fine)); clear = vSeed >= 0. && vHigh > 1. ? max(.5, bars(vOwn.x, .06, .034, fine)) : 1.; }
        else if (made == ${MADE.MARK}) base *= .9;
        base *= mix(.72, 1., smoothstep(0., 9., vHigh));   // less sky reaches the foot of a wall, as in facade.js
        diffuseColor.rgb = base * mix(vec3(.17, .20, .28), vec3(1.), uDay); diffuseColor.a = clear * vTone.a;`)
      .replace('#include <opaque_fragment>', `
        if (night > 0.) glow += base * vec3(1., .66, .34) * night * (.05 + .15 * max(dot(normal, vec3(viewMatrix[1])), 0.)) * mix(1., .2, smoothstep(1.8, 4.5, vHigh));   // the street's lamps, from above
        if (shine > 0.) { vec3 v = normalize((vec4(-vViewPosition, 0.) * viewMatrix).xyz), n = normalize((vec4(normal, 0.) * viewMatrix).xyz); float edge = pow(1. - max(dot(-v, n), 0.), 4.); outgoingLight = mix(outgoingLight, sky(reflect(v, n)), clamp(shine * .08 + shine * .5 * edge, 0., 1.));
          #if NUM_DIR_LIGHTS > 0
            outgoingLight += shine * uDay * clamp(dot(reflectedLight.directDiffuse, vec3(1.)) / max(dot(diffuseColor.rgb, vec3(.6)), .004), 0., 1.) * vec3(1., .94, .84) * .8 * pow(max(dot(reflect(-directionalLights[0].direction, normal), normalize(vViewPosition)), 0.), 40.);
          #endif
        }
        outgoingLight += glow;
        #include <opaque_fragment>`);
  }; return m;
}

export class Fronts {
  /** `ask` is City.ask. `shops` is how far shops.js draws shops, with awnings of their own. `iron` becomes the distance up to which fire escapes hang here, so that facade.js draws none on the wall there. */
  constructor(base, small, ask) {
    this.base = base; this.small = small; this.ask = ask; this.object = new THREE.Group(); this.object.visible = false; this.cells = new Map(); this.kinds = []; this.budget = small ? 60000 : 170000; this.fit = 1; this.most = 1; this.iron = { value: 0 }; this.shops = { value: 0 }; this.from = 0;
    const uniforms = { uDay: shared.uDay, uHaze: shared.uHaze }, make = side => placed(new THREE.MeshLambertMaterial({ side, alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }), uniforms);
    this.material = make(THREE.FrontSide); this.both = make(THREE.DoubleSide); this.cast = placed(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }), uniforms); this.dark();
    this.eye = null; this.was = { x: 1e9, y: 0, z: 0, way: new THREE.Vector3() }; const move = this.object.updateMatrixWorld; this.object.updateMatrixWorld = force => { if (this.eye && this.object.visible) this.place(); move.call(this.object, force); };
  }
  kind(q) {
    if (this.kinds[q]) return this.kinds[q]; const make = (fine, most) => {
      const s = shape(q, fine), g = new THREE.InstancedBufferGeometry(); for (const a of ['position', 'pull', 'normal', 'tint']) g.setAttribute(a, s[a]); g.setIndex(s.index);
      for (const [name, List, unit] of [['spot', Float32Array, false], ['size', Float32Array, false], ['tone', Uint8Array, true]]) { const a = new THREE.InstancedBufferAttribute(new List(most * 4), 4, unit); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); }
      g.instanceCount = 0; const m = new THREE.Mesh(g, KINDS[q].mirror ? this.both : this.material); m.frustumCulled = m.visible = false; m.receiveShadow = !this.small; this.object.add(m); return Object.assign(m, { faces: s.index.count / 3, n: 0, most });
    }, k = this.kinds[q] = { near: make(true, MOST.near), far: make(false, MOST.far) }; k.far.customDepthMaterial = this.cast; k.far.castShadow = true;
    k.far.onBeforeShadow = () => k.far.geometry.instanceCount = k.far.all; k.far.onAfterShadow = () => k.far.geometry.instanceCount = k.far.n; return k;   // near things throw the shadow of their cheap shape, kept at the end of the list
  }
  /** The soft dark spot under a thing; at night the lamps of a sidewalk shed light it instead. Drawing it is also how the camera is met. */
  dark() {
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 1, 1, 0, 1, 1, 0, -1, -1, 0, -1], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); for (const name of ['spot', 'half']) { const a = new THREE.InstancedBufferAttribute(new Float32Array(1500 * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); } g.instanceCount = 0;
    const m = this.under = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uDay: shared.uDay },
      vertexShader: 'attribute vec4 spot, half_; varying vec2 vAt, vHalf; varying float vDark, vLit; void main() { vLit = spot.y; vHalf = half_.xy; vDark = half_.w; vAt = position.xz * (vHalf + .5); vec2 p = vAt + vec2(half_.z, 0.); float c = cos(spot.w), s = sin(spot.w); gl_Position = projectionMatrix * modelViewMatrix * vec4(p.x * c + p.y * s + spot.x, .03, p.y * c - p.x * s + spot.z, 1.); }'.replaceAll('half_', 'half0'),
      fragmentShader: 'uniform float uDay; varying vec2 vAt, vHalf; varying float vDark, vLit; void main() { vec2 q = abs(vAt) - vHalf + .25; float d = length(max(q, 0.)) + min(max(q.x, q.y), 0.); gl_FragColor = vec4(vec3(.50, .37, .21) * vLit * (1. - uDay), vDark * (1. - smoothstep(-.2, .7, d))); }' })); g.setAttribute('half0', g.attributes.half); g.deleteAttribute('half');
    m.frustumCulled = false; m.renderOrder = 1; m.onBeforeRender = (r, s, camera) => { this.eye = camera; }; this.object.add(m);
  }

  /** Load the squares around the camera, or around (x, y) until it is known; hide everything while `on` is false, and, if `from` is not 0, what is on walls nearer than that, which are see-through. `have` lists the squares there are, `roads` those with streets. */
  update(x, y, D, on, have, roads, from = 0) {
    if (Math.abs(from - this.from) > 1) this.was.x = 1e9; this.from = from;
    this.object.visible = on && D < 2600; if (!this.object.visible) { this.iron.value = 0; return; } const e = this.eye?.position, [u, v] = e ? [e.x, -e.z] : [x, y], reach = e && e.y > 560 ? 0 : 520, ms = performance.now(); let ready = true;
    for (let i = Math.floor((u - reach) / CELL); i <= Math.floor((u + reach) / CELL); i++) for (let j = Math.floor((v - reach) / CELL); j <= Math.floor((v + reach) / CELL); j++) {
      const k = i + '_' + j; if (!reach || !have.has(k) || Math.hypot(Math.max(i * CELL - u, 0, u - (i + 1) * CELL), Math.max(j * CELL - v, 0, v - (j + 1) * CELL)) > reach) continue; let c = this.cells.get(k); if (!c) this.cells.set(k, c = this.load(k, i, j, roads)); c.used = ms; ready &&= !!c.start;
    }
    this.ready = ready; for (const [k, c] of this.cells) if (c.used < ms && this.cells.size > (this.small ? 4 : 9)) { this.cells.delete(k); c.dead = true; }
  }
  load(k, i, j, roads) {
    const c = { used: 0, i, j, n: 0 }, file = `${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`, was = this.failed?.get(k); if (was && performance.now() - was < 20000) return Object.assign(c, { start: [0] });
    this.ask('fronts', 'd/' + file, { cell: k, roads: roads.has(k) ? 'g/' + file : null, real: 'fronts.json' }).then(v => { if (!c.dead) { this.fill(c, v.list); this.onshops?.(k, v.shops); } }).catch(e => { console.warn('Fronts did not load', e); (this.failed ||= new Map()).set(k, performance.now()); this.cells.delete(k); }); return c;
  }
  /** Sort a square's things by patch, in each those seen from far first. */
  fill(c, list) {
    const n = c.n = list.length / ROW, slots = SIDE * SIDE * 2, slot = new Uint16Array(n), start = new Uint32Array(slots + 1), side = v => Math.min(SIDE - 1, Math.max(0, Math.floor(v / PATCH))), rows = c.rows = new Float32Array(list.length);
    for (let q = 0; q < n; q++) { slot[q] = (side(list[q * ROW + 1]) * SIDE + side(list[q * ROW + 2])) * 2 + (KINDS[list[q * ROW]].far < SHORT ? 1 : 0); start[slot[q] + 1]++; } for (let q = 0; q < slots; q++) start[q + 1] += start[q];
    const next = start.slice(); for (let q = 0; q < n; q++) rows.set(list.subarray(q * ROW, q * ROW + ROW), next[slot[q]]++ * ROW); c.start = start; this.was.x = 1e9; this.changed = true;
  }

  /** Write the lists of what the camera sees, if it has moved or turned enough to matter. */
  place() {
    const e = this.eye, p = e.position, w = this.was, way = this.way ||= new THREE.Vector3(); e.getWorldDirection(way); this.iron.value = this.ready && this.fits ? KINDS[ESCAPE].far * this.fits * .93 : 0;
    if (Math.abs(p.x - w.x) + Math.abs(p.y - w.y) + Math.abs(p.z - w.z) < 3 && way.dot(w.way) > .9997 && w.fov === e.projectionMatrix.elements[0] && w.most === this.most) return;
    Object.assign(w, { x: p.x, y: p.y, z: p.z, fov: e.projectionMatrix.elements[0], most: this.most }); w.way.copy(way); this.seen ||= new THREE.Frustum(); this.seen.setFromProjectionMatrix((this.mix ||= new THREE.Matrix4()).multiplyMatrices(e.projectionMatrix, e.matrixWorldInverse));
    const ox = Math.round(p.x / 50) * 50, oz = Math.round(p.z / 50) * 50; for (let tries = 0; tries < 4; tries++) { const faces = this.faces = this.list(p, ox, oz); if (faces > this.budget) this.fit = Math.max(.25, this.fit * Math.min(.92, Math.sqrt(this.budget / faces))); else { if (faces < this.budget * .7) this.fit = Math.min(1, this.fit * 1.06); break; } }
    const send = (a, n) => { a.clearUpdateRanges(); a.addUpdateRange(0, n * a.itemSize); a.needsUpdate = true; };
    for (const k of this.kinds) if (k) for (const m of [k.near, k.far]) { const n = m === k.far ? m.all : m.n; m.visible = n > 0; m.position.set(ox, 0, oz); m.geometry.instanceCount = m.n; if (n) for (const a of ['spot', 'size', 'tone']) send(m.geometry.attributes[a], n); }
    this.under.position.set(ox, 0, oz); this.under.geometry.instanceCount = this.spots; if (this.spots) for (const a of ['spot', 'half0']) send(this.under.geometry.attributes[a], this.spots);
  }
  list(p, ox, oz) {
    const planes = this.seen.planes, scale = this.fits = this.fit * this.most * (this.small ? .7 : 1), most = 620 * scale, high = p.y * p.y, late = this.late ||= []; let kept = 0, faces = 0; this.spots = 0; for (const k of this.kinds) if (k) k.near.n = k.far.n = k.far.all = 0; const { spot, half0: half } = this.under.geometry.attributes;
    const add = (m, r, o, cx, cz, fade) => {
      const n = m.n; if (n >= m.most) return; const { spot, size, tone } = m.geometry.attributes, a = spot.array, b = size.array, t = tone.array, i = n * 4, c = r[o + 9];
      a[i] = cx + r[o + 1] - ox; a[i + 1] = r[o + 3]; a[i + 2] = cz - r[o + 2] - oz; a[i + 3] = r[o + 4]; b[i] = r[o + 5]; b[i + 1] = r[o + 6]; b[i + 2] = r[o + 7]; b[i + 3] = r[o + 8]; t[i] = c & 255; t[i + 1] = c >> 8 & 255; t[i + 2] = c >> 16; t[i + 3] = fade; m.n++;
    };
    for (const c of this.cells.values()) {
      if (!c.n || !c.rows) continue; const cx = c.i * CELL, cz = -c.j * CELL, x = p.x - cx, y = cz - p.z, r = c.rows; if (x < -most || y < -most || x > CELL + most || y > CELL + most) continue;
      const lo = v => Math.max(0, Math.floor((v - most) / PATCH)), hi = v => Math.min(SIDE - 1, Math.floor((v + most) / PATCH));
      for (let a = lo(x); a <= hi(x); a++) for (let b = lo(y); b <= hi(y); b++) {
        const at = (a * SIDE + b) * 2, from = c.start[at]; if (from === c.start[at + 2]) continue; const mx = cx + (a + .5) * PATCH, mz = cz - (b + .5) * PATCH, gap = Math.hypot(mx - p.x, mz - p.z); if (gap > most + 71 || !this.sees(planes, mx, 8, mz, 85 + gap * .04)) continue;
        const to = c.start[at + (Math.hypot(gap - 71, p.y) < SHORT * scale || gap < 71 && p.y < SHORT * scale ? 2 : 1)];
        for (let q = from; q < to; q++) {
          const o = q * ROW, kind = r[o], K = KINDS[kind], X = cx + r[o + 1], Z = cz - r[o + 2], up = r[o + 3], d = Math.sqrt((X - p.x) ** 2 + (Z - p.z) ** 2 + (up ? (p.y - up) ** 2 : high)), far = K.far * scale; if (d > far || kind === AWNING && d < this.shops.value * .93 || this.from && (d < this.from || d < this.from * 2 && Math.cos(r[o + 4]) * (p.x - X) - Math.sin(r[o + 4]) * (p.z - Z) < 0) || !this.sees(planes, X, up + 1, Z, 5 + d * .04)) continue;
          const k = this.kinds[kind] || this.kind(kind); if (d < K.near * scale) { add(k.near, r, o, cx, cz, 255); if (kept < 6000) { late[kept++] = c; late[kept++] = o; } } else add(k.far, r, o, cx, cz, Math.round(255 * Math.min(1, (far - d) / (far * .14))));
          if (K.foot && d < 230 * scale && this.spots < 1500) { const s = this.spots++ * 4, [f0, f1, wide, strong] = K.foot, l = K.long ? r[o + 5] : 1; spot.array.set([X - ox, kind === SHED ? 1 : 0, Z - oz, r[o + 4]], s); half.array.set([(f1 - f0) * l / 2, wide, (f0 + f1) * l / 2, strong * Math.min(1, (230 * scale - d) / (60 * scale))], s); }
        }
      }
    }
    for (const k of this.kinds) if (k) { faces += k.near.n * k.near.faces + k.far.n * k.far.faces; k.far.all = k.far.n; }
    for (let q = 0; q < kept; q += 2) { const c = late[q], o = late[q + 1], m = this.kinds[c.rows[o]].far, n = m.n; m.n = m.all; add(m, c.rows, o, c.i * CELL, -c.j * CELL, 255); m.all = m.n; m.n = n; }
    late.length = Math.min(late.length, 6000); return faces;
  }
  sees(planes, x, y, z, r) { for (let i = 0; i < 4; i++) { const { normal: n, constant } = planes[i]; if (n.x * x + n.y * y + n.z * z + constant < -r) return false; } return true; }
}
