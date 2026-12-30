// Famous squares and what stands in them: statues, fountains, arches, flagstaffs, the rides of Coney Island, the Unisphere, the red steps of Times Square. The lit screens there are in screens.js.
// Data: site/data/squares.json, made by tools/places, whose build.py says what is measured and what was shaped by hand.
//
// Every part has a few versions, from detailed to plain. Each is drawn in one go, from a list of places that is written anew when the camera has moved a few metres. Large ones show from kilometres away and in the plain look too.
import * as THREE from 'three';
import { shared } from './railway.js';
import { unzip } from './shapes.js';
import { Screens } from './screens.js';
import { breath } from './helper.js';

const HERO = 1500, NIGHT = 128;   // metres: what is seen from further than this belongs to the skyline; the mark of a place that is lit up at night
// A place whose seed is 512 or more is level: with hills it stands as a whole at the height of the ground at its middle (hills.js, `place`), where others lean with the ground corner by corner.
const MADE = { MATT: 0, STONE: 1, BRONZE: 2, GOLD: 3, METAL: 4, WATER: 5, SPRAY: 6, REDGLASS: 7, LAMP: 8, FLAG: 9, LEAF: 10, ROCK: 11, WOOD: 12, GLASS: 13, NEON: 14, BLOCKS: 15, SIGN: 16, SEATS: 17, RIBS: 18, LAWN: 19, LIT: 20 };   // as in tools/places/kit.py

const PLACE = `
#define PLACED
attribute vec4 tint, spot, more; attribute float open; varying vec4 vTint, vMore; varying vec3 vOwn, vRaw, vSide; varying float vOpen, vFair; varying vec3 vEye; uniform float uNow;
  vec3 turned(vec3 p) { float c = cos(spot.z), s = sin(spot.z); return vec3(p.x * c + p.z * s, p.y, p.z * c - p.x * s); }
  /** Cloth in the wind: it hangs from its pole at x = 0. */
  vec3 waved(vec3 p) { float t = uNow * 3.1 + more.y * .7, a = min(p.x, 1.); p.z += a * (.17 * sin(p.x * 4.2 - t) + .07 * sin(p.x * 9.1 - t * 1.7 + p.y * 2.)); p.y -= p.x * p.x * .10 + a * .05 * sin(p.x * 3. - t * .8); return p; }`;
const LOOK = `varying float vFair; varying vec4 vTint, vMore; varying vec3 vOwn, vRaw, vSide; varying float vOpen; varying vec3 vEye; uniform float uDay, uNow, uLamps; uniform vec3 uHaze, uSkyTop;
  float dice(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
  float cloud(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(dice(i), dice(i + vec3(1,0,0)), f.x), mix(dice(i + vec3(0,1,0)), dice(i + vec3(1,1,0)), f.x), f.y), mix(mix(dice(i + vec3(0,0,1)), dice(i + vec3(1,0,1)), f.x), mix(dice(i + vec3(0,1,1)), dice(i + 1.), f.x), f.y), f.z); }
  /** Noise with bumps \`size\` metres wide, which fades to its middle where a pixel is too large for it. */
  float grain(vec3 p, float size, float fine) { float k = 1. - smoothstep(.3, .9, fine / size); return k > 0. ? mix(.5, cloud(p / size), k) : .5; }
  float joint(float x, float every, float wide, float w) { float d = abs(x - floor(x / every + .5) * every); return clamp((wide * .5 - d) / w + .5, 0., 1.) * clamp(wide / w, 0., 1.); }
  vec3 mirrored(vec3 r) { vec3 up = mix(uHaze, uSkyTop, 1. - exp(-max(r.y, 0.) * 2.4)), low = vec3(.12, .115, .105) * (.7 + .6 * cloud(r * 5.)); return mix(vec3(.02, .024, .034), mix(low, up, smoothstep(-.08, .12, r.y)), uDay); }
  vec3 stars(vec2 p, float w) {   // the flag of the United States, 1.9 wide and 1 high
    vec3 red = vec3(.47, .012, .030), white = vec3(.80, .79, .76), blue = vec3(.012, .022, .115); float k = clamp(p.y * 13., 0., 12.99), f = fract(k), e = clamp(w * 13., .02, .5); vec3 c = mix(red, white, abs(step(1., mod(k, 2.)) - smoothstep(1. - e, 1., f) * .5)); c = mix(c, red * .55 + white * .45, smoothstep(.25, .8, w * 13.));
    if (p.x < .76 && p.y > .4615) { vec2 g = vec2(p.x / .76 * 6., (p.y - .4615) / .5385 * 5.); vec2 a = fract(g) - .5, b = fract(g + .5) - .5; float d = min(length(a), g.x > .5 && g.x < 5.5 && g.y > .5 && g.y < 4.5 ? length(b) : 1.); c = mix(blue, white, mix(1. - smoothstep(.16, .22 + w * 6., d), .2, smoothstep(.05, .16, w * 6.))); } return c; }`;

/** A material that draws a part wherever the list says. */
function placed(m, uniforms) {
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms); const own = m.isMeshDepthMaterial;
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${PLACE}`).replace('#include <beginnormal_vertex>', `vec3 way = normal; if (tint.a * 255. > ${MADE.FLAG - .5} && tint.a * 255. < ${MADE.FLAG + .5}) { float t = uNow * 3.1 + more.y * .7; way = normalize(vec3(-.6 * cos(position.x * 4.2 - t) * min(position.x * 2., 1.), 0., 1.)) * sign(normal.z); } vec3 objectNormal = turned(way);`)
      .replace('#include <begin_vertex>', `float made = floor(tint.a * 255. + .5); vec3 raw = made == ${MADE.FLAG}. ? waved(position) : position; vec3 transformed = turned(raw * spot.w) + vec3(spot.x, more.x, spot.y); vTint = vec4(tint.rgb, made); vMore = vec4(more.x, mod(more.y, 512.), more.zw); vOwn = position * spot.w; vRaw = position; { vec3 e = cameraPosition - (modelMatrix * vec4(spot.x, more.x, spot.y, 1.)).xyz; float c = cos(spot.z), s = sin(spot.z); vEye = vec3(e.x * c - e.z * s, e.y, e.z * c + e.x * s); } vSide = ${own ? 'vec3(0.)' : 'normal'}; vOpen = open; { vec2 at = (modelMatrix * vec4(spot.x, 0., spot.y, 1.)).xz; vFair = step(abs(at.x + 2640.), 620.) * step(abs(at.y - 17330.), 260.); }`);
    if (own) { s.vertexShader = s.vertexShader.replace(/vec3 way = normal;[^\n]*/, ''); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vTint;').replace('#include <map_fragment>', `if (vTint.a > ${MADE.WATER - .5} && vTint.a < ${MADE.SPRAY + .5}) discard;`); return; }
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${LOOK}`).replace('#include <color_fragment>', `
        if (vMore.w > 0. && vOwn.y < -.02) { vec3 hole = vEye + (vOwn - vEye) * (vEye.y / (vEye.y - vOwn.y)); if (abs(hole.x) > floor(vMore.w) * .05 || abs(hole.z) > fract(vMore.w) * 100.) discard; }   // what is sunk into the ground shows only through its own hole
        int made = int(vTint.a + .5); vec3 base = pow(vTint.rgb, vec3(2.2)), glow = vec3(0.), P = vOwn + vMore.y * 3.7; float shine = 0., clear = 1., night = 1. - uDay, fine = length(fwidth(vOwn)) * .7, tilt = 0.;   // fine: metres to a pixel
        vec3 out_ = normalize((vec4(normalize(vNormal) * (gl_FrontFacing ? 1. : -1.), 0.) * viewMatrix).xyz); vec3 bumpy = vec3(0.);
        if (made == ${MADE.STONE} || made == ${MADE.BLOCKS} || made == ${MADE.ROCK}) {
          float speck = grain(P, .012, fine) - .5, spot_ = grain(P, .05, fine) - .5, big = grain(P, .7, fine) - .5, run = grain(vec3(P.x * 5., P.y * .45, P.z * 5.), 1., fine) - .5; base *= 1. + .34 * speck + .12 * spot_ + .16 * big;
          base *= 1. - .26 * smoothstep(.02, .42, run) * (1. - abs(out_.y)); base = mix(base, base * vec3(.62, .60, .56), (1. - vOpen) * .7);   // rain leaves dark streaks, and dirt stays in corners
          if (made == ${MADE.BLOCKS}) { bool wall = abs(out_.y) < .6; vec2 g = wall ? vec2(dot(vOwn.xz, normalize(vec2(-vSide.z, vSide.x) + 1e-5)), vOwn.y) : vOwn.xz; float row = floor(g.y / .62); float w = max(fine, .004), j = max(joint(g.y, .62, .016, w), joint(g.x + mod(row, 2.) * .66, 1.32, .014, w)); base *= (1. - .5 * j) * (1. + .16 * (dice(vec3(floor((g.x + mod(row, 2.) * .66) / 1.32 + .5), row, 3.)) - .5)); }
          if (made == ${MADE.ROCK}) { base *= .78 + .5 * grain(P, .22, fine); bumpy = vec3(grain(P, .09, fine), grain(P + 7., .09, fine), grain(P + 13., .09, fine)) - .5; }
        } else if (made == ${MADE.BRONZE}) {   // brown where hands and rain keep it clean, green where water stands and runs
          float run = grain(vec3(P.x * 9., P.y * 1.1, P.z * 9.), 1., fine), age = grain(P, .35, fine); float green = smoothstep(.42, .85, .30 * run + .34 * age + .40 * max(out_.y, 0.) + .28 * (1. - vOpen) + .06); base = mix(base, vec3(.135, .235, .185), green * .55) * (.74 + .28 * grain(P, .03, fine)); shine = .55 * (1. - .75 * green);
        } else if (made == ${MADE.GOLD}) { base *= .86 + .2 * grain(P, .3, fine); shine = 1.; }
        else if (made == ${MADE.METAL}) shine = .45;
        else if (made == ${MADE.MATT}) base *= .94 + .12 * grain(P, .6, fine);
        else if (made == ${MADE.WOOD}) base *= .72 + .56 * grain(vec3(P.x * 1.5, P.y * 14., P.z * 1.5) * (abs(out_.y) > .7 ? vec3(1., .1, 9.) : vec3(1.)), 1., fine);
        else if (made == ${MADE.LEAF}) { base *= .55 + .9 * grain(P, .11, fine) * (.5 + .5 * vOpen); bumpy = vec3(grain(P, .07, fine), grain(P + 7., .07, fine), grain(P + 13., .07, fine)) - .5; bumpy *= 1.6; }
        else if (made == ${MADE.WATER}) {
          vec2 p = vOwn.xz; float t = uNow * 1.6, k = 1. - smoothstep(.04, .5, fine); bumpy = vec3(cloud(vec3(p * 3.1, t)) + .5 * cloud(vec3(p * 9., t * 1.7)) - .75, 0., cloud(vec3(p.yx * 3.1 + 9., t)) + .5 * cloud(vec3(p.yx * 9. + 4., t * 1.7)) - .75) * .26 * k; shine = 1.7; base *= .8 + .4 * cloud(vec3(p * 1.7, t * .3));
        } else if (made == ${MADE.SPRAY}) {   // water in the air: white, with holes that fall
          float t = uNow * 5.5, a = cloud(vec3(vOwn.x * 9., vOwn.y * 3. + t, vOwn.z * 9.)), b = cloud(vec3(vOwn.x * 23., vOwn.y * 8. + t * 2.7, vOwn.z * 23.)); clear = mix(smoothstep(.34, .70, a * .62 + b * .38 + .10), .5, smoothstep(.03, .10, fine)) * vTint.r * .85; base = vec3(.80, .86, .90); glow = base * .10 * uDay;
        } else if (made == ${MADE.REDGLASS}) { float run = grain(vec3(P.x * .8, P.y * 9., P.z * 3.), 1., fine); glow = base * mix(.55, .20, uDay) * (.75 + .5 * run); shine = .6; }
        else if (made == ${MADE.LAMP}) { glow = base * mix(1.9, .10, uDay); base = base * .4 + .3; }
        else if (made == ${MADE.NEON}) { float chase = .55 + .45 * sin(vOwn.x * 1.3 + vOwn.y * 1.7 + vOwn.z * 1.3 - uNow * 4. + vMore.y); glow = base * mix(1.6, .42, uDay) * chase; }
        else if (made == ${MADE.SIGN}) glow = base * mix(1.5, .10, uDay);
        else if (made == ${MADE.FLAG}) { base = stars(vRaw.xy, length(fwidth(vRaw.xy)) * .7) * (.9 + .2 * out_.y); glow = base * .22 * uDay; }
        else if (made == ${MADE.SEATS}) { float up = max(abs(out_.y), .2), k = 1. - smoothstep(.10, .55, fine), row = fract(vOwn.y / .42); base *= mix(1., (.50 + .80 * smoothstep(.30, .42, row) * (1. - smoothstep(.90, 1., row))) * (.80 + .40 * dice(floor(vec3(P.x / .55, vOwn.y / .42, P.z / .55)))), k) * (.90 + .20 * grain(P, 7., fine)); }   // rows of seats, one step up after the other
        else if (made == ${MADE.RIBS}) { base *= (1. - .42 * joint(vOwn.y, .9, .28, max(fine, .02))) * (.92 + .16 * grain(P, 5., fine)); shine = .30; }   // slats
        else if (made == ${MADE.LAWN}) { float s = grain(P, 6., fine) * .5 + grain(P, 1.1, fine) * .3 + grain(P, .13, fine) * .2; base *= .74 + .52 * s; base = mix(base, base * vec3(1.35, 1.12, .8), .35 * smoothstep(.5, .8, grain(P + 40., 3.1, fine))); }
        else if (made == ${MADE.GLASS}) shine = 1.;
        else if (made == ${MADE.LIT}) { shine = 1.; glow = vec3(1., .74, .42) * night * .24 * (.45 + .95 * grain(P, .8, fine)); }   // glass with lamps burning behind it at night
        diffuseColor.rgb = base * mix(vec3(.17, .20, .28), vec3(1.), uDay); diffuseColor.a = clear * vMore.z;`)
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = normalize(normal + mat3(viewMatrix) * bumpy);')
      .replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= .30 + .70 * vOpen; reflectedLight.directDiffuse *= .62 + .38 * vOpen;')
      .replace('#include <opaque_fragment>', `
        { vec3 v = normalize((vec4(-vViewPosition, 0.) * viewMatrix).xyz), n = normalize((vec4(normal, 0.) * viewMatrix).xyz);
          if (night > 0.) { glow += base * vec3(1., .66, .34) * night * uLamps * (.05 + .13 * max(n.y, 0.) * (1. - smoothstep(3.5, 7., vOwn.y)));   /* a lamp stands 4 to 8 m high and lights nothing that lies above it: roofs and decks over highways were pale at night */ if (vMore.y > ${NIGHT - .5} && made != ${MADE.LEAF}) glow += base * vec3(1., .80, .55) * night * vOpen * (.24 + .46 * max(dot(n, normalize(vec3(-v.x, -.55, -v.z))), 0.)); }   // the street's lamps, and floodlights from below
          if (night > 0. && vFair > .5) {   // a fairground at night: every ride floodlit in its own colour, and rows of bulbs along the steel. Made up: where the bulbs sit.
            glow += base * vec3(1., .86, .66) * night * (.30 + .40 * vOpen);
            if (made == ${MADE.METAL} || vMore.y > ${NIGHT - .5}) { float along = dot(vOwn, vec3(1.1, 1.3, .9)) / .55, dots = pow(.5 + .5 * cos(6.2832 * along), 8.), far = smoothstep(.04, .22, fine); glow += vec3(1., .84, .52) * night * mix(1.5 * dots, .40, far) * (made == ${MADE.METAL} ? 1. : .55) * (.65 + .35 * sin(uNow * 2.2 + floor(along) * 1.7)); } }
          if (shine > 0.) { vec3 r = reflect(v, n); float edge = pow(1. - max(dot(-v, n), 0.), 4.), open = clamp(dot(reflectedLight.directDiffuse, vec3(1.)) / max(dot(diffuseColor.rgb, vec3(.6)), .004), 0., 1.) * uDay; vec3 seen = mirrored(r) * (.35 + .65 * vOpen), sun = vec3(1., .92, .78) * open * pow(max(dot(r, uSunWay), 0.), made == ${MADE.WATER} ? 160. : 22.);
            if (made == ${MADE.WATER}) { float high = smoothstep(25., 160., cameraPosition.y) * uDay; seen = mix(seen, vec3(dot(seen, vec3(.30, .55, .15))) * vec3(.80, .98, 1.) * .40, high * .9); }   // from the air a basin shows its dark bottom, not the blue of the sky, as in water.js
            if (made == ${MADE.GOLD}) outgoingLight = outgoingLight * .75 + pow(vTint.rgb, vec3(2.2)) * (seen * 1.05 + sun * 1.5); else if (made == ${MADE.BRONZE}) outgoingLight += (seen * .16 * (.35 + edge) + sun * .22) * shine; else { outgoingLight = mix(outgoingLight, seen, clamp(shine * (.12 + .60 * edge), 0., .95)); outgoingLight += sun * shine * .5; } }
        }
        outgoingLight += glow;
        #include <opaque_fragment>`);
  }; return m;
}

/** The corners of one version of a part, as tools/places/kit.py packs them. */
function shaped(bytes, at, [size, n, faces], tones) {
  const two = (from, i, n) => bytes[from + i] | bytes[from + n + i] << 8, P = new Float32Array(n * 3), N = new Float32Array(n * 3), C = new Uint8Array(n * 4), I = new Uint16Array(faces * 3); let p = at;
  for (let d = 0; d < 3; d++, p += n * 2) { let v = 0; const to = [0, 2, 1][d], k = d === 1 ? -size : size; for (let i = 0; i < n; i++) { const z = two(p, i, n); v += z & 1 ? -(z + 1) / 2 : z / 2; P[i * 3 + to] = v * k; } }   // the map's north is -z here
  for (let i = 0; i < n; i++) C.set(tones[bytes[p + i]], i * 4); p += n; const O = bytes.slice(p, p + n); p += n;
  for (let i = 0, top = -1; i < faces * 3; i++) { I[i] = top + 1 - two(p, i, faces * 3); if (I[i] > top) top = I[i]; } p += faces * 6;
  for (let i = 0; i < I.length; i += 3) { const [a, b, c] = [I[i] * 3, I[i + 1] * 3, I[i + 2] * 3], ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx; for (const q of [a, b, c]) { N[q] += x; N[q + 1] += y; N[q + 2] += z; } }
  for (let i = 0; i < n * 3; i += 3) { const l = Math.hypot(N[i], N[i + 1], N[i + 2]) || 1; N[i] /= l; N[i + 1] /= l; N[i + 2] /= l; }
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); g.setAttribute('tint', new THREE.BufferAttribute(C, 4, true)); g.setAttribute('open', new THREE.BufferAttribute(O.map(v => Math.min(255, v * 1.0625)), 1, true)); g.setIndex(new THREE.BufferAttribute(I, 1)); return [g, p];
}

const HOLE = new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2);   // the opening of a sunk part, seen only by hills.js

export class Places {
  /** `lamps`: how much of the street lamps' light reaches these things; in the middle of a plaza it is less than at a curb (by eye). */
  constructor(base, small, file = 'squares.json', lamps = 1) {
    this.file = file; this.base = base; this.small = small; this.object = new THREE.Group(); this.object.visible = false; this.now = { value: 0 }; this.most = 1; this.budget = small ? 60000 : 150000; this.fit = 1; this.parts = []; this.was = { x: 1e9, y: 0, z: 0, way: new THREE.Vector3() }; this.seen = new THREE.Frustum(); this.mix = new THREE.Matrix4(); this.way = new THREE.Vector3();
    const uniforms = { uDay: shared.uDay, uHaze: shared.uHaze, uSkyTop: shared.uSkyTop, uNow: this.now, uLamps: { value: lamps } };
    this.material = placed(new THREE.MeshLambertMaterial({ alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }), uniforms); this.cast = placed(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), uniforms); this.hole = new THREE.MeshBasicMaterial({ color: 0xff00ff, transparent: true, opacity: 0, blending: THREE.NoBlending, depthTest: false, depthWrite: false, side: THREE.DoubleSide, toneMapped: false, fog: false }); this.hole.flat = true;
  }
  /** `after`, if set, is a promise: nothing is asked for before (on computers, the drawn buildings of the first view). */
  async load() {
    await this.after; const d = await fetch(this.base + this.file).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }), bytes = await unzip(d.data); await this.take(d, bytes); this.was.x = 1e9; this.changed = true;
  }
  async take(d, bytes) {
    const tones = d.tones.map(([c, made]) => [...[0, 2, 4].map(i => parseInt(c.slice(i, i + 2), 16)), made]); let at = 0;
    this.parts = d.parts.map(([name, ...versions]) => ({ name, far: versions.at(-1)[3], list: [], versions: versions.map(v => { const from = at; at += v[1] * 8 + v[2] * 6; return { from, about: v, far: v[3], faces: v[2], n: 0 }; }) })); this.bytes = bytes; this.tones = tones;
    for (const [part, x, y, z, turn, scale, seed] of d.put) this.parts[part].list.push({ x, y, z, turn: turn * Math.PI / 180, scale, seed });
    if (d.screens?.length) { await breath(); const s = new Screens(d.screens, this.small); if (d.boards?.length) { await breath(); s.hang(d.boards); } this.screens = s; this.object.add(s.object); }
  }
  /** A version is unpacked when it is first needed. */
  mesh(p, v) {
    if (v.mesh) return v.mesh; const [g] = shaped(this.bytes, v.from, v.about, this.tones); g.computeBoundingSphere(); if (p.sunk === undefined) { const a = g.attributes.position.array; let x = 0, z = 0, low = 0; for (let i = 0; i < a.length; i += 3) if (a[i + 1] < -.02) { x = Math.max(x, Math.abs(a[i])); z = Math.max(z, Math.abs(a[i + 2])); low = Math.min(low, a[i + 1]); } p.pit = low < -1 && x > 1 && z > 1; p.sunk = Math.ceil(x * 20) + z / 100; } if (p.pit && !p.holes) p.holes = p.list.map(s => { const h = new THREE.Mesh(HOLE, this.hole); h.position.set(s.x, 0, -s.y); h.rotation.y = s.turn; h.scale.set(Math.floor(p.sunk) * .05 * s.scale, 1, (p.sunk % 1) * 100 * s.scale); h.renderOrder = -1; h.layers.set(1); h.visible = false; h.updateMatrix(); h.matrixAutoUpdate = false; this.object.add(h); return h; });   // with hills (hills.js) the ground has a depth of its own and would cover what is sunk: a real pit (not a foot that reaches a hand's width into the ground) is marked in the picture of flat things, as cuts.js does, and the ground leaves it out
    /* half the width and depth of its hole, in one number */ p.size ??= g.boundingSphere.center.length() + g.boundingSphere.radius;
    for (const name of ['spot', 'more']) { const a = new THREE.InstancedBufferAttribute(new Float32Array(Math.max(1, p.list.length) * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); }
    g.instanceCount = 0; const m = v.mesh = new THREE.Mesh(g, this.material); m.frustumCulled = m.visible = false; m.receiveShadow = !this.small; m.castShadow = true; m.customDepthMaterial = this.cast; this.object.add(m); return m;
  }
  /** `on`: the realistic look; without it only the large ones show. D: metres from the camera to what it looks at. */
  update(camera, on, D, ms) {
    this.now.value = ms / 1000 % 3600; if (!this.asked && D < 60000) { this.asked = true; this.load().catch(() => setTimeout(() => this.asked = false, 8000)); } if (!this.parts.length) return;
    this.object.visible = D < 60000; if (!this.object.visible) return; this.screens?.update(camera, on, ms); if (this.screens?.changed) { this.screens.changed = false; this.changed = true; } const p = camera.position, w = this.was, way = this.way; camera.getWorldDirection(way); if (w.on === on && w.fov === camera.projectionMatrix.elements[0] && w.most === this.most && Math.abs(p.x - w.x) + Math.abs(p.y - w.y) + Math.abs(p.z - w.z) < 2 + p.y * .01 && way.dot(w.way) > .9995) return;
    Object.assign(w, { x: p.x, y: p.y, z: p.z, fov: camera.projectionMatrix.elements[0], most: this.most, on }); w.way.copy(way); this.seen.setFromProjectionMatrix(this.mix.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const ox = Math.round(p.x / 50) * 50, oz = Math.round(p.z / 50) * 50; for (let i = 0; i < 4; i++) { this.faces = this.list(p, ox, oz, on); if (this.faces > this.budget && this.fit > .4) this.fit *= .85; else { if (this.faces < this.budget * .6) this.fit = Math.min(1, this.fit * 1.05); break; } }
    for (const q of this.parts) if (q.holes) q.holes.forEach((h, i) => h.visible = !!q.list[i].shown);
    for (const q of this.parts) for (const v of q.versions) if (v.mesh) { const m = v.mesh; m.visible = v.n > 0; if (!v.n) continue; m.position.set(ox, 0, oz); m.geometry.instanceCount = v.n; for (const k of ['spot', 'more']) { const a = m.geometry.attributes[k]; a.clearUpdateRanges(); a.addUpdateRange(0, v.n * 4); a.needsUpdate = true; } }
  }
  /** Unpacks no more parts than fit between two pictures, and leaves the others for the next ones. */
  list(p, ox, oz, on) {
    let faces = 0; const from = performance.now(), full = v => !v.mesh && performance.now() - from > 10 && (this.was.x = 1e9); const reach = this.fit * this.most * (this.small ? .7 : 1);
    for (const q of this.parts) {
      for (const v of q.versions) v.n = 0; if (q.holes) for (const s of q.list) s.shown = false; if (!on && q.far < HERO) continue;
      for (const s of q.list) {
        const X = s.x, Z = -s.y, d = Math.sqrt((X - p.x) ** 2 + (Z - p.z) ** 2 + (p.y - s.z) ** 2), k = (q.far < HERO ? reach : this.small ? .8 : 1) * s.scale, far = q.far * k; if (d > far) continue; if (q.size === undefined) { if (full(q.versions[0])) continue; this.mesh(q, q.versions[0]); }
        const r = q.size * s.scale + 6 + d * .03; if (!this.sees(X, s.z, Z, r)) continue; let i = 0; while (i < q.versions.length - 1 && d > q.versions[i].far * (this.small ? .7 : 1) * this.fit * s.scale) i++; const v = q.versions[i]; if (full(v)) continue; const m = this.mesh(q, v), o = v.n++ * 4, a = m.geometry.attributes.spot.array, b = m.geometry.attributes.more.array;
        a[o] = X - ox; a[o + 1] = Z - oz; a[o + 2] = s.turn; a[o + 3] = s.scale; b[o] = s.z; b[o + 1] = s.seed; b[o + 2] = Math.min(1, (far - d) / (far * .12)); b[o + 3] = q.sunk; faces += v.faces; if (q.holes) s.shown = b[o + 2] >= 1;
      }
    } return faces;
  }
  sees(x, y, z, r) { for (let i = 0; i < 4; i++) { const { normal: n, constant } = this.seen.planes[i]; if (n.x * x + n.y * y + n.z * z + constant < -r) return false; } return true; }
}
