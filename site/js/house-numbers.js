// House numbers: near the eye every ordinary house carries its number on a small plate on its street wall.
// Data: site/data/n/<i>_<j>.bin, made by tools/signs/house_numbers.py from the city's address points; its header describes the records.
// Real: the number and the house. Worked out: the spot along the wall. Made up: the plate, its height, colours and typeface. Computers only; without the files nothing is drawn.
// Drawn with the letters of the shop signs and the materials of lettering.js, so with real hills each stands at the level of its house.
import * as THREE from 'three';
import { Flat } from './flat.js';

const CELL = 2000, PART = 100, REACH = 90, HIGH = 2.32, IN = 2.5, C = h => new THREE.Color('#' + h), fract = v => v - Math.floor(v);
// plate and digits: blue enamel, black, white, brass on dark green, and black on the pale stone of a lintel
const PLATES = [[C('1d3a6e'), C('f2f1ec')], [C('1b1a19'), C('e9e4d6')], [C('efede6'), C('1c1b1a')], [C('1f2f26'), C('c9a857')], [C('cfc8b8'), C('26221e')], [C('1d3a6e'), C('f2f1ec')]];
const FACES = [4, 0, 4, 2, 2, 1];   // typefaces of signs.js: fine, bold, serif, narrow

/** What a record's three bytes say: 1560 is "1560", a number of Queens with the highest bit set is "156-02". */
export function number(v) { return v & 1 << 23 ? Math.floor((v & 0x7fffff) / 100) + '-' + String((v & 0x7fffff) % 100).padStart(2, '0') : String(v); }

export class HouseNumbers {
  constructor(base, signs, lettering, small) {
    this.base = base; this.squares = null;   // city.js sets it: the city's squares (index.json, l): outside them there are no numbers, and asking brought a 404 for each square of New Jersey
    this.signs = signs; this.lettering = lettering; this.files = new Map(); this.parts = new Map(); this.object = new THREE.Group(); signs.object.add(this.object); if (small) return;
    const update = signs.update.bind(signs); signs.update = (x, y, D, on, all) => { update(x, y, D, on, all); const near = signs.object.visible && D < 260; if (near) this.update(x, y); if (this.object.visible !== near) { this.object.visible = near; signs.changed = true; } };
  }
  /** The numbers of one square of 2 km, sorted into parts of 100 m; null while it loads or if there is none. */
  file(i, j) {
    const key = i + '_' + j; let f = this.files.get(key); if (f !== undefined) return f; if (this.squares) { const l = this.squares(); if (!l) return null; this.known ??= new Set(l); if (!this.known.has(key)) { this.files.set(key, null); return null; } } this.files.set(key, null);
    fetch(this.base + 'n/' + key + '.bin').then(r => r.ok ? r.arrayBuffer() : null).then(b => {
      if (!b) return; const u = new Uint8Array(b), parts = new Map();
      for (let o = 0; o + 8 <= u.length; o += 8) { const x = u[o] | u[o + 1] << 8, y = u[o + 2] | u[o + 3] << 8, k = Math.floor(x / (PART * 10)) + '_' + Math.floor(y / (PART * 10)); (parts.get(k) || parts.set(k, []).get(k)).push(o); }
      this.files.set(key, { u, parts }); this.signs.changed = true;
    }).catch(() => {});
    return null;
  }
  /** Parts within reach of (x, y) are written once; those out of reach are hidden, and the furthest are thrown away when there are many. */
  update(x, y) {
    const a0 = Math.floor((x - REACH) / PART), a1 = Math.floor((x + REACH) / PART), b0 = Math.floor((y - REACH) / PART), b1 = Math.floor((y + REACH) / PART), want = new Set();
    for (let a = a0; a <= a1; a++) for (let b = b0; b <= b1; b++) {
      const key = a + '_' + b; want.add(key); if (this.parts.has(key)) continue;
      const i = Math.floor(a * PART / CELL), j = Math.floor(b * PART / CELL), f = this.file(i, j); if (!f) continue;
      const list = f.parts.get((a - i * CELL / PART) + '_' + (b - j * CELL / PART)); this.parts.set(key, list ? this.build(f.u, list, i * CELL, j * CELL, a * PART, b * PART) : { mesh: null });
    }
    for (const [key, p] of this.parts) { const on = want.has(key); if (p.mesh && p.mesh.visible !== on) { p.mesh.visible = on; this.signs.changed = true; } }
    if (this.parts.size > 400) for (const [key, p] of this.parts) { if (want.has(key)) continue; if (p.mesh) { this.object.remove(p.mesh); p.mesh.traverse(m => m.geometry?.dispose()); } this.parts.delete(key); if (this.parts.size <= 200) break; }
  }
  build(u, list, ox, oy, px, py) {
    const ink = new Flat(), board = new Flat(), dot = 1 / this.signs.letters.side, white = [dot, dot, dot, dot];
    for (const o of list) {
      const X = ox + (u[o] | u[o + 1] << 8) / 10, Y = oy + (u[o + 2] | u[o + 3] << 8) / 10, turn = u[o + 4] * Math.PI / 128, text = number(u[o + 5] | u[o + 6] << 8 | u[o + 7] << 16);
      const sx = X - px, sy = Y - py, nx = Math.cos(turn), ny = Math.sin(turn), n = [nx, 0, -ny], spot = [sx - nx * IN, -(sy - ny * IN), 0], luck = fract(Math.sin(X * 12.9898 + Y * 78.233) * 43758.5453), kind = Math.floor(luck * PLATES.length), [plate, digits] = PLATES[kind];
      const tall = .105 + fract(luck * 7) * .03, up = HIGH + (fract(luck * 13) - .5) * .12, at = (along, h, off) => [sx - ny * along + nx * off, h, -(sy + nx * along + ny * off)];
      const long = this.signs.write(ink, text, FACES[kind], (a, h, off) => at(a, up + h, off), n, { wide: .9, tall, colour: digits, glow: 0, spot, thick: 0, off: .075, side: 1 }), w = long / 2 + tall * .45, h = tall * .85;
      board.quad([at(-w, up - h, .06), at(w, up - h, .06), at(w, up + h, .06), at(-w, up + h, .06)], white, n, plate, 1, 0, spot);
    }
    const mesh = new THREE.Group(); mesh.position.set(px, 0, -py); const words = ink.mesh(this.lettering.ink); words.renderOrder = 2; mesh.add(words); if (board.n) mesh.add(board.mesh(this.lettering.board));
    this.object.add(mesh); this.signs.changed = true; return { mesh };
  }
}
