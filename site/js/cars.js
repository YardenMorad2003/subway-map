// Cars, vans, trucks and buses near the camera: which model and colour each one is, and the lists of those to draw. car-shapes.js has the shapes and car-paint.js the looks.
//
// Everything of one model and form is drawn in one go. There are three forms: full within a few metres, plain within about 70 m, rough beyond; the rough one also throws the shadow of all. A form is built when it is first
// needed, one in each frame, and a rougher one stands in until then.
import * as THREE from 'three';
import { SUNK } from './street-shapes.js';
import { MODELS, carShape } from './car-shapes.js';
import { carMaterial } from './car-paint.js';

const CELL = 2000, PATCH = 100, SIDE = CELL / PATCH, NAMES = Object.keys(MODELS), [SEDAN, SUV, VAN, TRUCK, TAXI] = [9, 10, 11, 12, 13], REACH = 430, ROOM = [40, 150, 1400];   // kinds as in the data; metres; how many of a model fit in each list
/** Which models a kind of the data stands for, and how common each is, from 0 to 1. The city does not say, so this is a guess from what one sees. */
const MIX = { [SEDAN]: [[.66, 'sedan'], [.27, 'hatch'], [.07, 'minivan']], [SUV]: [[.64, 'cross'], [.15, 'large'], [.09, 'minivan'], [.10, 'hatch'], [.02, 'police']], [VAN]: [[.44, 'van'], [.20, 'oldvan'], [.13, 'steps'], [.23, 'pickup']], [TRUCK]: [[.86, 'box'], [.14, 'garbage']], [TAXI]: [[.50, 'taxi'], [.28, 'taxivan'], [.22, 'taxisedan']] };
const COLOURS = [[.24, '#e4e6e6', '#d9dad8', '#eeeeec'], [.24, '#0d0e10', '#131417', '#101214'], [.18, '#4c5156', '#3d4146', '#5c6166'], [.13, '#9a9fa3', '#b1b4b6', '#868b8f'], [.08, '#1b3560', '#254a78', '#4c6d92'], [.07, '#74161a', '#8e1f1e', '#4c1115'], [.03, '#2f3d35', '#1f2d28'], [.03, '#8a806f', '#b2a690', '#443730']], WHITES = [[.66, '#e9eaea', '#dfe0de', '#efefed'], [.10, '#141518'], [.10, '#9ea2a5', '#5c6065'], [.08, '#1f3d66'], [.06, '#842019']], BLACKS = [[.62, '#0c0d0f', '#101113', '#0a0b0c'], [.18, '#e6e7e7'], [.20, '#3f4347', '#23324a']];
const TRUCKS = [[.72, '#e8e9e8', '#dddedb'], [.09, '#24487a'], [.08, '#93271f'], [.07, '#c99a1c'], [.04, '#25603f']], pick = (list, r) => { for (const [share, ...of] of list) { if (r < share) return of[Math.floor(r * 997) % of.length]; r -= share; } return list[0][1]; }, chance = (seed, k) => { const v = Math.sin(seed * 12.9898 + k * 78.233) * 43758.5453; return v - Math.floor(v); };
const known = new Map();
/** The model and the colour of a car, from its kind and its own number (0 to 255): { model, name, rgb }. */
export function make(kind, seed, parked) {
  const key = kind * 512 + seed + (parked ? 256 : 0); let m = known.get(key); if (m) return m; let name = kind > 13 ? 'bus' : pick(MIX[kind], chance(seed, 1)); if (parked && name === 'garbage') name = 'box'; const r = chance(seed, 2);
  const c = new THREE.Color(name === 'bus' || name === 'police' || name === 'garbage' ? '#f2f3f3' : kind === TAXI ? r < .93 ? '#f2ae0c' : '#6ea83a' : name === 'box' ? pick(TRUCKS, r) : name === 'van' || name === 'oldvan' || name === 'steps' ? pick(WHITES, r) : name === 'large' ? pick(BLACKS, r) : pick(COLOURS, r)).convertLinearToSRGB(); known.set(key, m = { model: NAMES.indexOf(name), name, size: MODELS[name].size, rgb: [c.r, c.g, c.b].map(v => Math.round(v * 255)) }); return m;
}

const shapes = new Map(), shapeOf = (model, form) => { const k = model * 3 + form; let s = shapes.get(k); if (!s) shapes.set(k, s = carShape(NAMES[model], form)); return s; };
let built = 0, spent = 0;   // when the last form was built, and the milliseconds that went into forms in this frame: one full form, or a few plain ones, is enough
const solid = { alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };   // as in things.js: covering only some of a pixel's samples needs no sorting

/** The lists for one crowd of cars. `place` is the shader code of those that move (see carMaterial); without it they stand where their `spot` says. */
export class Fleet {
  constructor(uniforms, small, place) {
    this.small = small; this.place = place; this.object = new THREE.Group(); this.models = []; this.faces = 0; this.missing = false; this.paint = carMaterial(new THREE.MeshLambertMaterial({ ...solid }), uniforms, place); this.cast = carMaterial(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), uniforms, place);
  }
  form(model, form) {
    const own = this.models[model] ||= []; if (own[form]) return own[form]; if (form < 2 && !shapes.has(model * 3 + form)) { const now = performance.now(); if (now - built > 16) spent = 0; if (spent > (form ? 14 : 0)) { this.missing = true; return this.form(model, form + 1); } shapeOf(model, form); built = performance.now(); spent += built - now; }
    const s = shapeOf(model, form), g = new THREE.InstancedBufferGeometry(), most = ROOM[form] >> (this.small ? 1 : 0), all = {}; for (const k of ['position', 'normal', 'shade', 'tint', 'art', ...(this.place ? ['spin'] : [])]) g.setAttribute(k, s[k]); g.setIndex(s.index); const add = (name, array, size, unit) => { const a = all[name] = new THREE.InstancedBufferAttribute(array, size, unit); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); };
    if (this.place) { const p = all.places = new THREE.InstancedInterleavedBuffer(new Float32Array(most * 16), 16).setUsage(THREE.DynamicDrawUsage); for (let k = 0; k < 4; k++) g.setAttribute('a' + k, new THREE.InterleavedBufferAttribute(p, 4, k * 4)); add('kin', new Float32Array(most * 4), 4); } else add('spot', new Float32Array(most * 4), 4); add('tone', new Uint8Array(most * 4), 4, true); g.instanceCount = 0;
    const m = new THREE.Mesh(g, this.paint); m.frustumCulled = m.visible = false; m.receiveShadow = !this.small; this.object.add(m); Object.assign(m, { lists: all, most, n: 0, all: 0, faces: s.index.count / 3 });
    if (form === 2) { m.castShadow = true; m.customDepthMaterial = this.cast; m.onBeforeShadow = () => { g.instanceCount = m.all; }; m.onAfterShadow = () => { g.instanceCount = m.n; }; } return own[form] = m;
  }
  start() { this.missing = false; this.late = []; for (const own of this.models) if (own) for (const m of own) if (m) m.n = m.all = 0; }
  /** Put a car into the list of a form. `write` fills in its own numbers at a place of the list. */
  add(model, form, write) { const m = this.form(model, form); if (m.n < m.most) write(m.lists, m.n++); if (m !== this.models[model][2]) this.late.push(model, write); return m; }
  /** Send the lists off. The nearer cars come once more behind the rough ones, for their shadows. */
  end(ox, oz) {
    let faces = 0; const send = (a, n) => { a.clearUpdateRanges(); a.addUpdateRange(0, n); a.needsUpdate = true; }; for (let i = 0; i < this.late.length; i += 2) this.form(this.late[i], 2); for (const own of this.models) if (own?.[2]) own[2].all = own[2].n; for (let i = 0; i < this.late.length; i += 2) { const m = this.models[this.late[i]][2]; if (m.all < m.most) this.late[i + 1](m.lists, m.all++); }
    for (const own of this.models) if (own) own.forEach((m, form) => { const n = form === 2 ? m.all : m.n; faces += m.n * m.faces; m.visible = n > 0; m.geometry.instanceCount = m.n; m.position.set(ox, -SUNK, oz); if (n) for (const [k, a] of Object.entries(m.lists)) send(a, n * (k === 'places' ? 16 : 4)); }); this.late = []; return this.faces = faces;
  }
}

/** How dark it is under a car: `half` its length and width, `vFade` from 0 to 1. */
export const UNDER = 'varying vec2 vAt, vHalf; varying float vFade; void main() { vec2 q = abs(vAt) - vHalf + .30; float d = length(max(q, 0.)) + min(max(q.x, q.y), 0.); gl_FragColor = vec4(0., 0., 0., vFade * (.80 * (1. - smoothstep(-.30, .34, d)) + .16 * (1. - smoothstep(0., .85, d)))); }';

/** The cars that stand along the curbs. Things (things.js) knows where, from its squares of data. */
export class Parked {
  constructor(things, uniforms) {
    this.things = things; this.fleet = new Fleet(uniforms, things.small); this.object = this.fleet.object; this.budget = things.small ? 60000 : 130000; this.fit = 1; const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 1, 1, 0, 1, 1, 0, -1, -1, 0, -1], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    for (const [name, size] of [['spot', 4], ['half_', 2]]) { const a = new THREE.InstancedBufferAttribute(new Float32Array(900 * size), size); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); } g.instanceCount = 0;
    const m = this.under = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'attribute vec4 spot; attribute vec2 half_; varying vec2 vAt, vHalf; varying float vFade; void main() { vFade = spot.w; vHalf = half_; vAt = position.xz * (vHalf + .60); float c = cos(spot.z), s = sin(spot.z); gl_Position = projectionMatrix * modelViewMatrix * vec4(vAt.x * c + vAt.y * s + spot.x, .035, vAt.y * c - vAt.x * s + spot.y, 1.); }', fragmentShader: UNDER })); m.frustumCulled = false; m.renderOrder = 3.5; this.object.add(m);
  }
  /** Write the lists anew, for a camera at p. `sees` tells whether a round place is in the picture. */
  place(p, ox, oz, sees) { for (let tries = 0; tries < 3; tries++) { const faces = this.list(p, ox, oz, sees); if (faces > this.budget) this.fit = Math.max(.35, this.fit * Math.min(.92, Math.sqrt(this.budget / faces))); else { if (faces < this.budget * .7) this.fit = Math.min(1, this.fit * 1.06); break; } } }
  list(p, ox, oz, sees) {
    const { things, fleet } = this, scale = this.fit * things.most * (things.small ? .72 : 1), reach = REACH * scale, high = p.y * p.y, full = 13 * scale, plain = 66 * scale, spot = this.under.geometry.attributes.spot.array, half = this.under.geometry.attributes.half_.array; let spots = 0; fleet.start();
    for (const c of things.cells.values()) {
      if (!c.n || !c.start) continue; const cx = c.i * CELL, cz = -c.j * CELL, x = p.x - cx, y = cz - p.z; if (x < -reach || y < -reach || x > CELL + reach || y > CELL + reach) continue; const lo = v => Math.max(0, Math.floor((v - reach) / PATCH)), hi = v => Math.min(SIDE - 1, Math.floor((v + reach) / PATCH));
      for (let a = lo(x); a <= hi(x); a++) for (let b = lo(y); b <= hi(y); b++) {
        const from = c.start[a * SIDE + b], to = c.start[a * SIDE + b + 1]; if (from === to) continue; const mx = cx + (a + .5) * PATCH, mz = cz - (b + .5) * PATCH, gap = Math.hypot(mx - p.x, mz - p.z); if (gap > reach + 71 || !sees(mx, mz, 80 + gap * .04)) continue;
        for (let q = from; q < to; q++) {
          const kind = c.kind[q]; if (kind < SEDAN || kind > TAXI) continue; const X = cx + c.spot[q * 3], Z = cz + c.spot[q * 3 + 1], d = Math.sqrt((X - p.x) ** 2 + (Z - p.z) ** 2 + high); if (d > reach || !sees(X, Z, 9 + d * .04)) continue;
          const seed = c.seed[q], own = make(kind, seed, true), turn = c.spot[q * 3 + 2], fade = Math.round(255 * Math.min(1, (reach - d) / (reach * .14))); fleet.add(own.model, d < full ? 0 : d < plain ? 1 : 2, (l, n) => { const o = n * 4, s = l.spot.array, t = l.tone.array; s[o] = X - ox; s[o + 1] = Z - oz; s[o + 2] = turn; s[o + 3] = seed; t[o] = own.rgb[0]; t[o + 1] = own.rgb[1]; t[o + 2] = own.rgb[2]; t[o + 3] = fade; });
          if (d < 260 * scale && spots < 900) { const o = spots * 4; spot[o] = X - ox; spot[o + 1] = Z - oz; spot[o + 2] = turn; spot[o + 3] = Math.min(1, (260 * scale - d) / (60 * scale)); half[spots * 2] = own.size[0] / 2; half[spots * 2 + 1] = own.size[1]; spots++; }
        }
      }
    }
    const u = this.under; u.position.set(0, 0, 0); u.position.set(ox, -SUNK, oz); u.geometry.instanceCount = spots; u.visible = spots > 0; for (const [k, size] of [['spot', 4], ['half_', 2]]) { const a = u.geometry.attributes[k]; a.clearUpdateRanges(); a.addUpdateRange(0, spots * size); a.needsUpdate = true; } return fleet.end(ox, oz);
  }
}
