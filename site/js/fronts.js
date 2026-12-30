// What sticks out of the fronts of buildings near the camera: stoops, fences, awnings, canopies, fire escapes, sidewalk sheds, bins and bags.
// Where it all goes is worked out in the worker by front-places.js, the shapes are those of front-shapes.js.
//
// As with the things in the street, each kind has a detailed shape for nearby and a cheap one further out, each drawn in one go from a list that is written anew when the camera has moved a few metres.
import { behind } from './hidden.js';
import { free } from './bytes.js';
import * as THREE from 'three';
import { shared } from './railway.js';
import { AWNING, ESCAPE, ROW, SHED } from './front-places.js';
import { KINDS, MADE, WHEN } from './front-shapes.js';
import { geometry, made } from './maker.js';
import { few } from './light.js';
import { HOME, HOME_FAR, PAVING, dress } from './rowhouses.js';
import { HOUSE, HOUSE_FAR, trimmed } from './house-depth.js';

const CELL = 2000, PATCH = 100, SIDE = CELL / PATCH, SHORT = 235;   // metres; kinds drawn no further than SHORT are kept apart, so that they cost nothing further out
const MOST = { near: 900, far: 5200 };

const PLACE = `attribute vec4 tint, spot, size, tone; attribute vec3 pull; varying vec4 vTint, vTone; varying vec3 vOwn; varying float vSeed, vHigh;
  bool shown(float made) { float g = floor(made / ${WHEN}.); if (g < .5) return true; float bit = floor(mod(size.w / (g < 2.5 ? 128. : g < 4.5 ? 64. : 32.), 2.)); return mod(g, 2.) > .5 ? bit > .5 : bit < .5; }
  vec3 turned(vec3 p) { float c = cos(spot.w), s = sin(spot.w); return vec3(p.x * c + p.z * s, p.y, p.z * c - p.x * s); }`;
const LOOK = `varying vec4 vTint, vTone; varying vec3 vOwn; varying float vSeed, vHigh; uniform float uDay; uniform vec3 uHaze; uniform highp sampler2DArray uSurface;   // the materials of facade.js
  float hash1(float x) { return fract(sin(x * 12.9898) * 43758.5453); }
  float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); vec4 h = fract(sin(vec4(dot(i, vec2(127.1, 311.7)), dot(i + vec2(1, 0), vec2(127.1, 311.7)), dot(i + vec2(0, 1), vec2(127.1, 311.7)), dot(i + 1., vec2(127.1, 311.7)))) * 43758.5453); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }
  /** Thin bars at every "every" metres, "wide" wide: how much of a pixel of size w they cover. */
  float bars(float x, float every, float wide, float w) { float f = abs(fract(x / every) - .5) * every, h = wide * .5; w = max(w * .5, .001); return mix(1. - smoothstep(h - w, h + w, f), wide / every, smoothstep(every * .3, every * .8, w)); }
  float grain(vec2 q, vec2 dx, vec2 dy, float size, float layer) { return textureGrad(uSurface, vec3(q / size, layer), dx / size, dy / size).r - .5; }
  const vec3 PAINT[8] = vec3[8](vec3(.012, .013, .015), vec3(.014, .040, .028), vec3(.016, .032, .075), vec3(.115, .014, .012), vec3(.085, .036, .016), vec3(.045, .062, .066), vec3(.045, .016, .012), vec3(.34, .33, .30));   // doors
  const vec3 PETAL[6] = vec3[6](vec3(.62, .025, .03), vec3(.70, .16, .30), vec3(.78, .74, .68), vec3(.75, .36, .03), vec3(.30, .10, .45), vec3(.72, .50, .06));
  float cloud(vec2 p) { return noise(p) * .55 + noise(p * 2.7 + 5.) * .30 + noise(p * 6.1 + 9.) * .15; }
  /** Small leaves lying over each other, one to a cell: how light it is there, 0 between them. "w" is a pixel. */
  float leafy(vec2 p, float w) {
    vec2 i = floor(p), f = p - i; float top = -1., tone = 0.; for (float y = -1.; y < 2.; y++) for (float x = -1.; x < 2.; x++) {
      vec2 c = i + vec2(x, y); float h = fract(sin(dot(c, vec2(127.1, 311.7))) * 43758.5453), a = h * 77.; vec2 d = f - vec2(x, y) - fract(h * vec2(57.31, 191.7)), q = vec2(d.x * cos(a) + d.y * sin(a), d.y * cos(a) - d.x * sin(a)); float s = length(q * vec2(1.05, 2.1 + 1.1 * q.x));
      if (s < .74 && h > top) { top = h; tone = (.62 + .62 * fract(h * 913.)) * (q.y > 0. ? 1.08 : .88) * (1. - .35 * s) * (1. - .18 * smoothstep(.05, .0, abs(q.y))); } }
    return mix(tone, .62, smoothstep(.25, .7, w));
  }
  /** What a pane shows from the street: the sky, and lower down the houses across. */
  vec3 pane(vec3 r) { float up = r.y / max(length(r.xz), .1) * 17. + vHigh, x = atan(r.z, r.x) * 9.; vec3 house = mix(vec3(.13, .065, .045), vec3(.22, .19, .15), step(.5, fract(floor(x / 1.7) * .37))) * mix(1., .35, step(.55, fract(x)) * step(.45, fract(up / 3.3))); return mix(vec3(.01, .013, .02), mix(mix(vec3(.10, .10, .098), house, smoothstep(-1., .5, up)), mix(uHaze, vec3(.24, .38, .58), .55), smoothstep(10., 13., up + 3. * sin(floor(x / 1.7) * 7.))), uDay); }
  vec3 reflected(vec3 r, float rough); vec3 sky(vec3 r) { return reflected(r, 0.); }`;

function placed(m, uniforms) {
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms); const own = m.isMeshDepthMaterial;
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${PLACE}`).replace('#include <beginnormal_vertex>', own ? '' : 'vec3 objectNormal = turned(vec3(normal.xy, size.z < 0. ? -normal.z : normal.z));')
      .replace('#include <begin_vertex>', `float made = floor(tint.a * 255. + .5); vec3 own = position + pull * size.xyz; if (size.z < 0.) own.z -= 2. * position.z;   // mirrored
        vec3 transformed = turned(own) + spot.xyz; if (!shown(made)) transformed = spot.xyz; vTint = vec4(tint.rgb, mod(made, ${WHEN}.)); vTone = tone; vOwn = own; vSeed = size.w; vHigh = spot.y + own.y;`);
    if (own) { s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vTint; varying vec3 vOwn;').replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>\nif (vTint.a > ${MADE.BARS}. - .5 && vTint.a < ${MADE.GRATE}. + .5 && fract(vOwn.z / .13) > .4 || (abs(vTint.a - ${MADE.IVY}.) < .5 || abs(vTint.a - ${MADE.SPRAY}.) < .5) && fract(sin(dot(floor(vOwn.yz * 7.), vec2(12.9898, 78.233))) * 43758.5453) > .62) discard;`); return; }
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${LOOK}`).replace('#include <normal_fragment_begin>', 'float faceDirection = 1.; vec3 normal = normalize(vNormal), nonPerturbedNormal = normal;')   // mirrored shapes have their faces the wrong way round, but not their normals
      .replace('#include <color_fragment>', `
        int made = int(vTint.a + .5), number = int(vSeed + .5); vec3 base = pow(vTint.rgb, vec3(2.2)), own = pow(vTone.rgb, vec3(2.2)), glow = vec3(0.), ddx = dFdx(vOwn), ddy = dFdy(vOwn); float seed = float(number), shine = 0., mirror = 0., clear = 1., night = 1. - uDay, fine = length(abs(ddx) + abs(ddy)) * .7;   // metres to a pixel
        vec3 way = normalize(cross(ddx, ddy) + 1e-12); vec2 flat_ = abs(way.y) > .7 ? vOwn.xz : vec2(vOwn.x + vOwn.z, vOwn.y);
        if (made == ${MADE.TONE}) { base *= own; if (fine < .05) { vec2 q = abs(way.y) > .7 ? vOwn.xz : abs(way.x) > abs(way.z) ? vOwn.zy : vOwn.xy, dx = abs(way.y) > .7 ? ddx.xz : abs(way.x) > abs(way.z) ? ddx.zy : ddx.xy, dy = abs(way.y) > .7 ? ddy.xz : abs(way.x) > abs(way.z) ? ddy.zy : ddy.xy; q += seed * .37;
          base *= (.86 + .28 * noise(q * 2.3 + vSeed)) * (1. + grain(q, dx, dy, 1.6, own.r > own.b * 1.6 ? 2. : 1.) * 1.1); base *= mix(1., .72 + .28 * smoothstep(.0, .5, vHigh + .25 * noise(q * 5.)), step(abs(way.y), .5)); if (way.y > .7 && vHigh > .1) base *= .90; } }   // stone or paint: its grain, stains, and dirt splashed up from the ground
        else if (made == ${MADE.DOOR}) { base *= PAINT[number % 8] * 1.15; if (fine < .02) base *= .93 + .14 * noise(vec2(vOwn.z * 60., vOwn.y * 4.)); shine = .30; }
        else if (made == ${MADE.LEAVES}) { base *= vec3(.44, .48, .54); if (uDay > 0.) base *= 1. + .25 * noise(vOwn.xz * 9. + seed); }
        else if (made == ${MADE.BUSH} || made == ${MADE.SPRAY}) { vec3 b = abs(way); vec2 q = b.y > max(b.x, b.z) ? vOwn.xz : b.x > b.z ? vOwn.zy : vOwn.xy; float l = leafy(q * 19. + seed * .7 + float(made) * 3.3, fine * 19.); base *= vec3(.40, .44, .50) * max(l, .16); if (made == ${MADE.SPRAY}) clear = smoothstep(.02, .25, l) * smoothstep(.12, .45, abs(dot(normalize(cross(dFdx(vViewPosition), dFdy(vViewPosition))), normalize(vViewPosition)))); }   // the close mass of a bush, and the looser leaves over it
        else if (made == ${MADE.BLOOM}) base = base * base * PETAL[(number + int(vOwn.y * 31.) % 2 * (number / 8 % 2)) % 6];
        else if (made == ${MADE.IVY}) { float edge = smoothstep(1.02, .55, abs(vOwn.z / 1.0) + .62 * (vOwn.y / 3.) * .8 + .55 * (cloud(vOwn.zy * 1.6 + seed) - .5)) * smoothstep(3.05, 2.4, vOwn.y + 1.1 * cloud(vOwn.zy * 2.3 + seed)); float leafy = noise(vOwn.zy * 13.) + noise(vOwn.zy * 27. + 4.); clear = smoothstep(.30, .42, edge * (.55 + .45 * leafy)); base *= vec3(.62, .66, .74) * (.45 + .45 * leafy * leafy); }
        else if (made == ${MADE.PAVE}) {
          vec2 q = vOwn.xz; float joint = 0., a = .5; base = own; if (number > 127) { vec2 s = vec2(.75, .95 + .3 * hash1(floor(q.x / .75))), g = q / s + vec2(0., .37 * floor(q.x / .75)), e = (.5 - abs(fract(g) - .5)) * s; a = hash1(dot(floor(g), vec2(1., 57.)) + seed); joint = 1. - smoothstep(.008, .016 + fine, min(e.x, e.y)); base *= .72 + .56 * a; base = mix(base, base.bgr, .35 * fract(a * 7.)); }
          else if (number > 63) { vec2 g = q / vec2(.10, .205); g.y += .5 * mod(floor(g.x), 2.); vec2 e = (.5 - abs(fract(g) - .5)) * vec2(.10, .205); a = hash1(dot(floor(g), vec2(1., 57.))); joint = (1. - smoothstep(.004, .010 + fine, min(e.x, e.y))) * (1. - smoothstep(.01, .04, fine)); base *= .7 + .6 * a; }
          else { vec2 e = (.5 - abs(fract(q / 1.52) - .5)) * 1.52; joint = 1. - smoothstep(.006, .014 + fine, min(e.x, e.y)); }
          base *= 1. - .55 * joint; if (fine < .05) base *= (.84 + .32 * noise(q * 1.9 + seed)) * (1. + .9 * grain(q, ddx.xz, ddy.xz, 2.2, 6.)); base *= mix(.58, 1., smoothstep(0., .45, vOwn.x)); }
        else if (made == ${MADE.SASH}) { vec2 q = vOwn.zy; float a = hash1(floor(vOwn.z * 1.1 + 9.) + floor(vHigh / 2.) * 7. + seed), blind = step(.35, a) * step(1.55 - .9 * fract(a * 7.), fract(vOwn.y / 3.4) * 2.); base = mix(vec3(.028, .026, .024) * (.6 + .9 * noise(q * 2.1)), vec3(.30, .28, .24) * (.85 + .15 * sin(vOwn.y * 120.) * (1. - smoothstep(.005, .02, fine))), blind); mirror = .9; glow = vec3(1., .70, .38) * night * step(.55, fract(a * 13.)) * (.25 + .35 * blind); }
        else if (made == ${MADE.BRASS}) shine = .9;
        else if (made == ${MADE.LANTERN}) glow = vec3(1., .72, .36) * mix(1.6, .10, uDay);
        else if (made == ${MADE.SLATS}) { base *= own * (1. - .55 * bars(vOwn.y, .055, .022, fine)); shine = .15; }
        else if (made == ${MADE.IRON}) { base *= vTint.r > .9 ? own : vec3(1.); shine = .22; }
        else if (made == ${MADE.CLOTH}) { base *= own; if (vSeed < 127.5 && abs(way.z) < .8) base = mix(base, vec3(.62, .60, .54) * vTint.r * vTint.r, mix(step(.5, fract(vOwn.z / .5)), .5, smoothstep(.15, .5, fine))); if (fine < .06) base *= .88 + .2 * noise(vOwn.xz * vec2(1.3, 3.)); }
        else if (made == ${MADE.METAL}) { base *= vTint.r > .9 ? own : vec3(1.); shine = .5; }
        else if (made == ${MADE.PLY}) { base *= own; if (fine < .12) base *= 1. - .45 * bars(vOwn.z + .61, 1.22, .012, fine); if (fine < .06) base *= .84 + .3 * noise(flat_ * vec2(1.1, 2.3) + seed); }
        else if (made == ${MADE.BAG}) { base *= own; shine = .42; }
        else if (made == ${MADE.LEAF}) { if (fine < .03) base *= .5 + .55 * (noise(vOwn.xy * 38.) + noise(vOwn.zy * 41. + 7.)); base *= .7 + .45 * clamp(vOwn.y - .5, 0., 1.); }
        else if (made == ${MADE.LAMP}) glow = base * mix(1.5, .25, uDay);
        else if (made == ${MADE.RIBS}) { base *= own * (1. - .45 * bars(vOwn.y, .07, .02, fine)); shine = .2; }
        else if (made == ${MADE.BARS}) { if (vTint.r < vTint.g * .5) { base = vec3(.30, .31, .31); clear = max(.24, 1. - (1. - bars(vOwn.z + vOwn.y, .085, .008, fine)) * (1. - bars(vOwn.z - vOwn.y, .085, .008, fine))); } else { base *= own; clear = max(.26, bars(vOwn.z + vOwn.x, .13, .024, fine)); } }   /* wire mesh is marked by its tint */
        else if (made == ${MADE.GRATE}) { base *= own; if (vOwn.y < .1) base *= .8 + .4 * step(.5, fract((vOwn.x + vOwn.z) * 14.)) * (1. - smoothstep(.01, .03, fine)); clear = vSeed >= 0. && vHigh > 1. ? max(.5, bars(vOwn.x, .06, .034, fine)) : 1.; }
        else if (made == ${MADE.MARK}) base *= .9;
        base *= mix(.72, 1., smoothstep(0., 9., vHigh));   // less sky reaches the foot of a wall, as in facade.js
        diffuseColor.rgb = base * mix(vec3(.16, .19, .27), vec3(1.), uDay); diffuseColor.a = clear * vTone.a;`)
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
        #if NUM_DIR_LIGHTS > 0
          if (made == ${MADE.LEAVES} || made == ${MADE.BLOOM} || made == ${MADE.BUSH} || made == ${MADE.SPRAY}) reflectedLight.directDiffuse += diffuseColor.rgb * vec3(.9, 1., .35) * directionalLights[0].color * .09 * max(dot(reflect(normalize(vViewPosition), normal), -directionalLights[0].direction) * .5 + .5, 0.);   // sun through leaves
        #endif`)
      .replace('#include <opaque_fragment>', `
        if (night > 0.) glow += base * vec3(1., .80, .56) * night * (.014 + .17 * max(dot(normal, vec3(viewMatrix[1])), 0.)) * mix(1., .2, smoothstep(1.8, 4.5, vHigh));   // the street's lamps, from above
        if (shine > 0.) { vec3 v = normalize((vec4(-vViewPosition, 0.) * viewMatrix).xyz), n = normalize((vec4(normal, 0.) * viewMatrix).xyz); float edge = pow(1. - max(dot(-v, n), 0.), 4.); outgoingLight = mix(outgoingLight, sky(reflect(v, n)), clamp(shine * .08 + shine * .5 * edge, 0., 1.));
          #if NUM_DIR_LIGHTS > 0
            outgoingLight += shine * uDay * clamp(dot(reflectedLight.directDiffuse, vec3(1.)) / max(dot(diffuseColor.rgb, vec3(.6)), .004), 0., 1.) * vec3(1., .94, .84) * .8 * pow(max(dot(reflect(-directionalLights[0].direction, normal), normalize(vViewPosition)), 0.), 40.);
          #endif
        }
        if (mirror > 0.) { vec3 v = normalize((vec4(-vViewPosition, 0.) * viewMatrix).xyz), n = normalize((vec4(normal, 0.) * viewMatrix).xyz + .02 * (vec3(noise(vOwn.zy * 1.3), noise(vOwn.zy * 1.1 + 5.), noise(vOwn.zy * 1.7 + 9.)) - .5)); outgoingLight += pane(reflect(v, n)) * mirror * (.20 + .8 * pow(1. - max(dot(-v, n), 0.), 3.)); }
        outgoingLight += glow;
        #include <opaque_fragment>`);
  }; return m;
}

/** Stands in for the materials of facade.js. */
const blank = () => { const t = new THREE.DataArrayTexture(new Uint8Array([128, 128, 128, 200]), 1, 1, 1); t.needsUpdate = true; return t; };

/** What each thing holds on to where the ground slopes, for hills.js: ALONG, it runs along with the ground; WALL, with the house; ALONE, it stands upright on the ground at its middle; a height: from the ground below up to the house's level at that height. */
const ALONG = 0, WALL = -1, ALONE = -2, HELD = { step: .3, 'iron stoop': 2.2, 'stone stoop': 2.2, 'side stoop': 2.2, porch: .3, 'porch posts': .3, canopy: 2.3, shed: ALONG, 'cellar doors': ALONG, 'iron fence': ALONG, 'flower bed': ALONG, paving: ALONG, plant: ALONE, bags: ALONE, bin: ALONE, table: ALONE, pot: ALONE };

export class Fronts {
  /** `ask` is City.ask. `shops` is how far shops.js draws shops, with awnings of their own. `iron` becomes the distance up to which fire escapes hang here, so that facade.js draws none on the wall there. */
  constructor(base, small, ask, walls) {
    this.base = base; this.small = small; this.ask = ask; this.object = new THREE.Group(); this.object.visible = false; this.cells = new Map(); this.kinds = []; this.budget = small ? 110000 : 250000; this.wanted = []; this.paved = []; this.fit = 1; this.most = 1; this.iron = { value: 0 }; this.shops = { value: 0 }; this.from = 0;
    const uniforms = { uDay: shared.uDay, uHaze: shared.uHaze, uSurface: walls?.uSurface || { value: blank() } }, make = side => placed(new THREE.MeshLambertMaterial({ side, alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }), uniforms);
    this.material = make(THREE.FrontSide); this.both = make(THREE.DoubleSide); this.cast = placed(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }), uniforms); this.dark();
    this.eye = null; this.was = { x: 1e9, y: 0, z: 0, way: new THREE.Vector3() }; const move = this.object.updateMatrixWorld; this.object.updateMatrixWorld = force => { if (this.eye && this.object.visible) this.place(); move.call(this.object, force); };
  }
  /** Has the two shapes of a kind made when the first of them comes into view. */
  kind(q) { return this.wanted[q] ||= Promise.all([made('front', q, false), made('front', q, true)]).then(s => this.show(q, ...s)).catch(e => { console.warn(`No ${KINDS[q].name}`, e); }); }
  show(q, rough, fine) {
    const make = (s, most) => {
      const g = geometry(s, new THREE.InstancedBufferGeometry());
      for (const [name, List, unit] of [['spot', Float32Array, false], ['size', Float32Array, false], ['tone', Uint8Array, true]]) { const a = new THREE.InstancedBufferAttribute(new List(most * 4), 4, unit); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); }
      g.setAttribute('held', new THREE.InstancedBufferAttribute(new Float32Array([HELD[KINDS[q].name] ?? WALL]), 1, false, 1e6));   // one number for all
      g.instanceCount = 0; const m = new THREE.Mesh(g, KINDS[q].mirror || KINDS[q].both ? this.both : this.material); m.frustumCulled = m.visible = false; m.receiveShadow = !this.small; this.object.add(m); return Object.assign(m, { faces: s.index.count / 3, n: 0, most });
    }, k = this.kinds[q] = { near: make(fine, MOST.near), far: make(rough, MOST.far) }; k.far.customDepthMaterial = this.cast; k.far.castShadow = !KINDS[q].flat; if (!this.small && k.far.castShadow) few.add(k.far, ['spot', 0, 2, 1], false);
    k.far.onBeforeShadow = () => k.far.geometry.instanceCount = k.far.all; k.far.onAfterShadow = () => k.far.geometry.instanceCount = k.far.n; this.was.x = 1e9; this.changed = true;   // near things throw the shadow of their cheap shape, kept at the end of the list
  }
  /** The soft dark spot under a thing; at night the lamps of a sidewalk shed light it instead. Drawing it is also how the camera is met. */
  dark() {
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 1, 1, 0, 1, 1, 0, -1, -1, 0, -1], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); for (const name of ['spot', 'half']) { const a = new THREE.InstancedBufferAttribute(new Float32Array(1500 * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); } g.instanceCount = 0;
    const m = this.under = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uDay: shared.uDay },
      vertexShader: 'attribute vec4 spot, half_; varying vec2 vAt, vHalf; varying float vDark, vLit; void main() { vLit = spot.y; vHalf = half_.xy; vDark = half_.w; vAt = position.xz * (vHalf + .5); vec2 p = vAt + vec2(half_.z, 0.); float c = cos(spot.w), s = sin(spot.w); gl_Position = projectionMatrix * modelViewMatrix * vec4(p.x * c + p.y * s + spot.x, .03, p.y * c - p.x * s + spot.z, 1.); }'.replaceAll('half_', 'half0'),
      fragmentShader: 'uniform float uDay; varying vec2 vAt, vHalf; varying float vDark, vLit; void main() { vec2 q = abs(vAt) - vHalf + .25; float d = length(max(q, 0.)) + min(max(q.x, q.y), 0.); gl_FragColor = vec4(vec3(.50, .37, .21) * vLit * (1. - uDay), vDark * (1. - smoothstep(-.2, .7, d))); }' })); g.setAttribute('half0', g.attributes.half); g.deleteAttribute('half');
    m.material.grounded = true; m.frustumCulled = false; m.renderOrder = 1; m.onBeforeRender = (r, s, camera) => { this.eye = camera; }; this.object.add(m);
  }

  /** Load the squares around the camera, or around (x, y) until it is known; hide everything while `on` is false, and, if `from` is not 0, what is on walls nearer than that, which are see-through. `have` lists the squares there are, `roads` those with streets; `outside` knows those beyond the city that have fronts. */
  update(x, y, D, on, have, roads, from = 0) {
    if (Math.abs(from - this.from) > 1 || this.shops.value !== this.awned) this.was.x = 1e9; this.from = from; this.awned = this.shops.value;
    this.object.visible = on && D < 2600; if (!this.object.visible) { this.iron.value = 0; return; } const e = this.eye?.position, [u, v] = e ? [e.x, -e.z] : [x, y], reach = e && e.y > 560 ? 0 : 520, ms = performance.now(); let ready = true;
    for (let i = Math.floor((u - reach) / CELL); i <= Math.floor((u + reach) / CELL); i++) for (let j = Math.floor((v - reach) / CELL); j <= Math.floor((v + reach) / CELL); j++) {
      if (!reach || Math.hypot(Math.max(i * CELL - u, 0, u - (i + 1) * CELL), Math.max(j * CELL - v, 0, v - (j + 1) * CELL)) > reach) continue; const own = i + '_' + j;
      for (const k of [have.has(own) && own, this.outside?.has(i, j) && own + '_m']) if (k) { let c = this.cells.get(k); if (!c) this.cells.set(k, c = this.load(k, i, j, roads)); c.used = ms; ready &&= !!c.start; }   // squares by the Hudson have houses on both shores
    }
    this.ready = ready; for (const [k, c] of this.cells) if (c.used < ms && this.cells.size - (this.extras || 0) > (this.small ? 2 : 9)) { this.cells.delete(k); c.dead = true; c.yard?.(); if (c.paved) { this.paved.splice(this.paved.indexOf(c.paved), 1); c.paved.geometry.dispose(); } }
  }
  /** Fire escapes of the drawn buildings, from relief-shapes.js: rows as in a square's list, by square. They stay for good. */
  extra(cells) { for (const [k, list] of Object.entries(cells)) { const [i, j] = k.split('_').map(Number), c = { used: Infinity, i, j, n: 0 }; this.cells.set(k + '_r', c); this.fill(c, list, new Float32Array(0)); } this.extras = Object.keys(cells).length; }
  load(k, i, j, roads) {
    const c = { used: 0, i, j, n: 0 }, own = i + '_' + j, file = `${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`, was = this.failed?.get(k); if (was && performance.now() - was < 20000) return Object.assign(c, { start: [0] });
    (k === own ? Promise.resolve(['d/' + file]) : this.outside.about(i, j).then(more => [`m/${Math.floor(i / 6)}_${Math.floor(j / 6)}.json`, more])).then(([houses, more]) => this.ask('fronts', houses, { cell: own, roads: roads.has(own) ? 'g/' + file : null, real: 'fronts.json', ...more })).then(v => { if (!c.dead) { this.fill(c, v.list, v.homes, v.plain); this.onshops?.(k, v.shops); if (v.yardIndex.length) this.onyards?.(c, v); } for (const l of [v.list, v.homes, v.plain]) free(l); }).catch(e => { console.warn('Fronts did not load', e); (this.failed ||= new Map()).set(k, performance.now()); this.cells.delete(k); }); return c;
  }
  /** Sort a square's things by patch, in each those seen from far first. */
  fill(c, list, homes, plain = new Float32Array(0)) {
    const n = c.n = list.length / ROW, slots = SIDE * SIDE * 2, slot = new Uint16Array(n), start = new Uint32Array(slots + 1), side = v => Math.min(SIDE - 1, Math.max(0, Math.floor(v / PATCH))), rows = c.rows = new Float32Array(list.length);
    for (let q = 0; q < n; q++) { slot[q] = (side(list[q * ROW + 1]) * SIDE + side(list[q * ROW + 2])) * 2 + (KINDS[list[q * ROW]].far < SHORT ? 1 : 0); start[slot[q] + 1]++; } for (let q = 0; q < slots; q++) start[q + 1] += start[q];
    const next = start.slice(); for (let q = 0; q < n; q++) rows.set(list.subarray(q * ROW, q * ROW + ROW), next[slot[q]]++ * ROW); c.start = start;
    const m = homes.length / HOME, order = Array.from({ length: m }, (_, q) => [side(homes[q * HOME]) * SIDE + side(homes[q * HOME + 1]), q]).sort((a, b) => a[0] - b[0]), at = c.home = new Uint32Array(SIDE * SIDE + 1), sorted = c.homes = new Float32Array(homes.length); order.forEach(([p, q], i) => { at[p + 1]++; sorted.set(homes.subarray(q * HOME, q * HOME + HOME), i * HOME); }); for (let q = 0; q < SIDE * SIDE; q++) at[q + 1] += at[q]; c.dressed = new Map(); this.pave(c, list);
    { const m = plain.length / HOUSE, order = Array.from({ length: m }, (_, q) => [side(plain[q * HOUSE]) * SIDE + side(plain[q * HOUSE + 1]), q]).sort((a, b) => a[0] - b[0]), at = c.house = new Uint32Array(SIDE * SIDE + 1), sorted = c.houses = new Float32Array(plain.length); order.forEach(([p, q], i) => { at[p + 1]++; sorted.set(plain.subarray(q * HOUSE, q * HOUSE + HOUSE), i * HOUSE); }); for (let q = 0; q < SIDE * SIDE; q++) at[q + 1] += at[q]; c.trimmed = new Map(); }   // ordinary houses, for house-depth.js
    this.was.x = 1e9; this.changed = true;
  }

  /** The paved ground of a square as one flat mesh, for lawns.js: no grass grows there. */
  pave(c, list) {
    const P = [], I = []; for (let o = 0; o < list.length; o += ROW) if (list[o] === PAVING) { const n = P.length / 3, x = list[o + 1], z = -list[o + 2], a = Math.cos(list[o + 4]), b = -Math.sin(list[o + 4]), d = list[o + 5], w = list[o + 7] / 2; P.push(x - b * w, 0, z + a * w, x + a * d - b * w, 0, z + b * d + a * w, x + a * d + b * w, 0, z + b * d - a * w, x + b * w, 0, z - a * w); I.push(n, n + 1, n + 2, n, n + 2, n + 3); }
    if (!I.length) return; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeBoundingSphere(); c.paved = new THREE.Mesh(g); c.paved.position.set(c.i * CELL, 0, -c.j * CELL); this.paved.push(c.paved);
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
    const hid = behind(this.cover, this.memo ||= new Map(), p.x, -p.z, p.y, 12, 70);   // what houses hide (hidden.js; `cover` is set by city.js) is left out, except close by
    const add = (m, r, o, cx, cz, fade) => {
      const n = m.n; if (n >= m.most) return; const { spot, size, tone } = m.geometry.attributes, a = spot.array, b = size.array, t = tone.array, i = n * 4, c = r[o + 9];
      a[i] = cx + r[o + 1] - ox; a[i + 1] = r[o + 3]; a[i + 2] = cz - r[o + 2] - oz; a[i + 3] = r[o + 4]; b[i] = r[o + 5]; b[i + 1] = r[o + 6]; b[i + 2] = r[o + 7]; b[i + 3] = r[o + 8]; t[i] = c & 255; t[i + 1] = c >> 8 & 255; t[i + 2] = c >> 16; t[i + 3] = fade; m.n++;
    };
    const put = (r, o, cx, cz) => {
      const kind = r[o], K = KINDS[kind], X = cx + r[o + 1], Z = cz - r[o + 2], up = r[o + 3], d = Math.sqrt((X - p.x) ** 2 + (Z - p.z) ** 2 + (up ? (p.y - up) ** 2 : high)), far = K.far * scale; if (d > far || kind === AWNING && d < this.shops.value * .93 || this.from && (d < this.from || d < this.from * 2 && Math.cos(r[o + 4]) * (p.x - X) - Math.sin(r[o + 4]) * (p.z - Z) < 0) || !this.sees(planes, X, up + 1, Z, 5 + d * .04) || hid && d > 40 && up < 40 && hid(X, -Z)) return;
      const k = this.kinds[kind]; if (!k) return void this.kind(kind); if (d < K.near * scale) { add(k.near, r, o, cx, cz, 255); if (kept < 24000 && !K.flat) { late[kept++] = r; late[kept++] = o; late[kept++] = cx; late[kept++] = cz; } } else add(k.far, r, o, cx, cz, Math.round(255 * Math.min(1, (far - d) / (far * .14))));
      if (K.foot && d < 230 * scale && this.spots < 1500) { const s = this.spots++ * 4, [f0, f1, wide, strong] = K.foot, l = K.long ? r[o + 5] : 1; spot.array.set([X - ox, kind === SHED ? 1 : 0, Z - oz, r[o + 4]], s); half.array.set([(f1 - f0) * l / 2, wide, (f0 + f1) * l / 2, strong * Math.min(1, (230 * scale - d) / (60 * scale))], s); }
    }, close = HOME_FAR * scale + 12, mine = this.small || this.depth === 0 ? 0 : HOUSE_FAR * scale + 4;
    for (const c of this.cells.values()) {
      if (!c.n || !c.rows) continue; const cx = c.i * CELL, cz = -c.j * CELL, x = p.x - cx, y = cz - p.z, r = c.rows; if (x < -most || y < -most || x > CELL + most || y > CELL + most) continue;
      const lo = v => Math.max(0, Math.floor((v - most) / PATCH)), hi = v => Math.min(SIDE - 1, Math.floor((v + most) / PATCH));
      for (let a = lo(x); a <= hi(x); a++) for (let b = lo(y); b <= hi(y); b++) {
        const part = a * SIDE + b, at = part * 2, from = c.start[at]; if (from === c.start[at + 2]) continue; const mx = cx + (a + .5) * PATCH, mz = cz - (b + .5) * PATCH, gap = Math.hypot(mx - p.x, mz - p.z); if (gap > most + 71 || !this.sees(planes, mx, 8, mz, 85 + gap * .04)) continue;
        const to = c.start[at + (Math.hypot(gap - 71, p.y) < SHORT * scale || gap < 71 && p.y < SHORT * scale ? 2 : 1)]; for (let q = from; q < to; q++) put(r, q * ROW, cx, cz);
        if (gap < close + 71 && p.y < close) for (let q = c.home[part]; q < c.home[part + 1]; q++) {   // row houses near the camera get their small parts
          const o = q * HOME, l = c.homes[o + 3] / 2, X = cx + c.homes[o] + Math.sin(c.homes[o + 2]) * l, Z = cz - c.homes[o + 1] + Math.cos(c.homes[o + 2]) * l; if (Math.hypot(X - p.x, Z - p.z) > close + l) { if (c.dressed.size > 160) c.dressed.delete(q); continue; }
          let rows = c.dressed.get(q); if (!rows) c.dressed.set(q, rows = dress(c.homes, o, ROW)); if (this.sees(planes, X, 6, Z, 11 + l)) for (let i = 0; i < rows.length; i += ROW) put(rows, i, cx, cz);
        }
        if (mine && gap < mine + 71 && p.y < mine + 40) for (let q = c.house[part]; q < c.house[part + 1]; q++) {   // ordinary houses near the camera get sills, lintels and cornices as shapes
          const o = q * HOUSE, H = c.houses, l = H[o + 3] / 2, X = cx + H[o] + Math.sin(H[o + 2]) * l, Z = cz - H[o + 1] + Math.cos(H[o + 2]) * l, away = Math.hypot(X - p.x, Z - p.z); if (away > mine + l || (p.x - X) * Math.cos(H[o + 2]) - (p.z - Z) * Math.sin(H[o + 2]) < -.5) { if (c.trimmed.size > 120) c.trimmed.delete(q); continue; }   // not from behind
          let rows = c.trimmed.get(q); if (!rows) c.trimmed.set(q, rows = trimmed(H, o, ROW)); if (this.sees(planes, X, H[o + 4] / 2, Z, 4 + l + H[o + 4] / 2)) for (let i = 0; i < rows.length; i += ROW) put(rows, i, cx, cz);
        }
      }
    }
    for (const k of this.kinds) if (k) { faces += k.near.n * k.near.faces + k.far.n * k.far.faces; k.far.all = k.far.n; }
    for (let q = 0; q < kept; q += 4) { const r = late[q], o = late[q + 1], m = this.kinds[r[o]].far, n = m.n; m.n = m.all; add(m, r, o, late[q + 2], late[q + 3], 255); m.all = m.n; m.n = n; }
    late.length = kept; return faces;
  }
  sees(planes, x, y, z, r) { for (let i = 0; i < 4; i++) { const { normal: n, constant } = planes[i]; if (n.x * x + n.y * y + n.z * z + constant < -r) return false; } return true; }
}
