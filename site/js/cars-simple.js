// Cars some way off: one simple shape for all models, drawn in one go. cars.js uses it on computers from about 70 m on, where a car is some 70 pixels long.
//
// The rough shapes of car-shapes.js have 180 to 360 triangles and need a draw for each of the 18 models. This one has 40: a body, a cabin on it and a hat (the sign of a taxi, the light bar of the police). The graphics card
// pulls it into the form of its model by a table; wheels, windows, lamps and grille are painted on by the place on the car, and paint and glass mirror the street as they do nearby (car-paint.js), so that the change does not show.
import * as THREE from 'three';
import { SUNK } from './street-shapes.js';
import { MODELS } from './car-shapes.js';
import { once } from './bytes.js';

const { min } = Math, [CAR, VAN, TRUCK, BUS, BED, RIDER] = [0, 1, 2, 3, 4, 5], [BODY, CABIN, END, GLAZED, LID, ROOF, HAT] = [0, 1, 2, 3, 4, 5, 6];
/** By model, read off the real shapes: where the cabin stands on the body behind, where its roof begins and ends, where the windscreen stands (parts of the length, from -.5 to .5); how high the body is at the tail, along the windows and at the nose, and the roof; how wide the roof is against the body; what kind it is; the hat's length, width and height. */
const FORMS = {
  sedan: [-.42, -.24, .05, .25, .98, 1.02, .80, 1.44, .70, CAR], hatch: [-.485, -.40, .07, .27, .98, 1.02, .82, 1.50, .72, CAR], cross: [-.485, -.42, .04, .25, 1.05, 1.10, .92, 1.68, .74, CAR], large: [-.49, -.465, .12, .26, 1.15, 1.20, 1.10, 1.92, .80, CAR], minivan: [-.485, -.42, .11, .34, 1.0, 1.06, .82, 1.78, .76, CAR],
  van: [-.5, -.495, .17, .40, 1.2, 1.2, .98, 2.50, .84, VAN], oldvan: [-.5, -.49, .20, .37, 1.2, 1.2, 1.10, 2.10, .86, VAN], steps: [-.5, -.495, .32, .39, 1.4, 1.4, 1.2, 2.70, .92, VAN], pickup: [-.20, -.15, .10, .24, 1.2, 1.2, 1.10, 1.90, .78, BED],
  box: [-.5, -.5, .20, .20, 2.3, 2.3, 1.95, 3.40, 1, TRUCK], garbage: [-.5, -.40, .22, .24, 2.4, 2.6, 2.2, 3.40, .98, TRUCK], school: [-.5, -.5, .28, .32, 1.7, 1.7, 1.55, 3.0, .92, BUS], bus: [-.5, -.5, .49, .50, 1.25, 1.25, 1.25, 3.12, .94, BUS], moped: [-.34, -.20, .02, .16, 1.15, .80, .60, 1.68, .62, RIDER],
}, HATS = { taxi: [.34, .28, .20], taxivan: [.34, .28, .20], taxisedan: [.34, .28, .20], police: [.16, .56, .14] };
const NAMES = Object.keys(MODELS), of = name => FORMS[name] || FORMS[MODELS[name].as];

/** The shape as numbers: which of the six places along the car, which height (0 ground, 1 the body's, 2 the roof's, 3 the hat's), which side; and the part. */
function shape() {
  const P = [], K = [], I = [], quad = (part, ...c) => { const q = K.length; for (const v of c) { P.push(...v); K.push(part); } I.push(q, q + 1, q + 2, q, q + 2, q + 3); }, up = [1, 1, 2, 2, 1, 1];
  for (const s of [1, -1]) { const side = (part, a, b, c, d) => s > 0 ? quad(part, a, b, c, d) : quad(part, d, c, b, a); for (const [a, b] of [[0, 1], [1, 4], [4, 5]]) side(BODY, [a, 0, s], [b, 0, s], [b, 1, s], [a, 1, s]); side(CABIN, [1, 1, s], [4, 1, s], [3, 2, s], [2, 2, s]); side(HAT, [2, 2, s * .5], [3, 2, s * .5], [3, 3, s * .5], [2, 3, s * .5]); }
  const across = (part, a, b, at = 1) => quad(part, [a, at === 1 ? up[a] : 3, -1], [a, at === 1 ? up[a] : 3, 1], [b, at === 1 ? up[b] : 3, 1], [b, at === 1 ? up[b] : 3, -1]);
  quad(END, [5, 0, 1], [5, 0, -1], [5, 1, -1], [5, 1, 1]); quad(END, [0, 0, -1], [0, 0, 1], [0, 1, 1], [0, 1, -1]); quad(LID, [4, 1, 1], [5, 1, 1], [5, 1, -1], [4, 1, -1]); quad(LID, [0, 1, 1], [1, 1, 1], [1, 1, -1], [0, 1, -1]); quad(GLAZED, [4, 1, 1], [4, 1, -1], [3, 2, -1], [3, 2, 1]); quad(GLAZED, [1, 1, -1], [1, 1, 1], [2, 2, 1], [2, 2, -1]); quad(ROOF, [2, 2, 1], [3, 2, 1], [3, 2, -1], [2, 2, -1]);
  quad(HAT, [3, 2, .5], [3, 2, -.5], [3, 3, -.5], [3, 3, .5]); quad(HAT, [2, 2, -.5], [2, 2, .5], [2, 3, .5], [2, 3, -.5]); quad(HAT, [2, 3, .5], [3, 3, .5], [3, 3, -.5], [2, 3, -.5]); return [new Float32Array(P), new Float32Array(K), new Uint16Array(I)];
}

const N = NAMES.length, TABLE = `uniform vec4 uAlong[${N}], uHigh[${N}], uBuild[${N}], uWheel[${N}];`, OUT = `varying vec4 vTone; varying vec3 vAt, vRound; varying float vPart, vWho, vBrakes, vNumber;`;
const VERTEX = `#include <common>
  attribute float part, who; attribute vec4 tone; ${TABLE} ${OUT}`;
const PUT = `int n = int(who + .5); vec4 along_ = uAlong[n], high_ = uHigh[n], build = uBuild[n], wheel = uWheel[n]; int st = int(position.x + .5), up = int(position.y + .5); vec3 own;
  own.x = st == 0 ? -.5 : st == 1 ? along_.x : st == 2 ? along_.y : st == 3 ? along_.z : st == 4 ? along_.w : .5; own.y = up == 0 ? 0. : up == 2 ? high_.w : st == 0 ? high_.x : st == 5 ? high_.z : high_.y; own.z = position.z * build.y * (up == 2 ? build.z : 1.);
  if (part > ${HAT - .5}) { float hat = wheel.w; vec3 h = hat < .5 ? vec3(0.) : hat < 1.5 ? vec3(.17, .28, .20) : vec3(.08, .56, .14); own = vec3(mix(along_.y, along_.z, .45) + (st == 3 ? 1. : -1.) * h.x / build.x, high_.w + (up == 3 ? h.z : 0.), sign(position.z) * h.y); }
  vAt = vec3(own.x, own.y, position.z); own.x *= build.x; float c_ = cos(spot.z), s_ = sin(spot.z);`;
const PAINT = `
  int n = int(vWho + .5), part = int(vPart + .5); vec4 A = uAlong[n], H = uHigh[n], B = uBuild[n], W = uWheel[n]; int kind = int(B.w + .5); float night = 1. - uDay, x = vAt.x, y = vAt.y, z = abs(vAt.z), t = clamp((y - H.y) / (H.w - H.y), 0., 1.), glass = 0., dull = 0.; vec3 glow = vec3(0.), ray = normalize(vRound - cameraPosition), face = normalize(cross(dFdx(vRound), dFdy(vRound))); if (dot(face, ray) > 0.) face = -face;
  vec3 tone = pow(vTone.rgb, vec3(2.2)), base = tone; float px = length(fwidth(vAt.xy * vec2(B.x, 1.)));
  if (part == ${BODY}) {
    vec2 to = vec2(min(abs(x - W.x), abs(x - W.y)) * B.x, y - W.z); float r = length(to), floor_ = W.z * .62; bool tyre = r < W.z; if (y < floor_ && !tyre) discard;
    if (tyre) { base = r < W.z * .62 ? vec3(fract(vNumber * .381) > .70 ? .03 : .22) : vec3(.012); dull = 1.; } else if (r < W.z * 1.16) { base = vec3(.006); dull = 1.; } else base *= mix(.30, 1., smoothstep(floor_, floor_ + .22, y));
    if (kind == ${BUS} && n == ${NAMES.indexOf('bus')}) base = vec3(.035, .085, .26) * (tyre ? .3 : 1.);
    if (kind == ${TRUCK} && x > A.w + .03 && x < .5 - .05 && y > 1.38 && y < H.y - .22) glass = 1.; if (kind == ${TRUCK} && x > A.w - .01 && x < A.w + .012) base = vec3(.01);
  } else if (part == ${END}) {
    if (y < .22) discard; base *= mix(.25, 1., smoothstep(.34, .52, y)); bool front = x > 0.; float low = kind == ${CAR} || kind == ${BED} ? H.z * .66 : .72;
    if (front) { if (z > .58 && z < .94 && abs(y - low - .08) < .10) { base = vec3(.42, .44, .46); glow = vec3(1., .95, .85) * mix(1.7, .10, uDay); } else if (z < .52 && y > low - .16 && y < low + .10) { base = vec3(.012); dull = 1.; } }
    else { float lamp = kind == ${CAR} ? H.x * .80 : kind == ${VAN} ? 1.05 : .92; if (z > .66 && z < .97 && abs(y - lamp) < .12) { base = vec3(.16, .012, .012); glow = vec3(1., .03, .02) * (mix(.55, .02, uDay) + vBrakes * mix(1.4, .9, uDay)); } else if (z < .16 && abs(y - lamp + .12) < .07) base = vec3(.45, .40, .26); }
    if ((kind == ${TRUCK} || kind == ${BUS}) && front && y > 1.22 && y < H.z - .10 && z < .88) glass = 1.; if (kind == ${BUS} && n == ${NAMES.indexOf('bus')} && glass < .5 && y > .52) base = vec3(.035, .085, .26);
  } else if (part == ${CABIN}) {
    float a = mix(A.x, A.y, t), b = mix(A.w, A.z, t), post = .055 / B.x;
    if (kind == ${CAR} || kind == ${BED}) { if (t > .05 && t < .88 && x > a + post * 1.6 && x < b - post && abs(x + .055) > post * .7) glass = 1.; }
    else if (kind == ${VAN}) { if (t > .04 && t < .58 && x < b - post && x > A.z - .02) glass = 1.; }
    else if (kind == ${BUS}) { float w = fract((x + .5) * B.x / 1.62); if (t > .03 && t < .70 && w > .05 && x < b - .01 && x > -.47) glass = 1.; else if (n == ${NAMES.indexOf('bus')}) base = t > .74 ? vec3(.70, .72, .74) : vec3(.035, .085, .26); }
    else if (kind == ${RIDER}) { base = t > .70 ? tone : .02 + .05 * cos(6.283 * (fract(vNumber * .173) + vec3(0., .33, .67))) + .03; dull = 1.; }
    else base *= .96;
  } else if (part == ${GLAZED}) {
    bool front = x > (A.x + A.w) * .5; if (kind == ${CAR} || kind == ${BED} || kind == ${BUS} && front && n != ${NAMES.indexOf('bus')}) glass = step(z, .90) * step(.05, t) * step(t, .90); else if (kind == ${VAN} && front) glass = step(z, .90) * step(t, .70); else if (n == ${NAMES.indexOf('bus')}) glass = step(z, .92) * step(t, front ? .66 : .0); if (kind == ${RIDER}) { base = vec3(.02); dull = 1.; } if (n == ${NAMES.indexOf('bus')} && glass < .5) { base = vec3(.035, .085, .26); if (front && t > .70 && t < .88 && z < .7) { base = vec3(.004); glow = vec3(1., .52, .06) * .28; } }
  } else if (part == ${ROOF}) { if (n == ${NAMES.indexOf('bus')}) { base = vec3(.70, .72, .74); if (abs(x + .30) < .07 && z < .55 || abs(x - .16) < .05 && z < .55) base *= .55; } }
  else if (part == ${LID}) { if (kind == ${BED} && x < 0.) { base = z < .88 ? vec3(.02) : tone; dull = 1.; } else if (kind == ${RIDER}) { base = x < 0. ? vec3(.02) : tone; } }
  else if (W.w < 1.5) { base = vec3(.80, .74, .55); glow = base * night * .7; } else { base = vAt.z > 0. ? vec3(.30, .012, .012) : vec3(.012, .03, .34); }
  float cosine = max(-dot(face, ray), 0.), edge = pow(1. - cosine, 5.), pale = dot(tone, vec3(.33)), shine = glass > .5 ? 1. : 1. - dull * .85, mirror = glass > .5 ? .085 : .05 + .05 * (1. - pale); if (glass > .5) { base = vec3(.011, .012, .014); glow *= 0.; } else if (dull < .5) base *= mix(1.12, .72, sqrt(1. - cosine) * (1. - pale));
  if (glass < .5) base = mix(base, vec3(.115, .105, .092), smoothstep(.75, .12, y) * (.25 + .75 * fract(vNumber * .619)) * .36); diffuseColor.rgb = base * mix(vec3(.17, .20, .28), vec3(1.), uDay); diffuseColor.a = vTone.a;`;
const LAST = `if (night > 0.) glow += base * vec3(1., .66, .34) * night * (.045 + .15 * max(face.y, 0.));
  outgoingLight = mix(outgoingLight, reflected(reflect(ray, face), .12), clamp((mirror + (1. - mirror) * edge * .92) * shine, 0., 1.) * (glass > .5 ? .9 : .5)) + glow;
  #include <opaque_fragment>`;

function material(m, uniforms, place, tables) {
  m.customProgramCacheKey = () => 'simple car' + (place ? 1 : 0) + m.type; const cast = m.isMeshDepthMaterial;
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms, tables); s.vertexShader = s.vertexShader.replace('#include <common>', `${VERTEX}\n${place ? place.simple : 'attribute vec4 spot;'}`).replace('#include <begin_vertex>', `${place ? place.go : ''} ${PUT} vec3 transformed = vec3(own.x * c_ + own.z * s_ + spot.x, own.y, own.z * c_ - own.x * s_ + spot.y);
      vTone = tone; vPart = part; vWho = who; vRound = (modelMatrix * vec4(transformed, 1.)).xyz; ${place ? 'vBrakes = mix(mod(kin.x, 2.), kin.y, uPart); vNumber = floor(kin.z / 256.);' : 'vBrakes = 0.; vNumber = spot.w;'}`); if (cast) return;
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${TABLE} ${OUT} uniform float uDay; vec3 reflected(vec3 r, float rough);`).replace('#include <color_fragment>', PAINT).replace('#include <opaque_fragment>', LAST);
  }; return m;
}

/** The list of such cars. `place` as in cars.js: how those that move find their place; without it they stand where their `spot` says. */
export class Simple {
  constructor(uniforms, place, solid, most) {
    const v = f => ({ value: NAMES.map(n => new THREE.Vector4(...f(n, of(n)))) }), tables = { uAlong: v((n, f) => f.slice(0, 4)), uHigh: v((n, f) => f.slice(4, 8)), uBuild: v((n, f) => [MODELS[n].size[0], MODELS[n].size[1], f[8], f[9]]), uWheel: v(n => { const m = MODELS[n]; return [m.axles[0] / m.size[0], m.axles[1] / m.size[0], m.r, n in HATS ? n === 'police' ? 2 : 1 : 0]; }) };
    const g = new THREE.InstancedBufferGeometry(), [P, K, I] = shape(), lists = this.lists = {}, add = (name, array, size, unit) => { const a = lists[name] = new THREE.InstancedBufferAttribute(array, size, unit); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); }; g.setAttribute('position', once(new THREE.BufferAttribute(P, 3))); g.setAttribute('part', once(new THREE.BufferAttribute(K, 1))); g.setIndex(once(new THREE.BufferAttribute(I, 1))); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 9);
    if (place) { const p = lists.places = new THREE.InstancedInterleavedBuffer(new Float32Array(most * 16), 16).setUsage(THREE.DynamicDrawUsage); for (let k = 0; k < 4; k++) g.setAttribute('a' + k, new THREE.InterleavedBufferAttribute(p, 4, k * 4)); add('kin', new Float32Array(most * 4), 4); } else add('spot', new Float32Array(most * 4), 4); add('tone', new Uint8Array(most * 4), 4, true); add('who', new Float32Array(most), 1); g.instanceCount = 0;
    const m = this.mesh = new THREE.Mesh(g, material(new THREE.MeshLambertMaterial({ ...solid, flatShading: true }), uniforms, place, tables)); m.customDepthMaterial = material(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), uniforms, place, tables); m.frustumCulled = m.visible = false; m.castShadow = m.receiveShadow = true; m.onBeforeShadow = () => { g.instanceCount = min(this.n, this.lit); }; m.onAfterShadow = () => { g.instanceCount = this.n; }; this.most = most; this.start(); this.faces = I.length / 3;
  }
  start() { this.n = 0; this.lit = 1e9; }
  /** Those that come after this throw no shadow. */
  dark() { this.lit = this.n; }
  /** Puts a car in; false when the list is full. */
  add(model, write) { if (this.n >= this.most) return false; this.lists.who.array[this.n] = model; write(this.lists, this.n++); return true; }
  end(ox, oz, shade) {
    const { mesh: m, n, lists } = this; m.visible = n > 0; m.castShadow = shade; m.geometry.instanceCount = n; m.position.set(ox, -SUNK, oz); if (n) for (const [k, a] of Object.entries(lists)) { a.clearUpdateRanges(); a.addUpdateRange(0, n * (k === 'places' ? 16 : k === 'who' ? 1 : 4)); a.needsUpdate = true; } return n * this.faces;
  }
}
