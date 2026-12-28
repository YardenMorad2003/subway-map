// What stands in the street: lamps, signals, hydrants, baskets, shelters, kiosks, benches, mailboxes, parked cars, subway stairs and newsstands.
// Data: site/data/o/, made by tools/things/pack.py, which describes it. Shapes: thing-shapes.js.
//
// Only what is close to the camera is drawn. Each kind has a detailed shape for nearby and a cheap one further out, and each of the two is drawn in one go,
// from a list of places that is written anew when the camera has moved a few metres. At night all lamps of a square are one more list, of light alone.
import * as THREE from 'three';
import { shared } from './railway.js';
import { unzip } from './shapes.js';
import { SUNK } from './street-shapes.js';
import { CROSS, KINDS, MADE, shape } from './thing-shapes.js';

const isCar = kind => kind > 8 && kind < 14;   // these stand on the road, which lies lower than the sidewalk
const CELL = 2000, PATCH = 100, SIDE = CELL / PATCH, NEAR = 700, FAR = 4000, CYCLE = 66;   // metres: a square, a patch of it; how many of a kind fit in the two lists; seconds from green to green
//             lamp signal post hydrant basket shelter kiosk bench mailbox sedan suv van truck taxi entrance newsstand
const CLOSE = [115, 125, 125, 70, 70, 115, 95, 75, 75, 120, 120, 120, 125, 120, 115, 110], REACH = [450, 450, 420, 200, 200, 400, 340, 230, 230, 430, 430, 450, 450, 430, 400, 420];   // metres from the camera
const FOOT = [[0, 0], [.3, .3], [.2, .2], [.2, .2], [.3, .3], [.95, 2.3], [.5, .2], [.3, 1.1], [.3, .3], [2.42, .90], [2.33, .93], [2.9, .97], [3.5, 1.1], [2.42, .90], [0, 0], [1.0, 2.35]];   // half the length and width of the dark spot under each
const LINES = ['#d5322c', '#1c8f43', '#a43a94', '#1f55a5', '#ee6a1e', '#69b43f', '#f2c40f', '#8a6338', '#8b8d8f', '#1c8f43'];
const pick = (list, seed) => { let r = (seed * 167 % 256 + .5) / 256; for (const [share, ...tones] of list) { if (r < share) return tones[seed % tones.length]; r -= share; } return list[0][1]; };
const CARS = [[.25, '#e6e8e8', '#dfe0dd', '#f0f0ee'], [.23, '#141517', '#1b1c1f', '#101214'], [.17, '#5b6065', '#474b50', '#6d7277'], [.12, '#a9adb0', '#b9bcbe', '#989da1'], [.09, '#1f3a63', '#2c5282', '#5b7ea3'], [.07, '#7d1a1c', '#9c2522', '#5a1518'], [.03, '#3c4a40', '#26352f'], [.04, '#8d8373', '#b8ad98', '#4a3a30']];
const PAINTS = { 4: s => ['#2f6349', '#26292b', '#83888a'][s % 3], 8: () => '#ffffff', 9: s => pick(CARS, s), 10: s => pick(CARS, s), 11: s => pick([[.62, '#e9eaea', '#dcdddb'], [.12, '#1a1b1e'], [.12, '#a7abae', '#62676b'], [.08, '#23426d'], [.06, '#8b2320']], s), 12: s => pick([[.70, '#e8e9e8', '#dddedb'], [.10, '#24487a'], [.08, '#9b2a24'], [.07, '#d2a520'], [.05, '#25603f']], s), 13: () => '#eeb111', 14: s => LINES[s % LINES.length] };
export const tones = new Uint8Array(KINDS.length * 768).fill(255); for (const [kind, of] of Object.entries(PAINTS)) for (let s = 0; s < 256; s++) { const c = new THREE.Color(of(s)).convertLinearToSRGB(); tones.set([c.r, c.g, c.b].map(v => Math.round(v * 255)), kind * 768 + s * 3); }

export const PLACE = `attribute vec4 tint, spot, tone; varying vec4 vTint, vTone, vOwn; varying vec3 vRay; uniform float uNow;
  vec3 turned(vec3 p) { float c = cos(spot.z), s = sin(spot.z); return vec3(p.x * c + p.z * s, p.y, p.z * c - p.x * s); }
  /** Is this light on? The first bit of a crossing's number says which of its two streets the signal is for, the others when its turn begins. */
  float lit(float made, float seed) {
    bool across = made > 31.5; made = mod(made, 32.); float way = floor(seed / 128.), start = mod(seed, 128.) / 128., t = fract(uNow + start + .5 * abs(way - (across ? 1. : 0.))) * ${CYCLE}.;
    return made < 4.5 ? step(31., t) : made < 5.5 ? step(28., t) * step(t, 31.) : made < 6.5 ? step(t, 28.) : made < 7.5 ? step(14., t) * max(step(28., t), step(.5, fract(t))) : step(t, 14.); }`;
const LIGHT = `varying vec4 vTint, vTone, vOwn; varying vec3 vRay; uniform float uDay; uniform vec3 uHaze, uSkyTop;
  float mark(float a, float b, float x, float w) { return smoothstep(a - w, a + w, x) - smoothstep(b - w, b + w, x); }
  vec3 sky(vec3 r) { vec3 up = mix(uHaze, uSkyTop, 1. - exp(-max(r.y, 0.) * 2.4)), low = vec3(.10, .10, .098); return mix(vec3(.02, .024, .034), mix(low, up, smoothstep(-.10, .10, r.y)), uDay); }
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
      .replace('#include <begin_vertex>', `float made = floor(tint.a * 255. + .5); vec3 transformed = turned(position) + vec3(spot.x, 0., spot.y); if (made == ${MADE.EXTRA}. && spot.w > .5) transformed = vec3(spot.x, 0., spot.y);
        ${own ? `if (made == ${MADE.CLEAR}.) transformed = vec3(spot.x, 0., spot.y);` : `bool light = mod(made, 32.) > 3.5 && mod(made, 32.) < 8.5; vTint = vec4(tint.rgb, made); vTone = tone; vOwn = vec4(position, light ? lit(made, spot.w) : spot.w); vec3 eye = cameraPosition - modelMatrix[3].xyz - vec3(spot.x, 0., spot.y); float c = cos(spot.z), n = sin(spot.z); vRay = position - vec3(eye.x * c - eye.z * n, eye.y, eye.z * c + eye.x * n);`}`);
    if (own) { s.vertexShader = s.vertexShader.replace('#include <beginnormal_vertex>', ''); return; }
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${LIGHT}`).replace('#include <color_fragment>', `
        int made = int(mod(vTint.a + .5, 32.)); vec3 base = pow(vTint.rgb, vec3(2.2)), glow = vec3(0.); float shine = 0., clear = 1., night = 1. - uDay; vec3 ddx = dFdx(vOwn.xyz), ddy = dFdy(vOwn.xyz), way = cross(ddx, ddy); float fine = length(abs(ddx) + abs(ddy)) * .7;   // metres to a pixel
        if (made == ${MADE.PAINT}) { base *= pow(vTone.rgb, vec3(2.2)); shine = .55; }
        else if (made == ${MADE.GLASS}) shine = 1.;
        else if (made == ${MADE.METAL}) shine = .30;
        else if (made == ${MADE.LAMP}) glow = vec3(1.5, 1.22, .82) * night;
        else if (made <= ${MADE.WALK} && made >= ${MADE.RED}) { vec3 c = made == ${MADE.RED} ? vec3(1., .035, .02) : made == ${MADE.AMBER} ? vec3(1., .46, .02) : made == ${MADE.GREEN} ? vec3(.02, .86, .46) : made == ${MADE.HAND} ? vec3(1., .22, .02) : vec3(.86, .92, 1.); base = c * .06 + .012; glow = c * vOwn.w * mix(1.35, 1.0, uDay); }
        else if (made == ${MADE.SCREEN}) { bool back = abs(way.x) > abs(way.z); vec3 c = poster(vec2(back ? abs(vOwn.z) - .85 : vOwn.x, vOwn.y), floor(vOwn.w + .5) + (back ? 3. + step(0., vOwn.z) : step(0., way.z) * 7.), fine); base = c * .6; glow = c * mix(1.05, .22, uDay); shine = .25; }
        else if (made == ${MADE.STAIRS}) { base = vec3(0.); glow = stairs(vOwn.xyz, vRay, fine); }
        else if (made == ${MADE.GLOBE}) { glow = base * mix(1.3, .12, uDay); shine = .3; }
        else if (made == ${MADE.CLEAR}) { clear = .34; shine = .9; }
        else if (made == ${MADE.SIGN}) glow = base * (vTint.a > 31.5 ? vec3(1., .86, .62) * 1.1 : vec3(1., .82, .5) * 1.25) * night;
        else if (made == ${MADE.LENS}) shine = .8; else if (made == ${MADE.TAIL}) shine = .6; else if (made == ${MADE.EXTRA}) shine = .3;
        diffuseColor.rgb = base * mix(vec3(.17, .20, .28), vec3(1.), uDay); diffuseColor.a = clear * vTone.a;`)
      .replace('#include <opaque_fragment>', `
        if (night > 0.) glow += base * vec3(1., .66, .34) * night * (.045 + .15 * max(dot(normal, vec3(viewMatrix[1])), 0.));   // what the street's lamps give, from above
        if (shine > 0.) { vec3 v = normalize((vec4(-vViewPosition, 0.) * viewMatrix).xyz), n = normalize((vec4(normal, 0.) * viewMatrix).xyz), r = reflect(v, n); float edge = pow(1. - max(dot(-v, n), 0.), 4.), open = clamp(dot(reflectedLight.directDiffuse, vec3(1.)) / max(dot(diffuseColor.rgb, vec3(.6)), .004), 0., 1.);
          outgoingLight = mix(outgoingLight, sky(r), clamp(shine * (made == ${MADE.GLASS} ? .10 : .06) + shine * .60 * edge, 0., 1.));
          #if NUM_DIR_LIGHTS > 0
            outgoingLight += shine * open * uDay * vec3(1., .94, .84) * (1.5 * pow(max(dot(reflect(-directionalLights[0].direction, normal), normalize(vViewPosition)), 0.), 90.));
          #endif
        }
        outgoingLight += glow;
        #include <opaque_fragment>`);
  }; return m;
}

export class Things {
  constructor(base, small) {
    this.base = base; this.small = small; this.object = new THREE.Group(); this.object.visible = false; this.cells = new Map(); this.packs = new Map(); this.extra = new Map(); this.most = 1;   // `most`: how much of the usual distance to use, 1 to 0
    this.budget = small ? 110000 : 230000; this.fit = 1; this.now = { value: 0 }; this.kinds = []; this.lights = new THREE.Group(); this.object.add(this.lights); const uniforms = { uDay: shared.uDay, uHaze: shared.uHaze, uSkyTop: shared.uSkyTop, uNow: this.now };
    // Glass and things fading out cover only some of each pixel's samples, so nothing needs sorting. The canvas itself stays solid, as with the walls.
    this.material = placed(new THREE.MeshLambertMaterial({ alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }), uniforms); this.cast = placed(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), uniforms);
    this.dark(uniforms); this.shine(uniforms);
    // The camera is first met while drawing (see dark()). From then on the lists are checked before each frame.
    this.eye = null; this.was = { x: 1e9, y: 0, z: 0, way: new THREE.Vector3() }; const move = this.object.updateMatrixWorld; this.object.updateMatrixWorld = force => { if (this.eye && this.object.visible) this.place(); move.call(this.object, force); };
  }
  /** The two shapes of a kind, made when the first of them comes into view. */
  kind(q) {
    if (this.kinds[q]) return this.kinds[q]; const make = (fine, most) => {
      const s = shape(q, fine), g = new THREE.InstancedBufferGeometry(); for (const a of ['position', 'normal', 'tint']) g.setAttribute(a, s[a]); g.attributes.tint.normalized = true; g.setIndex(s.index);
      for (const [name, List, unit] of [['spot', Float32Array, false], ['tone', Uint8Array, true]]) { const a = new THREE.InstancedBufferAttribute(new List(most * 4), 4, unit); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); }
      g.instanceCount = 0; const m = new THREE.Mesh(g, this.material); m.frustumCulled = m.visible = false; m.receiveShadow = !this.small; this.object.add(m); return Object.assign(m, { faces: s.index.count / 3, n: 0, most });
    }, k = this.kinds[q] = { near: make(true, NEAR), far: make(false, FAR) }; k.far.customDepthMaterial = this.cast; k.far.castShadow = true;
    k.far.onBeforeShadow = () => k.far.geometry.instanceCount = k.far.all; k.far.onAfterShadow = () => k.far.geometry.instanceCount = k.far.n;   // the shadow of a near thing is that of its cheap shape, kept at the end of the list
    return k;
  }
  /** The soft dark spot under a thing, where the sky does not reach. */
  dark(uniforms) {
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 1, 1, 0, 1, 1, 0, -1, -1, 0, -1], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); const a = new THREE.InstancedBufferAttribute(new Float32Array(2000 * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute('spot', a); g.instanceCount = 0;
    const m = this.under = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { ...uniforms, uFoot: { value: FOOT.map(v => new THREE.Vector2(...v)) } },
      vertexShader: `attribute vec4 spot; uniform vec2 uFoot[16]; varying vec2 vAt, vHalf; varying float vFade; void main() { int kind = int(mod(spot.w, 16.)); vFade = floor(spot.w / 16.) / 15.; vHalf = uFoot[kind]; vAt = position.xz * (vHalf + .45); float c = cos(spot.z), s = sin(spot.z); gl_Position = projectionMatrix * modelViewMatrix * vec4(vAt.x * c + vAt.y * s + spot.x, kind > 8 && kind < 14 ? ${.035 - SUNK} : .035, vAt.y * c - vAt.x * s + spot.y, 1.); }`,
      fragmentShader: `varying vec2 vAt, vHalf; varying float vFade; void main() { vec2 q = abs(vAt) - vHalf + .25; float d = length(max(q, 0.)) + min(max(q.x, q.y), 0.); gl_FragColor = vec4(0., 0., 0., .62 * vFade * (1. - smoothstep(-.15, .62, d))); }` })); m.frustumCulled = false; m.renderOrder = 1; m.onBeforeRender = (r, s, camera) => { this.eye = camera; }; this.object.add(m);
  }
  /** Take the glows of a square away, but not the corners that all squares share: with them the glows of the others would go out too. */
  unlight(c) { if (!c.glow) return; const g = c.glow.geometry; this.lights.remove(c.glow); c.glow = null; g.deleteAttribute('position'); g.setIndex(null); g.dispose(); }
  /** Light at night: a pool on the ground under each lamp, and a glow round lamps and signals. */
  shine(uniforms) {
    const g = this.glow = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([0, 1, 2].flatMap(k => [-1, -1, k, 1, -1, k, 1, 1, k, -1, 1, k]), 3)); g.setIndex([0, 1, 2].flatMap(k => [0, 1, 2, 0, 2, 3].map(v => v + k * 4)));
    this.gleam = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: { ...uniforms, uFar: { value: 1 } },
      vertexShader: `${PLACE.replace('tint, spot, tone', 'spot').replace('varying vec4 vTint, vTone, vOwn; varying vec3 vRay;', '')} uniform float uFar, uDay; varying vec2 vAt; varying vec4 vLight; void main() {
        float kind = floor(spot.w / 256.), seed = mod(spot.w, 256.), part = position.z, big = 0.; vec3 mid = vec3(0.), colour = vec3(1., .74, .42); vAt = position.xy; bool pool = part < .5; vec3 at = (modelMatrix * vec4(spot.x, 0., spot.y, 1.)).xyz; float far = distance(at, cameraPosition), strong = 1.; vec3 front = vec3(1., 0., 0.);
        if (kind < .5) { if (pool) { mid = vec3(3.1, .05, 0.); big = 12.5; strong = .34; } else if (part < 1.5) { mid = vec3(2.38, 8.86, 0.); big = max(1.25, far * .008); strong = .62; } }
        else if (kind < 2.5) { if (!pool) { bool two = part > 1.5; float cross_ = kind > 1.5 && two ? ${CROSS}. : 0., r = lit(${MADE.RED}. + cross_, seed), a = lit(${MADE.AMBER}. + cross_, seed); float up = .345 * (r > .5 ? 1. : a > .5 ? 0. : -1.); colour = r > .5 ? vec3(1., .07, .04) : a > .5 ? vec3(1., .5, .05) : vec3(.05, .9, .5);
          mid = kind < 1.5 ? (two ? vec3(.2, 5.17 + up, 3.1) : vec3(.2, 5.22 + up, 6.)) : two ? vec3(0., 3.42 + up, .42) : vec3(.42, 3.42 + up, 0.); if (cross_ > 0.) front = vec3(0., 0., 1.); big = max(.62, far * .006); strong = .62; } }
        else if (kind > 13.5 && kind < 14.5) { if (pool) { mid = vec3(-.4, .05, 0.); big = 4.; strong = .16; } else { mid = vec3(-.05, 2.47, part > 1.5 ? 1. : -1.); big = max(.75, far * .005); strong = .4; colour = vec3(.55, 1., .7); } }
        else if (pool) { mid = vec3(kind > 14.5 ? 1.6 : .2, .05, 0.); big = 5.; strong = .26; colour = vec3(1., .84, .62); }
        vec3 p = at + turned(mid); if (pool) p.xz += position.xy * big; else { vec3 to = normalize(cameraPosition - p); if (kind > .5 && kind < 2.5) strong *= smoothstep(.0, .35, dot(turned(front), to)); if (kind < 2.5) strong *= mix(1., (kind < .5 ? 1.25 : .62) / big, .7); vec3 side = normalize(cross(vec3(0., 1., 0.), to)); p += to * .5 + (side * position.x + cross(to, side) * position.y) * big; }
        vLight = vec4(colour, strong * (1. - uDay) * (1. - smoothstep(uFar * .7, uFar, far))); gl_Position = big * vLight.a > 0. ? projectionMatrix * viewMatrix * vec4(p, 1.) : vec4(2., 2., 2., 1.); vLight.a *= pool ? 1. : -1.; }`,
      fragmentShader: `varying vec2 vAt; varying vec4 vLight; void main() { float d = length(vAt); if (d > 1.) discard; float a = vLight.a > 0. ? (1. - smoothstep(0., 1., d)) * (.55 + .45 * (1. - d)) : (1. - d) * (1. - d) * (.35 + .65 * (1. - d)); gl_FragColor = vec4(vLight.rgb * abs(vLight.a) * a, 1.); }` });
  }

  /** Load the squares around (x, y), the place looked at from D metres away, and hide everything while `on` is false. `now` is a time in seconds, for the signals. */
  update(x, y, D, on, now) {
    this.now.value = now % CYCLE / CYCLE; this.object.visible = on && D < 3200; if (!this.object.visible) return; if (!this.files) { if (!this.asked) { this.asked = true; fetch(this.base + 'index.json').then(r => r.json()).then(v => { this.joined = v.joined || {}; this.files = new Set(v.o || []); }).catch(() => this.asked = false); } return; }
    // Shapes are needed round the camera, light at night also round the place looked at.
    const ms = performance.now(), dark = shared.uDay.value < .7, e = this.eye?.position, [u, v] = e ? [e.x, -e.z] : [x, y], near = e && e.y > 460 ? 0 : 480, reach = dark ? D * .7 + 700 : 0, gap = (i, j, x, y) => Math.hypot(Math.max(i * CELL - x, 0, x - (i + 1) * CELL), Math.max(j * CELL - y, 0, y - (j + 1) * CELL)); this.gleam.uniforms.uFar.value = (this.small ? 1300 : 2200) + D * .5;
    const lo = (a, b) => Math.floor(Math.min(a - near, b - reach) / CELL), hi = (a, b) => Math.floor(Math.max(a + near, b + reach) / CELL);
    for (let i = lo(u, x); i <= hi(u, x); i++) for (let j = lo(v, y); j <= hi(v, y); j++) {
      const k = i + '_' + j; if (!this.files.has(k) || gap(i, j, u, v) >= near && gap(i, j, x, y) >= reach) continue;
      let c = this.cells.get(k); if (!c) this.cells.set(k, c = this.load(k, i, j)); c.used = ms; if (c.glow) c.glow.visible = dark;
    }
    for (const [k, c] of this.cells) if (c.used < ms) { if (c.glow) c.glow.visible = false; if (this.cells.size > (this.small ? 6 : 16)) { this.cells.delete(k); c.dead = true; this.unlight(c); } }
  }
  load(k, i, j) {
    const c = { used: 0, i, j, n: 0 }, own = `o/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`, file = this.joined[own] || own; let p = this.packs.get(file); if (!p) { p = fetch(this.base + file).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }); p.catch(() => this.packs.delete(file)); this.packs.set(file, p); if (this.packs.size > 4) this.packs.delete(this.packs.keys().next().value); }
    p.then(all => all[k] && unzip(all[k])).then(b => { if (b && !c.dead) this.fill(c, b, this.extra.get(k)); }).catch(() => this.cells.delete(k)); return c;
  }
  /** Parked cars and lamps that streets.js worked out for a square: rows of kind, x, y, angle and variant, from the square's corner. */
  more(k, list) { this.extra.set(k, list); if (this.extra.size > 16) this.extra.delete(this.extra.keys().next().value); const c = this.cells.get(k); if (c?.bytes) this.fill(c, c.bytes, list); }
  /** Sort a square's records by patch, so that those near the camera are found at once. `more` are those of more(). */
  fill(c, b, more = []) {
    c.bytes = b; const own = b.length >> 3, two = (q, at) => (b[own * at + q] | b[own * at + own + q] << 8) / 65536 * CELL, rows = [], stops = new Map(), lights = [];   // the records are stored byte by byte
    for (let q = 0; q < own; q++) { const kind = b[q], x = two(q, 2), y = two(q, 4); rows.push(kind, x, y, b[own * 6 + q] / 256 * 2 * Math.PI, isCar(kind) ? -1 : b[own + q]); const gap = kind === 3 ? 4.6 : kind === 5 ? 13 : 0; if (gap) { const at = Math.floor(x / 50) * 1000 + Math.floor(y / 50); if (!stops.has(at)) stops.set(at, []); stops.get(at).push(x, y, gap); } }
    for (let q = 0; q < more.length; q += 5) {   // nobody parks at a hydrant or a bus stop
      const x = more[q + 1], y = more[q + 2]; let free = true; if (isCar(more[q])) for (let i = -1; i < 2 && free; i++) for (let j = -1; j < 2 && free; j++) { const l = stops.get((Math.floor(x / 50) + i) * 1000 + Math.floor(y / 50) + j); if (l) for (let t = 0; t < l.length; t += 3) if (Math.hypot(l[t] - x, l[t + 1] - y) < l[t + 2]) { free = false; break; } }
      if (free) rows.push(more[q], x, y, more[q + 3], isCar(more[q]) ? -1 : more[q + 4]);
    }
    const n = c.n = rows.length / 5, patch = new Uint16Array(n), start = c.start = new Uint32Array(SIDE * SIDE + 1), side = v => Math.min(SIDE - 1, Math.max(0, Math.floor(v / PATCH))); c.spot = new Float32Array(n * 3); c.kind = new Uint8Array(n); c.seed = new Uint8Array(n);
    for (let q = 0; q < n; q++) { patch[q] = side(rows[q * 5 + 1]) * SIDE + side(rows[q * 5 + 2]); start[patch[q] + 1]++; } for (let q = 0; q < SIDE * SIDE; q++) start[q + 1] += start[q];
    const next = start.slice(); for (let q = 0; q < n; q++) {
      const t = next[patch[q]]++, [kind, x, y, turn, variant] = rows.slice(q * 5, q * 5 + 5), seed = c.seed[t] = variant < 0 ? Math.floor(x * 7.3) * 7 + Math.floor(y * 7.3) * 13 & 255 : variant;
      c.spot.set([x, -y, turn], t * 3); c.kind[t] = kind; if (kind < 3 || kind === 5 || kind > 13) lights.push(x, -y, turn, kind * 256 + seed);
    }
    this.unlight(c);
    if (lights.length) { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', this.glow.attributes.position); g.setIndex(this.glow.index); g.setAttribute('spot', new THREE.InstancedBufferAttribute(new Float32Array(lights), 4)); g.instanceCount = lights.length / 4; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(CELL / 2, 0, -CELL / 2), CELL * .75); const m = c.glow = new THREE.Mesh(g, this.gleam); m.position.set(c.i * CELL, 0, -c.j * CELL); m.renderOrder = 3; m.visible = shared.uDay.value < .7; this.lights.add(m); }
    this.was.x = 1e9;
  }

  /** Write the lists of what the camera sees, if it has moved or turned enough to matter. */
  place() {
    const e = this.eye, p = e.position, w = this.was, way = this.way || (this.way = new THREE.Vector3()); e.getWorldDirection(way); if (Math.abs(p.x - w.x) + Math.abs(p.y - w.y) + Math.abs(p.z - w.z) < 3 && way.dot(w.way) > .9997 && w.fov === e.projectionMatrix.elements[0] && w.most === this.most) return;
    Object.assign(w, { x: p.x, y: p.y, z: p.z, fov: e.projectionMatrix.elements[0], most: this.most }); w.way.copy(way); this.seen ||= new THREE.Frustum(); this.seen.setFromProjectionMatrix((this.mix ||= new THREE.Matrix4()).multiplyMatrices(e.projectionMatrix, e.matrixWorldInverse));
    const ox = Math.round(p.x / 50) * 50, oz = Math.round(p.z / 50) * 50; for (let tries = 0; tries < 4; tries++) { const faces = this.list(p, ox, oz); this.faces = faces; if (faces > this.budget) this.fit = Math.max(.3, this.fit * Math.min(.92, Math.sqrt(this.budget / faces))); else { if (faces < this.budget * .7) this.fit = Math.min(1, this.fit * 1.06); break; } }
    const send = (a, n) => { a.clearUpdateRanges(); a.addUpdateRange(0, n * a.itemSize); a.needsUpdate = true; };
    for (const [q, k] of this.kinds.entries()) if (k) for (const m of [k.near, k.far]) { const n = m === k.far ? m.all : m.n; m.visible = n > 0; m.position.set(ox, isCar(q) ? -SUNK : 0, oz); m.geometry.instanceCount = m.n; if (n) { send(m.geometry.attributes.spot, n); send(m.geometry.attributes.tone, n); } }
    this.under.position.set(ox, 0, oz); this.under.geometry.instanceCount = this.spots; if (this.spots) send(this.under.geometry.attributes.spot, this.spots);
  }
  list(p, ox, oz) {
    const planes = this.seen.planes, scale = this.fit * this.most * (this.small ? .72 : 1), most = 450 * scale, high = p.y * p.y, late = this.late ||= new Float32Array(4000); let kept = 0, faces = 0; this.spots = 0; for (const k of this.kinds) if (k) k.near.n = k.far.n = k.far.all = 0; const under = this.under.geometry.attributes.spot.array;
    const add = (m, q, x, z, turn, seed, fade) => { const n = m.n; if (n >= m.most) return; const a = m.geometry.attributes.spot.array, o = n * 4; a[o] = x; a[o + 1] = z; a[o + 2] = turn; a[o + 3] = seed; this.tone(q, seed, m.geometry.attributes.tone.array, o, fade); m.n++; };
    for (const c of this.cells.values()) {
      if (!c.n || !c.start) continue; const cx = c.i * CELL, cz = -c.j * CELL, x = p.x - cx, y = cz - p.z; if (x < -most || y < -most || x > CELL + most || y > CELL + most) continue;
      const lo = v => Math.max(0, Math.floor((v - most) / PATCH)), hi = v => Math.min(SIDE - 1, Math.floor((v + most) / PATCH));
      for (let a = lo(x); a <= hi(x); a++) for (let b = lo(y); b <= hi(y); b++) {
        const from = c.start[a * SIDE + b], to = c.start[a * SIDE + b + 1]; if (from === to) continue; const mx = cx + (a + .5) * PATCH, mz = cz - (b + .5) * PATCH, gap = Math.hypot(mx - p.x, mz - p.z); if (gap > most + 71 || !this.sees(planes, mx, mz, 80 + gap * .04)) continue;
        for (let q = from; q < to; q++) {
          const kind = c.kind[q], X = cx + c.spot[q * 3], Z = cz + c.spot[q * 3 + 1], d = Math.sqrt((X - p.x) ** 2 + (Z - p.z) ** 2 + high), far = REACH[kind] * scale; if (d > far || !this.sees(planes, X, Z, 9 + d * .04)) continue;
          const k = this.kinds[kind] || this.kind(kind), turn = c.spot[q * 3 + 2], seed = c.seed[q], x = X - ox, z = Z - oz, fade = Math.min(1, (far - d) / (far * .14));
          if (d < CLOSE[kind] * scale) { add(k.near, kind, x, z, turn, seed, 255); if (kept < 3996) { late[kept++] = kind; late[kept++] = q; late[kept++] = c.i; late[kept++] = c.j; } } else add(k.far, kind, x, z, turn, seed, Math.round(fade * 255));
          if (d < 260 * scale && FOOT[kind][0] && this.spots < 2000) { const o = this.spots++ * 4; under[o] = x; under[o + 1] = z; under[o + 2] = turn; under[o + 3] = kind + 16 * Math.round(15 * Math.min(1, (260 * scale - d) / (60 * scale))); }
        }
      }
    }
    for (const k of this.kinds) if (k) { faces += k.near.n * k.near.faces + k.far.n * k.far.faces; k.far.all = k.far.n; }
    for (let o = 0; o < kept; o += 4) { const kind = late[o], c = this.cells.get(late[o + 2] + '_' + late[o + 3]), q = late[o + 1], m = this.kinds[kind].far, n = m.n; m.n = m.all; add(m, kind, c.i * CELL + c.spot[q * 3] - ox, -c.j * CELL + c.spot[q * 3 + 1] - oz, c.spot[q * 3 + 2], c.seed[q], 255); m.all = m.n; m.n = n; }
    return faces;
  }
  /** Its colour, and how solid it is. */
  tone(q, seed, to, o, fade = 255) { const c = q * 768 + seed * 3; to[o] = tones[c]; to[o + 1] = tones[c + 1]; to[o + 2] = tones[c + 2]; to[o + 3] = fade; }
  sees(planes, x, z, r) { for (let i = 0; i < 4; i++) { const { normal: n, constant } = planes[i]; if (n.x * x + n.y * 3 + n.z * z + constant < -r) return false; } return true; }
}
