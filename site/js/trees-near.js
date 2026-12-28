// The trees close to the camera: trunk, limbs, branches and hundreds of small sprays of leaves, one model for each kind of tree, grown here in code.
// The pictures of leaves and bark are in site/data/leaves.webp (phones: leaves-small.webp), made by tools/trees/leaves.py; its header says what they hold.
//
// A model is measured in crowns: the crown reaches from -1 to 1 in every direction, and the trunk stands on the ground at y = -2. Each tree stretches it to its own size.
// Everything in a model has a rank. Up to `whole` metres from the camera a tree shows all of it. Further away the high ranks shrink away one by one while the rest grow into their place, so nothing pops, and trees further off cost little.
// Further out, at `far`, the model gives way to the flat card of trees.js, pixel by pixel.
// Autumn: shared.uFall goes from 0, summer, to 1. Each kind has its own colours, and each tree its own time to turn and to lose leaves.
import * as THREE from 'three';
import { shared } from './railway.js';
import { inTurn } from './unpack.js';

export const NEEDLE = 6, IVY = 9, LITTER = 10;
const AIRY = 0, PLANE = 1, EGG = 2, NARROW = 3, VASE = 4, ROUND = 5, SMALL = 7, ROUGH = 6, PATCHY = 7, SMOOTH = 8, BARE = 11, SHEETS = 12;   // honeylocust; London plane; pear and linden; ginkgo; zelkova and elm; oak and maple; needle trees; cherry
const table = [   // width, height and middle of the crown (in half crowns), and its green
  [1.08, .95, 1.62, .092, .134, .043], [1.08, 1.3, 1.92, .080, .120, .042], [.86, 1.2, 1.62, .066, .118, .036], [.68, 1.5, 1.85, .090, .134, .042], [1.12, 1.08, 1.68, .082, .137, .040], [1.05, 1.12, 1.55, .078, .126, .038], [.7, 1.7, 1.75, .055, .110, .062], [1.02, .88, 1.35, .088, .132, .044]];
export const FALL = ['.50, .33, .040', '.38, .20, .035', '.40, .25, .045', '.21, .105, .035', '.33, .055, .022', '.46, .24, .035', '.60, .41, .030', '.48, .33, .035', '.30, .095, .030', '.45, .26, .040', '.30, .040, .022', '.40, .15, .030', '.05, .10, .06', '.05, .10, .06', '.34, .085, .035', '.44, .21, .04'];   // two colours for each kind, between which its trees and leaves vary
export const KINDS = {
  uniform: { value: table.map(t => new THREE.Vector3(...t)) },
  shape: `uniform vec3 uKind[8]; const vec3 GREEN[8] = vec3[8](${table.map(t => `vec3(${t.slice(3)})`)});
    float middle(int sort, float big) { return big * uKind[sort].z + 1.2; }
    float swap(vec2 span, float own) { return mix(span.x + 9., span.y - 6., fract(own * 29.)); }   // at what distance the card takes over: every tree has its own, so that few are half gone at a time
    float lamp(float size, float own, float height) { return size < 0. && fract(own * 17.) < .6 ? smoothstep(12., 3.5, height) : 0.; }   // trees in the sidewalk, whose size is stored as less than nothing, may stand by a street light
    vec3 green(int sort, float own) { return GREEN[sort] * mix(vec3(.74, .82, .8), vec3(1.14, 1.14, 1.1), own); }
    const vec3 FALL[16] = vec3[16](${FALL.map(c => `vec3(${c})`)});
    /** How far this tree has turned, and how much of its leaves it has lost, at this point of autumn. */
    vec2 autumn(int sort, float own, float fall) { if (sort == ${NEEDLE} || fall <= 0.) return vec2(0.); float late = fract(own * 5.7 + float(sort) * .23); return vec2(clamp(fall * 2.1 - late * 1.1, 0., 1.), clamp(fall * 1.5 - .55 - late * .75, 0., .75)); }
    /** The colour of the leaf with the number one on a tree that has turned so far. */
    vec3 dress(int sort, float own, float one, float turned) { vec3 c = green(sort, own) * (.84 + .32 * one); if (turned <= 0.) return c; float hue = clamp(fract(own * 3.1) * .8 + (one - .5) * .7 + .1, 0., 1.); return mix(c, mix(FALL[sort * 2], FALL[sort * 2 + 1], hue) * (.8 + .4 * one), smoothstep(one * .75, one * .75 + .25, turned)); }`,
};
// What shows on the bark and leaves, from a picture without colours: how light, the leaf's own number, and whether it is wood.
export const READ = `vec3 readLeaf(vec3 t) { float y = dot(t, vec3(.299, .587, .114)); return vec3(y * y * 4.05, clamp((t.b - y) * 1.41 + .5, 0., 1.), clamp((t.r - y) * 2.377 + .5, 0., 1.)); }`;

/** Dimmer and bluer after dark, and warm where a street light is near. */
export const NIGHT = 'totalEmissiveRadiance += diffuseColor.rgb * vec3(1., .7, .42) * .16 * vLamp * (1. - uDay); diffuseColor.rgb *= mix(vec3(.2, .24, .34), vec3(1.), uDay);';
/** One look at the shadow map instead of five: leaves hide the difference, and a dense crown is drawn several times over. */
export const SHADE = THREE.ShaderChunk.shadowmap_pars_fragment.replace(/shadow = \([^;]*vogelDiskSample[^;]*;/, 'shadow = texture( shadowMap, shadowCoord.xyz );');
/** Sunlight that shines through the leaves towards you. */
export const THROUGH = depth => `float against = max(dot(-geometryViewDir, directLight.direction), 0.); reflectedLight.directDiffuse += directLight.color * diffuseColor.rgb * vec3(.40, .42, .17) * ${depth} * (.45 * max(-dot(normal, directLight.direction), 0.) + .08 + against * against * against * .40);`;
// The far cards show small pictures of these models: from three heights, in radians, and two sides. A picture holds how light the leaves are, the way they face, and their cover.
export const LOOKS = [.1, .675, 1.25], PICTURE = { side: 1.24, x: 1 / 2.5, y: 1 / 3.4, low: -2.14 };

// --- growing a tree ----------------------------------------------------------------------
const { sin, cos, max, min, abs, PI } = Math, TURN = 2.39996;
const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], size = a => Math.hypot(...a), unit = a => { const l = size(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const curve = (list, at) => { const u = min(max(at, 0), 1) * (list.length - 1), i = min(Math.floor(u), list.length - 2); return list[i] + (list[i + 1] - list[i]) * (u - i); };
// round: how wide the crown is from its foot to its top. limbs: how many grow from the trunk between `fork` and `top`; rise: how steeply. clumps: the ends of branches, each with `sprays` of leaves, `spray` long. droop: how far they hang.
const LEAST = .2, GROWN = 1.7;   // the share of sprays a tree keeps far away, and how much larger they are
const FORMS = {
  [AIRY]: { round: [.35, .8, 1, .98, .55], limbs: 7, fork: -.95, top: -.1, rise: .5, clumps: 74, sprays: 5, spray: .40, leaf: 0, droop: .12, trunk: .046, bark: ROUGH },
  [PLANE]: { round: [.5, .92, 1, .86, .42], limbs: 9, fork: -.75, top: .5, rise: .35, clumps: 84, sprays: 5, spray: .35, leaf: 1, droop: .05, trunk: .058, bark: PATCHY },
  [EGG]: { round: [.6, 1, .95, .7, .24], limbs: 10, fork: -1, top: .6, rise: .7, clumps: 84, sprays: 5, spray: .35, leaf: 2, droop: 0, trunk: .05, bark: SMOOTH },
  [NARROW]: { round: [.55, .95, 1, .74, .25], limbs: 11, fork: -.95, top: .78, rise: .45, clumps: 74, sprays: 5, spray: .33, leaf: 5, droop: -.1, trunk: .045, bark: SMOOTH },
  [VASE]: { round: [.22, .55, .9, 1, .62], limbs: 7, fork: -1.3, top: -1, rise: 1, clumps: 80, sprays: 5, spray: .35, leaf: 2, droop: .12, trunk: .054, bark: SMOOTH },
  [ROUND]: { round: [.5, .92, 1, .88, .45], limbs: 9, fork: -.95, top: .25, rise: .4, clumps: 84, sprays: 5, spray: .35, leaf: 3, droop: .03, trunk: .058, bark: ROUGH },
  [NEEDLE]: { round: [1, .75, .5, .28, .05], bark: ROUGH },
  [SMALL]: { round: [.45, .88, 1, .9, .5], limbs: 7, fork: -1.4, top: -1.05, rise: .75, clumps: 62, sprays: 5, spray: .39, leaf: 2, droop: .08, trunk: .046, bark: SMOOTH },
};
/** The model of one kind: a list of triangles in the order in which they vanish with distance, the ones that stay longest first. */
function grow(kind, fit) {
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
  const vines = (r, low, high) => { for (let i = 0; i < 26; i++) { const a = i * TURN, t = i / 25, out = [cos(a), 0, sin(a)], y = low + (high - low) * t; spray([out[0] * r, y - .1, out[2] * r], unit([-sin(a) * rnd(-.4, .4), 1, cos(a) * rnd(-.4, .4)]), out, .30, .26 - .08 * t, IVY, rnd(.7, 1.05), unit([out[0], .3, out[2]]), .3); } };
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
    for (let i = 0; i < 4; i++) { const t = i / 3; stem.push([...add([0, F.fork + (up - F.fork) * t, 0], wander(2 + i * .7)), T * (.92 - .7 * t * (F.top > -.9 ? 1 : .3))]); }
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
  const g = new THREE.BufferGeometry(); for (const [name, list, n] of [['position', pos, 3], ['hub', hub, 3], ['normal', nor, 3], ['leaf', leaf, 4], ['face', face, 4]]) g.setAttribute(name, new THREE.Float32BufferAttribute(list, n));
  pieces.sort((a, b) => a[0] - b[0]); const upTo = keep => pieces.reduce((n, [rank, list]) => n + (rank * .9 <= keep ? list.length : 0), 0);   // as the shader does it, below
  const index = new THREE.BufferAttribute(new Uint16Array(pieces.flatMap(p => p[1])), 1); for (const a of [index, ...Object.values(g.attributes)]) a.onUpload(function () { this.array = null; });   // once the graphics card has them, the lists are not needed here
  return { attributes: g.attributes, index, upTo };
}

/** The bed of a tree in the sidewalk, 2.2 m along the curb and 1.4 m deep: soil, and what may stand around it. The fourth number of the paint says which part it is; the shader shows the parts of each tree's kind of bed. */
const SOIL = 0, HOOPS = 1, FENCE = 2, BLOCKS = 3, PLANTS = 4, BLOOM = 5;
function pit() {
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
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('paint', new THREE.Float32BufferAttribute(col, 4)); g.setIndex(idx); return g;
}

// --- showing the ones in view ---------------------------------------------------------------
const LEVELS = [0, 2, 3.2, 4.9];   // where the lists of trees begin, in times `whole`
const AROUND = new THREE.Sphere(new THREE.Vector3(), 400);   // three.js asks for it, though these are always drawn
const RING = 8, RINGS = 40;   // metres; trees are put in rings around the camera, nearest first, so that what they hide costs little
export class NearTrees {
  constructor(trees, renderer) {
    this.trees = trees; this.renderer = renderer; this.small = trees.small; this.object = new THREE.Group(); this.far = { value: new THREE.Vector2(-2, -1) };   // where the flat cards begin to show, and are all there
    this.reach = this.small ? 100 : 250; this.whole = this.small ? 9 : 20; this.most = this.small ? 45000 : 200000; this.out = 0; this.full = { value: this.whole }; this.tended = this.small ? 24 : 70; this.close = { value: this.tended }; this.sheet = { value: new THREE.ExternalTexture() }; this.wind = { value: 0 }; this.pictures = { value: null };
    this.at = new THREE.Vector3(1e9, 0, 0); this.turn = new THREE.Quaternion(); this.view = new THREE.Matrix4(); this.frustum = new THREE.Frustum(); this.visit = 0; this.empty();
    renderer?.domElement.addEventListener('webglcontextrestored', () => this.release());
  }
  empty() { this.found = new Float32Array(1024 * 6); this.order = null; this.lists = []; this.models = this.pits = this.target = null; this.about = {}; }
  /** The pictures: a dozen layers, each with its own smaller copies. Phones get a file of half the size. */
  async load() {
    const { visit } = this, side = this.small ? 256 : 512, own = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }, tiles = [];
    await inTurn(`${this.trees.base}leaves${this.small ? '-small' : ''}.webp`, async file => { const all = await createImageBitmap(file, own); for (const i of [0, 1, 2, 3, 4, 5, 8, 9, 10, 6, 7, 11]) tiles.push(await createImageBitmap(all, i % 4 * side, Math.floor(i / 4) * side, side, side, own)); all.close(); });
    if (visit !== this.visit) return tiles.forEach(im => im.close());   // let go of in the meantime
    const gl = this.renderer.getContext(), T = gl.TEXTURE_2D_ARRAY, t = gl.createTexture(), state = this.renderer.state;
    state.bindTexture(T, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.texStorage3D(T, side === 512 ? 10 : 9, gl.RGBA8, side, side, SHEETS); tiles.forEach((im, i) => { gl.texSubImage3D(T, 0, 0, 0, i, side, side, 1, gl.RGBA, gl.UNSIGNED_BYTE, im); im.close(); }); gl.generateMipmap(T);
    gl.texParameteri(T, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(T, gl.TEXTURE_MAG_FILTER, gl.LINEAR); const more = gl.getExtension('EXT_texture_filter_anisotropic'); if (more) gl.texParameterf(T, more.TEXTURE_MAX_ANISOTROPY_EXT, this.small ? 2 : 4); state.unbindTexture(); this.sheet.value.sourceTexture = t; shared.uLeaves.value = this.sheet.value;
    this.build(); this.draw(); this.ready = this.stale = this.trees.changed = true;
  }
  /** Give the pictures, models and lists back. start() makes them anew. */
  release() {
    this.visit++; this.asked = this.ready = false; const t = this.sheet.value.sourceTexture; if (t) this.renderer.getContext().deleteTexture(t); this.sheet.value.sourceTexture = this.pictures.value = null; this.target?.dispose();
    if (this.pits) for (const l of [...this.lists, this.pits]) l.mesh.geometry.dispose(); this.object.clear(); this.empty(); this.out = 0;
  }
  build() {
    if (!this.material) this.paint(); const mat = this.material, soil = this.soil;
    this.models = Array.from({ length: 8 }, (_, k) => grow(k)); this.lists = [];
    // One list of trees for each kind and distance: what is further away needs only the first part of the triangles.
    LEVELS.forEach(level => this.models.forEach((m, k) => {
      const n = m.upTo(level ? min(1, 1 / (level - 4 / (this.whole * .6))) : 1), g = new THREE.InstancedBufferGeometry(); Object.assign(g.attributes, m.attributes); g.setIndex(m.index); g.setDrawRange(0, n); g.instanceCount = 0; g.boundingSphere = AROUND; const mesh = new THREE.Mesh(g, mat); mesh.frustumCulled = false; mesh.receiveShadow = !this.small; mesh.visible = false; this.object.add(mesh); this.lists.push({ mesh, tris: n / 3, n: 0, room: 0 });
    }));
    this.cost = LEVELS.map((_, i) => this.lists.slice(i * 8, i * 8 + 8).reduce((a, l) => a + l.tris / 8, 0));   // triangles to a tree at each level
    const g = new THREE.InstancedBufferGeometry(), p = pit(); Object.assign(g.attributes, p.attributes); g.setIndex(p.index); g.boundingSphere = AROUND; this.pits = { mesh: new THREE.Mesh(g, soil), tris: p.index.count / 3, n: 0, room: 0 }; this.pits.mesh.frustumCulled = false; this.pits.mesh.receiveShadow = true; this.object.add(this.pits.mesh);
  }
  paint() {
    const mat = this.material = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide, alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
    mat.onBeforeCompile = s => {
      Object.assign(s.uniforms, { uSize: this.trees.size, uKind: KINDS.uniform, uFar: this.far, uFull: this.full, uWind: this.wind, uLeaves: this.sheet, uDay: shared.uDay, uFall: shared.uFall, uSunWay: shared.uSunWay });
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
        attribute vec4 tree, leaf, face; attribute vec3 hub; uniform float uSize, uFull, uWind, uFall; uniform vec2 uFar; varying vec4 vAt; varying vec3 vTint, vTint2, vLit; varying float vFade, vSunny, vLamp, vLost, vPick; uniform vec3 uSunWay; ${KINDS.shape}`).replace('#include <begin_vertex>', `
        int sort = int(tree.w) & 7, sheet = int(leaf.z + .5); float own = fract(tree.w), lift = floor(tree.w / 8.) * .1, big = abs(tree.z) * .88 * uSize, mid = middle(sort, big), foot = max(mid - big * uKind[sort].y, .4), top = mid + big * uKind[sort].y, a = own * 61.; mat2 turn = mat2(cos(a), sin(a), -sin(a), cos(a));
        bool wood = sheet >= ${ROUGH} && sheet <= ${SMOOTH}, spray = !wood; vec3 mirror = vec3(fract(own * 23.) < .5 ? 1. : -1., 1., 1.), eye = cameraPosition - modelMatrix[3].xyz - vec3(0., lift, 0.); float far = distance(eye, vec3(tree.x, mid, tree.y)), keep = clamp(uFull / far, ${LEAST.toFixed(2)}, 1.), rank = face.w;
        float shown = clamp(rank < 0. ? (.1 - rank * .9 - keep) * 10. : (keep - rank * .9) * 10., 0., 1.), grown = spray ? shown * min(inversesqrt(keep), ${GROWN}) : shown, pick = fract(dot(hub, vec3(17.3, 9.1, 23.7)));
        vec2 season = autumn(sort, own, uFall); if (sheet == ${IVY}) { season = vec2(0.); grown = tree.z > 0. && fract(own * 37.) < .10 ? shown : 0.; } else if (sheet < ${ROUGH} && fract(pick * 7.3) < season.y * .75) sheet = ${BARE};
        vec3 at = hub * mirror; at.xz *= wood && hub.y < -1. ? 1. : 1. + .13 * sin(hub.y * 2.6 + own * 90.) * smoothstep(-1., -.4, hub.y); if (spray) at *= 1. - .10 * (max(grown, 1.) - 1.) * step(-.9, hub.y);   // larger sprays move inwards, or the crown would swell; and no two crowns bulge alike
        at.xz = turn * at.xz * uKind[sort].x * big; at.y = at.y < -1. ? (at.y + 2.) * foot : foot + (at.y + 1.) * .5 * (top - foot); at.xz += tree.xy;
        vec3 out3 = position * mirror * big, look = eye - at; float close = length(look); vec3 f = face.xyz * mirror; f.xz = turn * f.xz; float facing = spray ? abs(dot(f, look)) / close : 1.;
        if (spray) grown *= smoothstep(1.2, 2.6, close) * smoothstep(.17, .5, facing);   // sprays right in front of the camera, or seen from the side, are not drawn
        out3.xz = turn * out3.xz; float bend = at.y / 14.; vec3 transformed = at + out3 * grown;
        transformed.xz += vec2(.8, .55) * bend * bend * (.16 * sin(uWind * .8 + (tree.x + tree.y) * .06) + .06 * sin(uWind * 1.9 + own * 40.));
        if (sheet < ${ROUGH} || sheet == ${BARE}) transformed += vec3(.7, .5, -.6) * (1. - leaf.y) * big * .022 * sin(uWind * (2.2 + pick) + pick * 40. + own * 9.);
        vAt = vec4(leaf.xy, float(sheet), leaf.w); vec3 lit = normal * mirror; lit.xz = turn * lit.xz; vLit = mat3(viewMatrix) * lit; vFade = (1. - smoothstep(0., 5., far - swap(uFar, own))) * (spray ? 1. : smoothstep(.8, 2., close)); { vec3 h = (hub * mirror + (spray ? position * mirror * grown * .7 : vec3(0.))) * .9; h.xz = turn * h.xz; float b = dot(h, uSunWay), deep = -b + sqrt(max(b * b + 1. - dot(h, h), 0.)); vSunny = hub.y < -1.1 ? 1. : .12 + .88 * exp(-1.9 * max(deep - .12, 0.)); }   // how much sun is left after its way through the crown
        vLamp = lamp(tree.z, own, transformed.y); vLost = season.y * .8; vPick = pick; transformed.y += lift;
        float hue = mix(.86, 1.14, pick); if (wood) vTint = vTint2 = mix(vec3(1.05), vec3(.80, .77, .72), own); else if (sheet == ${IVY}) { vTint = vec3(.030, .068, .020) * hue; vTint2 = vec3(.050, .105, .028) * hue; } else { vTint = dress(sort, own, .12, season.x) * hue; vTint2 = dress(sort, own, .88, season.x) * hue; }`);
      s.fragmentShader = s.fragmentShader.replace('#include <shadowmap_pars_fragment>', SHADE).replace('#include <common>', `#include <common>\nuniform lowp sampler2DArray uLeaves; uniform float uDay; varying vec4 vAt; varying vec3 vTint, vTint2, vLit; varying float vFade, vSunny, vLamp, vLost, vPick; ${READ}`).replace('#include <color_fragment>', `
        vec4 t = texture(uLeaves, vAt.xyz, -.6); int sheet = int(vAt.z + .5); bool wood = sheet >= ${ROUGH} && sheet <= ${SMOOTH}; float solid = 1., thin = 1.; vec3 c;
        if (wood) c = t.rgb * t.rgb * vTint;
        else {   // from close by a leaf has a sharp edge; where many share a pixel, they cover as much of it as the picture says
          vec3 l = readLeaf(t.rgb); float grain = log2(max(length(fwidth(vAt.xy)) * float(textureSize(uLeaves, 0).x), 1.)), many = clamp(grain * .36, 0., 1.); solid = mix(clamp((t.a - .45) / max(fwidth(t.a), .12) + .5, 0., 1.), clamp(t.a * 1.25 + (fract(vPick + 52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) - .5) * .30, 0., 1.), many); thin = 1. - l.z;
          c = mix(mix(vTint, vTint2, l.y), vec3(.115, .088, .066), l.z) * l.x; if (vLost > 0. && sheet != ${BARE}) solid *= max(smoothstep(vLost - .06, vLost + .06, l.y), smoothstep(.4, .7, l.z)); }
        solid *= clamp((vFade * 1.25 - fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715))))) * 4., 0., 1.); if (solid < .08) discard;
        diffuseColor = vec4(c * vAt.w, solid); ${NIGHT}`)
        .replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(vLit), nonPerturbedNormal = normal;')
        .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
        if (!wood) { ${THROUGH(this.small ? 'thin * .5' : 'thin')} reflectedLight.indirectDiffuse += diffuseColor.rgb * irradiance * vec3(.20, .20, .06) * thin * max(-dot(geometryViewDir, viewMatrix[1].xyz), 0.); } reflectedLight.directDiffuse *= vSunny;`); };
    const soil = this.soil = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide }); soil.onBeforeCompile = s => {
      Object.assign(s.uniforms, { uDay: shared.uDay, uFall: shared.uFall, uClosest: this.close }); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 tree, paint; uniform float uClosest, uFall; varying vec4 vPaint; varying vec2 vSoil;').replace('#include <begin_vertex>', `
        float bed = fract(tree.w * 41.7) * 10.; int part = int(paint.a + .5); bool hoops = bed > 3. && bed < 5.5, fence = bed > 5.5 && bed < 8., blocks = bed > 8., green = fract(tree.w * 17.3) < .42;
        vec3 transformed = position; if (part == ${HOOPS} && !hoops || part == ${FENCE} && !fence || part == ${BLOCKS} && !blocks || part >= ${PLANTS} && !green) transformed = vec3(0.); transformed *= clamp((uClosest - distance(cameraPosition, modelMatrix[3].xyz + vec3(tree.x, 0., tree.y))) / 12., 0., 1.); vSoil = transformed.xz; float c = cos(tree.z), d = sin(tree.z); transformed.xz = mat2(c, d, -d, c) * transformed.xz; transformed += vec3(tree.x, 0., tree.y); vPaint = paint;
        if (part == ${BLOOM}) { float h = fract(tree.w * 71.); vPaint.rgb = h < .3 ? vec3(.62, .05, .06) : h < .55 ? vec3(.70, .62, .60) : h < .8 ? vec3(.68, .40, .03) : vec3(.33, .08, .42); }`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uDay; varying vec4 vPaint; varying vec2 vSoil; float speck(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5); }').replace('#include <color_fragment>', `diffuseColor.rgb = vPaint.rgb;
        if (vPaint.a < .5) { float near = clamp(.03 / max(length(fwidth(vSoil)), .001), 0., 1.), edge = max(abs(vSoil.x) - ${1.1 - .05}, abs(vSoil.y) - ${.7 - .05}); diffuseColor.rgb *= mix(1., .45 + 1.1 * speck(floor(vSoil * 34.)), near) * mix(1., .75 + .5 * speck(floor(vSoil * 9.)), .8); if (speck(floor(vSoil * 21.) + 7.) > .93) diffuseColor.rgb *= 1. + 1.6 * near; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.21, .20, .185), smoothstep(-.01, .01, edge)); }
        diffuseColor.rgb *= mix(vec3(.2, .24, .34), vec3(1.), uDay);`); };
  }
  /** Take the small pictures for the far cards. */
  draw() {
    const { renderer } = this, wide = this.small ? 64 : 128, high = wide * 1.5, target = this.target = new THREE.WebGLArrayRenderTarget(wide, high, 48, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter }), room = this.pictures.value = target.texture;
    const mat = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { uLeaves: this.sheet, uKind: { value: null }, uRight: { value: null }, uUp: { value: null }, uOut: { value: null } }, vertexShader: `attribute vec4 leaf, face; attribute vec3 hub; uniform vec3 uKind, uRight, uUp, uOut; varying vec4 vAt; varying vec3 vLie; varying float vFacing;
        void main() { bool spray = leaf.z < ${ROUGH - .5}; vec3 p = hub + position * (leaf.z > ${IVY - .5} ? 0. : 1.) / uKind.xyx; vAt = leaf; vLie = vec3(dot(normal, uRight), dot(normal, uUp), dot(normal, uOut)); vFacing = spray ? smoothstep(.12, .34, abs(dot(face.xyz, uOut))) : 1.; gl_Position = vec4(dot(p, uRight) * ${2 * PICTURE.x}, (dot(p, uUp) - ${PICTURE.low}) * ${2 * PICTURE.y} - 1., -dot(p, uOut) * .3, 1.); }`,
      fragmentShader: `uniform lowp sampler2DArray uLeaves; varying vec4 vAt; varying vec3 vLie; varying float vFacing; ${READ}
        void main() { vec4 t = texture(uLeaves, vAt.xyz); bool wood = vAt.z > ${ROUGH - .5}; if (!wood && t.a * vFacing * 1.7 < fract(52.9829189 * fract(dot(gl_FragCoord.xy + vAt.w * 90., vec2(.06711056, .00583715))))) discard; vec3 n = normalize(vLie); if (n.z < 0.) n = normalize(vec3(n.xy, .02)); gl_FragColor = vec4(vAt.w * (wood ? dot(t.rgb * t.rgb, vec3(.8)) : readLeaf(t.rgb).x) * .5, n.xy * .5 + .5, 1.); }` });
    const scene = new THREE.Scene(), eye = new THREE.Camera(), was = renderer.getRenderTarget(), clear = renderer.getClearAlpha(), u = mat.uniforms; renderer.setClearAlpha(0);
    this.models.forEach((m, k) => {
      const g = new THREE.BufferGeometry(); Object.assign(g.attributes, m.attributes); g.setIndex(m.index); g.boundingSphere = AROUND; const mesh = new THREE.Mesh(g, mat); mesh.frustumCulled = false; scene.add(mesh); u.uKind.value = KINDS.uniform.value[k];
      for (let i = 0; i < 6; i++) { const a = i < 3 ? .4 : 2.2, e = LOOKS[i % 3]; u.uOut.value = new THREE.Vector3(cos(e) * sin(a), sin(e), cos(e) * cos(a)); u.uRight.value = new THREE.Vector3(cos(a), 0, -sin(a)); u.uUp.value = new THREE.Vector3().crossVectors(u.uOut.value, u.uRight.value); room.mipmapsAutoUpdate = k === 7 && i === 5; renderer.setRenderTarget(target, k * 6 + i); renderer.clear(); renderer.render(scene, eye); }
      scene.remove(mesh); g.attributes = {}; g.setIndex(null); g.dispose();   // the model's own lists stay
    });
    renderer.setRenderTarget(was); renderer.setClearAlpha(clear); mat.dispose();
  }
  start() { if (!this.asked) { this.asked = true; const { visit } = this; this.load().catch(e => { console.warn('Leaves did not load', e); setTimeout(() => { if (visit === this.visit) this.asked = false; }, 20000); }); } }
  /** Make room for n trees in a list. three.js remembers how many the first one held, and must forget it. */
  fit(l, n) { if (n > l.room) { l.room = Math.ceil(n * 1.5) + 8; const a = l.data = new THREE.InstancedBufferAttribute(new Float32Array(l.room * 4), 4); a.setUsage(THREE.DynamicDrawUsage); l.mesh.geometry.setAttribute('tree', a); l.mesh.geometry._maxInstanceCount = undefined; } l.n = 0; }

  /** Pick the trees in view near the camera, again only after it has moved or turned a little. */
  update(camera, dt) {
    this.camera = camera;
    const p = camera.position, low = p.y < this.reach + 25, e = camera.projectionMatrix.elements, lens = e[0] * 31 + e[5] + this.trees.share, slow = this.trees.most < 1 ? .6 : 1;
    const goal = low ? min(this.reach * slow, this.goal ?? 1e9) : 0, far = this.out += max(-dt * 90, min(dt * 90, goal - this.out)); this.far.value.set(far * .84, max(far, .01)); this.full.value = min(this.whole * slow, far * .25); this.close.value = min(this.tended * slow, far * .5);
    if (!this.stale && lens === this.lens && far === this.last && p.distanceToSquared(this.at) < 9 && this.turn.dot(camera.quaternion) ** 2 > .9998) return;
    this.stale = false; this.lens = lens; this.last = far; this.at.copy(p); this.turn.copy(camera.quaternion); this.pick(far, low);
    // Too many of them: come a little closer next time.
    let sum = 0, r = 0; for (; r < RINGS && sum <= this.most; r++) sum += this.rings[r] * this.cost[this.level((r + .5) * RING)]; const now = this.goal ?? 1e9, fits = this.reach * slow;
    if (sum > this.most) this.goal = min(now, max(r - 1, 6) * RING);
    else if (now < fits && far >= now) { const next = far * Math.sqrt(this.most / max(sum, 1)); if (next > now + 24) this.goal = next < fits ? next - 12 : 1e9; }   // room for more: as much further as the trees so far suggest
  }
  level(d) { const t = d / this.full.value; return t < LEVELS[1] ? 0 : t < LEVELS[2] ? 1 : t < LEVELS[3] ? 2 : 3; }
  pick(far, on) {
    const { trees, frustum, rings = this.rings = new Float32Array(RINGS + 1), lists } = this, p = this.at, X = Math.round(p.x / 64) * 64, Z = Math.round(p.z / 64) * 64, limit = far + 5, full = this.close.value + 4, last = LEVELS.length * 8; let n = 0; rings.fill(0);
    if (on && far > 1) {
      frustum.setFromProjectionMatrix(this.view.multiplyMatrices(this.camera.projectionMatrix, this.camera.matrixWorldInverse)); const [A, B, C, D] = frustum.planes, half = trees.size.value * .88;
      for (const c of trees.cells.values()) for (const t of c.parts) {
        if (!t.mesh.visible || Math.hypot(max(t.x - p.x, 0, p.x - t.x - t.side), max(t.y + p.z, 0, -p.z - t.y - t.side)) > limit) continue; const mx = t.mesh.position.x, mz = t.mesh.position.z, many = min(Math.ceil(t.n * trees.share), t.n), a = t.t;
        for (let i = 0; i < many; i++) {
          const x = a[i * 4] + mx, z = a[i * 4 + 1] + mz, dx = x - p.x, dz = z - p.z; if (dx > limit || dx < -limit || dz > limit || dz < -limit) continue; const w = a[i * 4 + 3], big = abs(a[i * 4 + 2]) * half, y = big * table[w & 7][2] + 1.2 + (w >> 3) * .1, d = Math.hypot(dx, y - p.y, dz); if (d > limit) continue;
          const room = -(big * 2.1 + 3 + d * .035); if (A.normal.x * x + A.normal.y * y + A.normal.z * z + A.constant < room || B.normal.x * x + B.normal.y * y + B.normal.z * z + B.constant < room || C.normal.x * x + C.normal.y * y + C.normal.z * z + C.constant < room || D.normal.x * x + D.normal.y * y + D.normal.z * z + D.constant < room) continue;
          if ((n + 1) * 6 > this.found.length) { const more = new Float32Array(this.found.length * 2); more.set(this.found); this.found = more; }
          const o = n++ * 6, f = this.found; f[o] = d; f[o + 1] = x - X; f[o + 2] = z - Z; f[o + 3] = a[i * 4 + 2]; f[o + 4] = w; f[o + 5] = a[i * 4 + 2] < 0 && d < full ? 1 : 0; rings[min(d / RING | 0, RINGS - 1)]++; if (f[o + 5]) { t.turn ||= new Float32Array(t.n).fill(9); if (t.turn[i] === 9) t.turn[i] = this.street(t.cell, a[i * 4], -a[i * 4 + 1]); f[o + 5] = 1 + t.turn[i] + PI; }
        }
      }
    }
    // Nearest ring first.
    const f = this.found, order = this.order?.length >= n ? this.order : this.order = new Uint32Array(n * 2 + 64), start = new Uint32Array(RINGS + 1), count = new Uint32Array(last + 1); for (let i = 0; i < n; i++) start[min(f[i * 6] / RING | 0, RINGS - 1) + 1]++; for (let r = 0; r < RINGS; r++) start[r + 1] += start[r];
    for (let i = 0; i < n; i++) { const d = f[i * 6]; order[start[min(d / RING | 0, RINGS - 1)]++] = i; count[this.level(d) * 8 + (f[i * 6 + 4] & 7)]++; if (f[i * 6 + 5]) count[last]++; }
    lists.forEach((l, i) => this.fit(l, count[i])); this.fit(this.pits, count[last]);
    for (let q = 0; q < n; q++) {
      const o = order[q] * 6, l = lists[this.level(f[o]) * 8 + (f[o + 4] & 7)], at = l.n++ * 4, a = l.data.array; a[at] = f[o + 1]; a[at + 1] = f[o + 2]; a[at + 2] = f[o + 3]; a[at + 3] = f[o + 4];
      if (f[o + 5]) { const at = this.pits.n++ * 4, a = this.pits.data.array; a[at] = f[o + 1]; a[at + 1] = f[o + 2]; a[at + 2] = f[o + 5] - 1 - PI; a[at + 3] = f[o + 4] % 1; }
    }
    let tris = 0; for (const l of [...lists, this.pits]) { l.mesh.visible = l.n > 0; l.mesh.position.set(X, 0, Z); l.mesh.geometry.instanceCount = l.n; tris += l.n * l.tris; if (l.n) { l.data.clearUpdateRanges(); l.data.addUpdateRange(0, l.n * 4); l.data.needsUpdate = true; } } this.about = { trees: n, levels: LEVELS.map((_, i) => lists.slice(i * 8, i * 8 + 8).reduce((a, l) => a + l.n, 0)), pits: this.pits.n, tris, far: Math.round(far) };
  }
  /** Which way the nearest street runs, for the pit of a tree at (x, y) in square c: the open side looks at the curb. */
  street(c, x, y) {
    if (!this.roads) return 0; if (!c.streets) { c.streets = []; for (const [, , ...v] of this.roads[c.k] || []) { let px = 0, py = 0; for (let q = 0; q < v.length; q += 2) { const nx = px + v[q] / 10, ny = py + v[q + 1] / 10; if (q) c.streets.push(px - c.i * 2000, py - c.j * 2000, nx - px, ny - py); px = nx; py = ny; } } }
    let best = 1e9, turn = 0; const s = c.streets; for (let i = 0; i < s.length; i += 4) { const X = x - s[i], Y = y - s[i + 1], u = min(max((X * s[i + 2] + Y * s[i + 3]) / (s[i + 2] ** 2 + s[i + 3] ** 2 + 1e-6), 0), 1), a = X - s[i + 2] * u, b = Y - s[i + 3] * u, d = a * a + b * b; if (d < best) { best = d; const side = s[i + 2] * Y - s[i + 3] * X > 0 ? PI : 0; turn = Math.atan2(-s[i + 3], s[i + 2]) + side; } } return turn;
  }
}
