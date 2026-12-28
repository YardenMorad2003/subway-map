// How the city looks from high up: what a photo from a plane shows, and drawn walls seen from the street don't.
//
// From above, one sees roofs in the full sun beside walls in the shade, brick that is deep red rather than bright, and stone that is grey rather than cream. The colours here are chosen by eye.
// All of it comes in slowly between 120 and 450 metres of height, and depends on the height alone, so that nothing changes across a picture.
import * as THREE from 'three';
import { AIR } from './light.js';
import { small } from './small.js';

/** Shader code. above() is 0 near the street and 1 high up, in the realistic look only. Needs uReal and uDay. */
export const ABOVE = `
  float above() { return smoothstep(120., 450., cameraPosition.y) * uReal; }
  /** More or less contrast around a middle brightness, and more or less colour. */
  vec3 graded(vec3 c, float middle, float steep, float colour) { float l = max(dot(c, vec3(.3, .59, .11)), .002); return max(mix(vec3(l), c, colour), 0.) * pow(l / middle, steep - 1.); }
  float shown = 0.;   // how much of a roof is a sharp photo, see roof.js
  ${small ? `/** The photos blur the edges between roofs, so each gets a little of one even tone of its own (made up; most of what one sees is still the photo). */
  vec3 roofAbove(vec3 c, float own) { float tone = fract(own * 37.7); c = mix(c, (tone < .45 ? vec3(.44, .43, .42) : tone < .8 ? vec3(.30, .30, .30) : vec3(.15, .15, .16)) * (.9 + .2 * fract(own * 91.3)), .30 * above()); return mix(c, min(graded(c, .30, 1.18, .86) * vec3(1.02, .97, .90), vec3(.62)), above()); }` : `/** The photos show each roof as it is; here only a little more contrast, and white ones a little darker, or the sun would wash out what is on them. Dark ones lose the blue of the sky, which the light adds again. */
  vec3 roofAbove(vec3 c, float own) { vec3 d = graded(c, .34, 1.16, .92) * vec3(1.05, 1., .94); float l = dot(d, vec3(.3, .59, .11)), dark = 1. - smoothstep(.04, .20, l); d = mix(d, vec3(1.06, 1., .92) * l, dark * smoothstep(.9, 1.1, d.b / max(d.r, .001))) + .014 * dark; return mix(c, d / (1. + .62 * d), max(above(), shown)); }`}
  /** Woods and lawns are drab in the photos, which were taken in flat light; here they get the green of the trees that stand on them closer by. */
  vec3 groundAbove(vec3 c) { float l = dot(c, vec3(.3, .59, .11)), leaf = smoothstep(1.03, 1.30, c.g / max(max(c.r, c.b), .004)); return mix(c, mix(graded(c, .30, 1.22, .90) * vec3(.84, .87, .92), l * vec3(1.02, 1.42, .46), leaf * .7), above()); }
  /** What is left of the sky's light in the shade, bluer and darker between the houses than in the open. */
  vec3 shadeAbove() { return mix(vec3(1.), vec3(1.02, 1.10, 1.36), above() * uDay); }`;
/** The same for walls. Needs ABOVE and vWall, the place in metres. */
export const WALLS_ABOVE = `
  /** vPaint is what a wall really sends back of the light (tools/walls/true.py), so there is little left to do: from above one sees more of the soot, which differs from house to house, and is thickest under ledges and near the street. */
  vec3 wallAbove(vec3 c, float own, bool glass) { return glass ? c : mix(c, graded(c, .22, 1.10, 1.04) * (.80 + .32 * own), above()); }`;

/** In the aerial photos streets are a smear of cars, trees and their shade. Further off than streets.js draws them, they get an even coat of asphalt in the same grey, with a paler rim for the sidewalks. `m` is the material of the plain look's streets. */
export function asphalt(m) {
  Object.assign(m, { blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }); m.uniforms.uTar = { value: 0 };
  m.fragmentShader = m.fragmentShader.replace('void main() {', `uniform float uTar; uniform vec3 uTone; ${AIR}\n      void main() {`)
    .replace('gl_FragColor =', `if (uTar > 0.) { float w = fwidth(vA.x), worn = .5 + .5 * sin(vA.z * .021) * sin(vA.z * .0083 + 2.), rim = smoothstep(vA.y * .74 - w * .5, vA.y * .74 + w * .5, abs(vA.x)); c = mix(uAir.rgb, film(mix(vec3(.189, .192, .196) * mix(.90, 1.10, worn), vec3(.44, .435, .42), rim * .8) * 1.22 * uTone), clearTo(vD)); float lamps = .55 + .45 * smoothstep(.2, .9, abs(sin(vA.z * .0785))); c += vec3(1., .56, .24) * (.15 + .08 * vA.y / 9.) * lamps * (1. - uDay) * clearTo(vD); solid = uTar * (1. - smoothstep(vA.y - max(w, 1.2), vA.y, abs(vA.x))); }\n        gl_FragColor =`);
}
/** Which streets show: all of them in the plain look, asphalt from some way up in the realistic one, when `on` (no layer lies over it). `D`: how far away the camera is. */
export function pave(m, real, on, D) { const tar = on ? .90 * THREE.MathUtils.smoothstep(D, 250, 500) * (1 - THREE.MathUtils.smoothstep(D, 5000, 7000)) : 0; m.uniforms.uTar.value = tar; m.visible = !real || tar > 0; }
