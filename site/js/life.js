// Life in the streets near the camera: cars, taxis, buses and bikes that drive in their lanes and stop at red lights, and people who walk, wait and cross. All of them are invented (life-moves.js).
//
// The model knows where everyone is every half second. Each list below holds the last four of those places for everybody in view, and the vertex shader runs a smooth curve through them, turns the wheels by the
// metres gone and moves arms and legs in step, so nobody's feet slide. The lists are written anew at each step and when the camera turns; other frames only move the clock.
import * as THREE from 'three';
import { shared } from './railway.js';
import { PLACE, placed, tones } from './things.js';
import { SUNK } from './street-shapes.js';
import { MADE, shared as shape } from './thing-shapes.js';
import { CLOTH, HAS, LED, PART, RIDE, busShape, cyclist, person } from './life-shapes.js';
import { AHEAD, BIKE, BUS, Moves, STEP } from './life-moves.js';

const KINDS = [9, 10, 11, 12, 13, BUS], WHEELS = { 9: [-1.40, 1.42, .335], 10: [-1.36, 1.38, .37], 11: [-1.62, 1.95, .35], 12: [-2.05, 2.62, .40], 13: [-1.40, 1.42, .335], [BUS]: [-2.75, 3.55, .50] };
/** All that moves, for City.warm(). */
export const LIVE = [0, BIKE, ...KINDS];
//             half length and width, front lamps: ahead, up, aside; tail lamps: behind, up, aside
const BODY = { 9: [2.38, .92, 2.26, .68, .66, 2.32, .84, .66], 10: [2.30, .94, 2.18, .82, .70, 2.26, .96, .70], 11: [2.84, .98, 2.70, .88, .74, 2.86, 1.04, .84], 12: [3.62, 1.12, 3.56, .82, .80, 3.64, .90, .92], 13: [2.38, .92, 2.26, .68, .66, 2.32, .84, .66], [BUS]: [6.1, 1.28, 6.10, .78, 1.0, 6.10, .84, 1.06], [BIKE]: [.85, .25, .45, .95, 0, .30, .82, 0] };
const SPLINE = `uniform float uPart;
  vec4 along(vec4 a, vec4 b, vec4 c, vec4 d) { float u = uPart, s = 1. - u; return (a * s * s * s + b * (3. * u * u * u - 6. * u * u + 4.) + c * (-3. * u * u * u + 3. * u * u + 3. * u + 1.) + d * u * u * u) / 6.; }
  vec4 pace(vec4 a, vec4 b, vec4 c, vec4 d) { float u = uPart, s = 1. - u; return (-a * s * s + b * (3. * u * u - 4. * u) + c * (-3. * u * u + 2. * u + 1.) + d * u * u) / ${(2 * STEP).toFixed(2)}; }`;
const mixing = { alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };   // as in things.js: covering only some of a pixel's samples needs no sorting
const swap = (s, a, b) => { if (!s.includes(a)) throw new Error('life.js: the shader of things.js has changed: ' + a); return s.replace(a, b); };

/** The material of parked cars, on the move. */
function moving(m, uniforms) {
  placed(m, uniforms); const was = m.onBeforeCompile, own = m.isMeshDepthMaterial;
  m.onBeforeCompile = s => {
    was(s); let v = s.vertexShader; v = swap(v, 'attribute vec4 tint, spot, tone;', `attribute vec4 tint, tone, a0, a1, a2, a3, kin; attribute vec2 spin; vec4 spot; float gone; ${SPLINE}
      void go() { vec4 p = along(a0, a1, a2, a3); spot = vec4(p.xyz, 0.); gone = p.w; }
      vec3 rolled(vec3 p) { if (spin.y > 0.) { float a = -mod(gone, 6.2831853 * spin.y) / spin.y, c = cos(a), n = sin(a); vec2 q = p.xy - spin; p.xy = spin + vec2(q.x * c - q.y * n, q.x * n + q.y * c); } return p; }`);
    v = own ? swap(v, 'float made = floor(', 'go(); float made = floor(') : swap(v, 'vec3 objectNormal = turned(normal);', 'go(); vec3 objectNormal = turned(normal);'); v = swap(v, 'turned(position)', 'turned(rolled(position))');
    // Nobody wants to look at a car from within: it fades when the camera gets inside.
    if (!own) v = swap(v, 'vRay = position', 'vOwn.w = made > 17.5 ? kin.z : mix(kin.x, kin.y, uPart); vec3 by = vec3(abs(eye.x * c - eye.z * n) - kin.w, eye.y - (kin.w > 3.2 ? 3.3 : 1.6), abs(eye.z * c + eye.x * n) - 1.); vTone.a *= smoothstep(.1, 1.4, length(max(by, 0.))); vRay = position'); s.vertexShader = v; if (own) return;
    s.fragmentShader = swap(swap(s.fragmentShader, 'vec3 sky(vec3 r)', `
      /** The amber sign of a bus: a letter for the borough and two digits, in dots. Routes are made up. */
      vec3 dots(vec3 p, vec3 way, float route, float fine) {
        bool ends = abs(way.x) > abs(way.z); float high = ends ? p.x > 0. ? .26 : .22 : .18, low = ends ? p.x > 0. ? 2.44 : 2.10 : 2.40, u = ends ? (p.x > 0. ? -p.z : p.z) : (p.x - 3.) * sign(p.z), cell = high / 7.; vec2 g = vec2(u / cell + 5.5, (p.y - low) / cell - 1.), i = floor(g);
        if (i.x < 0. || i.x > 10. || i.y < 0. || i.y > 4.) return vec3(.0); float at = floor(i.x / 4.); int x = int(i.x - at * 4.), y = int(i.y); if (x > 2) return vec3(0.); float n = mod(route, 128.); int d = at < .5 ? route > 127.5 ? 10 : 11 : at < 1.5 ? int(floor(n / 10.)) % 10 : int(mod(n, 10.));
        int glyph = d == 0 ? 31599 : d == 1 ? 11415 : d == 2 ? 29671 : d == 3 ? 29647 : d == 4 ? 23497 : d == 5 ? 31183 : d == 6 ? 31215 : d == 7 ? 29257 : d == 8 ? 31727 : d == 9 ? 31695 : d == 10 ? 24429 : 27566;
        float on = float(glyph >> (y * 3 + 2 - x) & 1); vec2 f = fract(g) - .5; return vec3(1., .52, .06) * on * mix(1. - smoothstep(.30, .48, length(f)), .62, clamp(fine / cell * 1.4, 0., 1.)); }
      vec3 sky(vec3 r)`), 'diffuseColor.rgb = base * mix(vec3(.17', `if (made == ${MADE.LENS}) glow = vec3(1., .95, .84) * (vOwn.x > 0. ? mix(1.7, .30, uDay) : 0.);
        else if (made == ${MADE.TAIL}) glow = vec3(1., .035, .02) * (night * .45 + vOwn.w * mix(1.3, .85, uDay)); else if (made == ${LED}) glow = dots(vOwn.xyz, way, vOwn.w, fine) * mix(1.5, 1.1, uDay);
        diffuseColor.rgb = base * mix(vec3(.17`);
  }; return m;
}

const PERSON = `attribute vec4 limb, a0, a1, a2, a3, high, look0, look1, look2, look3; uniform float uNow; ${SPLINE} varying vec4 vRest, vWho; varying vec3 vCloth;
  vec2 bend(vec2 p, vec2 at, float a) { float c = cos(a), s = sin(a); p -= at; return at + vec2(p.x * c - p.y * s, p.x * s + p.y * c); }
  vec2 spun(vec2 n, float a) { float c = cos(a), s = sin(a); return vec2(n.x * c - n.y * s, n.x * s + n.y * c); }
  vec3 P, M; vec4 stand;
  void body() {
    int part = int(limb.x + .5), slot = int(limb.y + .5), need = int(limb.z + .5), has = int(look0.a * 255. + .5); float side = limb.w > 127. ? 1. : -1., seed = look2.a * 255.; bool skirt = (has >> ${HAS.SKIRT} & 1) == 1, bare = (has >> ${HAS.SHORT} & 1) == 1, coat = (has >> ${HAS.COAT} & 1) == 1, phone = (has >> ${HAS.PHONE} & 1) == 1;
    stand = along(a0, a1, a2, a3); vec4 v = pace(a0, a1, a2, a3); float amp = clamp(length(v.xy) / 1.3, 0., 1.25), tall = .82 + look1.a * .30, broad = .90 + fract(seed * .37) * .22, way = stand.w / (1.42 * tall) * 6.2831853; P = position; M = normal;
    if (need > 0 && (has >> (need - 1) & 1) == 0) { P = vec3(0., 1., 0.); }
    #ifdef RIDER
      float turn = -mod(stand.w, 4.6) / 4.6 * 6.2831853 + (side > 0. ? 0. : 3.14159265); vec2 hub = vec2(${RIDE.crank}), pedal = hub + ${RIDE.arm} * vec2(cos(turn), sin(turn)), hip = vec2(${RIDE.hip[0].toFixed(3)}, ${(RIDE.hip[1] - .03).toFixed(3)}), foot = pedal + vec2(-.05, .10), to = foot - hip;
      float d = min(length(to), .905), a = acos(clamp((.45 * .45 + d * d - .46 * .46) / (2. * .45 * d), -1., 1.)), dir = atan(to.y, to.x) + a; vec2 knee = hip + .45 * vec2(cos(dir), sin(dir)); if (part == ${PART.THIGH} || part == ${PART.SHIN}) { vec2 from = part == ${PART.THIGH} ? hip : knee, end = part == ${PART.THIGH} ? knee : foot, t = normalize(end - from), side_ = vec2(t.y, -t.x); P.xy = mix(from, end, position.y) + side_ * position.x; M.xy = normalize(t * normal.y * .1 + side_ * normal.x + 1e-5) * length(normal.xy); }
      else if (part == ${PART.FOOT}) P.xy = pedal + position.xy + vec2(0., .05); else if (part == ${PART.CRANK}) { P.xy = hub + position.xy * vec2(1., 0.) - position.y * ${RIDE.arm} * vec2(cos(turn), sin(turn)); }
      else if (part == ${PART.WHEEL}) { vec2 at = limb.w > 127. ? vec2(${RIDE.front}) : vec2(${RIDE.back}); float r = -mod(stand.w, ${(2 * Math.PI * RIDE.r).toFixed(4)}) / ${RIDE.r}; P.xy = bend(position.xy, at, r); M.xy = spun(normal.xy, r); }
    #else
      float right = way, thR = amp * (.38 * sin(right) + .05), thL = amp * (.05 - .38 * sin(right)), knR = amp * (.10 + .84 * pow(max(cos(right + .35), 0.), 1.4)) + .03, knL = amp * (.10 + .84 * pow(max(-cos(right + .35), 0.), 1.4)) + .03, th = side > 0. ? thR : thL, kn = side > 0. ? knR : knL;
      float low = max(.40 * cos(thR) + .50 * cos(thR - knR), .40 * cos(thL) + .50 * cos(thL - knL)) - .90; vec2 hip = vec2(0., .90);   // the leg that stands carries the body, which dips when the legs are spread
      if (part == ${PART.LEG}) {
        float flat_ = (kn - th) * .8, w = 1. - smoothstep(.05, .14, P.y); P.xy = bend(P.xy, vec2(-.01, .09), flat_ * w); M.xy = spun(M.xy, flat_ * w); w = 1. - smoothstep(.42, .56, position.y); P.xy = bend(P.xy, vec2(.005, .50), -kn * w); M.xy = spun(M.xy, -kn * w); w = 1. - smoothstep(.80, .97, position.y); P.xy = bend(P.xy, hip, th * w); M.xy = spun(M.xy, th * w); if (!skirt && !bare) { P.xz += normal.xz * .006; }
      } else if (part == ${PART.ARM}) {
        bool call = phone && side > 0.; float up = call ? .34 : -amp * .40 * sin(right) * side * (1. - .5 * fract(seed * .61)), fold = call ? 1.72 : .14 + amp * (.24 + .16 * sin(right) * -side), w = 1. - smoothstep(1.04, 1.20, position.y); if (coat) P += normal * .007;
        P.xy = bend(P.xy, vec2(-.004, 1.12), fold * w); M.xy = spun(M.xy, fold * w); w = 1. - smoothstep(1.32, 1.47, position.y); P.xy = bend(P.xy, vec2(-.008, 1.425), up * w); M.xy = spun(M.xy, up * w); P.z += side * (coat ? .008 : 0.) + side * w * .012;
      } else if (part == ${PART.SKIRT}) { float t = mix(thL, thR, smoothstep(-.10, .10, position.z)) * .62, w = 1. - smoothstep(.62, 1.02, position.y); t = position.x * t > 0. ? t : t * .45; P.xy = bend(P.xy, hip, t * w); }
      float twist = .10 * amp * sin(right) * smoothstep(.9, 1.4, position.y) * (part == ${PART.HEAD} ? .2 : 1.); if (part == ${PART.HEAD}) { twist += sin(uNow * .23 + seed) * sin(uNow * .11 + seed * 2.) * .55 * (phone ? .1 : 1.); if (phone) { P.xy = bend(P.xy, vec2(-.02, 1.50), -.38); M.xy = spun(M.xy, -.38); } }
      { float c = cos(twist), s = sin(twist); if (part != ${PART.LEG}) { P.xz = vec2(P.x * c + P.z * s, P.z * c - P.x * s); M.xz = vec2(M.x * c + M.z * s, M.z * c - M.x * s); } }
      if (part != ${PART.LEG}) P.x += max(0., position.y - .9) * .05 * amp; P.y += low; if (part != ${PART.HEAD}) P.xz *= broad; P.xz *= mix(1., .5 + .5 * tall, .7); P.z += sin(uNow * .9 + seed) * .008 * (1. - amp) * smoothstep(.2, 1., position.y);
      P.y *= tall;
    #endif
    vec3 c = look0.rgb; if (slot == ${CLOTH.LOW}) c = skirt && part == ${PART.LEG} ? fract(seed * .71) < .55 ? vec3(.10) : look2.rgb : look1.rgb; else if (slot == ${CLOTH.SKIN}) c = look2.rgb; else if (slot == ${CLOTH.HAIR}) c = look3.rgb; else if (slot == ${CLOTH.SHOE}) c = fract(seed * .17) < .34 ? vec3(.80, .79, .76) : fract(seed * .29) < .75 ? vec3(.12, .115, .11) : vec3(.36, .24, .15);
    else if (slot == ${CLOTH.BAG}) c = fract(seed * .43) < .5 ? vec3(.12, .13, .15) : mix(vec3(.45, .30, .20), vec3(.25, .36, .46), step(.75, fract(seed * .43))); else if (slot == ${CLOTH.DARK}) c = vec3(.10, .10, .105); else if (slot == ${CLOTH.SLEEVE}) c = bare ? look2.rgb : look0.rgb; else if (slot == ${CLOTH.CALF}) c = skirt ? fract(seed * .71) < .55 ? vec3(.10) : look2.rgb : bare && fract(seed * .53) < .45 ? look2.rgb : look1.rgb; else if (slot == ${CLOTH.LIGHT}) c = vec3(.80, .82, .84); else if (slot == ${CLOTH.TAIL}) c = vec3(.75, .05, .04);
    vCloth = pow(c, vec3(2.2)); vRest = vec4(position, float(slot) + .5); vWho = vec4(float(part) + .5, seed, look3.a, coat ? 1. : 0.);
    float t = stand.z, q = cos(t), s = sin(t); P = vec3(P.x * q + P.z * s + stand.x, P.y + dot(vec4(1., 4., 1., 0.), high) / 6. * (1. - uPart) + dot(vec4(0., 1., 4., 1.), high) / 6. * uPart, P.z * q - P.x * s + stand.y); M = vec3(M.x * q + M.z * s, M.y, M.z * q - M.x * s);
  }`;

function dressed(m, uniforms, rider) {
  if (rider) m.defines = { ...m.defines, RIDER: 1 }; m.customProgramCacheKey = () => 'life' + (rider ? 1 : 0) + m.type;
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms); const own = m.isMeshDepthMaterial; s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${PERSON}`).replace('#include <beginnormal_vertex>', own ? '' : 'body(); vec3 objectNormal = M;').replace('#include <begin_vertex>', `${own ? 'body();' : ''} vec3 transformed = P;${own ? '' : 'vWho.z *= smoothstep(.5, 1.5, distance(cameraPosition.xz, modelMatrix[3].xz + stand.xy));'}`); if (own) return;
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vRest, vWho; varying vec3 vCloth; uniform float uDay; float grain_(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); } float folds(vec3 p) { return sin(p.y * 34. + sin(p.x * 21. + vWho.y) * 1.7 + p.z * 13.) * .5 + sin(p.y * 61. + p.z * 37. + vWho.y * 3.) * .25; }')
      .replace('#include <color_fragment>', `
        vec3 base = vCloth, p = vRest.xyz; int slot = int(vRest.w), part = int(vWho.x); float fine = length(fwidth(p)), near = clamp(.02 / max(fine, 1e-4) - .5, 0., 1.), seed = vWho.y;
        #ifndef RIDER
          if (slot == ${CLOTH.TOP} && part == ${PART.TRUNK} && near > 0.) { float open = p.x > .02 ? 1. : 0.; if (p.y > 1.27 && abs(p.z) < (p.y - 1.27) * .36 && open > 0. && fract(seed * .23) < .62) base = mix(base, fract(seed * .19) < .5 ? vec3(.62, .62, .60) : base * .35, near); else base *= 1. - .55 * open * near * (1. - smoothstep(.003, .007 + fine, abs(p.z))) * step(.3, fract(seed * .31)); }
          if (slot == ${CLOTH.TOP} && part == ${PART.TRUNK} && fract(seed * .47) < .12 && vWho.w < .5) base *= mix(1., .45, step(.5, fract(p.y * 9.)) * clamp(.05 / fine, 0., 1.));
        #endif
        if (slot == ${CLOTH.SKIN} && part == ${PART.HEAD} && p.x > .045 && near > 0.) { vec2 e = vec2(abs(p.z) - .031, p.y - 1.660); float eye = 1. - smoothstep(.55, 1., length(e / vec2(.015, .0085))), iris = 1. - smoothstep(.0055, .0085, length(e)), brow = (1. - smoothstep(.0035, .0065, abs(e.y - .021 + e.x * e.x * 14.))) * (1. - smoothstep(.014, .021, abs(e.x))), lips = (1. - smoothstep(.004, .008, abs(p.y - 1.586))) * (1. - smoothstep(.016, .025, abs(p.z)));
          base = mix(base, base * .62, (1. - smoothstep(.012, .034, length(e * vec2(1., 1.4)))) * near * .55); base = mix(base, vec3(.55), eye * near * .8); base = mix(base, vec3(.02), iris * near); base = mix(base, base * .25, brow * near); base = mix(base, base * vec3(.72, .40, .38), lips * near * .9); }
        if (slot == ${CLOTH.HAIR}) base *= .75 + .5 * grain_(floor(vec3(atan(p.z, p.x) * 40., p.y * 9., 1.))) * near;
        #ifndef RIDER
          base *= mix(.62, 1., smoothstep(-.05, .5, abs(p.z) * 6. + step(1., p.y) + step(p.y, .3)));   // between the legs it is darker
        #endif
        if (slot != ${CLOTH.SKIN} && slot != ${CLOTH.LIGHT} && part < 5) base *= 1. + .16 * folds(p) * clamp(.03 / max(fine, 1e-4) - .3, 0., 1.);
        diffuseColor.rgb = base * mix(vec3(.17, .20, .28), vec3(1.), uDay); diffuseColor.a = vWho.z;`)
      .replace('#include <opaque_fragment>', `float night = 1. - uDay; if (night > 0.) { outgoingLight += base * vec3(1., .66, .34) * night * (.055 + .16 * max(dot(normal, vec3(viewMatrix[1])), 0.)); if (slot == ${CLOTH.LIGHT}) outgoingLight += vec3(1., .97, .9) * night * 1.4 * step(.3, vRest.x) * step(.9, vRest.y); } if (slot == ${CLOTH.TAIL}) outgoingLight += vec3(1., .04, .03) * (night * 1.2 + .1);
        #include <opaque_fragment>`);
  }; return m;
}

export class Life {
  /** @param streets,things see life-moves.js */
  constructor(streets, things, small) {
    this.small = small; this.object = new THREE.Group(); this.object.visible = false; this.moves = new Moves(streets, things, small); this.kinds = new Map(); this.fit = 1; this.budget = small ? 95000 : 235000; this.part = { value: 0 }; this.now = { value: 0 }; this.ticked = 0; this.was = { x: 1e9, y: 0, z: 0, fov: 0, way: new THREE.Vector3() }; this.still = matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    this.uniforms = { uDay: shared.uDay, uHaze: shared.uHaze, uNow: this.now, uPart: this.part }; const lambert = () => new THREE.MeshLambertMaterial({ ...mixing }), depth = () => new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
    this.metal = moving(lambert(), this.uniforms); this.metalCast = moving(depth(), this.uniforms); this.cloth = [0, 1].map(r => [dressed(lambert(), this.uniforms, r), dressed(depth(), this.uniforms, r)]); this.dark(); this.shine();
  }
  /** One draw for a shape, with room for `most` of it; `own` are the numbers each one has besides its last four places. */
  mesh(g, material, most, own) {
    const all = this.lists(g, most, own), m = new THREE.Mesh(g, material); m.frustumCulled = m.visible = false; m.receiveShadow = !this.small; this.object.add(m); return Object.assign(m, all, { faces: g.index.count / 3 });
  }
  lists(g, most, own) {
    const places = new THREE.InstancedInterleavedBuffer(new Float32Array(most * 16), 16).setUsage(THREE.DynamicDrawUsage), extra = {}; for (let k = 0; k < 4; k++) g.setAttribute('a' + k, new THREE.InterleavedBufferAttribute(places, 4, k * 4));
    for (const [name, bytes] of own) { const a = extra[name] = new THREE.InstancedBufferAttribute(new (bytes ? Uint8Array : Float32Array)(most * 4), 4, bytes); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); } g.instanceCount = 0; return { places, extra, most, n: 0, all: 0 };
  }
  /** A kind's detailed and cheap shape, made when the first one comes into view. The cheap one also throws the shadow of both, whose places are kept at the end of its list. */
  kind(q) {
    let k = this.kinds.get(q); if (k) return k; const person_ = q === 0 || q === BIKE, make = (fine, most) => {
      const g = new THREE.InstancedBufferGeometry(); if (person_) { const s = q ? cyclist(fine) : person(fine); for (const a of ['position', 'normal', 'limb']) g.setAttribute(a, s[a]); g.setIndex(s.index); return this.mesh(g, this.cloth[q ? 1 : 0][0], most, [['high', false], ['look0', true], ['look1', true], ['look2', true], ['look3', true]]); }
      const s = q === BUS ? busShape(fine) : shape(q, fine); for (const a of ['position', 'normal', 'tint']) g.setAttribute(a, s[a]); g.attributes.tint.normalized = true; g.setIndex(s.index); g.setAttribute('spin', this.wheels(q, s)); return this.mesh(g, this.metal, most, [['tone', true], ['kin', false]]);
    }; const most = q === 0 ? 900 : q === BUS ? 40 : q === BIKE ? 90 : 260;
    k = { near: make(true, q === 0 ? 60 : 60), far: make(false, most) }; k.far.customDepthMaterial = person_ ? this.cloth[q ? 1 : 0][1] : this.metalCast; k.far.castShadow = true; k.far.onBeforeShadow = () => k.far.geometry.instanceCount = k.far.all; k.far.onAfterShadow = () => k.far.geometry.instanceCount = k.far.n; this.kinds.set(q, k); return k;
  }
  /** Which corners belong to a wheel, and round what they turn. */
  wheels(q, s) {
    const [back, front, r] = WHEELS[q], P = s.position.array, T = s.tint.array, n = P.length / 3, out = new Float32Array(n * 2), wide = BODY[q][1], paints = new Set(['#1c1c1d', '#b4b8bb', '#1f2021', '#8c9094', '#85898c'].map(c => new THREE.Color(c).convertLinearToSRGB()).map(c => [c.r, c.g, c.b].map(v => Math.round(v * 255)).join()));
    for (let i = 0; i < n; i++) { if (!paints.has([T[i * 4], T[i * 4 + 1], T[i * 4 + 2]].join()) || Math.abs(P[i * 3 + 2]) < wide - .7) continue; for (const x of [back, front]) if (Math.hypot(P[i * 3] - x, P[i * 3 + 1] - r) < r + .01) { out[i * 2] = x; out[i * 2 + 1] = r; } } return new THREE.BufferAttribute(out, 2);
  }
  /** The dark spot under each, where the sky does not reach. */
  dark() {
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 1, 1, 0, 1, 1, 0, -1, -1, 0, -1], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    this.under = this.mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: this.uniforms,
      vertexShader: `attribute vec4 a0, a1, a2, a3, kin; ${SPLINE} varying vec2 vAt, vHalf; varying float vFade; void main() { vec4 p = along(a0, a1, a2, a3); vHalf = kin.xy; vFade = kin.w; vAt = position.xz * (vHalf + .45); float c = cos(p.z), s = sin(p.z); gl_Position = projectionMatrix * modelViewMatrix * vec4(vAt.x * c + vAt.y * s + p.x, kin.z + .035, vAt.y * c - vAt.x * s + p.y, 1.); }`,
      fragmentShader: 'varying vec2 vAt, vHalf; varying float vFade; void main() { vec2 q = abs(vAt) - vHalf + .25; float d = length(max(q, 0.)) + min(max(q.x, q.y), 0.); gl_FragColor = vec4(0., 0., 0., .62 * vFade * (1. - smoothstep(-.15, .62, d))); }' }), 1000, [['kin', false]]); this.under.receiveShadow = false; this.under.renderOrder = 1;
  }
  /** At night: light on the road ahead, and a glow round the lamps. */
  shine() {
    const g = new THREE.InstancedBufferGeometry(), parts = [0, 1, 2, 3, 4]; g.setAttribute('position', new THREE.Float32BufferAttribute(parts.flatMap(k => [-1, -1, k, 1, -1, k, 1, 1, k, -1, 1, k]), 3)); g.setIndex(parts.flatMap(k => [0, 1, 2, 0, 2, 3].map(v => v + k * 4)));
    this.beams = this.mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: this.uniforms,
      vertexShader: `attribute vec4 a0, a1, a2, a3, front, back; ${SPLINE} uniform float uDay; varying vec2 vAt; varying vec4 vLight; void main() {
        vec4 p = along(a0, a1, a2, a3); float c = cos(p.z), s = sin(p.z), part = position.z, side = mod(part, 2.) < .5 ? 1. : -1.; bool pool = part < .5, tail = part > 2.5; vAt = position.xy; if (part > .5 && front.z == 0. && side > 0.) { gl_Position = vec4(2., 2., 2., 1.); return; }
        vec3 at = pool ? vec3(front.x + 6.6 + position.x * 6.4, .04, position.y * (2.6 + position.x * 1.3)) : tail ? vec3(-back.x, back.y, back.z * side) : vec3(front.x, front.y, front.z * side), w = (modelMatrix * vec4(at.x * c + at.z * s + p.x, at.y - ${SUNK}, at.z * c - at.x * s + p.y, 1.)).xyz; vec3 to = normalize(cameraPosition - w), ahead = vec3(c, 0., -s); float far = distance(cameraPosition, w), big = 0.;
        if (pool) vLight = vec4(vec3(1., .90, .70), .34); else { float see = dot(to, tail ? -ahead : ahead); big = max(tail ? .34 : .62, far * (tail ? .0035 : .0055)); vLight = tail ? vec4(1., .05, .03, .30 + .4 * mix(back.w, front.w, uPart)) : vec4(1., .92, .76, .62); vLight.a *= smoothstep(.0, .5, see); vec3 q = normalize(cross(vec3(0., 1., 0.), to)); w += to * .25 + (q * position.x + cross(to, q) * position.y) * big; }
        vLight.a *= (1. - uDay) * (1. - smoothstep(330., 430., far)); gl_Position = vLight.a > .002 ? projectionMatrix * viewMatrix * vec4(w, 1.) : vec4(2., 2., 2., 1.); vLight.a *= pool ? 1. : -1.; }`,
      fragmentShader: 'varying vec2 vAt; varying vec4 vLight; void main() { float d = length(vAt); if (d > 1.) discard; float a = vLight.a > 0. ? (1. - smoothstep(.1, 1., d)) * (.45 + .55 * smoothstep(.9, -.7, vAt.x)) : (1. - d) * (1. - d) * (.35 + .65 * (1. - d)); gl_FragColor = vec4(vLight.rgb * abs(vLight.a) * a, 1.); }' }), 300, [['front', false], ['back', false]]); this.beams.receiveShadow = false; this.beams.renderOrder = 3;
  }

  /** Before each frame: move the clock, and now and then the model. `on` while the realistic look shows and no layer colours the streets; `hour` is the hour of the day shown. */
  update(camera, on, hour) {
    const p = camera.position; this.object.visible = on && p.y < this.moves.far; if (!this.object.visible) { this.moves.at = null; return; }
    const now = Date.now() / 1000; let due = this.moves.at ? (now - this.ticked) / STEP : 1; this.now.value = this.still ? 0 : now % 3600;
    if (due > 8) { this.ticked = now - STEP; due = 1; }   // after a pause everyone goes on from where they were
    const { at } = this.moves; if (due >= 1 && !(this.still && at && this.moves.cars.length && Math.hypot(at[0] - p.x, at[1] + p.z) < 261)) { for (let k = 0; k < Math.floor(due); k++) { this.ticked = this.moves.at ? this.ticked + STEP : now; this.moves.clock = this.ticked + AHEAD; this.moves.step(p.x, -p.z, p.y, hour % 24); } this.was.x = 1e9; }
    this.part.value = this.still ? 0 : Math.min(1, Math.max(0, (now - this.ticked) / STEP)); this.list(camera);
  }
  /** Write the lists of what the camera sees, after a step or when it has moved or turned. */
  list(camera) {
    const p = camera.position, w = this.was, way = this.way ||= new THREE.Vector3(); camera.getWorldDirection(way); if (Math.abs(p.x - w.x) + Math.abs(p.y - w.y) + Math.abs(p.z - w.z) < 3 && way.dot(w.way) > .9997 && w.fov === camera.projectionMatrix.elements[0]) return; Object.assign(w, { x: p.x, y: p.y, z: p.z, fov: camera.projectionMatrix.elements[0] }); w.way.copy(way);
    const planes = (this.seen ||= new THREE.Frustum()).setFromProjectionMatrix((this.mix ||= new THREE.Matrix4()).multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)).planes, ox = Math.round(p.x / 50) * 50, oz = Math.round(p.z / 50) * 50, { far, near } = this.moves, dark = shared.uDay.value < .8, late = [];
    for (const k of this.kinds.values()) k.near.n = k.far.n = k.far.all = 0; this.under.n = this.beams.n = 0; const sees = (x, z, r) => { for (let i = 0; i < 4; i++) { const { normal: n, constant } = planes[i]; if (n.x * x + n.y + n.z * z + constant < -r) return false; } return true; };
    const put = (m, h) => { if (m.n >= m.most) return -1; const a = m.places.array, o = m.n * 16; for (let k = 0; k < 4; k++) { const q = h[k], i = o + k * 4; a[i] = q[0] - ox; a[i + 1] = -q[1] - oz; a[i + 2] = q[2]; a[i + 3] = q[3] - (h[0][3] - h[0][3] % 1024); } return m.n++; };
    const add = (m, q, v, fade) => { const n = put(m, v.h); if (n < 0) return; const o = n * 4, e = m.extra; if (v.look) { const l = v.bytes ||= paints(v.look); m.extra.high.array.set(v.ups || SUNKEN, o); for (let k = 0; k < 4; k++) e['look' + k].array.set(l.subarray(k * 4, k * 4 + 4), o); e.look3.array[o + 3] = fade; } else { const c = q === BUS ? -1 : q * 768 + v.seed * 3; for (let k = 0; k < 3; k++) e.tone.array[o + k] = c < 0 ? 255 : tones[c + k]; e.tone.array[o + 3] = fade; e.kin.array[o] = v.was; e.kin.array[o + 1] = v.brake; e.kin.array[o + 2] = v.route + (v.town ? 128 : 0); e.kin.array[o + 3] = v.long / 2; } };
    const show = (q, v, reach, close, foot, low) => {
      const x = v.x, z = -v.y, d = Math.hypot(x - p.x, z - p.z, p.y); if (d > reach || !sees(x, z, 9 + d * .04)) return; const k = this.kind(q), fade = Math.round(255 * Math.min(1, (reach - d) / (reach * .14)) * Math.max(0, 1 - (v.lost || 0) / 2.5)); if (d < close) { if (k.near.n < k.near.most) { add(k.near, q, v, fade); late.push(k.far, q, v); } else add(k.far, q, v, fade); } else add(k.far, q, v, fade);
      if (d < 200 && foot) { const n = put(this.under, v.h); if (n >= 0) this.under.extra.kin.array.set([foot[0], foot[1], low, Math.min(1, (200 - d) / 50) * (v.look ? .8 : 1)], n * 4); }
      if (dark && !(v.look && q === 0)) { const n = put(this.beams, v.h), b = BODY[q]; if (n >= 0) { this.beams.extra.front.array.set([b[2], b[3], b[4], v.brake], n * 4); this.beams.extra.back.array.set([b[5], b[6], b[7], v.was], n * 4); } }
    };
    for (const v of this.moves.cars) show(v.kind, v, far, (v.kind === BIKE ? 45 : 105) * this.fit * (this.small ? .6 : 1), BODY[v.kind], -SUNK); for (const v of this.moves.folk) show(0, v, near, 26 * this.fit * (this.small ? .6 : 1), FOOT, v.up);
    let faces = 0; for (const k of this.kinds.values()) { k.far.all = k.far.n; faces += k.near.n * k.near.faces + k.far.n * k.far.faces; } for (let i = 0; i < late.length; i += 3) { const m = late[i], n = m.n; m.n = m.all; add(m, late[i + 1], late[i + 2], 255); m.all = m.n; m.n = n; }
    this.faces = faces; if (faces > this.budget) { this.fit = Math.max(.25, this.fit * .85); w.x = 1e9; } else if (faces < this.budget * .6) this.fit = Math.min(1, this.fit * 1.05);
    const send = (a, n) => { a.clearUpdateRanges(); a.addUpdateRange(0, n); a.needsUpdate = true; }; for (const m of [this.under, this.beams, ...[...this.kinds.values()].flatMap(k => [k.near, k.far])]) { const n = Math.max(m.n, m.all); m.visible = n > 0; m.geometry.instanceCount = m.n; m.position.set(ox, m.material === this.metal ? -SUNK : 0, oz); if (n) { send(m.places, n * 16); for (const a of Object.values(m.extra)) send(a, n * 4); } }
  }
}
const SUNKEN = [-SUNK, -SUNK, -SUNK, -SUNK], FOOT = [.17, .22];
/** Someone's colours as bytes: top and what they have, legs and height, skin and a number of their own, hair and how solid they are. */
function paints(l) { const rgb = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)); return new Uint8Array([...rgb(l.top), l.has, ...rgb(l.low), Math.round((l.tall - .82) / .30 * 255), ...rgb(l.skin), l.seed, ...rgb(l.hair), 255]); }
