// Cliffs, rock faces and high stone walls on computers: the Palisades, Morningside Park, Highbridge, Fort Tryon, Weehawken. hills.js knows the ground every 20 m, on which a cliff is a lawn on a slope;
// here are the true heights every 4 m wherever the ground is steep (site/data/cliffs.bin, tools/hills/cliffs.py), as what has to be added to that smooth ground.
//
// All that stands or lies on the ground takes part by itself, because hillAt() in hills.js adds fineAt(). The wide net of the ground is too coarse for an edge, so near the camera it leaves out these squares of 128 m,
// and nets of their own fill them. Where such a square is steep the picture of the ground gives way to rock or to blocks of stone, lit by the sun.
// Measured: the heights. Worked out: which walls are masonry. Made up: the grain, joints and colours of the stone, and what grows on it.
import * as THREE from 'three';
import { AIR } from './light.js';

const SIDE = 128, CELLS = 32, PLACES = CELLS + 1, WIDE = 2048, ROW = Math.floor(WIDE / PLACES), GRID = 388, OVER = 2;   // metres of a square, its cells, places along its edge; the picture that holds them all; squares along the map; cells by which a net reaches beyond its square
const REACH = [0, 750, 1900, 6000], MOST = [90, 170, 700];   // up to how many metres away nets have every place, every second, every fourth, and how many of each

/** For hills.js. hCliff: metres up to which nets are drawn, 1 when the heights are there, the first line of the table in the picture, one over the picture's height. The table says for each square where in the picture its heights are: column + 1, row. */
export const FINE = `
ivec2 cliffOf(vec2 w) { ivec2 t = ivec2(floor((vec2(w.x, -w.y) + 27200.) / ${SIDE}.)); if (hCliff.y < .5 || t.x < 0 || t.y < 0 || t.x >= ${GRID} || t.y >= ${GRID}) return ivec2(-1); vec2 k = texelFetch(hCliffs, t + ivec2(0, int(hCliff.z)), 0).rg; return ivec2(k + .5) - ivec2(1, 0); }
float fineAt(vec2 w) { ivec2 k = cliffOf(w); if (k.x < 0) return 0.; vec2 q = fract((vec2(w.x, -w.y) + 27200.) / ${SIDE}.) * ${CELLS}. + .5; return textureLod(hCliffs, (vec2(k) * ${PLACES}. + q) * vec2(${1 / WIDE}, hCliff.w), 0.).r; }
`;
/** What the ground's own shader needs to leave a square to its net. */
export const HOLE = `{ vec2 o_ = (floor((vAt.xz + vec2(27200., -27200.)) / ${SIDE}.) + .5) * ${SIDE}. - vec2(27200., -27200.); if (distance(o_, hEye.xz) < hCliff.x && cliffOf(vAt.xz).x >= 0) discard; }`;
/** Shader code: stone(colour of the ground, normal, metres to a pixel) for the nets. */
export const STONE = `uniform vec3 uRockSun, uRockSky;
  float ridge(float v, float wide) { return 1. - smoothstep(0., wide, abs(fract(v) - .5)); }
  #define SEEN(size) clamp((size) / px * .5 - .5, 0., 1.)
  float flat2(vec2 q) { return lump(vec3(q, 2.5)); }
  vec4 columns(vec3 p, float k, float px) {   // light or dark, joint, tone. Each column breaks off at heights of its own, and its rounded front faces a little to one side
    k = mod(k, 8.); float a = k * .7854, u = p.z * cos(a) - p.x * sin(a), s = u + 3.2 * (flat2(vec2(u / 4.2, p.y / 26.)) - .5) + .5 * (flat2(vec2(u / .9, p.y / 2.3)) - .5), c1 = floor(s / 1.7), c2 = floor(s / 6.1), own = dice(vec3(c1, k, 2.)), t = p.y / (7. + 11. * own) + 9. * own + .25 * flat2(vec2(u / .8, p.y / 3.)), i = floor(t), across = fract(s / 1.7) - .5;
    float face = (dice(vec3(c1, i, k)) - .5) * 1.5, g = (across * face * 1.6 + (dice(vec3(c1, i, k + 5.)) - .5) * .35) * SEEN(1.7) + (dice(vec3(c2, k, 9.)) - .5) * .8 * SEEN(6.1) + (flat2(vec2(u / 21., p.y / 30.)) - .5) * .9 + (lump(p / vec3(.6, 1.1, .6)) - .5) * .9 * SEEN(.6) + (lump(p / .17) - .5) * .8 * SEEN(.17);
    float edge = 1. - smoothstep(0., .13, .5 - abs(across)), split = 1. - smoothstep(0., .08, .5 - abs(fract(s / 6.1) - .5)), broken = smoothstep(.2, .6, lump(p / vec3(1.3, 4., 1.3) + 3.)); return vec4(g, max(max(edge * .75 * SEEN(.8) * broken, split * .95 * SEEN(1.3) * (.4 + .6 * broken)), ridge(t + .5, .03) * .4 * SEEN(.5) * broken), flat2(vec2(u / 9., p.y / 40.) + 5.), 1.); }
  vec3 stone(vec3 c, vec3 n, float px, float shade) {
    float tilt = length(n.xz) / max(n.y, .02), rough = lump(vAt / 11.) - .5, bare = smoothstep(.62, .98, tilt + rough * .55); if (bare <= 0.) return c;
    ivec2 k = cliffOf(vAt.xz); vec3 much = vec3(1., 0., 0.); if (k.x >= 0) {   // how much of each kind, between the four places around
      vec2 q = fract((vec2(vAt.x, -vAt.z) + 27200.) / ${SIDE}.) * ${CELLS}., f = fract(q); ivec2 o = k * ${PLACES} + ivec2(q); much = vec3(0.); for (int i = 0; i < 4; i++) { ivec2 c_ = ivec2(i & 1, i >> 1); int t = int(texelFetch(hCliffs, o + c_, 0).g + .5); vec2 w = mix(1. - f, f, vec2(c_)); much[t] += w.x * w.y; } }
    float edge = .5 + .5 * rough; int kind = much.z > edge ? 2 : much.y > much.x ? 1 : 0;
    vec3 p = vAt, dye; float g = 0., dark = 0., green = smoothstep(.52, .75, lump(p / vec3(17., 8., 17.)) + .3 * (lump(p / vec3(1.9, 2.6, 1.9)) - .5) - .04 + .16 * (1. - smoothstep(.9, 2., tilt)));
    if (kind == 1) {   // columns of diabase in tiers: drawn on upright planes that face eight ways, so that a joint runs straight down whatever way the cliff leans
      vec2 way = normalize(n.xz + 1e-4); float turn = atan(way.y, way.x) / .7854, a = floor(turn); vec4 one = columns(p, a, px), two = columns(p, a + 1., px), both = mix(one, two, smoothstep(.35, .65, turn - a));
      g = both.x; dark = both.y; dye = mix(vec3(.098, .095, .090), vec3(.178, .170, .157), both.z); dye = mix(dye, vec3(.235, .185, .140), .5 * smoothstep(.62, .8, lump(p / 19. + 11.)));
    } else if (kind == 0) {   // schist: layers that lean, and rounded lumps
      vec3 q = vec3(p.x + .3 * p.y, p.y + .45 * p.x - .25 * p.z, p.z - .2 * p.y), W = vec3(lump(p / 6.), lump(p / 6. + 7.), lump(p / 6. + 13.)), b = q / vec3(3.7, 1.3, 3.1) + .7 * W, i = floor(b), B = q / vec3(12., 4.4, 10.) + .6 * W, I = floor(B); vec2 f = .5 - abs(b.xy - i.xy - .5), F = .5 - abs(B.xy - I.xy - .5);
      g = (dice(i) - .5) * 1.05 * SEEN(1.6) + (dice(I + 40.) - .5) * 1.1 * SEEN(6.) + (lump(q / vec3(1.7, .22, 1.7)) - .5) * .9 * SEEN(.45) + (lump(p / 1.1) - .5) * .7 * SEEN(1.1) + (lump(p / 5.) - .5) * .7 * SEEN(5.);
      dark = max((1. - smoothstep(0., .11, f.y)) * .5 * SEEN(.7) * dice(i + 3.), (1. - smoothstep(0., .07, min(F.y, F.x))) * .7 * SEEN(1.4) * dice(I + 5.));
      dye = mix(vec3(.128, .124, .116), vec3(.205, .197, .180), lump(p / 13. + 3.)); dye = mix(dye, vec3(.190, .150, .108), .5 * smoothstep(.6, .8, lump(p / 7. + 31.)));
    } else {   // blocks laid in courses
      float u = abs(n.x) > abs(n.z) ? p.z : p.x, row = floor(p.y / .62), v = u / 1.25 + .5 * mod(row, 2.) + .3 * dice(vec3(row, 3., 1.)); g = (dice(vec3(floor(v), row, 5.)) - .5) * .7 * SEEN(1.) + (lump(p / vec3(5., 9., 5.)) - .5) * .7; dark = .6 * SEEN(.36) * max(ridge(p.y / .62 + .5, .07), ridge(v + .5, .04));
      dye = mix(vec3(.205, .195, .175), vec3(.275, .260, .230), lump(p / vec3(8., 20., 8.))); green *= .55;
    }
    vec3 m = normalize(n + vec3(g, g * .6, -g) * .38); float sunny = max(dot(m, uSunWay), 0.);
    vec3 rock = dye * (1. + .75 * g) * (1. - .62 * dark); rock = mix(rock, vec3(.050, .072, .024) * (1. + g), green * .6); rock *= mix(.3, 1., uAirSun.w); rock *= uRockSun * sunny * (1. - 2. * shade) + mix(uRockSky, vec3(dot(uRockSky, vec3(.3, .6, .1))), .5) * (.55 + .45 * m.y) * (1. - .45 * dark);
    return mix(c, linearToOutputTexel(vec4(aired(film(rock), vec3(vAt.x, vAt.y - hMore.x, vAt.z) - hEye.xyz), 1.)).rgb, bare); }`;

export class Cliffs {
  constructor(hills) {
    this.hills = hills; this.ready = false; this.reach = 0; this.lamps = null; const nets = this.nets = [1, 2, 4].map((k, q) => {
      const n = (CELLS + 2 * OVER * k) / k, g = new THREE.InstancedBufferGeometry(), P = [], I = [], row = n + 1; for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) P.push((i - OVER) * k, 0, (j - OVER) * k);
      for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const a = j * row + i; I.push(a, a + row, a + 1, a + 1, a + row, a + row + 1); }
      const rim = [...Array(n).keys()].flatMap(i => [[i, i + 1], [n * row + i + 1, n * row + i], [(i + 1) * row, i * row], [i * row + n, (i + 1) * row + n]]);   // an apron along the edge, so that no gap shows beside coarser ground
      for (const [a, b] of rim) { const c = P.length / 3; for (const v of [a, b]) P.push(P[v * 3], 1, P[v * 3 + 2]); I.push(a, b, c, b, c + 1, c); }
      g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); const at = new THREE.InstancedBufferAttribute(new Float32Array(MOST[q] * 2), 2); at.setUsage(THREE.DynamicDrawUsage); g.setAttribute('square', at); g.instanceCount = 0; return { g, at, n: 0 };
    }); this.group = new THREE.Group(); this.group.visible = false; nets.forEach(n => { n.mesh = new THREE.Mesh(n.g); n.mesh.frustumCulled = false; n.mesh.renderOrder = -20; this.group.add(n.mesh); });
  }
  dress(material) { for (const n of this.nets) n.mesh.material = material; }
  async load(url) {
    const r = await fetch(url); if (!r.ok) throw new Error(url); const all = new Uint8Array(await r.arrayBuffer()), cut = all.indexOf(10), { tiles } = JSON.parse(new TextDecoder().decode(all.subarray(0, cut)));
    const d = new Uint8Array(await new Response(new Blob([all.subarray(cut + 1)]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer()), n = PLACES * PLACES, high = Math.ceil(tiles.length / ROW) * PLACES, tall = high + GRID, rg = new Uint16Array(WIDE * tall * 2), half = THREE.DataUtils.toHalfFloat, heights = this.heights = new Int16Array(tiles.length * n), where = this.where = new Map(); let busy = performance.now();
    for (let k = 0; k < tiles.length; k++) {
      const [i, j] = tiles[k], x = k % ROW, y = Math.floor(k / ROW), from = k * 2 * n, kind = tiles.length * 2 * n + k * n, h = heights.subarray(k * n, k * n + n); where.set(j * GRID + i, k);
      for (let q = 0; q < n; q++) h[q] = (q % PLACES ? h[q - 1] : q ? h[q - PLACES] : 0) + (d[from + q] | d[from + n + q] << 8);
      for (let q = 0; q < n; q++) { const o = ((y * PLACES + Math.floor(q / PLACES)) * WIDE + x * PLACES + q % PLACES) * 2; rg[o] = half(h[q] / 4); rg[o + 1] = half(d[kind + q]); }
      { const o = ((high + j) * WIDE + i) * 2; rg[o] = half(x + 1); rg[o + 1] = half(y); } if (performance.now() - busy > 8) { await new Promise(r => setTimeout(r)); busy = performance.now(); }
    }
    const { gl } = this.hills; this.texture = gl.createTexture(); this.hills.bound(6, () => { gl.bindTexture(gl.TEXTURE_2D, this.texture); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
      const kept = [gl.UNPACK_FLIP_Y_WEBGL, gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, gl.UNPACK_ALIGNMENT].map(k => [k, gl.getParameter(k)]); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RG16F, WIDE, tall, 0, gl.RG, gl.HALF_FLOAT, rg); for (const [k, v] of kept) gl.pixelStorei(k, v); });
    this.tiles = tiles; this.table = [high, 1 / tall]; this.ready = true; return this;
  }
  /** The same as fineAt() above. */
  at(x, y) {
    if (!this.ready) return 0; const u = (x + 27200) / SIDE, v = (y + 27200) / SIDE, i = Math.floor(u), j = Math.floor(v), k = i < 0 || i >= GRID ? undefined : this.where.get(j * GRID + i); if (k === undefined) return 0;
    const a = (u - i) * CELLS, b = (v - j) * CELLS, p = Math.min(CELLS - 1, Math.floor(a)), q = Math.min(CELLS - 1, Math.floor(b)), s = a - p, t = b - q, o = k * PLACES * PLACES + q * PLACES + p, h = this.heights; return ((h[o] * (1 - s) + h[o + 1] * s) * (1 - t) + (h[o + PLACES] * (1 - s) + h[o + PLACES + 1] * s) * t) / 4;
  }
  /** Which squares the camera sees, and how finely. The ground's net leaves out all within hCliff.x, by the distance of a square's middle on the map. */
  choose(camera) {
    const e = camera.position, { data, scene } = this.hills; for (const n of this.nets) n.n = 0; this.group.visible = false; if (!this.ready) { data[44] = 0; return; }
    const reach = e.y > REACH[3] ? 0 : REACH[3]; data.set([reach, 1, ...this.table], 44); if (!reach) return; const E = camera.matrixWorld.elements, P = camera.projectionMatrix.elements, wide = Math.hypot(1, 1 / P[0]), tall = Math.hypot(1, 1 / P[5]), high = 160;
    const seen = []; for (const [i, j] of this.tiles) {
      const x = (i + .5) * SIDE - 27200, z = 27200 - (j + .5) * SIDE, dx = x - e.x, dz = z - e.z, far = Math.hypot(dx, dz); if (far >= reach) continue;
      if (far > 260) { const dy = -e.y + 40, a = -(dx * E[8] + dy * E[9] + dz * E[10]), b = Math.abs(dx * E[0] + dy * E[1] + dz * E[2]), c = Math.abs(dx * E[4] + dy * E[5] + dz * E[6]); if (a < -high || b > a / P[0] + high * wide || c > a / P[5] + high * tall) continue; }
      seen.push([Math.hypot(far, e.y * .8), i * SIDE - 27200, 27200 - (j + 1) * SIDE]);
    }
    seen.sort((a, b) => a[0] - b[0]); for (const [far, x, z] of seen) { let q = far < REACH[1] ? 0 : far < REACH[2] ? 1 : 2; while (q < 2 && this.nets[q].n >= MOST[q]) q++; const n = this.nets[q]; if (n.n < MOST[q]) { n.at.array[n.n * 2] = x; n.at.array[n.n++ * 2 + 1] = z; } }
    for (const n of this.nets) { n.g.instanceCount = n.n; n.mesh.visible = n.n > 0; n.at.clearUpdateRanges(); n.at.addUpdateRange(0, n.n * 2); n.at.needsUpdate = true; } this.group.visible = seen.length > 0;
    this.lamps ||= scene.children.filter(o => o.isDirectionalLight || o.isHemisphereLight); const u = this.uniforms; u.uRockSun.value.setRGB(0, 0, 0); u.uRockSky.value.setRGB(0, 0, 0); for (const l of this.lamps) if (l.visible) { const v = l.isDirectionalLight ? u.uRockSun.value : u.uRockSky.value; v.r += l.color.r * l.intensity / Math.PI; v.g += l.color.g * l.intensity / Math.PI; v.b += l.color.b * l.intensity / Math.PI; }
  }
  uniforms = { uRockSun: { value: new THREE.Color() }, uRockSky: { value: new THREE.Color() } };
}
export { AIR };
