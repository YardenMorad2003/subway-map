// Public buildings say what they are: over the door of a school, a library, a fire house, a police station, a city hospital, a courthouse, a museum or a post office stands its official name; a theatre known by name has it on a marquee (kind 9, list made by tools/signs/stages.py), and an apartment house or estate that the map knows by name has it on a tablet (kind 10, from the names in icons.json).
// Data: site/data/public.json, made by tools/signs/public.py from the city's Facilities Database. Real: the name and the building. Made up: the wall, the height, the size, the typeface,
// the tablet behind the words, the door, the lamps and the flag (what such buildings in New York usually have: red doors of fire houses, green lamps of police stations).
// Drawn with the letters of the shop signs and the materials of lettering.js, so with real hills each stands at the level of its house. Without the file nothing is drawn.
import * as THREE from 'three';
import { Flat } from './flat.js';

const PART = 400, IN = 2.5, [BOLD, NARROW, SERIF, , FINE, SLAB] = [0, 1, 2, 3, 4, 5], C = h => new THREE.Color('#' + h);
// Kinds in the order of KINDS in tools/signs/public.py: typeface, letters, tablet, door leaves, door frame, door width and height, lamps beside the door (colour or null), flag, how much the words shine at night.
const KINDS = [
  { face: SERIF, ink: C('2b2a28'), board: C('cdc6b6'), doors: [C('5a1616'), C('173a2d'), C('17304f'), C('43301f')], frame: C('b9b2a2'), w: 2.2, h: 2.6, lamp: null, flag: true, glow: 0 },            // school
  { face: SERIF, ink: C('3a2f22'), board: C('d2ccbe'), doors: [C('35261a'), C('232120')], frame: C('bdb6a6'), w: 2.0, h: 2.6, lamp: C('f2e6c4'), flag: true, glow: 0 },                                  // library
  { face: SLAB, ink: C('d9b24a'), board: C('3a0c0a'), doors: [C('4a0f0c')], frame: C('3a3836'), w: 3.8, h: 4.0, lamp: null, flag: true, glow: .25 },                                                    // fire house
  { face: FINE, ink: C('e9eaec'), board: C('1c2638'), doors: [C('22303f')], frame: C('8a8e92'), w: 2.0, h: 2.5, lamp: C('2fae62'), flag: true, glow: .3 },                                              // police station
  { face: FINE, ink: C('1d3557'), board: C('e6e6e2'), doors: [C('3a4650')], frame: C('a9adb0'), w: 3.2, h: 2.6, lamp: null, flag: false, glow: .5 },                                                    // hospital
  { face: SERIF, ink: C('34322f'), board: C('c9c4b8'), doors: [C('2a2016')], frame: C('b5afa2'), w: 2.4, h: 3.0, lamp: C('f2e6c4'), flag: true, glow: 0 },                                              // courthouse
  { face: SERIF, ink: C('c9a24a'), board: C('2a2725'), doors: [C('2a2725')], frame: C('8a8478'), w: 2.4, h: 2.7, lamp: null, flag: false, glow: .3 },                                                   // museum
  { face: FINE, ink: C('f2f2f0'), board: C('1b3266'), doors: [C('2a3a52')], frame: C('9aa0a6'), w: 2.4, h: 2.6, lamp: null, flag: true, glow: .3 },                                                     // post office
  { face: SERIF, ink: C('c9a24a'), board: C('1d2420'), doors: [C('3a2416'), C('4a1a16'), C('20301f')], frame: C('8d867a'), w: 2.4, h: 3.0, lamp: C('f2e6c4'), flag: false, glow: .2 },                          // church, synagogue, mosque
  { face: SLAB, ink: C('1c1512'), board: C('efe6cf'), doors: [C('5a4630'), C('3a3a3c'), C('4a2a22')], frame: C('6b5630'), w: 5.6, h: 2.5, lamp: null, flag: false, glow: 0 },                                                    // theatre, concert hall, cinema: a marquee, see build()
  { face: SERIF, ink: C('2f2b26'), board: C('c7c0b0'), doors: [C('2a2016')], frame: C('b5afa2'), w: 2, h: 2.6, lamp: null, flag: false, glow: 0 },                                                    // apartment house or estate known by name: only the name, cut in a stone tablet (its entrance is drawn by shops.js)
];
const RED = C('9c1f26'), WHITE = C('e8e6e0'), BLUE = C('232a52'), POLE = C('b8b4aa'), GLASS = C('27323a');

export class Public {
  /** `lettering`: the words on well-known buildings, whose materials these share; `signs`: the shop signs, whose letters they are written with. */
  constructor(base, signs, lettering, small, shops) {
    this.shops = shops; this.signs = signs; this.lettering = lettering; this.small = small; this.parts = []; this.object = new THREE.Group(); signs.object.add(this.object);
    const update = signs.update.bind(signs); signs.update = (x, y, D, on, all) => { update(x, y, D, on, all); if (signs.object.visible) this.update(x, y, D); };
    fetch(base + 'public.json').then(r => r.ok ? r.json() : null).then(v => { if (v) this.read(v.list); }).catch(() => {});
  }
  read(list) {
    if (this.small) list = list.filter(r => r[5] < 9);   // marquees and names of apartment houses are for computers only, for now
    const parts = new Map();
    list.forEach(([x, y, z, turn, room, kind, text, sub], i) => {
      const a = Math.floor(x / PART), b = Math.floor(y / PART), key = a + '_' + b; let p = parts.get(key); if (!p) parts.set(key, p = { x: a * PART, y: b * PART, list: [] });
      p.list.push({ x: x - p.x, y: y - p.y, z, turn: turn * Math.PI / 180, room, kind, text, sub, i });
    });
    this.parts = [...parts.values()]; this.signs.changed = true;
    // made-up shops keep away from these doors (shops.js asks before it puts one): the places of the doors, sorted into squares of 16 m
    const doors = new Map(), cell = (x, y) => Math.floor(x / 16) + '_' + Math.floor(y / 16); for (const [x, y, z, , , kind] of list) if (z < 5 && kind !== 10) { const k = cell(x, y); doors.get(k)?.push(x, y) || doors.set(k, [x, y]); }
    this.keepOut = (x, y, half) => { for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) { const l = doors.get(cell(x + i * 16, y + j * 16)); if (l) for (let q = 0; q < l.length; q += 2) if (Math.hypot(l[q] - x, l[q + 1] - y) < half + 2.6) return true; } return false; };
  }
  /** Names within reach of (x, y) are written once and stay; further away they are hidden. They are small, so only near the eye. */
  update(x, y, D) {
    if (this.keepOut && !this.told) { const shops = this.shops?.(); if (shops) { shops.keepOut = this.keepOut; this.told = true; } }
    const reach = this.small ? 350 : 600;
    for (const p of this.parts) {
      const gap = Math.hypot(Math.max(p.x - x, 0, x - p.x - PART), Math.max(p.y - y, 0, y - p.y - PART)), near = gap < reach && D < 900;
      if (near && !p.mesh) this.build(p); if (p.mesh && p.mesh.visible !== near) { p.mesh.visible = near; this.signs.changed = true; }
    }
  }
  build(p) {
    const ink = new Flat(), board = new Flat(), dot = 1 / this.signs.letters.side, white = [dot, dot, dot, dot], fine = !this.small;
    for (const s of p.list) {
      const K = KINDS[s.kind] || KINDS[0], nx = Math.cos(s.turn), ny = Math.sin(s.turn), n = [nx, 0, -ny], side = [-ny, 0, -nx], spot = [s.x - nx * IN, -(s.y - ny * IN), 0];
      const at = (along, up, off) => [s.x - ny * along + nx * off, up, -(s.y + nx * along + ny * off)];
      const flat = (a, b, lo, hi, off, colour, shade = 1, glow = 0) => board.quad([at(a, lo, off), at(b, lo, off), at(b, hi, off), at(a, hi, off)], white, n, colour, shade, glow, spot);
      const box = (a, b, lo, hi, off, deep, colour, glow = 0) => {   // a slab on the wall: its face and its four sides
        flat(a, b, lo, hi, off, colour, 1, glow); board.quad([at(a, hi, off), at(b, hi, off), at(b, hi, off - deep), at(a, hi, off - deep)], white, [0, 1, 0], colour, .85, glow, spot); board.quad([at(b, lo, off), at(a, lo, off), at(a, lo, off - deep), at(b, lo, off - deep)], white, [0, -1, 0], colour, .6, glow, spot);
        board.quad([at(a, lo, off), at(a, hi, off), at(a, hi, off - deep), at(a, lo, off - deep)], white, side.map(v => -v), colour, .72, glow, spot); board.quad([at(b, hi, off), at(b, lo, off), at(b, lo, off - deep), at(b, hi, off - deep)], white, side, colour, .72, glow, spot);
      };
      if (s.kind === 9) {   // a marquee over the sidewalk: the name on its lit front, bulbs under it, a row of glass doors below. All of it made up but the name.
        const out = 2.5, half = Math.max(Math.min(s.room, 12), 5) / 2, tall = Math.min(Math.max((half * 2 - 1.2) / (s.text.length * .7), .3), .8), lo = s.z - .72, hi = s.z + .72, BODY = C('2a2420'), BULB = C('ffd98a');
        box(-half, half, lo, hi, out, out, BODY); flat(-half + .12, half - .12, lo + .12, hi - .12, out + .02, K.board, 1, .55); for (const [u0, u1] of [[lo + .03, lo + .09], [hi - .09, hi - .03]]) flat(-half + .1, half - .1, u0, u1, out + .03, BULB, 1, .9);
        for (const e of [-1, 1]) board.quad([at(e * half + e * .02, lo + .12, .15), at(e * half + e * .02, lo + .12, out - .12), at(e * half + e * .02, hi - .12, out - .12), at(e * half + e * .02, hi - .12, .15)], white, side.map(v => v * e), K.board, .9, .5, spot);
        board.quad([at(-half + .25, lo - .01, .25), at(half - .25, lo - .01, .25), at(half - .25, lo - .01, out - .25), at(-half + .25, lo - .01, out - .25)], white, [0, -1, 0], BULB, 1, .9, spot);
        this.signs.write(ink, s.text, K.face, (a, u, o) => at(a, s.z + u, o), n, { wide: half * 2 - 1, tall, colour: K.ink, glow: 0, spot, thick: 0, off: out + .06, side: 1 });
        if (fine && Math.abs(s.z - 4.5) < .001) { const h = Math.min(K.h, lo - .3), leaf = K.doors[s.i % K.doors.length], doors = Math.max(2, Math.min(4, Math.floor(half * 2 / 1.9))), w = Math.min(half * 2 - .6, doors * 1.8); box(-w / 2 - .15, w / 2 + .15, 0, h + .15, .14, .14, K.frame);
          for (let l = 0; l < doors * 2; l++) { const a = -w / 2 + l * w / (doors * 2) + .03, b = -w / 2 + (l + 1) * w / (doors * 2) - .03; flat(a, b, .04, h, .17, leaf); flat(a + .1, b - .1, .35, h - .12, .176, GLASS, .8, .12); flat(l % 2 ? a + .12 : b - .16, l % 2 ? a + .16 : b - .12, .95, 1.35, .18, K.frame); } }
        continue;
      }
      // the words on their tablet
      const wide = Math.max(Math.min(s.room, 14), 2.5), tall = Math.min(Math.max(wide / (s.text.length * .62), .2), s.kind === 2 ? .46 : .4), up = s.z, small = s.sub ? tall * .5 : 0, OFF = .3;
      const long = this.signs.write(ink, s.text, K.face, (a, u, o) => at(a, up + u, o), n, { wide: wide - tall, tall: tall * (K.face === FINE ? 1.36 : 1), colour: K.ink, glow: K.glow, spot, thick: 0, off: OFF, side: 1 });
      let longest = long; if (s.sub) longest = Math.max(long, this.signs.write(ink, s.sub, K.face === SLAB ? FINE : K.face, (a, u, o) => at(a, up - tall * .95 - small * .5 + u, o), n, { wide: wide - tall, tall: small * (K.face === SERIF ? 1 : 1.36), colour: K.ink, glow: K.glow, spot, thick: 0, off: OFF, side: 1 }));
      const w = longest / 2 + tall * .8, top = up + tall * .95, foot = up - tall * .95 - (s.sub ? small * 1.6 : 0); box(-w, w, foot, top, OFF - .05, OFF - .05, K.board, K.glow * .35);
      if (fine && s.z < 5 && s.kind !== 10) {
        // the door under it: frame, leaves, a strip of glass in each
        const half = K.w / 2, h = Math.min(K.h, foot - .25), leaf = K.doors[s.i % K.doors.length], leaves = s.kind === 2 ? 1 : 2; box(-half - .18, half + .18, 0, h + .18, .14, .14, K.frame);
        for (let l = 0; l < leaves; l++) { const a = -half + l * K.w / leaves + .03, b = -half + (l + 1) * K.w / leaves - .03; flat(a, b, .04, h, .17, leaf);
          if (s.kind === 2) { for (let r = 1; r < 5; r++) flat(a, b, h * r / 5 - .02, h * r / 5 + .02, .175, leaf, .6); for (let g = 0; g < 4; g++) flat(a + .2 + g * (b - a - .2) / 4, a + (g + 1) * (b - a - .2) / 4, h * .62, h * .78, .176, GLASS, 1, .25); }
          else flat(a + (b - a) * .22, b - (b - a) * .22, h * .52, h * .86, .176, GLASS, 1, .15); }
        // lamps on both sides of the door
        if (K.lamp) for (const e of [-1, 1]) { const m = e * (half + .65); box(m - .04, m + .04, 2.25, 2.33, .34, .34, POLE); box(m - .11, m + .11, 2.33, 2.62, .46, .22, K.lamp, .95); }
        // the flag on a pole that leans out over the sidewalk
        if (K.flag && s.room > K.w + 3.2) {
          const m = half + 1.1 + (K.lamp ? .5 : 0), y0 = Math.max(top + .5, 4.3), reach = 1.9, rise = 1.5;
          for (const [da, du] of [[.035, 0], [0, .035]]) board.quad([at(m - da, y0 - du, 0), at(m + da, y0 + du, 0), at(m + da, y0 + rise + du, reach), at(m - da, y0 + rise - du, reach)], white, da ? n : [0, 1, 0], POLE, da ? 1 : .8, 0, spot);
          const fw = 1.45, fh = .82, o1 = reach * .98, o0 = o1 - fw, yt = y0 + rise * .98, skew = .75, put = (a0, a1, lo, hi, colour) => board.quad([at(m + (o1 - a0) * skew, lo, a0), at(m + (o1 - a1) * skew, lo, a1), at(m + (o1 - a1) * skew, hi, a1), at(m + (o1 - a0) * skew, hi, a0)], white, side, colour, .95, 0, spot);
          for (let r = 0; r < 13; r++) put(o0, o1, yt - (r + 1) * fh / 13, yt - r * fh / 13, r % 2 ? WHITE : RED); put(o1 - fw * .4, o1, yt - fh * 7 / 13, yt, BLUE);   // hangs from the pole's tip back towards the wall and a little along it, so that it shows from the front too; the blue field next to the pole
        }
      }
    }
    p.mesh = new THREE.Group(); p.mesh.position.set(p.x, 0, -p.y); const words = ink.mesh(this.lettering.ink); words.renderOrder = 2; p.mesh.add(words); if (board.n) p.mesh.add(board.mesh(this.lettering.board));
    this.object.add(p.mesh); p.list = null; this.signs.changed = true;
  }
}
