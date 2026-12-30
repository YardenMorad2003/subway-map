// Bridges and raised highways: loads site/data/bridges.json, has bridge-shapes.js build them in the worker, and draws them.
//
// The towers, cables, decks and trusses of the great bridges are always there, plain ones from far away and detailed ones close by; other raised decks come in squares of 1000 m around the camera.
// Phones first get site/data/bridges-far.json, one light shape for each great bridge, and all of the rest only near the ground.
// Thin bars never get thinner than about a pixel: they fade instead, so nothing flickers. Traffic on the decks is invented, and moves in the shader alone.
import * as THREE from 'three';
import { shared } from './railway.js';
import { MADE, TILE } from './bridge-shapes.js';
import { Flow } from './bridge-traffic.js';
import { once } from './bytes.js';
import { drawnOnce } from './unpack.js';
import { SUNK } from './street-shapes.js';
import { WORN } from './worn.js';
import { outside } from './suburb-trees.js';
import { PHOTO } from './earth.js';
import { sunk, ramp } from './cuts.js'; import { risen } from './junctions.js';
import { pieces } from './helper.js';

const { STEEL, CONCRETE, STONE, ROAD, WOOD, PATH, RAILING, TRUSS, LAMP, UNDER, SIGN, LACE, FENCE, MARKS, GREEN, TRACK, BEACON, CABLE } = MADE, { hypot, max, min, floor } = Math;

const PARS = `uniform vec3 uHaze; uniform sampler2D uSigns; varying vec4 vTint; varying vec3 vAt, vPlace; varying float vThin;
  float chance(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  float cloud(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(chance(i), chance(i + vec2(1., 0.)), f.x), mix(chance(i + vec2(0., 1.)), chance(i + 1.), f.x), f.y); }
${WORN}  /** How much of a pixel, w wide, lies between a and b. */
  float span(float a, float b, float x, float w) { return clamp((min(x + w * .5, b) - max(x - w * .5, a)) / w, 0., 1.); }
  /** A row of bars, w of every p metres, evened out when they get too fine to see. */
  float bars(float x, float p, float w, float a) { float d = abs(mod(x, p) - p * .5), k = smoothstep(.25, .6, a / p); return mix(1. - smoothstep(w * .5 - a * .5, w * .5 + a * .5, d), w / p, k); }
  /** Lane lines: x along, y across. look: number of lanes + width / 100, 100 more where traffic runs both ways. Returns white in x, yellow in y. */
  vec2 painted(vec2 q, float look, vec2 fw) {
    bool both = look > 99.; look = both ? look - 100. : look; float n = floor(look + .0001), wide = fract(look) * 100., y = q.y; if (n < .5) return vec2(0.);
    float lane = min(3.65, (wide - 1.) / n), e0 = (wide - lane * n) * .5, w = max(fw.y, .02), white = span(e0 - .08, e0 + .08, y, w) * (both ? 1. : 0.) + span(wide - e0 - .08, wide - e0 + .08, y, w), yellow = both ? 0. : span(e0 - .08, e0 + .08, y, w);
    float k = floor((y - e0) / lane + .5); if (k > .5 && k < n - .5) { float at = e0 + k * lane, dash = span(0., 3., mod(q.x, 12.), max(fw.x, .05)); dash = mix(dash, .25, smoothstep(4., 9., fw.x)); if (both && abs(k - floor(n * .5 + .1)) < .5) yellow += span(at - .19, at - .07, y, w) + span(at + .07, at + .19, y, w); else white += dash * span(at - .075, at + .075, y, w); }
    return vec2(white, yellow); }`;

export function bridgeMaterial(uReal, uPixel, uSigns, small, earth) {
  const m = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide, alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
  m.defines = { ...m.defines, SPAN: 1 };   // for hills.js
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, earth || {}, { uDay: shared.uDay, uHaze: shared.uHaze, uReal, uPixel, uSigns });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 tint, fat; attribute vec3 at; uniform float uPixel; varying vec4 vTint; varying vec3 vAt, vPlace; varying float vThin;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n vTint = vec4(tint.rgb, tint.a * 255.); vAt = at; vec3 off = fat.xyz / 2048.; float thick = length(off); vThin = 1.;
        if (thick > 0.) { float px = distance((modelMatrix * vec4(position, 1.)).xyz, cameraPosition) * uPixel * .62; if (px > thick) { transformed += off * (px / thick - 1.); vThin = max(thick / px, .10); if (tint.a * 255. > ${CABLE - .5}) vThin = max(vThin, tint.a * 255. > ${MADE.WIRE - .5} ? .4 : .6); } }
        vPlace = (modelMatrix * vec4(transformed, 1.)).xyz;`)
      .replace('#include <project_vertex>', `#include <project_vertex>\n if (abs(tint.a * 255. - ${MARKS}.) < .5) { vec4 near = projectionMatrix * (mvPosition + vec4(0., 0., min(.9 + .012 * -mvPosition.z, -mvPosition.z * .3), 0.)); gl_Position.z = near.z / near.w * gl_Position.w; }`);   // lane lines lie on the deck, however roughly its surface was cut into triangles
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${earth ? PHOTO : 'uniform float uDay, uReal;'}\n${PARS}`).replace('#include <color_fragment>', `
      int made = int(vTint.a + .5); vec3 base = pow(vTint.rgb, vec3(2.2)), glow = vec3(0.); vec2 q = vAt.xy, fw = max(fwidth(q), 1e-4); float a = max(fw.x, fw.y), solid = vThin, night = 1. - uDay, shine = 0.; vec3 up = normalize(cross(dFdx(vPlace), dFdy(vPlace))); float pixel = length(fwidth(vPlace));
      vec3 lampLight = vec3(1., .70, .40); float seen = distance(vPlace, cameraPosition);
      if (made == ${STEEL} || made >= ${CABLE}) { float grime = pixel < 1.5 ? cloud(vec2(vPlace.x + vPlace.z, vPlace.y) * vec2(.35, .22)) : .5, streak = pixel < .2 ? cloud(vec2((vPlace.x + vPlace.z) * 2.6, vPlace.y * .4)) : .5; base *= .78 + .34 * grime; base = mix(base, vec3(.17, .075, .035), smoothstep(.70, .98, streak) * .30); if (made == ${STEEL} && vAt.z > .3) base = mix(base, worn(base, q, vAt.z, a, up), vPlace.y < 24. ? .85 : .4);
        if (pixel < .03 && vAt.z > .3 && made == ${STEEL}) { vec2 r = vec2(mod(q.x, .20) - .10, min(q.y, vAt.z - q.y) - .06); base *= 1. - .35 * (1. - smoothstep(.014, .026, length(r))) * (1. - smoothstep(.012, .03, pixel)); } glow = base * lampLight * night * .11; }
      else if (made == ${CONCRETE}) { float grime = pixel < 2. ? cloud(vec2(vPlace.x + vPlace.z, vPlace.y) * vec2(.30, .30)) : .5, streak = pixel < .4 ? cloud(vec2((vPlace.x + vPlace.z) * 1.4, vPlace.y * .16)) : .5; base *= .84 + .26 * grime; base *= 1. - .34 * smoothstep(.55, .95, streak); base *= 1. - .30 * span(-.02, .02, mod(q.x + 3., 6.) - 3., max(fw.x, .01)) * step(fw.x, .3); if (vAt.z < 1.) base *= mix(.72, 1., smoothstep(0., .35, q.y));
        if (pixel < .08) { float nearC = 1. - smoothstep(.03, .08, pixel), run = vPlace.x + vPlace.z;   // near the eye (job 243): the lines the formwork left, a row of tie holes, fine grain and thin runs of rain water. All made up.
          base *= 1. - nearC * .20 * span(-.012, .012, mod(q.y + .61, 1.22) - .61, max(fw.y, .004)); vec2 hole = vec2(mod(q.x + .61, 1.22) - .61, mod(q.y, 1.22) - .61); base *= 1. - nearC * .45 * (1. - smoothstep(.018, .034, length(hole))) * step(pixel, .03);
          base *= 1. + nearC * (.13 * (cloud(vec2(run, vPlace.y) * 7.) - .5) - .16 * smoothstep(.62, .95, cloud(vec2(run * 4.5, vPlace.y * .35 + 7.)))); } }
      else if (made == ${STONE}) {   // courses of cut stone
        float hC = .74, row = floor(q.y / hC), long_ = 1.7, x = q.x + .5 * long_ * mod(row, 2.), col = floor(x / long_), one = chance(vec2(col, row)); float joint = max(span(-.02, .02, mod(q.y + hC * .5, hC) - hC * .5, max(fw.y, .01)), span(-.02, .02, mod(x + long_ * .5, long_) - long_ * .5, max(fw.x, .01))), near = 1. - smoothstep(.25, .8, a);
        float round_ = vPlace.x + vPlace.z, big = cloud(vec2(round_, vPlace.y) * vec2(.09, .06)), run = cloud(vec2(round_ * .34 + 3., vPlace.y * .045)), drip = pixel < 1.2 ? cloud(vec2(round_ * 1.7, vPlace.y * .12)) : .5; base *= .74 + .48 * big; base *= 1. - .24 * smoothstep(.45, .85, run) - .12 * smoothstep(.5, .9, drip);
        if (up.y < .5 && up.y > -.5) { float band = floor(q.y / (hC * 4.)); base *= mix(1., .84 + .30 * chance(vec2(band, 7.)), 1. - smoothstep(1.5, 4., a)); float lay = mod(q.y, hC * 4.); base *= 1. - .34 * span(-.18, .18, lay - hC * 2., max(fw.y, .05)) * (1. - smoothstep(1.2, 3., fw.y)); base *= mix(.42, 1., smoothstep(.6, 3.4, vPlace.y)); }   // from the air: groups of courses, rain and soot, the dark mark of the tide
        base *= mix(1., .78 + .42 * one, near); base *= 1. - .45 * joint * near; base *= mix(1., .86 + .28 * cloud(vec2(vPlace.x + vPlace.z, vPlace.y) * 9.), 1. - smoothstep(.03, .12, pixel)); glow = base * vec3(1., .80, .55) * night * mix(.06, .42, smoothstep(6., 26., vPlace.y)) * smoothstep(-.7, .3, 1. - abs(up.y)); }
      else if (made == ${ROAD} || made == ${MARKS}) {
        vec2 lines = painted(q, vAt.z, fw), g = vPlace.xz; float wear = pixel < .5 ? smoothstep(.30, .62, cloud(g * 1.7) * .5 + cloud(g * .33) * .5) : .85; lines = min(lines * mix(1., 2.4, smoothstep(.15, .9, fw.y)), 1.) * mix(.55, 1., wear);
        if (made == ${MARKS}) { float joint = .55 * span(-.14, .14, mod(q.x + 9., 18.) - 9., max(fw.x, .05)) * (1. - smoothstep(.5, 1.4, pixel)), line_ = max(lines.x, lines.y); solid = max(line_, joint); float look = vAt.z > 99. ? vAt.z - 100. : vAt.z, n = floor(look + .0001), wide = fract(look) * 100., lane = min(3.65, (wide - 1.) / max(n, 1.)), e0 = (wide - lane * n) * .5, t = fract((q.y - e0) / lane), oil = .34 * smoothstep(.34, .06, abs(t - .5)) * (.55 + .9 * cloud(vec2(q.x / 60., floor((q.y - e0) / lane)))) * step(e0, q.y) * step(q.y, wide - e0) * (1. - smoothstep(1.2, 2.4, fw.y)); solid = max(solid, oil);   // a dark seam where one span meets the next
          if (solid < .02 || up.y < -.0 && cameraPosition.y < vPlace.y) discard; base = joint > line_ ? vec3(.025) : oil > line_ ? vec3(.12) : lines.y > lines.x ? vec3(.62, .40, .05) : vec3(.62); glow = base * lampLight * night * .35; }
        else { float w1 = cloud(g / 37.), w2 = cloud(g / 9.), fine = pixel < .06 ? chance(floor(g * 55.)) : .5; base *= mix(vec3(.84), vec3(1.), smoothstep(60., 190., cameraPosition.y)) * mix(vec3(1.), vec3(1.16, 1.18, 1.22), smoothstep(100., 420., cameraPosition.y)) * mix(.80, 1.20, w1 * .6 + w2 * .4) * mix(.80, 1.20, fine); if (vAt.z > .5) { float look = vAt.z > 99. ? vAt.z - 100. : vAt.z, n = floor(look), wide = fract(look) * 100., lane = min(3.65, (wide - 1.) / n), e0 = (wide - lane * n) * .5, t = fract((q.y - e0) / lane); base *= 1. - .16 * smoothstep(.16, .0, abs(abs(t - .5) - .26)) ; base = mix(base, vec3(.62), lines.x); base = mix(base, vec3(.62, .40, .05), lines.y);
            base *= 1. - .5 * span(-.12, .12, mod(q.x + 20., 40.) - 20., max(fw.x, .05)); }
          ${earth ? 'if (vAt.z > .1 && vAt.z < .5 && up.y > .3) { vec3 seen = groundAbove(photo(vPlace.xz, dFdx(vPlace.xz), dFdy(vPlace.xz))); if (vAt.z > .35) { if (vPlace.y < cloud(g * .7) * 1.3 - .1) discard; /* its foot is ragged, not cut along triangles */ float close = 1. - smoothstep(.04, .22, pixel), leafy = smoothstep(.98, 1.10, seen.g / max(max(seen.r, seen.b), .004)), n1 = cloud(g * .45), n2 = mix(cloud(g * 3.1 + 7.), .5, smoothstep(.05, .2, pixel)), n3 = mix(cloud(g * vec2(13., 19.)), .5, smoothstep(.012, .04, pixel)), l = dot(seen, vec3(.3, .59, .11)); vec3 wide = photo(g, vec2(14., 0.), vec2(0., 14.)); float dull = 1. - smoothstep(.10, .20, (max(wide.r, wide.g) - min(wide.b, wide.r)) / max(max(wide.r, wide.g), .02)); vec3 grass = mix(vec3(.115, .150, .040), vec3(.25, .285, .090), n2 * .6 + n3 * .4) * mix(.75, 1.25, n1) * mix(.75, 1.3, smoothstep(.03, .2, l)); seen = mix(seen, mix(mix(vec3(.17, .15, .11), vec3(.27, .245, .20), n2) * mix(.8, 1.2, n3), grass, max(leafy, smoothstep(.42, .55, n1))), close * .8); seen = mix(seen, vec3(.42, .405, .38) * mix(.8, 1.1, n1) * mix(.94, 1.04, n3), vAt.x * dull * .9); base = seen * .56; } else base = mix(base, seen, above()); }   /* a bank (BANKED in bridge-shapes.js) looks like the ground beside it; near the eye, where the photo is a blur, grass and earth of ours in its light and dark, and where it is as steep as a wall and grey, concrete. .56: the sun shines on it here, while the photo on flat ground is drawn as it is */' : ''}
          if (up.y < -.5) base *= .8; glow = min(base, .24) * lampLight * night * .5 * (vAt.z < .5 ?   /* .5: a raised road stood out at 1 AM, lit like by day beside streets that are nearly black (Broadway at Marble Hill) */ .30 + .30 * cloud(g / 23.) : .55 + .45 * cos(q.x * 6.2832 / 42.)); } }
      else if (made == ${WOOD}) { float n = floor(q.x / .15); base *= mix(1., .72 + .5 * chance(vec2(n, floor(q.y / 1.6))), 1. - smoothstep(.05, .2, fw.x)); base *= 1. - .6 * span(-.008, .008, mod(q.x + .075, .15) - .075, max(fw.x, .004)) * (1. - smoothstep(.03, .1, fw.x)); base = mix(base, vec3(.55), span(1.55, 1.67, q.y, max(fw.y, .02)) * .8); glow = base * lampLight * night * .6; }
      else if (made == ${PATH}) { base *= .86 + .24 * cloud(vPlace.xz * .8); base *= 1. - .3 * span(-.02, .02, mod(q.x + 1.5, 3.) - 1.5, max(fw.x, .01)) * step(fw.x, .3); glow = base * lampLight * night * .5; }
      else if (made == ${GREEN}) { float c = cloud(vPlace.xz * .35) * .6 + cloud(vPlace.xz * 1.9) * .4, walk = smoothstep(.40, .46, c); base = mix(vec3(.30, .28, .25), mix(vec3(.055, .085, .025), vec3(.16, .17, .06), cloud(vPlace.xz * 2.7)), walk); glow = base * lampLight * night * .4; }
      else if (made == ${TRACK}) { float t = abs(mod(q.y + 2., 4.) - 2.), tie = bars(q.x, .6, .25, fw.x); base = vec3(.105, .098, .09) * (.75 + .5 * cloud(vPlace.xz * 3.)); base = mix(base, vec3(.16, .13, .10), tie * (1. - smoothstep(1.28, 1.28 + fw.y, t))); base = mix(base, vec3(.33, .31, .29), (1. - smoothstep(.04, .04 + fw.y, abs(t - .75))) * min(1., .1 / max(fw.y, .1) + .1)); }
      else if (made == ${RAILING}) { float bar = max(bars(q.x, .16, .03, fw.x), bars(q.x, 2.4, .09, fw.x)); bar = max(bar, max(span(vAt.z - .10, vAt.z, q.y, max(fw.y, .02)), span(.08, .13, q.y, max(fw.y, .02)))); if (vAt.z < .5) bar = max(bars(q.x, 2.4, .10, fw.x), span(vAt.z - .12, vAt.z, q.y, max(fw.y, .02))); solid = bar; glow = base * lampLight * night * .3; }
      else if (made == ${FENCE}) { float d1 = bars(q.x + q.y, .09, .012, fw.x + fw.y), d2 = bars(q.x - q.y, .09, .012, fw.x + fw.y); solid = max(max(d1, d2), max(bars(q.x, 2.4, .08, fw.x), max(span(vAt.z - .08, vAt.z, q.y, max(fw.y, .02)), span(1.05, 1.12, q.y, max(fw.y, .02))))); }
      else if (made == ${TRUSS}) {   // from afar: chords, posts and diagonals on one sheet; x counts panels, z is how thick a chord is beside the height
        float t = vAt.z, k = abs(fract(q.x) * 2. - 1.), side = min(q.y, 1. - q.y), chord = 1. - smoothstep(t * .9, t * .9 + fw.y, side), fd = fw.x * 2. + fw.y, dia = 1. - smoothstep(t * .55, t * .55 + fd, abs(1. - k - q.y) * .75), post = 1. - smoothstep(.028, .028 + fw.x, min(fract(q.x), 1. - fract(q.x))); solid = mix(max(chord, max(dia, post)), .46 + .4 * chord, smoothstep(.35, .8, fd)); glow = base * lampLight * night * .15; }
      else if (made == ${LACE}) { vec2 p = vec2(fract(q.x / 1.6), fract(q.y / 1.6)); float d = min(abs(p.x - p.y), abs(1. - p.x - p.y)), e = min(p.x, 1. - p.x), f = max(fw.x, fw.y) / 1.6; float lace = max(1. - smoothstep(.09, .09 + f, d), 1. - smoothstep(.13, .13 + f, e)); solid = mix(max(lace, .0), .72, smoothstep(.2, .7, f)); base *= .9 + .2 * cloud(vPlace.xy * .3); }
      else if (made == ${LAMP}) glow = mix(vec3(.45), vec3(2.2, 1.75, 1.15), night);
      else if (made == ${BEACON}) glow = vec3(1.6, .10, .06) * mix(.4, 1.2, night);
      else if (made == ${UNDER}) { base *= .74 + .3 * cloud(vPlace.xz * .25); base *= 1. - .22 * smoothstep(.55, .9, cloud(vPlace.xz * vec2(.9, .12)));
        if (up.y < -.5) { float close = 1. - smoothstep(.10, .45, pixel), n1 = cloud(vPlace.xz * .55), n2 = cloud(vPlace.xz * 2.3 + 9.), n3 = cloud(vPlace.xz * 11.); base *= vec3(1.45, 1.62, 1.82);   /* bare concrete between the girders: grey, not brown. Near the eye damp rings, pale lime where water came through a crack, a few rust marks. All made up. */
          float crack = abs(n1 * .65 + n2 * .35 - .5), damp = smoothstep(.62, .80, n1 * .7 + n2 * .3); base *= 1. - close * (.24 * damp + .14 * (n3 - .5) + .10 * n2); base = mix(base, vec3(.36, .355, .33), close * .30 * (1. - smoothstep(.004, .020, crack)) * smoothstep(.45, .7, n3 * .5 + n2 * .5)); base = mix(base, vec3(.17, .075, .035), close * .30 * smoothstep(.78, .90, n2 * .6 + n3 * .4)); } /* the underside lies in its own shade (job 243): it was brighter than the sunlit piers; with long damp stains */ if (vAt.z > 0.) { base *= 1. - .45 * bars(q.y, 2.9, 1.6, fw.y); base *= 1. - .3 * bars(q.x, 6., .5, fw.x); } glow = base * lampLight * night * .05; }
      else if (made == ${SIGN}) { float k = floor(vAt.z + .5), c = mod(k, 8.), r = floor(k / 8.); vec3 t = texture2D(uSigns, (vec2(c, r) + vec2(clamp(q.x, .01, .99), clamp(1. - q.y, .01, .99))) * vec2(.125, 1. / 16.)).rgb; base = t * .85; glow = t * night * .55; }
      if (up.y < -.5 && made != ${UNDER}) base *= 2.6;   // light from the ground, so that the girders show against the deck above them
      if (solid < .03) discard; vec3 plain = vec3(.40, .385, .355); if (made == ${ROAD}) plain = vec3(.33, .32, .30); if (made == ${LAMP} || made == ${BEACON}) glow *= uReal * .6 + .4; base = mix(plain, base, uReal);
      base *= mix(vec3(.17, .20, .28), vec3(1.), uDay); glow *= uReal; diffuseColor.rgb = base; diffuseColor.a = solid;`)
      .replace('#include <opaque_fragment>', `outgoingLight += glow;\n#include <opaque_fragment>`);
  };
  return m;
}

/** Lamps, the strings of lights on the cables (white and blue) and the red lights on the towers, as points that keep a least size. */
function lightMaterial(uReal) {
  return new THREE.ShaderMaterial({ defines: { SPAN: 1 }, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: { uDay: shared.uDay, uHazeFar: shared.uHazeFar, uReal, uHigh: { value: 800 } },
    vertexShader: `attribute float sort; uniform float uHigh; varying vec3 vC; varying float vK; void main() { vec4 p = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * p; float d = -p.z, size = (sort < 1.5 ? 1.7 : sort < 2.5 ? 1.15 : 1.6) * uHigh * projectionMatrix[1][1] / max(d, 1.) * .5, least = uHigh / 360. * (sort > 1.5 && sort < 2.5 ? 1.45 : 1.);   /* the strings on the cables are what one sees of a bridge at night */ gl_PointSize = max(size, least); vK = clamp(size / least, sort < 1.5 ? .38 : sort < 2.5 ? .9 : .72, 1.) * (1. - smoothstep(9000., 22000., d)); vC = sort < 1.5 ? vec3(1., .66, .34) : sort < 2.5 ? vec3(1.2, 1.3, 1.5) : vec3(1., .12, .08); }`,
    fragmentShader: `uniform float uDay, uReal; varying vec3 vC; varying float vK; void main() { float d = length(gl_PointCoord - .5) * 2., g = exp(-d * d * 5.) - .007; if (g <= 0.) discard; gl_FragColor = vec4(vC * g * vK * (1. - uDay) * (.35 + .65 * uReal), 1.);\n#include <colorspace_fragment>\n }` });
}

/** What the exit signs say, in our own lettering: "278" beside a number of the city's street plan. */
function board(signs) {
  if (typeof document === 'undefined') return null; const c = Object.assign(document.createElement('canvas'), { width: 1024, height: 1536 }), g = c.getContext('2d'); g.fillStyle = '#0f5b38'; g.fillRect(0, 0, 1024, 1536); g.textAlign = 'center'; g.textBaseline = 'middle';
  signs.forEach((t, k) => { if (!t || k > 127) return; const x = k % 8 * 128, y = floor(k / 8) * 96, [n, road] = t.split('|'); g.fillStyle = '#0f5b38'; g.fillRect(x, y, 128, 96); g.strokeStyle = '#e9ece8'; g.lineWidth = 3; g.strokeRect(x + 4, y + 4, 120, 88); g.fillStyle = '#eef0ec'; g.font = 'bold 26px "Helvetica Neue", Arial, sans-serif'; g.fillText('EXIT', x + 64, y + 26); g.font = 'bold 42px "Helvetica Neue", Arial, sans-serif'; g.fillText(n, x + 64, y + 63, 110); });
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 4; return drawnOnce(t);
}

/** A path without the points that lie within a metre of the line between their neighbours. */
function straight(p) {
  const out = [p[0], p[1], p[2]], n = p.length / 3; let a = 0; for (let b = 2; b <= n; b++) {
    let far = b === n; if (!far) { const x = p[b * 3] - p[a * 3], y = p[b * 3 + 1] - p[a * 3 + 1], h = p[b * 3 + 2] - p[a * 3 + 2], l = x * x + y * y || 1; for (let i = a + 1; i < b && !far; i++) { const u = p[i * 3] - p[a * 3], v = p[i * 3 + 1] - p[a * 3 + 1]; far = Math.abs(u * y - v * x) > Math.sqrt(l) || Math.abs(p[i * 3 + 2] - p[a * 3 + 2] - h * (u * x + v * y) / l) > 1; } }
    if (far) { a = b - 1; out.push(p[a * 3], p[a * 3 + 1], p[a * 3 + 2]); } }
  return out;
}
/** What throws the shadow of a raised road seen from further up: along each carriageway two faces crossed like an X, which hide the sun from every side as the whole deck does. */
function crossed(traffic) {
  const P = [], I = []; for (const { wide, path: all } of traffic) { const path = straight(all), n = path.length / 3, half = wide / 2 + 1.2; for (let i = 0; i < n; i++) {
    const a = max(0, i - 1) * 3, b = min(n - 1, i + 1) * 3, dx = path[b] - path[a], dy = path[b + 1] - path[a + 1], l = hypot(dx, dy) || 1, k = P.length / 3; for (const q of [-half, half]) for (const h of [-.4, -2.2]) P.push(path[i * 3] - dy / l * q, max(0, path[i * 3 + 2] + h), -(path[i * 3 + 1] + dx / l * q));
    if (i) for (const [u, v] of [[0, 3], [1, 2]]) I.push(k - 4 + u, k - 4 + v, k + u, k + u, k - 4 + v, k + v, k - 4 + u, k + u, k - 4 + v, k + u, k + v, k - 4 + v); } }
  return { position: new Float32Array(P), index: new Uint32Array(I) };
}

const FINE = 420, GREAT = 700, SEEN = 7000, SQUARE = 2000;   // metres: how near raised roads and great bridges are drawn in detail, how far raised roads show at all
const FAINT = 8500;   // and from here on a computer shows the light shape of a great bridge, as phones do
const SHADE = [1100, 700];   // from here on a great bridge, or a raised road, throws the shadow of its light shape instead of its own
export class Bridges {
  /** @param ask has the worker build something; @param uReal how far the realistic look has faded in; base: where the data is; earth: the photos from above (earth.js) */
  constructor(small, ask, uReal, base, earth) {
    this.small = small; this.ask = ask; this.base = base; this.level = []; this.banks = []; this.object = new THREE.Group(); this.items = []; this.all = this.items; this.changed = false; this.pixel = { value: .001 }; this.signs = { value: null }; this.material = bridgeMaterial(uReal, this.pixel, this.signs, small, !small && earth); this.glow = lightMaterial(uReal); this.real = uReal; this.flow = null; this.waiting = 0; this.low = !small;   // low: the camera is far enough down for a phone to have more than the shapes for afar
  }
  /** A slow device (pace.js, through city.spare) sees the fine shapes of the great bridges from a shorter way off: a share of the usual distance. */
  set most(share) { for (const v of this.items) if (v.always) v.near = (this.small ? 140 : GREAT) * share; }
  /** A computer gets everything at once. A phone first gets a small file with light shapes of the great bridges, and the rest when the camera comes down: Safari ends a page that takes too much memory. */
  async start() {
    if (!this.small) return this.wake(); const p = await this.ask('bridges', 'bridges-far.json', { what: { far: 1 } }); this.great = p.great;
    this.afar = p.shapes.map((g, k) => { const m = this.solid(g); m.castShadow = m.receiveShadow = false; m.position.set(p.great[k].x, 0, -p.great[k].y); m.updateMatrixWorld(); this.object.add(m); return m; }); this.changed = true;
  }
  async wake() {
    this.woken = true; this.over = new Map(); this.wide = new Set(); const p = await this.ask('bridges', 'bridges.json', { what: { plan: 1 } }).catch(e => { this.woken = false; throw e; }); this.signs.value = board(p.signs); this.great = p.great; this.flow = new Flow(this.small, this.real); this.object.add(this.flow.object);
    const stand = (list, file, from = 0) => list.forEach((b, k) => { const l = hypot(...b.way), u = b.way.map(v => v / l), add = (piece, s0, s1) => { const m = (s0 + s1) / 2; this.items.push({ of: k + from, x: b.x, y: b.y, u, s0, s1, mx: b.x + u[0] * m, my: b.y + u[1] * m, top: b.top, always: true, near: this.small ? 140 : GREAT, file, build: fine => ({ great: [k, piece, fine] }) }); }; add(null, ...b.long); for (const q of b.pieces) add(q, ...q); }); stand(p.great);
    for (const key of p.tiles) { const [i, j] = key.split('_').map(Number); this.items.push({ x: i * TILE, y: j * TILE, box: true, top: 30, near: this.small ? 90 : FINE, build: fine => ({ tile: key, fine, cast: fine && !this.small, away: !fine && !this.small }) }); }
    if (!this.small) { const more = await this.ask('bridges', 'raised.json', { what: { plan: 1 } }).catch(e => console.warn('No raised highways around the city', e)); for (const p of more?.above || []) for (let k = 2; k < p.length; k += 2) { const dx = p[k] - p[k - 2], dy = p[k + 1] - p[k - 1], l = hypot(dx, dy) || 1; for (let t = 0; t < l; t += 12) { const x = p[k - 2] + dx * t / l, y = p[k - 1] + dy * t / l, c = floor(x / 16) + '_' + floor(y / 16); if (!this.over.has(c)) this.over.set(c, []); this.over.get(c).push([x, y, dx / l, dy / l]); this.wide.add(floor(x / 500) + '_' + floor(y / 500)); } } if (more) { stand(more.great, 'raised.json', p.great.length); this.great = [...p.great, ...more.great]; } for (const key of more?.tiles || []) { const [i, j] = key.split('_').map(Number); this.items.push({ x: i * TILE, y: j * TILE, box: true, top: 30, near: FINE, file: 'raised.json', build: fine => ({ tile: key, fine, cast: fine && !this.small, away: !fine && !this.small }) }); } }   // tools/bridges/beyond.mjs
    if (!this.small) this.shades().catch(e => console.warn('Bridges throw no shadow from afar', e)); this.ready = true; this.was = null; if (!this.small) this.highways().catch(e => console.warn('No cars on the highways', e));
  }
  /** The light shapes of the great bridges that phones show from afar throw the shadows on a computer when the camera is far. */
  async shades() {
    this.shade = []; let from = 0; for (const file of ['bridges-far.json', 'raised.json']) { const n = file === 'raised.json' ? this.great.length - from : 0, p = n || !from ? await this.ask('bridges', file, { what: { far: 1 } }) : null; if (!p) break; p.shapes.forEach((g, k) => { const { x, y } = p.great[k]; this.shade[from + k] = this.caster(g, x, y); if (from) return; const m = (this.faint ||= [])[k] = this.solid(g); m.castShadow = m.visible = false; m.position.set(x, 0, -y); m.updateMatrixWorld(); this.object.add(m); }); from += p.shapes.length; } this.was = null; this.changed = true;
  }
  /** Something that shows only in the shadow maps: `on` says whether it is wanted, shaded() lets it be seen while they are drawn, and update() hides it again. */
  caster({ position, index }, x, y, more) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', position.isBufferAttribute ? position : new THREE.BufferAttribute(position, 3)); g.setIndex(new THREE.BufferAttribute(index, 1)); g.computeBoundingSphere(); const m = new THREE.Mesh(g, this.material); m.position.set(x, 0, -y); m.castShadow = true; m.visible = false; m.updateMatrixWorld(); if (more) { m.parts = more.parts; m.starts = more.starts; } this.object.add(m); (this.casters ||= new Set()).add(m); return m;
  }
  /** Called as the shadow maps are drawn, when the list of what the picture shows is made already. */
  shaded() { if (this.casters) for (const m of this.casters) m.visible = m.on; }
  /** The highways that lie on the ground (tools/life/highways.mjs) are roads without a bridge: only their cars are drawn here. In the city streets lie a little lower than the land. */
  async highways() {
    fetch(this.base + 'flows.json').then(r => r.json()).then(v => this.flow.learn(v)).catch(e => console.warn('No traffic counts for the highways', e));
    fetch(this.base + 'parkways.json').then(r => r.json()).then(v => this.flow.keep(v)).catch(e => console.warn('Trucks drive on the parkways, too', e));
    const r = await fetch(this.base + 'highways.json'); if (!r.ok) throw new Error('HTTP ' + r.status); const late = () => new Promise(r => setTimeout(r, 9000, null)), [deep, high] = await Promise.all([Promise.race([sunk, late()]), Promise.race([risen, late()])]), dip = deep || high ? (x, y, dx, dy) => (deep ? deep(x, y, dx, dy) : 0) - (high ? high(x, y, dx, dy) : 0) : null;   // how deep a highway lies in its cut (cuts.js)
    this.dip = dip;
    const rest = pieces(); for (const [key, roads] of Object.entries(await r.json())) { await rest(); const [i, j] = key.split('_').map(Number); this.level.push({ x: i * SQUARE, y: j * SQUARE, d: 1e9, traffic: roads.map(([lanes, wide, ...p]) => { const q = []; let x = 0, y = 0; for (let k = 0; k < p.length; k += 2) q.push([(x += p[k]) / 10, (y += p[k + 1]) / 10]); const path = [], ox = i * SQUARE, oy = j * SQUARE;
      for (let k = 0; k < q.length; k++) { const [X, Y] = q[k], [px, py] = q[max(0, k - 1)], [nx, ny] = q[min(q.length - 1, k + 1)];
        if (dip && k) { const n = Math.ceil(hypot(X - px, Y - py) / 12); for (let t = 1; t < n; t++) { const u = px + (X - px) * t / n, v = py + (Y - py) * t / n; path.push(u, v, -dip(ox + u, oy + v, X - px, Y - py)); } }
        path.push(X, Y, dip ? -dip(ox + X, oy + Y, nx - px, ny - py) : 0); }
      if (dip && lanes < 2) { let part = []; for (let k = 0; k <= path.length; k += 3) { if (k < path.length && path[k + 2] < -.05) part.push([ox + path[k], oy + path[k + 1], path[k + 2]]); else { if (part.length > 3 && part.some(v => v[2] < -1.5)) ramp(part, wide / 10); part = []; } } }   // a ramp down a bank gets asphalt under its cars
      if (!outside(i * SQUARE + path[0], j * SQUARE + path[1])) for (let k = 2; k < path.length; k += 3) if (path[k] > -SUNK && path[k] < .05) path[k] = -SUNK; return { lanes, wide: wide / 10, way: 1, path }; }) }); }
    this.all = [...this.items, ...this.level]; this.was = null;
  }
  /** For what stands along highways (highway-things.js): those on the ground, and those on banks around the city, whose squares come with their decks. */
  get roads() { const n = this.level.length + this.banks.length; if (this.known?.length !== n) this.known = [...this.level, ...this.banks]; return this.known; }
  away(v, x, y, h) {
    let d; if (v.box) d = hypot(max(v.x - x, 0, x - v.x - TILE), max(v.y - y, 0, y - v.y - TILE)); else { const dx = x - v.x, dy = y - v.y, s = max(v.s0, min(v.s1, dx * v.u[0] + dy * v.u[1])); d = hypot(dx - v.u[0] * s, dy - v.u[1] * s); }
    return hypot(d, max(0, h - v.top));
  }
  /** A mesh of something the worker built. A phone keeps no copy of it in the page once the graphics card has it. */
  solid(g) {
    const geo = new THREE.BufferGeometry(), put = (n, a, size, norm) => geo.setAttribute(n, new THREE.BufferAttribute(a, size, norm)); put('position', g.position, 3); put('normal', g.normal, 4, true); put('tint', g.tint, 4, true); put('at', g.at, 3); put('fat', g.fat, 4); geo.setIndex(new THREE.BufferAttribute(g.index, 1)); geo.computeBoundingBox(); geo.computeBoundingSphere();
    if (this.small) for (const a of [geo.index, ...Object.values(geo.attributes)]) once(a);
    const m = new THREE.Mesh(geo, this.material); m.renderOrder = -38; m.castShadow = true; m.receiveShadow = !this.small; m.userData.light = g.light; m.userData.far = g.far; if (g.parts && !g.cast) { Object.assign(m, { parts: g.parts, starts: g.starts }); m.onAfterShadow = () => geo.setDrawRange(0, Infinity); } return m;
  }
  make(v, fine) {
    const k = fine ? 'fine' : 'plain'; if (v[k]) return; v[k] = { wait: true }; this.waiting++;
    this.ask('bridges', v.file || 'bridges.json', { what: v.build(fine), far: v.d }).then(g => {
      this.waiting--; if (v[k]?.dead || !g.index.length) { if (!v[k]?.dead) v[k] = { none: true }; return; } 
      const m = this.solid(g), out = new THREE.Group(); out.add(m); out.position.set(v.x, 0, -v.y);
      if (g.lights.length) { const n = g.lights.length / 4, P = new Float32Array(n * 3), S = new Float32Array(n); for (let i = 0; i < n; i++) { P.set(g.lights.subarray(i * 4, i * 4 + 3), i * 3); S[i] = g.lights[i * 4 + 3]; } const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.BufferAttribute(P, 3)); q.setAttribute('sort', new THREE.BufferAttribute(S, 1)); q.computeBoundingSphere(); const l = new THREE.Points(q, this.glow); l.renderOrder = 4; out.add(l); out.userData.lights = l; }
      out.visible = false; if (g.traffic) { v.traffic = g.traffic; if (!v.bank && !this.small) { const traffic = g.traffic.filter(t => t.bank); this.banks.push(v.bank = { x: v.x, y: v.y, wide: TILE, traffic }); } if (v.box && !this.small && !v.shade && g.traffic.length) v.shade = this.caster(crossed(g.traffic), v.x, v.y); } v[k] = { object: out, mesh: m }; if (g.parts && g.cast) v[k].cast = this.caster({ position: m.geometry.attributes.position, index: g.cast }, v.x, v.y, g); this.object.add(out); this.was = null; this.changed = true;
    }).catch(e => { this.waiting--; v[k] = null; console.warn('A bridge did not load', e); });
  }
  /** Before each picture: leave out what the houses hide. */
  cull(cover) { for (const v of this.items) for (const q of [v.fine, v.plain]) if (q?.object?.visible) { const { min: a, max: b } = q.mesh.geometry.boundingBox; q.mesh.visible = !(v.d > 600 && cover.box(v.x + a.x, v.y - b.z, v.x + b.x, v.y - a.z, b.y)); } }
  /** The plain shapes near enough to show in the water's mirror (water.js); from higher up one looks into the water, not at what it reflects. */
  mirrored(high) { return this.object.visible && !this.small && high < 160 ? this.items.filter(v => v.plain?.mesh && v.d < (v.always ? 8000 : 1500)).map(v => v.plain.mesh) : []; }
  /** Where to stand on a great bridge near a place of the map, or null: { b, k, x, y, h, az }, on its k-th ledge. With `reach` also from that many metres beside the bridge, and where land lies below, as long as the place is on the deck. */
  ledge(x, y, reach) {
    let best = null, close = 1e9; for (const b of this.great || []) {
      const l = hypot(...b.way), u = b.way[0] / l, v = b.way[1] / l, s = (x - b.x) * u + (y - b.y) * v, o = (y - b.y) * u - (x - b.x) * v; const off = Math.abs(o); if (off >= close || off > b.half + (reach ?? 4) || !(s > b.wet[0] && s < b.wet[1] || reach >= 0 && off < b.half && s > b.s[0] + 4 && s < b.s[1] - 4)) continue;
      let k = 0, least = 1e9; b.paths.forEach(([a, c], i) => { const d = Math.abs(o - (a + c) / 2); if (d < least) { least = d; k = i; } }); best = { b, k, az: Math.atan2(-u, v) }; close = off; [best.x, best.y, best.h] = this.keep(best, x, y);
    } return best;
  }
  /** How high the deck lies that a street's name belongs to, 0 for a street on the ground: { name, x, y, tx, ty }, where (tx, ty) is the way the street runs. */
  carries(n) { const p = /bridge/i.test(n.name) && this.ledge(n.x, n.y, 0); return p && Math.abs(Math.cos(p.az - Math.atan2(-n.tx, n.ty))) > .95 ? p.h : 0; }
  /** The place on a ledge that is nearest to (x, y), and its height. */
  keep({ b, k }, x, y) {
    const l = hypot(...b.way), u = b.way[0] / l, v = b.way[1] / l, [a, c, up] = b.paths[k], s = max(b.s[0] + 4, min(b.s[1] - 4, (x - b.x) * u + (y - b.y) * v)), o = max(a, min(c, (y - b.y) * u - (x - b.x) * v)), n = b.high.length - 1, t = max(0, min(n, (s - b.s[0]) / 20)), i = min(n - 1, floor(t));
    return [b.x + u * s - v * o, b.y + v * s + u * o, b.high[i] + (b.high[i + 1] - b.high[i]) * (t - i) + up];
  }
  /** Whether a raised highway around the city runs above a place, in the same direction. */
  raised(x, y, u, v) {
    for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const [a, b, c, d] of this.over.get((floor(x / 16) + i) + '_' + (floor(y / 16) + j)) || []) if (hypot(a - x, b - y) < 15 && Math.abs(c * u + d * v) > .93) return true; return false;
  }
  /** A road as the map from high up draws it, flat on the ground, without the parts that would lie on the water below a great bridge or on the ground below a raised highway: a list of what is left. */
  ashore(pts) { return this.wide?.size ? this.shore(pts).flatMap(p => this.level_(p)) : this.shore(pts); }
  level_(pts) {
    const out = [[]]; if (!pts.some((p, i) => { const q = pts[i + 1] || p, n = Math.ceil(hypot(q[0] - p[0], q[1] - p[1]) / 250) || 1; for (let k = 0; k <= n; k++) if (this.wide.has(floor((p[0] + (q[0] - p[0]) * k / n) / 500) + '_' + floor((p[1] + (q[1] - p[1]) * k / n) / 500))) return true; return false; })) return [pts];
    for (let i = 1; i < pts.length; i++) { const p = pts[i - 1], q = pts[i], l = hypot(q[0] - p[0], q[1] - p[1]) || 1, u = (q[0] - p[0]) / l, v = (q[1] - p[1]) / l, n = max(1, floor(l / 15)); let was = this.raised(p[0], p[1], u, v); if (!was && !out.at(-1).length) out.at(-1).push(p); for (let k = 1; k <= n; k++) { const at = k === n ? q : [0, 1, 2].map(c => p[c] + (q[c] - p[c]) * k / n), now = this.raised(at[0], at[1], u, v); if (now !== was || k === n && !now) { if (!was || !now) out.at(-1).push(at); if (now) out.push([]); } was = now; } }
    return out.filter(l => l.length > 1);
  }
  shore(pts) {
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity; for (const [x, y] of pts) { x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y); }   // most roads are nowhere near a great bridge
    const list = (this.great || []).filter(b => hypot(max(x0 - b.x, 0, b.x - x1), max(y0 - b.y, 0, b.y - y1)) < b.s[1] - b.s[0] && pts.some((p, i) => { const q = pts[i + 1] || p, dx = q[0] - p[0], dy = q[1] - p[1], t = max(0, min(1, ((b.x - p[0]) * dx + (b.y - p[1]) * dy) / (dx * dx + dy * dy || 1))); return hypot(p[0] + dx * t - b.x, p[1] + dy * t - b.y) < b.s[1] - b.s[0]; })); if (!list.length) return [pts];
    const wet = (x, y) => list.some(b => { const l = hypot(...b.way), u = b.way[0] / l, v = b.way[1] / l, s = (x - b.x) * u + (y - b.y) * v; return Math.abs((y - b.y) * u - (x - b.x) * v) < b.half + 10 && s > b.wet[0] && s < b.wet[1]; }), out = [[]];
    const add = p => { if (wet(p[0], p[1])) out.at(-1).length && out.push([]); else out.at(-1).push(p); }; pts.forEach((p, i) => { add(p); const q = pts[i + 1], n = q ? floor(hypot(q[0] - p[0], q[1] - p[1]) / 15) : 0; let was = wet(p[0], p[1]); for (let k = 1; k < n; k++) { const at = [0, 1, 2].map(c => p[c] + (q[c] - p[c]) * k / n), now = wet(at[0], at[1]); if (now !== was) add(at); was = now; } }); return out.filter(l => l.length > 1);
  }
  drop(v, k) { const q = v[k]; if (!q) return; if (q.wait) q.dead = true; if (q.object) { this.object.remove(q.object); for (const c of q.object.children) c.geometry.dispose(); } if (q.cast) { this.object.remove(q.cast); this.casters.delete(q.cast); q.cast.geometry.dispose(); } v[k] = null; }
  /** Choose what to show from where the camera is. `pixel`: how much of the view a pixel takes; `cars`: traffic may show. */
  update(camera, pixel, high, cars, time, D, hour = 12) {
    this.pixel.value = pixel; this.glow.uniforms.uHigh.value = high; const night = shared.uDay.value < .6, p = camera.position;
    if (this.small && this.low !== p.y < (this.low ? 1500 : 700)) { this.low = !this.low; this.was = null; if (this.low && !this.woken) this.wake().catch(e => console.warn('Bridges did not load', e)); }
    if (this.casters) for (const m of this.casters) m.visible = false; if (!this.ready) return; const moved = !this.was || p.distanceToSquared(this.was) > 25 || night !== this.night; if (!moved) { this.flow.update(this.all, p, cars && this.low, time, hour); return; } (this.was ||= new THREE.Vector3()).copy(p); this.night = night;
    const reach = this.small ? 1200 : SEEN, whole = this.afar?.map(() => 1e9); for (const v of this.items) { v.d = this.away(v, p.x, -p.z, p.y); if (whole && v.always) whole[v.of] = min(whole[v.of], v.d); } for (const v of this.level) v.d = hypot(max(v.x - p.x, 0, p.x - v.x - SQUARE), max(v.y + p.z, 0, -p.z - v.y - SQUARE));
    if (whole) { const all = whole.map(d => this.low && d < reach); for (const v of this.items) if (v.always && !v.plain?.mesh && !v.plain?.none) all[v.of] = false; this.afar.forEach((m, k) => m.visible = !all[k]); this.whole = all; }   // a bridge changes its shape in one go, when all of the better one is there
    const light = this.shade && this.great.map(() => 1e9); if (light) { for (const v of this.items) if (v.always) light[v.of] = min(light[v.of], v.d); this.shade.forEach((m, k) => m.on = light[k] >= SHADE[0] && light[k] < SEEN); this.faint?.forEach((m, k) => m.visible = light[k] >= FAINT); }
    let left = (this.small ? 4 : 14) - this.waiting; const todo = [];
    for (const v of this.items) {
      const d = v.d, by = whole && v.always ? whole[v.of] : d, want = whole ? this.low && by < reach : v.always ? d < 60000 : d < reach, show = want && (!whole || !v.always || this.whole[v.of]) && !(v.always && light && light[v.of] >= FAINT && this.faint?.[v.of]), fine = show && d < v.near;
      if (want && !v.plain) todo.push([d, v, false]); if (want && d < v.near * 1.25 && !v.fine) todo.push([d + 40, v, true]); if (v.fine && (!want || d > v.near * 1.8)) this.drop(v, 'fine'); if (v.plain && (whole ? !this.low || by > reach * 1.4 : !v.always && d > SEEN * 1.4)) { this.drop(v, 'plain'); v.traffic = null; if (v.shade) { this.object.remove(v.shade); this.casters.delete(v.shade); v.shade.geometry.dispose(); v.shade = null; } }
      const own = v.shade ? d < SHADE[1] : v.always && light ? !(light[v.of] >= SHADE[0] && this.shade[v.of]) : d < 1600; if (v.shade) v.shade.on = show && !own && d < 2600;
      const sharp = fine && v.fine?.object, set = (q, on) => { if (!q?.object) return; q.object.visible = on; q.mesh.castShadow = own && !q.cast; if (q.cast) q.cast.on = on && own; if (q.object.userData.lights) q.object.userData.lights.visible = night; }; set(v.fine, !!sharp); set(v.plain, show && !sharp); if (v.box && v.plain?.mesh) { const { light, far } = v.plain.mesh.userData, off = d * pixel > 2; if (far && off) v.plain.mesh.geometry.setDrawRange(...far); else v.plain.mesh.geometry.setDrawRange(0, off ? light : far ? far[0] : Infinity); }   // far off, parapets, undersides and columns are smaller than a pixel, and so are most corners
    }
    todo.sort((a, b) => a[0] - b[0]); for (const [, v, fine] of todo) { if (left-- <= 0) { this.was = null; break; } this.make(v, fine); }
    this.flow.update(this.all, p, cars && this.low, time, hour);
  }
}
