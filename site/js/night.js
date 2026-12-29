// The city by night, second part: what the small hours add to the lights that are there already (windows in icons.js and facade.js, lamps in things.js, cars in far-cars.js, bridges in bridges.js).
//  - shared.uLate (set in main.js) is 0 in the evening and 1 from about midnight to five: the wall shaders light fewer windows then, homes asleep, offices dark but for single floors.
//  - GLOW: the glow of the city on its own sky, a warm grey band over the horizon that is strongest towards Midtown and lights clouds from below (read in sky.js).
//  - Halos: the haze round floodlit crowns (Empire State, Chrysler, One World Trade, Metropolitan Life, New York Life, Con Edison and the crowns of tools/icons/crowns.py), a soft additive disc each, one draw call.
// Made up, by eye: every strength and colour here, the size of the halos, how many windows stay lit late. Real: which crowns are lit (common knowledge) and where they stand.
// What may go first on a slow device: all of it is a few dozen triangles and no texture; pace.js need not know it. Phones get the sky and the fewer windows, not the halos.
import * as THREE from 'three';
import { shared } from './railway.js';

export const GLOW = { value: new THREE.Vector4(1, 0, 0, 1) };   // x, y: the way from the camera to Midtown on the ground (world x and z); z: strength; w: how much of the horizon glows whichever way one looks (1 in the middle of the city)
const MIDTOWN = [-2800, -2700];   // world x and z of Bryant Park, about the middle of the brightest part
const TONES = [[1, .96, .88], [.86, .93, 1], [1, .84, .60], [1, .76, .42]];   // white floodlight, cool white, warm white, gold
// x, y on the map, height of the middle of the glow, its radius (all m), tone, strength
const CROWNS = [[-3021,2053,372,62,0,.22],[-5336,-1887,470,70,1,.22],[-2141,2401,292,40,0,.26],[-3156,1252,196,30,2,.24],[-3006,1416,176,28,3,.26],[-3202,452,140,24,0,.22],[-5052,-2551,249,34,2,.08],[-5030,-2718,222,14,0,.08],[-3122,3580,221,23,2,.08],[-2521,3793,241,16,2,.08],[-1972,2944,180,14,0,.08],[-1490,3508,249,16,2,.08],[-2776,4267,222,14,2,.08],[-4279,2649,369,25,0,.08],[-1897,3008,188,14,2,.08],[-2636,2658,218,16,0,.08],[-2637,2393,179,14,0,.08],[-1797,3586,202,14,0,.08],[-2997,3330,205,14,2,.08],[-3102,3024,128,16,0,.08],[-7095,-1884,214,14,2,.08],[-2326,3876,419,26,0,.08],[-2742,-4408,318,14,0,.08],[-2506,3238,240,34,0,.08],[-1903,3811,157,21,0,.08],[-1830,3896,154,14,0,.08],[-4998,-1976,198,14,0,.08],[-4928,-1948,227,31,0,.08],[-4531,-1892,155,19,0,.08],[-2205,2710,156,23,2,.08],[-2407,2552,378,34,0,.08],[-1687,3149,266,27,0,.08],[-2341,-4940,150,14,2,.08],[-2258,2830,221,17,2,.08],[-2932,2839,315,34,0,.08],[-7990,-4524,91,9,3,.5],[-7990,-4524,62,26,1,.2],[-7990,-4524,24,34,2,.14]];   // the last three: Liberty's torch, her figure in cool floodlight, the pedestal in warm light

export class Night {
  /** uReal: the uniform that is 1 in the realistic look. small: a phone, which gets no halos. */
  constructor(uReal, small) {
    this.object = new THREE.Group(); this.real = uReal; if (small) return;
    const n = CROWNS.length, spot = new Float32Array(n * 4), tone = new Float32Array(n * 4); CROWNS.forEach(([x, y, z, r, t, s], i) => { spot.set([x, z, -y, r], i * 4); tone.set([...TONES[t], s], i * 4); });
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('spot', new THREE.InstancedBufferAttribute(spot, 4)); g.setAttribute('tone', new THREE.InstancedBufferAttribute(tone, 4)); g.instanceCount = n;
    const m = this.halos = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: { uDay: shared.uDay, uReal },
      vertexShader: `attribute vec4 spot, tone; uniform float uDay, uReal; varying vec2 vAt; varying vec3 vLight;
        void main() { vAt = position.xy; vec3 to = cameraPosition - spot.xyz; float far = length(to), wide = spot.w * 1.8; to /= far; vec3 side = normalize(cross(vec3(0., 1., 0.), to)), up = cross(to, side);
          vLight = tone.rgb * tone.a * .15 * (1. - uDay) * uReal * smoothstep(90., 420., far) * (1. - .65 * smoothstep(1700., 4200., far)) * (1. - smoothstep(9000., 16000., far));   // from close by one sees the lamps themselves, not their haze
          gl_Position = projectionMatrix * viewMatrix * vec4(spot.xyz + to * spot.w * .6 + (side * position.x + up * position.y * 1.25) * wide, 1.); }`,
      fragmentShader: `varying vec2 vAt; varying vec3 vLight; void main() { float d = dot(vAt, vAt), g = exp(-d * 4.5) - .0111; if (g <= 0.) discard; gl_FragColor = vec4(vLight * g, 1.);\n#include <colorspace_fragment>\n }` }));
    m.frustumCulled = false; m.renderOrder = 5; this.object.add(m);
  }
  /** Once a picture. */
  update(camera) {
    const dark = 1 - shared.uDay.value, p = camera.position, dx = MIDTOWN[0] - p.x, dz = MIDTOWN[1] - p.z, l = Math.hypot(dx, dz) || 1;
    GLOW.value.set(dx / l, dz / l, dark * this.real.value * (1 - .45 * THREE.MathUtils.smoothstep(l, 12000, 40000)), 1 - .8 * THREE.MathUtils.smoothstep(l, 1500, 9000));
    if (this.halos) this.halos.visible = dark > .2 && this.real.value > .5;
  }
}
