// Cars, vans, trucks and buses near the camera: which model and colour each one is, and the lists of those to draw. car-shapes.js has the shapes and car-paint.js the looks.
//
// Everything of one model and form is drawn in one go. There are three forms: full within a few metres, plain within about 70 m, rough beyond; the rough one also throws the shadow of all. maker.js has them built, the
// rough ones first, and a rougher one stands in until a form has come. On computers the rough one is only for shadows: cars from 70 m on have one simple shape for all models (cars-simple.js).
import * as THREE from 'three';
import { SUNK } from './street-shapes.js';
import { MODELS } from './car-shapes.js';
import { goes } from './picture.js';
import { art, carMaterial } from './car-paint.js';
import { made } from './maker.js';
import { once } from './bytes.js';
import { Simple } from './cars-simple.js';

export const SHADE = 260;   // metres: a parked car further away covers a few pixels, its shadow one or two; it throws none
const CELL = 2000, PATCH = 100, SIDE = CELL / PATCH, NAMES = Object.keys(MODELS), [SEDAN, SUV, VAN, TRUCK, TAXI] = [9, 10, 11, 12, 13], REACH = 430, ROOM = [40, 150, 1400], CROWD = 1600;   // kinds as in the data; metres; how many of a model fit in each list
/** Which models a kind of the data stands for, and how common each is, from 0 to 1: a guess from what one sees. How common the kinds are among parked cars (street-shapes.js) and the colours of private cars come from the state's list of the vehicles registered in the five boroughs (NYS Department of Motor Vehicles, only counted). */
const MIX = { [SEDAN]: [[.66, 'sedan'], [.27, 'hatch'], [.07, 'minivan']], [SUV]: [[.64, 'cross'], [.15, 'large'], [.09, 'minivan'], [.114, 'hatch'], [.006, 'police']], [VAN]: [[.33, 'van'], [.14, 'oldvan'], [.10, 'steps'], [.43, 'pickup']], [TRUCK]: [[.76, 'box'], [.13, 'garbage'], [.11, 'school']], [TAXI]: [[.50, 'taxi'], [.28, 'taxivan'], [.22, 'taxisedan']] };
const COLOURS = [[.21, '#e4e6e6', '#d9dad8', '#eeeeec'], [.24, '#0d0e10', '#131417', '#101214'], [.19, '#4c5156', '#3d4146', '#5c6166'], [.14, '#9a9fa3', '#b1b4b6', '#868b8f'], [.105, '#1b2c47', '#22406a', '#1f2a3a', '#4a627c'], [.06, '#6a171a', '#841f1f', '#431216'], [.025, '#2f3d35', '#1f2d28', '#4a5548'], [.03, '#8a806f', '#aea38f', '#443730']], WHITES = [[.66, '#e9eaea', '#dfe0de', '#efefed'], [.10, '#141518'], [.10, '#9ea2a5', '#5c6065'], [.08, '#1f3d66'], [.06, '#842019']], BLACKS = [[.62, '#0c0d0f', '#101113', '#0a0b0c'], [.18, '#e6e7e7'], [.20, '#3f4347', '#23324a']];
const MOPEDS = [[.34, '#0f1012', '#17181b'], [.22, '#a81f1c', '#8f1a22'], [.18, '#e4e6e6'], [.14, '#2a5a78', '#1f6f73'], [.12, '#d9a21c', '#c65a1e']], TRUCKS = [[.72, '#e8e9e8', '#dddedb'], [.09, '#24487a'], [.08, '#93271f'], [.07, '#c99a1c'], [.04, '#25603f']], pick = (list, r) => { for (const [share, ...of] of list) { if (r < share) return of[Math.floor(r * 997) % of.length]; r -= share; } return list[0][1]; }, chance = (seed, k) => { const v = Math.sin(seed * 12.9898 + k * 78.233) * 43758.5453; return v - Math.floor(v); };
const known = new Map();
/** What phones draw instead of the rarer models, so that they need fewer shapes. */
const PLAIN = { hatch: 'sedan', minivan: 'cross', large: 'cross', pickup: 'cross', police: 'cross', oldvan: 'van', steps: 'van', garbage: 'box', school: 'box', taxivan: 'taxi', taxisedan: 'taxi' };
/** The model and the colour of a car, from its kind and its own number (0 to 255): { model, name, size, axles, rgb }. */
export function make(kind, seed, parked, small) {
  const key = kind * 512 + seed + (parked ? 256 : 0); let m = known.get(key); if (m) return m; let name = kind === 22 ? 'moped' : kind > 13 ? 'bus' : pick(MIX[kind], chance(seed, 1)); if (parked && (name === 'garbage' || name === 'school')) name = 'box'; if (small) name = PLAIN[name] || name; const r = chance(seed, 2);
  const c = new THREE.Color(name === 'bus' || name === 'police' || name === 'garbage' ? '#f2f3f3' : name === 'school' ? '#f2a10a' : name === 'moped' ? pick(MOPEDS, r) : kind === TAXI ? r < .93 ? '#f2ae0c' : '#6ea83a' : name === 'box' ? pick(TRUCKS, r) : name === 'van' || name === 'oldvan' || name === 'steps' ? pick(WHITES, r) : name === 'large' ? pick(BLACKS, r) : pick(COLOURS, r)).convertLinearToSRGB(); known.set(key, m = { model: NAMES.indexOf(name), name, size: MODELS[name].size, axles: MODELS[name].axles, rgb: [c.r, c.g, c.b].map(v => Math.round(v * 255)) }); return m;
}

export const ROUND = new THREE.Sphere(new THREE.Vector3(0, 1.5, 0), 7);   // three.js would like to work it out from lists that are gone by then
/** What carShape() made, as a geometry. Its lists are given back once the graphics card has them. */
export function geometry(s, g = new THREE.BufferGeometry()) {
  const face = once(new THREE.InterleavedBuffer(s.face, 4)), set = (name, array, size, unit) => g.setAttribute(name, once(new THREE.BufferAttribute(array, size, unit))); set('position', s.place, 3); g.setAttribute('normal', new THREE.InterleavedBufferAttribute(face, 3, 0, true)); g.setAttribute('shade', new THREE.InterleavedBufferAttribute(face, 1, 3, true));
  set('tint', s.tint, 4, true); set('art', s.art, 2, true); set('spin', s.spin, 3); g.setIndex(once(new THREE.BufferAttribute(s.index, 1))); g.boundingSphere = ROUND; return g;
}
/** The number of a model in a form, for shapeOf(). */
export const keyOf = (name, form) => NAMES.indexOf(name) * 3 + form;
/** Every model in every form, for City.warm(). */
export const CARS = [2, 1, 0].flatMap(form => NAMES.map((_, model) => model * 3 + form));
const shapes = new Map(), asked = new Map(), waiting = new Map();
function ask(keys) {
  for (const k of keys) if (!shapes.has(k) && !asked.has(k)) { const mine = made('car', NAMES[Math.floor(k / 3)], k % 3); asked.set(k, mine); mine.then(s => { if (asked.get(k) !== mine) return; asked.delete(k); shapes.set(k, geometry(s)); waiting.get(k)?.(); waiting.delete(k); }).catch(e => console.warn('No ' + NAMES[Math.floor(k / 3)], e)); }   // asked no longer: let go of in the meantime
}
/** The shape of a model in a form, or nothing as long as it is being built. The first question has all of them built; on phones only what is in view, the rough form first. */
export function shapeOf(key, small) { const s = shapes.get(key); if (!s) ask(small ? [key - key % 3 + 2, key - key % 3 + 1, key] : CARS); return s; }
/** Others who draw these shapes, such as the traffic on bridges. Their rest() is called before the shapes go. */
export const others = new Set();
/** On phones: forget all shapes and the painted sheet once the camera is far above the streets. */
export function letGo(...fleets) { for (const f of [...fleets, ...others]) f.rest(); shapes.clear(); asked.clear(); art.drop(); }
const solid = { alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };   // as in things.js: covering only some of a pixel's samples needs no sorting

/** The lists for one crowd of cars. `place` is the shader code of those that move (see carMaterial); without it they stand where their `spot` says. */
export class Fleet {
  constructor(uniforms, small, place) {
    this.small = small; this.place = place; this.uniforms = uniforms; this.object = new THREE.Group(); this.models = []; this.faces = 0; this.missing = false; this.paint = carMaterial(new THREE.MeshLambertMaterial({ ...solid }), uniforms, place); if (place) goes(this.paint); this.cast = carMaterial(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), uniforms, place);
  }
  /** Give back everything the graphics card holds. */
  rest() { for (const own of this.models) if (own) for (const m of own) if (m) { this.object.remove(m); m.geometry.dispose(); } this.models = []; this.late = []; }
  /** For City.warm(): waits for a shape and gets its lists ready. Phones wait until they are needed. */
  async kind(key) { if (this.small) return; if (!shapeOf(key)) await new Promise(r => { const was = waiting.get(key); waiting.set(key, () => { was?.(); r(); }); }); this.form(Math.floor(key / 3), key % 3); }
  /** The lists of a model in a form; as long as that is being built those of a rougher one, or none. A fourth form is the rough shape that only throws shadows, for the near cars alone: on phones always, on computers while `low` is set, that is from street level, where the shadow of a car further away than 66 m is a line under it that the dark spot at its wheels covers anyway. */
  form(model, form) {
    const own = this.models[model] ||= []; if (own[form]) return own[form]; const s = shapeOf(model * 3 + Math.min(form, 2), this.small), cast = form === 3 || form === 2 && !this.small; if (!s) { this.missing = true; return form < 2 ? this.form(model, form + 1) : null; }
    art.ready(this.small); const g = new THREE.InstancedBufferGeometry(), most = form > 2 ? this.small ? 40 : ROOM[1] : ROOM[form] >> (this.small ? 1 : 0), all = {}; for (const k of ['position', 'normal', 'shade', 'tint', 'art', 'spin']) g.setAttribute(k, s.attributes[k]); g.setIndex(s.index); g.boundingSphere = ROUND; const add = (name, array, size, unit) => { const a = all[name] = new THREE.InstancedBufferAttribute(array, size, unit); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); };
    if (this.place) { const p = all.places = new THREE.InstancedInterleavedBuffer(new Float32Array(most * 16), 16).setUsage(THREE.DynamicDrawUsage); for (let k = 0; k < 4; k++) g.setAttribute('a' + k, new THREE.InterleavedBufferAttribute(p, 4, k * 4)); add('kin', new Float32Array(most * 4), 4); } else add('spot', new Float32Array(most * 4), 4); add('tone', new Uint8Array(most * 4), 4, true); g.instanceCount = 0;
    const m = new THREE.Mesh(g, this.paint); m.frustumCulled = m.visible = false; m.receiveShadow = !this.small; this.object.add(m); Object.assign(m, { lists: all, most, n: 0, all: 0, faces: s.index.count / 3 });
    if (cast) { m.castShadow = true; m.customDepthMaterial = this.cast; m.onBeforeShadow = () => { g.instanceCount = m.all; }; m.onAfterShadow = () => { g.instanceCount = m.n; }; } return own[form] = m;
  }
  /** A car far off, in the simple shape that all models share. It also stands in for near ones whose shapes are still being built. */
  far(model, write) { this.simple ||= (() => { const s = new Simple(this.uniforms, this.place, solid, CROWD); this.object.add(s.mesh); return s; })(); this.simple.add(model, write); }
  start() { this.missing = false; this.late = []; this.simple?.start(); for (const own of this.models) if (own) for (const m of own) if (m) { m.n = m.all = 0; m.dim = undefined; } }
  /** What comes after this throws no shadow. */
  dark() { this.simple?.dark(); for (const own of this.models) if (own?.[2]) own[2].dim = own[2].n; }
  /** Put a car into the list of a form. `write` fills in its own numbers at a place of the list. */
  add(model, form, write) { let m = this.form(model, form); while (m && m.n >= m.most && form < 2) m = this.form(model, ++form); if (!m) { if (!this.small) this.far(model, write); return; } if (m.n < m.most) write(m.lists, m.n++); if (m !== this.models[model][2]) this.late.push(model, write); }
  /** Send the lists off. The nearer cars come once more behind the rough ones, for their shadows. */
  end(ox, oz) {
    let faces = 0; const send = (a, n) => { a.clearUpdateRanges(); a.addUpdateRange(0, n); a.needsUpdate = true; }; for (const own of this.models) if (own?.[2]) { own[2].all = own[2].dim ?? own[2].n; if (!this.small) own[2].castShadow = !this.low; } for (let i = 0; i < this.late.length; i += 2) { const m = this.form(this.late[i], this.small || this.low ? 3 : 2); if (m && m.all < m.most) this.late[i + 1](m.lists, m.all++); }
    for (const own of this.models) if (own) own.forEach((m, form) => { const n = Math.max(m.all, m.n); faces += m.n * m.faces; m.visible = n > 0; m.geometry.instanceCount = m.n; m.position.set(ox, -SUNK, oz); if (n) for (const [k, a] of Object.entries(m.lists)) send(a, n * (k === 'places' ? 16 : 4)); }); this.late = []; if (this.simple) faces += this.simple.end(ox, oz, !this.low); return this.faces = faces;
  }
}

/** How dark it is where a thing stands on the ground: `vHalf` its half length and width, `vAxle` where its axles are (0 for what has none), `vFade` from 0 to 1. Darkest where tyres and shoes touch the road. */
export const UNDER = `varying vec2 vAt, vHalf, vAxle; varying float vFade; void main() { vec2 q = abs(vAt) - vHalf + .30; float d = length(max(q, 0.)) + min(max(q.x, q.y), 0.), dark = .84 * (1. - smoothstep(-.34, .32, d)) + .24 * (1. - smoothstep(0., .88, d));
  if (vHalf.x < .5) dark = .74 * exp(-dot(vAt, vAt) * 20.) + .20 * (1. - smoothstep(.1, .75, length(vAt)));   // somebody on foot
  if (vAxle.y != vAxle.x) { vec2 p = vec2(min(abs(vAt.x - vAxle.x), abs(vAt.x - vAxle.y)), vHalf.y < .5 ? vAt.y : abs(vAt.y) - vHalf.y + .14); dark = max(vHalf.y < .5 ? dark * .55 : dark, .96 * exp(-dot(p * p, vHalf.y < .5 ? vec2(24., 90.) : vec2(16., 34.)))); } gl_FragColor = vec4(vec3(.12), vFade * dark); }`;
/** How such a spot is laid over the picture: it takes away a share of the light and a little more. So it stays soft in the sun, which it doesn't keep off, and is clear in the shade, where all light comes from the sky. */
export const SPOT = { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.ReverseSubtractEquation, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendEquationAlpha: THREE.AddEquation, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };

/** The cars that stand along the curbs. Things (things.js) knows where, from its squares of data. */
export class Parked {
  constructor(things, uniforms) {
    this.things = things; this.fleet = new Fleet(uniforms, things.small); this.object = this.fleet.object; this.budget = things.small ? 30000 : 130000; this.most = things.small ? 280 : 1e4; this.fit = 1; this.reach = REACH * things.most * (things.small ? .72 : 1); const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 1, 1, 0, 1, 1, 0, -1, -1, 0, -1], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    for (const [name, size] of [['spot', 4], ['half_', 4]]) { const a = new THREE.InstancedBufferAttribute(new Float32Array(900 * size), size); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); } g.instanceCount = 0;
    const m = this.under = new THREE.Mesh(g, new THREE.ShaderMaterial({ ...SPOT, vertexShader: 'attribute vec4 spot, half_; varying vec2 vAt, vHalf, vAxle; varying float vFade; void main() { vFade = spot.w; vHalf = half_.xy; vAxle = half_.zw; vAt = position.xz * (vHalf + .60); float c = cos(spot.z), s = sin(spot.z); gl_Position = projectionMatrix * modelViewMatrix * vec4(vAt.x * c + vAt.y * s + spot.x, .035, vAt.y * c - vAt.x * s + spot.y, 1.); }', fragmentShader: UNDER })); m.frustumCulled = false; m.renderOrder = 3.5; this.object.add(m);
  }
  /** Write the lists anew, for a camera at p. `sees` tells whether a round place is in the picture. */
  place(p, ox, oz, sees) { for (let tries = 0; tries < 3; tries++) { const faces = this.list(p, ox, oz, sees), over = Math.max(faces / this.budget, this.count / this.most); if (over > 1) this.fit = Math.max(.35, this.fit * Math.min(.92, Math.sqrt(1 / over))); else { if (over < .7) this.fit = Math.min(1, this.fit * 1.06); break; } } }
  list(p, ox, oz, sees) {
    const { things, fleet } = this, scale = this.fit * things.most * (things.small ? .72 : 1), reach = this.reach = REACH * scale, high = p.y * p.y, full = 16 * scale, plain = 66 * scale, spot = this.under.geometry.attributes.spot.array, half = this.under.geometry.attributes.half_.array; let spots = 0; this.count = 0; fleet.low = p.y < 6; fleet.start(); const later = [];
    for (const c of things.cells.values()) {
      if (!c.n || !c.start) continue; const cx = c.i * CELL, cz = -c.j * CELL, x = p.x - cx, y = cz - p.z; if (x < -reach || y < -reach || x > CELL + reach || y > CELL + reach) continue; const lo = v => Math.max(0, Math.floor((v - reach) / PATCH)), hi = v => Math.min(SIDE - 1, Math.floor((v + reach) / PATCH));
      for (let a = lo(x); a <= hi(x); a++) for (let b = lo(y); b <= hi(y); b++) {
        const from = c.start[a * SIDE + b], to = c.start[a * SIDE + b + 1]; if (from === to) continue; const mx = cx + (a + .5) * PATCH, mz = cz - (b + .5) * PATCH, gap = Math.hypot(mx - p.x, mz - p.z); if (gap > reach + 71 || !sees(mx, mz, 80 + gap * .04)) continue;
        for (let q = from; q < to; q++) {
          const kind = c.kind[q]; if (kind < SEDAN || kind > TAXI) continue; const X = cx + c.spot[q * 3], Z = cz + c.spot[q * 3 + 1], d = Math.sqrt((X - p.x) ** 2 + (Z - p.z) ** 2 + high); if (d > reach || !sees(X, Z, 9 + d * .04)) continue; if (d < 5 && p.y < 3.6 && Math.hypot(X - p.x, Z - p.z) < 3) continue;   // nobody stands inside a car
          this.count++; const seed = c.seed[q], own = make(kind, seed, true, things.small), turn = c.spot[q * 3 + 2], fade = Math.round(255 * Math.min(1, (reach - d) / (reach * .14))); const write = (l, n) => { const o = n * 4, s = l.spot.array, t = l.tone.array; s[o] = X - ox; s[o + 1] = Z - oz; s[o + 2] = turn; s[o + 3] = seed; t[o] = own.rgb[0]; t[o + 1] = own.rgb[1]; t[o + 2] = own.rgb[2]; t[o + 3] = fade; }; if (d >= SHADE) later.push(own.model, write); else if (d < plain || things.small) fleet.add(own.model, d < full ? 0 : d < plain ? 1 : 2, write); else fleet.far(own.model, write);
          if (d < 260 * scale && spots < 900) { const o = spots * 4; spot[o] = X - ox; spot[o + 1] = Z - oz; spot[o + 2] = turn; spot[o + 3] = Math.min(1, (260 * scale - d) / (60 * scale)); half[o] = own.size[0] / 2; half[o + 1] = own.size[1]; half[o + 2] = own.axles[0]; half[o + 3] = own.axles[1]; spots++; }
        }
      }
    }
    fleet.dark(); for (let i = 0; i < later.length; i += 2) if (things.small) fleet.add(later[i], 2, later[i + 1]); else fleet.far(later[i], later[i + 1]);
    const u = this.under; u.position.set(0, 0, 0); u.position.set(ox, -SUNK, oz); u.geometry.instanceCount = spots; u.visible = spots > 0; for (const k of ['spot', 'half_']) { const a = u.geometry.attributes[k]; a.clearUpdateRanges(); a.addUpdateRange(0, spots * 4); a.needsUpdate = true; } return fleet.end(ox, oz);
  }
}
