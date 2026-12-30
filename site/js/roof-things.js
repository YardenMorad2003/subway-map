// What a roof has close to the camera: the thickness of its parapets with their coping, the dirt along them, and lift houses, air conditioners, skylights, chimneys, water tanks, vents and pipes.
//
// From further off all that is plain boxes in the square's own shapes (thing() in shapes.js). Within `reach` of the camera the walls' shader folds those boxes up (TIDY) and this draws them instead, so both go by patches of 50 m.
// roof-shapes.js finds the places when the camera comes near a square; roof-models.js has the shapes. The lists of what to draw are written anew when the camera has moved a few metres.
import * as THREE from 'three';
import { WALLS_ABOVE } from './above.js';
import { PHOTO } from './earth.js';
import { shared } from './railway.js';
import { THING } from './shapes.js';
import { MADE_UP, OF, PATCH, SIDE, SORT, SPARE, model } from './roof-models.js';

const CELL = 2000, KINDS = Object.keys(SORT).length, NEAR = 130, SMALL = 170, EDGE = 280, WIDE = 420, UP = 700, RIM = 1100, TOP = 950;   // metres: how far from the camera full shapes, small things, parapets and simple shapes reach; above UP nothing else is drawn. RIM: how far the light tops of parapets reach, seen from below TOP
/** For the vertices of the walls: folds up a box that this file draws. uTidy is the camera's x and z, and the square of the reach. */
export const TIDY = `if (vKindAt == 9. && vWay > ${THING - 0.5}) { vec2 gap = (floor(spot / ${PATCH}.) + .5) * ${PATCH}. + modelMatrix[3].xz - uTidy.xy; if (dot(gap, gap) < uTidy.z) transformed = vec3(spot.x, 0., spot.y); }`;

/** Shader code: chance, soft blots, thin lines and how solid a thing is. Needs uSurface and city.glass. */
export const NOISE = `float hash(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
  float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash(vec3(i, 3.)), hash(vec3(i + vec2(1., 0.), 3.)), f.x), mix(hash(vec3(i + vec2(0., 1.), 3.)), hash(vec3(i + 1., 3.)), f.x), f.y); }
  float seam(float x, float h, float w) { return clamp((min(x + w * .5, h) - max(x - w * .5, -h)) / w, 0., 1.); }
  uniform highp sampler2DArray uSurface; float stuff(vec2 p, float size, int layer) { return texture(uSurface, vec3(p / size, float(layer))).r - .5; }
  uniform float uDay, uSolid, uGlassTo, uHole; uniform vec3 uHaze;
  float solid(vec3 p) { return mix(uSolid, 1., max(smoothstep(uGlassTo, uGlassTo * 1.25 + 1., length(p)), uHole > 0. ? smoothstep(uHole, uHole * 1.5, length(p.xy) / max(p.z, .1)) : 0.)); }`;
const COLOUR = `vec3 paint(float v) { v = floor(v + .5); return pow(vec3(floor(v / 65536.), floor(mod(v, 65536.) / 256.), mod(v, 256.)) / 255., vec3(2.2)); }`;

const thingVertex = `attribute vec3 share, plus, of; attribute vec4 spot, size; attribute float tone; varying vec4 vPlace, vSize; varying vec3 vTone; varying vec2 vRing; varying vec3 vFlat; uniform float uSmall; ${COLOUR}
  vec3 shaped() { vec3 p = share * vec3(size.x, size.z, size.y) + plus + vec3(of.x, 0., of.y) * min(size.x * .5, size.y); if (of.z == ${OF.DOOR}. || of.z == ${OF.STEEL}. && plus.y > 2. || of.z == ${OF.LAMP}.) p.y = min(p.y, size.z - .2 + (of.z == ${OF.LAMP}. ? .1 : 0.)); return p; }`;
const thingPlace = `vec3 own = shaped(); vPlace = vec4(own, of.z); vSize = size; vTone = paint(tone); vRing = of.xy; float c = cos(spot.w), s = sin(spot.w); vec3 transformed = vec3(own.x * c + own.z * s, own.y, own.z * c - own.x * s) + spot.xyz; if (uSmall > 0.) { float far = distance((modelMatrix * vec4(transformed, 1.)).xyz, cameraPosition); transformed = mix(transformed, spot.xyz, smoothstep(uSmall * .8, uSmall, far)); } vFlat = (modelMatrix * vec4(transformed, 1.)).xyz;`;

const thingFragment = `
  int of = int(vPlace.w + .5); vec3 at = vPlace.xyz, dx = dFdx(at), dy = dFdy(at), side = abs(normalize(cross(dx, dy) + 1e-9)); float seed = abs(vSize.w), seed2 = fract(seed * 7.31), px = max(length(dx), length(dy)), w = max(px * .8, .002), glow = 0., gloss = 0.; vec2 p = side.y > .7 ? at.xz : side.x > side.z ? at.zy : at.xy; vec3 c = vTone;
  float dirt = stuff(p + seed * 9., 2.6, 7), foot = smoothstep(.55, 0., at.y);
  if (of == ${OF.WALL} || of == ${OF.BRICK}) {
    bool brick = c.r > c.b * 1.5 || of == ${OF.WALL} && seed2 < .35; if (brick) { vec4 b = texture(uSurface, vec3(p / vec2(1.68, 1.608), 0.)); c *= 1. + (b.r - .5) * .9; c = mix(c, c * .6 + .05, smoothstep(.62, .22, b.a) * .8); } else c *= 1. + stuff(p, 2.4, 4) * .5;
    c *= 1. + dirt * .35; c = mix(c, vec3(.05), smoothstep(w, -w, at.y - .28 - .04 * seed) * .75);   // the roofing is turned up at its foot
    c *= 1. - .25 * puff(vec2(p.x * 2.2, p.y * .22)) * smoothstep(1.6, 0., vSize.z - at.y);
  } else if (of == ${OF.SLAB}) c = (side.y > .7 ? (seed < .5 ? vec3(.11, .11, .115) : vec3(.36, .37, .37)) : vec3(.30, .29, .27)) * (1. + stuff(p, .8, 6) * .5) * (1. + dirt * .5);
  else if (of == ${OF.PANEL} || of == ${OF.ZINC}) {
    c = of == ${OF.ZINC} ? vec3(.37, .385, .39) : mix(vec3(.36, .37, .36), seed2 < .4 ? vec3(.47, .45, .39) : vec3(.44, .46, .46), .7) * (.85 + .3 * seed); float bay = 1.15, x = p.x / bay, one = hash(vec3(floor(x), seed * 91., 2.)); c *= 1. + dirt * .30 + stuff(p, 2., 5) * .25;
    if (of == ${OF.PANEL} && side.y < .7) { float e = (.5 - abs(fract(x) - .5)) * bay; c *= .95 + .1 * one; c *= 1. - .55 * seam(e, .010, w); vec2 u = vec2(fract(x) * bay, at.y); float v = max(abs(u.x - bay * .5) - bay * .34, abs(u.y - vSize.z * .55) - vSize.z * .22); if (one > .55 && seed2 < .7) { float slat = fract(at.y / .075); c = mix(c, c * mix(.42, mix(.18, 1.05, smoothstep(.25, .8, slat)), clamp(.03 / w, 0., 1.)), smoothstep(w, -w, v)); } else c *= 1. - .35 * seam(v, .008, w); }
    c = mix(c, c * vec3(.62, .42, .28), .45 * smoothstep(.60, .85, puff(vec2(p.x * 1.7, p.y * .5) + seed * 30.)) * foot); gloss = .22;
  } else if (of == ${OF.GRILLE}) {
    float slat = fract(at.y / .07), show = clamp(.030 / w, 0., 1.), post = seam((.5 - abs(fract(p.x / .92) - .5)) * .92, .035, w), rim = max(seam(vSize.z - at.y, .07, w), post); vec3 metal = mix(vec3(.34, .35, .35), vec3(.42, .41, .37), seed2); c = metal * mix(.46, mix(.13, .95, smoothstep(.2, .85, slat)), show); c = mix(c, metal * .95, rim); c *= 1. + dirt * .4;
  } else if (of == ${OF.FANS}) {
    vec2 half_ = vSize.xy, u; float R; bool ring = dot(vRing, vRing) > 0.; c = vec3(.40, .41, .405) * (1. + dirt * .4);
    if (side.y > .7) {
      if (vSize.z > 2.5 && vPlace.w > 3.5 && half_.x > 1.4 && at.y < vSize.z - .05) { u = vec2(abs(at.x) - half_.x * .5, at.z); R = min(half_.x * .5, half_.y) * .82; } else { vec2 n = max(vec2(1.), floor(half_ * 2. / clamp(min(half_.x, half_.y) * 2., .7, 2.3) + .35)), cell = half_ * 2. / n, g = (at.xz + half_) / cell; u = (fract(g) - .5) * cell; R = min(cell.x, cell.y) * .41; if (hash(vec3(floor(g), seed * 17.)) < .12 || vTone.b < ${((145.5 / 255) ** 2.2).toFixed(4)}) R = 0.; }   // only the machines on the city's list have fans (SHUT in roof-shapes.js)
      float d = length(u), a = atan(u.y, u.x), in_ = smoothstep(w, -w, d - R); float blade = smoothstep(-.25, .25, sin(a * 5. + d / max(R, .1) * 1.6 + seed * 6.)), wires = seam(abs(fract(d / .07) - .5) * .07, .006, w); vec3 hole = mix(vec3(.018), vec3(.13), blade * smoothstep(R, R * .8, d) * clamp(.12 / w, 0., 1.)); hole = mix(hole, vec3(.20), smoothstep(w, -w, d - R * .2)); hole = mix(hole, vec3(.34), wires * .55); hole = mix(hole, vec3(.15), smoothstep(.05, .3, w)); c = mix(c, hole, in_ * step(.01, R)); c *= 1. - .35 * seam(d - R, .03, w) * step(.01, R);
    }
  } else if (of == ${OF.WOOD}) {
    float round_ = atan(at.z, at.x), n = floor(vSize.x * 6.2832 / .15 + .5), s = round_ / 6.2832 * n, stave = hash(vec3(floor(s), seed * 31., 4.)), show = clamp(.05 / w, 0., 1.), up = at.y / vSize.z; if (side.y > .7) c *= .3; else {
      c *= mix(vec3(1.), seed2 < .3 ? vec3(1.25, 1.3, 1.35) : seed2 < .65 ? vec3(1.12, 1., .86) : vec3(.72, .72, .74), .8); vec2 g = vec2(round_ * vSize.x, at.y); c *= 1. + (stave - .5) * .55 * show + stuff(vec2(g.y, g.x) , 1.4, 7) * .0 + stuff(g, 1.9, 7) * .75; c *= 1. - .55 * seam((.5 - abs(fract(s) - .5)) * .15, .007, w); c *= 1. - .30 * smoothstep(.45, .34, up);
      float h = (up - .34) / .46, k = h * 9. - 2.2 * h * h, e = abs(fract(k) - .5), hoop = seam((.5 - e) * vSize.z * .46 / 8., .018, w); c = mix(c, vec3(.045, .038, .034), hoop * .85); }
  } else if (of == ${OF.CONE}) { float a = atan(at.z, at.x) / 6.2832 * 12.; c = (seed2 < .5 ? vec3(.10, .085, .075) : vec3(.17, .165, .16)) * (.88 + .24 * hash(vec3(floor(a), seed * 9., 1.))) * (1. + dirt * .6); c *= 1. - .4 * seam((.5 - abs(fract(a) - .5)) * .4, .012, w); }
  else if (of == ${OF.STEEL}) c = vec3(.085, .080, .078) * (1. + dirt * .8);
  else if (of == ${OF.DOOR}) { c = seed < .3 ? vec3(.16, .17, .17) : seed < .6 ? vec3(.10, .055, .04) : seed < .8 ? vec3(.05, .085, .07) : vec3(.32, .31, .28); c *= 1. + dirt * .5; c = mix(c, vec3(.5), smoothstep(w, -w, length(at.xy - vec2(.36, 1.02)) - .035)); }
  else if (of == ${OF.GLASS}) { vec2 g = vec2(at.x / .62, at.z / .8); float bars = seam((.5 - abs(fract(g.x) - .5)) * .62, .022, w); c = mix(vec3(.16, .20, .205) * (1. + dirt * .9), vec3(.34, .35, .345), bars); gloss = .9 * (1. - bars); glow = step(.62, seed2) * (1. - bars) * .55; }
  else if (of == ${OF.BLACK}) c = vec3(.035); else if (of == ${OF.WHITE}) c = vec3(.55, .56, .56) * (1. + dirt * .3); else if (of == ${OF.CLAY}) c = (vTone.r > vTone.b * 1.6 ? vec3(.24, .12, .08) : vec3(.27, .27, .26)) * (1. + dirt * .6);
  else if (of == ${OF.LAMP}) { c = vec3(.5, .47, .40); glow = seed < .7 ? 2.6 : 0.; }
  if (of == ${OF.WALL} || of == ${OF.BRICK}) c = wallAbove(c, seed, false);
  float seen = smoothstep(.045, .10, px) * smoothstep(.7, .8, side.y) * step(vSize.z * .7, at.y); if (of == ${OF.WOOD} || of == ${OF.CONE} || of == ${OF.STEEL}) seen = 0.; if (of == ${OF.FANS}) seen *= 1. - .6 * smoothstep(50., 90., vFlat.y);   // photos of tall buildings lean, so their fans are not where they should be
  vec2 east = dFdx(vFlat.xz), north = dFdy(vFlat.xz); if (seen > 0.) c = mix(c, roofAbove(photo(vFlat.xz, east, north), 0.), seen);
  c *= mix(.72, 1., smoothstep(0., .5, at.y));   // the sky reaches less far down
  diffuseColor.rgb = max(c, 0.) * mix(vec3(.16, .19, .27), vec3(1.), uDay); diffuseColor.a = solid(vViewPosition);`;
const thingLight = `
  if (gloss > 0.) { vec3 v = normalize((vec4(-vViewPosition, 0.) * viewMatrix).xyz), n = normalize((vec4(normal, 0.) * viewMatrix).xyz), r = reflect(v, n); vec3 sky = mix(uHaze, vec3(.20, .36, .60), 1. - exp(-max(r.y, 0.) * 2.4)) * mix(.05, 1., uDay); outgoingLight = mix(outgoingLight, mix(vec3(.12) * uDay, sky, smoothstep(-.1, .1, r.y)), gloss * (.10 + .6 * pow(1. - max(dot(-v, n), 0.), 4.))); }
  outgoingLight += vec3(1., .72, .38) * glow * (1. - uDay);
  #include <opaque_fragment>`;

// An edge of a roof, seen in section: [how far in, how far up, 0 for the roof or 1 for the top of the parapet, which face]. x is 0 at its start and 1 at its end.
const SECTION = [[-.05, -.13, 1, 0], [-.05, .05, 1, 0], [-.05, .05, 1, 1], [1, .05, 1, 1], [1, .05, 1, 2], [1, -.08, 1, 2], [.9, -.08, 1, 3], [.9, 0, 0, 3]], FACES = [[0, 1], [2, 3], [4, 5], [6, 7]];
const edgeVertex = `attribute vec4 part, from; attribute vec4 to; attribute vec2 paint_; varying vec4 vPlace; varying vec4 vAbout; varying vec3 vTone; ${COLOUR}
  /** in_: metres from the outline inwards. Corners are cut so that two edges meet. */
  vec3 along(float in_, float up, float end) { vec2 a = from.xz, b = to.xy, d = b - a; float l = max(length(d), .01); d /= l; vec2 n = vec2(d.y, -d.x); float s0 = min(from.w * in_, l * .5), s1 = max(l + floor(to.w) / 100. * in_, l * .5); vec2 q = a + d * mix(s0, s1, end) + n * in_; return vec3(q.x, up, q.y); }`;
const edgePlace = `float code = mod(paint_.y, 8.), type = mod(code, 4.), thick = code > 3.5 ? .20 : .32, rim = to.z, high = rim > .05 ? rim : type > .5 ? .16 : .12, in_ = part.y > 0. ? part.y * thick : type > .5 ? 0. : part.y, up = from.y + part.z + part.w * high; vec3 transformed = along(in_, up, position.x); if (type > 1.5) transformed = vec3(from.x, 0., from.z);
  vPlace = vec4(position.x * length(to.xy - from.xz), up - from.y, in_ / thick, position.y); vAbout = vec4(high, floor(paint_.y / 8.) / 31., type, thick); vTone = paint(paint_.x);`;
const edgeFragment = `
  float face = floor(vPlace.w + .5), s = vPlace.x, y = vPlace.y, seed = vAbout.y, px = max(length(vec2(dFdx(s), dFdy(s))), length(vec2(dFdx(y), dFdy(y)))), w = max(px * .8, .002), low = 1. - step(.3, vAbout.x), dirt = stuff(vec2(s, y + seed * 40.), 2.6, 7); vec3 c;
  float kind = fract(seed * 5.3), stone = low > .5 ? 3. : kind < .45 ? 0. : kind < .72 ? 1. : 2.;   // the coping: stone, glazed tiles, or sheet metal
  if (face < 2.5) { float bay = stone < .5 ? 1.15 : stone < 1.5 ? .61 : 2.4, x = s / bay; c = stone < .5 ? vec3(.36, .345, .31) : stone < 1.5 ? vec3(.27, .13, .08) : stone < 2.5 ? vec3(.33, .345, .35) : mix(vec3(.10), vec3(.34, .35, .35), step(.5, seed)); c *= .92 + .16 * hash(vec3(floor(x), seed * 71., 6.)); c *= 1. - .5 * seam((.5 - abs(fract(x) - .5)) * bay, .012, w); c *= 1. + dirt * .55; if (face > .5 && face < 1.5) c *= 1. - .18 * abs(vPlace.z - .5); }
  else {   // inside: brick, coated or bare, with the roofing turned up along its foot
    c = vTone * .85; vec4 b = texture(uSurface, vec3(vec2(s, y) / vec2(1.68, 1.608), 0.)); c *= 1. + (b.r - .5) * .8; c = mix(c, c * .6 + .04, smoothstep(.62, .22, b.a) * .7); if (kind > .55) c = mix(c, vec3(.36, .37, .37), .75) ; float turned = .30 + .03 * puff(vec2(s * .8, seed * 9.)); c = mix(c, seed > .55 ? vec3(.30, .31, .31) : vec3(.05, .05, .053), smoothstep(w, -w, y - turned)); c *= 1. + dirt * .6; c *= mix(.62, 1., smoothstep(0., .5, y)); c *= 1. - .35 * smoothstep(.22, 0., vAbout.x - y);
  }
  diffuseColor.rgb = max(c, 0.) * mix(vec3(.16, .19, .27), vec3(1.), uDay); diffuseColor.a = solid(vViewPosition);`;

// The same edges from further off: only the top of the parapet, never thinner than a pixel. All of a square's lie ready on the graphics card.
const rimVertex = `attribute vec4 from, to; varying vec3 vAbout; uniform vec4 uRim;`;   // uRim: metres to a pixel at a metre, from how far, up to how far, how much of the width is left
const rimPlace = `vec3 a = (modelMatrix * vec4(from.xyz, 1.)).xyz; vec2 d = vec2(from.w, to.x) - from.xz; float l = max(length(d), .01), far = distance(a + vec3(d.x, 0., d.y) * .5, cameraPosition), wide = clamp(far * uRim.x * .9, .32, .95) * uRim.w * step(uRim.y, far) * smoothstep(uRim.z, uRim.z * .85, far); d /= l;
  float in_ = position.y > 0. ? wide : -.06 * step(.01, wide), s = mix(min(to.y * in_, l * .5), max(l + to.z * in_, l * .5), position.x); vec2 q = from.xz + d * s + vec2(d.y, -d.x) * in_; vec3 transformed = vec3(q.x, from.y + .03, q.y); if (wide <= 0.) transformed = vec3(from.x, 0., from.z); vAbout = vec3(to.w, position.x * l, wide);`;
const rimFragment = `
  float kind = fract(vAbout.x * 5.3); vec3 c = kind < .45 ? vec3(.47, .45, .40) : kind < .72 ? vec3(.40, .33, .28) : vec3(.44, .46, .47); c *= .9 + .2 * hash(vec3(floor(vAbout.y / 2.4), vAbout.x * 71., 6.));
  diffuseColor.rgb = c * mix(vec3(.16, .19, .27), vec3(1.), uDay); diffuseColor.a = solid(vViewPosition);`;

export class Roofs {
  /** @param city for its worker, its squares and how see-through it is; @param surface the materials of the walls */
  constructor(small, city, surface) {
    this.small = small; this.city = city; this.object = new THREE.Group(); this.object.visible = false; this.cells = new Map(); this.uniforms = { uTidy: { value: new THREE.Vector4(0, 0, 0, 0) } }; this.was = new THREE.Vector3(1e9, 0, 0); this.way = new THREE.Vector3(); this.looking = new THREE.Vector3(); this.frustum = new THREE.Frustum(); this.mix = new THREE.Matrix4();
    const uniforms = this.shared = { uDay: shared.uDay, uHaze: shared.uHaze, ...surface, ...city.glass }, solid = { flatShading: true, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };
    const photo = `\n#define vWall vFlat\n${PHOTO}${WALLS_ABOVE}`;
    const stuff = (vertex, place, fragment, light, more = {}) => { const m = new THREE.MeshLambertMaterial(solid), seen = light && photo; m.onBeforeCompile = s => { Object.assign(s.uniforms, uniforms, more, seen ? city.earth.uniforms : {}); s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${vertex}`).replace('#include <begin_vertex>', place); s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${vertex.match(/varying[^;]*;/g).join(' ')} ${seen ? seen + NOISE.replace('uniform float uDay, ', 'uniform float ') : NOISE}`).replace('#include <color_fragment>', fragment); if (light) s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', light); }; m.customProgramCacheKey = () => fragment.length + '' + !!more.uSmall; return m; };
    this.far = { value: SMALL }; this.big = stuff(thingVertex, thingPlace, thingFragment, thingLight, { uSmall: { value: 0 } }); this.little = stuff(thingVertex, thingPlace, thingFragment, thingLight, { uSmall: this.far }); this.edge = stuff(edgeVertex, edgePlace, edgeFragment); this.rim = stuff(rimVertex, rimPlace, rimFragment, '', { uRim: this.reach = { value: new THREE.Vector4(0, EDGE, RIM, 1) } }); this.strip = new THREE.BufferAttribute(new Float32Array([0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0]), 3); this.shade = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }); this.shade.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${edgeVertex}`).replace('#include <begin_vertex>', edgePlace); };
    this.kinds = []; this.edges = this.border(this.edge, small ? 5000 : 8000); this.dark();
    const move = this.object.updateMatrixWorld; this.object.updateMatrixWorld = force => { if (this.object.visible) this.place(); move.call(this.object, force); };
  }
  see(solid) { this.rim.alphaToCoverage = this.big.alphaToCoverage = this.little.alphaToCoverage = this.edge.alphaToCoverage = solid < 1; }
  list(g, name, n, size) { const a = new THREE.InstancedBufferAttribute(new Float32Array(n * size), size); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); return a; }
  mesh(g, material) { g.instanceCount = 0; const m = new THREE.Mesh(g, material); m.frustumCulled = false; m.visible = false; m.receiveShadow = !this.small; this.object.add(m); return m; }
  /** The two shapes of a kind, made when the first of them comes near. */
  kind(q) {
    if (this.kinds[q]) return this.kinds[q]; const make = (fine, most) => { const { share, plus, of } = model(q, fine), g = new THREE.InstancedBufferGeometry(); for (const [k, v] of Object.entries({ position: share, share, plus, of })) g.setAttribute(k, new THREE.Float32BufferAttribute(v, 3)); const m = this.mesh(g, q < MADE_UP ? this.big : this.little); return Object.assign(m, { most, n: 0, faces: share.length / 9, lists: [this.list(g, 'spot', most, 4), this.list(g, 'size', most, 4), this.list(g, 'tone', most, 1)] }); };
    return this.kinds[q] = q < MADE_UP ? { near: make(true, 600), far: make(false, q > 1 && q < 6 && q !== 3 ? 1500 : 3000) } : { near: make(true, 800) };
  }
  border(material, most) {
    const g = new THREE.InstancedBufferGeometry(), position = [], part = []; for (const [a, b] of FACES) for (const [k, x] of [[a, 0], [a, 1], [b, 1], [a, 0], [b, 1], [b, 0]]) { const [i, u, top, face] = SECTION[k]; position.push(x, face, 0); part.push(0, i, u, top); }
    g.setAttribute('position', new THREE.Float32BufferAttribute(position, 3)); g.setAttribute('part', new THREE.Float32BufferAttribute(part, 4)); const lists = this.edgeLists = [this.list(g, 'from', most, 4), this.list(g, 'to', most, 4), this.list(g, 'paint_', most, 2)], m = this.mesh(g, material); if (!this.small) { m.castShadow = true; m.customDepthMaterial = this.shade; } return Object.assign(m, { most, n: 0, lists });
  }
  /** Dirt that rain leaves along the edges of roofs, and the dark at the foot of what stands on them. */
  dark() {
    const uniforms = { ...this.shared, uFar: { value: EDGE } }, base = { transparent: true, depthWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2, uniforms }, g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); ['from', 'to', 'paint_'].forEach((k, i) => g.setAttribute(k, this.edgeLists[i]));
    this.dirt = this.mesh(g, new THREE.ShaderMaterial({ ...base, vertexShader: `${edgeVertex.replace('attribute vec4 part, from;', 'attribute vec4 from;')} varying vec3 vWorld; void main() { float code = mod(paint_.y, 8.), type = mod(code, 4.), thick = type > 1.5 ? 0. : (code > 3.5 ? .20 : .32) * .9; vec3 p = along(thick + position.y * 1.25, from.y + .02, position.x); vPlace = vec4(position.x * length(to.xy - from.xz), position.y, 0., 0.); vAbout = vec4(to.z, floor(paint_.y / 8.) / 31., type, 0.); vTone = vec3(0.); vec4 at = modelMatrix * vec4(p, 1.); vWorld = at.xyz; gl_Position = projectionMatrix * viewMatrix * at; }`,
      fragmentShader: `varying vec4 vPlace, vAbout; varying vec3 vWorld; ${NOISE} uniform float uFar; void main() { float far = distance(vWorld, cameraPosition), y = vPlace.y, a = .50 * exp(-y * 9.) + .42 * smoothstep(1., 0., y / (.30 + .70 * puff(vec2(vPlace.x * .7, vAbout.y * 50.)))) * (.55 + .45 * puff(vWorld.xz * 2.7)); gl_FragColor = vec4(vec3(.020, .018, .015) * mix(.3, 1., uDay), a * .85 * (1. - smoothstep(uFar * .55, uFar * .9, far)) * step(.9, solid(vec3(0., 0., far))));\n#include <colorspace_fragment>\n}` }));
    const f = new THREE.InstancedBufferGeometry(); f.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 1, 1, 0, 1, 1, 0, -1, -1, 0, -1], 3)); f.setIndex([0, 1, 2, 0, 2, 3]);
    this.under = this.mesh(f, new THREE.ShaderMaterial({ ...base, vertexShader: `attribute vec4 spot, size; varying vec2 vAt, vHalf; varying vec3 vWorld; void main() { vHalf = size.xy; vAt = position.xz * (vHalf + .6); float c = cos(spot.w), s = sin(spot.w); vec4 at = modelMatrix * vec4(vAt.x * c + vAt.y * s + spot.x, spot.y + .03, vAt.y * c - vAt.x * s + spot.z, 1.); vWorld = at.xyz; gl_Position = projectionMatrix * viewMatrix * at; }`,
      fragmentShader: `varying vec2 vAt, vHalf; varying vec3 vWorld; ${NOISE} uniform float uFar; void main() { vec2 q = abs(vAt) - vHalf + .1; float d = length(max(q, 0.)) + min(max(q.x, q.y), 0.), far = distance(vWorld, cameraPosition); gl_FragColor = vec4(0., 0., 0., .60 * (1. - smoothstep(-.1, .62, d)) * (1. - smoothstep(${NEAR * .8}., ${NEAR}., far)) * step(.9, solid(vec3(0., 0., far)))); }` })); this.under.lists = [this.list(f, 'spot', 1600, 4), this.list(f, 'size', 1600, 4)]; this.under.most = 1600; this.dirt.renderOrder = this.under.renderOrder = 1;
  }

  /** The tops of a square's parapets, in nine parts, so that those out of view can be skipped. They stay as they are. */
  rims(v) {
    const all = new THREE.InstancedInterleavedBuffer(v.rim, 8), box = new THREE.Vector3(CELL / 6, 200, CELL / 6).length(); v.rims = [];
    for (let k = 0; k < 9; k++) {
      const n = v.rimAt[k + 1] - v.rimAt[k]; if (!n) continue; const g = new THREE.InstancedBufferGeometry(), at = v.rimAt[k] * 8; g.setAttribute('position', this.strip); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('from', new THREE.InterleavedBufferAttribute(all, 4, at)); g.setAttribute('to', new THREE.InterleavedBufferAttribute(all, 4, at + 4)); g.instanceCount = n;
      g.boundingSphere = new THREE.Sphere(new THREE.Vector3(((k / 3 | 0) + .5) * CELL / 3, 100, (k % 3 + .5) * CELL / 3 - CELL), box); const m = new THREE.Mesh(g, this.rim); m.position.set(v.i * CELL, 0, -v.j * CELL); m.receiveShadow = true; this.object.add(m); v.rims.push(m); m.fixed = true;
    }
    v.rim = null;
  }
  /** Whether to draw at all, from how far away one looks. Loads the squares near the camera. */
  update(D) {
    const c = this.city, e = this.eye = c.things.eye, on = !!e && c.earth.amount > .5 && !c.earth.quiet && D < 3200 && e.position.y < (this.small ? UP : TOP) && c.near.visible; if (!on) { this.object.visible = false; this.uniforms.uTidy.value.z = 0; return; } this.object.visible = true;
    const x = e.position.x, y = -e.position.z, now = performance.now(), reach = this.small ? WIDE + 260 : RIM; for (let i = Math.floor((x - reach) / CELL); i <= Math.floor((x + reach) / CELL); i++) for (let j = Math.floor((y - reach) / CELL); j <= Math.floor((y + reach) / CELL); j++) {
      const k = i + '_' + j; if (!c.have.d.has(k)) continue; let v = this.cells.get(k); if (!v) { this.cells.set(k, v = { i, j }); c.ask('roofs', `d/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`, { cell: k, few: this.small }).then(g => { Object.assign(v, g); if (!this.small && this.cells.get(k) === v) this.rims(v); this.was.x = 1e9; c.changed = true; }).catch(e => { console.warn('Roofs did not load', e); v.failed = true; }); } v.used = now;
    }
    for (const [k, v] of this.cells) if (v.used < now && this.cells.size > (this.small ? 2 : 8)) { this.cells.delete(k); for (const m of v.rims || []) { this.object.remove(m); m.geometry.dispose(); } }
  }

  /** Write the lists of what the camera sees, if it has moved or turned enough to matter. */
  place() {
    const e = this.eye; if (!e) return; const p = e.position; e.getWorldDirection(this.looking); const fov = e.projectionMatrix.elements[0], ready = this.ready(p); if (ready === this.whole && p.distanceTo(this.was) < 3 && this.looking.dot(this.way) > .9997 && fov === this.fov) return; this.was.copy(p); this.way.copy(this.looking); this.fov = fov; this.whole = ready;
    this.frustum.setFromProjectionMatrix(this.mix.multiplyMatrices(e.projectionMatrix, e.matrixWorldInverse)); const ox = Math.round(p.x / 50) * 50, oz = Math.round(p.z / 50) * 50, ex = Math.round(p.x), ez = Math.round(p.z),  wide = ready ? Math.floor(WIDE * Math.min(1, Math.max(0, (UP - p.y) / 150))) : 0, tidy = this.uniforms.uTidy.value.set(ex, ez, wide * wide + .5, 0); if (!wide) tidy.z = 0;
    this.far.value = SMALL; for (const m of this.object.children) if (!m.fixed) m.n = 0; const near = [];
    if (wide) for (const c of this.cells.values()) {
      if (!c.edge) continue; const cx = c.i * CELL, cz = -c.j * CELL, lo = (v, o) => Math.max(0, Math.floor((v - o - wide) / PATCH) + SPARE), hi = (v, o) => Math.min(SIDE - 1, Math.floor((v - o + wide) / PATCH) + SPARE);
      for (let a = lo(ex, cx); a <= hi(ex, cx); a++) for (let b = lo(ez, cz - CELL); b <= hi(ez, cz - CELL); b++) {
        const mx = cx + (a - SPARE + .5) * PATCH, mz = cz - CELL + (b - SPARE + .5) * PATCH, gx = mx - ex, gz = mz - ez, flat = gx * gx + gz * gz; if (flat >= tidy.z) continue; const at = a * SIDE + b, up = p.y - c.high[at], d = Math.max(0, Math.hypot(Math.sqrt(flat), Math.max(0, up)) - 25); if (!this.sees(mx, mz, c.high[at])) continue;
        const above = p.y > c.low[at] - 1; for (let q = 0; q < KINDS; q++) { if (q >= MADE_UP && (d > SMALL || !above)) break; if (!above && (q === SORT.CONDENSER || q === SORT.SKYLIGHT)) continue; const s = q * SIDE * SIDE + at, from = c.thingAt[s], to = c.thingAt[s + 1]; if (from === to) continue; const k = this.kind(q), fine = q >= MADE_UP || d < NEAR && (above || q === SORT.TANK); this.copy(fine ? k.near : k.far, k.far, c, from, to, cx - ox, cz - oz, fine); }
        if (above && d < EDGE && c.edgeAt[at] < c.edgeAt[at + 1]) near.push([d, c, at]);
      }
    }
    near.sort((a, b) => a[0] - b[0]); const E = this.edges, [A, B, C] = E.lists.map(l => l.array); let last = EDGE;
    for (const [d, c, at] of near) {
      const x = c.i * CELL - ox, z = -c.j * CELL - oz, to = c.edgeAt[at + 1]; for (let k = c.edgeAt[at]; k < to && E.n < E.most; k++) { const o = k * 10, v = c.edge; if (v[o + 1] > p.y + 1) break; const n = E.n++ * 4; A[n] = v[o] + x; A[n + 1] = v[o + 1]; A[n + 2] = v[o + 2] + z; A[n + 3] = v[o + 6]; B[n] = v[o + 3] + x; B[n + 1] = v[o + 4] + z; B[n + 2] = v[o + 5]; B[n + 3] = Math.floor(v[o + 7] * 100); C[n / 2] = v[o + 9]; C[n / 2 + 1] = v[o + 8]; }
      if (E.n >= E.most) { last = d; break; }
    }
    this.dirt.material.uniforms.uFar.value = Math.max(40, last); this.reach.value.set(2 / (e.projectionMatrix.elements[5] * innerHeight), wide ? last - 30 : 0, RIM, Math.min(1, Math.max(0, (TOP - p.y) / 150))); this.dirt.n = E.n; let faces = E.n * 10;
    for (const m of this.object.children) { if (m.fixed) { const { x, z } = m.geometry.boundingSphere.center, side = v => Math.max(0, Math.abs(v) - CELL / 6 - 20); m.visible = p.y > 25 && Math.hypot(side(p.x - m.position.x - x), side(p.z - m.position.z - z), Math.max(0, p.y - 450)) < RIM; continue; }   m.visible = m.n > 0; m.position.set(ox, 0, oz); m.geometry.instanceCount = m.n; if (m.faces) faces += m.n * m.faces; if (m.n && m.lists) for (const a of m.lists) { a.clearUpdateRanges(); a.addUpdateRange(0, m.n * a.itemSize); a.needsUpdate = true; } } this.faces = faces;
  }
  /** Have the boxes of every square within reach arrived, and those that stand in for them? */
  ready(p) { let n = 0; for (const c of this.cells.values()) { const x = c.i * CELL, z = -c.j * CELL, gap = Math.hypot(Math.max(x - p.x, 0, p.x - x - CELL), Math.max(z - CELL - p.z, 0, p.z - z)); if (gap > WIDE + 60) continue; if (!c.edge && !c.failed || this.city.cells.get(c.i + '_' + c.j)?.wait !== 0) return false; n++; } return n > 0; }
  sees(x, z, high) { const { planes } = this.frustum; for (let i = 0; i < 4; i++) { const { normal: n, constant } = planes[i], y = n.y > 0 ? high + 12 : 0; if (n.x * x + n.y * y + n.z * z + constant < -60) return false; } return true; }
  /** Add some things to a list, or to `spare` when that is full. The shade under a tank, which stands on legs, is smaller. */
  copy(m, spare, c, from, to, x, z, fine) {
    const v = c.thing, U = this.under, [P, Q] = U.lists; for (let k = from; k < to; k++) {
      if (m.n >= m.most) { if (!spare || m === spare) return; m = spare; } const o = k * 9, n = m.n++, [A, B, C] = m.lists.map(l => l.array), i = n * 4; A[i] = v[o] + x; A[i + 1] = v[o + 1]; A[i + 2] = v[o + 2] + z; A[i + 3] = v[o + 3]; B[i] = v[o + 4]; B[i + 1] = v[o + 5]; B[i + 2] = v[o + 6]; B[i + 3] = v[o + 7]; C[n] = v[o + 8];
      if (fine && v[o + 7] > 0 && U.n < U.most) { const u = U.n++ * 4; P.array.set(A.subarray(i, i + 4), u); Q.array.set(B.subarray(i, i + 4), u); if (m === this.kinds[SORT.TANK]?.near) { Q.array[u] *= .55; Q.array[u + 1] *= .55; } }
    }
  }
}
