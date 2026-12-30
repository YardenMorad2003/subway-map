// The far city, on computers: rows of low houses and clumps of trees from 4 km away to the horizon, where city.js leaves the small houses out and trees.js has no trees any more.
//
// tools/far/masses.mjs made them from the houses, trees and photos we have (site/data/x/): blocks and clumps of 12 bytes each. A block shows only its roof and the two walls that face the camera, six triangles, set up on the graphics card.
// Measured: where they stand, how high they are, the colour of roofs and crowns, in the city also of walls. Made up: walls outside the city, how high trees are, and how the colour changes from house to house along a row.
import * as THREE from 'three';
import { shared } from './railway.js';
import { ABOVE, WALLS_ABOVE } from './above.js';
import { gap } from './cull.js';
import { WIDE, opened } from './far-blocks.js';

const { floor } = Math, CELL = 2000, THIRD = CELL / 3 + .01, KINDS = ['n', 'f', 'g'], LOW = [4200, 6800, 18000], HIGH = [6000, 11000, 26000], WALLS = 3700;   // metres to a square; the three sizes of masses.mjs, and how far each goes, seen from 150 m up, where the first rows of houses hide most of what follows, and from 900 m; from WALLS on one wall instead of two
/** Whether a piece of ground can be in the picture, on hills up to 150 m above or 100 m below the place looked at. */
const sees = (planes, x0, y0, x1, y1, top) => { for (let i = 0; i < 6; i++) { const { normal: n, constant } = planes[i]; if (n.x * (n.x > 0 ? x1 : x0) + n.y * (n.y > 0 ? top + 150 : -100) - n.z * (n.z > 0 ? y0 : y1) + constant < 0) return false; } return true; };
export const BIG = 3300;   // from here on city.js leaves out small houses, and from `tall` on all but the tall ones, see cull() there

/** One roof and two walls. position: across, along and up as -1 to 1 (0 to 1 up); `side`: 0 the roof, 1 and 2 the walls that face the camera across and along; from WALLS on (`plain`) 3 instead, one wall from the left edge to the right one, as the eye sees them; and for the coarsest size (`sheet`) only that wall, 4, higher by as much as one sees of the roof above it. */
function corner(plain, sheet) {
  if (sheet) { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([1, 0, 1, 1, 0, 0, -1, 0, 0, -1, 0, 1], 3)); g.setAttribute('side', new THREE.Float32BufferAttribute([4, 4, 4, 4], 1)); g.setIndex([0, 1, 2, 0, 2, 3]); return g; }
  if (plain) { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 1, 1, -1, 1, 1, 1, 1, -1, 1, 1, 1, 0, 1, 1, 0, 0, -1, 0, 0, -1, 0, 1], 3)); g.setAttribute('side', new THREE.Float32BufferAttribute([0, 0, 0, 0, 3, 3, 3, 3], 1)); g.setIndex([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7]); return g; }
  const P = [-1, -1, 1, 1, -1, 1, 1, 1, 1, -1, 1, 1, 1, -1, 0, 1, 1, 0, 1, 1, 1, 1, -1, 1, 1, 1, 0, -1, 1, 0, -1, 1, 1, 1, 1, 1], g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('side', new THREE.Float32BufferAttribute([0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2], 1)); g.setIndex([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7, 8, 9, 10, 8, 10, 11]); return g;
}
export class FarCity {
  /** `real`: the uniforms of the photos on the ground, see earth.js. */
  constructor(base, real) {
    this.base = base; this.object = new THREE.Group(); this.files = new Map(); this.squares = { n: new Map(), f: new Map(), g: new Map() }; this.have = null; this.shapes = [corner(), corner(true), corner(true, true)]; this.waiting = 0; this.triangles = 0;
    { const m = this.material = new THREE.MeshLambertMaterial(); m.customProgramCacheKey = () => 'far city'; m.onBeforeCompile = s => {
      Object.assign(s.uniforms, { uReal: real.uReal, uDay: shared.uDay, uTone: shared.uTone });
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
        attribute vec4 place; attribute vec2 paint; attribute float side; varying vec3 vRoof, vSide; varying vec4 vSpot; varying vec3 vWall; varying float vOdd, vLid;
        vec3 unpaint(float v) { float r = floor(v / 2048.), g = floor((v - r * 2048.) / 32.); return pow(vec3(r / 31., g / 63., (v - r * 2048. - g * 32.) / 31.), vec3(2.2)); }`)
        .replace('#include <beginnormal_vertex>', `
        float half_ = mod(place.z, 256.) * .5, deep_ = floor(place.z / 256.) * .5, way_ = mod(place.w, 256.) * .012271846, high_ = floor(place.w / 256.) * .2; bool leaves = paint.y < .5;
        vec2 on_ = vec2(cos(way_), -sin(way_)), by_ = vec2(-sin(way_), -cos(way_)), mid_ = vec2(place.x, -place.y) * ${CELL / 65536}, eye_ = cameraPosition.xz - (modelMatrix * vec4(mid_.x, 0., mid_.y, 1.)).xz, to_ = vec2(dot(eye_, on_) < 0. ? -1. : 1., dot(eye_, by_) < 0. ? -1. : 1.);
        vec2 at_ = side < .5 ? position.xy : side < 1.5 ? position.xy * to_.x : side < 2.5 ? position.xy * to_.y : position.x * vec2(to_.y, -to_.x);   // turned by half a circle where the other wall faces the camera, so that it still winds the right way
        float face_ = side < 2.5 ? side : deep_ * abs(dot(eye_, on_)) > half_ * abs(dot(eye_, by_)) ? 1. : 2.; vec3 n_ = side < .5 ? vec3(0., 1., 0.) : face_ < 1.5 ? vec3(on_.x * to_.x, 0., on_.y * to_.x) : vec3(by_.x * to_.y, 0., by_.y * to_.y);
        if (leaves) { if (side > .5) n_ = normalize(n_ + vec3(0., .75, 0.)); at_ *= mix(1., .55, position.z); }   // a clump of trees is rounder
        vec3 objectNormal = n_;`)
        .replace('#include <begin_vertex>', `
        float seen_ = side > 3.5 ? 2. * (half_ * abs(dot(eye_, on_)) + deep_ * abs(dot(eye_, by_))) / max(dot(eye_, eye_), 1.) * cameraPosition.y * (leaves ? .5 : 1.) : 0.; vec2 flat_ = mid_ + on_ * at_.x * half_ + by_ * at_.y * deep_; vec3 transformed = vec3(flat_.x, position.z * (high_ + seen_), flat_.y); vLid = side > 3.5 && !leaves ? high_ : 1e3;
        vRoof = unpaint(paint.x); vSide = unpaint(paint.y); vOdd = fract(sin(dot(place.xy, vec2(.0129898, .078233))) * 43758.5453); vSpot = vec4((half_ > deep_ ? at_.x * half_ : at_.y * deep_), side < .5 ? 0. : face_ < 1.5 == (half_ > deep_) ? 1. : 2., position.z * (high_ + seen_), leaves ? 1. : 0.); vWall = (modelMatrix * vec4(transformed, 1.)).xyz;`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform float uReal, uDay; uniform vec3 uTone; varying vec3 vRoof, vSide; varying vec4 vSpot; varying vec3 vWall; varying float vOdd, vLid; ${ABOVE} ${WALLS_ABOVE}
        float lot(float n) { return fract(sin(n * 12.9898 + vOdd * 78.233) * 43758.5453); }`)
        .replace('#include <color_fragment>', `{
        bool leaves = vSpot.w > .5, top = vSpot.y < .5 || vSpot.z > vLid; float px = fwidth(vSpot.x), one = lot(floor(vSpot.x / 7.)), fine = 1. - smoothstep(3.5, 9., px); vec3 c;
        if (leaves) { c = groundAbove(vRoof, 1.) * mix(.38, .66, smoothstep(0., 9., vSpot.z)) * (.92 + .30 * vOdd); }
        else if (top) c = roofAbove(vRoof * mix(1., .70 + .62 * one, fine), .5);
        else { float floor_ = abs(fract(vSpot.z / 3.2) - .5), w = fwidth(vSpot.z / 3.2); c = wallAbove(min(vSide, vec3(.44, .41, .36)) * mix(.46, .74, smoothstep(0., 6., vSpot.z)), .5, false) * mix(1., .72 + .52 * one, fine) * mix(.80, mix(.62, 1., smoothstep(.22 - w, .22 + w, floor_)), 1. - smoothstep(.4, .9, w)); if (vSpot.y > 1.5) c *= .9; }
        diffuseColor.rgb = c * mix(vec3(.16, .19, .27), vec3(1.), uDay); }`).replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\nif (uDay < 1. && vSpot.w < .5 && vSpot.y > .5 && vSpot.z < vLid) totalEmissiveRadiance += vec3(.62, .43, .22) * (1. - uDay) * step(.80, lot(floor(vSpot.x / 7.) + 37. * floor(vSpot.z / 3.2)));   // a lit window here and there')
        .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nif (vSpot.z > vLid) normal = normalize((viewMatrix * vec4(0., 1., 0., 0.)).xyz);');
    }; }
  }
  /** From how far on only tall houses are left to city.js. */
  get tall() { return this.to[0]; }
  async start(list) { this.have = new Set(list || []); }
  /** The files around a place that are needed; what is far behind goes again. */
  ask(x, y, reach, kind, now) {
    const S = CELL * WIDE, n = Math.ceil(reach / S), cx = Math.floor(x / S), cy = Math.floor(y / S), want = []; for (let i = cx - n; i <= cx + n; i++) for (let j = cy - n; j <= cy + n; j++) { const k = `${i}_${j}${kind}`, d = gap([i * S, j * S, (i + 1) * S, (j + 1) * S], x, y); if (d < reach && this.have.has(k)) want.push([d, k, i, j]); }
    for (const [, k, i, j] of want.sort((a, b) => a[0] - b[0])) {
      let f = this.files.get(k); if (f) { f.used = now; continue; } if (this.waiting > 2) break; this.files.set(k, f = { used: now, meshes: [] }); this.waiting++;
      fetch(`${this.base}x/${k}.bin`).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return new Response(r.body.pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer(); }).then(b => { if (f.dead) return; for (const s of opened(new Uint8Array(b), i, j)) this.put(s, kind, f); this.onmore?.(); }).catch(() => setTimeout(() => this.files.delete(k), 2e4)).finally(() => this.waiting--);
    }
  }
  /** A square's blocks, sorted by the ninths of the square, so that a few ninths next to each other can be drawn alone: `from` says where each begins. */
  put({ i, j, n, high, place, paint }, kind, f) {
    const from = new Uint32Array(10), of = k => floor(place[k * 4 + 1] * CELL / 65536 / THIRD) * 3 + floor(place[k * 4] * CELL / 65536 / THIRD), next = new Uint32Array(9), at = new Uint16Array(n * 4), tint = new Uint16Array(n * 2); for (let k = 0; k < n; k++) from[of(k) + 1]++; for (let q = 0; q < 9; q++) { from[q + 1] += from[q]; next[q] = from[q]; }
    for (let k = 0; k < n; k++) { const to = next[of(k)]++; for (let q = 0; q < 4; q++) at[to * 4 + q] = place[k * 4 + q]; tint[to * 2] = paint[k * 2]; tint[to * 2 + 1] = paint[k * 2 + 1]; }
    const list = (v, size) => { const a = new THREE.InstancedInterleavedBuffer(v, size); a.onUpload(function () { this.array = new this.array.constructor(0); }); return a; }, lists = [list(at, 4), list(tint, 2)], shapes = kind === 'n' ? this.shapes.slice(0, 2) : [this.shapes[kind === 'f' ? 1 : 2]];
    const m = new THREE.Group(); m.position.set(i * CELL, 0, -j * CELL); m.visible = false; m.userData = { k: i + '_' + j, box: [i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL, high], n, from, lists, shapes, runs: [] }; m.updateMatrixWorld(); f.meshes.push(m); this.object.add(m); this.squares[kind].set(m.userData.k, m);
  }
  /** The mesh that draws a square from its ninth `q` on. */
  run(m, q) {
    const u = m.userData; if (u.runs[q]) return u.runs[q]; const forms = u.shapes.map(shape => { const g = new THREE.InstancedBufferGeometry(); for (const k of ['position', 'side']) g.setAttribute(k, shape.attributes[k]); g.setIndex(shape.index); ['place', 'paint'].forEach((k, i) => g.setAttribute(k, new THREE.InterleavedBufferAttribute(u.lists[i], 4 - i * 2, u.from[q] * (4 - i * 2)))); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(CELL / 2, 0, -CELL / 2), CELL); return g; });
    const o = u.runs[q] = new THREE.Mesh(forms[0], this.material); o.frustumCulled = o.castShadow = o.visible = false; o.renderOrder = -38; o.userData.forms = forms; m.add(o); o.updateMatrixWorld(); return o;
  }
  /** Chooses the ninths of a square to draw: not those out of the picture, nor, with `beside`, those whose houses city.js draws itself, and each as fine as its distance asks. */
  pick(m, x, y, h, planes, beside) {
    const { box: b, from, runs, shapes } = m.userData, near = this.near9 ||= new Float32Array(9), T = shapes.map(g => g.index.count / 3), F = T.length, look = d => d < WALLS ? 0 : F - 1; let whole = 0, some = 0, calls = 0, was = -1; for (const o of runs) if (o) o.visible = false;
    for (let q = 0; q < 9; q++) { const n = from[q + 1] - from[q], x0 = b[0] + q % 3 * THIRD, y0 = b[1] + floor(q / 3) * THIRD, d = Math.hypot(gap([x0, y0, x0 + THIRD, y0 + THIRD], x, y), h), form = look(d); near[q] = -1; if (!n) { near[q] = -2; continue; } whole += n * T[form]; if (beside && d < BIG || !sees(planes, x0 - 40, y0 - 40, x0 + THIRD + 40, y0 + THIRD + 40, b[4])) { was = -1; continue; } near[q] = form; some += n * T[form]; if (form !== was) calls++; was = form; }
    const all = !beside && whole - some < (calls - 1) * 1000, start = d => { let o = null, form = -1; for (let q = 0; q < 9; q++) { const f = all ? d : near[q]; if (f === -2) continue; if (f < 0) { o = null; continue; } const n = from[q + 1] - from[q]; if (!o || f !== form) { o = this.run(m, q); o.visible = true; o.geometry = o.userData.forms[f]; o.geometry.instanceCount = 0; form = f; } o.geometry.instanceCount += n; this.triangles += n * T[f]; } };
    start(look(Math.hypot(gap(b, x, y), h)));
  }
  /** Before each picture. `drawn`: what city.js draws itself of a square: 2 all its houses, 1 all in the ninths nearer than BIG, else only the large ones. */
  update(camera, planes, on, drawn) {
    const e = camera.position, x = e.x, y = -e.z; if (!(this.object.visible = on && !!this.have && e.y > 25)) { this.on = false; return; } const now = performance.now(), up = THREE.MathUtils.smoothstep(e.y, 150, 900), to = this.to = LOW.map((v, q) => v + (HIGH[q] - v) * up);
    if (!(this.last > now - 400)) { this.last = now; KINDS.forEach((kind, q) => this.ask(x, y, to[q] + 1000, kind, now)); for (const [k, f] of this.files) if (f.used < now - 2e4 && this.files.size > 40) { f.dead = true; this.files.delete(k); for (const m of f.meshes) { this.object.remove(m); this.squares[k.at(-1)].delete(m.userData.k); for (const o of m.userData.runs) if (o) for (const g of o.userData.forms) { for (const k of ['position', 'side']) g.deleteAttribute(k); g.setIndex(null); g.dispose(); } } } }
    this.triangles = 0; this.on = this.files.size > 0 && this.waiting === 0 || this.on; for (const [q, kind] of KINDS.entries()) for (const [k, m] of this.squares[kind]) { const b = m.userData.box, d = Math.hypot(gap(b, x, y), e.y); m.visible = d >= (to[q - 1] || 0) && d < to[q] && sees(planes, ...b) && drawn.get(k) !== 2; if (m.visible) this.pick(m, x, y, e.y, planes, !!drawn.get(k) && d < BIG); }
  }
}
