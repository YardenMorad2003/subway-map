// People up close: their shapes, their clothes' colours and what they carry, drawn in the poses of person-poses.js.
//
// The shapes come from MakeHuman, whose bodies, clothes and hair are free for any use (CC0); tools/people/build.py dressed them and made them small. Any head goes with any outfit of the same build.
// Close by, a person is a body and a head with a picture of seams, folds and faces; a little further off the same with fewer triangles, whose corners know how light they are; far away one of five whole shapes, which also throws the shadow.
// The colours are each person's own: the picture only says how light a spot is and which of three colours it takes.
import * as THREE from 'three';
import { shared } from './railway.js';
import { unzip } from './shapes.js';
import { DYES } from './person-dyes.js';
import { AT, PERIOD, STAND, TROT, WALK, WALKS, poses } from './person-poses.js';

const NEAR = 0, MIDDLE = 1, FAR = 2, G = v => v.toFixed(4);

/** Reads person-shapes.json (see pack() in build.py): shapes by name, each with near, middle or far. */
async function read(base) {
  const d = await (await fetch(base + 'person-shapes.json')).json(), all = await unzip(d.data), rows = []; let from = 0; for (const n of d.streams) { rows.push(all.subarray(from, from + n)); from += n; } const at = new Int32Array(rows.length);
  const one = i => rows[i][at[i]++], two = i => rows[i][at[i]++] | rows[i + 1][at[i + 1]++] << 8, step = i => { const z = two(i); return z >> 1 ^ -(z & 1); };
  const shape = ([n, m], pictured) => {
    const P = new Int32Array(n * 3), U = new Int32Array(n * 2), bone = new Uint8Array(n * 4), same = new Uint16Array(n), index = new Uint16Array(m * 3), over = new Map(), across = new Map(), key = (a, b) => a < b ? a * 65536 + b : b * 65536 + a; let top = -1;
    for (let t = 0; t < m; t++) {
      const old = top, f = [0, 0, 0]; for (let k = 0; k < 3; k++) { const v = top + 1 - two(15); f[k] = index[t * 3 + k] = v; if (v > top) top = v; }
      for (let k = 0; k < 3; k++) {
        const v = f[k]; if (v <= old) continue; const known = [f[(k + 1) % 3], f[(k + 2) % 3]].filter(q => q < v), a = known[0] ?? Math.max(v - 1, 0), b = known[1] ?? a, s = same[v] = v - two(0);
        if (s === v) { const o = over.get(key(same[a], same[b])); for (let c = 0; c < 3; c++) P[v * 3 + c] = step(2 + c * 2) + (o !== undefined ? P[a * 3 + c] + P[b * 3 + c] - P[o * 3 + c] : v ? P[a * 3 + c] + P[b * 3 + c] >> 1 : 0); bone[v * 4] = one(12); const q = one(13); bone[v * 4 + 1] = q >> 3; bone[v * 4 + 3] = q & 7; bone[v * 4 + 2] = 132 + one(14) * 8; }
        else { P.copyWithin(v * 3, s * 3, s * 3 + 3); bone.copyWithin(v * 4, s * 4, s * 4 + 4); } const o = across.get(key(a, b)); for (let c = 0; c < 2; c++) U[v * 2 + c] = step(8 + c * 2) + (o !== undefined ? U[a * 2 + c] + U[b * 2 + c] - U[o * 2 + c] : v ? U[a * 2 + c] + U[b * 2 + c] >> 1 : 0);
      }
      for (let k = 0; k < 3; k++) { const a = f[k], b = f[(k + 1) % 3], c = f[(k + 2) % 3]; over.set(key(same[a], same[b]), same[c]); across.set(key(a, b), c); }
    }
    const position = new Float32Array(n * 3), paint = new Float32Array(n * 2), scale = pictured ? [.5 / 1024, .5 / d.high] : [2 / 254, .5]; for (let i = 0; i < n * 3; i++) position[i] = P[i] / 1000; for (let i = 0; i < n * 2; i++) paint[i] = U[i] * scale[i & 1]; return { position, paint, bone, index, normal: smooth(position, index) };
  }, out = { rigs: d.rigs, high: d.high, outfits: {}, heads: {}, far: {} };
  for (const kind of ['outfits', 'heads', 'far']) for (const [name, e] of Object.entries(d[kind])) { const o = out[kind][name] = { rig: e.rig }; for (const size of ['near', 'middle', 'far']) if (e[size]) o[size] = shape(e[size], size === 'near'); } return out;
}
/** Which way the surface looks at each corner; corners at the same place count as one. */
function smooth(P, I) {
  const N = new Float32Array(P.length), one = new Map(), at = new Uint16Array(P.length / 3); for (let i = 0; i < at.length; i++) { const k = P[i * 3].toFixed(3) + P[i * 3 + 1].toFixed(3) + P[i * 3 + 2].toFixed(3); if (!one.has(k)) one.set(k, i); at[i] = one.get(k); }
  for (let t = 0; t < I.length; t += 3) { const [a, b, c] = [I[t] * 3, I[t + 1] * 3, I[t + 2] * 3], ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], n = [uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx], l = Math.sqrt(Math.hypot(...n)) || 1; for (const i of [I[t], I[t + 1], I[t + 2]]) for (let k = 0; k < 3; k++) N[at[i] * 3 + k] += n[k] / l; }
  for (let i = 0; i < at.length; i++) { const o = at[i] * 3, l = Math.hypot(N[o], N[o + 1], N[o + 2]) || 1; if (at[i] === i) for (let k = 0; k < 3; k++) N[o + k] /= l; else for (let k = 0; k < 3; k++) N[i * 3 + k] = N[o + k]; } return N;
}
/** The two grey pictures as one texture of two channels: how light, and which colour. */
async function pictured(base) {
  const [light, dye] = await Promise.all(['person-light.webp', 'person-dyes.webp'].map(async f => { const image = await createImageBitmap(await (await fetch(base + f)).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), g = new OffscreenCanvas(image.width, image.height).getContext('2d', { willReadFrequently: true }); g.drawImage(image, 0, 0); return g.getImageData(0, 0, image.width, image.height); }));
  const n = light.width * light.height, out = new Uint8Array(n * 2); for (let i = 0; i < n; i++) { out[i * 2] = light.data[i * 4]; out[i * 2 + 1] = dye.data[i * 4]; }
  const t = new THREE.DataTexture(out, light.width, light.height, THREE.RGFormat); t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 2; t.needsUpdate = true; return t;
}

// --- what they carry ---
/** Builds tubes, boxes and rounded bodies out of rings. Colours: 0 and 1 are the thing's own two, 2 black, 3 metal, 4 a lit screen, 5 white. */
class Kit {
  constructor() { this.P = []; this.B = []; this.L = []; this.I = []; this.bones = [AT.ground, AT.ground, 255]; this.color = 0; this.light = 1; }
  on(...b) { this.bones = [b[0], b[1] ?? b[0], b[2] ?? 255]; return this; } of(c, light = 1) { this.color = c; this.light = light; return this; }
  /** Rings of points joined one to the next; each may have bones of its own. */
  rings(list, close = true, ends = true) {
    const n = list[0].at.length, from = this.P.length / 3; for (const r of list) for (const p of r.at) { this.P.push(...p); this.B.push(...(r.bones || this.bones), this.color); this.L.push(this.light * (r.light ?? 1), 0); }
    for (let i = 0; i < list.length - 1; i++) for (let j = 0; j < (close ? n : n - 1); j++) { const a = from + i * n + j, b = from + i * n + (j + 1) % n, c = a + n, d = b + n; this.I.push(a, b, d, a, d, c); } if (ends && close) for (const [i, w] of [[0, 1], [list.length - 1, 0]]) for (let j = 1; j < n - 1; j++) { const a = from + i * n; this.I.push(...(w ? [a, a + j + 1, a + j] : [a, a + j, a + j + 1])); } return this;
  }
  /** A tube along a line of points [x, y, z, radius, bones]. */
  tube(line, r, n = 6) {
    const list = line.map((p, i) => { const a = line[Math.max(0, i - 1)], b = line[Math.min(line.length - 1, i + 1)], d = new THREE.Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]).normalize(), u = new THREE.Vector3(Math.abs(d.y) > .9 ? 1 : 0, Math.abs(d.y) > .9 ? 0 : 1, 0).cross(d).normalize(), v = d.clone().cross(u), w = p[3] ?? r; return { bones: p[4], at: Array.from({ length: n }, (_, j) => { const t = -j / n * 2 * Math.PI; return [0, 1, 2].map(k => p[k] + (u.getComponent(k) * Math.cos(t) + v.getComponent(k) * Math.sin(t)) * w); }) }; }); return this.rings(list);
  }
  /** A body from slices [x, y, half height, half width, bones, light], one behind the other along x; `round` 2 is an ellipse, more is a box with rounded edges. */
  loft(slices, n = 10, round = 2, z = 0) { return this.rings(slices.map(([x, y, h, w, bones, light]) => ({ bones, light, at: Array.from({ length: n }, (_, j) => { const t = j / n * 2 * Math.PI, c = Math.cos(t), s = Math.sin(t), e = 2 / round; return [x, y + Math.sign(c) * Math.abs(c) ** e * h, z + Math.sign(s) * Math.abs(s) ** e * w]; }) }))); }
  /** The same, one slice above the other: [y, x, half depth, half width, light]. */
  stack(slices, n = 12, round = 4, z = 0) { return this.rings(slices.map(([y, x, d, w, light]) => ({ light, at: Array.from({ length: n }, (_, j) => { const t = (j + .5) / n * 2 * Math.PI, c = Math.cos(t), s = Math.sin(t), e = 2 / round; return [x + Math.sign(c) * Math.abs(c) ** e * d, y, z + Math.sign(s) * Math.abs(s) ** e * w]; }) })).reverse()); }
  done() { const position = new Float32Array(this.P), index = new Uint16Array(this.I); return { position, index, paint: new Float32Array(this.L), bone: new Uint8Array(this.B), normal: smooth(position, index) }; }
}
const THINGS = {   // the hands of the rigs hang down with the palm towards the thigh; places are given from the joint
  pack(k) {   // a backpack
    k.on(AT.chest).stack([[-.135, -.185, .015, .10, .7], [-.13, -.19, .060, .135, .8], [.02, -.20, .082, .145], [.17, -.19, .070, .135, 1.05], [.255, -.165, .045, .105, 1.1], [.27, -.155, .01, .05, 1.1]]); k.of(1, .85).stack([[-.10, -.285, .012, .10, .8], [-.09, -.29, .024, .112], [.035, -.29, .022, .108, 1.1], [.045, -.285, .006, .10, 1.1]], 12);
    for (const s of [-1, 1]) k.of(1, .8).tube([[-.13, .23, .075 * s], [-.075, .315, .085 * s], [.0, .335, .092 * s], [.07, .29, .096 * s], [.118, .19, .10 * s], [.122, .08, .115 * s], [.06, -.03, .150 * s], [-.06, -.08, .150 * s], [-.14, -.09, .12 * s]], .017, 6); k.of(1).tube([[-.12, .26, -.03], [-.13, .30, -.018], [-.13, .30, .018], [-.12, .26, .03]], .008, 5);
  },
  tote(k) {   // on the shoulder, with the bag at the hip
    k.on(AT.chest, AT.pelvis, 140).stack([[-.36, -.055, .012, .012, .7], [-.355, -.055, .145, .040, .75], [-.22, -.055, .155, .052, .9], [-.06, -.055, .160, .036, 1.08], [-.055, -.055, .150, .022, .5]], 14, 5, .285); k.of(1, .9); for (const z of [.262, .306]) k.tube([[.055, -.06, z], [.045, .10, z - .035], [.012, .305, .168], [-.03, .338, .150], [-.09, .30, .165], [-.15, .10, z - .035], [-.16, -.06, z]], .0095, 5);
  },
  bag(k) {   // a paper or cloth bag in the hand
    k.on(AT['hand.r']); k.stack([[-.50, .0, .150, .060, .75], [-.49, .0, .155, .064, .8], [-.34, .0, .158, .066], [-.215, .0, .160, .060, 1.1]], 12, 7, -.01); k.of(2, 1).stack([[-.22, .0, .150, .052], [-.216, .0, .152, .054]], 12, 7, -.01); k.of(1); for (const z of [-.045, .025]) k.tube([[.065, -.22, z], [.050, -.12, z * .4 - .008], [.0, -.088, -.012], [-.030, -.12, z * .4 - .008], [-.065, -.22, z]], .0045, 4);
  },
  phone(k) { k.on(AT['hand.r']).of(2); k.rings([[-.045, .036], [-.039, .036]].map(([z, w]) => ({ at: [[.012 + w, -.055], [.012 + w, -.205], [.012 - w, -.205], [.012 - w, -.055]].map(([x, y]) => [x, y, z]) })).reverse()); k.of(4).rings([[-.0455, .032], [-.0454, .0]].map(([z, w]) => ({ at: [[.012 + w, -.13 + w * 2.2], [.012 + w, -.13 - w * 2.2], [.012 - w, -.13 - w * 2.2], [.012 - w, -.13 + w * 2.2]].map(([x, y]) => [x, y, z]) })).reverse(), true, false); },
  cup(k) { k.on(AT['hand.r']); const at = -.030, tip = (x, r, light) => ({ light, at: Array.from({ length: 10 }, (_, j) => { const t = -j / 10 * 2 * Math.PI; return [x, -.098 + Math.cos(t) * r, at + Math.sin(t) * r]; }) }); k.rings([tip(-.045, .026, .9), tip(.055, .036)]); k.of(1).rings([tip(-.015, .032, 1), tip(.030, .0355, 1)]); k.of(2).rings([tip(.053, .039), tip(.062, .038), tip(.066, .030)]); },
  stroller(k) {
    const wheel = (x, z, r) => { const ring = (q, a) => ({ at: Array.from({ length: 12 }, (_, j) => { const t = -j / 12 * 2 * Math.PI; return [x + Math.cos(t) * q, r + Math.sin(t) * q, z + a]; }) }); k.of(2).rings([ring(r * .72, -.018), ring(r, -.016), ring(r, .016), ring(r * .72, .018)], true, false); k.of(3, .6).rings([ring(r * .74, -.006), ring(r * .74, .006)]); };
    k.on(AT.ground); for (const s of [-1, 1]) { wheel(.56, .27 * s, .135); wheel(1.16, .20 * s, .095); k.of(2, 2.2).tube([[.40, 1.045, .24 * s], [.47, 1.02, .25 * s], [.66, .70, .255 * s], [.98, .30, .23 * s], [1.16, .11, .20 * s]], .013, 6); k.tube([[.56, .14, .26 * s], [.72, .42, .255 * s], [.80, .56, .25 * s]], .012, 6); } k.of(2, 1.6).tube([[.40, 1.045, -.245], [.395, 1.05, 0], [.40, 1.045, .245]], .017, 7);
    k.of(0).stack([[.40, .93, .20, .19, .7], [.43, .90, .27, .225, .8], [.60, .86, .27, .235, .9], [.66, .855, .255, .23, 1]], 14, 4); k.of(2, 1.5).stack([[.655, .87, .22, .20], [.665, .87, .01, .01]], 14, 4); k.of(0); const hood = Array.from({ length: 6 }, (_, i) => { const a = -.25 + i * .36; return { light: i % 2 ? .92 : 1.05, at: Array.from({ length: 9 }, (_, j) => { const t = (j / 8 - .5) * Math.PI, w = Math.sin(t), h = Math.cos(t) ** .6 * .36; return [.80 - Math.cos(a) * h, .70 + Math.sin(a) * h, w * .235]; }) }; }); k.rings(hood, false, false); k.of(1).loft([[.78, .80, .03, .05], [.80, .82, .10, .10], [.92, .76, .10, .14], [1.02, .69, .05, .16], [1.12, .60, .02, .12]], 10); k.of(2, 1.4).stack([[.26, .82, .20, .19], [.33, .82, .22, .21]], 10, 4);
  },
  dog(k) {   // on a leash; its bones follow those of people (see dog() in person-poses.js)
    const B = n => 20 + n, b = (a, c = a, w = 255) => [B(a), B(c), w]; k.loft([[-.345, .455, .012, .012, b(0), .8], [-.33, .455, .062, .050, b(0), .85], [-.27, .455, .088, .070, b(0)], [-.16, .445, .088, .070, b(0)], [-.03, .432, .098, .078, b(0)], [.10, .425, .115, .083, b(0)], [.185, .445, .115, .075, b(0, 1, 170)], [.235, .495, .098, .062, b(0, 1, 130)], [.275, .560, .080, .053, b(1)], [.300, .615, .070, .050, b(1, 2, 160)]], 12);
    k.loft([[.255, .660, .02, .02, b(2)], [.268, .660, .056, .050, b(2)], [.31, .664, .070, .060, b(2)], [.36, .660, .064, .056, b(2)], [.395, .640, .042, .038, b(2)], [.45, .630, .034, .030, b(2)], [.482, .630, .026, .024, b(2)], [.488, .630, .008, .008, b(2)]], 12); k.of(2).loft([[.478, .643, .006, .008, b(2)], [.488, .643, .012, .014, b(2)], [.497, .642, .006, .008, b(2)]], 7);
    for (const s of [-1, 1]) {
      k.of(2).loft([[.385, .668, .004, .004, b(2)], [.392, .668, .010, .009, b(2)], [.399, .668, .003, .003, b(2)]], 6, 2, .031 * s); k.of(0, .72).rings([[.325, .712, .030], [.315, .675, .060], [.325, .625, .074], [.345, .600, .070]].map(([x, y, z], i) => ({ bones: b(2), at: [[-.030 + i * .006, .008], [0, .014], [.030 - i * .008, .006], [0, -.002]].map(([dx, dz]) => [x + dx, y, (z + dz) * s]) })).map(r => s > 0 ? r : { ...r, at: r.at.reverse() }));
      const fore = s > 0 ? 10 : 4, hind = fore + 3, leg = list => { k.of(0).rings(list.map(([x, y, d, w, bones, light]) => ({ bones, light, at: Array.from({ length: 8 }, (_, j) => { const t = j / 8 * 2 * Math.PI; return [x + Math.cos(t) * d, y, .070 * s + Math.sin(t) * w]; }) })).reverse()); };
      leg([[.165, .43, .060, .020, b(fore, 0, 150)], [.160, .36, .050, .030, b(fore)], [.150, .25, .030, .026, b(fore, fore + 1, 140), .95], [.158, .15, .022, .020, b(fore + 1), .95], [.165, .075, .021, .019, b(fore + 1, fore + 2, 140), .9], [.172, .040, .026, .022, b(fore + 2), .9], [.188, .016, .038, .025, b(fore + 2), .85], [.186, .002, .036, .024, b(fore + 2), .6]]);
      leg([[-.225, .46, .075, .022, b(hind, 0, 150)], [-.220, .37, .072, .036, b(hind)], [-.190, .27, .044, .030, b(hind, hind + 1, 140), .95], [-.235, .19, .028, .023, b(hind + 1), .95], [-.280, .125, .023, .020, b(hind + 1, hind + 2, 140), .9], [-.272, .060, .020, .019, b(hind + 2), .9], [-.252, .020, .034, .024, b(hind + 2), .85], [-.250, .002, .036, .024, b(hind + 2), .6]]);
    }
    k.of(0).tube([[-.325, .490, 0, .024, b(0, 3, 150)], [-.38, .515, 0, .022, b(3)], [-.44, .565, 0, .020, b(3)], [-.475, .635, 0, .016, b(3)], [-.480, .690, 0, .006, b(3)]], .02, 7); k.of(1).loft([[.262, .553, .083, .058, b(1)], [.278, .575, .081, .057, b(1)]], 12);
    const hand = [AT['hand.r'], AT.ground]; k.of(1).tube(Array.from({ length: 9 }, (_, i) => { const u = i / 8, w = Math.round(255 * (1 - u)); return [u * (1.05 + .27), (1 - u) * -.09 + u * .60 - Math.sin(Math.PI * u) * .13 * u, u * .42 + (1 - u) * -.01, .004, w >= 128 ? [hand[0], hand[1], w] : [hand[1], hand[0], 255 - w]]; }), .004, 4);
  },
};
/** Where the dog walks, from the one who holds the leash: ahead and to the right. */
const DOG_BY = [1.05, .42];

// --- drawing ---
const BODY = (spline, wide, high) => `attribute vec4 a0, a1, a2, a3, high, look0, look1, look2, look3, clip, bone; ${spline}
  #ifdef THING
    attribute vec2 paint; varying vec4 vRest;
  #else
    attribute vec4 look4; attribute vec2 paint; uniform vec3 uDyes[${DYES.length}];
  #endif
  uniform highp sampler2D uBones; uniform float uNow; varying vec4 vSpot; varying vec3 vCloth, vCloth1, vCloth2; vec3 P, M; vec4 stand;
  const vec2 CELL_ = vec2(${(1 / wide).toFixed(8)}, ${(1 / high).toFixed(8)});
  /** Where two bones are at one moment, mixed. */
  void pose(float row, vec2 b, float k, out vec4 x, out vec4 y, out vec4 z) {
    float v = (row + .5) * CELL_.y; vec3 u = (b.x * 3. + vec3(.5, 1.5, 2.5)) * CELL_.x; x = textureLod(uBones, vec2(u.x, v), 0.); y = textureLod(uBones, vec2(u.y, v), 0.); z = textureLod(uBones, vec2(u.z, v), 0.);
    #ifndef FARAWAY
      if (k < .99) { u = (b.y * 3. + vec3(.5, 1.5, 2.5)) * CELL_.x; x = mix(textureLod(uBones, vec2(u.x, v), 0.), x, k); y = mix(textureLod(uBones, vec2(u.y, v), 0.), y, k); z = mix(textureLod(uBones, vec2(u.z, v), 0.), z, k); }
    #endif
  }
  void body() {
    stand = along(a0, a1, a2, a3); vec4 v = pace(a0, a1, a2, a3); float tall = .55 + look0.a * .55, broad = .88 + look1.a * .30, seed = look2.a * 255., goes = clip.w < 0. ? 1. : smoothstep(.10, .80, length(v.xy)), kind = bone.w, share = bone.z / 255.; vec2 walk_ = vec2(clip.x + fract(stand.w / clip.z) * ${WALK}., clip.y + fract(uNow / (${PERIOD}. * (.85 + .3 * fract(seed * .37))) + seed * .617) * ${STAND}.), b = bone.xy; P = position; M = normal; float size = 1.; vec2 off = vec2(0.);
    #ifdef THING
      if (b.x > 19.5) { b -= 20.; size = .62 + .5 * fract(seed * .29); walk_ = vec2(look3.x * 65280. + look3.y * 255. + fract(stand.w / (${TROT} * size)) * ${WALK}., look3.z * 65280. + look3.w * 255. + fract(uNow / ${PERIOD}. + seed * .3) * ${STAND}.); off = vec2(${DOG_BY}); }
      else P += texelFetch(uBones, ivec2(int(b.x + .5) * 3, int(clip.w + .5)), 0).xyz * share + texelFetch(uBones, ivec2(int(b.y + .5) * 3, int(clip.w + .5)), 0).xyz * (1. - share);
    #else
      #ifdef HEAD
        float turn_ = ((abs(b.x - 4.) < .5 ? share : 0.) + (abs(b.y - 4.) < .5 ? 1. - share : 0.)) * abs(clip.w) * sin(uNow * .23 + seed) * sin(uNow * .11 + seed * 2.), ct = cos(turn_), st = sin(turn_); P.xz = vec2(P.x * ct + P.z * st, P.z * ct - P.x * st); M.xz = vec2(M.x * ct + M.z * st, M.z * ct - M.x * st);
      #else
        P.xz *= broad;
      #endif
    #endif
    vec4 x, y, z; if (goes > .01) { pose(walk_.x, b, share, x, y, z); if (goes < .99) { vec4 x1, y1, z1; pose(walk_.y, b, share, x1, y1, z1); x = mix(x1, x, goes); y = mix(y1, y, goes); z = mix(z1, z, goes); } } else pose(walk_.y, b, share, x, y, z);
    vec4 q = vec4(P, 1.); P = vec3(dot(x, q), dot(y, q), dot(z, q)) * size; P.xz += off; P *= tall; M = vec3(dot(x.xyz, M), dot(y.xyz, M), dot(z.xyz, M)); vSpot = vec4(paint, kind, look3.a);
    #ifdef THING
      vec3 own = kind < .5 ? look0.rgb : kind < 1.5 ? look1.rgb : kind < 2.5 ? vec3(.10) : kind < 3.5 ? vec3(.62) : kind < 4.5 ? vec3(.62, .70, .82) : vec3(.9); vCloth = pow(own, vec3(2.2)) * paint.x; vSpot.w = clip.w > 0. ? look2.r : 0.; vRest = vec4(position, seed);
    #else
      vec3 c0, c1, c2; ivec4 d = ivec4(look4 * 255. + .5); if (kind < .5) { c0 = look0.rgb; c1 = uDyes[d.z]; c2 = uDyes[d.w]; } else if (kind < 1.5) { c0 = look1.rgb; c1 = uDyes[d.w]; c2 = c1; } else if (kind < 2.5) { c0 = c1 = c2 = look2.rgb; } else if (kind < 3.5) { c0 = uDyes[d.x]; c1 = c0 * .55; c2 = d.x == 0 || d.x == 30 ? c0 * 1.5 : vec3(.82); } else if (kind < 4.5) { c0 = c1 = c2 = uDyes[d.y]; } else { c0 = look2.rgb * vec3(.92, .72, .70); c1 = look2.rgb; c2 = look3.rgb; }
      #ifdef PICTURED
        vCloth = pow(c0, vec3(2.2)); vCloth1 = pow(c1, vec3(2.2)); vCloth2 = pow(c2, vec3(2.2));
      #else
        vCloth = (pow(paint.y < .25 ? c0 : paint.y < .75 ? c1 : c2, vec3(2.2)) + .013) * paint.x;
      #endif
    #endif
    float c = cos(stand.z), s = sin(stand.z); P = vec3(P.x * c + P.z * s + stand.x, P.y + dot(vec4(1., 4., 1., 0.), high) / 6. * (1. - uPart) + dot(vec4(0., 1., 4., 1.), high) / 6. * uPart, P.z * c - P.x * s + stand.y); M = vec3(M.x * c + M.z * s, M.y, M.z * c - M.x * s);
  }`;

/** Cloth, skin and hair in the light of the streets. `level`: how close; `what`: HEAD, THING or neither. */
function clothed(m, uniforms, code, level, what) {
  const own = m.isMeshDepthMaterial; m.defines = { ...m.defines, ...(level === NEAR && !what.includes('THING') ? { PICTURED: 1 } : {}), ...(level === FAR ? { FARAWAY: 1 } : {}), ...(what ? { [what]: 1 } : {}) }; m.customProgramCacheKey = () => 'people' + level + what + m.type;
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms); s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${own ? 'uniform vec3 uSunWay;' : ''}${code}`).replace('#include <beginnormal_vertex>', own ? '' : 'body(); vec3 objectNormal = M;').replace('#include <begin_vertex>', own ? 'body(); vec3 transformed = P + uSunWay * mix(.45, -.10, smoothstep(.15, .9, P.y));' : 'vec3 transformed = P; vSpot.w *= smoothstep(.45, 1.3, distance(cameraPosition.xz, modelMatrix[3].xz + stand.xy));'); if (own) return;   // the shadow shape is coarser than the one that is seen, so it stands a little behind it, or it would throw stains on it
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec4 vSpot; varying vec3 vCloth, vCloth1, vCloth2; uniform float uDay; uniform sampler2D uPicture;`)
      .replace('#include <color_fragment>', `vec3 base = vCloth;
        #ifdef PICTURED
          vec2 seen = texture2D(uPicture, vSpot.xy).rg; base = (mix(mix(vCloth, vCloth1, smoothstep(.15, .35, seen.g)), vCloth2, smoothstep(.65, .85, seen.g)) + .013) * (seen.r * 2.); if (vSpot.z > 4.5 && seen.r > .78 && seen.g > .3 && seen.g < .7) base = vec3(.42) * seen.r;   // the white of the eyes
        #endif
        diffuseColor.rgb = base * mix(vec3(.17, .20, .28), vec3(1.), uDay); diffuseColor.a = vSpot.w;`)
      .replace('#include <opaque_fragment>', `float night = 1. - uDay; if (night > 0.) outgoingLight += base * vec3(1., .66, .34) * night * (.055 + .16 * max(dot(normal, vec3(viewMatrix[1])), 0.));
        #ifdef THING
          if (vSpot.z > 3.5 && vSpot.z < 4.5) outgoingLight += base * mix(1.6, .25, uDay);
        #endif
        #include <opaque_fragment>`);
  }; return m;
}

const rgb = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
/** Everyone on foot. life.js says who is in view and how far away; the lists are written with its mesh() and put(). */
export class People {
  constructor(life, uniforms, mixing, spline, base = 'data/') { this.life = life; this.uniforms = uniforms; this.mixing = mixing; this.spline = spline; this.meshes = new Map(); this.late = []; this.faces = 0; this.ready = false; this.asked = null; this.base = base; }
  /** Load the shapes when the first person comes into view. */
  load() { return this.asked ||= this.fetch(); }
  async fetch() {
    const [shapes, picture] = await Promise.all([read(this.base), pictured(this.base)]), p = this.poses = poses(shapes.rigs), half = new Uint16Array(p.data.length); this.shapes = shapes; for (let i = 0; i < half.length; i++) half[i] = THREE.DataUtils.toHalfFloat(p.data[i]);
    const bones = new THREE.DataTexture(half, p.wide, p.high, THREE.RGBAFormat, THREE.HalfFloatType); bones.minFilter = bones.magFilter = THREE.LinearFilter; bones.needsUpdate = true; Object.assign(this.uniforms, { uBones: { value: bones }, uPicture: { value: picture }, uDyes: { value: DYES.map(c => new THREE.Vector3(...rgb(c).map(v => v / 255))) }, uSunWay: shared.uSunWay }); this.code = BODY(this.spline, p.wide, p.high); this.ready = true; this.life.was.x = 1e9;
  }
  material(level, what) { const k = `m${level}${what}`; this.made ||= {}; return this.made[k] ||= clothed(new THREE.MeshLambertMaterial({ ...this.mixing, side: level === FAR ? THREE.FrontSide : THREE.DoubleSide }), this.uniforms, this.code, level, what); }
  casts(what) { const k = 'd' + what; this.made ||= {}; return this.made[k] ||= clothed(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }), this.uniforms, this.code, what ? MIDDLE : FAR, what); }
  /** The draw for one shape, made when it is first needed. */
  mesh(kind, name, size) {
    const key = kind + name + size; let m = this.meshes.get(key); if (m) return m; const level = size === 'near' ? NEAR : size === 'middle' ? MIDDLE : FAR, thing = kind === 'thing', what = thing ? 'THING' : kind === 'heads' ? 'HEAD' : ''; let s; if (thing) { const k = new Kit(); THINGS[name](k); s = k.done(); } else s = this.shapes[kind][name][size];
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(s.position, 3)); g.setAttribute('normal', new THREE.BufferAttribute(s.normal, 3)); g.setAttribute('paint', new THREE.BufferAttribute(s.paint, 2)); g.setAttribute('bone', new THREE.BufferAttribute(s.bone, 4)); g.setIndex(new THREE.BufferAttribute(s.index, 1));
    m = this.life.mesh(g, this.material(level, what), level === NEAR ? 40 : level === MIDDLE && !thing ? 90 : thing ? 160 : 700, [['high', false], ['look0', true], ['look1', true], ['look2', true], ['look3', true], ...(thing ? [] : [['look4', true]]), ['clip', false]]); m.size = size;
    if (level === FAR) { m.castShadow = true; m.customDepthMaterial = this.casts(''); m.onBeforeShadow = () => m.geometry.instanceCount = m.all; m.onAfterShadow = () => m.geometry.instanceCount = m.n; } else if (name === 'stroller' || name === 'dog') { m.castShadow = true; m.customDepthMaterial = this.casts('THING'); } this.meshes.set(key, m); return m;
  }
  /** Everything ahead of time, for City.warm(). */
  async all() { await this.load(); for (const kind of ['outfits', 'heads']) for (const name in this.shapes[kind]) for (const size of ['near', 'middle']) this.mesh(kind, name, size); for (const name in this.shapes.far) this.mesh('far', name, 'far'); for (const name in THINGS) this.mesh('thing', name, 'middle'); }
  begin() { for (const m of this.meshes.values()) m.n = m.all = 0; this.late.length = 0; this.faces = 0; }
  /** Colours and poses as numbers, worked out once for each person. */
  numbers(v) {
    const l = v.look, p = this.poses, rig = this.shapes.outfits[l.outfit].rig, b = new Uint8Array(20); b.set([...rgb(l.top), Math.round((l.tall - .55) / .55 * 255), ...rgb(l.low), Math.round((l.broad - .88) / .30 * 255), ...rgb(l.skin), l.seed, ...rgb(l.hair), 255, l.shoe, l.extra, l.second, l.third]); const stride = WALKS[l.walk] * l.tall, clip = [p.walk(rig, l.walk), p.stand(rig, l.stand || 'wait'), stride, l.walk === 'ride' ? -.35 : l.gaze];
    const things = l.things.map(t => { const q = new Uint8Array(16), dog = t.name === 'dog' ? p.dog : [0, 0]; q.set([...rgb(t.color), b[3], ...rgb(t.other), b[7], 255, 0, 0, l.seed, dog[0] >> 8, dog[0] & 255, dog[1] >> 8, dog[1] & 255]); return { name: t.name, bytes: q, clip: [clip[0], clip[1], stride, p.at(rig)] }; }); return v.numbers = { look: l, bytes: b, clip, things };
  }
  write(m, v, bytes, clip, fade, up) {
    const n = this.life.put(m, v.h, clip[2] * 256); if (n < 0) return; const o = n * 4, e = m.extra; e.high.array.set(up, o); for (let k = 0; k < bytes.length / 4; k++) e['look' + k].array.set(bytes.subarray(k * 4, k * 4 + 4), o); if (bytes.length > 16) e.look3.array[o + 3] = fade; else e.look2.array[o] = fade; e.clip.array.set(clip, o);
  }
  /** Someone in view, d metres away; `close` and `middle` are how far the finer shapes reach. */
  add(v, d, close, middle, fade) {
    if (!this.ready) return void this.load(); const n = v.numbers?.look === v.look ? v.numbers : this.numbers(v), l = v.look, put = (kind, name, size, bytes, clip, f) => { const m = this.mesh(kind, name, size); if (m.n < m.most) this.write(m, v, bytes, clip, f, v.ups); };
    if (d < middle) {
      const k = Math.min(1, Math.max(0, (close - d) / 1.2)); if (k > 0) { put('outfits', l.outfit, 'near', n.bytes, n.clip, Math.round(fade * k)); put('heads', l.head, 'near', n.bytes, n.clip, Math.round(fade * k)); } if (k < 1) { put('outfits', l.outfit, 'middle', n.bytes, n.clip, fade); put('heads', l.head, 'middle', n.bytes, n.clip, fade); }
      this.late.push(v, n);
    } else put('far', l.far, 'far', n.bytes, n.clip, fade);
    if (d < middle * 1.6) for (const t of n.things) if (d < middle || t.name === 'stroller' || t.name === 'dog' || t.name === 'pack') put('thing', t.name, 'middle', t.bytes, t.clip, fade);
  }
  /** Those drawn finely still throw the shadow of the coarse shape: they come at the end of its list. */
  end() {
    for (const m of this.meshes.values()) { m.all = m.n; this.faces += m.n * m.faces; } for (let i = 0; i < this.late.length; i += 2) { const v = this.late[i], q = this.late[i + 1], m = this.mesh('far', v.look.far, 'far'), n = m.n; m.n = Math.max(m.all, n); this.write(m, v, q.bytes, q.clip, 255, v.ups); m.all = m.n; m.n = n; }
  }
}
