// Famous buildings from the street: when the camera comes near one, a model in real relief takes the place of its simple walls (tools/icons), which go on throwing the shadow.
//
// famous-list.js says which there are, famous-<file>.js draws them with the tools of famous-kit.js, in famous-worker.js. Here they are loaded and shown, and here is the one material they all share.
// Shadows of ledges, reveals and pillars are not taken from the shadow map, which is too coarse, but worked out in the shader: every corner knows what stands to its left and right, above and below, as distance over depth.
import * as THREE from 'three';
import { free, lean } from './bytes.js';
import { FAMOUS } from './famous-list.js';
import { NAMES, RECT } from './famous-ornament.js';
import { Helper } from './helper.js';
import { shared } from './railway.js';
import { handOver } from './unpack.js';

const TEXELS = 6, ROOM = 128;   // of the table of surfaces: six texels to a row, one row for each surface of a building

const CODE = `
  uniform highp sampler2D uLooks; uniform sampler2D uOrnament; uniform highp sampler2DArray uSurface; uniform float uDay, uShow, uSolid, uGlassTo, uHole; varying vec3 vBy, vFace; varying vec2 vAt; varying vec4 vCave, vLook;
  const vec4 RECT[${NAMES.length}] = vec4[${NAMES.length}](${NAMES.map(n => n ? `vec4(${RECT[n].slice(0, 4).map(v => v.toFixed(1)).join(',')})` : 'vec4(0.)').join(',')});
  const vec2 SIZE[8] = vec2[8](vec2(1.68, 1.608), vec2(2.6), vec2(2.2), vec2(3.6), vec2(2.4), vec2(2.), vec2(1.1), vec2(7., 9.));   // as in facade.js
  float hash(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
  float inside(float a, float b, float x, float w) { return smoothstep(a - w, a + w, x) - smoothstep(b - w, b + w, x); }
  float line(float x, float h, float w) { return (1. - smoothstep(h - w, h + w, abs(x))) * min(1., h * 2.5 / w); }
  vec4 surface(vec2 q, int m, vec2 dx, vec2 dy) { return textureGrad(uSurface, vec3(q / SIZE[m], float(m)), dx / SIZE[m], dy / SIZE[m]); }
  vec3 cloth(float h) { return h < .2 ? vec3(.55, .50, .42) : h < .38 ? vec3(.36, .25, .15) : h < .56 ? vec3(.07, .09, .16) : h < .72 ? vec3(.11) : h < .84 ? vec3(.62, .62, .60) : h < .92 ? vec3(.28, .05, .06) : vec3(.13, .17, .12); }   // goods in shop windows
  /** The room behind a pane: q a place on the glass that goes from 0 to box, slip how far the view moves along the wall for each metre into it. How bright its lamp makes that place is in w. */
  vec4 room(vec2 q, vec2 box, vec2 slip, vec3 id, float deep, float low) {
    vec2 lo = vec2(-.5, -low), hi = box + vec2(.5, .3), d2 = mix(q - lo, hi - q, step(0., slip)) / max(abs(slip), 1e-3); float d = min(min(d2.x, d2.y), deep), a = hash(id); vec2 h = q + slip * d; vec3 paint = a < .5 ? vec3(.62, .56, .46) : a < .8 ? vec3(.60, .60, .58) : vec3(.42, .47, .50), c; float glare = 0.;
    if (d >= deep) c = paint * (1. - .5 * line(h.x - box.x * (.3 + .4 * a), .45, .04) * step(h.y, 1.4)); else if (d2.x < d2.y) c = paint * .8; else if (slip.y > 0.) { vec2 g = vec2(fract(h.x / 1.8) - .5, fract(d / 2.4) - .5) * vec2(1.8, 2.4); c = vec3(.72); glare = exp(-9. * dot(g, g) * vec2(1., .3).x); } else c = vec3(.26, .19, .13);
    return vec4(c, .55 / (1. + .15 * d) + 1.5 * glare);
  }`;

/** What replaces three.js's colour of the surface. Leaves for the light: `lean` how the surface tilts, `lit` how much of the sun gets here, `sky_` how much of the sky, `shine`, `glow`, and `warp`, the unevenness of glass. */
const COLOUR = `
  int id = int(vLook.x * 255. + .5), orn = int(vLook.z * 255. + .5); float seed = floor(vLook.w * 255. + .5), night = 1. - uDay, shine, rough, lit = 1., sky_ = vLook.y, metal = 0.; vec3 lean = vec3(0.), glow = vec3(0.), warp = vec3(0.);
  #define S(k) texelFetch(uLooks, ivec2(k, id), 0)
  vec4 A = S(0), B = S(1), C = S(2), D = S(3), E = S(4); float deep = S(5).x; int kind = int(A.w + .5);
  vec3 face = normalize(vFace), dx = dFdx(vBy), dy = dFdy(vBy); vec2 ux = dFdx(vAt), uy = dFdy(vAt); float det = ux.x * uy.y - uy.x * ux.y, turn = det < 0. ? -1. : 1.;
  bool wall = abs(face.y) < .8; vec3 along = wall ? normalize(vec3(face.z, 0., -face.x)) : vec3(1., 0., 0.), rise = cross(face, along);   // to the right and up on the wall
  vec3 T = (dx * uy.y - dy * ux.y) * turn, V = (dy * ux.x - dx * uy.x) * turn; T -= face * dot(T, face); V -= face * dot(V, face); float lt = length(T), lv = length(V); T = lt > 1e-12 ? T / lt : along; V = lv > 1e-12 ? V / lv : rise;   // the way the pattern runs
  vec2 unit = vec2(lt, lv) / max(abs(det), 1e-12), at = orn == 0 && kind != 1 && kind != 2 && kind != 6 ? vAt : vec2(dot(vBy, along), dot(vBy, rise)), gx = dFdx(at), gy = dFdy(at), wide = abs(gx) + abs(gy); vec3 c = A.rgb;
  // The sun and the sky, as far as what stands around lets them in.
  { vec4 q = max(vCave, 0.); q = .5 + .5 * q / sqrt(1. + q * q); sky_ *= q.x * q.y * q.z * (.4 + .6 * q.w); if (wall && uDay > 0.) { float s = max(dot(uSunWay, face), .02); vec2 go = vec2(dot(uSunWay, along), dot(uSunWay, rise)) / s; vec3 e = .03 + .7 * fwidth(vCave.xyz); vec3 l = smoothstep(-e, e, vCave.xyz + vec3(go.x, -go.x, -go.y)); lit = l.x * l.y * l.z; } }
  if (kind == 1 || kind == 2) {   // glass in its frame
    vec3 v = normalize(vWorldAt - cameraPosition); vec2 slip = vec2(dot(v, along), dot(v, rise)) / max(abs(dot(v, face)), .18), size = C.xy * unit, U = vAt / C.xy, q = fract(U) * size, w = max((abs(ux) + abs(uy)) * unit * .6, .002), e = abs(fract(vAt + .5) - .5) * unit; vec3 who = vec3(floor(U + 1e-4), seed); float a = hash(who), b = hash(who + 7.3), on = step(1. - E.x, hash(who + 3.1));
    float rim = max(1. - inside(C.w, size.x - C.w, q.x, w.x) * inside(C.w, size.y - C.w, q.y, w.y), max(line(e.x, C.z * .5, w.x), line(e.y, C.z * .5, w.y)));
    vec4 r = kind == 1 ? (w.x < .06 ? room(q, size, slip, who, deep, .8) : vec4(.42, .38, .31, .5)) : room(q, size, slip, who, deep, 0.); vec3 in_ = r.rgb; float bright = r.w;
    if (kind == 1) {   // blinds and curtains, each drawn as somebody left it
      float blind = D.w > .01 ? (b < .4 ? 0. : .12 + .6 * fract(b * 9.)) * step(b, D.w + .4) : 0., drawn = smoothstep(-w.y, w.y, q.y - size.y * (1. - blind)), slats = 1. - .16 * step(.5, fract(q.y / .05)) * (1. - smoothstep(.006, .02, w.y)); in_ = mix(in_, (a < .6 ? vec3(.70, .67, .59) : vec3(.55, .52, .45)) * slats, drawn); bright = mix(bright, .48, drawn);
      c = in_ * mix(.05 + .08 * a, .36, drawn) * D.rgb / vec3(.0144, .0212, .0252) * .8 * (1. - .35 * smoothstep(.5, 0., size.y - q.y)); glow = in_ * bright * on * mix(vec3(1., .72, .40), vec3(1., .90, .74), step(.6, a)) * .95;
    } else {   // a shop: goods behind the glass and on shelves further in, lit all day
      vec2 far = q + slip * 2.4, sh = vec2(far.x / .26, far.y / .5), si = floor(sh), sf = fract(sh); float has = hash(vec3(si, seed + 5.)); vec3 goods = cloth(fract(has * 7.1)); if (far.y > .1 && far.y < 2.5 && a < .8) in_ = mix(in_, mix(in_ * .8, goods, inside(.08, .92, sf.x, .05) * inside(.08, .4 + .45 * has, sf.y, .05)), .8 * (1. - smoothstep(.1, .3, w.x * 4.)));
      vec2 near_ = q + slip * .5; float col = floor(near_.x / .7), g = hash(vec3(col, seed, 2.)), x = (fract(near_.x / .7) - .5) * .7, tall = .5 + 1.1 * g, y = near_.y - .35, body = g > .35 ? max(line(x, .17 - .05 * smoothstep(tall * .5, tall * .85, y), w.x) * inside(0., tall * .84, y, w.y), 1. - smoothstep(.09 - w.x, .09 + w.x, length(vec2(x, y - tall * .95)))) : 0.; in_ = mix(in_, y > tall * .84 ? vec3(.52, .47, .40) : cloth(fract(g * 5.3)) * (1. - .25 * step(y, tall * .42)), body); in_ = mix(in_, vec3(.40, .36, .30), inside(-.5, .35, near_.y, w.y));
      bright = max(bright, .6); c = in_ * vec3(1.1, .97, .78) * (.10 + .30 * bright); glow = in_ * bright * step(b, .85) * vec3(1., .84, .60) * 1.2;
    }
    c = mix(c, A.rgb, rim); glow *= 1. - rim; shine = B.w * (1. - rim); rough = 0.; warp = (vec3(hash(who + .7), hash(who + 1.9), hash(who + 4.4)) - .5) * .03; metal = 0.;
  } else if (kind == 4) {   // the Stars and Stripes
    float s = fract(vAt.y * 6.5), aa = fwidth(vAt.y * 6.5); c = mix(vec3(.42, .015, .03), vec3(.72), smoothstep(.5 - aa, .5 + aa, s)); if (vAt.x > .6 && vAt.y > .4615) { vec2 g = fract((vAt - vec2(.6, .4615)) * vec2(15., 9.3)) - .5; c = mix(vec3(.015, .025, .12), vec3(.7), (1. - smoothstep(.16, .30, length(g))) * (1. - smoothstep(.2, .6, aa))); } shine = 0.; rough = 1.;
  } else {
    float px = max(wide.x * .5, wide.y); int skin = int(B.x + .5); vec2 tilt = vec2(0.); vec4 s = surface(at + seed * .37, skin, gx, gy), g = surface(at * vec2(1., .55) + 3.1, 7, gx, gy * .55); c *= (1. + (s.r - .5) * .62 * B.y) * (1. + (g.r - .5) * .46 * D.z); tilt += (s.gb - .5) * 1.7 * B.z; shine = B.w; rough = E.z; metal = D.w;
    if (C.x > 0. && orn == 0 && kind == 0 && wall) {   // blocks in courses, their edges rounded
      float row = floor(at.y / C.y + .002), x = at.x / C.x + D.x * mod(row, 2.), id_ = floor(x), a = hash(vec3(id_, row, 4.)); vec2 f = vec2(fract(x), fract(at.y / C.y + .002)), d = (.5 - abs(f - .5)) * C.xy, w = max(wide * .6, .002), j = (1. - smoothstep(C.z * .5 - w, C.z * .5 + w, d)) * min(vec2(1.), C.z / max(wide, .001));
      c *= 1. + (a - .5) * .17 * D.y * (1. - smoothstep(.2, .7, wide.y)); c = mix(c, c * vec3(1.03, .985, .93), (fract(a * 17.) - .4) * D.y); c *= 1. - C.w * max(j.x, j.y); vec2 lip = (1. - smoothstep(vec2(C.z * .4), vec2(C.z * 1.5 + .004), d)) * (1. - j); tilt += sign(f - .5) * lip * 1.3 * C.w; sky_ *= 1. - .5 * C.w * max(j.x, j.y);
    }
    if (kind == 6) { float f = fract(vAt.x) - .5, w = fwidth(vAt.x), k = 1. - smoothstep(.25, .8, w); tilt.x += f * 2.6 * k; float ridge = smoothstep(.36, .5, abs(f)); sky_ *= mix(.62, 1., mix(.5, ridge, k)); }
    if (orn > 0) {   // carved ornament
      vec4 R = RECT[orn]; vec2 q = vec2(R.z > 1000. && orn < ${NAMES.length - 1} || orn == ${NAMES.indexOf('acanthus')} || orn == ${NAMES.indexOf('balusters')} || orn == ${NAMES.indexOf('grille')} || orn == ${NAMES.indexOf('flutes')} ? fract(vAt.x) : clamp(vAt.x, 0., 1.), 1. - clamp(vAt.y, 0., 1.)), ox = ux * vec2(R.z, -R.w), oy = uy * vec2(R.z, -R.w); float coarse = max(length(ox), length(oy)), k = min(1., R.w * .16 / max(coarse, .001));
      vec3 o = textureGrad(uOrnament, (R.xy + q * R.zw) / 1024., ox * k / 1024., oy * k / 1024.).rgb; float keep = 1. - smoothstep(R.w * .16, R.w * .5, coarse); vec2 way = (o.rg * 255. - 128.) / 127. * keep * E.w; float up = sqrt(max(1. - dot(way, way), .05)); if (kind == 3) { if (mix(o.b, .6, 1. - keep) < .11) discard; }
      lean = face * (up - 1.) + T * way.x + V * way.y; float hollow = mix(1., o.b, E.w); sky_ *= mix(.75, mix(.30, 1., hollow), keep); c *= mix(.80, 1., smoothstep(.2, .9, hollow)); lit *= mix(1., smoothstep(.10, .55, o.b), .75 * E.w * keep);
    }
    lean += along * tilt.x + rise * tilt.y;
    glow = c * vec3(1., .74, .46) * E.y * (.35 + .65 * exp(-vBy.y / 14.)) * max(sky_, .15);
  }
  diffuseColor.rgb = c * mix(vec3(.16, .19, .27), vec3(1.), uDay);`;

export class Famous {
  /** `uniforms` are those of surfaces() in facade.js; `glass` those of City.see(). */
  constructor(base, small, uniforms, glass) {
    this.base = base; this.small = small; this.object = new THREE.Group(); this.places = FAMOUS.map(p => ({ ...p, simple: [], level: 0, want: 0, models: {} })); this.jobs = new Map(); this.next = 0; this.changed = false; this.shared = { ...uniforms, ...glass, uDay: shared.uDay, uOrnament: { value: null } }; this.program = null;
    const t = new THREE.DataTexture(new Uint8Array([128, 128, 255, 255]), 1, 1); t.needsUpdate = true; this.shared.uOrnament.value = t;
  }
  ask(kind, extra) {
    if (!this.worker) { this.worker = new Helper(new URL('./famous-worker.js', import.meta.url), this.small ? 1500 : 0, ({ data }) => { const j = this.jobs.get(data.id); this.jobs.delete(data.id); data.error ? j.no(new Error(data.error)) : j.ok(data.out); });
      this.ask('ornament').then(({ data, side }) => { const t = new THREE.DataTexture(data, side, side); t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; this.shared.uOrnament.value.dispose(); this.shared.uOrnament.value = handOver(t); this.changed = true; }).catch(e => console.warn('No ornament', e)); }
    return new Promise((ok, no) => { const id = this.next++; this.jobs.set(id, { ok, no }); this.worker.send({ id, kind, base: this.base, small: this.small, ...extra }); });
  }
  /** Takes the walls of the famous ones out of the shapes of icons.json, so that they can step aside; roofs with the photo on them stay, and so does what is higher than the detail goes: walls that reach past it are cut in two. Leaves the triangles that stay in g.index, with g.ends to say whose they are, and returns [place, its triangles]. */
  split(g) {
    const { index, names, ends } = g, out = [], more = { position: [], wall: [], look: [], spot: [] }, size = { position: 3, wall: 4, look: 4, spot: 2 }, count = g.position.length / 3; let n = count, at = 0, stay = 0, room = index.length; for (const { name } of this.places) { const i = names.indexOf(name); if (i >= 0) room += ends[i] - (ends[i - 1] || 0); } const left = new Uint32Array(room);   // cutting makes one triangle two at the most
    const get = (k, i, o) => i < count ? g[k][i * size[k] + o] : more[k][(i - count) * size[k] + o], between = (a, b, t) => { for (const k in more) for (let o = 0; o < size[k]; o++) more[k].push(get(k, a, o) + (get(k, b, o) - get(k, a, o)) * (k === 'wall' ? 0 : t)); return n++; };
    names.forEach((name, i) => {
      const own = this.places.find(p => p.name === name), to = ends[i], low = [], cut = own?.cut ?? 1e4; if (!own) { left.set(index.subarray(at, to), stay); stay += to - at; at = to; ends[i] = stay; return; }
      for (; at < to; at += 3) {
        const t = [index[at], index[at + 1], index[at + 2]], h = t.map(k => g.position[k * 3 + 1]); if (g.wall[t[0] * 4 + 3] === 144 && !this.bare(own, t, g.position, 0, 0) || Math.min(...h) >= cut - .06) { left.set(t, stay); stay += 3; continue; } if (Math.max(...h) <= cut + .06) { low.push(...t); continue; }
        const under = [], over = []; for (let q = 0; q < 3; q++) { const a = t[q], b = t[(q + 1) % 3], ha = h[q], hb = h[(q + 1) % 3]; (ha > cut ? over : under).push(a); if (ha > cut !== hb > cut) { const m = between(a, b, (cut - ha) / (hb - ha)); under.push(m); over.push(m); } } for (let q = 2; q < under.length; q++) low.push(under[0], under[q - 1], under[q]); for (let q = 2; q < over.length; q++, stay += 3) left.set([over[0], over[q - 1], over[q]], stay);
      } ends[i] = stay; if (low.length) out.push([own, new Uint32Array(low)]);
    }); if (n > count) for (const k in more) { const v = new g[k].constructor(n * size[k]); v.set(g[k]); v.set(more[k], count * size[k]); free(g[k]); g[k] = v; } g.index = left.slice(0, stay); return out;
  }
  /** The same for a house among the city's own shapes, from the mesh of square i, j: its walls become a mesh of their own, and vanish from the big one. */
  take(m, i, j, make) {
    let runs = null;   // [from, to, x, y]: where in the list of triangles a building lies that stands at (x, y)
    for (const p of this.places) for (const [bx, by] of p.bins || []) if (Math.floor(bx / 2000) === i && Math.floor(by / 2000) === j) {
      const g = m.geometry, spot = g.attributes.spot.array, y = g.attributes.position.array, list = g.index.array, x0 = Math.round(bx - i * 2000), y0 = -Math.round(by - j * 2000), seen = new Set(), low = [], cut = (p.cut ?? 1e4) + .06, boxes = Array.isArray(p.bare), near = 3.01 + (boxes ? 3 * p.r : 0);
      if (!runs) { runs = []; let r = null; for (let t = 0; t < list.length; t += 3) { const x = spot[list[t] * 2], z = spot[list[t] * 2 + 1]; if (r && r[2] === x && r[3] === z) r[1] = t + 3; else runs.push(r = [t, t + 3, x, z]); } }
      for (const [from, to, x, z] of runs) if (Math.abs(x - x0) + Math.abs(z - y0) < near) for (let t = from; t < to; t += 3) { const a = list[t], b = list[t + 1], c = list[t + 2]; const mine = Math.abs(spot[a * 2] - x0) < 1.5 && Math.abs(spot[a * 2 + 1] - y0) < 1.5; if (!mine && (!boxes || Math.abs(spot[a * 2] - x0) + Math.abs(spot[a * 2 + 1] - y0) > 3 * p.r)) continue; const bare = p.bare && (mine || boxes) && this.bare(p, [a, b, c], y, i * 2000, -j * 2000); if (!bare) { if (!mine) continue; const h = [a, b, c].map(k => y[k * 3 + 1]), top = Math.max(...h); if (top > cut || top - Math.min(...h) < .3) continue; } const key = [a, b, c].sort().join(); if (!seen.has(key)) { seen.add(key); low.push(a, b, c); } list[t + 1] = list[t + 2] = a; }
      if (low.length) this.stand(p, make(new Uint32Array(low)));
    }
  }
  /** Must this piece of roof go as well? */
  bare(p, t, at, ox, oz) {
    if (!Array.isArray(p.bare)) return !!p.bare; const [X, Z, H] = [0, 2, 1].map(k => (at[t[0] * 3 + k] + at[t[1] * 3 + k] + at[t[2] * 3 + k]) / 3), dx = X + ox - p.x, dy = -Z - oz - p.y, a = p.turn * Math.PI / 180, x = dx * Math.cos(a) + dy * Math.sin(a), y = dy * Math.cos(a) - dx * Math.sin(a);
    return p.bare.some(b => x > b[0] && y > b[1] && H > b[2] && x < b[3] && y < b[4] && H < b[5]);
  }
  stand(p, m) { p.simple = p.simple.filter(q => q.parent); p.simple.push(m); m.userData.away = !!p.shown; }
  see(solid) { this.thin = solid < 1; for (const m of this.object.children) m.material.alphaToCoverage = this.thin; }
  material(looks) {
    const m = new THREE.MeshLambertMaterial({ alphaToCoverage: !!this.thin, side: THREE.FrontSide, shadowSide: THREE.BackSide }), t = new THREE.DataTexture(looks, TEXELS, looks.length / TEXELS / 4, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; const own = m.own = { uLooks: { value: t }, uShow: { value: 1 } }; Object.assign(m, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
    m.customProgramCacheKey = () => 'famous'; m.onBeforeCompile = s => {
      Object.assign(s.uniforms, this.shared, own);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 cave, look; varying vec3 vBy, vFace, vWorldAt; varying vec2 vAt; varying vec4 vCave, vLook;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvBy = position; vFace = normal; vAt = uv; vCave = cave; vLook = look; vWorldAt = (modelMatrix * vec4(position, 1.)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <clipping_planes_pars_fragment>', `#include <clipping_planes_pars_fragment>\nvarying vec3 vWorldAt; ${CODE}`).replace('#include <color_fragment>', COLOUR)
        .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = normalize(normal + mat3(viewMatrix) * lean);').replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directDiffuse *= lit; reflectedLight.indirectDiffuse *= sky_;')
        .replace('#include <opaque_fragment>', `diffuseColor.a = mix(uSolid, 1., max(smoothstep(uGlassTo, uGlassTo * 1.25 + 1., length(vViewPosition)), uHole > 0. ? smoothstep(uHole, uHole * 1.5, length(vViewPosition.xy) / max(vViewPosition.z, .1)) : 0.));
          if (shine > 0.) { vec3 v = normalize(vWorldAt - cameraPosition), n = normalize(face + lean + warp), r = reflect(v, n); float edge = pow(1. - max(dot(-v, n), 0.), 4.), glint = max(dot(r, uSunWay), 0.); vec3 m = reflected(r, rough); m = mix(m, m * c * 1.9, metal); outgoingLight = mix(outgoingLight, m * mix(.5 + .5 * sky_, 1., .5), shine * mix(.26 + .66 * edge, .75, metal)); outgoingLight += uDay * lit * shine * (rough < .1 ? pow(glint, 700.) * 2.4 + pow(glint, 40.) * .14 : pow(glint, 24.) * .5) * vec3(1., .86, .62) * mix(vec3(1.), c * 1.8, metal) * step(.05, dot(directLight.color, vec3(1.))); }
          outgoingLight += glow * night;\n#include <opaque_fragment>`);
    }; return m;
  }
  async load(p, fine) {
    const got = p.models[fine] = { busy: true }; try {
      const d = await this.ask('model', { place: { file: p.file, draw: p.draw || p.file, turn: p.turn, x: p.x, y: p.y }, fine: this.small ? 0 : fine }), g = new THREE.BufferGeometry(), put = (name, a, n, norm) => g.setAttribute(name, new THREE.BufferAttribute(a, n, norm)); put('position', d.position, 3); put('normal', d.normal, 4, true); put('uv', d.uv, 2); g.setAttribute('cave', new THREE.Float16BufferAttribute(d.cave, 4)); put('look', d.look, 4, true); g.setIndex(new THREE.BufferAttribute(d.index, 1)); lean(g);
      const m = new THREE.Mesh(g, this.material(d.looks)); m.position.set(p.x, 0, -p.y); m.receiveShadow = true; m.castShadow = d.cast > 0; m.renderOrder = -39; m.onBeforeShadow = () => g.setDrawRange(0, d.cast); m.onAfterShadow = () => g.setDrawRange(0, Infinity); m.visible = false; m.userData.triangles = d.index.length / 3; Object.assign(got, { busy: false, mesh: m }); this.object.add(m); this.changed = true;
    } catch (e) { console.warn('Famous building', p.name, e); got.failed = true; got.busy = false; }
  }
  drop(p, fine) { const m = p.models[fine]?.mesh; if (p.models[fine]?.busy) return; delete p.models[fine]; if (m) { this.object.remove(m); m.geometry.dispose(); m.material.own.uLooks.value.dispose(); m.material.dispose(); } }
  get waiting() { let n = 0; for (const p of this.places) for (const m of Object.values(p.models)) if (m.busy) n++; return n; }
  /** (x, y) is where the camera is on the map, h how high; `busy`: other things are loading, so phones wait, and then build one model after another. */
  update(x, y, h, on, busy) {
    const far = this.small ? 280 : 340, ahead = this.small ? 20 : 90, keep = this.small ? 60 : 140, close = this.small ? -1e3 : 80;   // phones have one level only, and hardly any that is out of sight
    for (const p of this.places) p.d = on ? Math.hypot(Math.max(0, Math.hypot(p.x - x, p.y - y) - p.r), Math.max(0, h - 60)) : 1e9;
    const order = p => p.d - (p.shown === 2 ? 12 : 0), finest = [...this.places].sort((a, b) => order(a) - order(b)).slice(0, 2);   // only two at their finest: three stand together at Lexington Avenue and 42nd Street
    for (const p of this.places) {
      const { d } = p, now = p.shown || 0, near = finest.includes(p), want = near && d < close + (now === 2 ? 15 : 0) ? 2 : d < far + (now ? 25 : 0) ? 1 : 0; if (d < far + ahead && !(this.small && (busy || this.waiting))) { const first = near && d < close + 40 ? [2] : [1]; for (const f of first) if (!p.models[f]) this.load(p, f); }
      const best = want && (p.models[want]?.mesh ? want : p.models[3 - want]?.mesh ? 3 - want : 0); if (best !== now) { for (const f of [1, 2]) if (p.models[f]?.mesh) p.models[f].mesh.visible = f === best; for (const m of p.simple) m.userData.away = !!best; p.shown = best; this.changed = true; }
      for (const f of [1, 2]) if (p.models[f]?.mesh && f !== best && d > (f === 2 ? close + 80 : far + keep) || p.models[f]?.mesh && f === 1 && best === 2) this.drop(p, f);
    }
  }
}
