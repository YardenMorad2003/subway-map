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
    // Highways as rivers of light: white lights of who comes towards the viewer, red ones of who goes. Made up: every car, how many they are and how fast; real: where the carriageways run, their lanes and their direction.
    this.rivers = new THREE.Group(); this.made = new Map(); this.up = new Map(); this.object.add(this.rivers);
    this.flow = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, uniforms: { uDay: shared.uDay, uLate: shared.uLate, uRun: shared.uRun, uReal },
      vertexShader: `attribute vec4 ride; attribute vec2 ahead; varying vec4 vRide; varying float vFront, vFar;
        void main() { vRide = ride; vec3 to = cameraPosition - position; vFar = length(to); vFront = dot(normalize(to.xz), ahead); gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }`,
      fragmentShader: `uniform float uDay, uLate, uRun, uReal; varying vec4 vRide; varying float vFront, vFar;
        float lot(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
        void main() { float across = (vRide.y * .5 + .5) * vRide.z, lane = floor(across), wideA = fwidth(across), gap = 34., pace = 19. + 7. * lot(vec2(lane, 3.));
          float u = (vRide.x - uRun * pace) / gap + lane * .37, f = fract(u), there = step(.28 + .46 * uLate, lot(vec2(floor(u), lane + 11.))), w = fwidth(vRide.x) / gap, long_ = max(.12, w * 1.3);
          float car = (1. - smoothstep(long_ * .5, long_, abs(f - .5))) * max(min(1., .15 / long_), .30) * there, side = mix(1. - smoothstep(.22, .46, abs(fract(across) - .5)), .55, smoothstep(.6, 1.6, wideA));
          float front = smoothstep(-.12, .12, vFront), show = (1. - uDay) * uReal * smoothstep(250., 700., vFar) * (1. - smoothstep(9000., 13000., vFar)); vec3 c = mix(vec3(1., .10, .05) * 1.3, vec3(1., .93, .78) * 1.9, front) * car * side * show;
          if (c.r < .004) discard; gl_FragColor = vec4(c, 1.);\n#include <colorspace_fragment>\n }` });
    this.flowUp = this.flow.clone(); this.flowUp.uniforms = this.flow.uniforms; this.flowUp.defines = { SPAN: 1 };   // hills lift a bridge as one piece, and so what runs on it (hills.js)
  }
  /** Roads as streams of car lights: a ribbon along each carriageway of two lanes or more, on which the shader lets dots of light run. `traffic`: lanes, wide, way (0 both ways) and path [x, y, height, ...] from (ox, oy); `raised`: on a bridge or a raised road. */
  stream(traffic, ox, oy, raised) {
    const P = [], R = [], A = [], I = []; let n = 0;
    for (const t of traffic) { if (t.lanes < 2 || !t.path) continue; const p = t.path, q = []; let last = -1;
      for (let k = 0; k < p.length; k += 3) if (last < 0 || k + 3 >= p.length || Math.hypot(p[k] - p[last], p[k + 1] - p[last + 1]) > 28) { q.push([p[k], p[k + 1], p[k + 2]]); last = k; }
      if (q.length < 2) continue;
      // one ribbon for a carriageway, two halves that run against each other where traffic goes both ways: who drives keeps to the right
      for (const [mid, half, dir, lanes] of t.way === 0 ? [[.25, .22, 1, Math.max(1, t.lanes / 2)], [-.25, .22, -1, Math.max(1, t.lanes / 2)]] : [[0, .46, t.way < 0 ? -1 : 1, t.lanes]]) { let s = (ox * .37 + oy * .11 + n * 7.7) % 400;
        q.forEach((c, i) => { const a = q[Math.max(i - 1, 0)], b = q[Math.min(i + 1, q.length - 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, tx = (b[0] - a[0]) / l, ty = (b[1] - a[1]) / l; if (i) s += Math.hypot(c[0] - q[i - 1][0], c[1] - q[i - 1][1]);
          for (const e of [-1, 1]) { const w = t.wide * (mid + half * e); P.push(ox + c[0] + ty * w, c[2] + .45, -(oy + c[1] - tx * w)); R.push(s * dir, e, lanes, t.wide); A.push(tx * dir, -ty * dir); }
          if (i) I.push(n - 2, n - 1, n, n - 1, n + 1, n); n += 2; }); } }
    if (!I.length) return null; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('ride', new THREE.Float32BufferAttribute(R, 4)); g.setAttribute('ahead', new THREE.Float32BufferAttribute(A, 2)); g.setIndex(I);
    const m = new THREE.Mesh(g, raised ? this.flowUp : this.flow); m.renderOrder = 4; return m;
  }
  /** Once a picture. `level`: bridges.level, the highways on the ground in squares of 2 km; `raised`: bridges.items, bridges and raised roads, which know their lanes while they are drawn. */
  update(camera, level, raised) {
    if (this.rivers) { const on = shared.uDay.value < .97 && this.real.value > .5 && camera.position.y > 60;   // from the first dusk on, the shader fades them in with the dark: no jump
      this.rivers.visible = on;
      if (on && level) { const p = camera.position; let free = true; for (const sq of level) { if (!sq.traffic?.length) continue; const d = Math.hypot(Math.max(sq.x - p.x, 0, p.x - sq.x - 2000), Math.max(sq.y + p.z, 0, -p.z - sq.y - 2000)); let g = this.made.get(sq);
        if (g === undefined && d < 11000 && free) { g = this.stream(sq.traffic, sq.x, sq.y); this.made.set(sq, g); if (g) this.rivers.add(g); free = false; }   // one square a picture
        if (g && d > 14000) { this.rivers.remove(g); g.geometry.dispose(); this.made.delete(sq); } }
        if (raised) for (const v of raised) { const had = this.up.get(v); if (had && had.of !== v.traffic) { if (had.mesh) { this.rivers.remove(had.mesh); had.mesh.geometry.dispose(); } this.up.delete(v); }
          if (v.traffic && !this.up.has(v) && free) { const mesh = this.stream(v.traffic, v.x, v.y, true); this.up.set(v, { of: v.traffic, mesh }); if (mesh) this.rivers.add(mesh); free = false; } } } }
    const dark = 1 - shared.uDay.value, p = camera.position, dx = MIDTOWN[0] - p.x, dz = MIDTOWN[1] - p.z, l = Math.hypot(dx, dz) || 1;
    GLOW.value.set(dx / l, dz / l, dark * this.real.value * (1 - .45 * THREE.MathUtils.smoothstep(l, 12000, 40000)), 1 - .8 * THREE.MathUtils.smoothstep(l, 1500, 9000));
    if (this.halos) this.halos.visible = dark > .2 && this.real.value > .5;
  }
}
