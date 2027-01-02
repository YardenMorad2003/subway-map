// Railways in open cuts: the Sea Beach, Brighton and Franklin lines, the Staten Island Railway, Metro-North in the Bronx, parts of the Long Island Rail Road and of Amtrak.
//
// The map's ground is a flat picture without depth, so a cut is made of four things (data/cuts.json, tools/trains/cuts.py):
//  - the trench itself, below zero: floor with ballast, ties and rails, walls or weedy slopes, a low wall along the rim, a girder bridge with its walls for every street, the wall of a tunnel's mouth;
//  - a lid: the ground beside the cut and on its bridges, drawn into the depth only, so that the ground hides what lies below it, as real ground does. It comes before the trench, the trains and all else;
//  - with hills (hills.js) the ground has a depth of its own: there the opening is marked in the picture of what lies flat, and the ground leaves these places out;
//  - network.json and rail.json hold the tracks' heights below zero, so trains and their tracks need nothing else.
// Measured: where the cuts are, how deep, how wide their floors and how far their slopes reach (see cuts.py). Made up: walls of concrete with a low wall on top (many have fences), steel girder bridges, their width,
// the mouths of tunnels, and that a cut is at least 5.2 m deep.
import * as THREE from 'three';
import { floored } from './railway.js';
import { lean } from './bytes.js';
import { pieces } from './helper.js';

const { min, max, abs, hypot, ceil } = Math;
const FLOOR = 0, WALL = 1, SLOPE = 2, BRIDGE = 3, PORTAL = 4, PARAPET = 5, PLATFORM = 6, UNDER = 7, ROAD = 8, TOP = 9, RAIL = 0, HIGHWAY = 2;
/** The kinds of face the cuts' material knows, for others that build with it (junctions.js). */
export const KINDS = { FLOOR, WALL, SLOPE, BRIDGE, PORTAL, PARAPET, PLATFORM, UNDER, ROAD, TOP };
const STONY = [[1, 0, 0, 0], [1, 0, 0, 0], [1, 0, 0, 0], [1, 0, 0, 0]];   // marks the walls of a highway: stone
const FAR = 2400, DECK = .9, RIM = 1.0, THICK = .28, LID = -.05, KEY = 'vec3(1., 0., 1.)';   // metres: beyond this the map is as flat as before; a bridge's depth; the low wall on the rim; the colour that marks an opening for hills.js

/** Up to this distance from the camera the cuts are drawn, with their own tracks; railway.js leaves its flat tracks out there. 0: no cuts are shown. */
export const reach = { value: 0 };
/** Comes true when the cuts are known: a function that says how deep a highway lies at a place of the map, in metres, or null without cuts. For the cars of bridge-traffic.js. */
/** `has(x, y)`: whether a place of the map lies in the opening of a cut, between its rims; null until the cuts are known. For things that others put on the ground there (lawns.js, things.js). `below(x, y)`: whether it lies under a raised junction or within a metre of one (junctions.js). `near(x, y)`: whether any cut is within 64 m or so. `over(x, y)`: whether a place lies between the rims of a cut, on its bridges too. */
export const opening = { has: null, below: null, near: () => false, over: () => false };
let known, live = null; export const sunk = new Promise(r => { known = r; });
/** A ramp that comes down a bank: a strip of asphalt under its cars. `pts`: [x, y, height] on the map, `wide` in metres. From bridges.js, once it has asked `sunk` for the heights. */
export function ramp(pts, wide) {
  if (!live || pts.length < 2) return; const f = new Faces(pts[0][0], pts[0][1]), h = wide / 2 + .6; let s = 0;
  const side = i => { const a = pts[max(0, i - 1)], b = pts[min(pts.length - 1, i + 1)], l = hypot(b[0] - a[0], b[1] - a[1]) || 1; return [-(b[1] - a[1]) / l * h, (b[0] - a[0]) / l * h]; };
  for (let i = 0; i + 1 < pts.length; i++) { const a = pts[i], b = pts[i + 1], [ax, ay] = side(i), [bx, by] = side(i + 1), l = hypot(b[0] - a[0], b[1] - a[1]), c = [0, wide, 0, 0];
    f.face([[a[0] + ax, a[1] + ay, a[2] + .07], [b[0] + bx, b[1] + by, b[2] + .07], [b[0] - bx, b[1] - by, b[2] + .07], [a[0] - ax, a[1] - ay, a[2] + .07]], [0, 0, 1], [[h, s], [h, s + l], [-h, s + l], [-h, s]], ROAD, 1, [c, c, c, c]); s += l; }
  const g = f.geometry(), m = new THREE.Mesh(g, live.material); m.position.set(pts[0][0], 0, -pts[0][1]); g.computeBoundingSphere(); m.receiveShadow = !live.small; m.matrixAutoUpdate = false; m.updateMatrix(); live.object.add(m);
}

/** The carriageways of a sunken highway, measured every 20 m: six numbers each time, of two carriageways the place, the width and the lanes. Now and then a ramp comes closer than the other carriageway, or the measuring misses one;
 *  up to 320 m of that is filled with what lies before and after, or the painted lines would run across the road. */
export function steady(lanes) {
  const out = lanes.slice(), n = lanes.length / 6, good = i => lanes[i * 6 + 2] > 1 && lanes[i * 6 + 5] > 1; let last = -1;
  for (let i = 0; i < n; i++) { if (!good(i)) continue;
    if (last >= 0 && i - last > 1 && i - last <= 16 && abs(lanes[last * 6 + 3] - lanes[i * 6 + 3]) < 80 && abs(lanes[last * 6] - lanes[i * 6]) < 80) for (let j = last + 1; j < i; j++) for (let k = 0; k < 6; k++) { const a = lanes[last * 6 + k], b = lanes[i * 6 + k]; out[j * 6 + k] = k % 3 === 2 ? a : a + (b - a) * (j - last) / (i - last); }
    last = i; }
  return out;
}
/** Whether lines may run on from one place to the next, or have to start anew there. */
const alike = (a, b) => a.n === b.n && [0, 1, 2, 3].every(k => abs(a.c[k] - b.c[k]) < 3);

/** One cut: its line and what was measured every 20 m. */
class Run {
  constructor([half, v, bridges, ends, kind = RAIL, lanes = null]) {
    this.half = half; this.ends = ends; this.kind = kind; const n = this.n = v.length / 9; this.p = []; this.cum = [0];
    if (lanes) lanes = steady(lanes);
    for (let i = 0; i < n; i++) { const o = i * 9; this.p.push({ c: lanes ? [0, 1, 3, 4].map(k => lanes[i * 6 + k] / 10) : [0, 0, 0, 0], n: lanes ? lanes[i * 6 + 2] + 10 * lanes[i * 6 + 5] : 0, x: v[o] / 10, y: v[o + 1] / 10, d: v[o + 2] / 10, fl: v[o + 3] / 10, tl: v[o + 4] / 10, fr: v[o + 5] / 10, tr: v[o + 6] / 10, ll: v[o + 7], lr: v[o + 8] }); if (i) this.cum.push(this.cum[i - 1] + hypot(this.p[i].x - this.p[i - 1].x, this.p[i].y - this.p[i - 1].y)); }
    if (lanes) for (const [f, t, q] of [['fl', 'tl', 1], ['fr', 'tr', -1]]) for (const way of [1, -1]) for (let i = way > 0 ? 1 : n - 2; i >= 0 && i < n; i += way) {   // a floor that is suddenly twice as wide, where a ramp joins, made a wedge of its wall: it widens by 6 m every 20 m, but never leaves out a lane
      const p = this.p[i], [a, w, b, v] = p.c, most = max(this.p[i - way][f] + 6, w ? q * a + w / 2 + .9 : 0, v ? q * b + v / 2 + .9 : 0), less = p[f] - most; if (less > 0) { p[f] = most; if (p[t]) p[t] -= less; } if (p[t] && this.p[i - way][t]) p[t] = min(p[t], p[f] + this.p[i - way][t] - this.p[i - way][f] + 4);   // and a wall turns into a bank bit by bit
    }
    this.length = this.cum[n - 1]; this.bridges = []; for (let k = 0; k < bridges.length; k += 3) this.bridges.push([max(.5, bridges[k] - bridges[k + 1]), min(this.length - .5, bridges[k] + bridges[k + 1]), bridges[k + 2]]);
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const p of this.p) { x0 = min(x0, p.x); y0 = min(y0, p.y); x1 = max(x1, p.x); y1 = max(y1, p.y); } this.x = (x0 + x1) / 2; this.y = (y0 + y1) / 2; this.r = hypot(x1 - x0, y1 - y0) / 2 + 60;
  }
  /** The middle of the tracks s metres along; runs straight on beyond both ends. */
  at(s) {
    let i = 0; while (i < this.n - 2 && this.cum[i + 1] <= s) i++; const a = this.p[i], b = this.p[i + 1], L = this.cum[i + 1] - this.cum[i] || 1, t = (s - this.cum[i]) / L, c = max(0, min(1, t)), mix = k => a[k] + (b[k] - a[k]) * c, tx = (b.x - a.x) / L, ty = (b.y - a.y) / L;
    return { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t, tx, ty, c: a.n === b.n ? a.c.map((v, k) => v + (b.c[k] - v) * c) : c < .5 ? a.c : b.c, n: c < .5 ? a.n : b.n, d: mix('d'), fl: mix('fl'), fr: mix('fr'), tl: a.tl && b.tl ? mix('tl') : 0, tr: a.tr && b.tr ? mix('tr') : 0, ll: min(a.ll, b.ll), lr: min(a.lr, b.lr) };
  }
  /** Of that only the place and the way it runs. */
  line(s) { let i = 0; while (i < this.n - 2 && this.cum[i + 1] <= s) i++; const a = this.p[i], b = this.p[i + 1], L = this.cum[i + 1] - this.cum[i] || 1, t = (s - this.cum[i]) / L; return { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t, tx: (b.x - a.x) / L, ty: (b.y - a.y) / L }; }
  /** Where the cut is cut across: every 20 m, and along both edges of each bridge, which lie askew as their street does. */
  sections() {
    const out = [], reach = this.p.reduce((m, p) => max(m, p.tl, p.tr, p.fl, p.fr), 0) + 1;
    for (let i = 0; i < this.n; i++) { const s = this.cum[i]; if (!this.bridges.some(([a, b, k]) => s > a - 3 - abs(k) * reach && s < b + 3 + abs(k) * reach)) out.push({ s, k: 0 }); }
    if (!out.length || out[0].s > 0) out.push({ s: 0, k: 0 }); if (out.every(v => v.s < this.length)) out.push({ s: this.length, k: 0 });
    for (const [a, b, k] of this.bridges) out.push({ s: a, k, covered: true }, { s: b, k });
    return out.sort((a, b) => a.s - b.s);
  }
}

/** The ground beside one cut (its lid) must not lie over the opening of another: it ends a little before that. `beyond`: how far it goes on past both ends of a cut. */
export function* trim(runs) {
  const CELL = 260, grid = new Map(), key = (x, y) => Math.floor(x / CELL) * 4096 + Math.floor(y / CELL); for (const r of runs) { r.beyond = [250, 250]; for (const p of r.p) { if (p.d < .3) continue; const k = key(p.x, p.y); if (!grid.has(k)) grid.set(k, []); grid.get(k).push([r, p, max(p.tl || p.fl, p.tr || p.fr) + 3]); } }
  let steps = 0; for (const r of runs) for (let i = 0; i < r.n; i++) { if (!(++steps & 127)) yield; const p = r.p[i], a = r.p[max(0, i - 1)], b = r.p[min(r.n - 1, i + 1)], l = hypot(b.x - a.x, b.y - a.y) || 1, tx = (b.x - a.x) / l, ty = (b.y - a.y) / l, L = p.tl || p.fl, R = p.tr || p.fr;
    for (let u = -1; u < 2; u++) for (let v = -1; v < 2; v++) for (const [q, o, wide] of grid.get(key(p.x + u * CELL, p.y + v * CELL)) || []) { if (q === r) continue;
      const along = (o.x - p.x) * tx + (o.y - p.y) * ty, off = -(o.x - p.x) * ty + (o.y - p.y) * tx; if (abs(along) < 22) { if (off > L) p.ll = min(p.ll, max(0, off - wide - L)); else if (-off > R) p.lr = min(p.lr, max(0, -off - wide - R)); }
      for (const [k, at, ahead] of [[0, 0, -along], [1, r.n - 1, along]]) if (i === at && ahead > 0 && off < L + p.ll + wide && -off < R + p.lr + wide) r.beyond[k] = min(r.beyond[k], max(0, ahead - wide - 10)); } }
}

/** Collects faces of four corners. */
export class Faces {
  constructor(ox, oy) { this.ox = ox; this.oy = oy; this.p = []; this.n = []; this.a = []; this.r = []; this.i = []; }
  /** Corners in turn: [x, y, height]. `to`: about where it faces, [x, y, up]. at: two numbers for each corner; kind and w as in the shader. */
  face(q, to, at, kind, w = 0, road = null) {
    const a = q[0], b = q[1], c = q[2], far = q[3]; let ux = b[0] - a[0], uy = b[2] - a[2], uz = a[1] - b[1], vx = c[0] - a[0], vy = c[2] - a[2], vz = a[1] - c[1];
    if (far && hypot(ux, uy, uz) < 1e-4) { ux = vx; uy = vy; uz = vz; vx = far[0] - a[0]; vy = far[2] - a[2]; vz = a[1] - far[1]; }
    let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const l = hypot(nx, ny, nz); if (!l) return; nx /= l; ny /= l; nz /= l; const out = nx * to[0] + ny * to[2] - nz * to[1] >= 0, k = this.p.length / 3; if (!out) { nx = -nx; ny = -ny; nz = -nz; }
    for (let j = 0; j < q.length; j++) { const v = q[j], c = road?.[j]; this.p.push(v[0] - this.ox, v[2], -(v[1] - this.oy)); this.n.push(nx, ny, nz); this.a.push(at[j][0], at[j][1], kind, w); this.r.push(c ? c[0] : 0, c ? c[1] : 0, c ? c[2] : 0, c ? c[3] : 0); }
    if (out) this.i.push(k, k + 1, k + 2, k, k + 2, k + 3); else this.i.push(k, k + 2, k + 1, k, k + 3, k + 2);
  }
  geometry(plain = false) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(Float32Array.from(this.p), 3)); if (!plain) { g.setAttribute('normal', new THREE.BufferAttribute(Int8Array.from(this.n, v => Math.round(v * 127)), 3, true)); g.setAttribute('at', new THREE.BufferAttribute(Float32Array.from(this.a), 4)); g.setAttribute('road', new THREE.BufferAttribute(Float32Array.from(this.r), 4)); }
    g.setIndex(new THREE.BufferAttribute(this.p.length / 3 > 65535 ? Uint32Array.from(this.i) : Uint16Array.from(this.i), 1)); g.computeBoundingSphere(); return lean(g);   // the lists go back as soon as the graphics card has them
  }
}

const NOISE = `float chance(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  float cloud(vec2 p) { vec2 i = floor(p), f = p - i; f *= f * (3. - 2. * f); return mix(mix(chance(i), chance(i + vec2(1., 0.)), f.x), mix(chance(i + vec2(0., 1.)), chance(i + vec2(1.)), f.x), f.y); }
  float line(float x, float wide, float aa) { return 1. - smoothstep(wide, wide + aa, abs(x)); }`;

export class Cuts {
  constructor(shared, small = false) {
    this.small = small; this.object = new THREE.Group(); this.object.visible = false; this.runs = []; this.far = reach;
    const m = this.material = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide }), uniforms = { uDay: shared.uDay, uCutFar: this.far };
    m.onBeforeCompile = s => { Object.assign(s.uniforms, uniforms);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 at, road; varying vec4 vAt, vRoad; varying vec3 vPlace;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvAt = at; vRoad = road; vPlace = (modelMatrix * vec4(position, 1.)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform float uDay, uCutFar; varying vec4 vAt, vRoad; varying vec3 vPlace;\n${NOISE}`).replace('#include <color_fragment>', `
        if (distance(vPlace, cameraPosition) > uCutFar) discard;
        int kind = int(vAt.z + .5); vec2 q = vAt.xy, fw = fwidth(q); float a = max(max(fw.x, fw.y), .002), near = 1. - smoothstep(.05, .3, a), grime = cloud(vec2(vPlace.x + vPlace.z, vPlace.y * 2.) * .45), grain = mix(.5, chance(floor(vPlace.xz * 14.) + floor(vPlace.y * 14.)), 1. - smoothstep(.03, .12, a)); vec3 base = vec3(.5);
        if (kind == ${FLOOR}) {   // q: metres to the left of the line, metres along it. w: half the width of the tracks
          float patch_ = cloud(vPlace.xz * .21), x = abs(q.x), t = vAt.w > 6. ? (x < 4. ? 2. : 6.) : 2., u = abs(x - t), on = step(x, vAt.w + .2);
          base = mix(vec3(.175, .165, .15), vec3(.245, .23, .205), patch_) * (.78 + .44 * grain);   // ballast
          base = mix(base, vec3(.13, .115, .10), .55 * line(u, .9, .5) * on);   // darker between the rails, from brake dust and oil
          float tie = step(fract(q.y / .6), .4) * line(u, 1.28, a) * on * (1. - smoothstep(.12, .45, fw.y)); base = mix(base, vec3(.115, .095, .075) * (.8 + .4 * chance(vec2(floor(q.y / .6), t))), tie * .9);
          base = mix(base, vec3(.14, .12, .10), .35 * line(u, 1.28, .3) * on * smoothstep(.12, .45, fw.y));
          float rail = line(u - .7525, .05, a) * on * min(1., .07 / max(fw.x, .07) + .25); base = mix(base, vec3(.40, .39, .37), rail);
          float third = line(x - (t > 4. || vAt.w < 6. ? t + 1.46 : t - 1.46), .12, a) * on * min(1., .12 / max(fw.x, .12) + .2); base = mix(base, vec3(.26, .21, .15), third * .85);
          float weeds = smoothstep(.62, .8, cloud(vPlace.xz * .37 + 7.)) * smoothstep(vAt.w + .6, vAt.w + 2.2, x); base = mix(base, vec3(.13, .17, .08) * (.7 + .6 * grain), weeds * .8);   // beside the tracks
        } else if (kind == ${WALL} || kind == ${PARAPET} || kind == ${PORTAL} || kind == ${UNDER}) {   // q: metres along, metres above the floor. w: the wall's height
          float streak = cloud(vec2(q.x * 1.6, q.y * .2 + 3.)), damp = cloud(vec2(q.x * .13, 9.));
          base = vec3(.42, .405, .375) * (.80 + .28 * grime) * (.92 + .16 * grain); base *= 1. - .28 * smoothstep(.5, .95, streak) * near;
          if (kind == ${WALL} && vRoad.x > .5) {   // a highway's wall: courses of rough grey stone, as along the parkways and the expressways of the 1940s and 50s (made up for all of them)
            float row = floor(q.y / .46), u = q.x / .92 + mod(row, 2.) * .5 + fract(sin(row * 12.9898) * 43758.5) * .3, block = fract(sin(dot(vec2(floor(u), row), vec2(127.1, 311.7))) * 43758.5);
            vec2 in_ = vec2(fract(u) * .92, mod(q.y, .46)); float joint = min(min(in_.x, .92 - in_.x), min(in_.y, .46 - in_.y));
            base = mix(vec3(.30, .29, .27), vec3(.44, .41, .37), mix(block, .5, smoothstep(.06, .22, a))) * (.85 + .3 * grain) * mix(.55, 1., min(1., smoothstep(.0, .035, joint) + smoothstep(.03, .14, a)));   // from far off single stones would flicker and make patterns
            base = mix(base, vec3(.20, .22, .16), smoothstep(1.4 + damp, .1, q.y) * .45);
          } else if (kind == ${WALL}) { base *= 1. - .30 * line(mod(q.x, 6.) - 3., .012, a) * step(a, .1); base = mix(base, vec3(.22, .24, .17), smoothstep(1.6 + damp, .1, q.y) * .5); base = mix(base, vec3(.30, .26, .21), .35 * smoothstep(vAt.w - .5 - damp, vAt.w, q.y)); }   // joints, the damp green foot, rust from the rim
          if (kind == ${PARAPET}) base *= 1.06 - .2 * line(mod(q.x, 3.) - 1.5, .012, a) * step(a, .1);
          if (kind == ${UNDER}) base *= .5;
          if (kind == ${PORTAL}) { float t = vAt.w > 6. ? (abs(q.x) < 4. ? 2. : 6.) : 2., u = abs(abs(q.x) - t), arch = 4.6 - 1.1 * smoothstep(1.0, 2.1, u) * smoothstep(1.0, 2.1, u); if (vAt.w < 0.) { u = min(vRoad.y > .5 ? abs(q.x - vRoad.x) - vRoad.y * .5 + 1.3 : 9., vRoad.w > .5 ? abs(q.x - vRoad.z) - vRoad.w * .5 + 1.3 : 9.); arch = 4.7; } base = mix(vec3(.012, .012, .014), base, smoothstep(0., .12, max(u - 2.1, q.y - arch))); base *= 1. - .25 * line(q.y - 5., .05, a); }
        } else if (kind == ${SLOPE}) {   // weeds, earth and rubbish on a bank
          float g = cloud(vPlace.xz * .33), fine = cloud(vPlace.xz * 2.3 + vPlace.y);
          base = mix(vec3(.12, .17, .07), vec3(.20, .23, .11), g) * (.7 + .6 * fine * near + .3 * (1. - near)); base = mix(base, vec3(.23, .2, .15), smoothstep(.6, .85, cloud(vPlace.xz * .12 + 3.)) * .7); base *= (.9 + .2 * grain) * mix(.42, .74, smoothstep(.30, .68, cloud(q * vec2(.45, .6) + 7.) * .6 + cloud(q * vec2(.13, .3) + 2.) * .4));   // brush and tall weeds that shade each other: a bank lies square to the sun and would glow beside the level lawns
        } else if (kind == ${BRIDGE}) {   // q: metres along the bridge, metres above the girder's foot
          float up = step(${DECK.toFixed(2)}, q.y), rib = line(mod(q.x, 1.6) - .8, .035, a) * step(a, .08), flange = max(line(q.y - .04, .04, a), line(q.y - ${(DECK - .04).toFixed(2)}, .04, a));
          vec3 steel = vec3(.19, .24, .22) * (.75 + .35 * grime); steel *= 1. + .25 * rib * near - .18 * flange; steel = mix(steel, vec3(.30, .15, .08), smoothstep(.7, .95, cloud(vec2(q.x * 2.3, q.y * .7))) * .5);
          vec3 stone = vec3(.42, .405, .375) * (.82 + .26 * grime) * (1. - .2 * line(mod(q.x, 3.) - 1.5, .012, a) * step(a, .1)); base = mix(steel, stone, up);
        } else if (kind == ${ROAD}) {   // q: metres to the left of the line, metres along it. vRoad: where its two carriageways lie and how wide they are; w: their lanes, the second times ten
          float wear = cloud(vPlace.xz * .16), fine = cloud(vPlace.xz * 1.9), lanes2 = floor(vAt.w / 10. + .01), lanes1 = vAt.w - lanes2 * 10.; base = mix(vec3(.104, .106, .11), vec3(.15, .15, .147), wear) * (.82 + .36 * grain) * (.9 + .2 * fine);
          float both = step(.5, vRoad.w), mid = (vRoad.x + vRoad.z) * .5; vec3 white = vec3(.62, .62, .58), yellow = vec3(.62, .46, .07); float seen = 1. - smoothstep(.5, 1.6, fw.x);
          for (int k = 0; k < 2; k++) { float o = k == 0 ? vRoad.x : vRoad.z, w = k == 0 ? vRoad.y : vRoad.w, n = max(1., k == 0 ? lanes1 : lanes2); if (w < .5) continue; float lane = min(3.65, (w - 1.) / n), e = n * lane * .5, u = q.x - o, inner = both > .5 ? sign(mid - o) : 1.;
            base = mix(base, base * .8, (1. - smoothstep(.2, .7, abs(abs(mod(u + e, lane) - lane * .5) - lane * .26))) * step(abs(u), e) * .5);   // darker where the wheels run
            if (abs(u) > e + .12) base = mix(base, vec3(.13, .13, .128) * (.85 + .3 * grain), .7 * (1. - smoothstep(e + 3.2, e + 3.6, abs(u))));   // the shoulder: paler, less worn
            base *= 1. - .22 * line(mod(q.y, 14.) - 7., .03, fw.y) * step(abs(u), e + 3.4) * (1. - smoothstep(.15, .6, fw.y));   // joints across the road
            base = mix(base, base * .62, (1. - smoothstep(.0, .5, abs(u - (mod(floor(q.y / 37.), 3.) - 1.) * lane * .5))) * step(abs(u), e) * step(.82, fract(sin(floor(q.y / 37.) * 91.7 + o) * 43758.5)) * smoothstep(0., 3., mod(q.y, 37.)) * (1. - smoothstep(9., 16., mod(q.y, 37.))) * .6);   // a patch of new asphalt now and then
            base = mix(base, white, line(u + inner * e, .07, a) * seen * .9); base = mix(base, yellow, line(u - inner * e, .07, a) * seen * .9);
            float dash = step(mod(q.y, 12.), 3.) * (1. - smoothstep(1.5, 4., fw.y)) + .3 * smoothstep(1.5, 4., fw.y); if (abs(u) < e - .5) base = mix(base, white, line(mod(u + e + lane * .5, lane) - lane * .5, .06, a) * dash * seen * .9); }
        } else if (kind == ${TOP}) {   // a street on a bridge. q: metres along the street, metres across it; w: its width
          float wear = cloud(vPlace.xz * .2), fine = cloud(vPlace.xz * 2.1), walk = min(2.8, vAt.w * .2), edge = min(q.y, vAt.w - q.y);
          base = mix(vec3(.105, .107, .11), vec3(.15, .15, .147), wear) * (.85 + .3 * grain) * (.92 + .16 * fine);
          if (vAt.w > 11. && vAt.w < 40.) base = mix(base, vec3(.62, .46, .07), max(line(q.y - vAt.w * .5 - .14, .05, a), line(q.y - vAt.w * .5 + .14, .05, a)) * (1. - smoothstep(.5, 1.6, fw.y)) * .85);
          if (edge < walk) { base = vec3(.50, .49, .46) * (.9 + .2 * grain) * (1. - .25 * line(mod(q.x, 1.5) - .75, .012, a) * step(a, .1)); if (edge > walk - .18) base = vec3(.42, .42, .40); }
        } else if (kind == ${PLATFORM}) {   // q: metres along, metres across from the edge. w: 1 the top, 0 its side
          base = vec3(.36, .35, .33) * (.84 + .22 * grime); if (vAt.w > .5) { base = mix(base, vec3(.62, .48, .10), line(q.y - .38, .22, a)); base *= 1. - .25 * line(mod(q.x, 1.8) - .9, .01, a) * step(a, .08); } else base *= .7;
        }
        base *= mix(vec3(.065, .075, .105), vec3(1.), uDay * uDay); diffuseColor.rgb = base;   // at night the cut is the darkest place in the street`); };
    this.lidMaterial = new THREE.ShaderMaterial({ colorWrite: false, side: THREE.DoubleSide, uniforms: { uCutFar: this.far }, vertexShader: 'varying vec3 vPlace; void main() { vPlace = (modelMatrix * vec4(position, 1.)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vPlace, 1.); }', fragmentShader: 'uniform float uCutFar; varying vec3 vPlace; void main() { if (distance(vPlace, cameraPosition) > uCutFar) discard; gl_FragColor = vec4(0.); }' });
    this.topMaterial = new THREE.MeshLambertMaterial(); this.topMaterial.onBeforeCompile = m.onBeforeCompile; this.topMaterial.customProgramCacheKey = () => 'cut-top'; floored(this.topMaterial);   // the street on a bridge is a flat thing like the streets beside it: with hills it goes into their picture and bends with the ground
    this.holeMaterial = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, side: THREE.DoubleSide, uniforms: { uCutFar: this.far }, vertexShader: this.lidMaterial.vertexShader, fragmentShader: `uniform float uCutFar; varying vec3 vPlace; void main() { if (distance(vPlace, cameraPosition) > uCutFar) discard; gl_FragColor = vec4(${KEY}, 0.); }` }); this.holeMaterial.flat = true;
  }
  /** Without the file nobody has to wait for it. */
  none() { known(null); }
  /** In pieces of a few milliseconds, so that the page does not stand still while it opens. */
  async build(data, net) {
    const rest = pieces(), long = new Map(); for (const p of net?.patterns || []) for (const i of p.stops) long.set(i, max(long.get(i) || 0, p.length)); this.stations = (net?.stations || []).filter(s => s.h < -1 && s.name !== '~edge').map(s => [s.x, s.y, min(210, (long.get(s.i) || 150) + 4)]);
    for (const raw of data.runs) this.runs.push(new Run(raw)); for (const _ of trim(this.runs)) await rest(); if (!this.small) for (const r of this.runs) { this.make(r); await rest(); }
    this.tell(); return this;
  }
  /** The shapes of one cut. On phones only once it comes near, see update(): all of the region's at once left 100 MB lying about while the map opened. */
  make(r) {
      const f = new Faces(r.x, r.y), lid = new Faces(r.x, r.y), hole = new Faces(r.x, r.y), top = new Faces(r.x, r.y), S = r.sections(), up = [0, 0, 1], down = [0, 0, -1];
      const cross = S.map(({ s, k }) => { const c = r.at(s), way = (off, shift = 0) => { const d = k * off + shift, e = d ? r.line(s + d) : c; return [e.x - e.ty * off, e.y + e.tx * off]; }; let spot = (off, h, shift = 0) => [...way(off, shift), h];
        if (k) { const l = c.tl || c.fl, w = l + (c.tr || c.fr), a = way(l), b = way(l - w), ux = (a[0] - b[0]) / w, uy = (a[1] - b[1]) / w; spot = (off, h, shift = 0) => [a[0] + ux * (off - l) + c.tx * shift, a[1] + uy * (off - l) + c.ty * shift, h]; }   // a street is straight also where the cut bends below it
        return { ...c, s, k, spot, left: [-c.ty, c.tx, 0], right: [c.ty, -c.tx, 0], on: [c.tx, c.ty, 0], back: [-c.tx, -c.ty, 0], L: c.tl || c.fl, R: c.tr || c.fr }; });
      for (let i = 0; i + 1 < S.length; i++) {
        const A = cross[i], B = cross[i + 1], covered = !!S[i].covered, s0 = A.s, s1 = B.s, quad = (to, kind, w, ...c) => f.face(c.map(([e, off, h]) => e.spot(off, h)), to, c.map(v => v[3]), kind, w, r.kind === HIGHWAY ? STONY : null);
        if (r.kind === HIGHWAY) { f.face([A.spot(A.fl, -A.d), B.spot(B.fl, -B.d), B.spot(-B.fr, -B.d), A.spot(-A.fr, -A.d)], up, [[A.fl, s0], [B.fl, s1], [-B.fr, s1], [-A.fr, s0]], ROAD, A.n, alike(A, B) ? [A.c, B.c, B.c, A.c] : [A.c, A.c, A.c, A.c]);
          if (A.c[3] && alike(A, B) && abs(A.c[0] - A.c[2]) > A.c[1] / 2 + A.c[3] / 2 + .2) { const ma = (A.c[0] + A.c[2]) / 2, mb = (B.c[0] + B.c[2]) / 2, H = .82; for (const [q, to] of [[1, A.left], [-1, A.right]]) quad(to, PARAPET, H, [A, ma + q * .3, -A.d, [s0, 0]], [B, mb + q * .3, -B.d, [s1, 0]], [B, mb + q * .1, -B.d + H, [s1, H]], [A, ma + q * .1, -A.d + H, [s0, H]]); quad(up, PARAPET, H, [A, ma + .1, -A.d + H, [s0, H]], [B, mb + .1, -B.d + H, [s1, H]], [B, mb - .1, -B.d + H, [s1, H]], [A, ma - .1, -A.d + H, [s0, H]]); }   // the barrier between the carriageways
        } else quad(up, FLOOR, r.half, [A, A.fl, -A.d, [A.fl, s0]], [B, B.fl, -B.d, [B.fl, s1]], [B, -B.fr, -B.d, [-B.fr, s1]], [A, -A.fr, -A.d, [-A.fr, s0]]);
        for (const [q, fl, tl, to] of [[1, 'fl', 'tl', A.right], [-1, 'fr', 'tr', A.left]]) {
          if (!(A[tl] && B[tl])) continue; const run = (A[tl] - A[fl] + B[tl] - B[fl]) / 2, slope = run > (r.kind === HIGHWAY ? max(2.2, 1.5 * (A.d + B.d) / 2) : 2.2), lean = [to[0], to[1], .6];
          quad(lean, covered ? UNDER : slope ? SLOPE : WALL, (A.d + B.d) / 2, [A, q * A[fl], -A.d, [s0, 0]], [B, q * B[fl], -B.d, [s1, 0]], [B, q * B[tl], 0, [s1, B.d]], [A, q * A[tl], 0, [s0, A.d]]);
          if (covered) continue;
          if (!slope && min(A.d, B.d) > 1.2) {   // the low wall on the rim
            quad(to, PARAPET, RIM, [A, q * A[tl], 0, [s0, 0]], [B, q * B[tl], 0, [s1, 0]], [B, q * B[tl], RIM, [s1, RIM]], [A, q * A[tl], RIM, [s0, RIM]]); quad(up, PARAPET, RIM, [A, q * A[tl], RIM, [s0, RIM]], [B, q * B[tl], RIM, [s1, RIM]], [B, q * (B[tl] + THICK), RIM, [s1, RIM + THICK]], [A, q * (A[tl] + THICK), RIM, [s0, RIM + THICK]]);
            quad([-to[0], -to[1], 0], PARAPET, RIM, [A, q * (A[tl] + THICK), 0, [s0, 0]], [B, q * (B[tl] + THICK), 0, [s1, 0]], [B, q * (B[tl] + THICK), RIM, [s1, RIM]], [A, q * (A[tl] + THICK), RIM, [s0, RIM]]);
          }
        }
        const lidded = (a, b, c, d) => lid.face([A.spot(a, LID), B.spot(b, LID), B.spot(c, LID), A.spot(d, LID)], up, [[0, 0], [0, 0], [0, 0], [0, 0]], 0);
        if (covered) {
          lidded(A.L + A.ll, B.L + B.ll, -B.R - B.lr, -A.R - A.lr);
          if (r.kind === HIGHWAY && s1 - s0 <= 130) top.face([A.spot(A.L, 0), B.spot(B.L, 0), B.spot(-B.R, 0), A.spot(-A.R, 0)], up, [[A.L, 0], [B.L, s1 - s0], [-B.R, s1 - s0], [-A.R, 0]], TOP, s1 - s0);   // the ground's picture shows the highway here as it lay before: a street of our own on the bridge
          quad(down, UNDER, 0, [A, A.L, -DECK, [0, 0]], [B, B.L, -DECK, [0, 0]], [B, -B.R, -DECK, [0, 0]], [A, -A.R, -DECK, [0, 0]]);
          for (const [E, out, inn, shift] of [[A, A.back, A.on, THICK], [B, B.on, B.back, -THICK]]) {   // girder and wall along both edges of the bridge
            const l = E.L + THICK, rr = -E.R - THICK, wide = l - rr, at = (off, h, shift = 0) => E.spot(off, h, shift), top = RIM + .1;
            f.face([at(l, -DECK), at(rr, -DECK), at(rr, top), at(l, top)], out, [[0, 0], [wide, 0], [wide, top + DECK], [0, top + DECK]], BRIDGE); f.face([at(l, 0, shift), at(rr, 0, shift), at(rr, top, shift), at(l, top, shift)], inn, [[0, DECK], [wide, DECK], [wide, top + DECK], [0, top + DECK]], BRIDGE);
            f.face([at(l, top), at(rr, top), at(rr, top, shift), at(l, top, shift)], up, [[0, 1.5], [wide, 1.5], [wide, 1.5], [0, 1.5]], BRIDGE);
          }
        } else {
          hole.face([A.spot(A.L, 0), B.spot(B.L, 0), B.spot(-B.R, 0), A.spot(-A.R, 0)], up, [[0, 0], [0, 0], [0, 0], [0, 0]], 0);
          { const z = [[0, 0], [0, 0], [0, 0], [0, 0]], lo = -max(A.d, B.d) - 6, o = .35;   // a dark tub behind the walls and below the floor: wherever two pieces do not quite meet one sees it, not the sky below the ground. Well below: on a hillside its rims lie higher than the road, and at .6 m it came up through the lanes of the Prospect Expressway
            f.face([A.spot(A.L + o, .02), B.spot(B.L + o, .02), B.spot(B.L + o, lo), A.spot(A.L + o, lo)], A.right, z, UNDER); f.face([A.spot(-A.R - o, .02), B.spot(-B.R - o, .02), B.spot(-B.R - o, lo), A.spot(-A.R - o, lo)], A.left, z, UNDER); f.face([A.spot(A.L + o, lo), B.spot(B.L + o, lo), B.spot(-B.R - o, lo), A.spot(-A.R - o, lo)], up, z, UNDER); }
          if (A.tl && B.tl && min(A.ll, B.ll) > 0) lidded(A.tl + A.ll, B.tl + B.ll, B.tl, A.tl); if (A.tr && B.tr && min(A.lr, B.lr) > 0) lidded(-A.tr, -B.tr, -B.tr - B.lr, -A.tr - A.lr);
        }
      }
      for (const [k, E, to, way] of [[0, cross[0], cross[0].on, -1], [1, cross.at(-1), cross.at(-1).back, 1]]) {   // the two ends: a tunnel's mouth is a wall, and the ground beyond hides the trains that go on below
        if (r.ends[k] === 2) continue; const far = (off, h) => { const p = E.spot(off, h); return [p[0] + E.tx * way * r.beyond[k], p[1] + E.ty * way * r.beyond[k], h]; }; if (r.beyond[k] < 3) { /* another cut begins here */ } else
        lid.face([E.spot(E.L + E.ll, LID), E.spot(-E.R - E.lr, LID), far(-E.R - E.lr, LID), far(E.L + E.ll, LID)], up, [[0, 0], [0, 0], [0, 0], [0, 0]], 0);
        if (r.ends[k] === 1 && E.d > 2 || r.ends[k] === 0 && E.d > .3) f.face([E.spot(E.fl, -E.d), E.spot(-E.fr, -E.d), E.spot(-E.R, 0), E.spot(E.L, 0)], to, [[E.fl, 0], [-E.fr, 0], [-E.R, E.d], [E.L, E.d]], PORTAL, r.kind === HIGHWAY ? -1 : r.half, [E.c, E.c, E.c, E.c]);
      }
      if (r.kind === RAIL) for (const [x, y, long] of this.stations) this.platforms(f, r, x, y, long);
      const add = (faces, material, order, plain) => { const g = faces.geometry(plain), m = new THREE.Mesh(g, material); m.position.set(r.x, 0, -r.y); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), r.r + 420); m.renderOrder = order; m.matrixAutoUpdate = false; m.updateMatrix(); this.object.add(m); return m; };
      r.lid = add(lid, this.lidMaterial, -.5, true); r.mesh = add(f, this.material, 0); r.mesh.receiveShadow = !this.small; r.mesh.castShadow = !this.small; r.hole = add(hole, this.holeMaterial, -1, true); r.hole.layers.set(1); r.top = add(top, this.topMaterial, -.9); r.top.receiveShadow = !this.small;   // seen only by the picture of flat things that hills.js takes
  }
  /** Tells the others where the cuts are. */
  tell() {
    const all = new Map(); for (const r of this.runs) r.p.forEach((p, i) => { const k = Math.floor(p.x / 64) * 4096 + Math.floor(p.y / 64); if (!all.has(k)) all.set(k, []); all.get(k).push([r, i]); });
    opening.has = (x, y) => { for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const [r, i] of all.get((Math.floor(x / 64) + a) * 4096 + Math.floor(y / 64) + b) || []) {
      const p = r.p[i], q = r.p[min(r.n - 1, i + 1)], o = r.p[max(0, i - 1)], n = hypot(q.x - o.x, q.y - o.y) || 1, tx = (q.x - o.x) / n, ty = (q.y - o.y) / n, along = (x - p.x) * tx + (y - p.y) * ty, off = -(x - p.x) * ty + (y - p.y) * tx;
      if (abs(along) <= 11 && p.d > .8 && off < (p.tl || p.fl) + .6 && off > -(p.tr || p.fr) - .6 && !r.bridges.some(([s0, s1]) => r.cum[i] + along > s0 && r.cum[i] + along < s1)) return true; } return false; };
    const close = new Set(); for (const k of all.keys()) for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) close.add(k + a * 4096 + b); opening.near = (x, y) => close.has(Math.floor(x / 64) * 4096 + Math.floor(y / 64));
    opening.over = (x, y) => { for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const [r, i] of all.get((Math.floor(x / 64) + a) * 4096 + Math.floor(y / 64) + b) || []) {
      const p = r.p[i], q = r.p[min(r.n - 1, i + 1)], o = r.p[max(0, i - 1)], n = hypot(q.x - o.x, q.y - o.y) || 1, tx = (q.x - o.x) / n, ty = (q.y - o.y) / n, off = -(x - p.x) * ty + (y - p.y) * tx; if (abs((x - p.x) * tx + (y - p.y) * ty) <= 11 && p.d > .8 && off < (p.tl || p.fl) + 1.5 && off > -(p.tr || p.fr) - 1.5) return true; } return false; };
    const grid = new Map(); for (const r of this.runs) if (r.kind === HIGHWAY) r.p.forEach((p, i) => { const k = Math.floor(p.x / 64) * 4096 + Math.floor(p.y / 64); if (!grid.has(k)) grid.set(k, []); grid.get(k).push([r, i]); });
    live = this;
    known(grid.size ? (x, y, dx = 0, dy = 0) => { let deep = 0; const l = hypot(dx, dy); for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const [r, i] of grid.get((Math.floor(x / 64) + a) * 4096 + Math.floor(y / 64) + b) || []) {
      const p = r.p[i], q = r.p[min(r.n - 1, i + 1)], o = r.p[max(0, i - 1)], n = hypot(q.x - o.x, q.y - o.y) || 1, tx = (q.x - o.x) / n, ty = (q.y - o.y) / n, along = (x - p.x) * tx + (y - p.y) * ty, off = -(x - p.x) * ty + (y - p.y) * tx; if (abs(along) > 11 || (l && abs(dx * tx + dy * ty) < .6 * l)) continue;   // a road that crosses is on a bridge
      const e = r.at(r.cum[i] + along), side = off > 0 ? [e.fl, e.tl, off] : [e.fr, e.tr, -off], on = side[2] <= side[0] + .5 ? 1 : side[1] > side[0] && side[2] < side[1] ? (side[1] - side[2]) / (side[1] - side[0]) : 0; deep = max(deep, e.d * on); } return deep; } : null);
  }
  /** Two platforms outside the tracks, as long as the longest train (made up: some real stations have one between the tracks). */
  platforms(f, r, x, y, long) {
    let best = 30, mid = -1; for (let s = 0; s <= r.length; s += 5) { const c = r.at(s), d = hypot(c.x - x, c.y - y); if (d < best) { best = d; mid = s; } } if (mid < 0) return;
    const from = max(0, mid - long / 2), to = min(r.length, mid + long / 2), n = max(1, ceil((to - from) / 20)), up = [0, 0, 1], TOP = 1.22;
    for (let i = 0; i < n; i++) {
      const s0 = from + (to - from) * i / n, s1 = from + (to - from) * (i + 1) / n, a = r.at(s0), b = r.at(s1), P = (c, off, h) => [c.x - c.ty * off, c.y + c.tx * off, h];
      for (const q of [1, -1]) {
        const e0 = (r.half > 6 ? 7.62 : 3.62) * q, wa = (q > 0 ? a.fl : a.fr) * q, wb = (q > 0 ? b.fl : b.fr) * q; if (abs(wa) - abs(e0) < 1.2 || abs(wb) - abs(e0) < 1.2 || min(a.d, b.d) < 2.4) continue; const ya = -a.d + TOP, yb = -b.d + TOP, wide = abs(wa - e0);
        f.face([P(a, e0, ya), P(b, e0, yb), P(b, wb, yb), P(a, wa, ya)], up, [[s0, 0], [s1, 0], [s1, wide], [s0, wide]], PLATFORM, 1); f.face([P(a, e0, -a.d), P(b, e0, -b.d), P(b, e0, yb), P(a, e0, ya)], [a.ty * q, -a.tx * q, 0], [[s0, 0], [s1, 0], [s1, TOP], [s0, TOP]], PLATFORM, 0);
      }
    }
  }
  /** With hills the ground itself hides what is below it, and a lid, lifted only at its far corners, would hang in the air. */
  lids(on) { this.lidMaterial.visible = on; this.flat = on; }
  /** Before each picture. `on`: the realistic look is switched on. */
  update(camera, on) {
    this.object.visible = on && this.runs.length > 0; reach.value = this.object.visible ? FAR : 0; if (!this.object.visible) return false; const p = camera.position; let made = false;
    if (this.small) { let next = null, best = FAR + 300; for (const r of this.runs) if (!r.mesh) { const d = hypot(max(0, hypot(r.x - p.x, r.y + p.z) - r.r), p.y); if (d < best) { best = d; next = r; } } if (next) { this.make(next); this.onhole?.(next.hole); made = true; } }   // one in each picture, the nearest first
    for (const r of this.runs) { if (!r.mesh) continue; const near = hypot(r.x - p.x, r.y + p.z) - r.r < FAR; r.mesh.visible = r.lid.visible = r.hole.visible = near; r.top.visible = near; }
    return made;
  }
}
