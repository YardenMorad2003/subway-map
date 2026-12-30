// The cars and trucks on bridges and highways. Each of them is invented. In the city their number and pace follow the traffic counts (flows.json, tools/life/flows.mjs), elsewhere they are a guess.
//
// Each stretch of road is a row of a small table of places in a picture; every car has a row, a start and a speed, and the shader finds where it is, so a frame costs no JavaScript.
import * as THREE from 'three';
import { shared } from './railway.js';
import { sky } from './sky.js';
import { goes } from './picture.js';
import { keyOf, others, ROUND, shapeOf } from './cars.js';
import { art, carMaterial } from './car-paint.js'; import { drive } from './life-moves.js'; import { outside } from './suburb-trees.js';

const CLOSE = 170, FINE = 45, STRIDE = 150, ROOM = [300, 28], MARGIN = 55, MODELS = ['sedan', 'cross', 'van', 'box', 'taxi'];   // metres: nearer than this a car has its shape from car-shapes.js, first the rough one, then the plain one; how many of each model may; the lists are made anew when the camera has gone a STRIDE; MARGIN: how far beyond CLOSE and FINE a car is given its shape, so that none comes within before pick() looks again (a second at 40 metres a second, and a dozen metres of the camera's own way)
const STEPS = 64, ROWS = 512, GRID = 400, PLAIN = 600, SPECK = 1400, { max, min, hypot, floor } = Math, chance = n => { const v = Math.sin(n * 12.9898) * 43758.5453; return v - floor(v); };
const CAB = '#e0a80c', PAINT = ['#d9dadb', '#e8e8e6', '#1a1b1d', '#24262a', '#5c6166', '#8d9296', '#23344f', '#6d1f22', '#2d3b36', '#c9c4b8', CAB];   // the cab last, because it hardly ever drives outside the city, on Staten Island, in eastern Queens or the northern Bronx

const PLACE = `#include <common>\nattribute vec4 ride, look; uniform highp sampler2D uPath; uniform float uTime; varying vec3 vPaint; vec3 ahead; mat3 turned;
        vec3 place(float s) { float k = clamp(s, 0., 1.) * ${STEPS - 1}., i = min(floor(k), ${STEPS - 2}.); int r = int(ride.x + .5); return mix(texelFetch(uPath, ivec2(int(i), r), 0).xyz, texelFetch(uPath, ivec2(int(i) + 1, r), 0).xyz, k - i); }`;
const WHERE = `float whole = texelFetch(uPath, ivec2(0, int(ride.x + .5)), 0).w, s = fract(ride.y + uTime * ride.w / whole); vec3 here = place(s), a0 = place(s - 6. / whole), a1 = place(s + 6. / whole); ahead = normalize(a1 - a0); vec3 rightward = normalize(vec3(-ahead.z, 0., ahead.x)); turned = mat3(ahead, cross(rightward, ahead), rightward); float near = distance(here, cameraPosition);`, GONE = 'smoothstep(0., 8. / whole, s) * smoothstep(0., 8. / whole, 1. - s)';

/** For carMaterial(): where a car of the real shapes is, how it leans and how far its wheels have turned. The last number of its tone is 1 more if there is a plain shape for nearby, too. */
const lies = shown => ({ own: `attribute vec4 ride; attribute vec3 spin; uniform highp sampler2D uPath; uniform float uTime; vec4 spot; float rise, lean, shown, gone, steer = 0.;
    vec3 place(float s) { float k = clamp(s, 0., 1.) * ${STEPS - 1}., i = min(floor(k), ${STEPS - 2}.); int r = int(ride.x + .5); return mix(texelFetch(uPath, ivec2(int(i), r), 0).xyz, texelFetch(uPath, ivec2(int(i) + 1, r), 0).xyz, k - i); }
    vec3 rolled(vec3 p) { if (spin.y > 0.) { float a = -mod(gone, 6.2831853 * spin.y) / spin.y, c = cos(a), n = sin(a); vec2 q = p.xy - spin.xy; p.xy = spin.xy + vec2(q.x * c - q.y * n, q.x * n + q.y * c); } return p; }
    vec3 spun(vec3 v) { if (spin.y > 0.) { float a = -mod(gone, 6.2831853 * spin.y) / spin.y, c = cos(a), n = sin(a); v.xy = vec2(v.x * c - v.y * n, v.x * n + v.y * c); } return v; }`,
  go: `{ float whole = texelFetch(uPath, ivec2(0, int(ride.x + .5)), 0).w, s = fract(ride.y + uTime * ride.w / whole); vec3 here = place(s), way = place(s + 6. / whole) - place(s - 6. / whole); vec2 on = normalize(way.xz); here.xz += vec2(-on.y, on.x) * ride.z; float near = distance(here, cameraPosition);
    spot = vec4(here.xz, atan(-on.y, on.x), 0.); rise = here.y; lean = way.y / length(way.xz); gone = s * whole; shown = step(.5, ${GONE} * (${shown} ? 1. : 0.)); }`,
  more: 'vMore = vec4(mod(floor(tone.w), 256.), 0., 1., 0.); vBrake = vec2(0., 1.); vTone.a = 1.;' });
const HIGH = new THREE.Vector3(0, 1, 0);
const ROUGH = lies(`near < ${CLOSE}. && (near > ${FINE}. || fract(tone.w) < .3)`), NEARBY = lies(`near < ${FINE}.`);

/** A plain car, van and truck of a few faces, one metre long, wide and high each, stretched to size by the shader. `shade`: with a dark patch on the road, which the shader lays where the car keeps the sun off. `few`: 1 half as many faces, for far away, 2 a box, where a car covers three pixels. */
function body(shade, few) {
  const P = [], N = [], K = [], I = []; const quad = (a, b, c, d, k) => { const u = b.map((v, i) => v - a[i]), w = c.map((v, i) => v - a[i]), n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]], l = hypot(...n) || 1, q = P.length / 3; for (const p of [a, b, c, d]) { P.push(...p); N.push(...n.map(v => v / l)); K.push(k); } I.push(q, q + 1, q + 2, q, q + 2, q + 3); };
  const ring = (z, l0, l1, w) => [[l1, z, w], [l1, z, -w], [l0, z, -w], [l0, z, w]], skin = (a, b, k, front = k, back = k) => { for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; quad(a[i], a[j], b[j], b[i], i === 0 ? front : i === 2 ? back : k); } };
  if (few === 2) { const low = ring(.14, -.5, .5, .47), top = ring(.78, -.42, .36, .44); skin(low, top, 0, 4, 5); quad(...top, 0); } else {
  const r0 = ring(.14, -.5, .5, .47), r1 = ring(.40, -.5, .5, .5), r2 = ring(.58, -.49, .47, .48), r3 = ring(.60, -.40, .23, .46), r4 = ring(1, -.27, .06, .36); if (few) skin(r0, r3, 0, 4, 5); else { skin(ring(.02, -.42, .42, .44), r0, 3); skin(r0, r1, 0, 4, 5); skin(r1, r2, 0, 2, 5); quad(r2[0], r2[1], r2[2], r2[3], 0); } skin(r3, r4, 1); quad(r4[0], r4[1], r4[2], r4[3], 0); }
  if (shade) quad([.5, 0, .5], [.5, 0, -.5], [-.5, 0, -.5], [-.5, 0, .5], 6);
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('part', new THREE.Float32BufferAttribute(K, 1)); g.setIndex(I); return g;
}

export class Flow {
  constructor(small, uReal) {
    this.most = small ? 700 : 3200; this.count = 0; this.object = new THREE.Group(); this.key = ''; this.data = new Float32Array(STEPS * ROWS * 4); this.map = new THREE.DataTexture(this.data, STEPS, ROWS, THREE.RGBAFormat, THREE.FloatType); this.map.needsUpdate = true; this.time = { value: 0 }; this.shapes = [body(!small), body(false, 1), body(false, 2)]; for (const g of this.shapes) { for (const k of ['ride', 'look']) g.setAttribute(k, new THREE.InstancedBufferAttribute(new Float32Array(this.most * 4), 4)); g.instanceCount = 0; }
    const m = this.material = goes(new THREE.MeshLambertMaterial()); m.defines = { ...m.defines, SPAN: 1 }; m.onBeforeCompile = s => { Object.assign(s.uniforms, { uDay: shared.uDay, uHaze: shared.uHaze, uPath: { value: this.map }, uTime: this.time, uReal, uSunAt: { get value() { return sky.sun || HIGH; } } });
      s.vertexShader = s.vertexShader.replace('#include <common>', PLACE + '\nuniform vec3 uSunAt; uniform float uDay; attribute float part; varying float vPart; varying vec3 vSize;')
        .replace('#include <beginnormal_vertex>', `float kind = floor(look.w), long_ = kind < .5 ? 4.9 : kind < 1.5 ? 4.8 : kind < 2.5 ? 5.8 : 7.3, high = kind < .5 ? 1.45 : kind < 1.5 ? 1.7 : kind < 2.5 ? 2.5 : 3.45, wide = kind < .5 ? 1.84 : kind < 1.5 ? 1.98 : kind < 2.5 ? 2.1 : 2.55;
          ${WHERE}
          vec3 shape = position; if (kind > 1.5) { shape.x = part > .5 && part < 1.5 && shape.y > .8 ? (shape.x > 0. ? .36 : -.5) : part > .5 && part < 1.5 ? (shape.x > 0. ? .42 : -.5) : shape.y > .99 ? (shape.x > 0. ? .36 : -.5) : shape.x; shape.z = shape.y > .59 ? sign(shape.z) * .49 : shape.z; }
          vec3 objectNormal = turned * normal;`)
        .replace('#include <begin_vertex>', `vec3 off = shape * vec3(long_, high, wide); float gone = ${GONE} * (fract(look.w) > .3 && near < ${CLOSE}. ? 0. : 1.); vec3 transformed = here + turned * (off * step(.5, gone)) + rightward * ride.z; if (part > 5.5) { vec2 falls = -uSunAt.xz / max(uSunAt.y, .3) * high * .85 * uDay, l = vec2(dot(falls, ahead.xz), dot(falls, rightward.xz)), c = position.xz * vec2(long_, wide) + l * smoothstep(-.35, .35, dot(sign(position.xz) * .707, normalize(l + 1e-5))); transformed = here + rightward * ride.z + (turned * vec3(c.x, .02 + near * .0004, c.y)) * step(.5, ${GONE}); }
          vPart = part; vPaint = look.rgb; vSize = vec3(shape.x, shape.y, kind);`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uDay, uReal; uniform vec3 uHaze; varying float vPart; varying vec3 vPaint, vSize;').replace('#include <color_fragment>', `int part = int(vPart + .5); vec3 base = pow(vPaint, vec3(2.2)), glow = vec3(0.); float night = 1. - uDay;
          if (part == 6) base = vec3(.040, .043, .052); else if (part == 1) base = vSize.z > 1.5 && vSize.x < .30 ? base * .96 : mix(vec3(.022, .026, .03), uHaze, .16 * uDay); else if (part == 3) base = vec3(.012); else if (part == 4) { base = mix(base, vec3(.35), .3); glow = vec3(1.9, 1.75, 1.45) * night; } else if (part == 5) { base = mix(base, vec3(.30, .015, .012), .6); glow = vec3(1.1, .04, .03) * night; } else base *= mix(.75, 1.05, vSize.y);
          diffuseColor.rgb = base * mix(vec3(.17, .20, .28), vec3(1.), uDay);`).replace('#include <opaque_fragment>', 'outgoingLight += glow;\n#include <opaque_fragment>'); };
    const real = [0, 1].map(form => { const q = carMaterial(goes(new THREE.MeshLambertMaterial()), { uDay: shared.uDay, uHaze: shared.uHaze, uSkyTop: shared.uSkyTop, uPath: { value: this.map }, uTime: this.time }, form ? NEARBY : ROUGH), looks = q.onBeforeCompile; q.defines = { ...q.defines, SPAN: 1 }; q.customProgramCacheKey = () => 'car on a bridge' + form;
      q.onBeforeCompile = s => { looks(s); s.vertexShader = s.vertexShader.replaceAll('vec3(spot.x, 0., spot.y)', 'vec3(spot.x, rise, spot.y)').replace('vec3 transformed = turned(own)', 'vec3 transformed = shown * turned(own + vec3(0., own.x * lean, 0.))'); }; return q; });
    this.small = small; this.real = small ? [real[0]] : real; this.rest(); others.add(this);
    for (const g of this.shapes) { const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.renderOrder = -.3; this.object.add(mesh); } this.object.visible = false;
  }
  /** Give back the lists of the real shapes; they are made again when needed. */
  rest() { for (const own of this.near || []) for (const m of own) if (m) { this.object.remove(m); m.geometry.dispose(); } this.near = this.real.map(() => MODELS.map(() => null)); this.missing = false; this.key = ''; }
  /** The list of a model with its real shape: 0 the rough one, 1 the plain one. Nothing as long as the shape is being built. */
  car(form, model) {
    const own = this.near[form]; if (!own) return null; if (own[model]) return own[model]; const s = shapeOf(keyOf(MODELS[model], 2 - form), this.small); if (!s) { this.missing = true; return null; }
    art.ready(this.small); const g = new THREE.InstancedBufferGeometry(); for (const k of ['position', 'normal', 'shade', 'tint', 'art', 'spin']) g.setAttribute(k, s.attributes[k]); g.setIndex(s.index); g.boundingSphere = ROUND; for (const k of ['ride', 'tone']) g.setAttribute(k, new THREE.InstancedBufferAttribute(new Float32Array(ROOM[form] * 4), 4)); g.instanceCount = 0;
    const q = new THREE.Mesh(g, this.real[form]); q.frustumCulled = q.visible = false; q.renderOrder = -.3; this.object.add(q); return own[model] = q;   // after the lid of the cuts (cuts.js), or cars below a bridge would show on it
  }
  /** Take in flows.json. */
  learn({ count: n, data }) {
    const b = Uint8Array.from(atob(data), c => c.charCodeAt(0)), two = (o, i) => (b[o + i] | b[o + n + i] << 8) << 16 >> 16; this.counted = new Map(); this.key = '';
    for (let i = 0; i < n; i++) { const x = two(0, i), y = two(n * 2, i), k = floor(x / GRID) + '_' + floor(y / GRID); if (!this.counted.has(k)) this.counted.set(k, []); this.counted.get(k).push([x, y, b[n * 4 + i] / 128 * Math.PI, b[n * 5 + i] * 32, b[n * 6 + i] / 5]); }
  }
  /** Metres from car to car on a lane of a road at the busiest hour, and metres a second; nothing where nobody has counted. */
  load(v, r, way) {
    const p = r.path, m = floor(p.length / 6) * 3, x = v.x + p[m], y = v.y + p[m + 1], a = Math.atan2(p[m + 1] - p[m - 2], p[m] - p[m - 3]) + (way < 0 ? Math.PI : 0), u = Math.cos(a), w = Math.sin(a); let best = 420, got = null;
    for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const c of this.counted.get(floor(x / GRID + i) + '_' + floor(y / GRID + j)) || []) { const dx = c[0] - x, dy = c[1] - y, d = Math.abs(dx * u + dy * w) + 6 * Math.abs(dy * u - dx * w); if (d < best && Math.cos(c[2] - a) > .8) { best = d; got = c; } }
    return got && [max(10.5, got[4] * 3600 / got[3] * (r.way ? r.lanes : max(1, floor(r.lanes / 2)))), got[4]];
  }
  /** Take in parkways.json: only passenger cars may drive on the parkways of New York, and no trucks on the Garden State Parkway. */
  keep(lists) {
    this.closed = new Map(); this.key = ''; for (const [name, most] of [['cars', 1], ['vans', 2]]) for (const q of lists[name]) { let [x, y] = q; for (let i = 2; i < q.length; i += 2) { const dx = q[i], dy = q[i + 1], l = hypot(dx, dy) || 1, at = new Set(); for (let s = 0; s < l + 100; s += 100) { const t = min(1, s / l); at.add(floor((x + dx * t) / GRID) + '_' + floor((y + dy * t) / GRID)); } for (const k of at) { if (!this.closed.has(k)) this.closed.set(k, []); this.closed.get(k).push([x, y, dx / l, dy / l, l, most]); } x += dx; y += dy; } }
  }
  /** Which cars may drive on a road: the highest number of a model in MODELS. */
  allowed(v, r) {
    const p = r.path, m = floor(p.length / 6) * 3, x = v.x + p[m], y = v.y + p[m + 1], dx = p[m] - p[m - 3], dy = p[m + 1] - p[m - 2], l = hypot(dx, dy) || 1; let most = 3;
    for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const [ax, ay, u, w, long, only] of this.closed.get(floor(x / GRID + i) + '_' + floor(y / GRID + j)) || []) { const s = (x - ax) * u + (y - ay) * w; if (s > -20 && s < long + 20 && Math.abs((x - ax) * w - (y - ay) * u) < 28 && Math.abs(dx * u + dy * w) > .9 * l) most = min(most, only); } return most;
  }
  /** New places for the cars when other roads have come near. */
  fill(items, p) {
    const roads = []; for (const v of items) if (v.traffic && v.d < 2600) for (const r of v.traffic) { const m = floor(r.path.length / 6) * 3, d = hypot(v.x + r.path[m] - p.x, v.y + r.path[m + 1] + p.z); let long = 0; for (let i = 3; i < r.path.length; i += 3) long += hypot(r.path[i] - r.path[i - 3], r.path[i + 1] - r.path[i - 2]); if (long > 45 && d < 2600) { let by = 1e9; for (let i = 0; i < r.path.length; i += 6) by = min(by, hypot(v.x + r.path[i] - p.x, v.y + r.path[i + 1] + p.z, r.path[i + 2] - p.y)); roads.push([d, r, v, long, by]); } }
    roads.sort((a, b) => a[0] - b[0]); let n = 0, row = 0; const drawn = [0, 0, 0], cars = []; for (const [, r, v, long, by] of roads) {
      if (row > ROWS - 3 || n > this.most - 60) break; const q = r.path, N = q.length / 3, cum = [0]; for (let i = 1; i < N; i++) cum.push(cum[i - 1] + hypot(q[i * 3] - q[i * 3 - 3], q[i * 3 + 1] - q[i * 3 - 2]));
      const X = v.x + q[floor(N / 2) * 3], Y = v.y + q[floor(N / 2) * 3 + 1], away = X > 13000 || Y > 14000 || X < -7500 && Y < -9000 || outside(X, Y) ? 1 : 0; for (const way of r.way ? [r.way] : [1, -1]) {
        for (let k = 0, i = 0; k < STEPS; k++) { const s = long * k / (STEPS - 1); while (i < N - 2 && cum[i + 1] < s) i++; const t = max(0, min(1, (s - cum[i]) / (cum[i + 1] - cum[i] || 1))), at = (row * STEPS + (way > 0 ? k : STEPS - 1 - k)) * 4, o = c => q[i * 3 + c] + (q[i * 3 + 3 + c] - q[i * 3 + c]) * t; this.data[at] = v.x + o(0); this.data[at + 1] = o(2) + .04; this.data[at + 2] = -(v.y + o(1)); this.data[at + 3] = long; }
        const most = this.closed ? r.most ??= this.allowed(v, r) : 3, load = this.counted ? (r.load ||= {})[way] ??= this.load(v, r, way) || 0 : 0, lanes = r.way ? r.lanes : max(1, floor(r.lanes / 2)), w = min(3.65, (r.wide - 1) / r.lanes); for (let l = 0; l < lanes; l++) { const off = r.way ? (l - (lanes - 1) / 2) * w : (l + .5) * w, gap = (load ? load[0] * (.88 + .24 * chance(row * 3.7 + l)) : 34 + 22 * chance(row * 3.7 + l)) / this.busy, many = floor(long / gap); for (let k = 0; k < many && n < this.most; k++) { const one = chance(n * 1.37 + l), free = one < .42 ? 0 : one < .80 ? 1 : one < .92 ? 2 : 3, kind = free > most ? most > 1 ? 2 : k % 2 : free, paint = kind > 1 ? '#dcdcd8' : PAINT[floor(chance(n * 3.1) * (PAINT.length - away))], tint = new THREE.Color(paint).convertLinearToSRGB(), model = paint === CAB ? 4 : kind, few = +(by > PLAIN) + (by > SPECK), { ride, look } = this.shapes[few].attributes, o = drawn[few]++; ride.setXYZW(o, row, (k + .3 + .5 * chance(n * 7.7)) / many, off, load ? load[1] * (1.06 - .06 * l) : 15.5 - 1.5 * l); const real = by < CLOSE + STRIDE && this.car(0, model); look.setXYZW(o, tint.r, tint.g, tint.b, kind + (real ? .5 : .1)); if (real) cars.push(row, ride.getY(o), off, ride.getW(o), model, tint.r, tint.g, tint.b, floor(chance(n * 5.3) * 255), by < FINE + STRIDE ? 1 : 0);
          n++; } }
        row++;
      }
    }
    this.cars = cars; this.pick(p); this.shapes.forEach((g, k) => { g.instanceCount = drawn[k]; g.attributes.ride.needsUpdate = g.attributes.look.needsUpdate = true; }); this.count = n; this.map.needsUpdate = true;
  }
  /** Which cars have their shape now. A road that passes the camera may be kilometres long, and its cars drive on, so fill() only lists those that may (ten numbers each) and this chooses, every second or dozen metres, the ones within reach: beside the Cross Bronx Expressway that was a quarter of a million triangles for cars far down the road. */
  pick(p) {
    const c = this.cars || [], d = this.data, t = this.time.value, close = [0, 1].map(() => MODELS.map(() => 0));
    const away = (i, t) => { const row = c[i], whole = d[row * STEPS * 4 + 3], v = c[i + 1] + t * c[i + 3] / whole, k = (v - floor(v)) * (STEPS - 1), j = min(floor(k), STEPS - 2), f = k - j, a = (row * STEPS + j) * 4; return hypot(d[a] + (d[a + 4] - d[a]) * f - p.x, d[a + 1] + (d[a + 5] - d[a + 1]) * f - p.y, d[a + 2] + (d[a + 6] - d[a + 2]) * f - p.z); };   /* as WHERE in the shader, without the lane */
    for (let i = 0; i < c.length; i += 10) { const far = min(away(i, t), away(i, t + 1.2)), model = c[i + 4];   /* also where it is in a second: at the end of its road a car starts again at the beginning, which may be near */
      if (far > CLOSE + MARGIN || close[0][model] >= ROOM[0]) continue; const fine = c[i + 9] && far < FINE + MARGIN && close[1][model] < ROOM[1] && this.car(1, model);
      for (const form of fine ? [0, 1] : [0]) { const g = this.near[form][model].geometry.attributes, at = close[form][model]++; g.ride.setXYZW(at, c[i], c[i + 1], c[i + 2], c[i + 3]); g.tone.setXYZW(at, c[i + 5], c[i + 6], c[i + 7], c[i + 8] + (fine ? .5 : .1)); } }
    this.near.forEach((own, form) => own.forEach((m, k) => { if (!m) return; const g = m.geometry; g.instanceCount = close[form][k]; m.visible = close[form][k] > 0; g.attributes.ride.needsUpdate = g.attributes.tone.needsUpdate = true; })); (this.picked ||= new THREE.Vector3()).copy(p); this.next = performance.now() + 1000;
  }
  /** How busy it is changes with the hour, in steps, because each step gives all cars new places. */
  update(items, p, on, time, hour) { this.object.visible = on && this.count > 0; this.time.value = time % 3600; if (!on) return; const busy = Math.ceil(drive(hour % 24) * 5) / 5; if (busy !== this.busy) { this.busy = busy; this.key = ''; } if (this.missing && performance.now() > this.due) { this.key = ''; this.missing = false; } const key = items.reduce((a, v, i) => a + (v.traffic && v.d < 2600 ? 1 + i * 1000 : 0), 0); if (key !== this.key || !this.at || p.distanceToSquared(this.at) > STRIDE * STRIDE) { this.key = key; (this.at ||= new THREE.Vector3()).copy(p); this.due = performance.now() + 400; this.fill(items, p); this.object.visible = this.count > 0; } else if (this.picked && (performance.now() > this.next || p.distanceToSquared(this.picked) > 144)) this.pick(p); }
}
