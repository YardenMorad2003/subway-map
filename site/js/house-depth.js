// Ordinary houses in real depth near the eye: sills, lintels, hoods on brackets, belts of stone and cornices as shapes, on the houses that are neither drawn one by one (relief.js has those) nor row houses (rowhouses.js).
//
// facade.js paints all of this on the flat wall and shifts the picture to feign depth. Within about 55 m the same pieces stand here as blocks, at the same place and in the same colour, so that an edge is an edge
// against the sky and from the side. The sums are those of facade.js and masonry.js: change both together. All of it is made up by the house's style (wall-styles.js); nobody looked at the real house.
//
// note() runs in the worker, as part of front-places.js, and keeps a few numbers for each front. trimmed() runs on the page when the camera comes near a house and lists its blocks, so that they take no room before.
import { BARE, FRAMED, HOOD, KEY, LEDGE, styleOf } from './wall-styles.js';
import { balcony, pane } from './walls-same.js';

export const [BLOCK, FINE, BRACKET, COLUMN, RAIL, PANEL] = [46, 47, 48, 49, 50, 51];   // their numbers in KINDS of front-shapes.js, after the 16 kinds of front-places.js and the 30 of rowhouses.js; test/house-depth.test.mjs fails if kinds are added before them (not taken from there: that file is loaded after this one on some paths)
const pack = c => c.reduce((s, v, i) => s + Math.round(255 * Math.min(1, Math.max(0, v)) ** (1 / 2.2)) * 256 ** i, 0);   // a linear colour as one number, as in rowhouses.js
export const HOUSE = 16, HOUSE_FAR = 58;   // numbers for each front; metres to which its blocks are drawn
/** Walls whose top is not level, under a gable: shapes.js names them here as it builds a square, note() asks in the same worker. A wall's 14 numbers have no room for it. */
const gables = new Set(), key = (x, y, high) => `${Math.fround(x)},${Math.fround(y)},${Math.fround(high)}`;
export const sloped = (x, y, high) => { if (gables.size > 400000) gables.clear(); gables.add(key(x, y, high)); };
const { floor, max, min, abs, cos, sin } = Math, fract = v => v - floor(v);
const BRACKETS = 1, STONE = 2, WOODEN = 4, EDGE = 5, BASE = 1, TOP = 2, SILLS = 4, SLABS = 8;   // crowns and courses, as wall-styles.js numbers them
const PAINTS = [[.17, .20, .16], [.30, .26, .19], [.13, .08, .06]];   // painted sheet metal cornices of brick houses, as facade.js has them

/** A packed colour a little darker: the shapes of fronts.js come out lighter than the same colour painted on a wall. */
const dim = (c, by = .97) => [0, 8, 16].reduce((s, q) => s + Math.round(((c >> q & 255) / 255) * by ** (1 / 2.2) * 255) * 2 ** q, 0);

/** In the worker: a front's numbers, if it is a kind of house that gets blocks. `v` is what wallOf() found, `street` whether it looks on a street. */
export function note(v, street, list) {
  const { k } = v; if (k === 1 && !v.shops || (k === 3 || k === 8) && !(v.style.balcony > 1.5) || k === 5 || v.n < .5 || v.long < 1.6 || v.high < 5) return;   // row houses have their own; glass, panels and wooden houses have nothing that stands out, but for balconies
  list.push(v.x, v.y, v.turn, v.long, v.high, v.foot, v.n, v.cx, v.cy, v.last, v.seed, k, v.sub, pack(v.trim), (v.shops ? 1 : 0) + (street ? 2 : 0) + (gables.has(key(v.x, v.y, v.high)) ? 4 : 0), pack(v.wall));
}

/** How many floors above the ground are of stone, and how many at the top: foundation() of masonry.js. */
const foundation = (stone, tall, last, shops, street, seed) => !stone || tall < 11 || stone < 0 && tall < 19 ? [0, 0] : [street ? max((stone > 0 ? stone : tall > 45 ? 3 : tall > 28 ? 2 : 1) - (shops && (stone > 0 || tall > 28) ? 1 : 0), 0) : 0, stone < 0 && last > 6.5 && fract(seed * 29.9) > .5 ? tall > 40 ? 2 : 1 : 0];

/** On the page: the rows of fronts.js for the house whose numbers begin at h[o]. */
export function trimmed(h, o, ROW) {
  const [x, y, turn, long, high, foot, n, cx, cy, last, seed, k, sub, trim, flags, paint] = h.subarray(o, o + HOUSE), s = styleOf(k, sub, seed), nx = cos(turn), ny = sin(turn), tx = ny, ty = -nx, shops = flags & 1, street = flags & 2, out = [];
  const tall = floor(high * 2 + .46) / 2 + .13, own2 = fract(seed * 7.31), own3 = fract(seed * 29.3), [low, upper] = foundation(s.stone, tall, last, shops, street, seed), { over, sill } = s;
  /** A block on the wall: from a to b metres along it, from y0 to y1 up, `deep` metres out. */
  const tone = dim(trim), block = (kind, a, b, y0, y1, deep, colour = tone, from = 0) => { if (b - a < .02 || y1 - y0 < .01) return; const parts = Math.ceil((b - a) / 8), w = (b - a) / parts; for (let i = 0; i < parts; i++) { const m = a + (i + .5) * w; out.push(kind, x + tx * m + nx * from, y + ty * m + ny * from, y0, turn, deep, y1 - y0, w, 200, colour); } };   // long ones in pieces, each is kept or left out by its middle
  const arched = r => { if (!(s.arch > 0)) return 0; const top = r > last - 1.5; return s.where < .5 || (s.where < 2.5 ? top || s.where > 1.5 && r < .5 : tall > 17 && (top || low > .5 && abs(r - low + 1) < .1)); };
  const lobby = street && !shops && long > 8 && k !== 7 && k !== 6;   // a door of 2.2 m in the middle of the house, and no windows beside it

  // Balconies: a slab 1.4 m out, and round it bars, a closed parapet or glass, as porches() of facade.js paints them.
  if (s.balcony > 1.5) {
    const two = cx < 2.2 ? 2 : 1, many = floor(n / two), lot = fract(seed * 71.3), wall = [0, 8, 16].map(q => ((paint >> q & 255) / 255) ** 2.2), grey = (wall[0] + wall[1] + wall[2]) / 3, slab = pack([.50, .49, .46].map(v => grey * .3 + v * .7)), rail = lot < .45 ? pack([.035, .035, .035]) : lot < .72 ? pack(wall.map(v => v * .65 + .45 * .35)) : pack([.22, .30, .32]);
    for (let q = 0; q < many; q++) if (balcony(q, many, seed)) for (let r = 1; r < last; r++) { const a = (q * two + .06) * cx, b = (q * two + two - .06) * cx, up = foot + r * cy, m = (a + b) / 2; block(BLOCK, a, b, up - .16, up + .04, 1.4, slab); out.push(lot < .45 ? RAIL : PANEL, x + tx * m, y + ty * m, up + .04, turn, 1.4, 1.04, b - a, 200, rail); }
  }
  if (k === 3 || k === 8) return new Float32Array(out);

  // Windows: a sill under each, and over it what the style has.
  for (let r = 0; r < last; r++) for (let q = 0; q < n; q++) {
    if (r === 0 && lobby && q * cx - long / 2 < 2 && (q + 1) * cx - long / 2 > -2) continue; if (r === 0 && k === 6 && street && !shops) continue;   // gates
    const [L, R, LO, HI] = pane(s, q, n, r, last, seed); if (R - L > .985) continue; const a = (q + L) * cx, b = (q + R) * cx, lo = foot + (r + LO) * cy, hi = foot + (r + HI) * cy; if (hi < 1.4 || lo < .3) continue;
    if (sill > 0 && !(s.courses & SILLS)) { const e = over === BARE ? 0 : .07; block(BLOCK, a - e, b + e, lo - (over === HOOD ? .18 : .13), lo, sill + .02); }
    if (arched(r) || k === 7) continue;
    if (over === LEDGE) block(BLOCK, a - .12, b + .12, hi + .14, hi + .28, k === 1 ? .15 : .10);
    else if (over === HOOD) { block(BLOCK, a - .19, b + .19, hi + .24, hi + .38, .26); block(FINE, a - .17, a - .03, hi - .24, hi + .24, .16); block(FINE, b + .03, b + .17, hi - .24, hi + .24, .16); }
    else if (over === KEY) block(FINE, (a + b) / 2 - .10, (a + b) / 2 + .10, hi, hi + .35, .05);
    else if (over === FRAMED && r < low + 1.5) block(BLOCK, a - .24, b + .24, hi + .25, hi + .37, .18);   // the flat frame itself and lintels of rough stone stay paint: a plain block over them looked poorer than their painted grain
  }

  // Belts of stone: over the lowest floors, under the top one, at the sills.
  if (s.courses > .5 && tall > 6 && !(s.courses & SLABS)) {
    if (s.courses & BASE) { const at = foot + (low > 0 ? low * cy : shops ? .12 : cy * 1.02); block(BLOCK, 0, long, at - .13, at + .13, .09); }
    if (s.courses & TOP && last > 3.49) { const at = foot + (last - max(upper, 1)) * cy; block(BLOCK, 0, long, at - .13, at + .13, .09); }
    if (s.courses & SILLS) for (let r = shops ? 0 : 1; r < last; r++) { const at = foot + (r + pane(s, 0, 1, r, last, seed)[2]) * cy - .06; if (at > foot + .1) block(BLOCK, 0, long, at - .075, at + .075, .05); }
  }
  if (k === 7) for (let r = 0; r < last; r++) { const at = foot + (r + pane(s, 0, 1, r, last, seed)[3]) * cy; block(BLOCK, 0, long, at - .05, at + .22, .12); }   // cast iron: a ledge over every floor

  // Cast iron: half columns between the windows of every floor, each on a base and under a cap.
  if (k === 7) for (let r = 0; r < last; r++) {
    const [L, , LO, HI] = pane(s, 0, 1, r, last, seed), w = min(L * cx * .62, .22), lo = foot + (r + LO) * cy, hi = foot + (r + HI) * cy; if (hi < 1.4 || w < .06) continue;
    for (let q = 0; q <= n; q++) { const m = min(long - w, max(w, q * cx)); out.push(COLUMN, x + tx * m, y + ty * m, lo - .05, turn, w * .8, hi - lo, w * 2, 200, tone); block(FINE, m - w * 1.3, m + w * 1.3, lo - .42, lo - .05, w * .9); block(FINE, m - w * 1.3, m + w * 1.3, hi - .05, hi + .22, w * .9 + .13); }
  }
  // The door of an apartment house: its stone surround, 32 cm wide at the sides and 40 cm over the door.
  if (lobby && k !== 1 && k < 5) { const m = long / 2; block(BLOCK, m - 1.42, m - 1.1, 0, 2.65, .10); block(BLOCK, m + 1.1, m + 1.42, 0, 2.65, .10); block(BLOCK, m - 1.42, m + 1.42, 2.65, 3.05, .13); block(FINE, m - 1.5, m + 1.5, 3.05, 3.13, .20); }

  // The top: a cornice on brackets, teeth of stone, or a plain coping.
  if (tall > 5 && !(flags & 4)) {   // not under a gable: its top is not level
    const crown = s.crown, stone = crown === STONE, wooden = crown === WOODEN, grand = crown === BRACKETS || stone || wooden, paint = k === 0 && !stone && own2 > .5 ? pack(PAINTS[own3 < .4 ? 0 : own3 < .7 ? 1 : 2]) : tone;
    if (!grand) block(BLOCK, 0, long, high - (crown === EDGE ? .14 : .24), high + .02, crown === EDGE ? .03 : .06);
    else {
      const reach = stone ? .62 : wooden ? .24 : .48, each = stone ? .42 : wooden ? .30 : seed < .5 ? .82 : cx * .5, step = long / max(1, floor(long / each + .5)), thick = stone ? .20 : wooden ? .12 : .16, drop = stone ? .22 : wooden ? .12 : .50, many = Math.round(long / step);
      block(BLOCK, 0, long, high - .36, high + .03, reach, paint); block(BLOCK, 0, long, high - (wooden ? .62 : 1.02), high - .36, .04, paint);   // the shelf, and the board under it
      for (let q = 0; q < many; q++) { const m = (q + .5) * step; if (stone || wooden) block(FINE, m - thick / 2, m + thick / 2, high - .36 - drop, high - .35, reach * .8, paint); else out.push(BRACKET, x + tx * m, y + ty * m, high - .36, turn, reach * .8, drop, thick, 200, paint); }
    }
  }
  return new Float32Array(out);
}
