// What is written on well-known buildings: names cut into friezes, bronze and steel letters over entrances, big letters on roofs and marquees, painted wall signs.
// Data: site/data/lettering.json, made by tools/signs/lettering.py from the table in tools/signs/lettering_rows.py, which names the source of every wording
// (the city's landmark reports, word for word). Where on the wall, how big and in which typeface is by eye; only typefaces that every device has are used, no logos.
// Where the drawn wall has windows behind the words, the file gives a colour for a plain panel behind them (a stone tablet, a dark fascia).
// The words are drawn with the letters and the material of the shop signs (signs.js) and hang in their group, so they come and go with them. Without the file nothing is drawn.
import * as THREE from 'three';
import { hushed } from './famous-list.js';
import { Flat } from './flat.js';

const PART = 400, IN = 2.5, [BOLD, NARROW, SERIF, , FINE, SLAB, NEON] = [0, 1, 2, 3, 4, 5, 6];
// Kinds, in the order of STYLE in tools/signs/lettering.py: typeface, how much taller to ask for so that capitals come out as high as the file says, metres the letters stand out from the wall,
// how far off the wall they begin (clear of the piers that stand out near the eye, relief.js), how much they shine at night when the file says they are lit, and how dark their sides are.
const KINDS = [
  { face: SERIF, k: 1, thick: 0, off: .3, glow: .30, side: 1 },      // cut into stone: floodlit at best
  { face: SERIF, k: 1, thick: .05, off: .3, glow: .30, side: .5 },    // bronze letters
  { face: FINE, k: 1.36, thick: .06, off: .3, glow: .35, side: .6 },  // steel or aluminium letters
  { face: SERIF, k: 1, thick: 0, off: .3, glow: .35, side: 1 },       // gilded
  { face: NEON, k: 1, thick: .05, off: .22, glow: 1, side: .5 },       // neon tubes
  { face: NARROW, k: 1, thick: 0, off: .16, glow: 0, side: 1 },        // painted on the wall
  { face: BOLD, k: 1, thick: .3, off: .1, glow: .9, side: .4 },       // big letters on a roof or a marquee
  { face: SLAB, k: 1, thick: .1, off: .2, glow: 1, side: .5 },        // letters of light bulbs
];

const STEEL = new THREE.Color('#3a3d40');

export class Lettering {
  /** `signs`: the shop signs, whose letters, material and group these words share. */
  constructor(base, signs, small) {
    this.signs = signs; this.small = small; this.parts = []; this.object = new THREE.Group(); signs.object.add(this.object);
    const update = signs.update.bind(signs); signs.update = (x, y, D, on, all) => { update(x, y, D, on, all); if (signs.object.visible) this.update(x, y, D); };
    this.ink = signs.material({ transparent: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 }); this.board = signs.material({ side: THREE.DoubleSide });
    for (const m of [this.ink, this.board]) m.defines = { LETTERED: 1 };   // materials of their own, like those of the shop signs, so that hills.js can tell them apart
    fetch(base + 'lettering.json').then(r => r.ok ? r.json() : null).then(v => { if (v) this.read(v.list); }).catch(() => {});
  }
  read(list) {
    const parts = new Map();
    for (const [x, y, z, turn, wide, tall, kind, face, colour, night, text, panel, legs] of list) {
      if (hushed(x, y)) continue;   // a famous building says it in stone itself (`quiet` in famous-list.js)
      const a = Math.floor(x / PART), b = Math.floor(y / PART), key = a + '_' + b; let p = parts.get(key); if (!p) parts.set(key, p = { x: a * PART, y: b * PART, list: [] });
      p.list.push({ x: x - p.x, y: y - p.y, z, turn: turn * Math.PI / 180, wide, tall, kind, face, colour: new THREE.Color('#' + colour), night, text, panel: panel && new THREE.Color('#' + panel), legs });
    }
    this.parts = [...parts.values()]; this.signs.changed = true;
  }
  /** Words within reach of (x, y) are written once and stay; further away they are hidden. */
  update(x, y, D) {
    const reach = Math.min(D * 1.1 + 350, this.small ? 800 : 1500);
    for (const p of this.parts) {
      const gap = Math.hypot(Math.max(p.x - x, 0, x - p.x - PART), Math.max(p.y - y, 0, y - p.y - PART)), near = gap < reach && D < 1500;
      if (near && !p.mesh) this.build(p); if (p.mesh && p.mesh.visible !== near) { p.mesh.visible = near; this.signs.changed = true; }
    }
  }
  build(p) {
    const ink = new Flat(), board = new Flat(), dot = 1 / this.signs.letters.side, white = [dot, dot, dot, dot];
    for (const s of p.list) {
      const K = KINDS[s.kind] || KINDS[0], nx = Math.cos(s.turn), ny = Math.sin(s.turn), at = (along, up, off) => [s.x - ny * along + nx * off, s.z + up, -(s.y + nx * along + ny * off)];
      const spot = [s.x - nx * IN, -(s.y - ny * IN), 0];   // a spot inside the house: with real hills the whole line stands at the level there (hills.js, LETTERED)
      const long = this.signs.write(ink, s.text, s.face < 0 ? K.face : s.face, at, [nx, 0, -ny], { wide: s.wide, tall: s.tall * 1.02 * K.k, colour: s.colour, glow: s.night ? K.glow : 0, spot, thick: this.small ? 0 : K.thick, off: K.off, side: K.side });
      if (s.panel) { const w = long / 2 + s.tall * .9, h = s.tall * 1.05, o = K.off - .06, n = [nx, 0, -ny]; board.quad([at(-w, -h, o), at(w, -h, o), at(w, h, o), at(-w, h, o)], white, n, s.panel, 1, 0, spot); for (const [a, b, m] of [[-w, w, h], [w, -w, -h]]) board.quad([at(a, m, o), at(b, m, o), at(b, m, 0), at(a, m, 0)], white, [0, Math.sign(m), 0], s.panel, .8, 0, spot); for (const a of [-w, w]) board.quad([at(a, -h, o), at(a, h, o), at(a, h, 0), at(a, -h, 0)], white, [-ny * Math.sign(a), 0, -nx * Math.sign(a)], s.panel, .7, 0, spot); }
      if (s.legs && !this.small) {   // letters that stand free: a frame of dark steel behind them, posts down to the roof or the ground and two rails (made up)
        const w = long / 2 + s.tall * .2, lo = -s.tall * .55 - s.legs, hi = s.tall * .55, posts = Math.max(2, Math.round(w * 2 / Math.max(3, s.tall * .9)) + 1), r = Math.max(.08, s.tall * .035), n = [nx, 0, -ny], back = n.map(v => -v);
        const bar = (a, b, u0, u1) => { board.quad([at(a, u0, -.05), at(b, u0, -.05), at(b, u1, -.05), at(a, u1, -.05)], white, n, STEEL, .9, 0, spot); board.quad([at(b, u0, -.12), at(a, u0, -.12), at(a, u1, -.12), at(b, u1, -.12)], white, back, STEEL, .7, 0, spot); };
        for (let i = 0; i < posts; i++) { const a = -w + 2 * w * i / (posts - 1); bar(a - r, a + r, lo, hi); }
        for (const u of [-s.tall * .5, s.tall * .5, lo + Math.min(s.legs, 1) * .5]) bar(-w, w, u - r, u + r);
      }
    }
    p.mesh = new THREE.Group(); p.mesh.position.set(p.x, 0, -p.y); const words = ink.mesh(this.ink); words.renderOrder = 2; p.mesh.add(words); if (board.n) p.mesh.add(board.mesh(this.board));
    this.object.add(p.mesh); p.list = null; this.signs.changed = true;
  }
}
