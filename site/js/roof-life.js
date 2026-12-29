// Life on the roofs: shrubs and small trees, lawns, wooden and tiled decks, parasols, pergolas, tables, pools, skylights, solar panels and helipads. On computers only, up to 600 m from the camera.
//
// Data: site/data/u/, found in the city's own aerial photos by tools/roofs/ (its files say how). Where things are, their size and their colour are measured; what stands on a deck (tables, loungers) and the pots are made up.
// Lawns and decks are one mesh for each square of 2 km, of which only the tiles in sight are drawn. All else are lists of places for a few simple shapes, written anew when the camera has moved a few metres.
import * as THREE from 'three';
import { Tiled, within } from './cull.js';
import { shared } from './railway.js';
import { NOISE } from './roof-things.js';
import { unzip } from './shapes.js';

const CELL = 2000, PATCH = 100, SIDE = CELL / PATCH, REACH = 600, TOP = 900, TILE = 125, BUDGET = 46e3;   // metres; triangles of all shapes that come from lists
export const KIND = { SHRUB: 0, TREE: 1, PARASOL: 2, PERGOLA: 3, SKYLIGHT: 4, HATCH: 5, POOL: 6, SOLAR: 7, HELIPAD: 8, TABLE: 9, LOUNGER: 10 };
//             up to which distance each is drawn finely, and at all
const LEVELS = { [KIND.SHRUB]: [100, 300, 600], [KIND.TREE]: [130, 360, 600], [KIND.PARASOL]: [120, 0, 600], [KIND.PERGOLA]: [190, 0, 600], [KIND.SKYLIGHT]: [260, 0, 560], [KIND.HATCH]: [200, 0, 450], [KIND.POOL]: [0, 0, 600], [KIND.SOLAR]: [160, 0, 600], [KIND.HELIPAD]: [0, 0, 600], [KIND.TABLE]: [0, 0, 190], [KIND.LOUNGER]: [0, 0, 200] };
const OF = { LEAF: 0, POT: 1, BARK: 2, CLOTH: 3, POLE: 4, BEAM: 5, GLASS: 6, CURB: 7, DOME: 8, WATER: 9, STONE: 10, PANEL: 11, STEEL: 12, PAD: 13, SEAT: 14 };
const chance = (x, y) => { const v = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - Math.floor(v); };

/** Collects corners: a share of the size (x, y up, z), metres added to it, and what it is made of. */
class Shape {
  constructor() { this.share = []; this.plus = []; }
  corner([x, y, z], of) { const v = q => typeof q === 'number' ? [q, 0] : q, [a, b, c] = [v(x), v(y), v(z)]; this.share.push(a[0], b[0], c[0], of); this.plus.push(a[1], b[1], c[1]); }
  face(of, ...p) { for (let i = 1; i + 1 < p.length; i++) for (const q of [p[0], p[i], p[i + 1]]) this.corner(q, of); return this; }
  /** Without a bottom, which nobody sees. */
  box(x0, x1, y0, y1, z0, z1, of, top = of) {
    this.face(of, [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]).face(of, [x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0]).face(of, [x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1]).face(of, [x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]);
    return top === null ? this : this.face(top, [x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0]);
  }
  /** Rings of n corners around the middle, [radius, height] from the bottom up; the last may be a point. */
  round(n, rings, of) {
    const at = ([r, y], i, k) => { const a = (i + k * .5) / n * 2 * Math.PI; return [Math.cos(a) * r, y, Math.sin(a) * r]; };
    for (let k = 0; k + 1 < rings.length; k++) for (let i = 0; i < n; i++) { const a = at(rings[k], i, k), b = at(rings[k], i + 1, k), c = at(rings[k + 1], i, k + 1), d = at(rings[k + 1], i - 1, k + 1); this.face(of, a, b, c); if (rings[k + 1][0]) this.face(of, a, c, d); }
    return this;
  }
}
/** The shape of a kind; level 0 is for close by, 2 for far away. */
function shape(kind, level) {
  const g = new Shape(), m = v => [0, v], K = KIND;
  if (kind === K.SHRUB) { if (!level) g.box(-.55, .55, 0, m(.42), -.55, .55, OF.POT, null); return level === 2 ? g.round(4, [[1.05, .3], [0, 1.1]], OF.LEAF) : level ? g.round(5, [[.95, .1], [.88, .72], [0, 1]], OF.LEAF) : g.round(7, [[.74, .2], [1, .46], [.84, .80], [.42, .97], [0, 1]], OF.LEAF); }
  if (kind === K.TREE) { if (level < 2) g.box(m(-.05), m(.05), 0, .5, m(-.05), m(.05), OF.BARK, null); if (!level) g.box(-.42, .42, 0, m(.55), -.42, .42, OF.POT); return level === 2 ? g.round(4, [[1, .45], [.75, .85], [0, 1]], OF.LEAF) : level ? g.round(5, [[.5, .28], [1.05, .55], [.8, .85], [0, 1]], OF.LEAF) : g.round(7, [[.42, .26], [.92, .42], [1.05, .62], [.82, .84], [.42, .97], [0, 1]], OF.LEAF); }
  if (kind === K.PARASOL) { const n = level ? 6 : 8; g.round(n, [[1, .84], [0, 1]], OF.CLOTH); if (!level) { g.round(n, [[1, [.84, -.14]], [1, .84]], OF.CLOTH); g.box(m(-.03), m(.03), 0, .98, m(-.03), m(.03), OF.POLE, null); g.box(m(-.32), m(.32), 0, m(.1), m(-.32), m(.32), OF.STONE); } return g; }
  if (kind === K.PERGOLA) {
    for (const x of [-1, 1]) for (const z of [-1, 1]) g.box([x, x > 0 ? -.14 : 0], [x, x > 0 ? 0 : .14], 0, 1, [z, z > 0 ? -.14 : 0], [z, z > 0 ? 0 : .14], OF.BEAM, null);
    if (level) return g.face(OF.CLOTH, [-1, 1, 1], [1, 1, 1], [1, 1, -1], [-1, 1, -1]); for (const z of [-1, 1]) g.box(-1, 1, [1, -.2], 1, [z, z > 0 ? -.1 : 0], [z, z > 0 ? 0 : .1], OF.BEAM); for (let i = 0; i < 9; i++) g.box([i / 4.5 - .9, -.04], [i / 4.5 - .9, .04], 1, [1, .13], [-1, -.2], [1, .2], OF.BEAM); return g;
  }
  if (level && kind === K.SKYLIGHT) return g.face(OF.GLASS, [-1, 0, 1], [1, 0, 1], [.45, 1, 0], [-.45, 1, 0]).face(OF.GLASS, [1, 0, -1], [-1, 0, -1], [-.45, 1, 0], [.45, 1, 0]).face(OF.GLASS, [1, 0, 1], [1, 0, -1], [.45, 1, 0]).face(OF.GLASS, [-1, 0, -1], [-1, 0, 1], [-.45, 1, 0]);
  if (kind === K.SKYLIGHT) return g.box(-1, 1, 0, m(.34), -1, 1, OF.CURB, null).face(OF.GLASS, [-1, m(.34), 1], [1, m(.34), 1], [.45, 1, 0], [-.45, 1, 0]).face(OF.GLASS, [1, m(.34), -1], [-1, m(.34), -1], [-.45, 1, 0], [.45, 1, 0]).face(OF.GLASS, [1, m(.34), 1], [1, m(.34), -1], [.45, 1, 0]).face(OF.GLASS, [-1, m(.34), -1], [-1, m(.34), 1], [-.45, 1, 0]);
  if (kind === K.HATCH) return g.box(-1, 1, 0, 1, -1, 1, OF.CURB, OF.DOME);
  if (kind === K.POOL) return g.box([-1, -.45], [1, .45], 0, 1, [-1, -.45], [1, .45], OF.STONE, OF.WATER);
  if (kind === K.HELIPAD) return g.box(-1, 1, 0, 1, -1, 1, OF.STEEL, OF.PAD);
  if (kind === K.SOLAR) { const y = [[0, .16], 1]; g.face(OF.PANEL, [-1, y[0], 1], [1, y[0], 1], [1, y[1], -1], [-1, y[1], -1]); return level ? g : g.face(OF.STEEL, [1, 0, -1], [-1, 0, -1], [-1, y[1], -1], [1, y[1], -1]).face(OF.STEEL, [1, 0, 1], [1, 0, -1], [1, y[1], -1], [1, y[0], 1]).face(OF.STEEL, [-1, 0, -1], [-1, 0, 1], [-1, y[0], 1], [-1, y[1], -1]).face(OF.STEEL, [-1, 0, 1], [1, 0, 1], [1, y[0], 1], [-1, y[0], 1]); }
  if (kind === K.TABLE) { g.box(m(-.75), m(.75), m(.68), m(.74), m(-.42), m(.42), OF.SEAT); for (const [x, z, s] of [[-.4, .85, 1], [.4, .85, 1], [-.4, -.85, -1], [.4, -.85, -1]]) g.box(m(x - .22), m(x + .22), 0, m(.44), m(z - .22), m(z + .22), OF.SEAT).face(OF.SEAT, [m(x - .22), m(.44), m(z + .22 * s)], [m(x + .22), m(.44), m(z + .22 * s)], [m(x + .22), m(.86), m(z + .26 * s)], [m(x - .22), m(.86), m(z + .26 * s)]); return g; }
  return g.box(m(-.95), m(.45), m(.12), m(.34), m(-.33), m(.33), OF.SEAT).face(OF.SEAT, [m(.45), m(.34), m(.33)], [m(.95), m(.78), m(.33)], [m(.95), m(.78), m(-.33)], [m(.45), m(.34), m(-.33)]);
}

const FAR = `uniform float uReach; float near(vec3 p) { return 1. - smoothstep(uReach * .80, uReach, distance(p, cameraPosition)); }`;
const vertex = `attribute vec4 share, spot, size; attribute vec3 plus, tone; varying vec4 vOwn; varying vec3 vTone, vHalf, vRound; varying float vSeed; ${FAR}
  float toss(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }`;
const place = `vec3 own = share.xyz * size.xzy + plus; float of = share.w; vRound = vec3(0., 1., 0.);
  if (of < .5) { float w = toss(floor(share.xyz * 40.) + size.w * 91.); own *= vec3(.80 + .36 * w, .92 + .16 * w, .80 + .36 * fract(w * 7.)); vRound = vec3(share.x, (share.y - .42) * 1.5, share.z) + vec3(0., .12, 0.); }
  vOwn = vec4(own, of); vHalf = size.xyz; vTone = pow(tone, vec3(2.2)); vSeed = size.w; float c = cos(spot.w), s = sin(spot.w); vec3 transformed = vec3(own.x * c + own.z * s, own.y, own.z * c - own.x * s); vRound = vec3(vRound.x * c + vRound.z * s, vRound.y, vRound.z * c - vRound.x * s);
  transformed = transformed * near((modelMatrix * vec4(spot.xyz, 1.)).xyz) + spot.xyz;`;
const fragment = `
  int of = int(vOwn.w + .5); vec3 at = vOwn.xyz, dx = dFdx(at), dy = dFdy(at), side = abs(normalize(cross(dx, dy) + 1e-9)); float px = max(length(dx), length(dy)), w = max(px * .8, .002), gloss = 0., glow = 0.; vec3 c = vTone; vec2 half_ = vHalf.xy;
  if (of == ${OF.LEAF}) {   // clumps of leaves: light on top, dark between them and below
    float fine = clamp(.12 / w, 0., 1.), a = puff(at.xz * 5. + at.y * 3. + vSeed * 90.), b = puff(at.zy * 11. + at.x * 7. + vSeed * 40.); c *= mix(1., .55 + .9 * a, .75 * clamp(.3 / w, 0., 1.)) * mix(1., .6 + .8 * b, fine); c = mix(c, c * vec3(1.03, 1., .80), .5 * fract(vSeed * 17.3)); c *= mix(.34, 1.12, smoothstep(.0, .85, at.y / max(vHalf.z, .1)));
  } else if (of == ${OF.POT}) { c = vSeed < .3 ? vec3(.17, .10, .065) : vSeed < .6 ? vec3(.055, .056, .06) : vSeed < .8 ? vec3(.24, .235, .22) : vec3(.26, .105, .06); }
  else if (of == ${OF.BARK}) c = vec3(.09, .07, .055);
  else if (of == ${OF.CLOTH}) { float a = atan(at.z, at.x) / 6.2832 * 8.; c *= 1. - .16 * seam(abs(fract(a) - .5) - .5, .04, clamp(w, .01, .3)); if (vHalf.x > 2.4 || abs(vHalf.x - vHalf.y) > .01) { float bar = abs(fract(at.x / .32) - .5); c = mix(c * .62, c, mix(.55, smoothstep(.2, .3, bar), clamp(.12 / w, 0., 1.))); } }
  else if (of == ${OF.POLE}) c = vec3(.30, .29, .27);
  else if (of == ${OF.BEAM}) c *= .92 + .16 * puff(at.xz * 9.);
  else if (of == ${OF.CURB}) c = vec3(.33, .335, .33) * (.85 + .3 * vSeed);
  else if (of == ${OF.GLASS}) { float n = max(1., floor(half_.x * 2. / .75 + .5)), k = half_.x * 2. / n, bar = seam((.5 - abs(fract((at.x + half_.x) / k) - .5)) * k, .028, w); bar = max(bar, seam(abs(at.z), .03, w)); c = mix(mix(vec3(.05, .065, .07), vec3(.20, .25, .25), .7 * vSeed), vec3(.36, .37, .36), bar); gloss = .85 * (1. - bar); glow = step(.58, fract(vSeed * 7.7)) * (1. - bar) * .6; }
  else if (of == ${OF.DOME}) { vec2 q = half_ - abs(at.xz); float rim = min(q.x, q.y); c = mix(c, vec3(.42), smoothstep(.07 + w, .07 - w, rim) * .6); c *= 1. - .10 * smoothstep(.5, 0., rim); }
  else if (of == ${OF.STONE}) c = mix(vec3(.42, .41, .385), c, 0.) * (.9 + .2 * puff(at.xz * 1.7));
  else if (of == ${OF.WATER}) { vec2 q = half_ - abs(at.xz); float in_ = min(q.x, q.y); if (in_ < 0.) c = vec3(.45, .44, .41) * (1. - .25 * seam(in_ + .02, .03, w)); else { c = mix(vec3(.030, .20, .24), vec3(.075, .34, .36), puff(at.xz * .9 + vSeed * 9.) * .5 + .3 * smoothstep(1.2, 0., in_)); c *= 1. - .45 * smoothstep(.5, .0, in_) * .6; gloss = .8; glow = .55; } }
  else if (of == ${OF.PANEL}) { vec2 g = vec2(1.68, 1.02), q = vec2(at.x + half_.x, at.z + half_.y); float n = max(1., floor(half_.x * 2. / g.x + .5)), k = half_.x * 2. / n; vec2 f = vec2((.5 - abs(fract(q.x / k) - .5)) * k, half_.y - abs(at.z)); float bar = max(seam(f.x, .022, w), seam(f.y, .022, w)); c = mix(vec3(.010, .014, .027), vec3(.013, .015, .020), step(.5, fract(vSeed * 3.7))) * (.85 + .3 * toss(vec3(floor(q.x / k), vSeed * 70., 1.))); c = mix(c, vec3(.05, .054, .062), .5 * seam((.5 - abs(fract(q.x / .158) - .5)) * .158, .004, w)); c = mix(c, vec3(.34, .35, .36), bar * .8); gloss = .9 * (1. - bar); }
  else if (of == ${OF.STEEL}) c = vec3(.20, .205, .21);
  else if (of == ${OF.PAD}) { float R = min(half_.x, half_.y), d = length(at.xz); vec2 q = abs(at.xz) / R; c = vec3(.19, .195, .20) * (.9 + .2 * puff(at.xz * .6)); float ring = seam(d - R * .80, R * .035, w), H = max(step(abs(q.x - .26), .055) * step(q.y, .36), step(q.x, .26) * step(q.y, .055)); c = mix(c, vec3(.55, .54, .50), ring); c = mix(c, vec3(.62), H); c = mix(c, vec3(.52, .36, .04), seam(R - max(abs(at.x), abs(at.z)) - .25, .16, w)); }
  else if (of == ${OF.SEAT}) c *= .9 + .2 * vSeed;
  c *= mix(.80, 1., smoothstep(0., .35, at.y));
  diffuseColor.rgb = max(c, 0.) * mix(vec3(.16, .19, .27), vec3(1.), uDay); diffuseColor.a = solid(vViewPosition);`;
const light = `
  if (gloss > 0.) { vec3 v = normalize((vec4(-vViewPosition, 0.) * viewMatrix).xyz), n = normalize((vec4(normal, 0.) * viewMatrix).xyz), r = reflect(v, n); vec3 sky = mix(uHaze, vec3(.20, .36, .60), 1. - exp(-max(r.y, 0.) * 2.4)) * mix(.05, 1., uDay); outgoingLight = mix(outgoingLight, mix(vec3(.12) * uDay, sky, smoothstep(-.1, .1, r.y)), gloss * (.07 + .6 * pow(1. - max(dot(-v, n), 0.), 4.))); }
  outgoingLight += (of == ${OF.WATER} ? vec3(.05, .42, .48) : vec3(1., .72, .38)) * glow * (1. - uDay);
  #include <opaque_fragment>`;

const floorVertex = `attribute vec4 kind; attribute vec3 tone; varying vec4 vKind; varying vec3 vTone, vAt; ${FAR}`;   // kind: 0 lawn, 1 wood, 2 tiles; which way the boards run; seed; 1 on top, 0 on the edge
const floorPlace = `vec3 transformed = position; vKind = kind; vTone = pow(tone, vec3(2.2)); vAt = (modelMatrix * vec4(position, 1.)).xyz;`;
const floorFragment = `
  if (distance(vAt, cameraPosition) > uReach) discard; float a = vKind.y, px = max(length(dFdx(vAt)), length(dFdy(vAt))), w = max(px * .8, .002), far = smoothstep(uReach * .8, uReach, distance(vAt, cameraPosition)); vec2 p = vec2(vAt.x * cos(a) - vAt.z * sin(a), -vAt.z * cos(a) - vAt.x * sin(a)); vec3 c = vTone;
  if (vKind.x < .5) {   // lawn, sedum, meadow
    float big = puff(vAt.xz * .55 + vKind.z * 50.), mid = puff(vAt.xz * 2.3), small_ = puff(vAt.xz * 9.); c *= .72 + .56 * mix(big, mid, .5); c *= mix(1., .7 + .6 * small_, clamp(.09 / w, 0., 1.)); c = mix(c, c * vec3(1.35, 1.05, .75), .6 * smoothstep(.45, .8, big));
  } else if (vKind.x < 1.5) {   // boards
    float row = p.y / .14, one = hash(vec3(floor(row), floor(p.x / 3.6 + hash(vec3(floor(row), 3., 5.)) * 3.), vKind.z * 20.)), show = clamp(.05 / w, 0., 1.); c *= mix(1., .80 + .4 * one, show); c *= 1. - .6 * seam((.5 - abs(fract(row) - .5)) * .14, .006, w); c *= .84 + .32 * puff(p * vec2(.5, 1.4) + vKind.z * 30.); c *= 1. - .16 * show * seam((.5 - abs(fract(p.x / .6) - .5)) * .6, .012, w);
  } else { vec2 g = p / .61; float k = hash(vec3(floor(g), vKind.z * 9.)); c *= mix(1., .86 + .28 * k, clamp(.3 / w, 0., 1.)); vec2 f = (.5 - abs(fract(g) - .5)) * .61; c *= 1. - .38 * max(seam(f.x, .008, w), seam(f.y, .008, w)); c *= .86 + .28 * puff(p * .7 + vKind.z * 30.); }
  if (vKind.w < .5) c *= .45;
  diffuseColor.rgb = max(c, 0.) * mix(vec3(.16, .19, .27), vec3(1.), uDay); diffuseColor.a = solid(vViewPosition) * (1. - far); if (diffuseColor.a < .02) discard;`;

/** Marks out a material that draws a shape wherever the lists say. */
function placed(m, uniforms) {
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms); s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${vertex}`).replace('#include <begin_vertex>', place); if (m.isMeshDepthMaterial) return;
    s.vertexShader = s.vertexShader.replace('#include <fog_vertex>', '#include <fog_vertex>\n vRound = (viewMatrix * vec4(vRound, 0.)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${vertex.match(/varying[^;]*;/g).join(' ')} ${NOISE} float toss(vec3 p) { return hash(p); }`).replace('#include <color_fragment>', fragment).replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n if (of == 0) normal = normalize(mix(normal, normalize(vRound), .7));').replace('#include <opaque_fragment>', light);
  }; return m;
}
/** Bytes of a square: see tools/roofs/pack.py. */
function read(b) {
  const v = new DataView(b.buffer, b.byteOffset), [P, S, R, C] = [0, 4, 8, 12].map(k => v.getUint32(k, true)); let at = 16; const take = n => b.subarray(at, at += n), two = n => { const lo = take(n), hi = take(n), out = new Uint16Array(n); for (let i = 0; i < n; i++) out[i] = lo[i] | hi[i] << 8; return out; };
  const points = { kind: take(P), x: two(P), y: two(P), z: two(P), a: take(P), b: take(P), turn: take(P), h: take(P), tone: take(P * 3) }, shapes = { kind: take(S), z: two(S), turn: take(S), rings: take(S), tone: take(S * 3), rise: take(S * 2) }, rings = take(R), x = two(C), y = two(C); return { P, S, points, shapes, rings, x, y };
}

export class RoofLife {
  /** @param city for its squares, how see-through it is, and the camera; @param surface the materials of the walls, for one shared table of noise */
  constructor(base, city, surface) {
    this.base = base; this.city = city; this.object = new THREE.Group(); this.object.visible = false; this.cells = new Map(); this.packs = new Map(); this.was = new THREE.Vector3(1e9, 0, 0); this.way = new THREE.Vector3(); this.looking = new THREE.Vector3(); this.frustum = new THREE.Frustum(); this.mix = new THREE.Matrix4(); this.fit = 1; this.faces = 0; this.waiting = 0;    // `waiting`: lists on their way, for tools/look/live.mjs
   
    this.reach = { value: REACH }; const uniforms = this.uniforms = { uDay: shared.uDay, uHaze: shared.uHaze, uReach: this.reach, ...surface, ...city.glass }, solid = { flatShading: true, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };
    this.material = placed(new THREE.MeshLambertMaterial(solid), uniforms); this.cast = placed(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }), uniforms);
    this.floor = new THREE.MeshLambertMaterial({ ...solid, alphaToCoverage: true, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 }); this.floor.onBeforeCompile = s => { Object.assign(s.uniforms, uniforms); s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${floorVertex}`).replace('#include <begin_vertex>', floorPlace); s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec4 vKind; varying vec3 vTone, vAt; uniform float uReach; ${NOISE}`).replace('#include <color_fragment>', floorFragment); };
    this.kinds = new Map(); const move = this.object.updateMatrixWorld; this.object.updateMatrixWorld = force => { if (this.object.visible) this.place(); move.call(this.object, force); };
  }
  see(solid) { this.material.alphaToCoverage = solid < 1; }
  /** Whether to draw at all. Loads the squares near the camera. */
  update(D) {
    const c = this.city, e = this.eye = c.things.eye, on = !!e && c.earth.amount > .5 && !c.earth.quiet && c.near.visible && e.position.y < TOP && !(c.scale < .98); this.object.visible = on; if (!on) return;
    this.reach.value = REACH * Math.min(1, Math.max(.05, (TOP - e.position.y) / 150)); if (!this.list) { this.list = new Set(); this.waiting++; fetch(`${this.base}u/index.json`).then(r => r.ok ? r.json() : []).then(l => { this.list = new Set(l); c.changed = true; this.update(); }).catch(() => {}).finally(() => this.waiting--); return; }
    const x = e.position.x, y = -e.position.z, now = performance.now(); for (let i = Math.floor((x - REACH) / CELL); i <= Math.floor((x + REACH) / CELL); i++) for (let j = Math.floor((y - REACH) / CELL); j <= Math.floor((y + REACH) / CELL); j++) {
      const f = `${Math.floor(i / 3)}_${Math.floor(j / 3)}`, k = `${i}_${j}`; if (!this.list.has(f)) continue; let v = this.cells.get(k); if (!v) { this.cells.set(k, v = { i, j }); this.load(v, k, f); } v.used = now;
    }
    if (this.cells.size > 9) for (const [k, v] of this.cells) if (v.used < now) { this.cells.delete(k); v.dead = true; if (v.floor) { this.object.remove(v.floor); v.floor.geometry.dispose(); } if (this.cells.size <= 9) break; }
  }
  async load(v, k, f) {
    this.waiting++; try {
      let pack = this.packs.get(f); if (!pack) { this.packs.set(f, pack = fetch(`${this.base}u/${f}.json`).then(r => r.json())); if (this.packs.size > 4) this.packs.delete(this.packs.keys().next().value); } const text = (await pack)[k]; if (!text) return; const d = read(await unzip(text)); if (v.dead) return;
      this.sort(v, d); this.lay(v, d); this.was.x = 1e9; this.city.changed = true;
    } catch (e) { console.warn('What is on the roofs did not load', e); } finally { this.waiting--; }
  }
  /** Lawns and decks, with an edge, as one mesh in tiles. */
  lay(v, { S, shapes, rings, x, y }) {
    const P = [], K = [], T = [], I = [], { kind, z, turn, tone, rise } = shapes; let r = 0, c = 0; 
    for (let s = 0; s < S; s++) {
      const up = kind[s] ? .16 : .11, top = z[s] / 10 + up, gx = (rise[s] - 128) / 200, gy = (rise[S + s] - 128) / 200, seed = chance(x[c] || 1, y[c] || 2), a = turn[s] / 256 * Math.PI, all = [], first = P.length / 3, x0 = x[c] / 10, y0 = y[c] / 10, put = (px, h, py, on) => { P.push(px, h + gx * (px - x0) + gy * (-py - y0), py); K.push(kind[s], a, seed, on); T.push(tone[s * 3] / 255, tone[s * 3 + 1] / 255, tone[s * 3 + 2] / 255); };
      for (let q = 0; q < shapes.rings[s]; q++, r++) { const ring = []; for (let n = 0; n < rings[r]; n++, c++) ring.push(new THREE.Vector2(x[c] / 10, y[c] / 10)); all.push(ring); }
      const [outer, ...holes] = all, flat = all.flat(); for (const p of flat) put(p.x, top, -p.y, 1); for (const t of THREE.ShapeUtils.triangulateShape(outer, holes)) I.push(...t.map(n => first + n));
      if (!gx && !gy) for (const ring of all) for (let n = 0; n < ring.length; n++) { const p = ring[n], q = ring[(n + 1) % ring.length], at = P.length / 3; put(p.x, top, -p.y, 0); put(q.x, top, -q.y, 0); put(q.x, top - up, -q.y, 0); put(p.x, top - up, -p.y, 0); I.push(at, at + 1, at + 2, at, at + 2, at + 3); }
    }
    if (!I.length) return; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('kind', new THREE.Float32BufferAttribute(K, 4)); g.setAttribute('tone', new THREE.Float32BufferAttribute(T, 3)); g.setIndex(I);
    const m = v.floor = new THREE.Mesh(g, this.floor); m.position.set(v.i * CELL, 0, -v.j * CELL); m.receiveShadow = true; v.tiled = new Tiled(m, TILE); this.object.add(m);
  }
  /** Sort the places by patch, so that those near the camera are found at once. */
  sort(v, { P, points: p }) {
    const rows = []; for (let q = 0; q < P; q++) {
      const kind = p.kind[q], x = p.x[q] / 10, y = p.y[q] / 10, z = p.z[q] / 10, a = p.a[q] / 10, b = p.b[q] / 10 || a, turn = p.turn[q] / 256 * Math.PI, h = p.h[q] / 20, tone = [p.tone[q * 3] / 255, p.tone[q * 3 + 1] / 255, p.tone[q * 3 + 2] / 255];
      if (kind === KIND.SOLAR) {   // rows of panels, each tilted a little towards the sun
        const deep = 1.02, step = h > .3 ? 1.55 : 1.06, n = Math.max(1, Math.round(b * 2 / step)), t = turn > Math.PI / 2 ? turn - Math.PI : turn; for (let k = 0; k < n; k++) { const o = (k - (n - 1) / 2) * step; rows.push([kind, x - Math.sin(t) * o, y + Math.cos(t) * o, z, a, deep / 2, t, h, ...tone]); } continue;
      } rows.push([kind, x, y, z, a, b, turn, h, ...tone]);
    }
    const slot = r => Math.min(SIDE - 1, Math.max(0, Math.floor(r[1] / PATCH))) * SIDE + Math.min(SIDE - 1, Math.max(0, Math.floor(r[2] / PATCH))); for (const r of rows) r.slot = slot(r); rows.sort((a, b) => a.slot - b.slot || a[0] - b[0]);
    v.start = new Uint32Array(SIDE * SIDE + 1); v.high = new Float32Array(SIDE * SIDE); v.rows = new Float32Array(rows.length * 11); rows.forEach((r, k) => { v.start[r.slot + 1]++; v.high[r.slot] = Math.max(v.high[r.slot], r[3] + r[7]); v.rows.set(r, k * 11); }); for (let k = 0; k < SIDE * SIDE; k++) v.start[k + 1] += v.start[k];
  }
  /** The mesh that draws a kind at a level of detail. */
  mesh(kind, level) {
    const key = kind * 4 + level; let m = this.kinds.get(key); if (m) return m; const s = shape(kind, level), g = new THREE.InstancedBufferGeometry(), most = kind < 2 ? level === 2 ? 9000 : level ? 5000 : 1600 : kind === KIND.SKYLIGHT || kind === KIND.SOLAR ? 4500 : 1500; g.setAttribute('position', new THREE.Float32BufferAttribute(s.plus, 3)); g.setAttribute('share', new THREE.Float32BufferAttribute(s.share, 4)); g.setAttribute('plus', g.attributes.position);
    const lists = [['spot', 4], ['size', 4], ['tone', 3]].map(([name, n]) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(most * n), n); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); return a; }); g.instanceCount = 0;
    m = new THREE.Mesh(g, this.material); m.frustumCulled = false; m.visible = false; m.receiveShadow = true; m.castShadow = level < 2 && kind < KIND.SKYLIGHT; m.customDepthMaterial = this.cast; Object.assign(m, { lists, most, n: 0, faces: s.share.length / 12 }); this.object.add(m); this.kinds.set(key, m); return m;
  }
  /** Write the lists of what the camera sees, if it has moved or turned enough to matter. */
  place() {
    const e = this.eye, p = e.position; e.getWorldDirection(this.looking); const fov = e.projectionMatrix.elements[0]; if (p.distanceTo(this.was) < 3 && this.looking.dot(this.way) > .9997 && fov === this.fov) return; this.was.copy(p); this.way.copy(this.looking); this.fov = fov;
    const { planes } = this.frustum.setFromProjectionMatrix(this.mix.multiplyMatrices(e.projectionMatrix, e.matrixWorldInverse)), cover = this.city.cover, reach = this.reach.value; let floors = 0;
    const sees = (b, margin = 0) => { const dx = Math.max(b[0] - p.x, 0, p.x - b[2]), dy = Math.max(b[1] + p.z, 0, -p.z - b[3]); return Math.hypot(dx, dy, Math.max(0, p.y - b[4])) < reach + margin && within(planes, b[0], b[1], b[2], b[3], b[4]) && !cover?.box(b[0], b[1], b[2], b[3], b[4]); };
    for (const v of this.cells.values()) if (v.tiled) { const x = v.i * CELL, y = v.j * CELL; v.tiled.pick(b => sees([b[0] + x, b[1] + y, b[2] + x, b[3] + y, b[4]])); for (const g of v.floor.geometry.groups) floors += g.count / 3; v.floor.visible = v.floor.geometry.groups.length > 0; }
    for (let tries = 0; tries < 5; tries++) { this.faces = floors + this.write(p, sees, reach); if (this.faces - floors > BUDGET && this.fit > .3) this.fit = Math.max(.3, this.fit * Math.min(.92, Math.sqrt(BUDGET / (this.faces - floors)))); else { if (this.faces - floors < BUDGET * .7) this.fit = Math.min(1, this.fit * 1.06); break; } }
    for (const m of this.kinds.values()) { m.visible = m.n > 0; m.geometry.instanceCount = m.n; m.position.set(this.ox, 0, this.oz); if (m.n) for (const a of m.lists) { a.clearUpdateRanges(); a.addUpdateRange(0, m.n * a.itemSize); a.needsUpdate = true; } }
  }
  write(p, sees, reach) {
    const ox = this.ox = Math.round(p.x / 50) * 50, oz = this.oz = Math.round(p.z / 50) * 50, fit = this.fit; let faces = 0; for (const m of this.kinds.values()) m.n = 0;
    for (const v of this.cells.values()) {
      if (!v.start) continue; const cx = v.i * CELL, cy = v.j * CELL, lo = q => Math.max(0, Math.floor((q - reach) / PATCH)), hi = q => Math.min(SIDE - 1, Math.floor((q + reach) / PATCH));
      for (let i = lo(p.x - cx); i <= hi(p.x - cx); i++) for (let j = lo(-p.z - cy); j <= hi(-p.z - cy); j++) {
        const s = i * SIDE + j, from = v.start[s], to = v.start[s + 1]; if (from === to || !sees([cx + i * PATCH, cy + j * PATCH, cx + (i + 1) * PATCH, cy + (j + 1) * PATCH, v.high[s]])) continue;
        for (let q = from, o = from * 11; q < to; q++, o += 11) {
          const r = v.rows, kind = r[o], X = cx + r[o + 1], Z = -cy - r[o + 2], up = r[o + 3], d = Math.hypot(X - p.x, up - p.y, Z - p.z), [fine, mid, far] = LEVELS[kind], size = kind < 2 ? Math.min(1, .6 + r[o + 4] * .45) : 1; if (d > far * fit * size && d > 260 * fit || d > reach || p.y < up - 1 && d > 60) continue;
          const m = this.mesh(kind, d < fine * fit ? 0 : d < mid * fit ? 1 : 2), n = m.n; if (n >= m.most) continue; const [A, B, C] = m.lists, a = A.array, b = B.array, c = C.array; m.n++; faces += m.faces;
          a[n * 4] = X - ox; a[n * 4 + 1] = up; a[n * 4 + 2] = Z - oz; a[n * 4 + 3] = r[o + 6]; b[n * 4] = r[o + 4]; b[n * 4 + 1] = r[o + 5]; b[n * 4 + 2] = r[o + 7]; b[n * 4 + 3] = chance(r[o + 1], r[o + 2]); c[n * 3] = r[o + 8]; c[n * 3 + 1] = r[o + 9]; c[n * 3 + 2] = r[o + 10];
        }
      }
    }
    return faces;
  }
}
