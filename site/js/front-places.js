// Where the things on the fronts of buildings go: stoops, fences, awnings, canopies, fire escapes, sidewalk sheds and so on. Runs in city-worker.js; fronts.js draws them.
//
// facade.js draws flat versions of many of these on the wall, seen from further away. Those here must sit in exactly the same places, so this file repeats its sums, hash() included.
// Real: the buildings with a sidewalk shed and with tables outside (site/data/fronts.json, made by tools/fronts/pack.mjs). Everything else is likely for its kind of building, and made up.
import { bytes } from './bytes.js';
export const [STOOP, SIDE, STEP, HOOD, FENCE, AWNING, CANOPY, SHED, ESCAPE, LADDER, BLADE, HOUSING, PIPE, COOLER, PLANT, BAGS, BIN, HATCH, TABLE] = Array.from({ length: 19 }, (_, i) => i);
import { pane, threes, trimOf, wallColour } from './walls-same.js';
export const SHOP = 17;   // numbers for each wall with shops, for shops.js: where its end is, x and y; the way along it, x and y; length; top of the shops; height; face and seed as in facade.js; kind; colour; metres to the curb; 1 under a sidewalk shed; which units have room for an awning, a bit each; 1 with tables outside
export const ROW = 10;   // numbers for each thing: kind, x, y, height, angle, depth, height and width to stretch it to, a number of its own, colour
const NET = 25, W = 14, { floor, max, min, hypot, fround: f32 } = Math, fract = v => v - floor(v);

/** hash() of city.js, rounded as a graphics card does. */
export function hash(x, y, z) {
  const k = f32(.1031), m = f32(31.32), p = v => f32(fract(f32(f32(v) * k))); let a = p(x), b = p(y), c = p(z);
  const d = f32(f32(f32(a * f32(c + m)) + f32(b * f32(b + m))) + f32(c * f32(a + m))); a = f32(a + d); b = f32(b + d); c = f32(c + d); return fract(f32(f32(a + b) * c));
}
const chance = (x, y) => fract(Math.sin(x * 12.9898 + y * 78.233) * 43758.5453);

const kept = new Map();
/** Remember the walls of a square, so that its fronts need no second look at the building file. */
export function keep(cell, walls) { kept.delete(cell); kept.set(cell, walls); if (kept.size > 12) kept.delete(kept.keys().next().value); }

/** Pieces of line in a grid, to look up what is near. */
class Net {
  constructor() { this.at = new Map(); this.lines = []; }
  add(a, b, c, d) { const i = this.lines.length, n = Math.ceil(hypot(c - a, d - b) / 8); this.lines.push(a, b, c, d); let last = null; for (let q = 0; q <= n; q++) { const k = floor((a + (c - a) * q / n) / NET) * 1000 + floor((b + (d - b) * q / n) / NET); if (k === last) continue; last = k; let l = this.at.get(k); if (!l) this.at.set(k, l = []); l.push(i); } }
  /** How far it is from (x, y) in the direction (u, v) to the first line, up to `far` metres. */
  hit(x, y, u, v, far) {
    let best = far; const seen = new Set(), L = this.lines;
    for (let s = 0; s <= far + 8; s += 8) { const l = this.at.get(floor((x + u * min(s, far)) / NET) * 1000 + floor((y + v * min(s, far)) / NET)); if (!l || seen.has(l)) continue; seen.add(l);
      for (const i of l) { const ex = L[i + 2] - L[i], ey = L[i + 3] - L[i + 1], over = u * ey - v * ex; if (Math.abs(over) < 1e-6) continue; const wx = L[i] - x, wy = L[i + 1] - y, t = (wx * ey - wy * ex) / over, w = (wx * v - wy * u) / over; if (t > 0 && t < best && w > -.01 && w < 1.01) best = t; } }
    return best;
  }
}

/** The curbs in a square's streets; street-shapes.js and tools/streets/pack.py describe the numbers. */
function curbs(b) {
  const net = new Net(); let at = 8; const number = () => { let v = 0, k = 1, c; do { c = b[at++]; v += (c & 127) * k; k *= 128; } while (c > 127); return v & 1 ? -(v + 1) / 2 : v / 2; };
  for (let t = 0; t < 16; t++) { const ox = t % 4 * 500, oy = floor(t / 4) * 500, cut = v => v === 0 || v === 5000;
    for (let n = number(); n > 0; n--) { const kind = number(); number(); for (let r = number(); r > 0; r--) { const p = []; let x = 0, y = 0; for (let c = number(); c > 0; c--) { x += number(); y += number(); p.push(x, y); } if (kind) continue;
      for (let i = 0, m = p.length; i < m; i += 2) { const a = p[i], c = p[i + 1], d = p[(i + 2) % m], e = p[(i + 3) % m]; if (a === d && cut(a) || c === e && cut(c)) continue; net.add(a / 10 + ox, c / 10 + oy, d / 10 + ox, e / 10 + oy); } } } }
  return net;
}

// As in facade.js.
const GRID = [[2.7, 3.1], [2.05, 3.4], [2.3, 3.7], [1.6, 3.9], [3.7, 2.85], [3.3, 2.9], [4.6, 4.4], [1.75, 4.1], [2.9, 3.2]], CLOTH = [[.03, .10, .06], [.20, .02, .03], [.02, .035, .10], [.025, .025, .028], [.36, .03, .02], [.03, .12, .09], [.16, .07, .03], [.30, .28, .24]], IRON = [[.012, .012, .013], [.012, .012, .013], [.02, .035, .025], [.05, .02, .015]];
const pack = c => c.reduce((s, v, i) => s + Math.round(255 * min(1, max(0, v)) ** (1 / 2.2)) * 256 ** i, 0);   // a linear colour as one number

/** Everything a wall's drawing depends on, worked out as facade() does. Distances along a wall run from its end to its start, as measure() has them. */
export function wallOf(w, i) {
  const [x0, y0, x1, y1, high, kind, byte, flag, sx, sy, r, g, b, id] = w.subarray(i, i + W), long = hypot(x1 - x0, y1 - y0), tx = (x0 - x1) / long, ty = (y0 - y1) / long, seed = byte / 255, k = min(8, kind), nx = -ty, ny = tx;
  // The way out of the building is to the right of the wall's direction, so (-ty, tx) of the direction back.
  const face = floor(f32(f32((x1 - sx) * nx + (y1 + sy) * ny) / 7) + .3) + seed * 57 + .5, shops = flag > 200; let cx = GRID[k][0] * (.93 + .14 * seed), cy = GRID[k][1] * (.93 + .14 * seed);
  const half = floor(high * 2 + .5) / 2, tall = half + .13, foot = shops ? max(2.6, min(4.6, high - .1)) : k === 1 && tall > 8 ? 2.2 : 0, bays = max(floor(long / cx + .5), long >= (k === 3 || k === 8 ? 0 : .42 * cx) ? 1 : 0), n = bays > 2.5 && threes(k, seed) ? max(1, floor(bays / 3 + .5)) * 3 : bays; cx = long / max(1, n); const line = k === 3 || k === 8 ? .4 : .9, room = high - foot - line; if (tall < 40 && room > cy * .6) cy = room / max(1, floor((half - foot - line) / cy + .5));
  const lin = [r, g, b].map(v => (v / 255) ** 2.2), grey = lin[0] * .3 + lin[1] * .59 + lin[2] * .11, wall = wallColour(k, seed, lin);
  return { x: x1, y: y1, tx, ty, nx, ny, turn: Math.atan2(ny, nx), long, high, k, kind, seed, face, shops, cx, cy, foot, n, tall, last: floor((tall < 40 ? room : half - foot - line) / cy + .02), wall, trim: trimOf(k, seed, lin, wall), lin, grey, own: fract(seed * 7.31), own3: fract(seed * 29.3), id, flag, at: s => [x1 + tx * s, y1 + ty * s] };
}

/** What is on the fronts of one square. `make` builds the square if its walls are no longer known; `ground` are the unpacked bytes of its streets; `real` is site/data/fronts.json. */
export async function places(cell, make, ground, real) {
  if (!kept.has(cell)) await make(); const w = kept.get(cell) || new Float32Array(0), roads = ground ? curbs(ground) : new Net(), solid = new Net(), out = [], trade = []; for (let i = 0; i < w.length; i += W) solid.add(w[i], w[i + 1], w[i + 2], w[i + 3]);
  const pairs = (text, size) => { if (!text) return []; const v = bytes(text), a = new Uint16Array(v.buffer), l = []; for (let q = 0; q < a.length; q += size) l.push([a[q] / 65535 * 2400 - 200, a[q + 1] / 65535 * 2400 - 200, a[q + 2]]); return l; };
  const near = new Map(), key = (x, y) => floor(x / 4) * 1000 + floor(y / 4); for (const [x, y] of pairs(real?.sheds?.[cell], 2)) { const k = key(x, y); near.set(k, [...near.get(k) || [], x, y]); }
  const shedded = (x, y) => { for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { const l = near.get(key(x + a * 4, y + b * 4)); if (l) for (let q = 0; q < l.length; q += 2) if (hypot(l[q] - x, l[q + 1] - y) < .5) return true; } return false; };
  const cafes = pairs(real?.cafes?.[cell], 3), tables = new Map(); for (const [x, y, many] of cafes) tables.set(key(x, y), [...tables.get(key(x, y)) || [], [x, y, many]]);
  for (let i = 0; i < w.length; i += W) if (w[i + 7] > 100) { const v = wallOf(w, i); if (v.long > 1.6 && v.high > 2.6 && v.kind < 8.5) front(v); }
  return { list: new Float32Array(out), shops: new Float32Array(trade) };

  function front(v) {
    const { long, k, n, cx, cy, foot, high, shops, face, own, own3, seed, turn } = v, add = (kind, along, off, up, turned, sx, sy, sz, seed, colour) => { const [x, y] = v.at(along); out.push(kind, x + v.nx * off, y + v.ny * off, up, turn + turned, sx, sy, sz, floor(seed * 255.99), typeof colour === 'number' ? colour : pack(colour)); };
    const luck = q => chance(v.x * 1.7 + q * 9.1, v.y + v.long + q * 3.7), clear = (a, b, deep, from = .15) => { for (const s of b - a > 1.4 ? [a, (a + b) / 2, b] : [a, b]) { const [x, y] = v.at(s); if (solid.hit(x + v.nx * from, y + v.ny * from, v.nx, v.ny, deep) < deep) return false; } const [x, y] = v.at(a); return solid.hit(x + v.nx * (deep + from) * .5, y + v.ny * (deep + from) * .5, v.tx, v.ty, b - a) >= b - a && solid.hit(x + v.nx * deep, y + v.ny * deep, v.tx, v.ty, b - a) >= b - a; };   // nothing of a house in the way
    const curb = s => { const [x, y] = v.at(s); return roads.hit(x, y, v.nx, v.ny, 16); }, C = curb(long / 2), street = C < 16, [mx, my] = v.at(long / 2), shed = high > 5 && street && shedded(mx, my), iron = IRON[floor(luck(1) * 4)], stone = v.wall.map(c => c * .95);
    const busy = [];   // stretches of the ground floor that are taken

    if (shed) {   // bays of about 2.4 m, out to just before the curb
      const deep = min(C - .55, 4.6), bays = max(1, Math.round(long / 2.44)), wide = long / bays, tone = own < .72 ? [.012, .085, .045] : own < .92 ? [.02, .07, .20] : [.38, .37, .34];
      if (deep > 1.5) for (let q = 0; q < bays; q++) { const s = (q + .5) * wide; if (curb(s) > deep + .2 && clear(s - wide * .45, s + wide * .45, deep)) add(SHED, s, .06, 0, 0, deep, 1, wide, (q % 2 ? .51 : .01) + (q ? 0 : .25) + (q === bays - 1 ? .125 : 0), tone); }
    }

    // Row houses: a stoop up to the parlour floor, and the sunken yard beside it behind an iron fence.
    if (k === 1 && !shops && n > .5) {
      const last = own >= .5, s = ((last ? n - 1 : 0) + .5) * cx, room = min(curb(s), 9);
      if (foot > 0 && !shed && long > 3.4) {
        const deep = min(3.7, room - 1.9), masonry = v.grey < .42 && own3 < .45, bits = (masonry ? 1 / 256 : 0) + luck(3) * .99, tone = (m => m)(v.lin[1] / max(v.lin[0], .001) < .6 ? stone.map(c => (c + (stone[0] + stone[1] + stone[2]) / 3 * .7) / 1.7) : stone); let out_ = 0;
        if (deep >= 2.45 && clear(s - .95, s + .95, deep)) { add(STOOP, s, 0, 0, 0, deep, foot, 1, masonry ? .2 + luck(3) * .2 : .6 + luck(3) * .2, tone); out_ = deep; busy.push([s - 1, s + 1]); }
        else if (room > 2.9 && long > 5.1 && clear(last ? s - 3.9 : s - .95, last ? s + .95 : s + 3.9, 1.3)) { add(SIDE, s, 0, 0, 0, 1.25, foot, last ? -1 : 1, luck(3), tone); out_ = 1.25; busy.push([last ? s - 3.9 : s - 1, last ? s + 1 : s + 3.9]); }
        if (out_ && own3 > .3 && min(2.75, cy * .84) > 2.5) add(HOOD, s, 0, foot + min(2.75, cy * .84) + .13, 0, 1, 1, 1, luck(4), stone.map(c => c * 1.04));
        const yard = min(1.55, room - 2.1); if (out_ > 2 && yard > .8 && luck(5) < .9) {
          const from = last ? .06 : s + 1.02, to = last ? s - 1.02 : long - .06, parts = max(1, Math.round((to - from) / 1.25)), wide = (to - from) / parts; if (to - from > .9 && clear(from, to, yard + .05)) {
            for (let q = 0; q < parts; q++) add(FENCE, from + (q + .5) * wide, yard, 0, 0, 1, 1, wide, q % 3 ? .2 : .7, iron); add(FENCE, last ? from : to, yard / 2, 0, Math.PI / 2, 1, 1, yard, .7, iron);
            const many = floor(luck(7) * 3.6), side = last ? 1 : -1; for (let q = 0; q < many; q++) add(BIN, (last ? to - .45 : from + .45) - side * q * .68, .42 + luck(q + 30) * .1, 0, (luck(q + 8) - .5) * .3, 1, 1, 1, luck(q + 11), [.05, .055, .06]);
            if (luck(12) < .6) for (let q = 0; q < 2; q++) add(PLANT, (last ? from + .45 : to - .45) + side * q * .9, yard - .42, 0, luck(q + 13) * 6, .8 + .4 * luck(q + 15), .8 + .5 * luck(q + 17), 1, luck(q + 19), [.30, .12, .06]);
          }
        }
      } else if (!foot && room > 1.8 && clear(s - .7, s + .7, .8)) { add(STEP, s, 0, 0, 0, 1, 1, 1, luck(3), stone); busy.push([s - .8, s + .8]); }
    }
    if (k === 5 && !shops && n > .5) { const s = ((own < .5 ? 0 : n - 1) + .5) * cx; if (clear(s - .7, s + .7, .9) && long > 3) { add(STEP, s, 0, 0, 0, 1, 1, 1, luck(3), luck(2) < .5 ? [.33, .32, .30] : [.22, .10, .07]); if (luck(4) < .5) add(HOOD, s, 0, 2.72, 0, 1.6, 1, 1, luck(5), [.70, .70, .68]); if (luck(7) < .35 && long > 6) for (let q = 0; q < 2; q++) { const at = own < .5 ? long - .5 - q * .68 : .5 + q * .68; add(BIN, at, .4, 0, (luck(q + 8) - .5) * .2, 1, 1, 1, luck(q + 11), [.05, .055, .06]); } } }

    // A lobby in the middle: on some a canopy, out to the curb where there is a doorman.
    const lobby = !shops && long > 8 && k !== 3 && k !== 1 && k < 5, mid = long / 2;
    if (lobby) {
      busy.push([mid - 1.5, mid + 1.5]); if (hash(face, 3, 77) < .5 && !shed && C > 2.2) { const deep = high > 24 && C < 8 ? min(C - .7, 6) : min(2.4, C - .7); if (clear(mid - 1.3, mid + 1.3, deep)) add(CANOPY, mid, 0, 0, 0, deep, 1, 1, deep > 2.5 ? .2 : .7, CLOTH[floor(fract(face * .173) * 6)]); }
      if (luck(20) < .45 && C > 3) for (const d of [-1, 1]) add(PLANT, mid + d * 1.95, .45, 0, luck(21) * 6, 1.15, 1.25, 1, luck(22), luck(23) < .5 ? [.05, .05, .055] : [.30, .29, .27]);
    }

    if (shops) {
      const units = max(1, floor(long / 5.6 + .5)), unit = long / units, top = foot - 1.24;
      let free = 0; for (let q = 0; q < min(units, 24); q++) if (!shed && clear(q * unit + .1, (q + 1) * unit - .1, 1.05)) free += 2 ** q;   // where an awning has room
      trade.push(v.x, v.y, v.tx, v.ty, long, foot, high, face, seed, k, ...v.wall, C, shed ? 1 : 0, free, (tables.get(key(mx, my)) || []).length ? 1 : 0);
      for (let q = 0; q < units; q++) {
        const from = q * unit, fold = hash(q, face, 17), a = hash(q, face, 11), R = unit - .24, door = a < .4 ? .36 : a < .75 ? R - 1.17 : unit * .5 - .525; busy.push([from + door - .25, from + door + 1.3]);
        const covered = fold < .34 && top > 2.7; if (covered && !shed && unit > 1.5 && clear(from + .1, from + unit - .1, 1.05)) add(AWNING, from + unit / 2, 0, top + .06, 0, 1, 1, unit - .2, fract(fold * 97) < .4 ? .2 : .7, CLOTH[floor(fold * 23.5)]);
        if (C > 3.4 && C < 16 && luck(q + 80) < .3) add(HATCH, from + (door > unit / 2 ? 1.3 : unit - 1.3), .95, 0, 0, 1, 1, 1, luck(q + 81), [.24, .25, .25]);
      }
      if (units > 1 && !shed && C > 3.4 && luck(90) < .25) { const s = .5; if (!busy.some(([a, b]) => s > a - .4 && s < b + .4)) add(PLANT, s, .42, 0, luck(91) * 6, 1, 1.2, 1, luck(92), [.05, .05, .055]); }
    }
    for (const [x, y, many] of [-1, 0, 1].flatMap(a => [-1, 0, 1].flatMap(b => tables.get(key(mx + a * 4, my + b * 4)) || []))) {   // a cafe's tables, along its own wall
      if (hypot(x - mx, y - my) > .5 || shed) continue; const deep = min(1.5, C - 2.5); if (deep < .85) continue; for (let q = 0, s = .95, put = 0; s < long - .7 && put < many; q++, s += 1.55) if (!busy.some(([a, b]) => s > a - .75 && s < b + .75) && clear(s - .7, s + .7, 1)) { add(TABLE, s, .55, 0, 0, 1, 1, 1, luck(q + 100), luck(200) < .5 ? [.30, .12, .05] : [.04, .05, .05]); put++; }
    }

    // Hoses connect at a red or brass pipe beside the door.
    if (high > 17 && k !== 5 && luck(24) < .7) { const s = long > 6 ? min(long - .5, mid + 3.1) : .4; if (!busy.some(([a, b]) => s > a - .2 && s < b + .2)) add(PIPE, s, 0, 0, 0, 1, 1, 1, luck(25), luck(26) < .5 ? [.42, .02, .015] : [.50, .33, .10]); }

    // Fire escapes hang where facade.js draws them: over two bays of every five.
    if ((k === 0 || k === 1) && v.tall > 12.5 && v.tall < 25 && seed > .3 && hash(face, f32(seed), 7) < (k === 1 ? .16 : .55)) for (let g = 1; g < n - .6; g += 5) {
      const wide = min(2, n - g) * cx, s = (g * cx) + wide / 2, tone = luck(27) < .7 ? [.018, .018, .02] : luck(27) < .85 ? [.05, .012, .01] : [.10, .10, .095]; if (wide < 2.4 || !clear(s - wide / 2, s + wide / 2, 1)) continue; let first = true;
      for (let y = 0; y < v.last; y++) { const up = foot + (y + .12) * cy; if (up < 4.6 || up + 1.1 > high - 1.2) continue; const top = up + cy + 1.1 > high - 1.2; add(ESCAPE, s, .04, up, 0, 1, cy, y % 2 ? -wide : wide, top ? .7 : .2, tone); if (first && !shops) { first = false; add(LADDER, s + (y % 2 ? 1 : -1) * (wide / 2 - .45), .04, up, 0, 1, 1, 1, .5, tone); } }
    }
    // Air conditioners in the windows, those facade.js draws.
    if (k === 0 || k === 4 && own > .4) { for (let y = shops ? 0 : 1; y < min(v.last, 9); y++) for (let x = 0; x < n; x++) if (hash(x, y, face + 41) < .11) { const p = pane(k, x, n, v.tall, seed); if ((p[1] - p[0]) * cx > .8) add(COOLER, (x + (p[0] + p[1]) / 2) * cx, -.22, foot + (y + p[2]) * cy + .02, 0, 1, 1, 1, hash(x, y, 5), [.40, .40, .37]); } }

    // Rubbish waits at the curb: bags in front of large buildings and shops. Small houses have bins, above.
    if (C > 2.6 && C < 9 && high > 8 && long > 5 && k !== 1 && k !== 5 && luck(28) < .30) { const s = long * (luck(29) < .5 ? .22 : .78); if (Math.abs(curb(s) - C) < .3 && (!lobby || Math.abs(s - mid) > 2.2)) for (let q = 0, many = 1 + floor(luck(31) * 2.6); q < many; q++) if (s + q * 1.5 < long - .5) add(BAGS, s + q * 1.5, C - (shed ? .75 : .95), 0, luck(q + 32) * 6.28, .85 + luck(q + 33) * .4, .8 + .5 * luck(q + 34), .85 + luck(q + 35) * .4, luck(q + 36), luck(37) < .8 ? [.012, .012, .014] : [.10, .19, .36]); }
  }
}
