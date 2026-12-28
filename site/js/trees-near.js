// The trees close to the camera: a trunk, branches and a hundred sprays of real leaves, one model for each kind of tree, grown here in code.
// The pictures of leaves and bark are in site/data/leaves.webp, made by tools/trees/leaves.py.
//
// A model is measured in crowns: the crown reaches from -1 to 1 in every direction, and the trunk stands on the ground at y = -2. Each tree stretches it to its own size.
// Every tree is drawn whole up to `whole` metres from the camera. On the way there most sprays shrink away while the others grow into their place, so the simple model that takes over looks the same.
// Further out, at `far`, that one gives way to the flat card of trees.js, pixel by pixel.
import * as THREE from 'three';
import { shared } from './railway.js';

const AIRY = 0, PLANE = 1, EGG = 2, NARROW = 3, VASE = 4, ROUND = 5, NEEDLE = 6, SMALL = 7;   // honeylocust; London plane; pear and linden; ginkgo; zelkova and elm; oak and maple; needle trees; cherry
const table = [   // width, height and middle of the crown (in half crowns), and its green
  [1.08, .95, 1.62, .128, .172, .046], [1.08, 1.3, 1.92, .096, .143, .046], [.86, 1.2, 1.62, .066, .118, .036], [.68, 1.5, 1.85, .112, .165, .046], [1.12, 1.08, 1.68, .082, .137, .040], [1.05, 1.12, 1.55, .078, .126, .038], [.7, 1.7, 1.75, .055, .110, .062], [1.02, .88, 1.35, .088, .132, .044]];
export const KINDS = {
  uniform: { value: table.map(t => new THREE.Vector3(...t)) },
  shape: `uniform vec3 uKind[8]; const vec3 GREEN[8] = vec3[8](${table.map(t => `vec3(${t.slice(3)})`)});
    float middle(int sort, float big) { return big * uKind[sort].z + 1.2; }
    float swap(vec2 span, float own) { return mix(span.x + 9., span.y - 6., fract(own * 29.)); }   // at what distance the card takes over: every tree has its own, so that few are half gone at a time
    float lamp(float size, float own, float height) { return size < 0. && fract(own * 17.) < .6 ? smoothstep(12., 3.5, height) : 0.; }   // trees in the sidewalk, whose size is stored as less than nothing, may stand by a street light
    vec3 green(int sort, float own) { return GREEN[sort] * mix(vec3(.72, .8, .8), vec3(1.3, 1.18, 1.12), own); }`,
};

/** Dimmer and bluer after dark, and warm where a street light is near. */
export const NIGHT = 'totalEmissiveRadiance += diffuseColor.rgb * vec3(1., .7, .42) * .16 * vLamp * (1. - uDay); diffuseColor.rgb *= mix(vec3(.2, .24, .34), vec3(1.), uDay);';
/** One look at the shadow map instead of five: leaves hide the difference, and a dense crown is drawn several times over. */
export const SHADE = THREE.ShaderChunk.shadowmap_pars_fragment.replace(/shadow = \([^;]*vogelDiskSample[^;]*;/, 'shadow = texture( shadowMap, shadowCoord.xyz );');
/** Sunlight that shines through the leaves towards you. */
export const THROUGH = depth => `float against = max(dot(-geometryViewDir, directLight.direction), 0.); reflectedLight.directDiffuse += directLight.color * diffuseColor.rgb * vec3(.34, .46, .12) * ${depth} * (.35 * max(-dot(normal, directLight.direction), 0.) + against * against * against * .7);`;
// The far cards show small pictures of these models: from three heights, in radians, and two sides. A picture holds how light the leaves are, the way they face, and their cover.
export const LOOKS = [.1, .675, 1.25], PICTURE = { side: 1.24, x: 1 / 2.5, y: 1 / 3.4, low: -2.14 };

// --- growing a tree ----------------------------------------------------------------------
const { sin, cos, max, min, abs, PI } = Math, TURN = 2.39996;
const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], size = a => Math.hypot(...a), unit = a => { const l = size(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const curve = (list, at) => { const u = min(max(at, 0), 1) * (list.length - 1), i = min(Math.floor(u), list.length - 2); return list[i] + (list[i + 1] - list[i]) * (u - i); };
// round: how wide the crown is from its foot to its top. masses: how many clumps of leaves, and how large. sprays: per clump. fork: where the trunk splits; top: how far it runs on.
const GROWN = 1.6;   // how much larger the sprays of the simple version are
const FORMS = {
  [AIRY]: { round: [.35, .8, 1, .98, .55], masses: 14, mass: .42, flat: .66, sprays: 8, spray: .62, leaf: [0], fork: -.95, top: -.3, trunk: .048, rise: .25 },
  [PLANE]: { round: [.5, .92, 1, .86, .42], masses: 16, mass: .43, flat: .9, sprays: 9, spray: .54, leaf: [1], fork: -.7, top: .45, trunk: .06, rise: .1 },
  [EGG]: { round: [.6, 1, .95, .7, .24], masses: 14, mass: .44, flat: .95, sprays: 10, spray: .54, leaf: [2, 5], fork: -.95, top: .6, trunk: .05, rise: .45 },
  [NARROW]: { round: [.55, .95, 1, .74, .25], masses: 14, mass: .44, flat: .9, sprays: 8, spray: .5, leaf: [2, 5, 2], fork: -.9, top: .75, trunk: .045, rise: .55 },
  [VASE]: { round: [.22, .55, .9, 1, .62], masses: 15, mass: .42, flat: .8, sprays: 9, spray: .54, leaf: [2, 5, 2], fork: -1.25, top: -.9, trunk: .055, rise: -.1 },
  [ROUND]: { round: [.5, .92, 1, .88, .45], masses: 16, mass: .44, flat: .85, sprays: 9, spray: .54, leaf: [3, 1, 3], fork: -.95, top: .1, trunk: .058, rise: .05 },
  [SMALL]: { round: [.45, .88, 1, .9, .5], masses: 11, mass: .46, flat: .8, sprays: 9, spray: .6, leaf: [2, 5], fork: -1.35, top: -1, trunk: .045, rise: .1 },
};
/** The model of one kind: the simple version first in the list of triangles, then what makes it whole. */
function grow(kind, fit) {
  let seed = kind * 7919 + 17; const rnd = (a = 0, b = 1) => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return a + (b - a) * (seed >>> 8) / 0x7fffff; }, some = k => [rnd(-k, k), rnd(-k, k), rnd(-k, k)];
  const pos = [], hub = [], nor = [], leaf = [], face = [], parts = [[], []], bark = kind === PLANE ? 7 : 6;
  const place = p => fit ? [p[0] * fit[0], fit[1] + p[1] * fit[2], p[2] * fit[0]] : p;
  const point = (o, h, n, l, f) => { pos.push(...o); hub.push(h[0], h[1], h[2]); nor.push(...n); leaf.push(...l); face.push(...f); return pos.length / 3 - 1; };
  /** A branch along points [x, y, z, thickness]. */
  const branch = (path, sides, part, dark) => {
    let rows = [], v = 0; path.forEach((p, i) => {
      const a = path[max(i - 1, 0)], b = path[min(i + 1, path.length - 1)], along = unit(add(b, a, -1)), u = unit(cross(along, abs(along[1]) > .9 ? [1, 0, 0] : [0, 1, 0])), w = cross(along, u); if (i) v += size(add(p, path[i - 1], -1)) * 2.6; const row = [];
      for (let s = 0; s <= sides; s++) { const t = s / sides * PI * 2, n = add([u[0] * cos(t), u[1] * cos(t), u[2] * cos(t)], w, sin(t)); row.push(point(n.map(x => x * p[3]), p, n, [s / sides, v, bark, dark(p)], [0, 1, 0, part * 2])); } rows.push(row);
    });
    for (let i = 1; i < rows.length; i++) for (let s = 0; s < sides; s++) parts[part].push(rows[i - 1][s], rows[i - 1][s + 1], rows[i][s + 1], rows[i - 1][s], rows[i][s + 1], rows[i][s]);
  };
  /** A flat spray of leaves that starts at p and points along d; n is where it faces, light the direction it is lit from. */
  const spray = (p, d, n, long, wide, layer, dark, light, part) => {
    p = place(p); if (fit) { long *= fit[3]; wide *= fit[3]; }
    const side = unit(cross(d, n)), f = cross(side, d), flip = rnd() < .5, from = layer === 5 ? -.5 : -.12, at = [];
    for (const [u, v] of [[0, 0], [1, 0], [1, 1], [0, 1]]) at.push(point(add(d.map(x => x * (v + from) * long), side, (u - .5) * wide), p, light, [flip ? 1 - u : u, 1 - v, layer, dark], [...f, part * 2 + 1]));
    parts[part].push(at[0], at[1], at[2], at[0], at[2], at[3]);
  };
  const shade = p => .5 + .5 * (1 - min(max((p[1] + 1.5) / .8, 0), 1)), F = FORMS[kind], lean = [rnd(-.05, .05), 0, rnd(-.05, .05)];
  if (kind === NEEDLE) {
    branch([[0, -2, 0, .07], [0, -1.9, 0, .055], [0, -.9, 0, .045], [0, .8, 0, .006]], 5, 0, shade);
    for (let l = 0, n = 0; l < 16; l++) {
      const y = -.93 + 1.75 * Math.pow(l / 15, .92), long = .14 + .7 * Math.pow(1 - (y + .95) / 2, .85), many = Math.round(4 + 5 * (1 - l / 15));
      for (let q = 0; q < many; q++) { const a = n++ * TURN + rnd(-.2, .2), out = [cos(a), 0, sin(a)], d = unit([out[0], -.22 + .6 * (l / 15) ** 2 + rnd(-.1, .1), out[2]]), n0 = unit(add(add([0, 1, 0], some(.35)), cross(d, [0, 1, 0]), (n % 2 ? 1 : -1) * rnd(.4, 2.2))), core = n % 3 === 0; spray([out[0] * .02, y + rnd(-.09, .09), out[2] * .02], d, n0, long * rnd(.95, 1.2), long * (core ? 1.15 : 1.0), 4, rnd(.72, 1.05) * (.75 + .25 * l / 15), unit([out[0], .55, out[2]]), core ? 0 : 1); }
    }
    for (let q = 0; q < 3; q++) spray([0, .62, 0], unit([rnd(-.1, .1), 1, rnd(-.1, .1)]), unit([cos(q), 0, sin(q)]), .4, .26, 4, 1, [0, 1, 0], q ? 1 : 0);
  } else {
    const wide = y => curve(F.round, (y + 1) / 2), fork = [lean[0], F.fork, lean[2]], stem = [[0, -2, 0, F.trunk * 1.5], [0, -1.93, 0, F.trunk * 1.1], [lean[0] * .4, -1.45, lean[2] * .4, F.trunk], [...fork, F.trunk * .86]]; if (F.top > F.fork + .3) stem.push([lean[0] * -1, F.top, lean[2] * -1, .012]); branch(stem, 6, 0, shade);
    for (let m = 0; m < F.masses; m++) {
      const last = m === F.masses - 1, y = last ? .98 - F.mass * F.flat : -.72 + F.mass * F.flat * .6 + (m + rnd(-.3, .3)) / (F.masses - 2) * (1.55 - F.mass * F.flat * 1.2), a = m * TURN + rnd(-.25, .25), far = last ? .06 : max(wide(y) - F.mass * .66, .1) * (m % 4 === 2 ? .3 : rnd(.84, 1.06)), c = [cos(a) * far, y, sin(a) * far], held = place(c), big = F.mass * rnd(.86, 1.14), out = unit(c);
      // The limb that carries this clump: off the trunk, or up from the fork.
      const low = [lean[0], min(max(held[1] - .35 - .5 * far, F.fork), max(F.top - .1, F.fork)), lean[2]], bend = add([(low[0] + held[0]) / 2, (low[1] + held[1]) / 2, (low[2] + held[2]) / 2], kind === VASE ? [-c[0] * .22, .16, -c[2] * .22] : [c[0] * .1, -.07, c[2] * .1]), thick = F.trunk * (kind === VASE || kind === AIRY ? .56 : .42);
      branch([[...low, thick], [...bend, thick * .62], [...add(held, out, big * .25), .006]], 3, 1, shade); if (m % 2 === 0) { const w = unit(cross(add(held, low, -1), some(1))), q = [point(w.map(x => x * thick * .8), low, [0, .4, 0], [0, 0, bark, .55], [0, 1, 0, 4]), point(w.map(x => -x * thick * .8), low, [0, .4, 0], [.4, 0, bark, .55], [0, 1, 0, 4]), point([0, 0, 0], held, [0, .4, 0], [.2, 1.6, bark, .5], [0, 1, 0, 4])]; parts[0].push(...q); }
      for (let q = 0; q < F.sprays + 4; q++) {
        const core = q < 4, h = core ? [.8, .3, -.15, -.6][q] : 1 - 1.75 * (q - 3.5) / F.sprays, t = q * TURN + m, r = Math.sqrt(1 - h * h), dir = unit(add(add([cos(t) * r, h, sin(t) * r], out, core ? .8 : .45), some(.2))), p = [c[0] + dir[0] * big * .55, c[1] + dir[1] * big * F.flat * .55, c[2] + dir[2] * big * .55];
        const layer = F.leaf[(q + m) % F.leaf.length], head = !core && q % 3 === 0, tangent = unit(cross(dir, some(1))), d = unit(add(add(dir.map(x => x * (head ? 1 : .55)), tangent, head ? .3 : .85), [0, 1, 0], F.rise)), n = unit(add(dir, some(head ? 1 : .55))), long = F.spray * (core ? 1.12 : 1) * rnd(.85, 1.15), depth = min(size([p[0], p[1] * .9, p[2]]) / max(wide(p[1]), .5), 1);
        spray(p, d, n, long, long * rnd(.86, 1.05), layer, (.5 + .5 * depth * depth) * (.78 + .22 * min(max(p[1] + 1, 0), 1)) * (.82 + .18 * min(max(dir[1] + .8, 0), 1)) * rnd(.88, 1.12), unit(add(add(add(dir.map(x => x * .6), out, .42), [0, 1, 0], .12), n, n[0] * dir[0] + n[1] * dir[1] + n[2] * dir[2] < 0 ? -.5 : .5)), core ? 0 : 1);
      }
    }
  }
  if (!fit) {   // see how far the simple version reaches, and grow it once more so that it just fills its place
    let far = 0, low = 9, top = -9; const [w, h] = table[kind], k = GROWN * .85; for (const i of parts[0]) if (face[i * 4 + 3] === 1) { const o = i * 3, y = hub[o + 1] + pos[o + 1] * k / h; far = max(far, Math.hypot(hub[o] + pos[o] * k / w, hub[o + 2] + pos[o + 2] * k / w)); low = min(low, y); top = max(top, y); }
    const across = 1.22 / far, up = (kind === NEEDLE ? 2.3 : 2.24) / (top - low); return grow(kind, [across, 1.2 - top * up, up, Math.sqrt(across * up)]);
  }
  const g = new THREE.BufferGeometry(); for (const [name, list, n] of [['position', pos, 3], ['hub', hub, 3], ['normal', nor, 3], ['leaf', leaf, 4], ['face', face, 4]]) g.setAttribute(name, new THREE.Float32BufferAttribute(list, n));
  return { attributes: g.attributes, index: new THREE.BufferAttribute(new Uint16Array(parts.flat()), 1), simple: parts[0].length, all: parts[0].length + parts[1].length };
}

/** A square of soil in the sidewalk, 1.5 m wide, with a low iron guard on three sides: metres, y = up. */
function pit() {
  const pos = [], nor = [], col = [], idx = [], quad = (p, n, c) => { const o = pos.length / 3; for (const q of p) { pos.push(...q); nor.push(...n); col.push(...c); } idx.push(o, o + 1, o + 2, o, o + 2, o + 3); }, a = .75, iron = [.022, .024, .026, 1], soil = [.062, .043, .028, 0];
  quad([[-a, .05, a], [a, .05, a], [a, .05, -a], [-a, .05, -a]], [0, 1, 0], soil);
  for (const [x, z, n] of [[1, 0, [0, 0, 1]], [0, 1, [1, 0, 0]], [0, -1, [-1, 0, 0]]]) {   // the side towards the curb stays open
    const at = (u, y) => x ? [u, y, a] : [z * a, y, u]; for (const y of [.42, .12]) quad([at(-a, y), at(a, y), at(a, y + .035), at(-a, y + .035)], n, iron); for (let i = 0; i < 6; i++) { const u = -a + i * .3; quad([at(u - .012, .05), at(u + .012, .05), at(u + .012, i % 5 ? .42 : .52), at(u - .012, i % 5 ? .42 : .52)], n, iron); }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('paint', new THREE.Float32BufferAttribute(col, 4)); g.setIndex(idx); return g;
}

// --- showing the ones in view ---------------------------------------------------------------
const RING = 8, RINGS = 40;   // metres; trees are put in rings around the camera, nearest first, so that what they hide costs little
export class NearTrees {
  constructor(trees, renderer) {
    this.trees = trees; this.renderer = renderer; this.small = trees.small; this.object = new THREE.Group(); this.far = { value: new THREE.Vector2(-2, -1) };   // where the flat cards begin to show, and are all there
    this.reach = this.small ? 130 : 250; this.whole = this.small ? 34 : 72; this.most = this.small ? 50000 : 76000; this.out = 0; this.full = { value: this.whole }; this.sheet = { value: new THREE.ExternalTexture() }; this.wind = { value: 0 }; this.pictures = { value: null };
    this.at = new THREE.Vector3(1e9, 0, 0); this.turn = new THREE.Quaternion(); this.view = new THREE.Matrix4(); this.frustum = new THREE.Frustum(); this.found = new Float32Array(4096 * 6); this.lists = []; this.about = {};
    renderer?.domElement.addEventListener('webglcontextrestored', () => { this.asked = this.ready = false; this.sheet.value.sourceTexture = null; });
  }
  /** The pictures: eight layers, each with its own smaller copies. */
  async load() {
    const side = this.small ? 256 : 512, own = { premultiplyAlpha: 'none', colorSpaceConversion: 'none', resizeWidth: side, resizeHeight: side, resizeQuality: 'high' }, r = await fetch(this.trees.base + 'leaves.webp'); if (!r.ok) throw new Error('HTTP ' + r.status);
    const file = await r.blob(), tiles = await Promise.all(Array.from({ length: 8 }, (_, i) => createImageBitmap(file, i % 4 * 512, Math.floor(i / 4) * 512, 512, 512, own))), gl = this.renderer.getContext(), T = gl.TEXTURE_2D_ARRAY, t = gl.createTexture(), state = this.renderer.state;
    state.bindTexture(T, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.texStorage3D(T, side === 512 ? 10 : 9, gl.SRGB8_ALPHA8, side, side, 8); tiles.forEach((im, i) => { gl.texSubImage3D(T, 0, 0, 0, i, side, side, 1, gl.RGBA, gl.UNSIGNED_BYTE, im); im.close(); }); gl.generateMipmap(T);
    gl.texParameteri(T, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(T, gl.TEXTURE_MAG_FILTER, gl.LINEAR); const more = gl.getExtension('EXT_texture_filter_anisotropic'); if (more) gl.texParameterf(T, more.TEXTURE_MAX_ANISOTROPY_EXT, this.small ? 2 : 4); state.unbindTexture(); this.sheet.value.sourceTexture = t;
    if (!this.models) this.build(); this.draw(); this.ready = this.stale = this.trees.changed = true;
  }
  build() {
    const mat = this.material = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide, alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
    mat.onBeforeCompile = s => {
      Object.assign(s.uniforms, { uSize: this.trees.size, uKind: KINDS.uniform, uFar: this.far, uFull: this.full, uWind: this.wind, uLeaves: this.sheet, uDay: shared.uDay });
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
        attribute vec4 tree, leaf, face; attribute vec3 hub; uniform float uSize, uFull, uWind; uniform vec2 uFar; varying vec4 vAt; varying vec3 vTint, vLit; varying float vFade, vFacing, vLamp; ${KINDS.shape}`).replace('#include <begin_vertex>', `
        int sort = int(tree.w); float own = fract(tree.w), big = abs(tree.z) * .88 * uSize, mid = middle(sort, big), foot = max(mid - big * uKind[sort].y, .4), top = mid + big * uKind[sort].y, a = own * 61.; mat2 turn = mat2(cos(a), sin(a), -sin(a), cos(a));
        vec3 eye = cameraPosition - modelMatrix[3].xyz, at = hub; at.xz = turn * at.xz * uKind[sort].x * big; at.y = hub.y < -1. ? (hub.y + 2.) * foot : foot + (hub.y + 1.) * .5 * (top - foot); at.xz += tree.xy;
        float far = distance(eye, vec3(tree.x, mid, tree.y)), simple = smoothstep(uFull * .55, uFull - 5., far), pick = fract(dot(hub, vec3(17.3, 9.1, 23.7))), grown = face.w < 1.5 ? mix(1., ${GROWN}, simple) : clamp((1. - simple) * 1.7 - .7 * pick, 0., 1.); bool spray = mod(face.w, 2.) > .5;
        if (face.w == 4.) grown = simple; else if (!spray) grown = face.w < 1.5 ? 1. : 1. - simple;
        vec3 out3 = position * big, look = eye - at; float close = length(look); vec3 f = face.xyz; f.xz = turn * f.xz; float facing = spray ? abs(dot(f, look)) / close : 1.;
        if (spray) grown *= smoothstep(2., 4.5, close) * smoothstep(.1, .18, facing);   // sprays right in front of the camera, or seen from the side, are not drawn
        out3.xz = turn * out3.xz; float bend = at.y / 14.; vec3 transformed = at + out3 * grown;
        transformed.xz += vec2(.8, .55) * bend * bend * (.16 * sin(uWind * .8 + (tree.x + tree.y) * .06) + .06 * sin(uWind * 1.9 + own * 40.));
        if (spray) transformed += vec3(.7, .5, -.6) * (1. - leaf.y) * big * .022 * sin(uWind * (2.2 + pick) + pick * 40. + own * 9.);
        vAt = leaf; vec3 lit = normal; lit.xz = turn * lit.xz; vLit = mat3(viewMatrix) * lit; vFade = (1. - smoothstep(0., 5., far - swap(uFar, own))) * (spray ? 1. : smoothstep(1.6, 4., close)); vFacing = smoothstep(.16, .42, facing); vLamp = lamp(tree.z, own, transformed.y);
        vTint = spray ? green(sort, own) * mix(.86, 1.14, pick) / vec3(.13, .23, .055) : mix(vec3(1.), vec3(.8, .78, .74), own);`);
      s.fragmentShader = s.fragmentShader.replace('#include <shadowmap_pars_fragment>', SHADE).replace('#include <common>', '#include <common>\nuniform lowp sampler2DArray uLeaves; uniform float uDay; varying vec4 vAt; varying vec3 vTint, vLit; varying float vFade, vFacing, vLamp;').replace('#include <color_fragment>', `
        vec4 t = texture(uLeaves, vAt.xyz, -.6); bool wood = vAt.z > 5.5; float solid = wood ? 1. : clamp((t.a - .4) / max(fwidth(t.a), .12) + .5, 0., 1.);
        solid *= clamp((vFade * 1.25 - fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715))))) * 4., 0., 1.) * vFacing; if (solid < .08) discard;
        diffuseColor = vec4(t.rgb * vTint * vAt.w, solid); ${NIGHT}`)
        .replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(vLit), nonPerturbedNormal = normal;')
        .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
        if (!wood) { ${THROUGH('vAt.w')} }`); };
    this.models = Array.from({ length: 8 }, (_, k) => grow(k)); this.lists = [];
    for (let far = 0; far < 2; far++) this.models.forEach((m, k) => {
      const g = new THREE.InstancedBufferGeometry(); Object.assign(g.attributes, m.attributes); g.setIndex(m.index); g.setDrawRange(0, far ? m.simple : m.all); g.instanceCount = 0; const mesh = new THREE.Mesh(g, mat); mesh.frustumCulled = false; mesh.receiveShadow = !this.small; mesh.visible = false; this.object.add(mesh); this.lists.push({ mesh, far, tris: (far ? m.simple : m.all) / 3, n: 0, room: 0 });
    });
    this.cost = [0, 8].map(i => this.lists.slice(i, i + 8).reduce((a, l) => a + l.tris / 8, 0));   // triangles to a tree, whole and simple
    const soil = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide }); soil.onBeforeCompile = s => {
      s.uniforms.uDay = shared.uDay; s.uniforms.uFull = this.full; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 tree, paint; uniform float uFull; varying vec4 vPaint; varying vec2 vSoil;').replace('#include <begin_vertex>', `
        vec3 transformed = position; if (paint.a > .5 && tree.w < 0.) transformed = vec3(0.); transformed *= clamp((uFull - distance(cameraPosition, modelMatrix[3].xyz + vec3(tree.x, 0., tree.y))) / 12., 0., 1.); vSoil = transformed.xz; float c = cos(tree.z), d = sin(tree.z); transformed.xz = mat2(c, d, -d, c) * transformed.xz; transformed += vec3(tree.x, 0., tree.y); vPaint = paint;`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uDay; varying vec4 vPaint; varying vec2 vSoil;').replace('#include <color_fragment>', `vec2 g = floor(vSoil * 14.); float rough = fract(sin(dot(g, vec2(127.1, 311.7))) * 43758.5), edge = smoothstep(.66, .71, max(abs(vSoil.x), abs(vSoil.y)));
        diffuseColor.rgb = vPaint.rgb * (vPaint.a > .5 ? 1. : mix(.7 + .6 * rough, 3.4, edge)) * mix(vec3(.2, .24, .34), vec3(1.), uDay);`); };
    const g = new THREE.InstancedBufferGeometry(), p = pit(); Object.assign(g.attributes, p.attributes); g.setIndex(p.index); this.pits = { mesh: new THREE.Mesh(g, soil), tris: p.index.count / 3, n: 0, room: 0 }; this.pits.mesh.frustumCulled = false; this.pits.mesh.receiveShadow = true; this.object.add(this.pits.mesh);
  }
  /** Take the small pictures for the far cards. */
  draw() {
    this.target?.dispose(); const { renderer } = this, wide = this.small ? 64 : 128, high = wide * 1.5, target = this.target = new THREE.WebGLArrayRenderTarget(wide, high, 48, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter }), room = this.pictures.value = target.texture;
    const mat = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { uLeaves: this.sheet, uKind: { value: null }, uRight: { value: null }, uUp: { value: null }, uOut: { value: null } }, vertexShader: `attribute vec4 leaf, face; attribute vec3 hub; uniform vec3 uKind, uRight, uUp, uOut; varying vec4 vAt; varying vec3 vLie; varying float vFacing;
        void main() { bool spray = mod(face.w, 2.) > .5; vec3 p = hub + position * (spray ? ${GROWN.toFixed(1)} : 1.) / uKind.xyx; vAt = leaf; vLie = vec3(dot(normal, uRight), dot(normal, uUp), dot(normal, uOut)); vFacing = spray ? smoothstep(.16, .42, abs(dot(face.xyz, uOut))) : 1.; gl_Position = vec4(dot(p, uRight) * ${2 * PICTURE.x}, (dot(p, uUp) - ${PICTURE.low}) * ${2 * PICTURE.y} - 1., -dot(p, uOut) * .3, 1.); }`,
      fragmentShader: `uniform lowp sampler2DArray uLeaves; varying vec4 vAt; varying vec3 vLie; varying float vFacing;
        void main() { vec4 t = texture(uLeaves, vAt.xyz); bool wood = vAt.z > 5.5; if (!wood && t.a * vFacing < .4) discard; vec3 n = normalize(vLie); if (n.z < 0.) n = normalize(vec3(n.xy, .02)); gl_FragColor = vec4(vAt.w * (wood ? dot(t.rgb, vec3(.8)) : dot(t.rgb / vec3(.13, .23, .055), vec3(.35, .55, .1))) * .5, n.xy * .5 + .5, 1.); }` });
    const scene = new THREE.Scene(), eye = new THREE.Camera(), was = renderer.getRenderTarget(), clear = renderer.getClearAlpha(), u = mat.uniforms; renderer.setClearAlpha(0);
    this.models.forEach((m, k) => {
      const g = new THREE.BufferGeometry(); Object.assign(g.attributes, m.attributes); g.setIndex(m.index); g.setDrawRange(0, m.simple); const mesh = new THREE.Mesh(g, mat); mesh.frustumCulled = false; scene.add(mesh); u.uKind.value = KINDS.uniform.value[k];
      for (let i = 0; i < 6; i++) { const a = i < 3 ? .4 : 2.2, e = LOOKS[i % 3]; u.uOut.value = new THREE.Vector3(cos(e) * sin(a), sin(e), cos(e) * cos(a)); u.uRight.value = new THREE.Vector3(cos(a), 0, -sin(a)); u.uUp.value = new THREE.Vector3().crossVectors(u.uOut.value, u.uRight.value); room.mipmapsAutoUpdate = k === 7 && i === 5; renderer.setRenderTarget(target, k * 6 + i); renderer.clear(); renderer.render(scene, eye); }
      scene.remove(mesh); g.dispose();
    });
    renderer.setRenderTarget(was); renderer.setClearAlpha(clear); mat.dispose();
  }
  start() { if (!this.asked) { this.asked = true; this.load().catch(e => { console.warn('Leaves did not load', e); setTimeout(() => this.asked = false, 20000); }); } }
  /** Make room for n trees in a list. three.js remembers how many the first one held, and must forget it. */
  fit(l, n) { if (n > l.room) { l.room = Math.ceil(n * 1.5) + 8; const a = l.data = new THREE.InstancedBufferAttribute(new Float32Array(l.room * 4), 4); a.setUsage(THREE.DynamicDrawUsage); l.mesh.geometry.setAttribute('tree', a); l.mesh.geometry._maxInstanceCount = undefined; } l.n = 0; }

  /** Pick the trees in view near the camera, again only after it has moved or turned a little. */
  update(camera, dt) {
    this.camera = camera;
    const p = camera.position, low = p.y < this.reach + 25, e = camera.projectionMatrix.elements, lens = e[0] * 31 + e[5] + this.trees.share, slow = this.trees.most < 1 ? .6 : 1;
    const goal = low ? min(this.reach * slow, this.goal ?? 1e9) : 0, far = this.out += max(-dt * 90, min(dt * 90, goal - this.out)); this.far.value.set(far * .84, max(far, .01)); this.full.value = min(this.whole * slow, far * .5);
    if (!this.stale && lens === this.lens && far === this.last && p.distanceToSquared(this.at) < 9 && this.turn.dot(camera.quaternion) ** 2 > .9998) return;
    this.stale = false; this.lens = lens; this.last = far; this.at.copy(p); this.turn.copy(camera.quaternion); this.pick(far, low);
    // Too many of them: come a little closer next time.
    let sum = 0, r = 0; for (; r < RINGS && sum <= this.most; r++) sum += this.rings[r] * ((r + 1) * RING < this.full.value + 8 ? this.cost[0] : this.cost[1]); const now = this.goal ?? 1e9, fits = this.reach * slow;
    if (sum > this.most) this.goal = min(now, max(r - 1, 6) * RING);
    else if (now < fits && far >= now) { const next = far * Math.sqrt(this.most / max(sum, 1)); if (next > now + 24) this.goal = next < fits ? next - 12 : 1e9; }   // room for more: as much further as the trees so far suggest
  }
  pick(far, on) {
    const { trees, frustum, rings = this.rings = new Float32Array(RINGS + 1), lists } = this, p = this.at, X = Math.round(p.x / 64) * 64, Z = Math.round(p.z / 64) * 64, limit = far + 5, full = this.full.value + 4; let n = 0; rings.fill(0);
    if (on && far > 1) {
      frustum.setFromProjectionMatrix(this.view.multiplyMatrices(this.camera.projectionMatrix, this.camera.matrixWorldInverse)); const [A, B, C, D] = frustum.planes, half = trees.size.value * .88;
      for (const c of trees.cells.values()) for (const t of c.parts) {
        if (!t.mesh.visible || Math.hypot(max(t.x - p.x, 0, p.x - t.x - t.side), max(t.y + p.z, 0, -p.z - t.y - t.side)) > limit) continue; const mx = t.mesh.position.x, mz = t.mesh.position.z, many = min(Math.ceil(t.n * trees.share), t.n), a = t.t;
        for (let i = 0; i < many; i++) {
          const x = a[i * 4] + mx, z = a[i * 4 + 1] + mz, dx = x - p.x, dz = z - p.z; if (dx > limit || dx < -limit || dz > limit || dz < -limit) continue; const w = a[i * 4 + 3], big = abs(a[i * 4 + 2]) * half, y = big * table[w | 0][2] + 1.2, d = Math.hypot(dx, y - p.y, dz); if (d > limit) continue;
          const room = -(big * 2.1 + 3 + d * .035); if (A.normal.x * x + A.normal.y * y + A.normal.z * z + A.constant < room || B.normal.x * x + B.normal.y * y + B.normal.z * z + B.constant < room || C.normal.x * x + C.normal.y * y + C.normal.z * z + C.constant < room || D.normal.x * x + D.normal.y * y + D.normal.z * z + D.constant < room) continue;
          if ((n + 1) * 6 > this.found.length) { const more = new Float32Array(this.found.length * 2); more.set(this.found); this.found = more; }
          const o = n++ * 6, f = this.found; f[o] = d; f[o + 1] = x - X; f[o + 2] = z - Z; f[o + 3] = a[i * 4 + 2]; f[o + 4] = w; f[o + 5] = a[i * 4 + 2] < 0 && d < full ? 1 : 0; rings[min(d / RING | 0, RINGS - 1)]++; if (f[o + 5]) { t.turn ||= new Float32Array(t.n).fill(9); if (t.turn[i] === 9) t.turn[i] = this.street(t.cell, a[i * 4], -a[i * 4 + 1]); f[o + 5] = 1 + t.turn[i] + PI; }
        }
      }
    }
    // Nearest ring first.
    const f = this.found, order = this.order?.length >= n ? this.order : this.order = new Uint32Array(n * 2 + 64), start = new Uint32Array(RINGS + 1), count = new Uint32Array(17); for (let i = 0; i < n; i++) start[min(f[i * 6] / RING | 0, RINGS - 1) + 1]++; for (let r = 0; r < RINGS; r++) start[r + 1] += start[r];
    for (let i = 0; i < n; i++) { const d = f[i * 6]; order[start[min(d / RING | 0, RINGS - 1)]++] = i; count[(d < full ? 0 : 8) + (f[i * 6 + 4] | 0)]++; if (f[i * 6 + 5]) count[16]++; }
    lists.forEach((l, i) => this.fit(l, count[i])); this.fit(this.pits, count[16]);
    for (let q = 0; q < n; q++) {
      const o = order[q] * 6, l = lists[(f[o] < full ? 0 : 8) + (f[o + 4] | 0)], at = l.n++ * 4, a = l.data.array; a[at] = f[o + 1]; a[at + 1] = f[o + 2]; a[at + 2] = f[o + 3]; a[at + 3] = f[o + 4];
      if (f[o + 5]) { const at = this.pits.n++ * 4, a = this.pits.data.array; a[at] = f[o + 1]; a[at + 1] = f[o + 2]; a[at + 2] = f[o + 5] - 1 - PI; a[at + 3] = f[o + 4] % 1 < .55 ? 1 : -1; }
    }
    let tris = 0; for (const l of [...lists, this.pits]) { l.mesh.visible = l.n > 0; l.mesh.position.set(X, 0, Z); l.mesh.geometry.instanceCount = l.n; tris += l.n * l.tris; if (l.n) { l.data.clearUpdateRanges(); l.data.addUpdateRange(0, l.n * 4); l.data.needsUpdate = true; } } this.about = { trees: n, whole: lists.slice(0, 8).reduce((a, l) => a + l.n, 0), pits: this.pits.n, tris, far: Math.round(far) };
  }
  /** Which way the nearest street runs, for the pit of a tree at (x, y) in square c: the open side looks at the curb. */
  street(c, x, y) {
    if (!this.roads) return 0; if (!c.streets) { c.streets = []; for (const [, , ...v] of this.roads[c.k] || []) { let px = 0, py = 0; for (let q = 0; q < v.length; q += 2) { const nx = px + v[q] / 10, ny = py + v[q + 1] / 10; if (q) c.streets.push(px - c.i * 2000, py - c.j * 2000, nx - px, ny - py); px = nx; py = ny; } } }
    let best = 1e9, turn = 0; const s = c.streets; for (let i = 0; i < s.length; i += 4) { const X = x - s[i], Y = y - s[i + 1], u = min(max((X * s[i + 2] + Y * s[i + 3]) / (s[i + 2] ** 2 + s[i + 3] ** 2 + 1e-6), 0), 1), a = X - s[i + 2] * u, b = Y - s[i + 3] * u, d = a * a + b * b; if (d < best) { best = d; const side = s[i + 2] * Y - s[i + 3] * X > 0 ? PI : 0; turn = Math.atan2(-s[i + 3], s[i + 2]) + side; } } return turn;
  }
}
