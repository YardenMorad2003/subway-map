// The sky of the realistic look: deeper overhead, hazy at the horizon, with a glow round the sun and slow clouds that take the light of the hour. The clouds are made up.
import * as THREE from 'three';
import { shared } from './railway.js';

const SIDE = 256;
/** Soft noise that repeats without a seam: r broad heaps, g fine crumbs, b long streaks. */
function noise() {
  const out = new Uint8Array(SIDE * SIDE * 4), rand = (x, y, k) => { let h = Math.imul(x * 374761393 + y * 668265263 + k * 2147483 | 0, 1274126177); h = Math.imul(h ^ h >>> 13, 1103515245); return ((h ^ h >>> 16) >>> 0) / 4294967295; };
  const layer = (nx, ny, k) => { const v = new Float32Array(nx * ny); for (let i = 0; i < v.length; i++) v[i] = rand(i % nx, i / nx | 0, k); return (x, y) => { const u = x / SIDE * nx, w = y / SIDE * ny, i = u | 0, j = w | 0; let a = u - i, b = w - j; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); const i2 = (i + 1) % nx, j2 = (j + 1) % ny; return (v[j * nx + i] * (1 - a) + v[j * nx + i2] * a) * (1 - b) + (v[j2 * nx + i] * (1 - a) + v[j2 * nx + i2] * a) * b; }; };
  const sum = (from, count, tall, seed) => { const l = []; for (let k = 0, n = from, w = 1; k < count; k++, n *= 2, w *= .52) l.push([layer(n, n * tall, seed + k), w]); const all = l.reduce((s, v) => s + v[1], 0); return (x, y) => l.reduce((s, [f, w]) => s + f(x, y) * w, 0) / all; };
  const heaps = sum(4, 6, 1, 1), crumbs = sum(16, 4, 1, 20), streaks = sum(3, 5, 5, 40), c = v => Math.max(0, Math.min(255, (v - .5) * 1.7 * 255 + 128));
  for (let y = 0, o = 0; y < SIDE; y++) for (let x = 0; x < SIDE; x++, o += 4) { out[o] = c(heaps(x, y)); out[o + 1] = c(crumbs(x, y)); out[o + 2] = c(streaks(x, y)); out[o + 3] = 255; }
  const t = new THREE.DataTexture(out, SIDE, SIDE); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t;
}

/** @param wind a uniform that counts seconds while the map moves */
export function sky(wind) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, depthTest: false, depthWrite: false, uniforms: { ...shared, uReal: { value: 0 }, uNoise: { value: noise() }, uWind: wind, uSunTint: { value: new THREE.Color() }, uSkyTint: { value: new THREE.Color() } },
    vertexShader: 'varying vec3 vDir; void main() { vDir = position; gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.); gl_Position.z = gl_Position.w * .999; }',
    fragmentShader: `uniform vec3 uHaze, uSunWay, uSkyTop, uSunTint, uSkyTint; uniform vec4 uAirSun; uniform float uDay, uReal, uWind; uniform sampler2D uNoise; varying vec3 vDir;
      float heap(vec2 p) { return texture2D(uNoise, p).r * .74 + texture2D(uNoise, p * 3.7 + .31).g * .26; }
      void main() {
        vec3 d = normalize(vDir); float h = max(d.y, 0.), s = max(dot(d, uSunWay), 0.), s2 = s * s, s8 = s2 * s2 * s2 * s2;
        vec3 c = mix(uHaze, uSkyTop, 1. - exp(-h * 3.1)); c += uAirSun.rgb * s8 * (1. - .6 * h); vec3 disc = uSunTint * (pow(s, 1400.) * 2.2 + pow(s, 90.) * .16) * uDay;
        if (d.y > .015 && uReal > 0.) {
          vec2 way = d.xz / (h + .16), p = way * .115 + uWind * vec2(.00011, .00005), sun = uSunWay.xz * .016;
          float n = heap(p), ahead = heap(p + sun), body = smoothstep(.50, .66, n), thick = smoothstep(.52, .92, n), lit = clamp(.62 + (n - ahead) * 4.2 - thick * .38, 0., 1.);
          vec3 cloud = mix(uSkyTint * .52 + uHaze * .16, uSunTint * .72 + uSkyTint * .26, lit) + uSunTint * s8 * (1. - thick) * .30;
          float veil = smoothstep(.50, .95, texture2D(uNoise, way * vec2(.05, .032) + uWind * vec2(.00005, .00002) + .4).b) * .42;
          float clear = smoothstep(.015, .20, d.y); c = mix(c, uSkyTint * .55 + uSunTint * .38, veil * clear); disc *= 1. - .92 * body * clear; c = mix(c, mix(uHaze, cloud, .35 + .65 * clear), body * smoothstep(.015, .10, d.y) * .94);
        }
        c += disc; gl_FragColor = vec4(mix(uHaze, min(c, vec3(1.)), uReal), 1.);
        #include <colorspace_fragment>
      }` })); m.frustumCulled = false; m.renderOrder = -40; m.visible = false; return m;
}
