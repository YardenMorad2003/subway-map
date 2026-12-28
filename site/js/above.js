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
  /** The photos blur the edges between roofs, so each gets a little of one even tone of its own (made up; most of what one sees is still the photo). */
  vec3 roofAbove(vec3 c, float own) { float tone = fract(own * 37.7); c = mix(c, (tone < .45 ? vec3(.44, .43, .42) : tone < .8 ? vec3(.30, .30, .30) : vec3(.15, .15, .16)) * (.9 + .2 * fract(own * 91.3)), .30 * above()); return mix(c, min(graded(c, .30, 1.18, .86) * vec3(1.31, 1.24, 1.13), vec3(.88)), above()); }
  /** Woods and lawns are drab in the photos, which were taken in flat light; here they get the green of the trees that stand on them closer by. */
  vec3 groundAbove(vec3 c) { float l = dot(c, vec3(.3, .59, .11)), leaf = smoothstep(1.03, 1.30, c.g / max(max(c.r, c.b), .004)); return mix(c, mix(graded(c, .30, 1.22, .90) * vec3(.84, .87, .92), l * vec3(1.02, 1.42, .46), leaf * .7), above()); }
  /** What is left of the sky's light in the shade, bluer and darker between the houses than in the open. */
  vec3 shadeAbove() { return mix(vec3(1.), vec3(1.02, 1.10, 1.36), above() * uDay); }`;
/** The same for walls. Needs ABOVE and vWall, the place in metres. */
export const WALLS_ABOVE = `
  /** Glass keeps its colour, brick and stone lose some. */
  vec3 wallAbove(vec3 c, float own, bool glass) { return mix(c, graded(c, .42, glass ? 1.04 : 1.08, glass ? 1.05 : .84) * vec3(1.03, 1., .96) * (.90 + .20 * own) * mix(.80, 1., smoothstep(0., 45., vWall.y)), above()); }`;

/** The bridges that bridges.js draws high above wide water, from end to end (tools/bridges/great.py). Their roads must not lie on the water below them too. */
const GREAT = [[-4277, -2321, -3552, -3080], [-3592, -2148, -3245, -2968], [-2263, -1667, -1478, -1981], [-8999, -14131, -7127, -13335], [1757, 5879, 2180, 5153], [9906, 8520, 10411, 7482], [13214, 7364, 13207, 8244], [-893, 3276, 88, 2716], [2158, 16244, 2467, 16514], [1792, 13021, 2091, 12829], [1702, 12863, 1868, 12810], [1697, -367, 1870, -172], [-920, 13691, 486, 13328], [-16308, -10042, -16165, -9546]];

/** In the aerial photos streets are a smear of cars, trees and their shade. From higher up than streets.js draws them, they get an even coat of asphalt, thin enough for the photo to show through. `m` is the material of the plain look's streets. */
export function asphalt(m) {
  m.uniforms.uPlan = { value: null }; m.uniforms.uShoreBox = { value: new THREE.Vector4() }; m.uniforms.uGreat = { value: GREAT.map(v => new THREE.Vector4(...v)) };
  m.vertexShader = m.vertexShader.replace('void main() {', 'varying vec3 vOver;\n      void main() {').replace('vA = across;', 'vA = across; vOver = p;');
  Object.assign(m, { blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }); m.uniforms.uTar = { value: 0 };
  m.fragmentShader = m.fragmentShader.replace('void main() {', `uniform float uTar; uniform vec3 uTone; uniform sampler2D uPlan; uniform vec4 uShoreBox, uGreat[${GREAT.length}]; varying vec3 vOver; ${AIR}
      /** 0 where this road is a bridge's and there is water here, else 1. */
      float dry() {
        if (uShoreBox.w <= 0.) return 1.; vec2 q = (vOver.xz - uShoreBox.xy) * uShoreBox.z; if (max(abs(q.x - .5), abs(q.y - .5)) > .5) return 1.; float land = textureLod(uPlan, vec2(q.x, 1. - q.y), 0.).r; if (land > .95) return 1.;
        for (int i = 0; i < ${GREAT.length}; i++) { vec2 a = uGreat[i].xy, d = uGreat[i].zw - a, p = vec2(vOver.x, -vOver.z) - a; if (length(p - d * clamp(dot(p, d) / dot(d, d), 0., 1.)) < 60.) return land; } return 1.;
      }
      void main() {`)
    .replace('gl_FragColor =', `if (uTar > 0.) { float w = fwidth(vA.x), worn = .5 + .5 * sin(vA.z * .021) * sin(vA.z * .0083 + 2.); c = mix(uAir.rgb, vec3(.150, .158, .172) * mix(.88, 1.12, worn) * uTone, clearTo(vD)); float lamps = .55 + .45 * smoothstep(.2, .9, abs(sin(vA.z * .0785))); c += vec3(1., .56, .24) * (.15 + .08 * vA.y / 9.) * lamps * (1. - uDay) * clearTo(vD); solid = uTar * (1. - smoothstep(vA.y - max(w, 1.2), vA.y, abs(vA.x))) * dry(); }\n        gl_FragColor =`);
}
/** Which streets show: all of them in the plain look, asphalt from some way up in the realistic one, when `on` (no layer lies over it). `D`: how far away the camera is. */
export function pave(m, real, on, D, water) { const tar = on ? .74 * THREE.MathUtils.smoothstep(D, 420, 900) * (1 - THREE.MathUtils.smoothstep(D, 5000, 7000)) : 0; m.uniforms.uTar.value = tar; if (tar > 0 && water?.plan) { m.uniforms.uPlan.value = water.plan.texture; m.uniforms.uShoreBox.value.copy(water.uniforms.uShoreBox.value); } m.visible = !real || tar > 0; }
