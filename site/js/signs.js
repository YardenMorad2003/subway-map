// Names on shops and towers, written on the walls themselves. Data: site/data/s/, made by tools/signs/pack.py, which describes it.
//
// The names are real, from public licence lists. How a sign looks is not: colours are made up, except those of some well-known chains.
import * as THREE from 'three';
import { shared } from './railway.js';
import { readSigns, unzip } from './shapes.js';
const CELL = 2000, PART = 500, EM = 48, PAD = 6, FONT = `700 ${EM}px "Helvetica Neue", Helvetica, Arial, sans-serif`;   // EM: pixels to a letter's full height

/** Every letter in use, drawn once into one picture. */
class Letters {
  constructor(side) {
    this.canvas = document.createElement('canvas'); this.canvas.width = this.canvas.height = this.side = side; this.g = this.canvas.getContext('2d', { willReadFrequently: false }); this.g.font = FONT; this.g.textBaseline = 'alphabetic'; this.g.fillStyle = '#fff';
    this.at = new Map(); this.x = PAD; this.y = 0; this.row = Math.ceil(EM * 1.34) + PAD; this.g.fillRect(0, 0, 4, 4); this.x = 12;   // a white corner, for the boards
    this.texture = new THREE.CanvasTexture(this.canvas); this.texture.generateMipmaps = true; this.texture.minFilter = THREE.LinearMipmapLinearFilter; this.texture.anisotropy = 8; this.texture.flipY = false;
  }
  /** Where a letter is in the picture, and how wide it is, 1 being its full height. */
  get(c) {
    let l = this.at.get(c); if (l) return l; const wide = this.g.measureText(c).width, w = Math.ceil(wide) + PAD * 2; if (this.x + w > this.side) { this.x = 0; this.y += this.row; }
    if (this.y + this.row > this.side) return this.at.get('?') || { u: 0, v: 0, w: 0, h: 0, wide: .5, pad: 0 };
    if (c.trim()) this.g.fillText(c, this.x + PAD, this.y + EM + PAD / 2); l = { u: this.x / this.side, v: this.y / this.side, w: w / this.side, h: this.row / this.side, wide: wide / EM, pad: PAD / EM, blank: !c.trim() };
    this.at.set(c, l); this.x += w; this.texture.needsUpdate = true; return l;
  }
}

export class Signs {
  constructor(base, small) {
    this.base = base; this.small = small; this.object = new THREE.Group(); this.cells = new Map(); this.packs = new Map(); this.letters = new Letters(small ? 1024 : 2048);
    const make = more => { const m = new THREE.MeshBasicMaterial({ map: this.letters.texture, vertexColors: true, fog: true, ...more }); m.onBeforeCompile = s => { s.uniforms.uDay = shared.uDay; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uDay;').replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb *= mix(.62, .92, uDay);'); }; return m; };
    this.board = make({}); this.ink = make({ transparent: true, depthWrite: false, side: THREE.DoubleSide });
  }
  async start() { const v = await fetch(this.base + 's/index.json').then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }); this.colours = v.colours.map(p => p.map(c => new THREE.Color('#' + c))); this.files = new Set(v.files); }

  /** Show the signs around (x, y): boards from further off, words from nearby. */
  update(x, y, D, on) {
    this.object.visible = on && D < 1900; if (!this.object.visible || !this.files) return; const reach = Math.min(D * 1.1 + 350, this.small ? 1000 : 1700), words = Math.min(D + 300, this.small ? 500 : 850), now = performance.now(), n = Math.ceil(reach / CELL), cx = Math.floor(x / CELL), cy = Math.floor(y / CELL);
    for (let i = cx - n; i <= cx + n; i++) for (let j = cy - n; j <= cy + n; j++) {
      const d = Math.hypot(Math.max(i * CELL - x, 0, x - (i + 1) * CELL), Math.max(j * CELL - y, 0, y - (j + 1) * CELL)), k = i + '_' + j, file = `${Math.floor(i / 6)}_${Math.floor(j / 6)}`; if (d > reach || !this.files.has(file)) continue;
      let c = this.cells.get(k); if (!c) this.cells.set(k, c = this.load(k, file)); c.used = now;
      for (const p of c.parts) { const gap = Math.hypot(Math.max(p.x - x, 0, x - p.x - PART), Math.max(p.y - y, 0, y - p.y - PART)); if (gap < reach && !p.board) this.build(p); if (p.board) { p.board.visible = gap < reach; p.ink.visible = gap < words && D < 1100; } }
    }
    for (const [k, c] of this.cells) if (c.used < now) { for (const p of c.parts) if (p.board) p.board.visible = p.ink.visible = false; if (this.cells.size > (this.small ? 6 : 14)) { this.cells.delete(k); c.dead = true; for (const p of c.parts) if (p.board) for (const m of [p.board, p.ink]) { this.object.remove(m); m.geometry.dispose(); } } }
  }
  load(k, file) {
    const c = { used: 0, parts: [] }; let p = this.packs.get(file); if (!p) { p = fetch(`${this.base}s/${file}.json`).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }); p.catch(() => this.packs.delete(file)); this.packs.set(file, p); if (this.packs.size > 4) this.packs.delete(this.packs.keys().next().value); }
    p.then(async all => {
      if (!all[k]) return; const [i, j] = k.split('_').map(Number), parts = new Map(); for (const s of readSigns(await unzip(all[k]))) { const a = Math.floor(s.x / PART), b = Math.floor(s.y / PART), key = a * 9 + b; let q = parts.get(key); if (!q) parts.set(key, q = { x: i * CELL + a * PART, y: j * CELL + b * PART, list: [] }); s.x -= a * PART; s.y -= b * PART; q.list.push(s); }
      if (!c.dead) { c.parts = [...parts.values()]; this.changed = true; }
    }).catch(() => this.cells.delete(k));
    return c;
  }
  build(p) {
    const board = { P: [], U: [], C: [], I: [] }, ink = { P: [], U: [], C: [], I: [] }, quad = (m, a, b, c, d, u, v, w, h, colour, shade = 1) => { const n = m.P.length / 3; m.P.push(...a, ...b, ...c, ...d); m.U.push(u, v + h, u + w, v + h, u + w, v, u, v); for (let i = 0; i < 4; i++) m.C.push(colour.r * shade, colour.g * shade, colour.b * shade); m.I.push(n, n + 1, n + 2, n, n + 2, n + 3); }, dot = 1 / this.letters.side;
    for (const s of p.list) {
      const nx = Math.cos(s.turn), ny = Math.sin(s.turn), [back, front] = this.colours[s.colour] || this.colours[0], tall = s.size > 2, bare = back.equals(front), out = tall ? .5 : bare ? .12 : .3, at = (along, up, off) => [s.x - ny * along + nx * off, s.z + up, -(s.y + nx * along + ny * off)], half = s.w / 2, h = s.size * .74;
      if (!bare) { quad(board, at(-half, -h, out), at(half, -h, out), at(half, h, out), at(-half, h, out), dot, dot, dot, dot, back); quad(board, at(-half, h, out), at(half, h, out), at(half, h, 0), at(-half, h, 0), dot, dot, dot, dot, back, .8); }   // the board, and its upper edge
      const letters = [...s.text].map(c => this.letters.get(c)), long = letters.reduce((a, l) => a + l.wide, 0), k = Math.min(s.size * 1.3, (s.w - (bare ? 0 : .3)) / long); let x = -long * k / 2; const low = -k * .36;   // k: metres to a letter's full height
      for (const l of letters) { if (!l.blank && l.w) { const a = x - l.pad * k, b = a + l.w * this.letters.side / EM * k, top = low + (EM + PAD / 2) / EM * k, foot = top - l.h * this.letters.side / EM * k; quad(ink, at(a, foot, out + .06), at(b, foot, out + .06), at(b, top, out + .06), at(a, top, out + .06), l.u, l.v, l.w, l.h, front); } x += l.wide * k; }
    }
    const mesh = (m, material, order) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(m.P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(m.U, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(m.C, 3)); g.setIndex(m.I); const v = new THREE.Mesh(g, material); v.position.set(p.x, 0, -p.y); v.renderOrder = order; this.object.add(v); return v; };
    p.board = mesh(board, this.board, 0); p.ink = mesh(ink, this.ink, 2); p.list = null; this.changed = true;
  }
}
