// Step streets: where a street of the city goes up a hill as a stair, such as West 215th or West 230th Street, and stairs in parks. Only with hills (hills.js), on computers.
//
// data/steps.json (tools/streets/steps.py) says where they are, from the city's street centrelines and, in parks and New Jersey, from OpenStreetMap's paths (through Overture Maps), and how much room there is between the houses. How high they climb is the map's own ground.
// Made up: how flights and landings follow each other (steps 16.5 cm high and 30 cm deep, up to 12 in a flight or until it is .85 m over the ground, then a landing until the ground has caught up), the low walls beside them, the rails, the hedge between two flights.
// Everything stands on or over the ground, never in it. Each corner is stored as its height less the ground's there, which hills.js adds again, so that steps are level.
import * as THREE from 'three';
import { NOISE } from './airfield.js';

const { min, max, hypot, floor, ceil } = Math, FAR = 1200, NEAR = 320, RISE = .165, DEEP = .3, MOST = 12, HIGH = .85, STEP = 0, FRONT = 1, WALL = 2, RAIL = 3, HEDGE = 4;

/** The levels of a stair on ground that is `G` high every `d` metres (never falling): a list of [from, to, level], landings and steps from the foot to the top. No step lies under the ground, and none higher than the top. */
export function levels(G, d) {
  const n = G.length - 1, end = n * d, top = G[n], ground = s => { const k = min(max(s / d, 0), n), i = min(floor(k), n - 1); return G[i] + (G[i + 1] - G[i]) * (k - i); }, out = []; let s = 0, L = G[0];
  while (s < end - .01) {
    let t = s; while (t < end && ground(t) < L - .005) t += .05;   // a landing: on until the ground is as high
    while (t < end && ground(min(end, t + 2.4)) < L + RISE * 1.5) t += .1;   // and while it is nearly flat
    if (s > 0 && t < s + 1.2) t = s + 1.2; t = min(t, end);
    if (t >= end - .05 || top < L + .03) { const k = min(ceil((top - L) / (RISE * 1.1) - .05), floor((end - s) / DEEP)), rest = end - max(0, k) * DEEP; let from = s; while (from < rest && ground(from + DEEP) < L + .02) from += .1; from = min(from, rest); if (from > s) out.push([s, from, L]); for (let i = 1; i <= k; i++) out.push([from + (i - 1) * DEEP, from + i * DEEP, L + (top - L) * i / k]); const at = from + max(0, k) * DEEP; if (at < end - .01) out.push([at, end, max(L, top)]); break; }
    if (t > s) out.push([s, t, L]); s = t;
    for (let k = 0; k < MOST && L < top - .03 && s < end - .01 && !(k > 2 && L > ground(s) + HIGH); k++) { const to = min(end, s + DEEP); L = min(top, max(L + RISE, ground(to))); if (top - L < .03) L = top; out.push([s, to, L]); s = to; }
  }
  return out;
}

class Heap {
  constructor() { this.P = []; this.N = []; this.A = []; this.I = []; }
  /** Four corners [x, y, height], the way they face, and for each of them two numbers for the paint; then what it is and one more number. */
  quad(c, n, q, kind, more = 0) { const k = this.P.length / 3; for (let i = 0; i < 4; i++) { this.P.push(...c[i]); this.N.push(n[0], n[2], -n[1]); this.A.push(q[i][0], q[i][1], kind, more); } this.I.push(k, k + 1, k + 2, k, k + 2, k + 3); }
  mesh(material, at, x, y) {
    const n = this.P.length / 3, P = new Float32Array(n * 3); for (let i = 0; i < n; i++) { const [a, b, z] = this.P.slice(i * 3, i * 3 + 3); P[i * 3] = a - x; P[i * 3 + 1] = z - at(a, b); P[i * 3 + 2] = y - b; }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(Int8Array.from(this.N, v => Math.round(v * 127)), 3, true)); g.setAttribute('at', new THREE.BufferAttribute(new Float32Array(this.A), 4)); g.setIndex(new THREE.BufferAttribute(n > 65535 ? new Uint32Array(this.I) : new Uint16Array(this.I), 1));
    g.computeBoundingSphere(); g.boundingSphere.radius += 40; const m = new THREE.Mesh(g, material); m.position.set(x, 0, -y); m.receiveShadow = true; m.matrixAutoUpdate = false; m.updateMatrix(); return m;
  }
}

/** One stair as two heaps: its body, and the rails. `at` gives the ground's height. */
export function stair([, wide, flights, x0, y0, ...rest], at) {
  const p = [[x0 / 10, y0 / 10]]; for (let i = 0; i < rest.length; i += 2) { const [a, b] = p[p.length - 1]; p.push([a + rest[i] / 10, b + rest[i + 1] / 10]); } const S = [0]; for (let i = 1; i < p.length; i++) S.push(S[i - 1] + hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]));
  const W = wide / 10, long = S[S.length - 1], on = s => { let i = 1; while (i < p.length - 1 && S[i] < s) i++; const t = (s - S[i - 1]) / max(S[i] - S[i - 1], 1e-6); return [p[i - 1][0] + (p[i][0] - p[i - 1][0]) * t, p[i - 1][1] + (p[i][1] - p[i - 1][1]) * t]; };
  const place = (s, o, z) => { const [x, y] = on(s), a = on(max(0, s - .7)), b = on(min(long, s + .7)), l = hypot(b[0] - a[0], b[1] - a[1]) || 1; return [x - (b[1] - a[1]) / l * o, y + (b[0] - a[0]) / l * o, z]; };   // o: metres to the left
  const facing = s => { const a = on(max(0, s - .7)), b = on(min(long, s + .7)), l = hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; };
  const n = max(2, ceil(long / .5)), G = []; for (let i = 0; i <= n; i++) { let z = -1e9; for (const o of [-W / 2 - .3, 0, W / 2 + .3]) { const [x, y] = place(i / n * long, o, 0); z = max(z, at(x, y) + .05); } G.push(i ? max(z, G[i - 1]) : z); }
  const list = levels(G, long / n); let first = 0, low = G[0]; for (let o = -W / 2; o <= W / 2; o += W / 8) low = min(low, at(...place(0, o, 0)));   // where the ground before the stair lies lower on one side, a few more steps lead up to it
  for (let k = 1; k <= 5 && G[0] - (k - 1) * RISE - low > .2; k++) { first = -k * DEEP; list.unshift([first, first + DEEP, G[0] - k * RISE]); } const foot = list[0][2], body = new Heap(), rails = new Heap(), SIDE = .32, bands = flights > 1 ? [[-W / 2, -W * .14], [W * .14, W / 2]] : [[-W / 2, W / 2]];
  // steps and landings
  let was = min(low, foot) - .3; for (const [a, b, z] of list) {
    const f = facing(a); for (const [l, r] of bands) { const e = SIDE; if (z > was + .002) body.quad([place(a, r - e, was), place(a, l + e, was), place(a, l + e, z), place(a, r - e, z)], [-f[0], -f[1], 0], [[r, 0], [l, 0], [l, 1], [r, 1]], FRONT); }
    const cuts = [a]; for (const s of S) if (s > a + .05 && s < b - .05) cuts.push(s - .01); cuts.push(b); for (let k = 1; k < cuts.length; k++) for (const [l, r] of bands) body.quad([place(cuts[k - 1], l + SIDE, z), place(cuts[k], l + SIDE, z), place(cuts[k], r - SIDE, z), place(cuts[k - 1], r - SIDE, z)], [0, 0, 1], [[l, cuts[k - 1] - a], [l, cuts[k] - a], [r, cuts[k] - a], [r, cuts[k - 1] - a]], STEP, b - a);
    was = z;
  }
  // The line that walls and rails follow: level on landings, along the noses of the steps in a flight.
  const line = [[first, foot]]; for (let i = 0; i < list.length; i++) { const [a, b, z] = list[i], step = b - a < .5; if (step) { let j = i; while (j + 1 < list.length && list[j + 1][1] - list[j + 1][0] < .5) j++; line.push([a, i ? list[i - 1][2] : foot], [list[j][0] + .12, list[j][2]]); i = j; } else line.push([a, z], [b, z]); }
  const way = []; for (const q of line) { const l = way[way.length - 1]; if (!l || q[0] > l[0] + .02) way.push(q); else l[1] = max(l[1], q[1]); } if (way[way.length - 1][0] < long) way.push([long, list[list.length - 1][2]]);
  const more = []; for (let i = 0; i < way.length; i++) { if (i) for (const s of S) if (s > way[i - 1][0] + .1 && s < way[i][0] - .1) more.push([s, way[i - 1][1] + (way[i][1] - way[i - 1][1]) * (s - way[i - 1][0]) / (way[i][0] - way[i - 1][0])]); more.push(way[i]); }
  /** A bar along the line, from `l` to `r` metres to the left, from `low` (or from the ground) to `high` above it. */
  const bar = (heap, l, r, low, high, kind) => { const [lo, hi] = [min(l, r), max(l, r)], base = (s, o, z) => { const [x, y] = place(s, o, 0); return low === null ? at(x, y) - .3 : z + low; };
    for (let i = 1; i < more.length; i++) { const [a, za] = more[i - 1], [b, zb] = more[i], f = facing((a + b) / 2), g = (zb - za) / (b - a), u = hypot(1, g); if (kind === RAIL && b - a < .05) continue;
      heap.quad([place(a, lo, za + high), place(b, lo, zb + high), place(b, hi, zb + high), place(a, hi, za + high)], [-f[0] * g / u, -f[1] * g / u, 1 / u], [[a, lo], [b, lo], [b, hi], [a, hi]], kind, 1);
      for (const [o, k] of [[hi, 1], [lo, -1]]) { const A = place(a, o, base(a, o, za)), B = place(b, o, base(b, o, zb)), C = place(b, o, zb + high), D = place(a, o, za + high), q = [[a, A[2] - za - high], [b, B[2] - zb - high], [b, 0], [a, 0]], nn = [-f[1] * k, f[0] * k, 0]; if (k > 0) heap.quad([B, A, D, C], nn, [q[1], q[0], q[3], q[2]], kind); else heap.quad([A, B, C, D], nn, q, kind); } }
    for (const [s, k] of [[first, -1], [long, 1]]) { const z = k < 0 ? more[0][1] : more[more.length - 1][1], f = facing(s), A = place(s, lo, base(s, lo, z)), B = place(s, hi, base(s, hi, z)), C = place(s, hi, z + high), D = place(s, lo, z + high); heap.quad(k < 0 ? [B, A, D, C] : [A, B, C, D], [f[0] * k, f[1] * k, 0], [[lo, -.5], [hi, -.5], [hi, 0], [lo, 0]], kind); } };
  for (const [l, r] of bands) { bar(body, l, l + SIDE, null, .24, WALL); bar(body, r - SIDE, r, null, .24, WALL); }
  if (flights > 1) bar(body, bands[0][1], bands[1][0], null, .75, HEDGE);
  const lines = []; for (const [l, r] of bands) { lines.push(l + SIDE / 2, r - SIDE / 2); if (r - l > 4.6) lines.push((l + r) / 2); }
  for (const o of lines) { const low = Math.abs(o) < .1 && bands.length === 1 ? 0 : .24; for (const h of [.95, .58]) bar(rails, o - .022, o + .022, h - .045, h, RAIL); for (let s = first + .15, i = 1; s < long; s += 1.8) { while (i < more.length - 1 && more[i][0] < s) i++; const [a, za] = more[i - 1], [b, zb] = more[i], z = za + (zb - za) * min(1, max(0, (s - a) / max(b - a, .01))), f = facing(s), P = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([u, v]) => { const [x, y] = place(s, o, 0); return [x + f[0] * .022 * u - f[1] * .022 * v, y + f[1] * .022 * u + f[0] * .022 * v]; });
      for (let k = 0; k < 4; k++) { const A = P[k], B = P[(k + 1) % 4], n = [B[1] - A[1], A[0] - B[0]], u = hypot(...n) || 1; rails.quad([[...A, z + low - .1], [...B, z + low - .1], [...B, z + .93], [...A, z + .93]], [n[0] / u, n[1] / u, 0], [[0, 0], [0, 0], [0, 1], [0, 1]], RAIL); } } }
  return { body, rails, list, long };
}

/** The ground under a stair as a flat mesh, for lawns.js: no bush or grass grows there. */
export function under([, wide, , x0, y0, ...rest]) {
  const P = [], I = [], W = wide / 20 + .2; let x = 0, y = 0; for (let i = 0; i < rest.length; i += 2) { const u = x + rest[i] / 10, v = y + rest[i + 1] / 10, l = hypot(u - x, v - y) || 1, a = -(v - y) / l * W, b = (u - x) / l * W, n = P.length / 3; P.push(x + a, 0, -y - b, u + a, 0, -v - b, u - a, 0, -v + b, x - a, 0, -y + b); I.push(n, n + 2, n + 1, n, n + 3, n + 2); x = u; y = v; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeBoundingSphere(); const m = new THREE.Mesh(g); m.position.set(x0 / 10, 0, -y0 / 10); return m;
}

export class StepStreets {
  constructor(shared, hills) {
    this.hills = hills; this.object = new THREE.Group(); this.object.visible = false; this.all = []; const m = this.material = new THREE.MeshLambertMaterial(), uniforms = { uDay: shared.uDay };
    m.onBeforeCompile = s => { Object.assign(s.uniforms, uniforms);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 at; varying vec4 vAt; varying vec3 vPlace;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvAt = at; vPlace = (modelMatrix * vec4(position, 1.)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform float uDay; varying vec4 vAt; varying vec3 vPlace; ${NOISE}`).replace('#include <color_fragment>', `
        int kind = int(vAt.z + .5); vec2 q = vAt.xy, fw = max(fwidth(q), .002); float a = max(fw.x, fw.y), near = 1. - smoothstep(.02, .10, a), speck = mix(.5, dice(floor(vPlace.xz * 60.) + floor(vPlace.y * 60.)), near), big = cloudy(vPlace.xz * .55 + 3.), run = cloudy(vec2(q.x * 2.3, 7.)); vec3 base = vec3(.40, .385, .355) * (.80 + .30 * big) * (.93 + .14 * speck);
        if (kind == ${STEP}) { bool step_ = vAt.w < .5; float back = vAt.w - q.y; base *= 1.04 - .16 * smoothstep(.55, .85, cloudy(vPlace.xz * 1.7)) * near;
          if (step_) { base *= 1. - .34 * (1. - smoothstep(.0, .09 + fw.y, back)); base = mix(base, base * 1.22, (1. - smoothstep(.03, .04 + fw.y, q.y)) * (1. - smoothstep(.05, .2, fw.y))); }
          else base *= 1. - .30 * (1. - smoothstep(.005, .012 + a, min(abs(fract(q.x / 1.5) - .5), abs(fract(q.y / 1.5) - .5)) * 1.5)) * (1. - smoothstep(.04, .2, a)); }
        else if (kind == ${FRONT}) base *= .70 - .10 * run + .10 * smoothstep(.7, 1., q.y);
        else if (kind == ${WALL}) { if (vAt.w > .5) base *= 1.10; else { base *= .90 - .22 * smoothstep(.5, .9, cloudy(vec2(q.x * 3.1, q.y * .5))) * near; base *= 1. - .35 * (1. - smoothstep(.0, .05 + fw.y, -q.y - .0)) * .4; } base *= 1. - .35 * (1. - smoothstep(.006, .014 + fw.x, abs(fract(q.x / 2.4) - .5) * 2.4)) * (1. - smoothstep(.05, .3, fw.x)); }
        else if (kind == ${RAIL}) base = vec3(.035, .040, .038) * (.8 + .4 * speck);
        else { vec2 u = vAt.w > .5 ? q : vec2(q.x, vPlace.y); float leaf = cloudy(u * 46.) * .6 + cloudy(u * 19. + 5.) * .4, twig = cloudy(u * 5.3 + 2.), fine = 1. - smoothstep(.015, .08, a), lit = mix(.5, smoothstep(.25, .75, leaf), fine) * .65 + mix(.5, twig, 1. - smoothstep(.08, .3, a)) * .35;
          base = mix(vec3(.010, .019, .007), vec3(.044, .072, .022), lit) * (vAt.w > .5 ? 1.12 : .5 + .5 * smoothstep(-.9, 0., q.y)); }
        base *= mix(vec3(.065, .075, .105), vec3(1.), uDay * uDay); diffuseColor.rgb = base;`); }; m.customProgramCacheKey = () => 'step-streets';
  }
  async start(base) { const r = await fetch(base + 'steps.json'); if (!r.ok) throw new Error('steps.json'); this.all = (await r.json()).map(v => ({ v, x: v[3] / 10, y: v[4] / 10, r: hypot(...[0, 1].map(k => v.slice(5).filter((_, i) => i % 2 === k).reduce((a, b) => a + b, 0) / 10)) })); this.onplaces?.(this.all.map(s => under(s.v))); this.changed = true; }
  /** Stairs near the camera are made when they are first needed, one in each picture, the nearest first. */
  update(camera, on) {
    const { hills } = this; on = on && hills.grids && !hills.idle; if (on && !this.asked) { this.asked = true; this.start('data/').catch(e => console.warn('No step streets', e)); } if (this.object.visible !== !!on) { this.object.visible = !!on; this.changed = true; } if (!on) return; const { x, y, z } = camera.position;
    let next = null, close = FAR; for (const s of this.all) { const d = hypot(max(0, hypot(s.x - x, s.y + z) - s.r), y), see = d < FAR; if (s.body) { s.body.visible = see; s.rails.visible = d < NEAR; } else if (see) { this.changed = true; if (d < close) { close = d; next = s; } } }
    if (next) { const at = (a, b) => hills.at(a, b), { body, rails } = stair(next.v, at); next.body = body.mesh(this.material, at, next.x, next.y); next.rails = rails.mesh(this.material, at, next.x, next.y); next.rails.visible = close < NEAR; this.object.add(next.body, next.rails); }
  }
}
