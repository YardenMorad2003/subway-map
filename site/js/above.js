// How the city looks from high up: what a photo from a plane shows, and drawn walls seen from the street don't.
//
// From above, one sees roofs in the full sun beside walls in the shade, brick that is deep red rather than bright, and stone that is grey rather than cream. The colours here are chosen by eye.
// All of it comes in slowly between 120 and 450 metres of height, and depends on the height alone, so that nothing changes across a picture.
import * as THREE from 'three';
import { AIR } from './light.js';

/** Shader code. above() is 0 near the street and 1 high up, in the realistic look only. Needs uReal and uDay. */
export const ABOVE = `
  float above() { return smoothstep(120., 450., cameraPosition.y) * uReal; }
  /** More or less contrast around a middle brightness, and more or less colour. */
  vec3 graded(vec3 c, float middle, float steep, float colour) { float l = max(dot(c, vec3(.3, .59, .11)), .002); return max(mix(vec3(l), c, colour), 0.) * pow(l / middle, steep - 1.); }
  float shown = 0.;   // how much of a roof is a sharp photo, see roof.js
  /** The photos show each roof as it is; here only a little more contrast, and white ones a little darker, or the sun would wash out what is on them. Dark ones lose the blue of the sky, which the light adds again. */
  vec3 roofAbove(vec3 c, float own) { vec3 d = graded(c, .34, 1.16, .92) * vec3(1.04, 1.01, .94); float l = dot(d, vec3(.3, .59, .11)), dark = 1. - smoothstep(.04, .20, l); d = mix(d, vec3(1.03, 1.01, .93) * l, dark * smoothstep(.9, 1.1, d.b / max(d.r, .001))) + .026 * dark;  return mix(c, d / (1. + .62 * d), max(above(), shown)); }
  /** Woods and lawns are drab in the photos, which were taken in flat light; here they get the green of the trees that stand on them closer by, bright meadows a duller one, or they would glow. Asphalt and gravel, which are a little green or yellow in the photos too, turn grey instead, and do so from the roofs on. Dark lawns are bluish in the photos of spring. */
  vec3 groundAbove(vec3 c, float least) { float grey = max(above(), smoothstep(12., 90., cameraPosition.y) * uReal), blue = 1. - smoothstep(.10, .22, dot(c, vec3(.3, .59, .11))), most = max(max(c.r * mix(1., 1.06, blue), c.b * mix(1., .76, blue)), .004), leaf = max(smoothstep(1.08, 1.30, c.g / most), least * smoothstep(.96, 1.03, c.g / max(c.r, c.b * .9))); c.g = min(c.g, mix(most, c.g, max(leaf, 1. - grey))); float l = dot(c, vec3(.3, .59, .11)); c = mix(c, l * vec3(1.01, 1., .97), .7 * grey * (1. - leaf) * (1. - smoothstep(.16, .42, 1. - min(c.r, min(c.g, c.b)) / max(max(c.r, c.g), max(c.b, .004))))); return mix(c, mix(graded(c, .30, 1.22, .90) * vec3(.84, .87, .92), l * mix(vec3(1.02, 1.42, .46), vec3(.84, 1.02, .48), smoothstep(.10, .32, l)), leaf * .7) + .018 * (1. - smoothstep(.03, .14, l)), above()); }
  vec3 groundAbove(vec3 c) { return groundAbove(c, 0.); }
  /** How green a park is around a place, from the photo with everything smaller than 10 m washed out: so a lawn or a pitch of plastic grass is green all over, not in blots. */
  float lawnAbove(vec3 wide) { return above() * smoothstep(1.05, 1.18, wide.g / max(max(wide.r, wide.b * .9), .004)); }
  /** What is left of the sky's light in the shade, bluer and darker between the houses than in the open. */
  vec3 shadeAbove() { return mix(vec3(1.), vec3(1.02, 1.0, 1.0), above() * uDay); }`;
/** The same for walls. Needs ABOVE and vWall, the place in metres. */
export const WALLS_ABOVE = `
  /** vPaint is what a wall really sends back of the light (tools/walls/true.py), so there is little left to do: from above one sees more of the soot, which differs from house to house, and is thickest under ledges and near the street. The film (picture.js) adds colour to brick and makes it lighter, so a little is taken out here. */
  vec3 wallAbove(vec3 c, float own, bool glass) { if (glass) return c; float l = dot(c, vec3(.3, .59, .11)); float red = smoothstep(.25, .6, 1. - c.b / max(c.r, .004));
    // From 500 m on a real city is uneven: one house in nine is much darker than its neighbours (old brick, soot, a wall never cleaned), a few are freshly pale, and some keep far more colour than others. Which ones is by chance (made up); the average stays.
    float vary = own == .5 ? 0. : 1., k2 = fract(own * 7.31), k3 = fract(own * 23.7), odd = mix(1., k2 < .13 ? .52 : k2 < .26 ? .78 : k2 > .93 ? 1.14 : 1.03, vary), rich = mix(1., .80 + .62 * k3 * k3, vary);
    return mix(c, mix(vec3(l), c, min((.88 - .12 * red) * rich, 1.3)) * (1.2 - .088 / (l + .22)) * (.80 + .32 * own) * odd * (1. - .08 * red), above()); }`;

/** Where water is (water.js fills these in): white is land, seen straight from above, and the square it shows: corner, 1 / size, whether it is there. */
export const wet = { uPlan: { value: null }, uShoreBox: { value: new THREE.Vector4() } };
/** The bridges that bridges.js draws high above water, from end to end (tools/bridges/great.py). */
const GREAT = [[-4277, -2321, -3552, -3080], [-3592, -2148, -3245, -2968], [-2263, -1667, -1478, -1981], [-8999, -14131, -7127, -13335], [1757, 5879, 2180, 5153], [9906, 8520, 10411, 7482], [13214, 7364, 13207, 8244], [-893, 3276, 88, 2716], [2158, 16244, 2467, 16514], [1792, 13021, 2091, 12829], [1702, 12863, 1868, 12810], [1697, -367, 1870, -172], [-920, 13691, 486, 13328], [-16308, -10042, -16165, -9546]];
/** Shader code. land(): 1 on land and where nothing is known, 0 on water. dry(): the same for a road, but only where one of those bridges carries it, so that it doesn't lie on the river below as well. Needs `wet`. */
export const OVER = `uniform sampler2D uPlan; uniform vec4 uShoreBox; const vec4 GREAT[${GREAT.length}] = vec4[${GREAT.length}](${GREAT.map(v => `vec4(${v.map(n => n.toFixed(1))})`)});
  float land(vec3 p) { if (uShoreBox.w <= 0.) return 1.; vec2 q = (p.xz - uShoreBox.xy) * uShoreBox.z; return max(abs(q.x - .5), abs(q.y - .5)) > .5 ? 1. : textureLod(uPlan, vec2(q.x, 1. - q.y), 0.).r; }
  float dry(vec3 p) { float l = land(p); if (l < .95) for (int i = 0; i < ${GREAT.length}; i++) { vec2 a = GREAT[i].xy, d = GREAT[i].zw - a, b = vec2(p.x, -p.z) - a; if (length(b - d * clamp(dot(b, d) / dot(d, d), 0., 1.)) < 60.) return l; } return 1.; }`;

export const WET = .01;   // this much wider is a street over water, which has no coat: see tools/streets/wet.mjs
/** Cuts a line where it comes to water and leaves it: [points, 1 over water or 0], from the list of metres from ... to, from ... to. */
export function split(pts, wet) {
  const out = [[[pts[0]], wet[0] <= 0 ? 1 : 0]]; let s = 0, n = wet[0] <= 0 ? 1 : 0;
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1], b = pts[i], long = Math.hypot(b[0] - a[0], b[1] - a[1]); for (; n < wet.length && wet[n] < s + long; n++) { const t = Math.max(0, (wet[n] - s) / long), p = a.map((v, q) => v + (b[q] - v) * t); out.at(-1)[0].push(p); out.push([[p], n % 2 ? 0 : 1]); }
    out.at(-1)[0].push(b); s += long;
  }
  return out;
}
/** In the aerial photos streets are a smear of cars, trees and their shade. Further off than streets.js draws them, they get an even coat of asphalt in the same grey, with a paler rim for the sidewalks. `m` is the material of the plain look's streets. */
export function asphalt(m) {
  Object.assign(m.uniforms, wet);
  m.vertexShader = m.vertexShader.replace('void main() {', 'varying vec3 vOver;\n      void main() {').replace('vA = across;', 'vA = across; vOver = p;');
  Object.assign(m, { blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }); m.uniforms.uTar = { value: 0 };
  m.fragmentShader = m.fragmentShader.replace('void main() {', `uniform float uTar, uLate, uRun; uniform vec3 uTone; varying vec3 vOver; ${AIR} ${OVER}
      float lot(vec2 p) { return fract(sin(dot(floor(p), vec2(12.9898, 78.233))) * 43758.5453); }
      /** What one sees of a street after dark from high up: the pools of its lamps, whiter and closer together on avenues, and on those the head lights of what comes and the tail lights of what goes, further off than far-cars.js draws cars. On which side they drive is the rule of the road, how many they are is made up. */
      vec3 night(float rim) {
        float far = distance(vOver, cameraPosition), avenue = smoothstep(6., 8.6, min(vA.y, 9.)), x = vA.x / vA.y; vec2 on = vec2(dFdx(vA.z), dFdy(vA.z)), off = vec2(dFdx(far), dFdy(far)); float away = dot(on, off) / max(length(on) * length(off), 1e-6);
        float fine = 1. - smoothstep(12., 34., fwidth(vA.z)), pool = mix(.76, .55 + .45 * smoothstep(.2, .9, abs(sin(vA.z * .0785))), fine); vec3 c = mix(vec3(1., .56, .20) * .56, vec3(1., .66, .30) * 1.0, avenue) * pool * (1. - .30 * rim) * (1. + .22 * uLate);   // in the small hours the lamps are what is left of the city's light
        float back = smoothstep(-.25, .25, away * sign(x)); vec2 cell = vec2((vA.z - sign(x) * uRun * 9.) / 17. + back * 7.3, floor(abs(x) * 3.) + back * 5.); float s = fract(cell.x), car = step(.52 + .30 * uLate, lot(cell)) * smoothstep(.0, .12, s) * (1. - smoothstep(.30, .42, s));
        car = mix(.55, car * 1.9, 1. - smoothstep(3.5, 9., fwidth(vA.z))) * (1. - smoothstep(.62, .78, abs(x))) * smoothstep(1700., 2700., far) * avenue;
        return min(min(c + vec3(.08, .07, .12) * screensAt(vOver.xz), vec3(1., .86, .74) * .86) * (1. - .35 * min(car, 1.)) + mix(vec3(1., .94, .82), vec3(1., .10, .05), back) * car * .8, vec3(1.)); }\n      void main() {`)
    .replace('gl_FragColor =', `if (uTar > 0.) { if (abs(fract(vA.y * 2.) - .02) < .008) discard; float w = fwidth(vA.x), worn = .5 + .5 * sin(vA.z * .021) * sin(vA.z * .0083 + 2.), rim = smoothstep(vA.y * .74 - w * .5, vA.y * .74 + w * .5, abs(vA.x)); c = mix(uAir.rgb, film(mix(mix(vec3(.189, .192, .196) * mix(.90, 1.10, worn), vec3(.44, .435, .42), rim * .8) * wetOn(1.), vec3(.62, .64, .67), snowOn(vOver, 1.) * mix(.22, .8, rim)) * .98 * uTone), clearTo(vD)); c += night(rim) * (1. - uDay) * mix(clearTo(vD), 1., .45); solid = uTar * (1. - smoothstep(vA.y - max(w, 1.2), vA.y, abs(vA.x))) * dry(vOver); }\n        gl_FragColor =`);
}
/** Which streets show: all of them in the plain look, asphalt from some way up in the realistic one, when `on` (no layer lies over it). `D`: how far away the camera is. */
export function pave(m, real, on, D) { const tar = on ? .90 * THREE.MathUtils.smoothstep(D, 250, 500) * (1 - THREE.MathUtils.smoothstep(D, 5000, 7000)) : 0; m.uniforms.uTar.value = tar; m.visible = !real || tar > 0; }
