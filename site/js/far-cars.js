// Cars seen from the air: every parked row and the traffic between them, from where the real shapes of cars.js end to about 2.5 km away (2.2 on phones).
//
// Which car stands where is what one meets close by (tools/life/far.mjs), so a row stays the same on the way down. The traffic is invented: cars stand a fixed distance apart on their lane, moved a little by chance, and the
// shader moves the whole lane along, so a frame costs no JavaScript. Three forms: a body with a cabin, a box with windows painted on, and one flat piece. The lists are put together anew when the camera has moved some way.
import * as THREE from 'three';
import { shared } from './railway.js';
import { SUNK } from './street-shapes.js';
import { drive } from './life-moves.js';
import { ALONE, BOX, BUS, CAR, CELL, COACH, FIRST, LAST, MANY, PACE, PATCH, SIDE, SLOT, SUV, TINTS, TOWN, VAN } from './far-cars-data.js';

const FILES = 6, { min, max, floor, hypot } = Math;
const LEAST = 45;   // metres: how near the cars come that nobody else draws, see ALONE
/** top, near, middle, far: how high the camera may be, and how far each form reaches, in metres. room: how many parked cars, and places in the traffic, fit in the list of each form. cells: how many squares are kept. Phones get half of it, 0.6 megabytes of lists. */
const WIDE = { top: 1900, near: 560, middle: 1250, far: 2700, room: [[2600, 1100], [9000, 5200], [22000, 18000]], cells: 14 }, SLIM = { top: 1400, near: 260, middle: 800, far: 2200, room: [[700, 400], [4000, 2400], [11000, 9000]], cells: 6 };
/** Shapes: length, width, height of the bonnet, height of the roof; then where the cabin begins and ends on the bonnet's height and on the roof's, in parts of the length. Those of a van or truck are its box. */
const SHAPES = { [CAR]: [4.75, 1.84, .98, 1.46, -.41, .21, -.26, .05], [SUV]: [4.75, 1.96, 1.10, 1.74, -.485, .23, -.42, .06], [VAN]: [5.8, 2.06, 1.30, 2.45, -.5, .33, -.495, .21], [BOX]: [7.5, 2.5, 1.95, 3.35, -.5, .20, -.5, .20], [BUS]: [12.1, 2.6, 1.25, 3.1, -.5, .5, -.495, .492] };
/** What drives by: shares in Manhattan and elsewhere, as [share, look]. */
const look = (shape, tint) => shape * MANY + tint, MIX = [[[.30, look(SUV, 9)], [.10, look(SUV, 1)], [.08, look(SUV, 0)], [.06, look(SUV, 2)], [.05, look(SUV, 3)], [.03, look(SUV, 4)], [.06, look(CAR, 1)], [.05, look(CAR, 0)], [.04, look(CAR, 3)], [.03, look(CAR, 2)], [.02, look(CAR, 6)], [.08, look(VAN, 0)], [.05, look(BOX, 0)], [.05, look(BUS, 0)]],
  [[.02, look(SUV, 9)], [.13, look(SUV, 1)], [.12, look(SUV, 0)], [.08, look(SUV, 2)], [.07, look(SUV, 3)], [.04, look(SUV, 4)], [.03, look(SUV, 6)], [.13, look(CAR, 1)], [.10, look(CAR, 0)], [.08, look(CAR, 3)], [.03, look(CAR, 5)], [.02, look(CAR, 6)], [.07, look(VAN, 0)], [.05, look(BOX, 0)], [.03, look(BUS, 0)]]];
const PICKS = 64, picks = new Float32Array(PICKS * 2); MIX.forEach((mix, k) => { let at = 0, sum = 0; for (const [share, v] of mix) { sum += share; while (at < PICKS && (at + .5) / PICKS < sum) picks[k * PICKS + at++] = v; } while (at < PICKS) picks[k * PICKS + at++] = mix[0][1]; });

const [SIDEWAYS, GLASS, ROOF, SHADE, FLAT] = [0, 1, 2, 3, 4];   // parts: painted sides and bonnet, cabin, its roof, the dark spot below, a lid with windows painted on
/** The shapes as numbers that the shader turns into places: end (-1 back, 1 front), side, ring (0 floor, 1 bonnet, 2 foot of the cabin, 3 roof), part. */
function body(form) {
  const P = [], N = [], K = [], I = [], quad = (c, n, part) => { const q = P.length / 3; for (const v of c) { P.push(...v); N.push(...n); K.push(part); } I.push(q, q + 1, q + 2, q, q + 2, q + 3); };
  const ring = r => [[1, r, 1], [1, r, -1], [-1, r, -1], [-1, r, 1]], ways = [[1, 0, 0], [0, 0, -1], [-1, 0, 0], [0, 0, 1]], skin = (a, b, part, up) => ways.forEach((n, i) => { const j = (i + 1) % 4; quad([ring(a)[i], ring(a)[j], ring(b)[j], ring(b)[i]], [n[0], up, n[2]], part); }), lid = (r, part) => quad(ring(r), [0, 1, 0], part);
  if (form < 2) lid(-1, SHADE); if (form === 0) { skin(0, 1, SIDEWAYS, 0); lid(1, SIDEWAYS); skin(2, 3, GLASS, .5); lid(3, ROOF); } else if (form === 1) { skin(0, 4, SIDEWAYS, 0); lid(4, FLAT); } else lid(5, FLAT);
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('part', new THREE.Float32BufferAttribute(K, 1)); g.setIndex(I); return g;
}

const VERTEX = `#include <common>
  attribute vec4 spot, lane; attribute float part; uniform vec4 uSize[5], uCabin[5]; uniform vec3 uTint[${MANY}]; uniform float uPick[${PICKS * 2}], uNow, uBusy, uFar, uDay; uniform vec2 uNear; varying vec3 vPaint; varying vec4 vOn; varying float vShow, vKind;
  float luck(float n) { return fract(sin(n * 12.9898) * 43758.5453); }`;
const PLACE = `vec2 at = spot.xy; float look = spot.w, one = luck(spot.x * .37 + spot.y * .73), show = 1., glide = 0.; vec2 on = vec2(cos(spot.z), -sin(spot.z)); bool goes = lane.x > 0., alone = !goes && look > ${ALONE - .5}; if (alone) look -= ${ALONE}.;
  if (goes) {   // which car this place holds just now, and where: the lane slides on, and a place that has left the stretch comes back at its beginning with the next car
    float sort = floor(lane.w / 256.), busy = mod(lane.w, 256.) / 255., slot = ${SLOT[0]}., pace = ${PACE[0].toFixed(1)}; bool coach = mod(floor(sort / ${COACH}.), 2.) > .5; if (coach) { slot = ${SLOT[2]}.; pace = ${PACE[2].toFixed(1)}; } else if (mod(sort, 2.) > .5) { slot = ${SLOT[1]}.; pace = ${PACE[1].toFixed(1)}; }
    float s = spot.w * slot + uNow * pace - lane.y, all = lane.z * slot, round_ = floor((s + slot) / all), n = spot.w - round_ * lane.z; s += (luck(n) - .5) * slot * .55 - round_ * all; one = luck(n + 31.7); show = step(0., s) * step(s, lane.x) * step(luck(n + 7.3), busy * uBusy);
    if (mod(floor(sort / ${FIRST}.), 2.) > .5) show *= smoothstep(0., 12., s); if (mod(floor(sort / ${LAST}.), 2.) > .5) show *= smoothstep(0., 12., lane.x - s); at += on * s;
    look = coach ? ${look(BUS, 0)}. : uPick[int(floor(luck(n + 3.1) * ${PICKS - .01}) + (mod(floor(sort / ${TOWN}.), 2.) > .5 ? 0. : ${PICKS}.))]; glide = 1.;
  }
  float kind = floor(look / ${MANY}. + .001); vec4 size = uSize[int(kind)], cabin = uCabin[int(kind)]; vec3 mid = vec3(at.x, 0., at.y); float away = distance(mid, cameraPosition), limit = goes ? uNear.y : alone ? ${LEAST}. : uNear.x; show *= smoothstep(limit * (goes ? .94 : .90), limit * (goes ? .99 : .98) + .01, away) * (1. - smoothstep(uFar * .8, uFar, away));
  float ring = position.y, wide = size.y * .5, x = position.x * .5, y = ring < -.5 ? .03 : ring < .5 ? .20 : ring < 2.5 ? size.z : ring < 3.5 ? size.w : ring < 4.5 ? mix(size.z, size.w, kind < 1.5 ? .45 : 1.) : size.z, dark = part == ${SHADE}. ? 1. : 0.;
  if (ring > 1.5 && ring < 2.5) { x = position.x < 0. ? cabin.x : cabin.y; wide *= .95; } else if (ring > 2.5 && ring < 3.5) { x = position.x < 0. ? cabin.z : cabin.w; wide *= kind < 1.5 ? .76 : .97; } else if (ring > 4.5) wide *= 1.12;
  vec3 own = vec3(x * size.x, y, position.z * wide); vOn = vec4(x, position.z, y / size.w, part + .5 + (goes ? 16. : 0.));
  if (dark > .5) { own.x += position.x * .55; own.z += position.z * .55; if (goes && uDay < .5) own.x += (.5 + x) * 9. + 1.5; }
  vPaint = uTint[int(mod(look + .5, ${MANY}.))]; vPaint *= vPaint * (.86 + .28 * one); vPaint = mix(vec3(dot(vPaint, vec3(.3, .6, .1))), vPaint, mod(look + .5, ${MANY}.) > 9. ? 1. : .8); if (kind > 3.5) vPaint = part == ${ROOF}. || part == ${FLAT}. ? vec3(.74, .76, .78) : vec3(.045, .11, .30); vShow = show; vKind = kind;
  vec3 objectNormal = normalize(vec3(normal.x * on.x - normal.z * on.y, normal.y, normal.x * on.y + normal.z * on.x));`;
const PAINT = `float part = mod(floor(vOn.w), 16.), night = 1. - uDay, alpha = vShow; bool goes = vOn.w > 16.; vec3 base = vPaint, glow = vec3(0.); if (alpha < .01) discard;
  vec3 pane = mix(vec3(.018, .021, .025), uHaze, .10 * uDay);
  if (part == ${SHADE}.) { vec2 e = abs(vec2(vOn.x * 2., vOn.y)); float soft = (1. - smoothstep(.72, 1., e.x)) * (1. - smoothstep(.55, 1., e.y)); base = vec3(0.); alpha *= soft * .62; if (goes && night > .5) { glow = vec3(1., .86, .62) * .34; alpha *= (.5 - vOn.x) * .8; } }
  else if (part == ${GLASS}.) { if (vKind < 1.5 || vKind > 3.5) base = pane; else if (vKind < 2.5 && vOn.x > .12) base = pane; }
  else if (part == ${FLAT}.) {   // windscreen, roof and rear window, from above
    vec4 c = uCabin[int(vKind + .5)]; float x = vOn.x, in_ = step(c.x, x) * step(x, c.y); if (vKind < 1.5) base = mix(base, mix(pane, vPaint, step(c.z, x) * step(x, c.w) * step(abs(vOn.y), .80)), in_ * step(abs(vOn.y), .93)); else if (vKind < 2.5 && x > c.w && x < c.y) base = pane; else if (vKind < 3.5 && x > c.y && x < c.y + .025) base *= .15; }
  else if (part == ${SIDEWAYS}. && vOn.z < .99) base *= mix(.32, 1., smoothstep(.10, .34, vOn.z));
  if (goes && part != ${SHADE}. && night > 0.) { if (vOn.x > .46) glow = vec3(1.9, 1.7, 1.35) * night; else if (vOn.x < -.46) glow = vec3(1.0, .05, .03) * night; }
  glow += base * vec3(1., .66, .34) * night * .11; diffuseColor = vec4(base * mix(vec3(.17, .20, .28), vec3(1.), uDay), alpha);`;

export class FarCars {
  /** @param ask loads and builds a square in the worker */
  constructor(small, ask) {
    this.small = small; this.ask = ask; this.object = new THREE.Group(); this.object.visible = false; this.cells = new Map(); this.have = null; this.changed = false; this.count = 0; this.at = null; this.size = small ? SLIM : WIDE; const { far, room } = this.size;
    const v4 = k => [CAR, SUV, VAN, BOX, BUS].map(s => new THREE.Vector4(...SHAPES[s].slice(k, k + 4))); this.uniforms = { uSize: { value: v4(0) }, uCabin: { value: v4(4) }, uTint: { value: TINTS.map(t => { const c = new THREE.Color(t).convertLinearToSRGB(); return new THREE.Vector3(c.r, c.g, c.b); }) }, uPick: { value: picks }, uNow: { value: 0 }, uBusy: { value: 1 }, uFar: { value: far }, uNear: { value: new THREE.Vector2() }, uDay: shared.uDay, uHaze: shared.uHaze };
    const m = this.material = new THREE.MeshLambertMaterial({ transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }); m.onBeforeCompile = s => {
      Object.assign(s.uniforms, this.uniforms); s.vertexShader = s.vertexShader.replace('#include <common>', VERTEX).replace('#include <beginnormal_vertex>', PLACE)
        .replace('#include <begin_vertex>', `vec3 transformed = show > .004 ? vec3(at.x + own.x * on.x - own.z * on.y, own.y - ${SUNK}, at.y + own.x * on.y + own.z * on.x) : vec3(at.x, -9., at.y);`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform float uDay; uniform vec3 uHaze; uniform vec4 uCabin[5]; varying vec3 vPaint; varying vec4 vOn; varying float vShow, vKind;`).replace('#include <color_fragment>', PAINT).replace('#include <opaque_fragment>', `if (part != ${SHADE}.) outgoingLight = mix(outgoingLight, uHaze, (part == ${GLASS}. ? .10 : .045) * uDay * max(dot(normal, vec3(viewMatrix[1])) + .25, 0.)); outgoingLight += glow;\n#include <opaque_fragment>`); };
    this.lists = [0, 1, 2].map(form => [0, 1].map(k => {
      const g = body(form), most = room[form][k], add = name => { const a = new THREE.InstancedBufferAttribute(new Float32Array(most * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); return a; }, spot = add('spot'), lane = k ? add('lane') : null; g.instanceCount = 0;
      if (!k) g.setAttribute('lane', new THREE.InstancedBufferAttribute(new Float32Array(4), 4, false, 1e6)); const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = mesh.visible = false; mesh.receiveShadow = true; mesh.renderOrder = 3.2; this.object.add(mesh); return { mesh, g, spot, lane, most, n: 0, faces: g.index.count / 3 };
    })); this.seen = new THREE.Frustum(); this.mix = new THREE.Matrix4(); this.way = new THREE.Vector3(); this.was = new THREE.Vector3(); this.still = matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  }
  /** Before each frame. `parked` and `driven`: how far from the camera the real shapes of cars.js reach, for standing and for moving cars; `pixel`: how much of the view a pixel takes; `most`: how much to draw on slow devices, 1 to 0; `cover`: what houses hide (hidden.js). Down in the street only the next kilometre counts. */
  update(camera, on, hour, parked, driven, pixel, most = 1, cover = null) {
    const p = camera.position, { top, near: NEAR, middle: MIDDLE, far: FAR, cells } = this.size; if (!this.have) return; this.object.visible = on && p.y < top; if (!this.object.visible) { this.at = null; if (this.small && p.y > 1500) this.cells.clear(); return; }
    const u = this.uniforms, up = min(1, max(0, (p.y - 20) / 130)), far = u.uFar.value = min(FAR - max(0, p.y - top + 400) * (FAR - top) / 400, 2.8 / pixel) * (.5 + .5 * most) * (.42 + .58 * up), ms = performance.now(); u.uNow.value = this.still ? 0 : Date.now() / 1000 % 3600; u.uBusy.value = drive(hour % 24); u.uNear.value.set(parked, driven);
    camera.getWorldDirection(this.was); if (this.at && !this.fresh && p.distanceTo(this.at) < 10 + 35 * up && this.was.dot(this.way) > .998 && this.fov === camera.projectionMatrix.elements[0] && Math.abs(this.reach - far) < 40) return;
    this.fresh = false; this.way.copy(this.was); (this.at ||= new THREE.Vector3()).copy(p); this.fov = camera.projectionMatrix.elements[0]; this.reach = far; const { planes } = this.seen.setFromProjectionMatrix(this.mix.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const sees = (x, z, r) => { for (let i = 0; i < 4; i++) { const { normal: n, constant } = planes[i]; if (n.x * x + n.z * z + constant < -r) return false; } return true; }, x = p.x, y = -p.z, side = v => floor(v / CELL); for (const l of this.lists.flat()) l.n = 0;
    for (let i = side(x - far); i <= side(x + far); i++) for (let j = side(y - far); j <= side(y + far); j++) {
      const k = i + '_' + j, gap = hypot(max(i * CELL - x, 0, x - (i + 1) * CELL), max(j * CELL - y, 0, y - (j + 1) * CELL), p.y); if (!this.have.has(k) || gap > far || !sees((i + .5) * CELL, -(j + .5) * CELL, CELL * .75)) continue;
      let c = this.cells.get(k); if (!c) this.cells.set(k, c = this.load(k, i, j)); c.used = ms; if (c.still) this.gather(c, i, j, p, far, up > .5 || c.alone ? NEAR * most : 0, MIDDLE * most, c.alone ? LEAST : parked, driven, sees, cover);
    }
    if (this.cells.size > cells) for (const [k, c] of this.cells) if (c.used < ms && this.cells.size > cells) this.cells.delete(k);
    this.count = this.faces = 0; for (const { mesh, g, spot, lane, n, faces } of this.lists.flat()) { mesh.visible = n > 0; g.instanceCount = n; this.count += n; this.faces += n * faces; if (n) for (const a of [spot, lane]) if (a) { a.clearUpdateRanges(); a.addUpdateRange(0, n * 4); a.needsUpdate = true; } }
  }
  /** Puts the patches of a square that are in the picture into the lists. */
  gather(c, i, j, p, far, close, middle, parked, driven, sees, cover) {
    for (let a = 0; a < SIDE; a++) for (let b = 0; b < SIDE; b++) {
      const h = a * SIDE + b, x = (i * SIDE + a + .5) * PATCH, z = -(j * SIDE + b + .5) * PATCH, d = hypot(x - p.x, z - p.z, p.y); if (d - 180 > far || cover?.box(x - PATCH / 2, -z - PATCH / 2, x + PATCH / 2, -z + PATCH / 2, 4)) continue; const form = d < close ? 0 : d < middle ? 1 : 2;
      for (const [k, from, start, wide, near] of [[0, c.still, c.parked, 180, parked], [1, c.going, c.driven, 180 + c.wide[h], driven]]) {
        const s = start[h], n = start[h + 1] - s; if (!n || d + wide < near || !sees(x, z, wide + 45 + d * .065)) continue; let l = null; for (let f = form; f < 3 && !l; f++) if (this.lists[f][k].n + n <= this.lists[f][k].most) l = this.lists[f][k]; if (!l) continue;
        if (!k) l.spot.array.set(from.subarray(s * 4, (s + n) * 4), l.n * 4); else for (let q = s * 8, o = l.n * 4, end = q + n * 8; q < end; q += 8, o += 4) for (let t = 0; t < 4; t++) { l.spot.array[o + t] = from[q + t]; l.lane.array[o + t] = from[q + 4 + t]; } l.n += n;
      }
    }
  }
  load(k, i, j) {
    const c = { used: 0 }; this.ask('far', `v/${floor(i / FILES)}_${floor(j / FILES)}.json`, { cell: k, ox: i * CELL, oy: j * CELL }).then(v => { Object.assign(c, v); c.alone = v.still?.[3] >= ALONE; this.fresh = this.changed = true; }).catch(e => { console.warn('No cars from above', e); }); return c;
  }
}
