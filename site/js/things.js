// What stands in the street: lamps, signals, hydrants, baskets, shelters, kiosks, benches, mailboxes, parked cars, subway stairs, newsstands, bikes, meters, food carts, trash and so on.
// Data: site/data/o/, made by tools/things/pack.py and more.mjs, which describe it, and records.json, what the city's lists have besides (tools/things/records.mjs, computers only). Shapes: thing-shapes.js and thing-models.js; what is printed on them: thing-prints.js; cars.js draws the parked cars.
//
// Only what is close to the camera is drawn. Each kind has a detailed shape for nearby and a cheap one further out (some a third, finest one for the last metres: BEST in thing-fine.js), and each of the two is drawn in one go,
// from a list of places that is written anew when the camera has moved a few metres. At night all lamps of a square are one more list, of light alone.
import { behind } from './hidden.js';
import * as THREE from 'three';
import { shared } from './railway.js';
import { unzip } from './shapes.js';
import { SUNK } from './street-shapes.js';
import { geometry, made } from './maker.js';
import { CROSS, KINDS, MADE } from './thing-shapes.js';
import * as M from './thing-models.js';
import { BEST, BINS, CROWD, DELIVERY, MOPED, RELAY, SCRAPS, PALLETS, WOOD, wired } from './thing-fine.js';
import { BAR, FOUNTAIN, PRESS, RESTROOM, TABLES, TALL, TALL_PLAIN } from './thing-records.js';
import { PRINTS, Prints } from './thing-prints.js';
import { Parked, SPOT } from './cars.js';

const LOW = 63;   // ten full turns added to its angle mark a thing that stands on the road
const isCar = kind => kind > 8 && kind < 14, HYDRANT = 2.5;   // metres; the law keeps 15 feet free on both sides of a hydrant, which fill() does, and hardly anybody parks right before one
const STREET = 6;   // metres: an eye lower than this sees the ground twenty times its height away and further so flat that the shadows of lamps, hydrants and bikes there are a pixel thin; only the nearer ones throw theirs then (at 2 m those within 40 m), which keeps some 200,000 triangles out of the two shadow maps of a street view
const AHEAD = 1, CELL = 2000, PATCH = 100, SIDE = CELL / PATCH, NEAR = 700, FAR = 4000, CYCLE = 66;   // metres: a square, a patch of it; how many of a kind fit in the two lists; seconds from green to green
//             lamp signal post hydrant basket shelter kiosk bench mailbox sedan suv van truck taxi entrance newsstand
const CLOSE = [115, 125, 125, 70, 70, 115, 95, 75, 75, 120, 120, 120, 125, 120, 115, 110, ...Array(21).fill(60)], REACH = [450, 450, 420, 200, 200, 400, 340, 230, 230, 430, 430, 450, 450, 430, 400, 420, ...Array(21).fill(150)];   // metres from the camera
const FOOT = [[0, 0], [.3, .3], [.2, .2], [.2, .2], [.3, .3], [.95, 2.3], [.5, .2], [.3, 1.1], [.3, .3], [2.42, .90], [2.33, .93], [2.9, .97], [3.5, 1.1], [2.42, .90], [0, 0], [1.0, 2.35], ...Array.from({ length: 21 }, () => [.3, .3])];   // half the length and width of the dark spot under each, and how far its middle is from the thing's own
for (const [kind, close, reach, ...foot] of [[M.TWIN, 90, 450, .3, .3], [M.CROOK, 90, 450, .25, .25], [M.DOCK, 30, 170, .3, .3], [M.SHARED, 20, 180, .62, .12, 1.055, 0], [M.PAY, 60, 260, .2, .3], [M.HOOP, 32, 130, 0, 0], [M.LOCKED, 22, 140, .58, .12, .515, .11], [M.METER, 45, 190, .15, .18], [M.ALARM, 45, 210, .2, .2], [M.PAPER, 45, 180, .2, .24], [M.BAGS, 38, 190, .42, .85], [M.CART, 60, 320, .5, 1.0], [M.FRUIT, 60, 320, .6, 1.3], [M.PLANTER, 34, 190, .4, .4], [M.BOLLARD, 35, 130, .1, .1], [M.WORKS, 45, 260, 0, 0], [M.STEAM, 60, 380, .3, .3], [M.SKIP, 60, 330, 2.7, 1.05], [M.ARCH, 32, 130, 0, 0], [M.PULL, 45, 210, .2, .2], [M.BOXES, 38, 190, .4, .9], [DELIVERY, 22, 140, .58, .12, .515, .11], [PALLETS, 40, 220, .6, 1.4], [BINS, 38, 190, .45, 1.1], [CROWD, 40, 220, .3, 2.4], [RELAY, 45, 180, .28, .3], [MOPED, 26, 150, .25, .95], [SCRAPS, 45, 200, .3, .34], [FOUNTAIN, 40, 200, .25, .35], [TALL, 90, 700, .45, .2], [TALL_PLAIN, 90, 700, .45, .2], [BAR, 40, 170, .1, .7], [TABLES, 50, 420, 1.2, 1.5], [RESTROOM, 30, 120, 0, 0], [PRESS, 45, 200, .33, .33], ...[0, 1, 2, 3].map(e => [WOOD + e, 115, 450, .3, .3])]) { CLOSE[kind] = close; REACH[kind] = reach; FOOT[kind] = foot; }
const LINES = ['#d5322c', '#1c8f43', '#a43a94', '#1f55a5', '#ee6a1e', '#69b43f', '#f2c40f', '#8a6338', '#8b8d8f', '#1c8f43'];
const pick = (list, seed) => { let r = (seed * 167 % 256 + .5) / 256; for (const [share, ...tones] of list) { if (r < share) return tones[seed % tones.length]; r -= share; } return list[0][1]; };
const PAINTS = { 4: s => ['#2f6349', '#26292b', '#83888a'][s % 3], 8: () => '#ffffff', 14: s => LINES[s % LINES.length],
  [M.SHARED]: s => s % 10 < 8 ? ['#14478a', '#184f94', '#113f7a'][s % 3] : '#c3c9cc', [M.LOCKED]: s => pick([[.34, '#1b1c1e', '#2a2c2f'], [.14, '#a7abae', '#d9dadb'], [.16, '#8e2320', '#a63a24'], [.14, '#234a7a', '#3d7d9c'], [.10, '#2c5a3c', '#7f9a4a'], [.12, '#d8842a', '#d9b72f']], s), [DELIVERY]: s => ['#1d1e20', '#2a2c2f', '#7a2420', '#243f66', '#3a3d40', '#c8ccce'][s % 6], [MOPED]: s => ['#1d1e20', '#c8ccce', '#8e2320', '#234a7a', '#2a2c2f', '#d9dadb', '#d8842a', '#2c5a3c'][s % 8], [PALLETS]: s => ['#b08a5a', '#d9dcdc', '#c9cdd0', '#a57f52', '#3f6f9a', '#b9936a', '#2f3133', '#c8b48a'][s % 8], [M.PAPER]: s => ['#b8262a', '#1f4f9a', '#d9902a', '#2b7a44', '#1d1f22', '#d8d5ca', '#6a3a86', '#e0c02a'][s % 8], [M.CART]: s => ['#1f58a8', '#c9302a', '#2c7a45', '#e3b321'][s % 4], [M.FRUIT]: s => ['#2f7d4a', '#c9302a', '#1f58a8', '#d9772a'][s % 4],
  [TABLES]: s => ['#2f5d3f', '#b8362c', '#e9e2cf', '#24446e', '#d6a23a', '#efeadc', '#7a2a33', '#3d4042'][s % 8], [M.PLANTER]: s => ['#d8584a', '#f0d04a', '#e9e4ee', '#b04a8e', '#e98a3a'][s % 5], [M.SKIP]: s => ['#2f5d3f', '#3a5a86', '#8a3a2a', '#6a6d6c', '#b98a2a'][s % 5] };
const chance = (x, y) => { const v = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - Math.floor(v); };
export const tones = new Uint8Array(KINDS.length * 768).fill(255); for (const [kind, of] of Object.entries(PAINTS)) for (let s = 0; s < 256; s++) { const c = new THREE.Color(of(s)).convertLinearToSRGB(); tones.set([c.r, c.g, c.b].map(v => Math.round(v * 255)), kind * 768 + s * 3); }

export const PLACE = `attribute vec4 tint, spot, tone; varying vec4 vTint, vTone, vOwn; varying vec3 vRay; uniform float uNow;
  vec3 turned(vec3 p) { float c = cos(spot.z), s = sin(spot.z); return vec3(p.x * c + p.z * s, p.y, p.z * c - p.x * s); }
  /** Is this light on? The first bit of a crossing's number says which of its two streets the signal is for, the others when its turn begins. */
  float lit(float made, float seed) {
    bool across = made > 31.5; made = mod(made, 32.); float way = floor(seed / 128.), start = mod(seed, 128.) / 128., t = fract(uNow + start + .5 * abs(way - (across ? 1. : 0.))) * ${CYCLE}.;
    return made < 4.5 ? step(31., t) : made < 5.5 ? step(28., t) * step(t, 31.) : made < 6.5 ? step(t, 28.) : made < 7.5 ? step(14., t) * max(step(28., t), step(.5, fract(t))) : step(t, 14.); }`;
const LIGHT = `#ifdef PRINTED
  ${PRINTS}
  #endif
  varying vec4 vTint, vTone, vOwn; varying vec3 vRay; uniform float uDay; uniform vec3 uHaze, uSkyTop;
  float mark(float a, float b, float x, float w) { return smoothstep(a - w, a + w, x) - smoothstep(b - w, b + w, x); }
  vec3 reflected(vec3 r, float rough);   // see light.js
  vec3 sky(vec3 r) { return reflected(r, 0.); }
  /** A made-up poster without words. */
  vec3 poster(vec2 p, float seed, float w) { vec4 h = fract(sin(seed * vec4(12.99, 78.23, 37.72, 93.98) + 1.) * 43758.55); vec3 a = mix(vec3(.42), .5 + .5 * cos(6.283 * (h.x + vec3(0., .33, .67))), .62), b = mix(vec3(.55, .52, .47), .5 + .5 * cos(6.283 * (h.y + vec3(.1, .4, .75))), .45);
    vec3 c = mix(a, b, smoothstep(.4, 2.3, p.y + p.x * .5)) * .8; w = max(w, .004); float d = length(p - vec2(h.z * .3 - .15, 1.35 + h.w * .3)); c = mix(c, h.w > .5 ? vec3(.93, .91, .85) : b * .3, 1. - smoothstep(.27 - w, .27 + w, d)); c = mix(c, a * a * .6, mark(.13, .20, d, w) * step(.4, h.x));
    return mix(c, vec3(.92), (mark(.62, .68, p.y, w) * step(abs(p.x), .36) + mark(.52, .55, p.y, w) * step(abs(p.x), .24)) * .85); }
  /** Looking down the stairs through a flat hole: the steps, and the tiled walls beside them. */
  vec3 stairs(vec3 p, vec3 v, float fine) {
    const float W = .92, L = 4.6, FALL = .60; vec3 d = normalize(v); d.y = min(d.y, -.02); float s = FALL * p.x / (d.y - FALL * d.x), side = ((d.z > 0. ? W : -W) - p.z) / (abs(d.z) < 1e-4 ? 1e-4 : d.z), end = d.x < -1e-4 ? (-L - p.x) / d.x : 1e4; if (s < 0.) s = 1e4;
    float t = min(s, min(side, end)); vec3 q = p + d * t; float deep = -q.y, dim = exp(-deep * .62), n = -q.x / .29, f = fract(n), w = clamp(fine * 2.4, .02, .5); vec3 c;
    if (s <= min(side, end)) c = mix(mix(vec3(.30, .295, .28), vec3(.62, .52, .16), 1. - smoothstep(.16, .16 + w, f)), vec3(.075), smoothstep(.62 - w, .62 + w, f)) * step(n, 15.4); else if (side <= end) c = mix(vec3(.55, .54, .48), vec3(.16, .17, .16), mark(.72, .77, q.y - FALL * q.x, .01)) * .55; else c = vec3(.03);
    return c * (mix(.10, dim, uDay) + (1. - uDay) * smoothstep(.2, 2.4, deep) * vec3(.62, .56, .42)); }`;

/** Marks out a material that draws a kind of thing wherever the list says. */
export function placed(m, uniforms) {
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms); const own = m.isMeshDepthMaterial;
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${PLACE}`).replace('#include <beginnormal_vertex>', 'vec3 objectNormal = turned(normal);')
      .replace('#include <begin_vertex>', `float made = floor(tint.a * 255. + .5); vec3 transformed = turned(position) + vec3(spot.x, 0., spot.y); if (spot.z > ${LOW - 9}.) transformed.y -= ${SUNK}; if (made == ${MADE.EXTRA}. && spot.w > .5) transformed = vec3(spot.x, 0., spot.y);
        ${own ? `if (made == ${MADE.CLEAR}.) transformed = vec3(spot.x, 0., spot.y);` : `bool light = mod(made, 32.) > 3.5 && mod(made, 32.) < 8.5; vTint = vec4(tint.rgb, made); vTone = tone; vOwn = vec4(position, light ? lit(made, spot.w) : spot.w); vec3 eye = cameraPosition - modelMatrix[3].xyz - vec3(spot.x, 0., spot.y); float c = cos(spot.z), n = sin(spot.z); vRay = position - vec3(eye.x * c - eye.z * n, eye.y, eye.z * c + eye.x * n);`}`);
    if (own) { s.vertexShader = s.vertexShader.replace('#include <beginnormal_vertex>', ''); return; }
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${LIGHT}`).replace('#include <color_fragment>', `
        int made = int(mod(vTint.a + .5, 32.)); vec3 base = pow(vTint.rgb, vec3(2.2)), glow = vec3(0.); float shine = 0., clear = 1., night = 1. - uDay; vec3 ddx = dFdx(vOwn.xyz), ddy = dFdy(vOwn.xyz), way = cross(ddx, ddy); float fine = length(abs(ddx) + abs(ddy)) * .7;   // metres to a pixel
        if (made == ${MADE.PAINT} || made == ${MADE.COAT}) { base *= pow(vTone.rgb, vec3(2.2)); shine = made == ${MADE.COAT} ? .13 : .55; }   /* COAT: a dull coat in the thing's own tone, as on a bike for rent */
        else if (made == ${MADE.GLASS}) shine = 1.;
        else if (made == ${MADE.METAL}) shine = .30;
        else if (made == ${MADE.CHROME}) { shine = 1.; base *= .55; }
        else if (made == ${MADE.RUBBER}) shine = .12;
        else if (made == ${MADE.LAMP}) glow = vec3(1.5, 1.22, .82) * night;
        else if (made <= ${MADE.WALK} && made >= ${MADE.RED}) { vec3 c = made == ${MADE.RED} ? vec3(1., .035, .02) : made == ${MADE.AMBER} ? vec3(1., .46, .02) : made == ${MADE.GREEN} ? vec3(.02, .86, .46) : made == ${MADE.HAND} ? vec3(1., .22, .02) : vec3(.86, .92, 1.); base = c * .06 + .012; glow = c * vOwn.w * mix(1.35, 1.0, uDay); }
        else if (made == ${MADE.SCREEN}) { bool back = abs(way.x) > abs(way.z); vec3 c = poster(vec2(back ? abs(vOwn.z) - .85 : vOwn.x, vOwn.y), floor(vOwn.w + .5) + (back ? 3. + step(0., vOwn.z) : step(0., way.z) * 7.), fine); base = c * .6; glow = c * mix(1.05, .22, uDay); shine = .25; }
        #ifdef PRINTED
          else if (made == ${MADE.PRINT}) base = printed(vTint.rgb, vOwn.w);
          else if (made == ${MADE.LIT}) { base = printed(vTint.rgb, vOwn.w); glow = base * mix(1.15, .30, uDay); base *= .6; shine = .25; }
        #endif
        else if (made == ${MADE.STAIRS}) { base = vec3(0.); glow = stairs(vOwn.xyz, vRay, fine); }
        else if (made == ${MADE.GLOBE}) { glow = base * mix(1.3, .12, uDay); shine = .3; }
        else if (made == ${MADE.CLEAR}) { clear = .34; shine = .9; }
        else if (made == ${MADE.SIGN}) glow = base * (vTint.a > 31.5 ? vec3(1., .86, .62) * 1.1 : vec3(1., .82, .5) * 1.25) * night;
        else if (made == ${MADE.LENS}) shine = .8; else if (made == ${MADE.TAIL}) shine = .6; else if (made == ${MADE.EXTRA}) shine = .3;
        if (fine < .02 && (made == ${MADE.MATT} || made == ${MADE.PAINT} || made == ${MADE.COAT} || made == ${MADE.METAL} || made == ${MADE.RUBBER})) {   // from close by nothing in a street is clean: dust low down, blotches, streaks that run down, all very faint
          float near = 1. - smoothstep(.008, .02, fine), low = 1. - smoothstep(.0, .42, vOwn.y); vec3 q = vOwn.xyz * 7. + vOwn.w; vec3 f = fract(q), i = floor(q); f = f * f * (3. - 2. * f);
          #define H(p) fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453)
          float blot = mix(mix(mix(H(i), H(i + vec3(1., 0., 0.)), f.x), mix(H(i + vec3(0., 1., 0.)), H(i + vec3(1., 1., 0.)), f.x), f.y), mix(mix(H(i + vec3(0., 0., 1.)), H(i + vec3(1., 0., 1.)), f.x), mix(H(i + vec3(0., 1., 1.)), H(i + vec3(1., 1., 1.)), f.x), f.y), f.z);
          vec2 s = vec2((vOwn.x + vOwn.z) * 46., vOwn.y * 3.) + vOwn.w; vec2 sf = fract(s), si = floor(s); sf = sf * sf * (3. - 2. * sf); float run = mix(mix(H(vec3(si, 1.)), H(vec3(si + vec2(1., 0.), 1.)), sf.x), mix(H(vec3(si + vec2(0., 1.), 1.)), H(vec3(si + vec2(1., 1.), 1.)), sf.x), sf.y);
          float worn = made == ${MADE.MATT} ? .6 : 1.; base *= 1. - near * worn * (.20 * (blot - .5) + .14 * smoothstep(.55, .95, run) * step(abs(way.y), .8 * length(way))); base = mix(base, vec3(.19, .175, .155) * (.6 + .5 * blot), near * low * low * .42);
          if (made != ${MADE.MATT}) shine *= 1. - near * .5 * blot; }
        diffuseColor.rgb = base * mix(vec3(.17, .20, .28), vec3(1.), uDay); diffuseColor.a = clear * vTone.a;`)
      .replace('#include <opaque_fragment>', `
        if (night > 0.) glow += base * vec3(1., .66, .34) * night * (.045 + .15 * max(dot(normal, vec3(viewMatrix[1])), 0.));   // what the street's lamps give, from above
        if (shine > 0.) { vec3 v = normalize((vec4(-vViewPosition, 0.) * viewMatrix).xyz), n = normalize((vec4(normal, 0.) * viewMatrix).xyz), r = reflect(v, n); float edge = pow(1. - max(dot(-v, n), 0.), 4.), open = clamp(dot(reflectedLight.directDiffuse, vec3(1.)) / max(dot(diffuseColor.rgb, vec3(.6)), .004), 0., 1.);
          outgoingLight = mix(outgoingLight, sky(r), clamp(shine * (made == ${MADE.GLASS} ? .10 : made == ${MADE.CHROME} ? .46 : .06) + shine * .60 * edge, 0., 1.));
          #if NUM_DIR_LIGHTS > 0
            outgoingLight += shine * open * uDay * vec3(1., .94, .84) * (1.5 * pow(max(dot(reflect(-directionalLights[0].direction, normal), normalize(vViewPosition)), 0.), 90.));
          #endif
        }
        outgoingLight += glow;
        #include <opaque_fragment>`);
  }; return m;
}

let room = { rows: new Float64Array(16384 * 5), before: new Int32Array(16384) };   // fill() sorts every square in here, because lists that grow leave a phone tens of megabytes to clear away
/** One record of more.mjs may stand for many things: a row of docks with bikes in some of them, racks, newspaper boxes. How many bikes there are, and their colours, is made up. */
function unpack(kind, x, y, turn, v, zone, put, keep) {
  const tx = -Math.sin(turn), ty = Math.cos(turn), road = v > 127 && (kind === M.DOCK || kind === M.HOOP) ? LOW - .1681469 : 0, at = (s, out = 0) => [x + tx * s + Math.cos(turn) * out, y + ty * s + Math.sin(turn) * out], luck = (s, k = 0) => chance(x + s * 3.1 + k * 17, y - s * 1.7);
  if (kind === M.DOCK) { const n = v & 127, full = .25 + .6 * luck(0, 1); for (let i = 0; i < n; i++) { const s = (i - (n - 1) / 2) * .72, p = at(s); put(M.DOCK, ...p, turn + road, 0); if (luck(i) < full) put(M.SHARED, ...p, turn + road + (luck(i, 2) - .5) * .05, Math.floor(luck(i, 3) * 256)); if (road && i % 3 === 1) keep(...at(s, 1), 3.6); } put(M.PAY, ...at(-(n + 1.4) / 2 * .72 - .3, -.05), turn + road, 0); return; }
  if (kind === M.HOOP) { const n = v & 15, what = v & 16 ? M.ARCH : M.HOOP, along = n < 2 && !road; for (let i = 0; i < n; i++) { const s = (i - (n - 1) / 2) * (road ? 1.5 : 1.05), p = at(s), way = turn + (along ? Math.PI / 2 : 0); put(what, ...p, way + road, 0); if (luck(i) < (zone & 4 ? .55 : .32)) put(zone & 4 && luck(i, 5) < .3 ? DELIVERY : M.LOCKED, ...p, way + road + (luck(i, 2) < .5 ? Math.PI : 0) + (luck(i, 4) - .5) * .16, -1); if (road) keep(...p, 3.8); } return; }
  if (kind === M.PAPER) { for (let i = 0; i < v; i++) put(kind, ...at((i - (v - 1) / 2) * .52, (luck(i) - .5) * .08), turn + (luck(i, 1) - .5) * .12, Math.floor(luck(i, 2) * 256)); return; }
  if (kind === TABLES) { const tone = Math.floor(luck(0) * 256); for (let i = 0; i < v; i++) { const p = at((i - (v - 1) / 2) * 3); put(kind, ...p, turn + LOW - .1681469, tone); keep(...p, 4.1); } return; }   // one restaurant, one colour of parasol (made up)
  put(kind === M.ALARM && v ? M.PULL : kind, x, y, turn, v);
}

export class Things {
  constructor(base, small) {
    this.base = base; this.small = small; this.object = new THREE.Group(); this.object.visible = false; this.cells = new Map(); this.packs = new Map(); this.extra = new Map(); this.most = 1;   // `most`: how much of the usual distance to use, 1 to 0
    this.budget = small ? 110000 : 240000; this.prints = new Prints(small); this.fit = 1; this.now = { value: 0 }; this.kinds = []; this.wanted = []; this.lights = new THREE.Group(); this.object.add(this.lights); const uniforms = { uDay: shared.uDay, uHaze: shared.uHaze, uSkyTop: shared.uSkyTop, uNow: this.now };
    // Glass and things fading out cover only some of each pixel's samples, so nothing needs sorting. The canvas itself stays solid, as with the walls.
    this.material = placed(new THREE.MeshLambertMaterial({ alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }), { ...uniforms, uPrints: { value: this.prints.texture } }); this.material.defines = { PRINTED: 1 }; this.cast = placed(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), uniforms);
    this.dark(uniforms); this.shine(uniforms); this.cars = new Parked(this, uniforms); this.object.add(this.cars.object);
    // The camera is first met while drawing (see dark()). From then on the lists are checked before each frame.
    this.eye = null; this.was = { x: 1e9, y: 0, z: 0, way: new THREE.Vector3() }; const move = this.object.updateMatrixWorld; this.object.updateMatrixWorld = force => { if (this.eye && this.object.visible) this.place(); move.call(this.object, force); };
  }
  /** Has the two shapes of a kind made when the first of them comes into view. */
  kind(q) { return this.wanted[q] ||= Promise.all([made('thing', q, false), made('thing', q, true), BEST[q] && made('thing', q, 2)]).then(s => this.show(q, ...s)).catch(e => { console.warn(`No ${KINDS[q].name}`, e); }); }
  show(q, rough, fine, best) {
    const make = (s, most, as) => {   // `as`: a mesh of the same shape. Its buffers are used again, not made anew: maker.js empties the numbers of a shape once the graphics card has them, so a second set would come out empty
      const g = as ? new THREE.InstancedBufferGeometry() : geometry(s, new THREE.InstancedBufferGeometry()); if (as) { for (const [k, a] of Object.entries(as.geometry.attributes)) if (!a.isInstancedBufferAttribute) g.setAttribute(k, a); g.setIndex(as.geometry.index); g.boundingSphere = as.geometry.boundingSphere; } g.attributes.tint.normalized = true;
      for (const [name, List, unit] of [['spot', Float32Array, false], ['tone', Uint8Array, true]]) { const a = new THREE.InstancedBufferAttribute(new List(most * 4), 4, unit); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); }
      g.instanceCount = 0; const m = new THREE.Mesh(g, this.material); m.frustumCulled = m.visible = false; m.receiveShadow = !this.small; this.object.add(m); return Object.assign(m, { faces: s.index.count / 3, n: 0, most });
    }, far = make(rough, FAR), k = this.kinds[q] = { near: make(fine, NEAR), far, best: best ? make(best, 96) : null, cast: make(rough, NEAR + 96, far) }; k.far.customDepthMaterial = k.cast.customDepthMaterial = this.cast; k.far.castShadow = k.cast.castShadow = true;
    k.cast.onBeforeShadow = () => k.cast.geometry.instanceCount = k.cast.n; k.cast.onAfterShadow = () => k.cast.geometry.instanceCount = 0;   // the shadow of a near thing is that of its cheap shape: a list of its own that only the shadow maps draw. From street level it is the only one, see place()
    this.was.x = 1e9;   // write the lists again, now with these
  }
  /** The soft dark spot under a thing, where the sky does not reach. */
  dark(uniforms) {
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 1, 1, 0, 1, 1, 0, -1, -1, 0, -1], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); const a = new THREE.InstancedBufferAttribute(new Float32Array(2000 * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute('spot', a); g.instanceCount = 0;
    const m = this.under = new THREE.Mesh(g, new THREE.ShaderMaterial({ ...SPOT, uniforms: { ...uniforms, uFoot: { value: FOOT.map(([l, w, x = 0, z = 0]) => new THREE.Vector4(l, w, x, z)) } },
      vertexShader: `attribute vec4 spot; uniform vec4 uFoot[${FOOT.length}]; varying vec2 vAt, vHalf; varying float vFade; void main() { int kind = int(mod(spot.w, 64.)); vFade = floor(spot.w / 64.) / 15.; vec4 foot = uFoot[kind]; vHalf = foot.xy; vAt = position.xz * (vHalf + .45); vec2 at = vAt + foot.zw; float c = cos(spot.z), s = sin(spot.z); gl_Position = projectionMatrix * modelViewMatrix * vec4(at.x * c + at.y * s + spot.x, spot.z > ${LOW - 9}. ? ${.035 - SUNK} : .035, at.y * c - at.x * s + spot.y, 1.); }`,
      fragmentShader: `varying vec2 vAt, vHalf; varying float vFade; void main() { float e = length(max(abs(vAt) - vHalf + .12, 0.)), dark = mix(.52, .50, smoothstep(.6, 1.2, max(vHalf.x, vHalf.y))) * exp(-e * e * 60.) + .26 * (1. - smoothstep(0., .55, e));
        if (vHalf.y < .125 && vHalf.x > .5) { vec2 p = vec2(abs(vAt.x) - .53, vAt.y); dark = max(.94 * exp(-dot(p * p, vec2(24., 90.))), .42 * exp(-vAt.y * vAt.y * 12.) * (1. - smoothstep(.5, 1.05, abs(vAt.x)))); }   // a bike: where its two tyres stand, and a little under the frame
        gl_FragColor = vec4(vec3(.12), vFade * dark); }` })); m.frustumCulled = false; m.renderOrder = 3.5; m.onBeforeRender = (r, s, camera) => { this.eye = camera; }; this.object.add(m);
  }
  /** Take the glows of a square away, but not the corners that all squares share: with them the glows of the others would go out too. */
  unlight(c) { if (!c.glow) return; const g = c.glow.geometry; this.lights.remove(c.glow); c.glow = null; g.deleteAttribute('position'); g.setIndex(null); g.dispose(); }
  /** Light at night: a pool on the ground under each lamp, and a glow round lamps and signals. */
  shine(uniforms) {
    const g = this.glow = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([[-1, 0, 0], [0, 1, .25], [-1, 1, 1], [-1, 1, 2]].flatMap(([a, b, k]) => [a, -1, k, b, -1, k, b, 1, k, a, 1, k]), 3)); g.setIndex([0, 1, 2, 3].flatMap(k => [0, 1, 2, 0, 2, 3].map(v => v + k * 4)));
    this.gleam = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: { ...uniforms, uFar: { value: 1 }, uLevel: shared.uLevel },
      vertexShader: `${PLACE.replace('tint, spot, tone', 'spot').replace('varying vec4 vTint, vTone, vOwn; varying vec3 vRay;', '')} uniform float uFar, uDay, uLevel; varying vec2 vAt; varying vec4 vLight; void main() {
        float kind = floor(spot.w / 256.), seed = mod(spot.w, 256.), part = position.z, big = 0.; vec3 mid = vec3(0.), colour = vec3(1., .74, .42); vec2 at2 = position.xy; bool pool = part < .5; vec3 at = (modelMatrix * vec4(spot.x, 0., spot.y, 1.)).xyz; float far = distance(at, cameraPosition), strong = 1.; vec3 front = vec3(1., 0., 0.);
        if (kind > 15.5) { bool two = kind < 16.5; if (pool) { mid = vec3(two ? 0. : 1.48, .05, 0.); big = two ? 12. : 10.; strong = .62; } else if (part < 1.5 || two) { mid = two ? vec3(part < 1.5 ? 1.45 : -1.45, 6.42, 0.) : vec3(1.48, 6.2, 0.); big = max(1.5, far * .008); strong = .55; } }
        else if (kind < .5) { if (pool) { mid = vec3(3.1, .05, 0.); big = 14.; strong = .66; } else if (part < 1.5) { mid = vec3(2.38, 8.86, 0.); big = max(1.25, far * .008); strong = .62; } }
        else if (kind < 2.5) { if (!pool) { bool two = part > 1.5; float cross_ = kind > 1.5 && two ? ${CROSS}. : 0., r = lit(${MADE.RED}. + cross_, seed), a = lit(${MADE.AMBER}. + cross_, seed); float up = .345 * (r > .5 ? 1. : a > .5 ? 0. : -1.); colour = r > .5 ? vec3(1., .07, .04) : a > .5 ? vec3(1., .5, .05) : vec3(.05, .9, .5);
          mid = kind < 1.5 ? (two ? vec3(.2, 5.17 + up, 3.1) : vec3(.2, 5.22 + up, 6.)) : two ? vec3(0., 3.42 + up, .42) : vec3(.42, 3.42 + up, 0.); if (cross_ > 0.) front = vec3(0., 0., 1.); big = max(.62, far * .006); strong = .62; } }
        else if (kind > 13.5 && kind < 14.5) { if (pool) { mid = vec3(-.4, .05, 0.); big = 4.; strong = .16; } else { mid = vec3(-.05, 2.47, part > 1.5 ? 1. : -1.); big = max(.75, far * .005); strong = .4; colour = vec3(.55, 1., .7); } }
        else if (pool) { mid = vec3(kind > 14.5 ? 1.6 : .2, .05, 0.); big = 5.; strong = .26; colour = vec3(1., .84, .62); }
        // The pool lies on the sidewalk up to the curb and lower down, on the road, beyond it, so that it does not shine on the wheels of cars.
        bool lamp = pool && (kind < .5 || kind > 15.5); if (pool && at2.x == 0.) at2.x = lamp ? (.55 - mid.x) / big : 1.; vAt = at2; vec3 p = at + turned(mid); if (pool) { p += turned(vec3(at2.x, 0., at2.y)) * big; if (lamp && part > .1) p.y -= ${SUNK}; } else { vec3 to = normalize(cameraPosition - p); if (kind > .5 && kind < 2.5) strong *= smoothstep(.0, .35, dot(turned(front), to)); if (kind < 2.5 || kind > 15.5) strong *= mix(1., (kind < .5 ? 1.25 : kind > 15.5 ? 1.5 : .62) / big, .7); vec3 side = normalize(cross(vec3(0., 1., 0.), to)); p += to * .5 + (side * position.x + cross(to, side) * position.y) * big; }
        vLight = vec4(colour, strong * (1. - uDay) * (1. - smoothstep(uFar * .7, uFar, far))); gl_Position = big * vLight.a > 0. && SHOWN ? projectionMatrix * viewMatrix * vec4(p, 1.) : vec4(2., 2., 2., 1.); if (pool) gl_Position.z = gl_Position.w * .999999; vLight.a *= pool ? 1. : -1.; }`,
      fragmentShader: `varying vec2 vAt; varying vec4 vLight; void main() { float d = length(vAt); if (d > 1.) discard; float a = vLight.a > 0. ? (1. - smoothstep(0., 1., d)) * (.55 + .45 * (1. - d)) : (1. - d) * (1. - d) * (.35 + .65 * (1. - d)); gl_FragColor = vec4(vLight.rgb * abs(vLight.a) * a, 1.); }` });
    // With hills (uLevel 0) the ground is a net with a picture of the flat world on it (hills.js), and a pool drawn the usual way would lie under it. So the pools get a material of their own, marked flat: hills.js paints it into that picture.
    const all = this.gleam.vertexShader; this.pools = this.gleam.clone(); this.pools.uniforms = this.gleam.uniforms; this.pools.flat = true; this.pools.vertexShader = '#define FLATLAND\n#define SHOWN (pool && uLevel < .5)\n' + all; this.gleam.vertexShader = '#define SHOWN (!pool || uLevel > .5)\n' + all;
  }

  /** Load the squares around (x, y), the place looked at from D metres away, and hide everything while `on` is false. `now` is a time in seconds, for the signals. */
  update(x, y, D, on, now) {
    this.now.value = now % CYCLE / CYCLE; this.object.visible = on && D < 3200; if (!this.object.visible) return; if (!this.files) { if (!this.asked) { this.asked = true; fetch(this.base + 'index.json').then(r => r.json()).then(v => { this.joined = v.joined || {}; this.files = new Set(v.o || []); }).catch(() => this.asked = false); } return; }
    // Shapes are needed round the camera, light at night also round the place looked at.
    const ms = performance.now(), dark = shared.uDay.value < .7, e = this.eye?.position, [u, v] = e ? [e.x, -e.z] : [x, y], near = e && e.y > 460 ? 0 : 480, reach = dark ? D * .7 + 700 : 0, gap = (i, j, x, y) => Math.hypot(Math.max(i * CELL - x, 0, x - (i + 1) * CELL), Math.max(j * CELL - y, 0, y - (j + 1) * CELL)); this.gleam.uniforms.uFar.value = (this.small ? 1300 : 2200) + D * .5;
    const lo = (a, b) => Math.floor(Math.min(a - near, b - reach) / CELL), hi = (a, b) => Math.floor(Math.max(a + near, b + reach) / CELL);
    for (let i = lo(u, x); i <= hi(u, x); i++) for (let j = lo(v, y); j <= hi(v, y); j++) {
      const k = i + '_' + j; if (!this.files.has(k) && !this.extra.has(k) || gap(i, j, u, v) >= near && gap(i, j, x, y) >= reach) continue;   // squares of the suburbs have no file, only what their streets worked out
      let c = this.cells.get(k); if (!c) this.cells.set(k, c = this.load(k, i, j)); c.used = ms; if (c.glow) { c.glow.visible = dark; c.glow.children[0].visible = shared.uLevel.value < .5; }
    }
    for (const [k, c] of this.cells) if (c.used < ms) { if (c.glow) c.glow.visible = false; if (this.cells.size > (this.small ? 2 : 16)) { this.cells.delete(k); c.dead = true; this.unlight(c); } }
  }
  load(k, i, j) {
    const c = { used: 0, i, j, n: 0 }; if (!this.files.has(k)) { c.bare = true;   /* a square of the suburbs, where suburb-streets.js sets wooden poles of its own */ Promise.resolve().then(() => { if (!c.dead) this.fill(c, new Uint8Array(0), this.extra.get(k)); }); return c; } const own = `o/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`, file = this.joined[own] || own; let p = this.packs.get(file); if (!p) { p = fetch(this.base + file).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }); p.catch(() => this.packs.delete(file)); this.packs.set(file, p); if (this.packs.size > 4) this.packs.delete(this.packs.keys().next().value); }
    p.then(all => Promise.all([...[k, k + 'n', k + 'z', k + 'd'].map(q => all[q] ? unzip(all[q]) : null), this.records().then(v => v[k] ? unzip(v[k]) : null)])).then(([b, names, zone, drive, added]) => { c.drive = drive; c.added = added; if (c.dead) return; c.names = names && JSON.parse(new TextDecoder().decode(names)); c.zone = zone; if (b || zone || added) this.fill(c, b || new Uint8Array(0), this.extra.get(k)); }).catch(() => this.cells.delete(k)); return c;
  }
  /** What the city's lists have besides, by square; without the file, and on phones, nothing. */
  records() { return this.asks ||= this.small ? Promise.resolve({}) : fetch(this.base + 'records.json').then(r => r.ok ? r.json() : {}).then(v => v.things || {}).catch(() => ({})); }
  /** Parked cars and lamps that streets.js worked out for a square: rows of kind, x, y, angle and variant, from the square's corner. */
  more(k, list) { this.extra.set(k, list); if (this.extra.size > 16) this.extra.delete(this.extra.keys().next().value); const c = this.cells.get(k); if (c?.bytes) this.fill(c, c.bytes, list); }
  /** Sort a square's records by patch, so that those near the camera are found at once. `more` are those of more(). */
  fill(c, b, more = []) {
    c.bytes = b; const stops = new Map(), lights = [], net = new Map(); let door = 0, n = 0, { rows, before } = room;   // the records are stored byte by byte
    const put = (kind, x, y, turn, v) => {   // `before`: the one put into the same 8 m before it
      if (n === before.length) { const old = room; rows = new Float64Array(n * 10); before = new Int32Array(n * 2); rows.set(old.rows); before.set(old.before); room = { rows, before }; }
      const at = Math.floor(x / 8) * 1000 + Math.floor(y / 8), o = n * 5; rows[o] = kind; rows[o + 1] = x; rows[o + 2] = y; rows[o + 3] = turn; rows[o + 4] = v; before[n] = net.get(at) ?? -1; net.set(at, n++);
    }, keep = (x, y, gap) => { const at = Math.floor(x / 50) * 1000 + Math.floor(y / 50); if (!stops.has(at)) stops.set(at, []); stops.get(at).push(x, y, gap); }, zone = (x, y) => c.zone ? c.zone[Math.floor(x / 50) * 40 + Math.floor(y / 50)] || 0 : 0;
    for (const b of [c.bytes, c.added]) if (b) for (let q = 0, own = b.length >> 3, two = (q, at) => (b[own * at + q] | b[own * at + own + q] << 8) / 65536 * CELL; q < own; q++) {
      const kind = b[q], x = two(q, 2), y = two(q, 4), turn = b[own * 6 + q] / 256 * 2 * Math.PI, v = b[own + q]; if (kind > 15) { unpack(kind, x, y, turn, v, zone(x, y), put, keep); continue; }
      put(kind === 13 && !(zone(x, y) & 8) && chance(x, y) * 1000 % 1 > .12 ? chance(x, y) * 100 % 1 < .5 ? 9 : 10 : kind, x, y, turn, isCar(kind) ? b[own * 7 + q] === 2 ? v : -1 : kind === 14 && c.names ? c.names[1][door++] : v); const gap = kind === 3 ? HYDRANT : kind === 5 ? 13 : 0; if (gap) keep(x, y, gap); if (kind === 3 && chance(x, y) < .35) for (const s of [-.8, .8]) put(M.BOLLARD, x - Math.sin(turn) * s, y + Math.cos(turn) * s, 0, 0); if (kind === 4 && chance(x, y) * 10 % 1 < .12) put(SCRAPS, x - Math.sin(turn) * .85, y + Math.cos(turn) * .85, turn, 0);   /* an orange food scrap bin beside one litter basket in eight (made up) */ if (kind === 8 && chance(x, y) * 10 % 1 < .3) put(RELAY, x - Math.sin(turn) * .68, y + Math.cos(turn) * .68, turn, 0);   /* a green relay box beside three mailboxes in ten (made up) */
    }
    const open = (x, y, r) => { for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (let t = net.get((Math.floor(x / 8) + i) * 1000 + Math.floor(y / 8) + j) ?? -1; t >= 0; t = before[t]) if (Math.hypot(rows[t * 5 + 1] - x, rows[t * 5 + 2] - y) < r) return false; return true; };
    const D = c.drive, drives = D ? D.length / 5 : 0; for (let q = 0; q < drives; q++) keep((D[q] | D[drives + q] << 8) / 65536 * CELL, (D[2 * drives + q] | D[3 * drives + q] << 8) / 65536 * CELL, -D[4 * drives + q] / 10);   // driveways, from tools/life/drives.py: less than 0, half as wide as they are
    for (let q = 0; q < more.length; q += 5) {   // nobody parks at a hydrant, a bus stop, a row of bikes or, but for a few, before a driveway
      const x = more[q + 1], y = more[q + 2], kind = more[q], turn = more[q + 3], z = zone(x, y), luck = chance(x, y); let free = true; if (isCar(kind)) for (let i = -1; i < 2 && free; i++) for (let j = -1; j < 2 && free; j++) { const l = stops.get((Math.floor(x / 50) + i) * 1000 + Math.floor(y / 50) + j); if (l) for (let t = 0; t < l.length; t += 3) { const dx = l[t] - x, dy = l[t + 1] - y, d = Math.hypot(dx, dy); const gap = l[t + 2]; if (d < gap || d < 11 && (gap === HYDRANT && luck > .03 || gap < 0 && luck < .95) && Math.abs(dx * Math.cos(turn) + dy * Math.sin(turn)) < (gap < 0 ? .2 - gap : 4.3) + (kind === 12 ? 3.6 : kind === 11 ? 2.9 : 2.4) && Math.abs(dy * Math.cos(turn) - dx * Math.sin(turn)) < 4) { free = false; break; } } }
      if (!free) continue; if (isCar(kind)) { const other = z & 8 && luck < .004 ? M.STEAM : luck < (z & 4 ? .014 : .006) ? M.WORKS : luck > (z & 16 ? .955 : .9965) ? M.SKIP : 0;   /* where goods are made and moved (16) a container stands at the curb far more often */ const cab = kind === 13 && !(z & 8) && luck * 1000 % 1 > .12 ? luck * 100 % 1 < .5 ? 9 : 10 : kind;   /* yellow cabs wait at curbs in Manhattan below 96th Street; elsewhere seven of eight parked ones are ordinary cars (made up, like all parked cars) */ put(other || cab, x, y, turn + (other ? LOW - .1681469 : 0), -1); continue; }
      let wood = -1; if (!c.bare && !(z & 15) && kind === 0 && ((turn % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI) < Math.PI && wired(c.i * CELL + x, c.j * CELL + y)) { let ends = 0; for (let o = 0; o < more.length; o += 5) if (more[o] === 0 && o !== q && Math.abs(Math.cos(more[o + 3] - turn)) > .97) { const dx = more[o + 1] - x, dy = more[o + 2] - y, s = -dx * Math.sin(turn) + dy * Math.cos(turn), off = Math.abs(dx * Math.cos(turn) + dy * Math.sin(turn)); if (Math.abs(s) > 15 && Math.abs(s) < 62 && off < 6) ends |= s > 0 ? AHEAD : 3 - AHEAD; } wood = WOOD + ends; }
      put(z & 2 ? M.TWIN : z & 1 ? M.CROOK : wood >= 0 ? wood : kind, x, y, turn, more[q + 4]);   // New Jersey's lamps hang on wooden poles with wires, on one side of a street
      // Made up: what else stands along the curb near a lamp.
      const beside = (what, s, off, r) => { const px = x - Math.sin(turn) * s - Math.cos(turn) * off, py = y + Math.cos(turn) * s - Math.sin(turn) * off; if (open(px, py, r)) put(what, px, py, turn + Math.PI, -1); }, side = luck < .5 ? 1 : -1; if (z & 16 && luck * 10 % 1 < .34) beside(PALLETS, side * 2.9, .78, 1.7); else if (z && luck * 10 % 1 < (z & 4 ? .42 : .22)) beside(M.BAGS, side * 2.3, .28, 1.3); else if (!(z & 6) && luck * 10 % 1 > .80) beside(BINS, side * 2.5, .34, 1.4);   /* wheeled bins where houses are small: outside the busy zones, at one lamp in five (made up) */ if (z && luck * 100 % 1 < (z & 4 ? .30 : .14)) beside(M.BOXES, -side * 2.4, .28, 1.3); else if (z && luck * 100 % 1 > (z & 4 ? .82 : .93)) beside(MOPED, -side * 1.5, .22, 1.2);   /* a parked moped at the curb, at about one lamp in six where it is busy (made up) */ if (z & 4 && luck * 1000 % 1 < .16) for (const s of [3.6, 5.0]) beside(M.PLANTER, side * s, .25, .9); else if (z & 4 && !(z & 1) && luck * 1000 % 1 > .90) beside(CROWD, -side * 5.2, .12, 2.5);   /* crowd barriers left along a busy curb, at one lamp in ten there, but not in a historic district of brownstones (made up) */
    }
    const patch = new Uint16Array(n), start = c.start = new Uint32Array(SIDE * SIDE + 1), side = v => Math.min(SIDE - 1, Math.max(0, Math.floor(v / PATCH))); c.n = n; c.spot = new Float32Array(n * 3); c.kind = new Uint8Array(n); c.seed = new Uint8Array(n);
    for (let q = 0; q < n; q++) { patch[q] = side(rows[q * 5 + 1]) * SIDE + side(rows[q * 5 + 2]); start[patch[q] + 1]++; } for (let q = 0; q < SIDE * SIDE; q++) start[q + 1] += start[q];
    const next = start.slice(); for (let q = 0; q < n; q++) {
      const t = next[patch[q]]++, kind = rows[q * 5], x = rows[q * 5 + 1], y = rows[q * 5 + 2], turn = rows[q * 5 + 3], variant = rows[q * 5 + 4], seed = c.seed[t] = variant < 0 ? Math.floor(x * 7.3) * 7 + Math.floor(y * 7.3) * 13 & 255 : variant;
      c.spot.set([x, -y, turn], t * 3); c.kind[t] = kind; if (kind < 3 || kind === 5 || kind > 13 && kind < 18 || kind >= WOOD && kind < WOOD + 4) lights.push(x, -y, turn, (kind >= WOOD ? 0 : kind) * 256 + seed);
    }
    this.unlight(c);
    if (lights.length) { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', this.glow.attributes.position); g.setIndex(this.glow.index); g.setAttribute('spot', new THREE.InstancedBufferAttribute(new Float32Array(lights), 4)); g.instanceCount = lights.length / 4; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(CELL / 2, 0, -CELL / 2), CELL * .75); const m = c.glow = new THREE.Mesh(g, this.gleam); m.position.set(c.i * CELL, 0, -c.j * CELL); m.renderOrder = 3; m.visible = shared.uDay.value < .7; const low = new THREE.Mesh(g, this.pools); low.renderOrder = 3; low.visible = shared.uLevel.value < .5; m.add(low); this.lights.add(m); }
    this.was.x = 1e9;
  }

  /** Write the lists of what the camera sees, if it has moved or turned enough to matter. */
  place() {
    const e = this.eye, p = e.position, w = this.was, way = this.way || (this.way = new THREE.Vector3()); e.getWorldDirection(way); if (Math.abs(p.x - w.x) + Math.abs(p.y - w.y) + Math.abs(p.z - w.z) < 3 && way.dot(w.way) > .9997 && w.fov === e.projectionMatrix.elements[0] && w.most === this.most) return;
    Object.assign(w, { x: p.x, y: p.y, z: p.z, fov: e.projectionMatrix.elements[0], most: this.most }); w.way.copy(way); this.seen ||= new THREE.Frustum(); this.seen.setFromProjectionMatrix((this.mix ||= new THREE.Matrix4()).multiplyMatrices(e.projectionMatrix, e.matrixWorldInverse));
    const ox = Math.round(p.x / 50) * 50, oz = Math.round(p.z / 50) * 50; for (let tries = 0; tries < 4; tries++) { const faces = this.list(p, ox, oz); this.faces = faces; if (faces > this.budget) this.fit = Math.max(.3, this.fit * Math.min(.92, Math.sqrt(this.budget / faces))); else { if (faces < this.budget * .7) this.fit = Math.min(1, this.fit * 1.06); break; } }
    this.cars.place(p, ox, oz, (x, z, r) => this.sees(this.seen.planes, x, z, r)); if (this.cars.fleet.missing) w.x = 1e9;   // some shapes are still to be built
    const send = (a, n) => { a.clearUpdateRanges(); a.addUpdateRange(0, n * a.itemSize); a.needsUpdate = true; };
    for (const [q, k] of this.kinds.entries()) if (k) for (const m of k.best ? [k.near, k.far, k.cast, k.best] : [k.near, k.far, k.cast]) { const n = m.n; m.visible = n > 0; m.position.set(ox, 0, oz); m.geometry.instanceCount = m === k.cast ? 0 : m.n; if (m === k.far) m.castShadow = p.y > STREET; if (n) { send(m.geometry.attributes.spot, n); send(m.geometry.attributes.tone, n); } }
    this.under.position.set(ox, 0, oz); this.under.geometry.instanceCount = this.spots; if (this.spots) send(this.under.geometry.attributes.spot, this.spots);
  }
  list(p, ox, oz) {
    const planes = this.seen.planes, scale = this.fit * this.most * (this.small ? .72 : 1), most = 450 * scale, high = p.y * p.y, late = this.late ||= new Float32Array(4000); let kept = 0, faces = 0; const shade = Math.max(30, p.y * 120 / STREET); this.spots = 0; this.prints.next(); for (const k of this.kinds) if (k) { k.near.n = k.far.n = k.cast.n = 0; if (k.best) k.best.n = 0; } const under = this.under.geometry.attributes.spot.array;
    const add = (m, q, x, z, turn, seed, fade) => { const n = m.n; if (n >= m.most) return; const a = m.geometry.attributes.spot.array, o = n * 4; a[o] = x; a[o + 1] = z; a[o + 2] = turn; a[o + 3] = seed; this.tone(q, seed, m.geometry.attributes.tone.array, o, fade); m.n++; };
    const hid = behind(this.cover, this.memo ||= new Map(), p.x, -p.z, p.y, 3, 20);   // what houses hide (hidden.js; `cover` is set by city.js) is left out, except close by, where its shadow may reach round a corner
    for (const c of this.cells.values()) {
      if (!c.n || !c.start) continue; const cx = c.i * CELL, cz = -c.j * CELL, x = p.x - cx, y = cz - p.z; if (x < -most || y < -most || x > CELL + most || y > CELL + most) continue;
      const lo = v => Math.max(0, Math.floor((v - most) / PATCH)), hi = v => Math.min(SIDE - 1, Math.floor((v + most) / PATCH));
      for (let a = lo(x); a <= hi(x); a++) for (let b = lo(y); b <= hi(y); b++) {
        const from = c.start[a * SIDE + b], to = c.start[a * SIDE + b + 1]; if (from === to) continue; const mx = cx + (a + .5) * PATCH, mz = cz - (b + .5) * PATCH, gap = Math.hypot(mx - p.x, mz - p.z); if (gap > most + 71 || !this.sees(planes, mx, mz, 80 + gap * .04)) continue;
        for (let q = from; q < to; q++) {
          const kind = c.kind[q]; if (isCar(kind)) continue; const X = cx + c.spot[q * 3], Z = cz + c.spot[q * 3 + 1], d = Math.sqrt((X - p.x) ** 2 + (Z - p.z) ** 2 + high), far = REACH[kind] * scale; if (d > far || !this.sees(planes, X, Z, 9 + d * .04) || hid && d > 40 && hid(X, -Z)) continue;
          const k = this.kinds[kind]; if (!k) { this.kind(kind); continue; } const turn = c.spot[q * 3 + 2], seed = c.seed[q], x = X - ox, z = Z - oz, fade = Math.min(1, (far - d) / (far * .14));
          if (d < CLOSE[kind] * scale) { add(k.best && d < BEST[kind] * scale && k.best.n < 96 ? k.best : k.near, kind, x, z, turn, kind === 14 && c.names ? d < 70 ? this.prints.board(c.names[0][seed]) : -1 : seed, 255); if (kept < 3996) { late[kept++] = kind; late[kept++] = q; late[kept++] = c.i; late[kept++] = c.j; } } else add(k.far, kind, x, z, turn, seed, Math.round(fade * 255));
          if (d < 260 * scale && FOOT[kind][0] && this.spots < 2000) { const o = this.spots++ * 4; under[o] = x; under[o + 1] = z; under[o + 2] = turn; under[o + 3] = kind + 64 * Math.round(15 * Math.min(1, (260 * scale - d) / (60 * scale))); }
        }
      }
    }
    for (const [X, y, turn] of this.fences || []) {   // barriers of the open streets, which come and go with the hours (life-moves.js)
      const Z = -y, d = Math.sqrt((X - p.x) ** 2 + (Z - p.z) ** 2 + high), far = REACH[CROWD] * scale; if (d > far || !this.sees(planes, X, Z, 9 + d * .04)) continue; const k = this.kinds[CROWD]; if (!k) { this.kind(CROWD); break; } const x = X - ox, z = Z - oz, low = turn + LOW - .1681469;
      add(d < CLOSE[CROWD] * scale ? k.near : k.far, CROWD, x, z, low, 0, Math.round(255 * Math.min(1, (far - d) / (far * .14)))); if (d < shade * 2) add(k.cast, CROWD, x, z, low, 0, 255); }
    for (const k of this.kinds) if (k) { faces += k.near.n * k.near.faces + k.far.n * k.far.faces + (k.best ? k.best.n * k.best.faces : 0); }
    for (let o = 0; o < kept; o += 4) { const kind = late[o], c = this.cells.get(late[o + 2] + '_' + late[o + 3]), q = late[o + 1], x = c.i * CELL + c.spot[q * 3], z = -c.j * CELL + c.spot[q * 3 + 1]; if (p.y > STREET || (x - p.x) ** 2 + (z - p.z) ** 2 < shade * shade) add(this.kinds[kind].cast, kind, x - ox, z - oz, c.spot[q * 3 + 2], c.seed[q], 255); }
    return faces;
  }
  /** Its colour, and how solid it is. */
  tone(q, seed, to, o, fade = 255) { const c = q * 768 + seed * 3; to[o] = tones[c]; to[o + 1] = tones[c + 1]; to[o + 2] = tones[c + 2]; to[o + 3] = fade; }
  sees(planes, x, z, r) { for (let i = 0; i < 4; i++) { const { normal: n, constant } = planes[i]; if (n.x * x + n.y * 3 + n.z * z + constant < -r) return false; } return true; }
}
