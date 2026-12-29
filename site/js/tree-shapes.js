// The models of the trees close to the camera, grown from a few numbers: trunk, limbs, branches and hundreds of small sprays of leaves, one model for each kind of tree. trees-near.js draws them, and its header says how they are measured.
// Runs in maker-worker.js, because growing them leaves about 200 MB of short-lived lists behind.
import { list } from './lists.js';

export const NEEDLE = 6, IVY = 9, LITTER = 10;
export const AIRY = 0, PLANE = 1, EGG = 2, NARROW = 3, VASE = 4, ROUND = 5, SMALL = 7, ROUGH = 6, PATCHY = 7, SMOOTH = 8, BARE = 11, SHEETS = 12;   // honeylocust; London plane; pear and linden; ginkgo; zelkova and elm; oak and maple; needle trees; cherry

const { sin, cos, max, min, abs, PI } = Math, TURN = 2.39996;
const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], size = a => Math.hypot(...a), unit = a => { const l = size(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const curve = (list, at) => { const u = min(max(at, 0), 1) * (list.length - 1), i = min(Math.floor(u), list.length - 2); return list[i] + (list[i + 1] - list[i]) * (u - i); };
// round: how wide the crown is from its foot to its top. limbs: how many grow from the trunk between `fork` and `top`; rise: how steeply. clumps: the ends of branches, each with `sprays` of leaves, `spray` long. droop: how far they hang.
export const LEAST = .2, GROWN = 1.9;   // the share of sprays a tree keeps far away, and how much larger they are
const FORMS = {
  [AIRY]: { round: [.28, .72, 1, 1, .72], limbs: 6, fork: -.9, top: -.2, rise: .42, clumps: 58, sprays: 5, spray: .37, leaf: 0, droop: .2, trunk: .044, bark: ROUGH },   // honey locust: a wide flat top one sees the sky through
  [PLANE]: { round: [.42, .9, 1, .92, .5], limbs: 8, fork: -.7, top: .55, rise: .32, clumps: 84, sprays: 5, spray: .385, leaf: 1, droop: .05, trunk: .066, bark: PATCHY },   // London plane: a thick pale trunk far up into a large open crown
  [EGG]: { round: [.66, 1, .9, .6, .16], limbs: 12, fork: -1, top: .5, rise: .82, clumps: 84, sprays: 5, spray: .385, leaf: 2, droop: -.04, trunk: .048, bark: SMOOTH },   // pear and linden: a tight egg, pointed at the top, limbs steeply up
  [NARROW]: { round: [.5, .9, .74, .62, .2], limbs: 9, fork: -.9, top: .62, rise: .22, clumps: 58, sprays: 5, spray: .30, leaf: 5, droop: -.12, trunk: .045, bark: SMOOTH },   // ginkgo: a straight stem to the top, few stiff limbs that stick out, gaps between them
  [VASE]: { round: [.16, .48, .86, 1, .72], limbs: 7, fork: -1.3, top: -1, rise: 1, clumps: 80, sprays: 5, spray: .35, leaf: 2, droop: .2, trunk: .054, bark: SMOOTH },   // elm and zelkova: a vase whose rim hangs over
  [ROUND]: { round: [.74, 1, .88, .6, .2], limbs: 12, fork: -1.05, top: .58, rise: .1, clumps: 84, sprays: 5, spray: .40, leaf: 3, droop: .14, trunk: .056, bark: ROUGH },   // pin oak: a straight stem, a broad pyramid, the lowest limbs hang
  [NEEDLE]: { round: [1, .75, .5, .28, .05], bark: ROUGH },
  [SMALL]: { round: [.45, .88, 1, .9, .5], limbs: 7, fork: -1.4, top: -1.05, rise: .75, clumps: 62, sprays: 5, spray: .39, leaf: 2, droop: .08, trunk: .046, bark: SMOOTH },
};
/** The model of one kind: a list of triangles in the order in which they vanish with distance, the ones that stay longest first. */
export function grow(kind, fit) {
  let seed = kind * 7919 + 17; const rnd = (a = 0, b = 1) => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return a + (b - a) * (seed >>> 8) / 0x7fffff; }, some = k => [rnd(-k, k), rnd(-k, k), rnd(-k, k)], mix = (a, b, t) => a.slice(0, 3).map((v, i) => v + (b[i] - v) * t);
  const pos = [], hub = [], nor = [], leaf = [], face = [], pieces = [], F = FORMS[kind];
  const place = p => fit ? [p[0] * fit[0], fit[1] + p[1] * fit[2], p[2] * fit[0]] : p;
  const point = (o, h, n, l, f) => { pos.push(...o); hub.push(h[0], h[1], h[2]); nor.push(...n); leaf.push(...l); face.push(...f); return pos.length / 3 - 1; };
  /** A branch along points [x, y, z, thickness]. A rank below nothing is a simple stand-in that comes when less than that is left. */
  const branch = (path, sides, rank, dark, foot = 0) => {
    const list = []; let last, v = 0; path = path.map(p => p[1] < -1.2 ? p : [...place(p), p[3]]); path.forEach((p, i) => {
      const a = path[max(i - 1, 0)], b = path[min(i + 1, path.length - 1)], along = unit(add(b, a, -1)), u = unit(cross(along, abs(along[1]) > .9 ? [1, 0, 0] : [0, 1, 0])), w = cross(along, u); if (i) v += size(add(p, path[i - 1], -1)) * 2.6; const row = [];
      for (let s = 0; s <= sides; s++) { const t = s / sides * PI * 2, n = add([u[0] * cos(t), u[1] * cos(t), u[2] * cos(t)], w, sin(t)), wide = p[3] * (1 + (i < foot ? (foot - i) / foot * .22 * (sin(t * 3 + kind) + .5 * sin(t * 5 + 2)) : 0)); row.push(point(n.map(x => x * wide), p, n, [s / sides, v, F.bark, dark(p)], [0, 1, 0, rank])); }   // roots spread at the foot of the trunk
      if (last) for (let s = 0; s < sides; s++) list.push(last[s], last[s + 1], row[s + 1], last[s], row[s + 1], row[s]); last = row;
    }); pieces.push([rank < 0 ? 0 : rank, list]);
  };
  /** A flat spray of leaves that starts at p and points along d; n is where it faces, light the direction it is lit from. */
  const spray = (p, d, n, long, wide, layer, dark, light, rank) => {
    p = place(p); if (fit) { long *= fit[3]; wide *= fit[3]; }
    const side = unit(cross(d, n)), f = cross(side, d), flip = rnd() < .5, at = [];
    for (const [u, v] of [[0, 0], [1, 0], [1, 1], [0, 1]]) at.push(point(add(d.map(x => x * (v - .08) * long), side, (u - .5) * wide), p, light, [flip ? 1 - u : u, 1 - v, layer, dark], [...f, rank]));
    pieces.push([rank, [at[0], at[1], at[2], at[0], at[2], at[3]]]);
  };
  const shade = p => .5 + .5 * (1 - min(max((p[1] + 1.5) / .8, 0), 1)), lean = [rnd(-.05, .05), 0, rnd(-.05, .05)], wide = y => curve(F.round, (y + 1) / 2);
  const vines = (r, low, high) => { for (let i = 0; i < 26; i++) { const a = i * TURN, t = i / 25, out = [cos(a), 0, sin(a)], y = low + (high - low) * t * (.55 + .35 * abs(sin(a * 1.7))); spray([out[0] * r, y - .1, out[2] * r], unit([-sin(a) * rnd(-.4, .4), 1, cos(a) * rnd(-.4, .4)]), out, .15, .13 - .05 * t, IVY, rnd(.34, .58), unit([out[0], .3, out[2]]), .3); } };   // small dark leaves close to the bark: larger and lighter ones made the trunk a green column
  if (kind === NEEDLE) {
    const stem = [[0, -2, 0, .07], [0, -1.9, 0, .055], [0, -.9, 0, .045], [0, .8, 0, .006]]; branch(stem, 7, .3, shade, 1); branch(stem.slice(1), 4, -.3, shade); let n = 0;
    for (let l = 0; l < 24; l++) {
      const y = -.95 + 1.78 * Math.pow(l / 23, .92), long = .13 + .7 * Math.pow(1 - (y + .95) / 2, .85), many = Math.round(5 + 7 * (1 - l / 23));
      for (let q = 0; q < many; q++) { const a = n++ * TURN + rnd(-.2, .2), out = [cos(a), 0, sin(a)], d = unit([out[0], -.22 + .6 * (l / 23) ** 2 + rnd(-.1, .1), out[2]]), n0 = unit(add(add([0, 1, 0], some(.35)), cross(d, [0, 1, 0]), (n % 2 ? 1 : -1) * rnd(.4, 2.2))), far = rnd() < .4 ? .35 : 0; spray([out[0] * (.02 + far * long), y + rnd(-.09, .09) + d[1] * far * long, out[2] * (.02 + far * long)], d, n0, long * rnd(.9, 1.15) * (1 - far), long * (1 - far * .7) * .85, 4, rnd(.72, 1.05) * (.75 + .25 * l / 23), unit([out[0], .55, out[2]]), (n * .618034) % 1 * .6); }
    }
    for (let q = 0; q < 3; q++) spray([0, .62, 0], unit([rnd(-.1, .1), 1, rnd(-.1, .1)]), unit([cos(q), 0, sin(q)]), .4, .26, 4, 1, [0, 1, 0], q * .3);
  } else {
    // The trunk, and the limbs that leave it: first outwards, then up, or, in a vase, up and then outwards.
    const T = F.trunk, up = max(F.top, F.fork + .02), wander = i => [lean[0] * sin(i * 1.9), 0, lean[2] * cos(i * 1.3)], stem = [[0, -2.05, 0, T * 1.62], [0, -1.965, 0, T * 1.24], [0, -1.86, 0, T * 1.06], [...add([0, -1.45, 0], wander(1).map(v => v * .5)), T]];
    for (let i = 0; i < 4; i++) { const t = i / 3; stem.push([...add([0, F.fork + (up - F.fork) * t, 0], wander(2 + i * .7)), T * (.92 - (F.top > .4 ? .86 : .7) * t * (F.top > -.9 ? 1 : .3))]); }
    branch(stem, 10, .42, shade, 3); branch([stem[1], stem[3], stem[4], stem[7]], 5, -.42, shade);
    const bones = [], stemAt = y => { let i = 3; while (i < 6 && stem[i + 1][1] < y) i++; const t = min(max((y - stem[i][1]) / (stem[i + 1][1] - stem[i][1] + 1e-6), 0), 1); return mix(stem[i], stem[i + 1], t); };
    const bough = (a, c, b, r0, r1, n, rank, sides, mess) => { const path = []; for (let i = 0; i <= n; i++) { const t = i / n, p = mix(mix(a, c, t), mix(c, b, t), t); path.push([...(i && i < n ? add(p, some(mess)) : p), r0 + (r1 - r0) * Math.pow(t, .8)]); } branch(path, sides, rank, shade); return path; };
    for (let i = 0; i < F.limbs; i++) {
      const t = (i + .5) / F.limbs, a = i * TURN + rnd(-.3, .3), from = stemAt(F.fork + (up - F.fork) * t), yE = kind === VASE || kind === SMALL ? rnd(.15, .7) : min(-.45 + 1.25 * t + rnd(-.1, .1), .8), r = wide(yE) * rnd(.62, .8), to = [cos(a) * r, yE, sin(a) * r], h = yE - from[1], c = [from[0] + (to[0] - from[0]) * (1 - .62 * F.rise), from[1] + h * (.18 + .55 * F.rise), from[2] + (to[2] - from[2]) * (1 - .62 * F.rise)], path = bough(from, c, to, T * rnd(.44, .56), .008, 6, .42, 5, .012);
      branch([path[0], path[3], path[6]], 3, -.46, shade); path.forEach((p, i) => i && bones.push(p));
    }
    // The ends of branches: spread so that each new one lies where there is most room. What comes first stays longest.
    const ends = []; for (let m = 0; m < F.clumps; m++) { let best, most = -1; for (let k = 0; k < 14; k++) { const y = rnd(-.92, .97), r = wide(y) * Math.sqrt(rnd(.05, 1)) * .93, a = rnd(0, 2 * PI), p = [cos(a) * r, y * .94, sin(a) * r]; let d = 9; for (const e of ends) d = min(d, size(add(p, e, -1))); d *= .75 + .25 * r / wide(y); if (d > most) { most = d; best = p; } } best.first = ends.length; ends.push(best); }
    const inner = p => size([p[0], p[1] * .8, p[2]]); for (const e of [...ends].sort((a, b) => inner(a) - inner(b))) {
      let from, least = 1e9; for (const b of bones) { const v = add(e, b, -1), l = size(v), cost = l * (1.5 - .5 * (v[0] * e[0] + v[1] * (e[1] + .6) + v[2] * e[2]) / (l * size([e[0], e[1] + .6, e[2]]) + 1e-6)); if (cost < least && l > .05) { least = cost; from = b; } }
      const m = e.first, l = size(add(e, from, -1)), c = add(mix(from, e, .5), [0, -F.droop * l + .16 * l, 0]), path = bough(from, c, e, min(from[3] * .62, .017), .0045, l > .45 ? 3 : 2, .55 + .3 * m / F.clumps, 3, .02 * min(l * 3, 1)); path.forEach((p, i) => i && i < path.length - 1 && bones.push(p));
      const go = unit(add(unit(add(e, from, -1)), unit(e), .5));
      for (let q = 0; q < F.sprays; q++) {
        const t = q ? .35 + .6 * (q - 1) / (F.sprays - 1) : 1, at = q ? mix(path[1], e, t) : mix(path[path.length - 2], e, .7), a = q * TURN + m, ball = [cos(a), rnd(-.5, .7), sin(a)], d = unit(add(add(go, ball, q ? 1 : .3), [0, 1, 0], .2 - F.droop)), out = unit(add(unit([at[0], at[1] * .8, at[2]]), d, .5)), n = unit(add(add(cross(d, some(1)), out, .5), [0, 1, 0], .35)), long = F.spray * rnd(.82, 1.18), depth = min(size([at[0], at[1] * .9, at[2]]) / max(wide(at[1]), .45), 1);
        spray(at, d, n, long, long * rnd(.86, 1.05), F.leaf, (.30 + .70 * depth * depth) * (.78 + .22 * min(max(at[1] + 1, 0), 1)) * rnd(.86, 1.14), unit(add(add(out, [0, 1, 0], .15), n, n[0] * out[0] + n[1] * out[1] + n[2] * out[2] < 0 ? -.5 : .5)), (q * F.clumps + m + .5) / (F.clumps * F.sprays));
      }
    }
    vines(T * .95, -1.95, F.fork + .25);
  }
  if (!fit) {   // see how far the leaves reach, and grow it once more so that they just fill their place
    const far = [], high = []; for (let i = 0; i < pos.length / 3; i++) if (leaf[i * 4 + 2] < ROUGH) { const o = i * 3; far.push(Math.hypot(hub[o] + pos[o], hub[o + 2] + pos[o + 2])); high.push(hub[o + 1] + pos[o + 1]); }
    far.sort((a, b) => a - b); high.sort((a, b) => a - b); const part = (l, t) => l[Math.floor((l.length - 1) * t)], across = 1.06 / part(far, .985), up = 2.12 / (part(high, .99) - part(high, .01)); return grow(kind, [across, 1.09 - part(high, .99) * up, up, Math.sqrt(across * up)]);
  }
  pieces.sort((a, b) => a[0] - b[0]); return { position: list(pos), hub: list(hub), normal: list(nor), leaf: list(leaf, 4), face: list(face, 4), index: list(new Uint16Array(pieces.flatMap(p => p[1])), 1), pieces: pieces.map(([rank, l]) => [rank, l.length]) };
}

/** The bed of a tree in the sidewalk, 2.2 m along the curb and 1.4 m deep: soil, and what may stand around it. The fourth number of the paint says which part it is; the shader shows the parts of each tree's kind of bed. */
export const SOIL = 0, HOOPS = 1, FENCE = 2, BLOCKS = 3, PLANTS = 4, BLOOM = 5;
export function pit() {
  let seed = 5; const rnd = (a = 0, b = 1) => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return a + (b - a) * (seed >>> 8) / 0x7fffff; };
  const pos = [], nor = [], col = [], idx = [], A = 1.1, B = .7, quad = (p, n, c) => { const o = pos.length / 3; for (const q of p) { pos.push(...q); nor.push(...n); col.push(...c); } idx.push(o, o + 1, o + 2); if (p.length > 3) idx.push(o, o + 2, o + 3); }, iron = k => [.020, .023, .024, k];
  for (const [x0, x1, y0, y1] of [[-1, 0, .02, .09], [0, 1, .09, .02]]) for (const z of [-1, 0]) { const h = [z ? .02 : .09, z ? .09 : .02], y = (x, k) => min(x === -1 || x === 1 ? .02 : .09, h[k]), v = [[x0, z], [x1, z], [x1, z + 1], [x0, z + 1]]; quad(v.map(([x, k]) => [x * A, x || k ? .025 : .10, k * B]), unit([(x0 + x1) * .06, 1, (2 * z + 1) * .06]), [.060, .043, .030, SOIL]); }   // heaped up a little around the trunk
  // Along three sides; the one towards the curb stays open. at(u, y): u metres along the side.
  const sides = [[2 * A, u => [u - A, B], [0, 0, 1]], [2 * B, u => [A, B - u], [1, 0, 0]], [2 * B, u => [-A, B - u], [-1, 0, 0]]];
  for (const [long, at, n] of sides) {
    const P = (u, y, d = 0) => { const [x, z] = at(u); return [x + n[0] * d, y, z + n[2] * d]; }, bar = (u0, y0, u1, y1, t, k) => { const l = Math.hypot(u1 - u0, y1 - y0), a = -(y1 - y0) / l * t, b = (u1 - u0) / l * t; quad([P(u0 - a, y0 - b), P(u1 - a, y1 - b), P(u1 + a, y1 + b), P(u0 + a, y0 + b)], n, iron(k)); quad([P(u0, y0, -t), P(u1, y1, -t), P(u1, y1, t), P(u0, y0, t)], unit([n[0] * .3, 1, n[2] * .3]), iron(k)); };
    const hoops = Math.round(long / .37); for (let i = 0; i < hoops; i++) { const m = (i + .5) * long / hoops, r = long / hoops * .62; let last; for (let q = 0; q <= 6; q++) { const a = PI * q / 6, now = [m - cos(a) * r, .04 + (q % 6 ? .17 : 0) + sin(a) * .22]; if (last) bar(...last, ...now, .009, HOOPS); last = now; } }
    for (const y of [.12, .42]) bar(0, y, long, y, .012, FENCE); const many = Math.round(long / .125); for (let i = 0; i <= many; i++) { const u = i * long / many, post = i % 6 === 0; bar(u, .02, u, post ? .56 : .48, post ? .016 : .008, FENCE); }
    const stones = Math.round(long / .24); for (let i = 0; i < stones; i++) { const a = i * long / stones + .008, b = (i + 1) * long / stones - .008, h = rnd(.09, .13), g = rnd(.20, .30), c = [g, g * .98, g * .95, BLOCKS]; quad([P(a, h, -.06), P(b, h, -.06), P(b, h, .05), P(a, h, .05)], [0, 1, 0], c); quad([P(a, 0, .055), P(b, 0, .055), P(b, h, .05), P(a, h, .05)], n, c); quad([P(a, 0, -.065), P(b, 0, -.065), P(b, h, -.06), P(a, h, -.06)], n.map(v => -v), c); }
  }
  for (let i = 0; i < 26; i++) {   // low plants and flowers, away from the trunk
    const x = rnd(-.95, .95) * A, z = rnd(-.9, .9) * B; if (Math.hypot(x, z) < .42) continue; const tall = rnd(.12, .30), flower = i % 3 === 0;
    for (let q = 0; q < 8; q++) { const a = q * TURN + i, out = [cos(a), sin(a)], w = tall * .24, lean = rnd(.25, .8) * tall, g = rnd(.7, 1.3); quad([[x - out[1] * w, .05 + tall * .35, z + out[0] * w], [x + out[0] * lean * .35, .02, z + out[1] * lean * .35], [x + out[1] * w, .05 + tall * .35, z - out[0] * w], [x + out[0] * lean, .05 + tall * rnd(.6, 1), z + out[1] * lean]], unit([out[0] * .5, 1, out[1] * .5]), [.040 * g, .085 * g, .022 * g, PLANTS]); }
    if (flower) for (let q = 0; q < 3; q++) { const a = q * 2.1 + i, X = x + cos(a) * .07, Z = z + sin(a) * .07, y = tall + rnd(.02, .08), r = .035; quad([[X - r, y, Z], [X, y + .01, Z - r], [X + r, y, Z], [X, y + .01, Z + r]], [0, 1, 0], [1, 1, 1, BLOOM]); }
  }
  return { position: list(pos), normal: list(nor), paint: list(col, 4), index: list(new Uint16Array(idx), 1) };
}
