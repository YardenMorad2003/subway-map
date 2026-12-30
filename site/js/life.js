// Life in the streets near the camera: cars, taxis, buses and bikes that drive in their lanes and stop at red lights, and people who walk, wait and cross. All of them are invented (life-moves.js).
//
// The model knows where everyone is every half second. Each list below holds the last four of those places for everybody in view, and the vertex shader runs a smooth curve through them, turns the wheels by the
// metres gone and moves arms and legs in step, so nobody's feet slide. The lists are written anew at each step and when the camera turns; other frames only move the clock.
import * as THREE from 'three';
import { shared } from './railway.js';
import { goes } from './picture.js';
import { SUNK } from './street-shapes.js';
import { CLOTH, HAS, PART, RIDE } from './life-shapes.js';
import { geometry, made } from './maker.js';
import { few } from './light.js';
import { People } from './person-shapes.js';
import { Fleet, SHADE, UNDER, SPOT, letGo } from './cars.js';
import { AHEAD, BIKE, Moves, STEP } from './life-moves.js';
import { Rules } from './rules.js';
import { unzip } from './shapes.js';

/** People and riders, for City.warm(); cars.js makes the cars. */
export const LIVE = ['people', BIKE];
//             half length and width, front lamps: ahead, up, aside; tail lamps: behind, up, aside. For cars see `size` in car-shapes.js.
const RIDER = [.85, .25, .45, .95, 0, .30, .82, 0];
const SPLINE = `uniform float uPart;
  vec4 along(vec4 a, vec4 b, vec4 c, vec4 d) { float u = uPart, s = 1. - u; return (a * s * s * s + b * (3. * u * u * u - 6. * u * u + 4.) + c * (-3. * u * u * u + 3. * u * u + 3. * u + 1.) + d * u * u * u) / 6.; }
  vec4 pace(vec4 a, vec4 b, vec4 c, vec4 d) { float u = uPart, s = 1. - u; return (-a * s * s + b * (3. * u * u - 4. * u) + c * (-3. * u * u + 2. * u + 1.) + d * u * u) / ${(2 * STEP).toFixed(2)}; }`;
const mixing = { alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };   // as in things.js: covering only some of a pixel's samples needs no sorting
/** The places of cars on the move, for carMaterial(): each runs along its last four places and turns its wheels by the metres gone. kin: whether it braked before (and 2 for a left blinker, 4 for a right one, 6 for both) and brakes now, its number * 256 + its bus route, half its length. */
const DRIVEN = {
  /** The same for the simple shape of cars far off (cars-simple.js), whose wheels nobody sees turn. */
  simple: `uniform float uNow; attribute vec4 a0, a1, a2, a3, kin; vec4 spot; ${SPLINE} void go() { spot = vec4(along(a0, a1, a2, a3).xyz, 0.); }`,
  own: `uniform float uNow; attribute vec4 a0, a1, a2, a3, kin; attribute vec3 spin; vec4 spot; float gone, steer; ${SPLINE}
    void go() { vec4 p = along(a0, a1, a2, a3), v = pace(a0, a1, a2, a3); spot = vec4(p.xyz, 0.); gone = p.w; steer = clamp(atan(2. * spin.x * v.z / max(v.w, .8)), -.55, .55); }
    vec3 rolled(vec3 p) { if (spin.y > 0.) { float a = -mod(gone, 6.2831853 * spin.y) / spin.y, c = cos(a), n = sin(a); vec2 q = p.xy - spin.xy; p.xy = spin.xy + vec2(q.x * c - q.y * n, q.x * n + q.y * c); } return p; }
    vec3 spun(vec3 v) { if (spin.y > 0.) { float a = -mod(gone, 6.2831853 * spin.y) / spin.y, c = cos(a), n = sin(a); v.xy = vec2(v.x * c - v.y * n, v.x * n + v.y * c); } return v; }`,
  go: 'go();',
  // Nobody wants to look at a car from within: it fades when the camera gets inside, soon from ahead and behind. One that drives past an arm's length away stays solid, or a truck beside the camera would look like glass.
  more: '{ float seed = floor(kin.z / 256.), flash = floor(kin.x * .5) * step(.5, fract(uNow * 1.4 + seed * .37)); vMore = vec4(seed, 0., 1. + flash, mod(kin.z, 256.)); vBrake = vec2(mix(mod(kin.x, 2.), kin.y, uPart), 1.); } { vec3 at = back(eye), by = vec3(abs(at.x) - kin.w, at.y - (kin.w > 3.2 ? 3.3 : 1.7), (abs(at.z) - 1.3) * 3.); vTone.a *= smoothstep(.1, 1.4, length(max(by, 0.))); }',
};

/** The bikes under the riders of person-shapes.js: wheels, cranks and pedals turn with the metres gone. */
const CYCLE = `attribute vec4 limb, a0, a1, a2, a3, high, look0, look1, look2, look3; ${SPLINE} varying vec4 vRest, vWho; varying vec3 vCloth;
  vec2 bend(vec2 p, vec2 at, float a) { float c = cos(a), s = sin(a); p -= at; return at + vec2(p.x * c - p.y * s, p.x * s + p.y * c); }
  vec3 P, M; vec4 stand;
  void body() {
    int part = int(limb.x + .5), slot = int(limb.y + .5), need = int(limb.z + .5), has = int(look0.a * 255. + .5); float side = limb.w > 127. ? 1. : -1., seed = look2.a * 255.; stand = along(a0, a1, a2, a3); P = position; M = normal;
    if (need > 0 && (has >> (need - 1) & 1) == 0) { P = vec3(0., 1., 0.); }
    float turn = -mod(stand.w, 4.6) / 4.6 * 6.2831853 + (side > 0. ? 0. : 3.14159265); vec2 hub = vec2(${RIDE.crank}), way = vec2(cos(turn), sin(turn));
    if (part == ${PART.FOOT}) P.xy = hub + ${RIDE.arm} * way + position.xy + vec2(0., .05); else if (part == ${PART.CRANK}) P.xy = hub + position.xy * vec2(1., 0.) - position.y * ${RIDE.arm} * way;
    else if (part == ${PART.WHEEL}) { vec2 at = limb.w > 127. ? vec2(${RIDE.front}) : vec2(${RIDE.back}); float r = -mod(stand.w, ${(2 * Math.PI * RIDE.r).toFixed(4)}) / ${RIDE.r}; P.xy = bend(position.xy, at, r); M.xy = bend(normal.xy, vec2(0.), r); }
    vec3 c = slot == ${CLOTH.LIGHT} ? vec3(.80, .82, .84) : slot == ${CLOTH.TAIL} ? vec3(.75, .05, .04) : slot == ${CLOTH.DARK} ? vec3(.10, .10, .105) : fract(seed * .43) < .5 ? vec3(.12, .13, .15) : mix(vec3(.45, .30, .20), vec3(.25, .36, .46), step(.75, fract(seed * .43)));
    vCloth = pow(c, vec3(2.2)); vRest = vec4(position, float(slot) + .5); vWho = vec4(float(part) + .5, seed, look3.a, 0.);
    float t = stand.z, q = cos(t), s = sin(t); P = vec3(P.x * q + P.z * s + stand.x, P.y + dot(vec4(1., 4., 1., 0.), high) / 6. * (1. - uPart) + dot(vec4(0., 1., 4., 1.), high) / 6. * uPart, P.z * q - P.x * s + stand.y); M = vec3(M.x * q + M.z * s, M.y, M.z * q - M.x * s);
  }`;

function dressed(m, uniforms) {
  m.customProgramCacheKey = () => 'life' + m.type;
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms); const own = m.isMeshDepthMaterial; s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${CYCLE}`).replace('#include <beginnormal_vertex>', own ? '' : 'body(); vec3 objectNormal = M;').replace('#include <begin_vertex>', `${own ? 'body();' : ''} vec3 transformed = P;${own ? '' : 'vWho.z *= smoothstep(.5, 1.5, distance(cameraPosition.xz, modelMatrix[3].xz + stand.xy));'}`); if (own) return;
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vRest, vWho; varying vec3 vCloth; uniform float uDay;')
      .replace('#include <color_fragment>', 'vec3 base = vCloth; int slot = int(vRest.w); diffuseColor.rgb = base * mix(vec3(.17, .20, .28), vec3(1.), uDay); diffuseColor.a = vWho.z;')
      .replace('#include <opaque_fragment>', `float night = 1. - uDay; if (night > 0.) { outgoingLight += base * vec3(1., .66, .34) * night * (.055 + .16 * max(dot(normal, vec3(viewMatrix[1])), 0.)); if (slot == ${CLOTH.LIGHT}) outgoingLight += vec3(1., .97, .9) * night * 1.4 * step(.3, vRest.x) * step(.9, vRest.y); } if (slot == ${CLOTH.TAIL}) outgoingLight += vec3(1., .04, .03) * (night * 1.2 + .1);
        #include <opaque_fragment>`);
  }; return m;
}

export class Life {
  /** @param streets,things see life-moves.js */
  constructor(streets, things, small) {
    // Clothes go with the trees, not with the calendar: June while the leaves are green, October and November as autumn comes (?fall).
    this.small = small; this.things = things; this.parked = things.cars; this.object = new THREE.Group(); this.object.visible = false; this.moves = new Moves(streets, things, small); { const fall = shared.uFall.value; this.moves.month = fall > .5 ? 10 : fall > 0 ? 9 : 5; } this.kinds = new Map(); this.fit = 1; this.budget = small ? 95000 : 235000; this.part = { value: 0 }; this.now = { value: 0 }; this.ticked = 0; this.was = { x: 1e9, y: 0, z: 0, fov: 0, way: new THREE.Vector3() }; this.still = matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    this.uniforms = { uLevel: shared.uLevel, uDay: shared.uDay, uHaze: shared.uHaze, uSkyTop: shared.uSkyTop, uNow: this.now, uPart: this.part, uForm: { value: 1 }, uSlim: { value: 1 } };   // uForm: how much of the people's shading by form shows (0 for the look before it)
    const lambert = () => goes(new THREE.MeshLambertMaterial({ ...mixing })), depth = () => new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
    this.cycle = [dressed(lambert(), this.uniforms), dressed(depth(), this.uniforms)]; this.people = new People(this, { ...this.uniforms }, mixing, SPLINE); this.dark(); this.shine(); this.cars = new Fleet(this.uniforms, small, DRIVEN); this.object.add(this.cars.object);
  }
  /** One draw for a shape, with room for `most` of it; `own` are the numbers each one has besides its last four places. */
  mesh(g, material, most, own) {
    const all = this.lists(g, most, own), m = new THREE.Mesh(g, material); m.frustumCulled = m.visible = false; m.receiveShadow = !this.small; this.object.add(m); return Object.assign(m, all, { faces: g.index.count / 3 });
  }
  lists(g, most, own) {
    const places = new THREE.InstancedInterleavedBuffer(new Float32Array(most * 16), 16).setUsage(THREE.DynamicDrawUsage), extra = {}; for (let k = 0; k < 4; k++) g.setAttribute('a' + k, new THREE.InterleavedBufferAttribute(places, 4, k * 4));
    for (const [name, bytes] of own) { const a = extra[name] = new THREE.InstancedBufferAttribute(new (bytes ? Uint8Array : Float32Array)(most * 4), 4, bytes); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); } g.instanceCount = 0; return { places, extra, most, n: 0, all: 0 };
  }
  /** Has a kind's detailed and cheap shape made when the first one comes into view. The cheap one also throws the shadow of both, whose places are kept at the end of its list. */
  kind(q) { return q === 'people' ? this.people.all() : this.wanted ||= Promise.all([made('bike', false), made('bike', true)]).then(s => this.show(q, ...s)).catch(e => console.warn('No bikes', e)); }
  show(q, rough, fine) {
    const make = (s, most) => {
      const g = geometry(s, new THREE.InstancedBufferGeometry()); return this.mesh(g, this.cycle[0], most, [['high', false], ['look0', true], ['look1', true], ['look2', true], ['look3', true]]);
    };
    const k = { near: make(fine, 60), far: make(rough, 90) }; k.far.customDepthMaterial = this.cycle[1]; if (!this.small) few.add(k.far, ['a0', 0, 1], true); else k.far.castShadow = true; k.far.onBeforeShadow = () => k.far.geometry.instanceCount = k.far.all; k.far.onAfterShadow = () => k.far.geometry.instanceCount = k.far.n; this.kinds.set(q, k); this.was.x = 1e9;
  }
  /** The dark spot under each, where the sky does not reach. Around the camera it goes as the body of a car does (DRIVEN), or a black patch would lie on the road. */
  dark() {
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 1, 1, 0, 1, 1, 0, -1, -1, 0, -1], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    this.under = this.mesh(g, new THREE.ShaderMaterial({ ...SPOT, uniforms: this.uniforms,
      vertexShader: `attribute vec4 a0, a1, a2, a3, kin, axle; ${SPLINE} varying vec2 vAt, vHalf, vAxle; varying float vFade; void main() { vec4 p = along(a0, a1, a2, a3); vHalf = kin.xy; vAxle = axle.xy; vFade = kin.w; vAt = position.xz * (vHalf + .60); float c = cos(p.z), s = sin(p.z); if (kin.x > 1.3) { vec3 e = cameraPosition - modelMatrix[3].xyz - vec3(p.x, 0., p.y); vFade *= smoothstep(.1, 1.4, length(max(vec3(abs(e.x * c - e.z * s) - kin.x, e.y - (kin.x > 3.2 ? 3.3 : 1.7), (abs(e.x * s + e.z * c) - 1.3) * 3.), 0.))); } gl_Position = projectionMatrix * modelViewMatrix * vec4(vAt.x * c + vAt.y * s + p.x, kin.z + .035, vAt.y * c - vAt.x * s + p.y, 1.); }`,
      fragmentShader: UNDER }), 1500, [['kin', false], ['axle', false]]); this.under.receiveShadow = false; this.under.renderOrder = 3.5;
  }
  /** At night: light on the road ahead, and a glow round the lamps. */
  shine() {
    const g = new THREE.InstancedBufferGeometry(), parts = [0, 1, 2, 3, 4, 5]; g.setAttribute('position', new THREE.Float32BufferAttribute(parts.flatMap(k => [-1, -1, k, 1, -1, k, 1, 1, k, -1, 1, k]), 3)); g.setIndex(parts.flatMap(k => [0, 1, 2, 0, 2, 3].map(v => v + k * 4)));
    this.beams = this.mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: this.uniforms,
      vertexShader: `attribute vec4 a0, a1, a2, a3, front, back; ${SPLINE} uniform float uDay, uLevel; varying vec2 vAt; varying vec3 vRoad; varying vec4 vLight; void main() {
        vec4 p = along(a0, a1, a2, a3); float c = cos(p.z), s = sin(p.z), part = position.z, side = mod(part, 2.) < .5 ? 1. : -1.; bool pool = part < .5 || part > 4.5, tail = part > 2.5; vAt = position.xy; if (!pool && front.z == 0. && side > 0.) { gl_Position = vec4(2., 2., 2., 1.); return; }
        float road = position.x * .5 + .5; vec3 at = pool ? tail ? vec3(-back.x - .1 - road * 4.2, .04, position.y * 2.2) : vec3(front.x + .3 + road * 17., .04, position.y * (2.2 + road * 3.6)) : tail ? vec3(-back.x, back.y, back.z * side) : vec3(front.x, front.y, front.z * side), w = (modelMatrix * vec4(at.x * c + at.z * s + p.x, at.y - ${SUNK}, at.z * c - at.x * s + p.y, 1.)).xyz; vec3 to = normalize(cameraPosition - w), ahead = vec3(c, 0., -s); float far = distance(cameraPosition, w), big = 0.;
        vRoad = vec3(pool ? tail ? 2. : 1. : 0., road, tail ? at.z : front.z); if (pool) vLight = tail ? vec4(1., .06, .03, .07 + .22 * mix(back.w, front.w, uPart)) : vec4(1., .91, .74, .52); else { float see = dot(to, tail ? -ahead : ahead); big = max(tail ? .34 : .62, far * (tail ? .0035 : .0055)); vLight = tail ? vec4(1., .05, .03, .30 + .4 * mix(back.w, front.w, uPart)) : vec4(1., .92, .76, .62); vLight.a *= smoothstep(.0, .5, see); vec3 q = normalize(cross(vec3(0., 1., 0.), to)); w += to * .25 + (q * position.x + cross(to, q) * position.y) * big; }
        vLight.a *= (1. - uDay) * (1. - smoothstep(330., 430., far)); gl_Position = vLight.a > .002 && SHOWN ? projectionMatrix * viewMatrix * vec4(w, 1.) : vec4(2., 2., 2., 1.); if (pool) gl_Position.z = gl_Position.w * .999999; }`,
      fragmentShader: `varying vec2 vAt; varying vec3 vRoad; varying vec4 vLight; void main() { float a, u = vRoad.y;
        if (vRoad.x < .5) { float d = length(vAt); if (d > 1.) discard; a = (1. - d) * (1. - d) * (.35 + .65 * (1. - d)); }
        else if (vRoad.x > 1.5) a = (1. - u) * (1. - u) * exp(-vRoad.z * vRoad.z * .8);
        else { float y = vAt.y * (2.2 + u * 3.6), w = .42 + u * 1.7, l = (y - vRoad.z) / w, r = (y + vRoad.z) / w; a = (exp(-l * l) + exp(-r * r)) * (vRoad.z > 0. ? .62 : .5) * smoothstep(0., .10, u) * pow(1. - u, 1.5) * (1. - vAt.y * vAt.y); }   // a cone from each lamp, which join further on
        gl_FragColor = vec4(vLight.rgb * vLight.a * a, 1.); }` }), this.small ? 300 : 1200, [['front', false], ['back', false]]); this.beams.receiveShadow = false; this.beams.renderOrder = 3;
    // With hills (uLevel 0) the light on the road goes into the picture of the flat world that hills.js lays on the ground (material marked flat), or it would lie under the ground.
    { const m = this.beams.material, all = m.vertexShader, low = m.clone(); low.uniforms = m.uniforms; low.flat = true; low.vertexShader = '#define FLATLAND\n#define SHOWN (pool && uLevel < .5)\n' + all; m.vertexShader = '#define SHOWN (!pool || uLevel > .5)\n' + all; const road = this.road = new THREE.Mesh(this.beams.geometry, low); road.frustumCulled = false; road.renderOrder = 3; this.beams.add(road); }
  }

  /** The city's records on each street (rules.js), read when the streets first come to life. For up to five seconds the cars wait for them; without them everything goes by the rough rules. */
  learn() {
    if (this.asked) return; this.asked = this.moves.held = true; const on = () => { this.moves.held = false; }; setTimeout(on, 5000);
    fetch(this.moves.streets.base + 'rules.json').then(r => { if (!r.ok) throw new Error('rules.json'); return r.json(); }).then(raw => { this.moves.rules = new Rules(raw, unzip); this.moves.known = ''; }).catch(e => console.warn('No rules for the streets', e)).finally(on);
  }
  /** Before each frame: move the clock, and now and then the model. `on` while the realistic look shows and no layer colours the streets; `hour` is the hour of the week shown, from Monday at midnight, and `day` the day of the year as month * 100 + day. */
  update(camera, on, hour, day = 0) {
    const p = camera.position; if (this.small && p.y > 1500 && this.cars.models.length + this.parked.fleet.models.length) letGo(this.cars, this.parked.fleet); this.object.visible = on && p.y < this.moves.sight(p.y); if (!this.object.visible) { this.moves.at = null; return; } if (!this.small) this.learn(); if (this.moves.rules) this.moves.rules.day = day;
    const now = Date.now() / 1000; let due = this.moves.at ? (now - this.ticked) / STEP : 1; this.now.value = this.still ? 0 : now % 3600;
    if (due > 8) { this.ticked = now - STEP; due = 1; }   // after a pause everyone goes on from where they were
    { const e = camera.matrixWorld.elements, l = Math.hypot(e[8], e[10]); this.moves.view = p.y < 60 && l > .5 ? [-e[8] / l, e[10] / l] : null; }   // which way the camera looks along the ground, for fill(): down in the streets cars may join behind it
    const { at } = this.moves; if (due >= 1 && !(this.still && at && this.moves.cars.length && Math.hypot(at[0] - p.x, at[1] + p.z) < 261)) { for (let k = 0; k < Math.floor(due); k++) { this.ticked = this.moves.at ? this.ticked + STEP : now; this.moves.clock = this.ticked + AHEAD; this.moves.step(p.x, -p.z, p.y, hour); } this.was.x = 1e9; if (this.things.fences !== this.moves.fences) { this.things.fences = this.moves.fences; this.things.was.x = 1e9; } }
    this.part.value = this.still ? 0 : Math.min(1, Math.max(0, (now - this.ticked) / STEP)); this.list(camera);
  }
  /** Write the lists of what the camera sees, after a step or when it has moved or turned. */
  list(camera) {
    const p = camera.position, w = this.was, way = this.way ||= new THREE.Vector3(); camera.getWorldDirection(way); if (Math.abs(p.x - w.x) + Math.abs(p.y - w.y) + Math.abs(p.z - w.z) < 3 && way.dot(w.way) > .9997 && w.fov === camera.projectionMatrix.elements[0]) return; Object.assign(w, { x: p.x, y: p.y, z: p.z, fov: camera.projectionMatrix.elements[0] }); w.way.copy(way);
    const planes = (this.seen ||= new THREE.Frustum()).setFromProjectionMatrix((this.mix ||= new THREE.Matrix4()).multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)).planes, ox = Math.round(p.x / 50) * 50, oz = Math.round(p.z / 50) * 50, { far, near } = this.moves, dark = shared.uDay.value < .8, late = [], far_ = [];
    for (const k of this.kinds.values()) k.near.n = k.far.n = k.far.all = 0; this.under.n = this.beams.n = 0; this.cars.low = p.y < 6; this.cars.start(); this.people.begin(); const sees = (x, z, r) => { for (let i = 0; i < 4; i++) { const { normal: n, constant } = planes[i]; if (n.x * x + n.y + n.z * z + constant < -r) return false; } return true; };
    const corners = (a, o, h, round = 1024) => { for (let k = 0; k < 4; k++) { const q = h[k], i = o + k * 4; a[i] = q[0] - ox; a[i + 1] = -q[1] - oz; a[i + 2] = q[2]; a[i + 3] = q[3] - (h[0][3] - h[0][3] % round); } }, put = this.put = (m, h, round) => { if (m.n >= m.most) return -1; corners(m.places.array, m.n * 16, h, round); return m.n++; };
    const add = (m, q, v, fade) => { const n = put(m, v.h); if (n < 0) return; const o = n * 4, e = m.extra; const l = v.bytes ||= paints(v.look); m.extra.high.array.set(v.ups ||= SUNKEN, o); for (let k = 0; k < 4; k++) e['look' + k].array.set(l.subarray(k * 4, k * 4 + 4), o); e.look3.array[o + 3] = fade; };
    const within = (v, x, z) => { const c = Math.cos(v.h[3][2]), s = Math.sin(v.h[3][2]); return Math.abs(x * c - z * s) < v.long / 2 + 1.8 && Math.abs(x * s + z * c) < 1.7; };   // the camera stands in the car or right in its way, not beside it
    const show = (q, v, reach, close, foot, low) => {
      const x = v.x, z = -v.y, d = Math.hypot(x - p.x, z - p.z, p.y); if (d > reach || !sees(x, z, 9 + d * .04) || v.car && p.y < 3.6 && d < v.long / 2 + 2.6 && within(v, p.x - x, p.z - z)) return; const fade = Math.round(255 * Math.min(1, (reach - d) / (reach * (v.car ? .07 : .14))) * Math.max(0, 1 - (v.lost || 0) / 2.5)), k = v.car ? null : this.kinds.get(q); if (!k && !v.car) return void this.kind(q);
      if (v.car) { const write = (l, n) => { corners(l.places.array, n * 16, v.h); const o = n * 4, e = l.kin.array, t = l.tone.array; e[o] = v.was + 2 * v.sign; e[o + 1] = v.brake; e[o + 2] = v.seed * 256 + v.route + (v.town ? 128 : 0); e[o + 3] = v.long / 2; t[o] = v.car.rgb[0]; t[o + 1] = v.car.rgb[1]; t[o + 2] = v.car.rgb[2]; t[o + 3] = fade; }; if (d > SHADE && !this.small) far_.push(v.car.model, write); else if (d > close * 4 && !this.small) this.cars.far(v.car.model, write); else this.cars.add(v.car.model, d < close ? 0 : d < close * 4 ? 1 : 2, write); }
      else if (d < close) { if (k.near.n < k.near.most) { add(k.near, q, v, fade); late.push(k.far, q, v); } else add(k.far, q, v, fade); } else add(k.far, q, v, fade);
      if (d < 200 && foot) { const n = put(this.under, v.h); if (n >= 0) { this.under.extra.kin.array.set([foot[0], foot[1], low, Math.min(1, (200 - d) / 50) * (v.look ? .8 : 1)], n * 4); this.under.extra.axle.array.set(v.car ? v.car.axles || NONE : TYRES, n * 4); } } if (v.look) this.people.add(v, d, close * .28, close, fade);
      if (dark) { const n = put(this.beams, v.h), b = v.car?.size || RIDER; if (n >= 0) { this.beams.extra.front.array.set([b[2], b[3], b[4], v.brake], n * 4); this.beams.extra.back.array.set([b[5], b[6], b[7], v.was], n * 4); } }
    };
    for (const v of this.moves.cars) show(v.kind, v, far, (v.car ? 17 : 32) * this.fit * (this.small ? .6 : 1), v.car ? [v.car.size[0] / 2, v.car.size[1]] : RIDER, -SUNK); this.cars.dark(); for (let i = 0; i < far_.length; i += 2) this.cars.far(far_[i], far_[i + 1]); const fine = (this.small ? 6 : 9) * this.fit, plain = (this.small ? 28 : 36) * this.fit; for (const v of this.moves.folk) {
      const x = v.x, z = -v.y, high = v.up > 2 ? v.up : 0, d = Math.hypot(x - p.x, z - p.z, p.y - high); if (d > near || !sees(x, z, 2 + d * .04 + high)) continue; this.people.add(v, d, fine, plain, Math.round(255 * Math.min(1, (near - d) / (near * .14)) * Math.max(0, 1 - (v.lost || 0) / 2.5)));
      if (d < 200) { const n = put(this.under, v.h); if (n >= 0) this.under.extra.kin.array.set([FOOT[0], FOOT[1], v.up - (v.seat || 0), Math.min(1, (200 - d) / 50)], n * 4); }
    }
    let faces = 0; for (const k of this.kinds.values()) { k.far.all = k.far.n; faces += k.near.n * k.near.faces + k.far.n * k.far.faces; } for (let i = 0; i < late.length; i += 3) { const m = late[i], n = m.n; m.n = m.all; add(m, late[i + 1], late[i + 2], 255); m.all = m.n; m.n = n; }
    this.people.end(); faces += this.people.faces + this.cars.end(ox, oz); if (this.cars.missing) w.x = 1e9; this.faces = faces; if (faces > this.budget) { this.fit = Math.max(.25, this.fit * .85); w.x = 1e9; } else if (faces < this.budget * .6) this.fit = Math.min(1, this.fit * 1.05);
    const send = (a, n) => { a.clearUpdateRanges(); a.addUpdateRange(0, n); a.needsUpdate = true; }; for (const m of [this.under, this.beams, ...[...this.kinds.values()].flatMap(k => [k.near, k.far]), ...this.people.meshes.values()]) { const n = Math.max(m.n, m.all); m.visible = n > 0; m.geometry.instanceCount = m.n; m.position.set(ox, 0, oz); if (n) { send(m.places, n * 16); for (const a of Object.values(m.extra)) send(a, n * 4); } }
  }
}
const NONE = [0, 0], TYRES = [-.53, .53], SUNKEN = [-SUNK, -SUNK, -SUNK, -SUNK], FOOT = [.30, .33];
/** Someone's colours as bytes: top and what they have, legs and height, skin and a number of their own, hair and how solid they are. */
function paints(l) { const rgb = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)); return new Uint8Array([...rgb(l.top), l.has, ...rgb(l.low), Math.round((l.tall - .82) / .30 * 255), ...rgb(l.skin), l.seed, ...rgb(l.hair), 255]); }
