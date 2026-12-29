// Names on shops and towers, written on the walls themselves. Data: site/data/s/, made by tools/signs/pack.py, which describes it.
//
// The names are real, from public licence lists. How a sign looks is not: colours are made up, except those of some well-known chains, and so are lettering and kind of sign.
// Near the camera shops.js puts the same names on the fronts it builds; the ones here fold up there (uNear).
import * as THREE from 'three';
import { hushed } from './famous-list.js';
import { shared } from './railway.js';
import { readSigns, unzip } from './shapes.js';
import { lean } from './bytes.js';
const CELL = 2000, PART = 500, PAD = 6;
// Lettering: what every device has something like. [font, how wide to draw it, room between letters, all capitals, how tall]
const [BOLD, NARROW, SERIF, SCRIPT, FINE, SLAB, NEON] = [0, 1, 2, 3, 4, 5, 6], FACES = [
  ['700 # "Helvetica Neue", Helvetica, Arial, sans-serif', 1, .0, 0, 1], ['700 # "Avenir Next Condensed", "Arial Narrow", "Roboto Condensed", "Helvetica Neue", Arial, sans-serif', .80, .03, 1, 1], ['700 # Georgia, "Times New Roman", "Liberation Serif", serif', 1, .01, 0, 1.04],
  ['italic 700 # "Snell Roundhand", "Segoe Script", "Brush Script MT", Georgia, "Liberation Serif", serif', 1, 0, 0, 1.12], ['500 # Futura, "Avenir Next", "Century Gothic", "Gill Sans", "Helvetica Neue", Arial, sans-serif', 1, .16, 1, .74], ['700 # Rockwell, "American Typewriter", "Roboto Slab", Georgia, serif', 1, .02, 0, .96], ['400 # "Avenir Next", Futura, "Helvetica Neue", Arial, sans-serif', 1, .05, 0, 1],
];
const chance = (t, k) => { let h = k * 7919 + 17; for (let i = 0; i < t.length; i++) h = Math.imul(h ^ t.charCodeAt(i), 16777619); return ((h ^ h >>> 13) >>> 0) / 4294967296; };
/** Which trade the colours of a sign were chosen for (looks.json in tools/signs), by the board's colour and that of its letters. */
const TRADES = { eat: '8c1c13fff3df 1c1c1cf4e3b5 12372af3ead2 f3ead25b1a12 27323fffffff b5541cfff6e8 4a1a2cf6e6d8 1f3b57fff6df f6f2ea1c1c1c 5a3b22f8ecd6', food: 'c4201afff34d f0c4199b1410 0f6b36ffffff 16437effffff ffffffb3150f 0f6b36fff34d', hair: 'f4dfe67a1f4b 5c2a5effffff ffffff222222 9b2f56ffffff', shop: '111111ffffff f5f3ee1c1c1c 1f2f4dffffff 7c1f1fffffff e9e2d23a2c1c 274a3cffffff 3b3b3bffffff', care: 'ffffff0f6b4a 0f6b4affffff ffffff16437e' };
export const trade = pair => { const k = pair.join(''); for (const t in TRADES) if (TRADES[t].includes(k)) return t; return 'chain'; };

/** Every letter in use, drawn once into one picture; `em` is how many pixels a letter's full height gets, fewer on phones so that all fit. */
class Letters {
  constructor(side) {
    this.canvas = document.createElement('canvas'); this.canvas.width = this.canvas.height = this.side = side; this.g = this.canvas.getContext('2d', { willReadFrequently: false }); this.g.textBaseline = 'alphabetic'; this.g.fillStyle = '#fff';
    this.at = new Map(); this.em = side > 1024 ? 48 : 34; this.x = PAD; this.y = 0; this.row = Math.ceil(this.em * 1.34) + PAD; this.g.fillRect(0, 0, 4, 4); this.x = 12;   // a white corner, for the boards
    this.texture = new THREE.CanvasTexture(this.canvas); this.texture.generateMipmaps = true; this.texture.minFilter = THREE.LinearMipmapLinearFilter; this.texture.anisotropy = 8; this.texture.flipY = false; this.source = new THREE.CanvasTexture(this.canvas); this.low = Infinity; this.high = 0;
  }
  /** Before a picture: new letters go to the graphics card, and only their rows. The whole picture of 2,048 points a side, sent for every new letter, held the map for a moment each time while flying over streets with shops. */
  send(renderer) {
    if (!this.begun && this.side > 1024) { this.begun = true; renderer.initTexture(this.texture); }   // on a computer the empty sheet goes at once, behind the loading screen
    if (this.high <= this.low) return; const { low, high } = this; this.low = Infinity; this.high = 0;
    if (!renderer.properties.get(this.texture).__webglTexture) { this.texture.needsUpdate = true; return; }   // not there yet: it goes whole with its first use
    try { renderer.copyTextureToTexture(this.source, this.texture, new THREE.Box2(new THREE.Vector2(0, low), new THREE.Vector2(this.side, high)), new THREE.Vector2(0, low)); } catch { this.texture.needsUpdate = true; }
  }
  /** Where a letter is in the picture, and how wide it is, 1 being its full height. */
  get(c, face = 0) {
    const key = c + face; let l = this.at.get(key); if (l) return l; this.g.font = FACES[face][0].replace('#', this.em + 'px'); const wide = this.g.measureText(c).width, w = Math.ceil(wide) + PAD * 2; if (this.x + w > this.side) { this.x = 0; this.y += this.row; }
    if (this.y + this.row > this.side) return this.at.get('?0') || { u: 0, v: 0, w: 0, h: 0, wide: .5, pad: 0 };
    if (c.trim()) this.g.fillText(c, this.x + PAD, this.y + this.em + PAD / 2); l = { u: this.x / this.side, v: this.y / this.side, w: w / this.side, h: this.row / this.side, wide: wide / this.em, pad: PAD / this.em, blank: !c.trim() };
    this.at.set(key, l); this.x += w; this.low = Math.min(this.low, this.y); this.high = Math.max(this.high, Math.min(this.side, this.y + this.row + PAD)); return l;
  }
}

export { Flat } from './flat.js';   // corners of flat pieces, in lists that grow without waste
import { Flat } from './flat.js';

/** For fragment shaders of Lambert materials: when a wall stands in the way of the view, what is on it opens the same round window (see city.see). */
export const HOLE = 'uniform float uSolid, uGlassTo, uHole; void window_() { if (uHole > 0. && uSolid < .6 && length(vViewPosition) < uGlassTo && length(vViewPosition.xy) < uHole * 1.25 * max(vViewPosition.z, .1)) discard; }';

export class Signs {
  constructor(base, small) {
    this.base = base; this.small = small; this.object = new THREE.Group(); this.cells = new Map(); this.packs = new Map(); this.letters = new Letters(small ? 1024 : 2048); this.near = { value: 0 }; this.glass = { uSolid: { value: 1 }, uGlassTo: { value: 0 }, uHole: { value: 0 } };
    this.board = this.material({ side: THREE.DoubleSide }); this.ink = this.material({ transparent: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 });   // in two passes three.js would prepare it anew for each picture
  }
  /** Boards and letters take the light of the street; at night some shine. */
  material(more) {
    const m = new THREE.MeshLambertMaterial({ map: this.letters.texture, vertexColors: true, ...more });
    m.onBeforeCompile = s => {
      s.uniforms.uDay = shared.uDay; s.uniforms.uNear = this.near; Object.assign(s.uniforms, this.glass); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float glow; attribute vec3 spot; varying float vGlow, vShown; uniform float uNear;').replace('#include <project_vertex>', `#include <project_vertex>
        vGlow = glow; float gap = distance(cameraPosition.xz, (modelMatrix * vec4(spot.x, 0., spot.y, 1.)).xz); vShown = spot.z < -.5 ? 1. - smoothstep(uNear * .87, uNear, gap) : 1.; if (spot.z > .5 && gap < uNear * .87 || spot.z < -.5 && gap > uNear) gl_Position = vec4(2., 2., 2., 1.);`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uDay; varying float vGlow, vShown;').replace('void main() {', HOLE + '\nvoid main() {').replace('#include <color_fragment>', '#include <color_fragment>\nwindow_(); vec3 lit = diffuseColor.rgb; diffuseColor.rgb *= mix(vec3(.17, .20, .28), vec3(1.), uDay); diffuseColor.a *= vShown;').replace('#include <opaque_fragment>', 'outgoingLight += lit * (mix(.10, 0., uDay) + vGlow * mix(1.05, .12, uDay));\n#include <opaque_fragment>');
    }; return m;
  }
  async start() { const v = await fetch(this.base + 's/index.json').then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }); this.colours = v.colours.map(p => p.map(c => new THREE.Color('#' + c))); this.trades = v.colours.map(trade); this.files = new Set(v.files); }

  /** Show the signs around (x, y): boards from further off, words from nearby. */
  update(x, y, D, on, all) {
    this.object.visible = on && D < 1900; if (!this.object.visible || !this.files) return; const reach = Math.min(D * 1.1 + 350, this.small ? 1000 : 1700), words = Math.min(D + 300, this.small ? 500 : 850), now = performance.now(), n = Math.ceil(reach / CELL), cx = Math.floor(x / CELL), cy = Math.floor(y / CELL); let later = null, next = 1e9;
    for (let i = cx - n; i <= cx + n; i++) for (let j = cy - n; j <= cy + n; j++) {
      const d = Math.hypot(Math.max(i * CELL - x, 0, x - (i + 1) * CELL), Math.max(j * CELL - y, 0, y - (j + 1) * CELL)), k = i + '_' + j, file = `${Math.floor(i / 6)}_${Math.floor(j / 6)}`; if (d > reach || !this.files.has(file)) continue;
      let c = this.cells.get(k); if (!c) this.cells.set(k, c = this.load(k, file)); c.used = now;
      for (const p of c.parts) { const gap = Math.hypot(Math.max(p.x - x, 0, x - p.x - PART), Math.max(p.y - y, 0, y - p.y - PART)); if (gap < reach && !p.board) { if (gap > 60 && !all) { if (gap < next) { next = gap; later = p; } continue; } this.build(p); } if (p.board) { p.board.visible = gap < reach; p.ink.visible = gap < words && D < 1100; } }
    }
    if (later) { if (now - this.built > (this.small ? 30 : 10)) { this.build(later); this.built = performance.now(); later.ink.visible = next < words && D < 1100; } this.changed = true; }
    for (const [k, c] of this.cells) if (c.used < now) { for (const p of c.parts) if (p.board) p.board.visible = p.ink.visible = false; if (this.cells.size > (this.small ? 3 : 14)) { this.cells.delete(k); c.dead = true; for (const p of c.parts) if (p.board) for (const m of [p.board, p.ink]) { this.object.remove(m); m.geometry.dispose(); } } }
  }
  built = 0;   // signs further than 60 m are written one part at a time, the nearest first, with a pause between them: all at once held a phone up for a second after a jump
  /** All names in a square, for shops.js: an empty list where there are none, nothing while they load. */
  names(k) { const [i, j] = k.split('_').map(Number); if (!this.files) return null; if (!this.files.has(`${Math.floor(i / 6)}_${Math.floor(j / 6)}`)) return []; return this.cells.get(k)?.all; }
  load(k, file) {
    const c = { used: 0, parts: [], all: null }; let p = this.packs.get(file); if (!p) { p = fetch(`${this.base}s/${file}.json`).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }); p.catch(() => this.packs.delete(file)); this.packs.set(file, p); if (this.packs.size > 4) this.packs.delete(this.packs.keys().next().value); }
    p.then(async all => {
      if (!all[k]) { c.all = []; return; } const [i, j] = k.split('_').map(Number), parts = new Map(), list = readSigns(await unzip(all[k])).filter(s => !hushed(s.x + i * CELL, s.y + j * CELL)); c.all = list.map(s => ({ ...s, x: s.x + i * CELL, y: s.y + j * CELL }));
      for (const s of list) { const a = Math.floor(s.x / PART), b = Math.floor(s.y / PART), key = a * 9 + b; let q = parts.get(key); if (!q) parts.set(key, q = { x: i * CELL + a * PART, y: j * CELL + b * PART, list: [] }); s.x -= a * PART; s.y -= b * PART; q.list.push(s); }
      if (!c.dead) { c.parts = [...parts.values()]; this.changed = true; }
    }).catch(() => this.cells.delete(k));
    return c;
  }
  /** How a sign is made: lettering, kind (0 a painted board, 1 a box with light in it, 2 letters without a board) and trade. The same name always gets the same. */
  look(s) {
    const t = this.trades[s.colour], a = chance(s.text, 1 + (s.salt || 0)), b = chance(s.text, 2 + (s.salt || 0)), pick = (...l) => { let v = a; for (const [p, f] of l) { if (v < p) return f; v -= p; } return BOLD; };
    const face = t === 'eat' ? pick([.26, SERIF], [.17, SCRIPT], [.20, FINE], [.17, NARROW], [.08, SLAB]) : t === 'food' ? pick([.45, NARROW], [.08, SLAB]) : t === 'hair' ? pick([.34, SCRIPT], [.34, FINE], [.12, SERIF]) : t === 'shop' ? pick([.32, FINE], [.24, SERIF], [.16, NARROW], [.08, SCRIPT]) : t === 'care' ? pick([.4, NARROW]) : BOLD;
    const made = t === 'eat' ? b < .52 ? 0 : b < .86 ? 2 : 1 : t === 'food' ? b < .7 ? 1 : 0 : t === 'hair' ? b < .5 ? 1 : b < .75 ? 2 : 0 : t === 'shop' ? b < .42 ? 0 : b < .8 ? 2 : 1 : b < .6 ? 1 : 2; return { face, made, trade: t };
  }
  /** Write `text`, its middle at (0, 0) of `at(u, y, out)`, no wider than `wide` and no taller than `tall` metres. `thick`: metres that solid letters stand out. Returns how wide it is. */
  write(out, text, face, at, n, { wide, tall, colour, glow = 0, spot, thick = 0, off = 0, side = .45 }) {
    const [, squeeze, gap, capitals, high] = FACES[face], letters = ((capitals ? text.toUpperCase() : text).match(/[\u0900-\u09ff]+|[\s\S]/gu) || []).map(c => this.letters.get(c, c > '\u2e80' || c > '\u0900' && c < '\u0a00' ? BOLD : face))   // Hindi and Bengali letters join, so a whole word is one piece
     , long = letters.reduce((a, l) => a + l.wide * squeeze + gap, -gap), k = Math.min(tall * 1.36 * high, wide / long), low = -k * .355, S = this.letters.side, EM = this.letters.em;   // k: metres to a letter's full height
    const layers = thick ? k > .2 ? 4 : 2 : 0;
    for (let q = 0; q <= layers; q++) { let x = -long * k / 2; const o = off + (layers ? thick * q / layers : 0), shade = layers && q < layers ? side : 1;
      for (const l of letters) { if (!l.blank && l.w) { const a = x - l.pad * k * squeeze, b = a + l.w * S / EM * k * squeeze, top = low + (EM + PAD / 2) / EM * k, foot = top - l.h * S / EM * k; out.quad([at(a, foot, o), at(b, foot, o), at(b, top, o), at(a, top, o)], [l.u, l.v, l.w, l.h], n, colour, shade, glow * shade, spot); } x += (l.wide * squeeze + gap) * k; } }
    return long * k;
  }
  build(p) {
    const board = new Flat(), ink = new Flat(), dot = 1 / this.letters.side, white = [dot, dot, dot, dot];
    for (const s of p.list) {
      const nx = Math.cos(s.turn), ny = Math.sin(s.turn), [back, front] = this.colours[s.colour] || this.colours[0], tall = s.size > 2, bare = back.equals(front), n = [nx, 0, -ny], spot = [s.x, -s.y, tall || bare || s.z > 5.5 ? 0 : 1], at = (along, up, off) => [s.x - ny * along + nx * off, s.z + up, -(s.y + nx * along + ny * off)];
      if (tall || bare) { this.write(ink, s.text, BOLD, at, n, { wide: s.w, tall: s.size * .956, colour: front, glow: .75, spot, off: tall ? .56 : .18 }); continue; }
      const L = this.look(s), half = s.w / 2, h = s.size * .5, o = L.made === 1 ? .24 : .12; if (L.made < 2) { board.quad([at(-half, -h, o), at(half, -h, o), at(half, h, o), at(-half, h, o)], white, n, back, 1, L.made ? .8 : .12, spot); board.quad([at(-half, h, o), at(half, h, o), at(half, h, 0), at(-half, h, 0)], white, [0, 1, 0], back, 1, 0, spot); }
      else board.quad([at(-half, -h, .03), at(half, -h, .03), at(half, h, .03), at(-half, h, .03)], white, n, back, 1, .1, spot);
      this.write(ink, s.text, L.face, at, n, { wide: s.w - .4, tall: s.size * .62, colour: front, glow: L.made ? .9 : .3, spot, off: L.made < 2 ? o + .03 : .12 });
    }
    const add = (m, material, order) => { const v = m.mesh(material); v.position.set(p.x, 0, -p.y); v.renderOrder = order; v.receiveShadow = !this.small; this.object.add(v); return v; };
    p.board = add(board, this.board, 0); p.ink = add(ink, this.ink, 2); p.list = null; this.changed = true;
  }
}
