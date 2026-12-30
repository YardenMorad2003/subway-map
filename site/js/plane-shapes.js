// The shape of an airliner, one metre long with its nose towards +x, for planes.js. Every corner says which part it belongs to; the paint is worked out in the shader. No airline's design: a coloured tail and engines on a white body.
import * as THREE from 'three';
import { goes } from './picture.js';

const BODY = 0, WING = 1, ENGINE = 2, DARK = 3, GEAR = 4, FIN = 5;

export function planeShape(fine) {
  const P = [], N = [], K = [], I = [], add = (p, n, k) => { P.push(...p); N.push(...n); K.push(k); return K.length - 1; };
  const quad = (a, b, c, d, k) => { const u = [0, 1, 2].map(i => c[i] - a[i]), v = [0, 1, 2].map(i => d[i] - b[i]), n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n) || 1, q = [a, b, c, d].map(p => add(p, n.map(x => x / l), k)); I.push(q[0], q[1], q[2], q[0], q[2], q[3]); };
  const skin = (rings, round, y, z, k) => {   // [x, radius, how much higher], smooth
    const row = rings.map(([x, r, up], j) => { const a = rings[Math.max(0, j - 1)], b = rings[Math.min(rings.length - 1, j + 1)], lean = -(b[1] - a[1]) / ((b[0] - a[0]) || 1); return Array.from({ length: round + 1 }, (_, i) => { const t = i / round * 2 * Math.PI, c = Math.cos(t), s = Math.sin(t), l = Math.hypot(1, lean); return add([x, y + up + c * r, z + s * r], [lean / l, c / l, s / l], k); }); });
    for (let j = 1; j < row.length; j++) for (let i = 0; i < round; i++) I.push(row[j - 1][i], row[j][i + 1], row[j - 1][i + 1], row[j - 1][i], row[j][i], row[j][i + 1]);
  };
  const body = [[.5, .003, -.013], [.488, .018, -.010], [.468, .031, -.006], [.44, .042, -.002], [.40, .0485, 0], [.35, .050, 0], [-.18, .050, 0], [-.28, .046, .004], [-.38, .031, .016], [-.46, .014, .028], [-.5, .004, .032]]; skin(fine ? body : [0, 2, 4, 6, 8, 10].map(i => body[i]), fine ? 16 : 7, 0, 0, BODY);
  // A wing as two skins that meet at the edges: [x of the front edge, x of the rear edge, height, z, thickness]
  const wing = (s, k) => { for (let i = 1; i < s.length; i++) for (const side of [1, -1]) { const [a, b] = [s[i - 1], s[i]], p = ([f, r, y, z, t], u) => [f + (r - f) * u, y + (u > 0 && u < 1 ? t : 0), z * side], q = ([f, r, y, z, t], u) => [f + (r - f) * u, y - (u > 0 && u < 1 ? t * .7 : 0), z * side]; for (const [u, v] of fine ? [[0, .3], [.3, 1]] : [[0, 1]]) { const c = [p(a, u), p(b, u), p(b, v), p(a, v)], d = [q(a, v), q(b, v), q(b, u), q(a, u)]; if (side < 0) { c.reverse(); d.reverse(); } quad(...c, k); quad(...d, k); } } };
  wing([[.150, -.105, -.030, .030, .010], [.055, -.100, -.018, .165, .007], [-.118, -.172, .010, .452, .003], ...(fine ? [[-.146, -.182, .014, .468, .002], [-.172, -.196, .048, .480, .001]] : [])], WING); wing([[-.385, -.462, .022, .010, .004], [-.468, -.505, .032, .168, .002]], WING);
  const fin = [[-.335, .040], [-.372, .062], [-.455, .188], [-.508, .188], [-.472, .030]], side = z => fin.map(([x, y]) => [x, y, y > .1 ? z * .35 : z]); for (const z of [.0045, -.0045]) { const f = side(z), n = [0, 0, Math.sign(z)], q = f.map(p => add(p, n, FIN)); for (const t of [[0, 1, 4], [1, 2, 4], [2, 3, 4]]) I.push(...(z > 0 ? [t[0], t[2], t[1]] : t).map(i => q[i])); } { const a = side(.0045), b = side(-.0045); for (let i = 0; i < 4; i++) quad(a[i], a[i + 1], b[i + 1], b[i], FIN); }
  for (const s of [1, -1]) {
    const z = .158 * s; skin(fine ? [[.142, .0215, 0], [.132, .0245, 0], [.10, .0250, 0], [.052, .0195, 0], [.030, .0125, 0]] : [[.142, .023, 0], [.035, .015, 0]], fine ? 12 : 6, -.046, z, ENGINE); skin([[.1385, .0005, 0], [.1386, .0205, 0]], fine ? 12 : 6, -.046, z, DARK); if (fine) { skin([[.034, .012, 0], [.012, .001, 0]], 8, -.046, z, DARK); quad([.09, -.022, z], [.03, -.020, z], [.02, -.030, z], [.10, -.028, z], WING); }
  }
  if (fine) for (const [x, z, w] of [[.43, 0, .006], [-.045, .045, .014], [-.045, -.045, .014]]) { const h = -.09; for (const e of [-1, 1]) { quad([x - .011, h, z + w * e], [x + .011, h, z + w * e], [x + .011, h + .020, z + w * e], [x - .011, h + .020, z + w * e], GEAR); } quad([x - .011, h, z - w], [x - .011, h, z + w], [x - .011, h + .02, z + w], [x - .011, h + .02, z - w], GEAR); quad([x + .011, h, z + w], [x + .011, h, z - w], [x + .011, h + .02, z - w], [x + .011, h + .02, z + w], GEAR); quad([x - .003, h + .012, z], [x + .003, h + .012, z], [x + .003, -.035, z], [x - .003, -.035, z], GEAR); quad([x, h + .012, z - .003], [x, h + .012, z + .003], [x, -.035, z + .003], [x, -.035, z - .003], GEAR); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('part', new THREE.Float32BufferAttribute(K, 1)); g.setIndex(I); return g;
}

/** The paint. Every plane's own colour is its instanceColor. */
export function planePaint(uniforms) {
  const m = goes(new THREE.MeshLambertMaterial({ side: THREE.DoubleSide })); m.customProgramCacheKey = () => 'plane';
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float part; varying float vPart, vLong; varying vec3 vShape, vWhere;').replace('#include <begin_vertex>', `vec3 transformed = position; vPart = part; vShape = position; vLong = 40.;
      #ifdef USE_INSTANCING
        vLong = length(instanceMatrix[0].xyz); if (part > 3.5 && part < 4.5) { float high = instanceMatrix[3].y - vLong * .035 - 2.2; if (high > 60.) transformed = vec3(0.); else if (position.y < -.035) transformed.y += .09 - (2.15 + high * 0.) / vLong - .035; }
      #endif`).replace('#include <project_vertex>', '#include <project_vertex>\n vWhere = (modelMatrix * instanceMatrix * vec4(transformed, 1.)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform float uDay; varying float vPart, vLong; varying vec3 vShape, vWhere; vec3 reflected(vec3 r, float rough); float bit(float x, float a, float b, float w) { return clamp((x - a) / w + .5, 0., 1.) * clamp((b - x) / w + .5, 0., 1.); }`)
      .replace('#include <color_fragment>', `
        int part = int(vPart + .5); vec3 own = vec3(.5), base, glow = vec3(0.); float gloss = .5, night = 1. - uDay;
        #ifdef USE_COLOR
          own = vColor.rgb;
        #endif
        #ifdef USE_INSTANCING_COLOR
          own = vColor.rgb;
        #endif
        vec3 p = vShape * vLong; float px = max(length(fwidth(p)) * .7, .005), one = fract(dot(own, vec3(37., 91., 53.)));
        if (part == ${BODY}) {
          float sweep = bit(vShape.x + vShape.y * -1.5, -2., -.345, px / vLong), under = 1. - smoothstep(-.024 - px / vLong, -.024 + px / vLong, vShape.y); base = mix(vec3(.80, .81, .82), vec3(.47, .49, .51), under); if (one > .45) base = mix(base, own, sweep); else if (one < .15) base = mix(base, vec3(.50, .52, .54), .6);
          float row = vLong > 50. ? .55 : .42, in_ = step(-.33, vShape.x) * step(vShape.x, .385), win = bit(mod(p.x, .53), .14, .39, px) * bit(p.y, row, row + .38, px) * in_, flat_ = .45 * bit(p.y, row, row + .38, px) * in_; win = mix(win, flat_, smoothstep(.16, .4, px));
          float cabin = bit(p.x, vLong * .4685, vLong * .482, px) * step(-.004, vShape.y) * step(vShape.y, .0135); base = mix(base, vec3(.022, .026, .032), max(win, cabin)); glow = vec3(1., .86, .62) * win * night * 1.1;
          for (int i = 0; i < 2; i++) { float x = p.x - vLong * (i == 0 ? .405 : -.345), r = max(abs(x) - .45, abs(p.y - .25) - .95); base *= 1. - .35 * clamp((.05 - abs(r)) / px + .5, 0., 1.) * (1. - smoothstep(.1, .3, px)); }
          base *= 1. - .12 * bit(mod(p.x, 5.6), 0., .05, px) * (1. - smoothstep(.06, .3, px)); }
        else if (part == ${WING}) { base = vec3(.50, .52, .53); float z = abs(vShape.z), back = mix(.150, -.118, z / .452); base *= .92 + .10 * step(.5, fract(z * 7.)); if (vShape.x > back - .014 && z > .05) base = vec3(.66, .67, .68); gloss = .35; if (night > .5 && z > .44) glow = vShape.z > 0. ? vec3(.05, 1.4, .4) : vec3(1.6, .06, .04); }
        else if (part == ${ENGINE}) { base = one > .3 ? mix(own, vec3(.7), .12) : vec3(.72, .73, .74); if (vShape.x > .131) base = vec3(.62, .63, .65); if (vShape.x < .055) base = vec3(.30, .29, .28); }
        else if (part == ${DARK}) { base = vec3(.03); gloss = 0.; } else if (part == ${GEAR}) { base = vShape.y < -.069 ? vec3(.025) : vec3(.42); gloss = 0.; } else base = mix(own, vec3(.8), bit(vShape.y, -1., .052, .004) * .0);
        diffuseColor.rgb = base * mix(vec3(.30, .33, .40), vec3(1.), uDay); glow += base * vec3(1., .92, .78) * night * .16;`)
      .replace('#include <opaque_fragment>', `if (gloss > 0.) { vec3 v = normalize(vWhere - cameraPosition), n = normalize((vec4(normal, 0.) * viewMatrix).xyz), r = reflect(v, n); float edge = .05 + .95 * pow(1. - max(dot(-v, n), 0.), 5.); outgoingLight = mix(outgoingLight, reflected(r, .35), gloss * edge * (1. - .6 * night)); } outgoingLight += glow;\n#include <opaque_fragment>`);
  }; return m;
}
