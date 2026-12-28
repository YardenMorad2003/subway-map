// The ground from close by: asphalt, curbs, sidewalks, and what is painted on the road. From further away the aerial photo takes over.
// Shapes: street-shapes.js. Data: site/data/g/ (tools/streets), from the city's own drawings of its roads and sidewalks. Where a line runs between two curbs is worked out; patches, cracks and stains are made up.
//
// The road is an opening in the ground through which the curbs of its far side show, so the order of drawing is enough: sidewalks first, then roads, their paint, curbs, and ramps last.
import * as THREE from 'three';
import { floored, shared } from './railway.js';
import { PHOTO } from './earth.js';
import { AIR } from './light.js';
import { BIKE, BUS, DASH, DOUBLE, FACE, GREEN, GUTTER, HATCH, LADDER, LINES, PLAZA, RAMP, RED, ROAD, STONE, STOP, SUNK, WALK, ZEBRA } from './street-shapes.js';

const CELL = 2000, SIDE = 1024, LAYERS = 4, ORDER = [-13, -12, -11], [ASPHALT, WORN, CONCRETE] = [0, 1, 2];   // pixels and number of the pictures in data/ground.webp

const COMMON = `
  precision highp sampler2DArray; uniform sampler2DArray uGround; uniform float uNear, uAmount; uniform vec3 uHaze, uSunAt, uTone; ${AIR} uniform float uHazeNear, uHazeFar; varying vec2 vAt; varying vec3 vWorld;
  float rand(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  float cloud(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(rand(i), rand(i + vec2(1., 0.)), f.x), mix(rand(i + vec2(0., 1.)), rand(i + 1.), f.x), f.y); }
  float grain(int layer, vec2 p) { return texture(uGround, vec3(p, float(layer))).r * 2.; }   // 1 on average
  /** How much of a pixel, w wide, lies between a and b. */
  float span(float a, float b, float x, float w) { return clamp((min(x + w * .5, b) - max(x - w * .5, a)) / w, 0., 1.); }
  bool under(vec2 a, vec2 b, float half_) { vec2 p = vWorld.xz * vec2(1., -1.) - a, d = b - a; float l = length(d); d /= l; float s = dot(p, d); return s > 0. && s < l && abs(dot(p, vec2(-d.y, d.x))) < half_; }
  // The car tunnels under the rivers, from shore to shore: the city's list of roads has them, but no one sees them from above.
  bool tunnel() { vec2 p = vWorld.xz; if (p.x < -7000. || p.x > -900. || p.y < -4000. || p.y > 4900.) return false;
    return under(vec2(-5554., -3182.), vec2(-5506., -3370.), 26.) || under(vec2(-5512., -3345.), vec2(-5200., -4298.), 34.) || under(vec2(-5230., -4220.), vec2(-4933., -4846.), 34.) || under(vec2(-6842., -93.), vec2(-5208., -449.), 45.) || under(vec2(-5550., 3872.), vec2(-4485., 3385.), 55.) || under(vec2(-1514., 1999.), vec2(-928., 1422.), 50.); }
  float left() { if (tunnel()) return 0.; float far = distance(vWorld, cameraPosition); return uAmount * (1. - smoothstep(uNear * .55, uNear, far)); }
  vec3 finish(vec3 c, float shine) {
    vec3 v = normalize(vWorld - cameraPosition); float far = distance(vWorld, cameraPosition), low = pow(1. - clamp(-v.y, 0., 1.), 5.); vec3 r = vec3(v.x, -v.y, v.z);
    c = mix(c, uHaze, low * shine) + vec3(1., .9, .72) * pow(max(dot(r, uSunAt), 0.), 24.) * shine * .35;
    return mix(aired(film(c * uTone * 1.05), vWorld - cameraPosition), uHaze, smoothstep(uHazeNear, uHazeFar, far)); }`;

const groundVertex = `attribute vec4 about; varying vec2 vAt; varying vec3 vWorld; varying vec3 vAbout; void main() { vAt = vec2(position.x, -position.z); vAbout = about.xyz; vec4 w = modelMatrix * vec4(position, 1.); vWorld = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`;
const groundFragment = `${PHOTO} ${COMMON} varying vec3 vAbout; uniform vec2 uCorner;
  vec3 asphalt(vec2 p, vec2 q, float w) {
    float fine = grain(${ASPHALT}, p / 2.6), rough = grain(${ASPHALT}, p.yx / 7.3 + .3), old = grain(${WORN}, q / vec2(23., 19.)), wide = cloud(p / 55.) * .6 + cloud(p / 21. + 7.) * .4;
    float c = .150 * mix(.80, 1.22, wide) * mix(1., fine, .62) * mix(1., rough, .30) * mix(1., old, .50);
    // Where the street was opened and filled again.
    for (int k = 0; k < 2; k++) { vec2 g = k == 0 ? vec2(23., 9.) : vec2(11., 14.), o = q + float(k) * vec2(5., 3.) + vec2(cloud(vec2(floor(q.y / g.y), 3.)) * 9., 0.), i = floor(o / g), f = o - i * g; float r = rand(i + float(k) * 41.); if (r > .42) continue;
      vec2 half_ = vec2(.7 + rand(i + 3.) * (k == 0 ? 6.5 : 1.6), .5 + rand(i + 5.) * 1.1), mid = half_ + .3 + (g - 2. * half_ - .6) * vec2(rand(i + 7.), rand(i + 9.)); vec2 d = abs(f - mid) - half_; float e = max(d.x, d.y), in_ = 1. - smoothstep(-w * .5, w * .5, e), seam = 1. - smoothstep(.03, .05 + w, abs(e));
      c *= mix(1., mix(.62, 1.13, rand(i + 11.)) * mix(1., fine, .3), in_); c *= 1. - .42 * seam * clamp(.08 / w, 0., 1.); }
    // Manhole covers.
    { vec2 g = vec2(19., 6.5), i = floor(q / g), f = q - i * g, m = vec2(1.) + (g - 2.) * vec2(rand(i + 13.), rand(i + 17.)); if (rand(i + 23.) < .34) { vec2 u = f - m; float d = length(u), rim = 1. - smoothstep(.38 - w, .38 + w, d); if (rim > 0.) { vec2 s = abs(fract(u * 9.) - .5); float knob = smoothstep(.18, .30, max(s.x, s.y)) , near = clamp(.03 / w, 0., 1.); c = mix(c, .058 * mix(1., .72 + .7 * knob, near) * (1. - .55 * span(.30, .335, d, w)), rim); } } }
    // Oil and rubber.
    c *= 1. - .20 * smoothstep(.55, .85, cloud(q * vec2(.05, .55))) ; return vec3(c) * vec3(.985, 1., 1.03);
  }
  vec3 slabs(vec2 p, vec2 q, float w) {
    vec2 g = q / 1.52, i = floor(g), f = (g - i) * 1.52; float one = rand(i), joint = max(span(-.009, .009, f.x, w) + span(1.511, 1.529, f.x, w), span(-.009, .009, f.y, w) + span(1.511, 1.529, f.y, w)), turn = floor(rand(i + 31.) * 4.);
    vec2 t = turn < 1. ? p : turn < 2. ? p.yx : turn < 3. ? -p : -p.yx; float fine = grain(${CONCRETE}, t / 2.9 + one), stain = grain(${WORN}, p / 9.) * .5 + cloud(p / 6.) * .55;
    vec3 c = vec3(.345, .335, .315) * mix(.86, 1.10, cloud(p / 38.)) * mix(1., fine, .52) * mix(1., stain, .34) * (one > .90 ? 1.16 : one < .06 ? .80 : .95 + .10 * rand(i + 5.));
    if (rand(i + 77.) < .035 && f.x > .12) c *= mix(vec3(.80), vec3(1.), .3);
    float edge = min(min(f.x, 1.52 - f.x), min(f.y, 1.52 - f.y)); c *= mix(.90, 1., smoothstep(0., .13, edge)); c *= 1. - .55 * joint;
    if (w < .05) { vec2 h = p / .42, k = floor(h); float r = rand(k + 3.); if (r < .20) { float d = length(h - k - .25 - .5 * vec2(rand(k + 1.), rand(k + 2.))) * .42; c *= 1. - .42 * (1. - smoothstep(.014 + r * .06, .018 + r * .06 + w, d)) * clamp(.03 / w, 0., 1.); } }   // chewing gum
    return c;
  }
  vec3 pavers(vec2 p, vec2 q, float w) {
    vec2 g = q / vec2(.92, .46); g.x += .5 * mod(floor(g.y), 2.); vec2 i = floor(g), f = (g - i) * vec2(.92, .46); float joint = max(span(-.006, .006, f.x, w) + span(.914, .926, f.x, w), span(-.006, .006, f.y, w) + span(.454, .466, f.y, w)), one = rand(i);
    return mix(vec3(.33, .325, .315), vec3(.40, .385, .36), cloud(p / 60.)) * mix(1., grain(${CONCRETE}, p / 2.3 + one), .45) * mix(1., cloud(p / 8.) + .5, .22) * (1. + (one - .5) * .20 * clamp(.5 / w, 0., 1.)) * (1. - .45 * joint);
  }
  void main() {
    float a = left(); if (a <= .003) discard; int kind = int(vAbout.x + .5); float turn = vAbout.y / 256. * 3.14159265 * (kind > ${PLAZA} ? 2. : 1.); vec2 d = vec2(cos(turn), sin(turn)), p = vAt, q = vec2(dot(p, d), dot(p, vec2(-d.y, d.x))); float w = max(length(fwidth(p)) * .7, .0015); vec3 c; float shine = .16;
    if (kind == ${ROAD} || kind == ${GUTTER}) {
      if (kind == ${GUTTER}) { float dirt = vAbout.z / 255.; a *= dirt * dirt * (.55 + .5 * cloud(p * 1.4)) * .62; c = vec3(.055, .052, .046); shine = 0.; } else c = asphalt(p, q, w);
    } else if (kind == ${WALK}) c = slabs(p, q, w);
    else if (kind == ${PLAZA}) c = pavers(p, q, w);
    else {   // the curb: long stones, or concrete behind a steel edge
      float s = q.x / 2.1, joint = span(-.007, .007, (s - floor(s + .5)) * 2.1, w), one = rand(vec2(floor(s), floor(q.y / 4.))); c = vec3(.37, .365, .355) * mix(1., grain(${CONCRETE}, vec2(q.x, q.y + vWorld.y) / 1.7), .5) * (.9 + .2 * one) * (1. - .5 * joint);
      if (kind == ${FACE}) { vec3 n = vec3(-d.y, 0., -d.x); float lit = max(dot(n, uSunAt), 0.), up = clamp(vWorld.y / ${SUNK} + 1., 0., 1.); c *= (.46 + .75 * lit) * mix(.55, 1., up); shine = 0.; }
    }
    gl_FragColor = vec4(finish(c, shine), a);
    #include <colorspace_fragment>
  }`;

const paintVertex = `attribute vec4 place; attribute vec3 sort; varying vec2 vAt, vOn; varying vec3 vWorld; varying vec3 vSort; varying float vLong; void main() {
  float c = cos(place.z), s = sin(place.z), kind = sort.x; bool ramp = kind > ${RAMP - 0.5}; vec2 on = ramp ? vec2(position.x + .5, position.y) * vec2(place.w, sort.y) : position.xy * vec2(place.w, sort.y), at = place.xy + vec2(on.x * c - on.y * s, on.x * s + on.y * c);
  vOn = on; vSort = sort; vLong = place.w; vAt = at; vec4 w = modelMatrix * vec4(at.x, ramp ? -${SUNK} * (.5 - position.x) : -${SUNK}, -at.y, 1.); vWorld = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`;
const paintFragment = `uniform float uDay; uniform sampler2D uSigns; ${COMMON} varying vec2 vOn; varying vec3 vSort; varying float vLong;
  void main() {
    float a = left(); if (a <= .003) discard; int kind = int(vSort.x + .5); float wide = vSort.y, x = vOn.x + vLong * .5, y = vOn.y + wide * .5; float wx = max(length(vec2(dFdx(vOn.x), dFdy(vOn.x))), .001), wy = max(length(vec2(dFdx(vOn.y), dFdy(vOn.y))), .001), w = max(wx, wy); vec3 c = vec3(.62, .62, .60); float on = 1., shine = .12;
    float worn = grain(${WORN}, vAt / 6.1) * .55 + grain(${ASPHALT}, vAt / 1.9) * .45, keep = .90;
    if (kind == ${RAMP}) {
      float g = grain(${CONCRETE}, vAt / 2.2); c = vec3(.40, .39, .37) * mix(1., g, .5); float edge = min(y, wide - y); on = clamp(edge / max(w, .02) + .5, 0., 1.); c *= 1. - .25 * (1. - smoothstep(0., .09, edge));
      float pad = span(.16, .77, vOn.x, wx) * span(.10, wide - .10, y, wy); vec3 tile = vSort.z < 4.2 ? vec3(.60, .40, .055) : vSort.z < 8.4 ? vec3(.36, .085, .06) : vec3(.30, .30, .29); vec2 k = fract(vec2(vOn.x, y) / .06) - .5; float dome = 1. - smoothstep(.16, .30, length(k)); tile *= mix(1., .82 + .5 * dome, clamp(.02 / w, 0., 1.)) * mix(1., worn, .5); c = mix(c, tile, pad); keep = 1.; worn = 1.;
    }
    else if (kind == ${DASH}) { float s = x + vSort.z, f = s - floor(s / 12.) * 12.; on = span(0., 3., f, wx) + span(12., 15., f, wx); }
    else if (kind == ${DOUBLE}) { c = vec3(.62, .38, .045); on = span(0., .12, y, wy) + span(wide - .12, wide, y, wy); }
    else if (kind == ${ZEBRA} || kind == ${LADDER}) { float n = max(1., floor(vLong / 1.22 + .5)), s = vLong / n, f = x - floor(x / s) * s; on = span(s * .25, s * .75, f, wx); if (kind == ${LADDER}) on = max(on, span(0., .3, y, wy) + span(wide - .3, wide, y, wy)); }
    else if (kind == ${LINES}) on = span(0., .3, y, wy) + span(wide - .3, wide, y, wy);
    else if (kind == ${GREEN}) { c = vec3(.075, .30, .155) * mix(1., worn, .5); keep = .86; }
    else if (kind == ${RED}) { c = vec3(.33, .075, .060) * mix(1., worn, .5); keep = .84; }
    else if (kind == ${HATCH}) { float s = (x + y) / 3.2; on = span(0., .20, (s - floor(s)) * 3.2, wx + wy); }
    else if (kind == ${BIKE} || kind == ${BUS}) { vec2 u = vec2(1. - y / wide, x / vLong); on = texture2D(uSigns, vec2((u.x + (kind == ${BUS} ? 1. : 0.)) * .5, u.y)).r; }
    // Tires take the paint off, most where the aggregate sticks out.
    float gone = smoothstep(.62, .30, worn + (cloud(vAt / 3.) - .5) * .30 + (cloud(vAt / 60.) - .5) * .25);
    a *= on * keep * (1. - .8 * gone); if (a < .004) discard; if (kind != ${RAMP}) c *= mix(1., grain(${ASPHALT}, vAt / 2.6), .28);
    gl_FragColor = vec4(finish(c, shine), a);
    #include <colorspace_fragment>
  }`;

/** What is written on lanes: a bicycle under two chevrons, and BUS ONLY, each stretched to be read from a low angle. */
function signs() {
  const c = document.createElement('canvas'); c.width = 512; c.height = 1024; const g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, 512, 1024); g.strokeStyle = g.fillStyle = '#fff'; g.lineCap = 'round'; g.lineJoin = 'round'; g.lineWidth = 20;
  g.save(); g.scale(1, 1.55); const ring = (x, y, r) => { g.beginPath(); g.arc(x, y, r, 0, 7); g.stroke(); }, line = (...p) => { g.beginPath(); p.forEach((v, i) => i % 2 || g[i ? 'lineTo' : 'moveTo'](v, p[i + 1])); g.stroke(); };
  ring(66, 560, 46); ring(190, 560, 46); line(66, 560, 104, 490, 168, 490, 128, 560, 66, 560); line(128, 560, 96, 470); line(190, 560, 160, 460, 186, 452); line(78, 468, 114, 468); g.lineWidth = 34; line(40, 190, 128, 110, 216, 190); line(40, 290, 128, 210, 216, 290); g.restore();
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = 'bold 200px Arial, Helvetica, sans-serif'; for (const [t, y] of [['ONLY', 270], ['BUS', 760]]) { g.save(); g.translate(384, y); const k = 236 / g.measureText(t).width; g.scale(k, 2.35); g.fillText(t, 0, 0); g.restore(); }
  const t = new THREE.CanvasTexture(c); t.anisotropy = 4; return t;
}

async function pictures(url) {
  const r = await fetch(url); if (!r.ok) throw new Error('HTTP ' + r.status); const image = await createImageBitmap(await r.blob()), c = document.createElement('canvas'); c.width = c.height = SIDE; const g = c.getContext('2d', { willReadFrequently: true }), out = new Uint8Array(SIDE * SIDE * LAYERS);
  for (let l = 0; l < LAYERS; l++) { g.drawImage(image, 0, -l * SIDE); const p = g.getImageData(0, 0, SIDE, SIDE).data; for (let i = 0, o = l * SIDE * SIDE; i < SIDE * SIDE; i++) out[o + i] = p[i * 4]; await new Promise(ok => setTimeout(ok)); }
  image.close(); return out;
}

export class Streets {
  /** @param ask loads and builds a square in the worker; @param real the photo's uniforms; @param sky an object whose `sun` is a direction */
  constructor(base, small, ask, real, sky) {
    this.base = base; this.small = small; this.ask = ask; this.object = new THREE.Group(); this.object.visible = false; this.cells = new Map(); this.changed = false; const up = new THREE.Vector3(0, 1, 0);
    const make = (data, side) => { const t = new THREE.DataArrayTexture(data, side, side, LAYERS); t.format = THREE.RedFormat; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = small ? 4 : 8; t.unpackAlignment = 1; t.needsUpdate = true; return t; };
    const uGround = this.ground = { value: make(new Uint8Array(16 * LAYERS).fill(128), 4) }; this.pictures = () => { this.pictures = () => {}; pictures(base + 'ground.webp').then(v => { uGround.value.dispose(); uGround.value = make(v, SIDE); this.changed = true; }).catch(() => {}); };
    const uniforms = { ...real, ...shared, uGround, uNear: this.near = { value: 900 }, uAmount: this.amount = { value: 0 }, uSunAt: { get value() { return sky.sun || up; } } };
    // Over the photo, not see-through in the sense of three.js: these must be drawn before everything that stands on them.
    const mix = { blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };
    this.material = floored(new THREE.ShaderMaterial({ vertexShader: groundVertex, fragmentShader: groundFragment, uniforms, ...mix })); this.paint = floored(new THREE.ShaderMaterial({ vertexShader: paintVertex, fragmentShader: paintFragment, uniforms: { ...uniforms, uSigns: { value: signs() } }, ...mix, side: THREE.DoubleSide }));
  }
  /** Load the squares around the camera at (x, y), h metres up, and draw them if `on`. `amount` is how far the realistic look has faded in, `pixel` how much of the view a pixel takes. */
  update(x, y, h, on, amount, pixel) {
    const reach = this.near.value = Math.min(this.small ? 800 : 1100, .62 / pixel); this.amount.value = amount; this.object.visible = on && h < reach; if (!this.object.visible || !this.have) return; this.pictures(); const now = performance.now();
    for (let i = Math.floor((x - reach) / CELL); i <= Math.floor((x + reach) / CELL); i++) for (let j = Math.floor((y - reach) / CELL); j <= Math.floor((y + reach) / CELL); j++) {
      const k = i + '_' + j, gap = Math.hypot(Math.max(i * CELL - x, 0, x - (i + 1) * CELL), Math.max(j * CELL - y, 0, y - (j + 1) * CELL)); if (!this.have.has(k) || gap > reach) continue; let c = this.cells.get(k); if (!c) this.cells.set(k, c = this.load(k, i, j)); c.used = now;
      for (const m of c.meshes) if (m.userData.ball) { const [bx, by, r] = m.userData.ball; m.visible = Math.hypot(bx + i * CELL - x, -by + j * CELL - y) - r < reach; }
    }
    for (const [k, c] of this.cells) { const old = c.used < now; for (const m of c.meshes) if (old || !m.userData.ball) m.visible = !old; if (old && this.cells.size > (this.small ? 4 : 9)) { c.dead = true; this.cells.delete(k); for (const m of c.meshes) { this.object.remove(m); m.geometry.dispose(); } } }
  }
  load(k, i, j) {
    const c = { used: 0, meshes: [] }, add = (g, mat, order, ball) => { const m = new THREE.Mesh(g, mat); m.position.set(i * CELL, 0, -j * CELL); m.renderOrder = order; if (ball) { m.userData.ball = ball; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(ball[0], 0, ball[1]), ball[2]); } else g.boundingSphere = new THREE.Sphere(new THREE.Vector3(CELL / 2, 0, -CELL / 2), CELL * .75); c.meshes.push(m); this.object.add(m); };
    this.ask('streets', `g/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`, { cell: k }).then(v => {
      if (c.dead) return; const position = new THREE.BufferAttribute(v.position, 3), about = new THREE.BufferAttribute(v.about, 4), index = new THREE.BufferAttribute(v.index, 1);
      for (const t of v.tiles) t.parts.forEach(([from, n], q) => { if (!n) return; const g = new THREE.BufferGeometry(); g.setAttribute('position', position); g.setAttribute('about', about); g.setIndex(index); g.setDrawRange(from, n); add(g, this.material, ORDER[q], t.ball); });
      const quads = (place, sort, order) => { if (!place.length) return; const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-.5, -.5, 0, .5, -.5, 0, .5, .5, 0, -.5, .5, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('place', new THREE.InstancedBufferAttribute(place, 4)); g.setAttribute('sort', new THREE.InstancedBufferAttribute(sort, 3)); g.instanceCount = place.length / 4; add(g, this.paint, order); };
      quads(v.place, v.sort, -11.5); quads(v.rampPlace, v.rampSort, -9); c.along = v.along; c.ways = v.ways; this.changed = true; this.onalong?.(k, v.along);
    }).catch(e => { console.warn('Streets did not load', e); this.cells.delete(k); }); return c;
  }
}
