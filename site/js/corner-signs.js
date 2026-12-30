// The signs on street corners and curbs: names of streets, stop signs, arrows, parking rules, bus stops. Data: site/data/c/, made by tools/corners/pack.py, which describes it. Faces: sign-faces.js.
//
// Only what is near the camera is drawn: poles in one go, signs in another, from lists written anew when the camera has moved a few metres. A sign that is close enough to be read gets its face
// drawn into one shared picture; when that is full, the face not seen for longest makes room. Signs further off show the plain face of their kind.
import * as THREE from 'three';
import { shared } from './railway.js';
import { draw, size } from './sign-faces.js';

const CELL = 2000, PATCH = 100, SIDE = CELL / PATCH, MOST = 6000, POLES = 3000, MAKES = 'goh=twuABPSXMCLTO', HALF = 12, LETTERS = Array.from({ length: 92 }, (_, i) => String.fromCharCode(35 + i)).filter(c => c !== '\\').join(''), INCH = .0254;
const NAMES = 'goh', RULES = 'PBSXMCLTAO', PLAIN = { g: 'gMain St', h: 'hMain St', o: 'oMain St', u: 'uB1,B2', w: 'wMAIN|MAIN', t: 'tMAIN|MAIN|MAIN', P: 'PAnytime', S: 'SAnytime', B: 'BMonday Friday|9am-10am', M: 'M2|9am-7pm|Except Sunday' }, plainOf = f => PLAIN[f[0]] || PLAIN[{ X: 'S', C: 'P', L: 'B', T: 'B', A: 'B', O: 'P' }[f[0]]];

/** The other half of text() in tools/corners/coder.py: 13 bits to two letters. */
export function bytes(t) {
  const at = bytes.at ||= Uint8Array.from({ length: 128 }, (_, c) => Math.max(0, LETTERS.indexOf(String.fromCharCode(c)))), out = new Uint8Array(Math.floor(t.length / 2 * 13 / 8)); let v = 0, n = 0, o = 0;
  for (let i = 0; i < t.length; i += 2) { v |= at[t.charCodeAt(i)] + at[t.charCodeAt(i + 1)] * 91 << n; n += 13; while (n > 7) { out[o++] = v & 255; v >>>= 8; n -= 8; } } return out;
}
const inflate = async b => new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer());

/** Reads what Coder in tools/corners/coder.py wrote. */
class Reader {
  constructor(b, first) { this.b = b; this.at = 4; this.range = 0xffffffff; this.code = (b[0] << 24 | b[1] << 16 | b[2] << 8 | b[3]) >>> 0; this.quick = first.slice(); this.slow = first.slice(); }
  bit(q) {
    const a = this.quick[q], b = this.slow[q], p = Math.max(64, Math.min(65472, a + b >> 1)), cut = (this.range >>> 16) * p; let r;
    if (this.code < cut) { this.range = cut; this.quick[q] = a + (65535 - a >> 4); this.slow[q] = b + (65535 - b >> 7); r = 1; } else { this.code -= cut; this.range -= cut; this.quick[q] = a - (a >> 4); this.slow[q] = b - (b >> 7); r = 0; }
    this.more(); return r;
  }
  more() { while (this.range < 0x1000000) { this.range = this.range * 256; this.code = this.code * 256 + (this.b[this.at++] || 0); } }
  even(bits) { let v = 0; while (bits--) { this.range = Math.floor(this.range / 2); if (this.code >= this.range) { this.code -= this.range; v = v * 2 + 1; } else v *= 2; this.more(); } return v; }
  tree(q, bits) { let n = 1; for (let k = 0; k < bits; k++) n = n * 2 + this.bit(q + n); return n - (1 << bits); }
}

/** What index.json holds: lists of faces by group, and what the reader expects at first. */
export async function open(index) {
  const lines = new TextDecoder().decode(await inflate(bytes(index.faces))).split('\n'), groups = { g: [], '=': [], u: [], '*': [] }, keys = Object.keys(groups); let was = '', at = 0;
  for (const l of lines) { if (!l) { at++; was = ''; continue; } was = was.slice(0, l.charCodeAt(0) - 33) + l.slice(1); groups[keys[at]]?.push(was); }
  const b = await inflate(bytes(index.first)), n = Math.floor(b.length / 3), first = new Uint16Array(32768).fill(32768); for (let i = 0, k = 0; i < n; i++) { k += b[i * 2] | b[i * 2 + 1] << 8; first[k] = b[n * 2 + i] << 8; } return { groups, first };
}

/** One square's poles, in the order of pack() in tools/corners/pack.py: [x, y, kind, [[face, way, arrow], ...]], metres from the square's corner, ways in 128ths of a turn. */
export function unpack(text, { groups, first }) {
  const c = new Reader(bytes(text), first), out = [], recent = { g: [], u: [], '*': [] }, ways = [], unit = CELL / (1 << HALF); let last = 0;
  const show = (x, y) => {
    const kind = c.tree(16 * last, 2), n = c.tree(100 + 8 * kind, 3) + 1, signs = []; last = kind; let u = .5, v = .5, was = 0, quarter = 0; if (kind === 2) { u = (c.even(4) + .5) / 16; v = (c.even(4) + .5) / 16; }
    for (let k = 0; k < n; k++) {
      const m = c.tree(200 + 32 * (k ? was + 20 + 40 * kind : kind), 5), make = MAKES[m], g = NAMES.includes(make) ? 'g' : make === '=' || make === 'u' ? make : '*'; let f, arrow = 0;
      if (g === '=') f = c.tree(6000 + 64 * (k ? was : 20), 6); else { const l = recent[g], r = c.tree(8000 + 64 * (m * 3 + Math.min(k, 2)), 6); f = r === 63 ? c.even(14) : l.splice(r, 1)[0]; l.unshift(f); if (l.length > 63) l.pop(); }
      const r = c.tree(12000 + 16 * (m * 3 + Math.min(k, 2)), 4), w = r === 15 ? c.even(5) : ways.splice(r, 1)[0]; ways.unshift(w); if (ways.length > 15) ways.pop(); quarter = c.tree(13000 + 4 * (m * 5 + (k ? quarter + 1 : 0)), 2);
      if (m > 2 && m !== 6) arrow = c.tree(14000 + 4 * (m === 3 ? 32 + f : m), 2); was = m + 1; signs.push([g === 'g' ? make + groups.g[f] : groups[g][f], w + 32 * quarter, arrow]);
    } out.push([(x + u) * unit, (y + v) * unit, kind, signs]);
  };
  const split = (n, level, x, y) => {
    if (level === 2 * HALF) { while (n--) show(x, y); return; } const k = n === 1 ? c.bit(20000 + level) : n < 16 ? c.tree(21000 + 16 * (n + 16 * level), 32 - Math.clz32(n)) : c.even(32 - Math.clz32(n)), bit = 1 << HALF - 1 - (level >> 1);
    if (k) split(k, level + 1, x, y); if (n - k) level % 2 ? split(n - k, level + 1, x, y + bit) : split(n - k, level + 1, x + bit, y);
  };
  const n = c.even(16); if (n) split(n, 0, 0, 0); for (const v of [c.b, c.quick, c.slow]) v.buffer.transfer?.(0); return out;
}

/** Where the signs of a pole hang: the height of the pole, and for each sign [face, arrow, angle its front faces, height of its middle, metres along it from the pole, metres in front of the pole]. */
export function hang([, , kind, signs]) {
  const turn = w => w / 64 * Math.PI, out = [], names = signs.filter(s => NAMES.includes(s[0][0])), rules = signs.filter(s => RULES.includes(s[0][0])), other = signs.filter(s => !names.includes(s) && !rules.includes(s)), high = f => size(f)[1] * INCH; let top = 2.12;
  const blade = (s, y, from) => out.push([s[0], 0, turn(s[1]) - Math.PI / 2, y, from + size(s[0])[0] * INCH / 2, 0]);   // read along its street
  if (kind === 3) { const f = signs[0], h = high(f[0]); out.push([f[0], 0, turn(f[1]), 1.95 + h / 2, 0, .045]); return [1.95 + h - .12, out]; }
  if (kind === 2) {
    let y = 5.24; for (const s of names) if (s[0][0] === 'o') blade(s, 5.38, 1.2); else { blade(s, y, .06); y -= .245; } y = Math.min(y, 4.995) - .14; const at = new Map();
    for (const s of other) { const h = high(s[0]), way = s[1] % 64, low = at.get(s[1]) ?? (at.size && !at.has((s[1] + 64) % 128) ? y - .32 : y); out.push([s[0], s[2], turn(s[1]), low - h / 2, 0, .09]); at.set(s[1], low - h - .02); } return [5.4, out];   // above the lamps: the signal's post goes on as a thin pole
  }
  // From the bottom up: parking rules, then the rest. Signs that face opposite ways hang back to back, others one above the other.
  const stack = list => { const done = []; for (const s of list) { if (done.includes(s)) continue; const back = list.find(q => q !== s && !done.includes(q) && (q[1] - s[1] + 128) % 128 === 64); let most = 0; for (const q of back ? [s, back] : [s]) { const h = high(q[0]); out.push([q[0], q[2], turn(q[1]), top + h / 2, 0, .042]); most = Math.max(most, h); done.push(q); } top += most + .025; } };
  stack(rules); stack([...other].reverse()); if (names.length) { top = Math.max(top, 2.75); for (const s of names.reverse()) { blade(s, top + .115, .04); top += .245; } } return [top + .03, out];
}

const VERTEX = `attribute vec4 spot, spread, slot; varying vec2 vPicture; varying float vBoth, vFade; varying vec3 vFlat;`, WIDE = 32;
export class CornerSigns {
  constructor(base, small, renderer) {
    this.base = base; this.small = small; this.renderer = renderer; this.object = new THREE.Group(); this.object.visible = false; this.cells = new Map(); this.packs = new Map(); this.outs = new Map(); this.was = { x: 1e9, y: 0, z: 0, way: new THREE.Vector3() }; this.seen = new THREE.Frustum(); this.mix = new THREE.Matrix4(); this.way = new THREE.Vector3(); this.waiting = [];
    this.pixel = small ? 64 : 96; this.rows = 16; this.taken = new Array(WIDE * this.rows).fill(null); this.faces = new Map(); this.clock = 0; this.sheet = { value: null };
    const buffer = (g, name, most) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(most * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); return a.array; }, uniforms = { uDay: shared.uDay, uSheet: this.sheet }, solid = { alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };
    const night = 'diffuseColor.rgb = base * mix(vec3(.17, .20, .28), vec3(1.), uDay);', glow = k => `outgoingLight += base * vec3(1., .80, .58) * (1. - uDay) * ${k};\n#include <opaque_fragment>`;   // what lamps and headlights give at night
    const make = (vertex, fragment, start, more, shine) => { const m = new THREE.MeshLambertMaterial({ ...solid, ...more }); m.onBeforeCompile = s => { Object.assign(s.uniforms, uniforms); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + start).replace('#include <beginnormal_vertex>', 'vec3 objectNormal = NORMAL;'.replace('NORMAL', vertex[0])).replace('#include <begin_vertex>', vertex[1]); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uDay; uniform sampler2D uSheet; varying vec2 vPicture; varying float vBoth, vFade; varying vec3 vFlat;').replace('#include <color_fragment>', fragment + night).replace('#include <opaque_fragment>', glow(shine)); }; return m; };
    // Signs: `spot` is the place, height and angle, `spread` half its width and height and how far along and out from the pole, `slot` its part of the picture (a negative width: read from both sides).
    const front = 'vec3(cos(spot.w), 0., -sin(spot.w))', g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); this.spot = buffer(g, 'spot', MOST); this.spread = buffer(g, 'spread', MOST); this.slot = buffer(g, 'slot', MOST);
    this.signs = new THREE.Mesh(g, make([front, `vec3 side = vec3(-sin(spot.w), 0., -cos(spot.w)); vec3 transformed = spot.xyz + side * (position.x * spread.x + spread.z) + vec3(0., position.y * spread.y, 0.) + ${front} * floor(spread.w) * .001; vFade = fract(spread.w) * 1.02;
      vBoth = step(slot.z, 0.); vPicture = vec2(slot.x + (position.x * .5 + .5) * abs(slot.z), slot.y + (.5 - position.y * .5) * slot.w); vFlat = vec3(slot.x, abs(slot.z), 0.);`], `
      vec2 at = vPicture; if (!gl_FrontFacing) at.x = vFlat.x * 2. + vFlat.y - at.x; vec4 face = texture2D(uSheet, at); float edge = clamp((face.a - .5) / max(fwidth(face.a), .02) + .5, 0., 1.); if (face.a < .02) discard;
      vec3 base = pow(min(face.rgb / max(face.a, .3), 1.), vec3(2.2)); bool behind = !gl_FrontFacing && vBoth < .5; if (behind) base = vec3(.30, .31, .32); diffuseColor.a = edge * vFade;`, VERTEX, { side: THREE.DoubleSide }, '(gl_FrontFacing || vBoth > .5 ? .30 : .08)'));
    // Poles: six sides, `spot` is the place, height and thickness.
    const p = new THREE.InstancedBufferGeometry(), ring = Array.from({ length: 6 }, (_, i) => [Math.cos(i * Math.PI / 3), Math.sin(i * Math.PI / 3)]); p.setAttribute('position', new THREE.Float32BufferAttribute([...ring.flatMap(([x, z]) => [x, 0, z]), ...ring.flatMap(([x, z]) => [x, 1, z])], 3)); p.setIndex([...ring.flatMap((_, i) => { const j = (i + 1) % 6; return [i, i + 6, j, j, i + 6, j + 6]; }), 6, 8, 7, 6, 9, 8, 6, 10, 9, 6, 11, 10]); this.post = buffer(p, 'spot', POLES); this.fade = buffer(p, 'spread', POLES);
    this.poles = new THREE.Mesh(p, make(['vec3(position.x, 0., position.z)', 'vec3 transformed = vec3(spot.x + position.x * spot.w, position.y * spot.y, spot.z + position.z * spot.w); vFade = spread.x; vBoth = spread.y; vPicture = vec2(position.y * spot.y, 0.); vFlat = vec3(0.);'], 'vec3 base = mix(vec3(.24, .25, .255), vec3(.155, .165, .16), vBoth); base *= .8 + .2 * smoothstep(0., .35, vPicture.x); diffuseColor.a = vFade;', VERTEX.replace(', slot', ''), {}, '.07'));
    for (const m of [this.signs, this.poles]) { m.frustumCulled = false; m.receiveShadow = !small; m.geometry.instanceCount = 0; m.visible = false; this.object.add(m); }
  }

  /** Load what is around the camera and draw it, if `on`. `amount`: how much of the usual distance to use, 1 to 0. */
  update(camera, on, amount = 1) {
    const p = camera.position; this.object.visible = on && p.y < 330; if (!this.object.visible) return; if (!this.book) { this.start(); return; }
    const x = p.x, y = -p.z, reach = 430, now = performance.now(); let loading = false;
    for (let i = Math.floor((x - reach) / CELL); i <= Math.floor((x + reach) / CELL); i++) for (let j = Math.floor((y - reach) / CELL); j <= Math.floor((y + reach) / CELL); j++) { const k = i + '_' + j; let c = this.cells.get(k); if (!c) { if (loading) continue; loading = true; this.cells.set(k, c = this.load(k, i, j)); } c.used = now; }
    if (this.cells.size > (this.small ? 2 : 10)) for (const [k, c] of this.cells) if (c.used < now) { this.cells.delete(k); break; }
    this.place(camera, amount); this.paint();
  }
  start() { if (this.asked) return; this.asked = true; fetch(this.base + 'c/index.json').then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).then(async v => { const book = await open(v); this.files = new Set(v.files); this.picture(); this.book = book; this.changed = true; }).catch(e => { console.warn('Street signs did not load', e); setTimeout(() => this.asked = false, 20000); }); }
  load(k, i, j) {
    const c = { used: 0, i, j }, file = `${Math.floor(i / 6)}_${Math.floor(j / 6)}`; if (!this.files.has(file)) return this.hung(c, k, []); let p = this.packs.get(file); if (!p) { p = fetch(`${this.base}c/${file}.json`).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }); p.catch(() => this.packs.delete(file)); this.packs.set(file, p); if (this.packs.size > 3) this.packs.delete(this.packs.keys().next().value); }
    return this.hung(c, k, p.then(all => all[k] ? unpack(all[k], this.book) : []));
  }
  /** Puts up what the city's list has in a square, what New Jersey's (one file, made by tools/jersey/signs.py) has, and on computers what the suburbs' has. */
  hung(c, k, city) {
    const west = c.i < 1 && this.west !== null && (this.west ||= fetch(this.base + 'nj-signs.json').then(r => r.ok ? r.json() : null).then(async v => v && { book: await open(v), cells: v.cells })); if (west) west.catch(() => this.west = undefined);
    const file = `${Math.floor(c.i / 6)}_${Math.floor(c.j / 6)}`, out = !this.small && this.out !== null && (this.out ||= fetch(this.base + 'w/index.json').then(r => r.ok ? r.json() : null).then(v => new Set(v?.signs || []))).then(have => { if (!have.has(file)) return null; let p = this.outs.get(file); if (!p) { p = fetch(`${this.base}w/s_${file}.json`).then(r => r.json()).then(async v => ({ book: await open(v), cells: v.cells })); p.catch(() => this.outs.delete(file)); this.outs.set(file, p); if (this.outs.size > 4) this.outs.delete(this.outs.keys().next().value); } return p; }); if (out) out.catch(() => { if (!this.outs.size) this.out = undefined; });   // the suburbs: tools/suburbs/signs.py, a file for 6 x 6 squares
    Promise.all([city, west, out]).then(([a, w, o]) => { const b = [w, o].flatMap(w => w && w.cells[k] ? unpack(w.cells[k], w.book) : []); if (a.length + b.length) this.fill(c, [...a, ...b]); }).catch(() => setTimeout(() => this.cells.delete(k), 5000)); return c;
  }
  /** Sort a square's poles by patch, so that those near the camera are found at once. What hangs on them is worked out by near(), when somebody comes: a square has up to 8,000 signs. */
  fill(c, list) {
    const patch = v => Math.min(SIDE - 1, Math.floor(v / PATCH)); c.patches = Array.from({ length: SIDE * SIDE }, () => []);
    for (const pole of list) c.patches[patch(pole[0]) * SIDE + patch(pole[1])].push(pole); c.hung = new Map();
    this.was.x = 1e9; this.changed = true;
  }
  /** The poles of a patch with everything that hangs on them. */
  near(c, k) {
    let v = c.hung.get(k); if (!v) c.hung.set(k, v = { used: 0, poles: c.patches[k].map(pole => { const [high, signs] = hang(pole); return { x: pole[0] + c.i * CELL, z: -pole[1] - c.j * CELL, kind: pole[2], high, signs: signs.map(([face, arrow, turn, y, along, out]) => { const [w, h] = size(face); return { face, key: face + '\n' + arrow, arrow, turn, y, along, out, w: w * INCH / 2, h: h * INCH / 2, both: NAMES.includes(face[0]) || face[0] === 'u', rule: RULES.includes(face[0]) }; }) }; }) }); v.used = this.clock; return v.poles;
  }

  /** Write the lists of what the camera sees, if it has moved or turned enough to matter. */
  place(e, amount) {
    const p = e.position, w = this.was; e.updateMatrixWorld(); e.getWorldDirection(this.way); if (Math.abs(p.x - w.x) + Math.abs(p.y - w.y) + Math.abs(p.z - w.z) < 2 && this.way.dot(w.way) > .9997 && w.zoom === e.projectionMatrix.elements[5] && w.amount === amount) return;
    Object.assign(w, { x: p.x, y: p.y, z: p.z, zoom: e.projectionMatrix.elements[5], amount }); w.way.copy(this.way); this.seen.setFromProjectionMatrix(this.mix.multiplyMatrices(e.projectionMatrix, e.matrixWorldInverse)); this.clock++;
    const scale = amount * (this.small ? .7 : 1), far = 400 * scale, near = 170 * scale, ox = Math.round(p.x / 50) * 50, oz = Math.round(p.z / 50) * 50, planes = this.seen.planes, sees = (x, z, r) => { for (let i = 0; i < 4; i++) { const { normal: n, constant } = planes[i]; if (n.x * x + n.y * 3 + n.z * z + constant < -r) return false; } return true; }, read = []; let n = 0, m = 0;
    for (const c of this.cells.values()) {
      if (!c.patches) continue; const x = p.x - c.i * CELL, y = -p.z - c.j * CELL, lo = v => Math.max(0, Math.floor((v - far) / PATCH)), hi = v => Math.min(SIDE - 1, Math.floor((v + far) / PATCH));
      for (let a = lo(x); a <= hi(x); a++) for (let b = lo(y); b <= hi(y); b++) {
        const k = a * SIDE + b; if (!c.patches[k].length || !sees((c.i + (a + .5) / SIDE) * CELL, -(c.j + (b + .5) / SIDE) * CELL, 78)) continue;
        for (const q of this.near(c, k)) {
          const d = Math.hypot(q.x - p.x, p.y, q.z - p.z); if (d > far || !sees(q.x, q.z, 5)) continue; const fade = Math.min(1, (far - d) / (far * .15)), x = q.x - ox, z = q.z - oz, rules = Math.min(1, (near - d) / (near * .15)); let any = false;
          for (const s of q.signs) {
            const seen = s.rule ? rules : fade; if (seen <= 0 || n >= MOST) continue; any = true; const o = n++ * 4; this.spot[o] = x; this.spot[o + 1] = s.y; this.spot[o + 2] = z; this.spot[o + 3] = s.turn; this.spread[o] = s.w; this.spread[o + 1] = s.h; this.spread[o + 2] = s.along; this.spread[o + 3] = Math.round(s.out * 1000) + .98 * Math.max(.02, seen);
            const dull = plainOf(s.face), close = !dull || d < (s.rule ? 45 : s.face[0] === 'o' ? 170 : 105) * (this.small ? .8 : 1); read.push([d + (dull ? 0 : 20), o, close ? s.key : dull + '\n3', dull ? dull + '\n3' : null, s.both]);
          }
          if (q.high && any && m < POLES) { const o = m++ * 4; this.post[o] = x; this.post[o + 1] = q.high; this.post[o + 2] = z; this.post[o + 3] = q.kind === 0 ? .026 : .036; this.fade[o] = fade; this.fade[o + 1] = q.kind === 0 ? 0 : 1; }
        }
      }
    }
    for (const c of this.cells.values()) if (c.hung) for (const [k, v] of c.hung) if (v.used < this.clock - 40) c.hung.delete(k);
    read.sort((a, b) => a[0] - b[0]); this.waiting = []; this.shown = [];
    for (const [, o, key, dull, both] of read) { const f = this.face(key) || dull && this.face(dull); this.slot.fill(0, o, o + 4); if (f) this.point(o, f, both); }
    const send = (g, name, n) => { const a = g.attributes[name]; a.clearUpdateRanges(); a.addUpdateRange(0, n * 4); a.needsUpdate = true; };
    for (const [mesh, count, names] of [[this.signs, n, ['spot', 'spread', 'slot']], [this.poles, m, ['spot', 'spread']]]) { mesh.visible = count > 0; mesh.geometry.instanceCount = count; mesh.position.set(ox, 0, oz); if (count) for (const v of names) send(mesh.geometry, v, count); }
  }
  point(o, f, both) { this.slot[o] = f.u; this.slot[o + 1] = f.v; this.slot[o + 2] = both ? -f.w : f.w; this.slot[o + 3] = f.h; }

  // --- the shared picture
  picture() {
    const gl = this.renderer.getContext(), T = gl.TEXTURE_2D, w = this.pixel * WIDE, h = this.pixel * this.rows, t = gl.createTexture(), state = this.renderer.state; state.bindTexture(T, t); gl.texStorage2D(T, 5, gl.RGBA8, w, h);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(T, k, v); const more = gl.getExtension('EXT_texture_filter_anisotropic'); if (more) gl.texParameterf(T, more.TEXTURE_MAX_ANISOTROPY_EXT, this.small ? 4 : 8);
    state.unbindTexture(); this.sheet.value = new THREE.ExternalTexture(t); this.canvas = document.createElement('canvas'); this.pen = this.canvas.getContext('2d', { willReadFrequently: true });
  }
  /** A face's part of the picture. If it has none yet, one is found and the face waits to be drawn. */
  face(key) {
    let f = this.faces.get(key); if (f) { f.used = this.clock; return f; } const name = key.slice(0, key.indexOf('\n')), [w, h] = size(name), tall = h <= 9 ? 1 : h <= 12 && w > 30 ? 1 : name === '=stop' || h > 40 ? 3 : 2, k = tall / h, cols = Math.min(6, Math.max(1, Math.ceil(w * k - .02))), scale = Math.min(cols / w, tall / h);
    for (let go = 0; go < 40; go++) {
      const at = this.room(cols, tall); if (at >= 0) {
        const x = at % WIDE, y = Math.floor(at / WIDE), px = this.pixel, pad = 1.5, s = scale * px - 2 * pad / Math.max(w, h), W = px * WIDE, H = px * this.rows; f = { key, name, arrow: +key.slice(-1), at, cols, tall, x: x * px, y: y * px, s, pad, used: this.clock, u: (x * px + pad) / W, v: (y * px + pad) / H, w: w * s / W, h: h * s / H };
        for (let a = 0; a < cols; a++) for (let b = 0; b < tall; b++) this.taken[at + a + b * WIDE] = f; this.faces.set(key, f); this.waiting.push(f); return f;
      }
      let old = null; for (const q of this.faces.values()) if (q.used < this.clock && (!old || q.used < old.used)) old = q; if (!old) return null; this.faces.delete(old.key); for (let q = 0; q < this.taken.length; q++) if (this.taken[q] === old) this.taken[q] = null;
    } return null;
  }
  room(cols, tall) { const t = this.taken; for (let y = 0; y + tall <= this.rows; y++) next: for (let x = 0; x + cols <= WIDE; x++) { for (let a = 0; a < cols; a++) for (let b = 0; b < tall; b++) { const q = t[x + a + (y + b) * WIDE]; if (q) { x += a; continue next; } } return x + y * WIDE; } return -1; }
  paint() {
    if (!this.waiting.length) return; const gl = this.renderer.getContext(), T = gl.TEXTURE_2D, state = this.renderer.state, c = this.canvas, g = this.pen; state.bindTexture(T, this.sheet.value.sourceTexture);
    for (const [k, v] of [[gl.UNPACK_FLIP_Y_WEBGL, false], [gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false], [gl.UNPACK_ALIGNMENT, 4], [gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE]]) gl.pixelStorei(k, v);
    for (const f of this.waiting) { c.width = f.cols * this.pixel; c.height = f.tall * this.pixel; g.save(); g.translate(f.pad, f.pad); g.scale(f.s, f.s); draw(g, f.name, f.arrow); g.restore(); gl.texSubImage2D(T, 0, f.x, f.y, gl.RGBA, gl.UNSIGNED_BYTE, c); }
    gl.generateMipmap(T); state.unbindTexture(); this.waiting = []; this.changed = true;
  }
}
