// Relief on the walls of the drawn buildings, near the camera: what really stands out of a wall. Runs in city-worker.js; relief.js draws it.
//
// From the street the buildings of tools/icons are flat faces whose windows, sills and ledges are painted by styled() in icons.js. Here the same rows of the table of wall patterns are read once more
// and turned into shapes: piers that stand before the glass, sills, lintels and hoods of windows, cornices with their brackets, courses of stone, bands between ribbon windows, the fins of
// metal fronts and balconies with their rails. Everything sits where styled() paints its flat version, so this file repeats its sums. Fire escapes are places for fronts.js, which has the shape.
// All of it is made up from the pattern of the wall: no sill or bracket here was looked up. The 35 famous buildings have a relief of their own (famous*.js) and get none of this.
//
// A corner is written as a place on the wall, how far it stands out (`out`, metres) and the way out of the wall (`dir`); relief.js moves it out softly as the camera comes near, so nothing jumps.
// Faces use the wall's own material: their style is the wall's row, drawn without windows, or one of a few rows added while the map runs (`rows`: stone trim, slabs, rails), see Relief.rows.
import { together } from './wall-styles.js';
import { FAMOUS } from './famous-list.js';
import { ESCAPE, LADDER } from './front-places.js';
import { pack } from './rowhouses.js';
import { ROOM } from './relief-room.js';

export const REACH = 80, FINE = 30, CELL = 2000;   // metres: how far from the camera pieces are made, and the small ones; the side of a square of fronts.js
const { floor, ceil, round, min, max, abs, hypot, sqrt, atan2, PI, fround: f32 } = Math, fract = v => v - floor(v), clamp = (v, a, b) => min(b, max(a, v)), TONE = 225;
const way = (x, z) => round(atan2(z, x) / PI * 128 + 256) & 255;

/** Lists that grow in large steps. */
class Lists {
  constructor() { this.n = 0; this.t = 0; this.room(4096); }
  room(n) { const grow = (a, size, List) => { const b = new List(n * size); if (a) b.set(a.subarray(0, this.n * size)); return b; }; this.plane = grow(this.plane, 3, Float32Array); this.out = grow(this.out, 1, Float32Array); this.dir = grow(this.dir, 2, Int8Array); this.rank = grow(this.rank, 1, Uint8Array); this.wall = grow(this.wall, 4, Uint8Array); this.look = grow(this.look, 4, Uint8Array); this.spot = grow(this.spot, 2, Float32Array); const i = new Uint32Array(n * 2); if (this.index) i.set(this.index.subarray(0, this.t)); this.index = i; this.size = n; }
  done() { const { n, t } = this; return { plane: this.plane.slice(0, n * 3), out: this.out.slice(0, n), dir: this.dir.slice(0, n * 2), rank: this.rank.slice(0, n), wall: this.wall.slice(0, n * 4), look: this.look.slice(0, n * 4), spot: this.spot.slice(0, n * 2), index: this.index.slice(0, t) }; }
}

/** One wall, as styled() sees it. Places on it are (u, y): metres along it from `spot`, as the shader counts them when one looks at the wall from outside, and metres up. */
class Wall {
  constructor(L, id, style, c, n, peak, sx, sz, fit, by, flip) {
    let nx = 0, nz = 0; for (let i = 0; i < n; i++) { const j = (i + 1) % n, a = c[i * 3] - c[j * 3], b = c[i * 3 + 1] - c[j * 3 + 1], d = c[i * 3 + 2] - c[j * 3 + 2]; nx += b * (c[i * 3 + 2] + c[j * 3 + 2]); nz += a * (c[i * 3 + 1] + c[j * 3 + 1]); } const l = (hypot(nx, nz) || 1) * (flip ? -1 : 1); nx /= l; nz /= l;
    Object.assign(this, { L, id, style, peak, sx, sz, nx, nz, tx: -nz, tz: nx, fit, by, bytes: [floor(fit * 64), min(63, round((fit * 64 - floor(fit * 64)) * 64)) * 4 + by, way(nx, nz), 160] }); this.w0 = (c[0] - sx) * nx + (c[2] - sz) * nz;
    // The shader counts along the direction as it is stored, in 256 steps, and `spot` may lie 30 m behind the wall: the painted windows then stand up to 40 cm to one side of where the true direction has them. So u is the shader's count, and along() says how far that is really.
    const a = way(nx, nz) * PI / 128, qx = -Math.sin(a), qz = Math.cos(a); this.scale = qx * -nz + qz * nx || 1; this.shift = (qx * nx + qz * nz) * this.w0; const count = (x, z) => ((x - sx) * -nz + (z - sz) * nx) * this.scale + this.shift; this.count = count;
    const p = this.poly = new Float64Array(n * 2); let ua = 1e9, ub = -1e9, ya = 1e9, yb = -1e9; for (let i = 0; i < n; i++) { const u = p[i * 2] = count(c[i * 3], c[i * 3 + 2]), y = p[i * 2 + 1] = c[i * 3 + 1]; ua = min(ua, u); ub = max(ub, u); ya = min(ya, y); yb = max(yb, y); } Object.assign(this, { ua, ub, ya, yb });
    this.dirX = round(nx * 127); this.dirZ = round(nz * 127); this.stone = 0; this.low = -1e9;
  }
  /** Is (u, y) on the wall? */
  has(u, y) { const p = this.poly, n = p.length; let odd = false; for (let i = 0, j = n - 2; i < n; j = i, i += 2) if ((p[i + 1] > y) !== (p[j + 1] > y) && u < p[i] + (p[j] - p[i]) * (y - p[i + 1]) / (p[j + 1] - p[i + 1])) odd = !odd; return odd; }
  holds(u0, u1, y0, y1) { return this.has(u0, y0) && this.has(u1, y0) && this.has(u0, y1) && this.has(u1, y1) && this.has((u0 + u1) / 2, (y0 + y1) / 2); }
  /** The stretch of the wall at the height y0 to y1, if it is one piece there. */
  across(y0, y1) { let a = -1e9, b = 1e9; for (const y of [y0, (y0 + y1) / 2, y1]) { const p = this.poly, n = p.length, x = []; for (let i = 0, j = n - 2; i < n; j = i, i += 2) if ((p[i + 1] > y) !== (p[j + 1] > y)) x.push(p[i] + (p[j] - p[i]) * (y - p[i + 1]) / (p[j + 1] - p[i + 1])); if (x.length !== 2) return null; a = max(a, min(x[0], x[1])); b = min(b, max(x[0], x[1])); } return b - a > .3 ? [a, b] : null; }
  /** From where to where the wall goes up between u0 and u1, if it is one piece there. */
  up(u0, u1) { let a = -1e9, b = 1e9; for (const u of [u0, (u0 + u1) / 2, u1]) { const p = this.poly, n = p.length, y = []; for (let i = 0, j = n - 2; i < n; j = i, i += 2) if ((p[i] > u) !== (p[j] > u)) y.push(p[i + 1] + (p[j + 1] - p[i + 1]) * (u - p[i]) / (p[j] - p[i])); if (y.length !== 2) return null; a = max(a, min(y[0], y[1])); b = min(b, max(y[0], y[1])); } return b - a > .5 ? [a, b] : null; }
  along(u) { return (u - this.shift) / this.scale; }
  /** A corner: on the wall at (u, y), `o` metres out. */
  corner(u, y, o, row, bytes, rank, tone, below) {
    const L = this.L; if (L.n === L.size) L.room(L.size * 2); const k = L.n++, b = clamp(round((below ?? (bytes === this.bytes ? this.peak - y : max(2, this.peak - y))) / 2), 0, 255);   // a face with the wall's pattern must also know how far below the top of the wall it is, for the ledge painted there
    const s = this.along(u); L.plane[k * 3] = this.sx + this.tx * s + this.nx * this.w0; L.plane[k * 3 + 1] = y; L.plane[k * 3 + 2] = this.sz + this.tz * s + this.nz * this.w0; L.out[k] = o; L.dir[k * 2] = this.dirX; L.dir[k * 2 + 1] = this.dirZ; L.rank[k] = rank;
    L.wall.set(bytes, k * 4); L.look[k * 4] = tone; L.look[k * 4 + 1] = b; L.look[k * 4 + 2] = row & 255; L.look[k * 4 + 3] = row >> 8; L.spot[k * 2] = this.sx; L.spot[k * 2 + 1] = this.sz; return k;
  }
  /** Four corners (u, y, out) against the clock seen from outside. `side` 0: it wears the wall's pattern, if `row` is the wall's; all others are plain. The sides of a block get the light of the wall itself and a darker tone,
   * as the sides of windows are painted: lit by the sun as they stand, they would shine without the shadow that belongs beside them. `tone` may be four numbers, one for each corner. */
  quad(a, b, c, d, row, side = 0, rank = 0, tone = TONE, below) {
      // the graphics card takes the stored direction, with the sign of what it measures: a side that stood square to it would flicker between light and dark, so it leans a little towards its own side
    const L = this.L, lean = side === 1 || side === -1 ? side * .22 : 0, bytes = side === 0 && row === this.id ? this.bytes : [0, 0, way(this.nx + this.tx * lean, this.nz + this.tz * lean), 160], t = tone.length ? tone : [tone, tone, tone, tone]; if (L.t + 6 > L.index.length) { const i = new Uint32Array(L.index.length * 2); i.set(L.index); L.index = i; }
    const k = this.corner(...a, row, bytes, rank, t[0], below); this.corner(...b, row, bytes, rank, t[1], below); this.corner(...c, row, bytes, rank, t[2], below); this.corner(...d, row, bytes, rank, t[3], below); L.index.set([k, k + 1, k + 2, k, k + 2, k + 3], L.t); L.t += 6;
  }
  /** The soft shade under something that stands out, on the wall from y down by `deep` metres: the wall's own pattern once more, darker at the top. */
  shade(u0, u1, y, deep, dark = .6, rank = 0) { const d = round(TONE * dark); this.quad([u0, y - deep, .03], [u1, y - deep, .03], [u1, y, .03], [u0, y, .03], this.id, 0, rank, [TONE, TONE, d, d]); }
  /** A block on the wall from o0 to o1 metres out. `sides`: f front, l and r its ends, t top, b bottom. `face` is the row of its front, `row` that of the rest. */
  box(u0, u1, y0, y1, o0, o1, row, sides = 'flrtb', rank = 0, face = row, tone = TONE, below) {
    for (const s of sides) {
      if (s === 'f') this.quad([u0, y0, o1], [u1, y0, o1], [u1, y1, o1], [u0, y1, o1], face, face === this.id ? 0 : 3, rank, tone, below);
      else if (s === 'l') this.quad([u0, y0, o0], [u0, y0, o1], [u0, y1, o1], [u0, y1, o0], row, -1, rank, round(tone * .74), below); else if (s === 'r') this.quad([u1, y0, o1], [u1, y0, o0], [u1, y1, o0], [u1, y1, o1], row, 1, rank, round(tone * .74), below);
      else if (s === 't') this.quad([u0, y1, o1], [u1, y1, o1], [u1, y1, o0], [u0, y1, o0], row, 2, rank, min(255, tone + 14), below); else this.quad([u0, y0, o0], [u1, y0, o0], [u1, y0, o1], [u0, y0, o1], row, 2, rank, round(tone * .62), below);
    }
  }
  /** The row for plain faces at this height: where styled() turns the lowest floors of a brick house into pale stone, that stone. */
  plain(y) { return y < this.low ? this.stone : this.id; }
}

export class Reliefs {
  /** `list`, `v`, `styles`, `base` as in icons() of city-worker.js; `scatter` and `wholly` are its helpers. */
  constructor(list, v, styles, base, scatter, wholly, spare = ROOM - 16) {
    Object.assign(this, { list, v, styles, scatter, wholly, spare }); this.first = base?.first ?? 1e9; const n = list.length, at = this.at = new Uint32Array(n + 1), box = this.box = new Float32Array(n * 5), famous = new Set(FAMOUS.map(f => f.name)); this.skip = new Uint8Array(n); this.own = new Map(); this.sides = new Map(); this.rows = []; this.added = new Map(); this.cost = new Map(); let a = 0, most = 0;
    for (let i = 0; i < n; i++) { const [name, ox, oy, , faces] = list[i]; at[i] = a; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, top = 0; most = max(most, faces); for (let f = 0; f < faces; f++) { const c = v[a + 1]; for (let q = a + 2, e = q + c * 3; q < e; q += 3) { const x = v[q], y = v[q + 1], z = v[q + 2]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z > top) top = z; } a += 2 + c * 3; } box.set([ox + x0 / 20, oy + y0 / 20, ox + x1 / 20, oy + y1 / 20, top / 20], i * 5); this.skip[i] = famous.has(name) ? 1 : 0; } at[n] = a; this.whole = new Int32Array(most);
  }
  /** The buildings with a wall within `reach` metres of the eye (x, y on the map, h up), nearest first: [number, metres]. */
  near(x, y, h, reach) { const b = this.box, out = []; for (let i = 0, n = this.list.length; i < n; i++) { if (this.skip[i]) continue; const q = i * 5, d = hypot(max(b[q] - x, 0, x - b[q + 2]), max(b[q + 1] - y, 0, y - b[q + 3]), max(0, h - b[q + 4])); if (d < reach) out.push([i, d]); } return out.sort((a, b) => a[1] - b[1]); }
  /** A row of the table for something that is not the wall itself; the same colour gets the same row. Returns the wall's own row when the room is used up. */
  row(from, rgb, shine = 0) {   // -9 where a wall says how often a thick pier comes: a piece of trim, not a bare wall towards the neighbours, which styled() gives another brick
    const c = rgb.map(v => round(clamp(v, .004, .9) * 96) / 96), k = c.join() + (shine > .3 ? shine : ''); let id = this.added.get(k); if (id !== undefined) return id; if (this.added.size >= this.spare) return from;
    const s = this.styles[from].slice(0, 24); s[2] = 3; s[3] = -9; s[8] = c[0]; s[9] = c[1]; s[10] = c[2]; s[11] = shine; s[12] = c[0]; s[13] = c[1]; s[14] = c[2]; s[23] = 0; id = this.styles.length + this.added.size; this.added.set(k, id); this.rows.push([id, s]); return id;
  }
  /** Which side of each upright face of a building is the outside: their corners do not always go round the same way. Above a place outside there is no roof, or a ledge with its underside. */
  outside(i) {
    let known = this.sides.get(i); if (known) return known; const { v, list } = this, faces = list[i][4]; known = new Int8Array(faces); const level = [], walls = []; let a = this.at[i];
    for (let f = 0; f < faces; f++) { const n = v[a + 1], q = a + 2; let nx = 0, ny = 0, nz = 0, cx = 0, cy = 0, cz = 0; for (let k = 0; k < n; k++) { const p = q + k * 3, r = q + (k + 1) % n * 3, x = v[p], y = v[p + 1], z = v[p + 2], X = v[r], Y = v[r + 1], Z = v[r + 2]; nx += (y - Y) * (z + Z); ny += (z - Z) * (x + X); nz += (x - X) * (y + Y); cx += x; cy += y; cz += z; } const size = hypot(nx, ny, nz) || 1;
      if (abs(nz) > .3 * size) level.push([q, n, nx / nz, ny / nz, cx / n, cy / n, cz / n]); else if (abs(nz) < .1 * size && v[a]) { let lo = 1e9, hi = -1e9; for (let k = 0; k < n; k++) { const z = v[q + k * 3 + 2]; lo = min(lo, z); hi = max(hi, z); } walls.push([f, cx / n, cy / n, (lo + hi) / 2, nx / size, ny / size]); } a += 2 + n * 3; }
    const over = (x, y, z) => { let c = 0; for (const [q, n, sx, sy, mx, my, mz] of level) { if (mz - sx * (x - mx) - sy * (y - my) <= z) continue; let odd = false; for (let k = 0, j = n - 1; k < n; j = k++) { const px = v[q + k * 3], py = v[q + k * 3 + 1], qx = v[q + j * 3], qy = v[q + j * 3 + 1]; if ((py > y) !== (qy > y) && x < px + (qx - px) * (y - py) / (qy - py)) odd = !odd; } if (odd) c++; } return c; };
    for (const [f, x, y, z, nx, ny] of walls) { const out = over(x + nx * 6, y + ny * 6, z), back = over(x - nx * 6, y - ny * 6, z); known[f] = back < out ? -1 : 1; }   // 30 cm to either side, in steps of 5 cm
    this.sides.set(i, known); if (this.sides.size > 400) this.sides.delete(this.sides.keys().next().value); return known;
  }
  /** Calls `each` with a Wall for every upright face of building i that has a pattern, and what icons() works out for it. */
  walls(i, L, each) {
    const { v, list, styles, first } = this, [, ox, oy, , faces] = list[i], whim = (this.scatter(round(ox), round(oy)) % 1 + 1) % 1, side = this.outside(i), whole = this.whole, F = []; let at = this.at[i]; this.wholly(v, at, faces, styles, whole);
    for (let f = 0; f < faces; f++) {
      const id = v[at++], n = v[at++], m = n * 3, style = styles[id]; let nx = 0, ny = 0, nz = 0, least = 1e9, most = -1e9, peak = 0; F.length = m;
      for (let k = 0; k < m; k += 3, at += 3) { F[k] = ox + v[at] / 20; const h = F[k + 1] = v[at + 2] / 20; F[k + 2] = -oy - v[at + 1] / 20; if (h > peak) peak = h; } if (whole[f]) peak = whole[f] / 20; if (!id || id >= first || !side[f] || !style) continue;
      for (let k = 0; k < m; k += 3) { const j = (k + 3) % m, x = F[k], y = F[k + 1], z = F[k + 2], X = F[j], Y = F[j + 1], Z = F[j + 2]; nx += (y - Y) * (z + Z); ny += (z - Z) * (x + X); nz += (x - X) * (y + Y); }
      let tx = -nz, tz = nx; const l = hypot(tx, tz) || 1, size = hypot(nx, ny, nz); tx /= l; tz /= l; for (let k = 0; k < m; k += 3) { const u = (F[k] - ox) * tx + (F[k + 2] + oy) * tz; if (u < least) least = u; if (u > most) most = u; }
      const bay = style[0], bays = max(1, round((most - least) / bay)); let fit = (most - least) / bays / bay, by = 0; if ((bays > 3 || style[3] < -2) && abs(ny) < .1 * size) { by = together(style, whim, most - least); if (by) { const g = by > 2 ? 4 : by + 1; fit = (most - least) / max(1, round((most - least) / bay / g)) / g / bay; } }
      if (fit < (style[19] > .5 ? .02 : .45)) fit = 0; fit = min(3.98, fit); fit = (floor(fit * 64) + min(63, round((fit * 64 - floor(fit * 64)) * 64)) / 64) / 64;   // as the graphics card gets it, in two bytes
      each(new Wall(L, id, style, F, n, peak, ox + tx * least, -oy + tz * least, fit, by, side[f] < 0), whim);
    }
  }
  /** What styled() calls old, plain and so on, and where the windows of a wall are. */
  read(w) {
    const s = w.style, [bay, floor_, kind0, every, x0, x1, bz, bw] = s, wall = s.slice(8, 12), sill = s.slice(12, 16), glass = s.slice(16, 20), deep = s[21], start = s[22], cx = bay * w.fit, cy = floor_, sx = (x1 - x0) * cx, sy = (bw - bz) * cy;
    const same = kind0 === 0 && abs(sill[0] - wall[0]) + abs(sill[1] - wall[1]) + abs(sill[2] - wall[2]) < .02, old = kind0 < 2 && wall[3] < .3 && deep > .05 && sx > .5 && sx < 3.4 && sy > .8 && sy < 3.3 && bw - bz < .72 && bw < .99, plain = old && same && (cy < 3.3 || abs(s[20] - .515) < .002);
    const dot = f32(f32(f32(f32(wall[0]) * f32(917.3)) + f32(f32(wall[1]) * f32(573.1))) + f32(f32(wall[2]) * f32(331.7))), own = fract(f32(f32(dot + f32(f32(bay) * f32(7.13))) + f32(f32(x0) * f32(31.7)))), bricks = wall[1] < wall[0] * .55;
    const punched = kind0 < 2 && wall[3] < .3 && bw - bz < .72 && bw < .99 && every !== -1 && sx < 3.4 && deep > .05;
    return { kind: kind0, every, x0, x1, bz, bw, wall, sill, glass, deep, start, cx, cy, sx, sy, same, old, plain, own, bricks, punched, masonry: wall[3] < .3 };
  }
  /** The windows side by side between two places on the wall, as [left, right, 1 for a small one] in metres: the sums of styled() for windows in groups. */
  columns(w, r, from, to) {
    const { cx, x0, x1 } = r, by = w.by, out = [], s = x1 - x0; if (!by) { for (let k = floor(from / cx) - 1; k * cx < to; k++) out.push([(k + x0) * cx, (k + x1) * cx, 0]); return out.filter(c => c[1] > from && c[0] < to); }
    const m = by + 1, t = min((r.every < -2.5 ? r.sill[3] : .34) / cx, (1 - s) * .5);
    for (let g = floor(from / cx / m) - 1; g * m * cx < to; g++) { const f = g * m, put = (a, b, small = 0) => out.push([(f + a) * cx, (f + b) * cx, small]);
      if (by === 3 && s > .5) { const small = s * .42; put(max(0, x0 - .1), min(1, x1 - .1)); put(1.87 - small, 1.87, 1); put(2.13, 2.13 + small, 1); put(3 + max(0, x0 + .1), 3 + min(1, x1 + .1)); }
      else if (by < 3) { const start = (m - m * s - (m - 1) * t) * .5; for (let i = 0; i < m; i++) put(start + i * (s + t), start + i * (s + t) + s); }
      else { const start = (2 - 2 * s - t) * .5; put(x0, x1); for (let i = 0; i < 2; i++) put(1 + start + i * (s + t), 1 + start + i * (s + t) + s); put(3 + x0, 3 + x1); } }
    return out.filter(c => c[1] > from && c[0] < to && c[1] - c[0] > .2).sort((a, b) => a[0] - b[0]);
  }
  /** The relief of building i around an eye at (x, y) of the map, h metres up: corners and triangles for relief.js, or null if it has none there. */
  build(i, x, y, h, reach = REACH, fine = FINE) {
    const L = new Lists(), ex = x, ez = -y, tall = this.box[i * 5 + 4];
    this.walls(i, L, w => {
      const eu = w.count(ex, ez), ew = (ex - w.sx) * w.nx + (ez - w.sz) * w.nz - w.w0; if (ew < -.5 || ew > reach) return;   // from behind nobody sees it
      const far = sqrt(reach * reach - ew * ew), ua = max(w.ua, eu - far), ub = min(w.ub, eu + far), ya = max(w.ya, h - far), yb = min(w.yb, h + far); if (ub - ua < .3 || yb - ya < .3) return;
      const r = this.read(w), { cx, cy, start, bz, bw, wall, own, masonry } = r, gap = (u, y_) => hypot(u - eu, y_ - h, ew), close = (u, y_) => gap(u, y_) < fine, lies = y_ => y_ > h ? 'b' : 't', windows = w.fit >= .01 && r.kind < 2;
      const trim = () => { let c = wall.slice(0, 3).map(v => min(v * 1.12 + .02, .8)); if (r.bricks) { const l = c[0] * .3 + c[1] * .59 + c[2] * .11; c = c.map((v, k) => v * .4 + l * [1.06, 1, .86][k] * 1.05 * .6); } c[1] = max(c[1], c[0] * .6); return this.row(w.id, c); };
      // Tall old houses: styled() turns two to four of the lowest floors into pale stone and lays a ledge over them and one under the last floors.
      const home = cy > 3.04, tallOld = r.punched && windows && w.peak > 24, low = start + cy * (2 + floor(fract(own * 7) * 3)), under = start + cy * (round((w.peak - start) / cy) - 1 - floor(fract(own * 11) * 2.99));
      if (tallOld && home && r.bricks && fract(own * 5) < .62) { w.low = low; w.stone = this.row(w.id, [.40, .365, .31].map(v => v * (.85 + .3 * own))); }
      const oldFront = windows && masonry && r.old && w.peak > 12, belt = start + cy * (1 + floor(fract(own * 19.3) * 2)), courses = tallOld && home ? [[own < .75, low], [own > .3, under], [own >= .75 && belt < low - 1, belt]] : [[oldFront, belt]];   // and every old front has a belt of stone over its first or second floor, painted or not
      for (const [on, y0] of courses) { if (!on || y0 - .12 < max(ya, w.ya + 1.5) || y0 + .32 > min(yb, w.yb - 1.5)) continue; const a = w.across(y0 - .14, y0 + .34); if (a && a[1] > ua && a[0] < ub) { w.box(a[0], a[1], y0 - .12, y0 + .32, 0, .17, trim(), 'f' + lies(y0)); w.shade(a[0], a[1], y0 - .12, .5, .5); } }
      // The top of a wall of stone or brick: a cornice on brackets where the windows are old ones, else a plain coping; also on towers with wide windows and on bays and penthouses of one or two floors, where a cornice would look like a loose ring.
      if (masonry && w.peak - w.yb < .06 && w.peak > ya && w.peak - 1 < yb) {
        const p = w.poly, n = p.length, classic = (r.old || r.punched) && windows && r.x1 - r.x0 < .72 && w.peak - w.ya > 2.2 * cy && fract(own * 13.7) < .72, d = classic ? clamp(.3 + .014 * w.peak, .4, .95) * (.75 + .5 * fract(own * 3.1)) : .09, H = classic ? clamp(d, .45, .7) : .28, t = classic ? trim() : w.id;
        for (let k = 0, j = n - 2; k < n; j = k, k += 2) { if (abs(p[k + 1] - w.peak) > .06 || abs(p[j + 1] - w.peak) > .06) continue; const a = max(min(p[k], p[j]), ua), b = min(max(p[k], p[j]), ub); if (b - a < 1.2) continue; const e = lies(w.peak);
          if (!classic) { if (w.up(a + .02, b - .02)?.[0] < w.peak - .5) { w.box(a, b, w.peak - H, w.peak, 0, d, t, 'f' + e, 0, t, TONE, .3); w.shade(a, b, w.peak - H, .2, .75); } continue; }
          if (!(w.up(a + .02, b - .02)?.[0] < w.peak - 1.2)) continue; const whole = a - min(p[k], p[j]) < .01 && max(p[k], p[j]) - b < .01;
          w.box(a, b, w.peak - H, w.peak, 0, d, t, 'f' + e + (whole ? 'lr' : ''), 0, t, TONE, .3); w.box(a, b, w.peak - H * 1.7, w.peak - H, 0, d * .4, t, 'fb' + (whole ? 'lr' : ''), 0, t, round(TONE * .86), .3); w.shade(a, b, w.peak - H * 1.7, d * 1.7, .45);
          const every = 1.1 + .5 * fract(own * 23.1), from = min(p[k], p[j]), many = max(1, round((max(p[k], p[j]) - from) / every)), step = (max(p[k], p[j]) - from) / many; for (let q = 0; q < many; q++) { const u = from + (q + .5) * step; if (u - .1 < a || u + .1 > b || gap(u, w.peak) > reach) continue; w.box(u - .09, u + .09, w.peak - H * 1.66, w.peak - H, d * .4, d * .86, t, 'flrb', 0, t, round(TONE * .9), .3); }
        }
      }
      if (!windows) return; const j0 = floor((ya - start) / cy) - 1, j1 = ceil((yb - start) / cy), from = max(w.ua, ua - cx * 4), to = min(w.ub, ub + cx * 4), thick = r.every > 0 ? u => fract(u / cx / r.every + r.sill[3] * .5) < r.sill[3] : () => false, cols = this.columns(w, r, from, to).filter(c => !thick((c[0] + c[1]) / 2)), plain = (a, b) => w.plain((a + b) / 2);
      if (r.old && (r.same || r.plain)) {   // windows cut into the wall one by one: a sill under each, and over it a lintel, a hood on brackets or a frame all round, by the pattern's own number
        const kind = masonry ? floor(fract(own * 3.7 + .2) * 4) : 3, t = trim(), room = (1 - bw + bz) * cy;
        for (const [u0, u1, small] of cols) { if (u1 < ua || u0 > ub) continue; for (let j = j0; j <= j1; j++) {
          const y0 = start + cy * (j + (small ? bz + .24 * (bw - bz) : bz)), y1 = start + cy * (j + bw); if (y1 < ya || y0 > yb || gap((u0 + u1) / 2, y0) > reach || !w.holds(u0 - .13, u1 + .13, y0 - .14, y1 + .1)) continue; const near = close((u0 + u1) / 2, (y0 + y1) / 2), ends = near ? 'lr' : '';
          if (room > .3) { w.box(u0 - .07, u1 + .07, y0 - .13, y0, 0, .12, t, 'f' + lies(y0) + ends); if (near) w.shade(u0 - .07, u1 + .07, y0 - .13, .16, .7, 1); } if (room < .5 || small) continue;
          if (kind === 0) w.box(u0 - .10, u1 + .10, y1, y1 + .20, 0, .07, t, 'f' + lies(y1) + ends);
          else if (kind === 1) { w.box(u0 - .10, u1 + .10, y1, y1 + .18, 0, .06, t, 'f' + ends); w.box(u0 - .17, u1 + .17, y1 + .18, y1 + .28, 0, .22, t, 'f' + lies(y1) + 'lr'); if (near) for (const u of [u0 - .08, u1 + .08]) w.box(u - .05, u + .05, y1 - .06, y1 + .18, .06, .18, t, 'flrb', 1); }
          else if (kind === 2) { for (const [a, b, e] of [[u0 - .12, u0, 'l'], [u1, u1 + .12, 'r']]) w.box(a, b, y0, y1, 0, .07, t, 'f' + e); w.box(u0 - .12, u1 + .12, y1, y1 + .14, 0, .09, t, 'f' + lies(y1) + ends); }
        } }
      } else if (r.kind === 0 && masonry) {   // strips of windows between piers: the piers stand before the glass and the panels under it, from the foot of the wall to its top; on a front of metal thin fins
        const out = masonry ? r.old ? .22 : .16 : .07, edges = [from > w.ua ? 1e9 : w.ua, ...cols.flatMap(c => [c[0], c[1]]), to < w.ub ? -1e9 : w.ub];   // beyond `from` and `to` nobody has looked for windows
        for (let k = 0; k + 1 < edges.length; k += 2) { let a = edges[k], b = edges[k + 1]; if (b - a < (masonry ? .2 : .04) || b - a > 5 || b < ua || a > ub || a < w.ua - .01 || b > w.ub + .01) continue; if (!masonry && b - a < .5) { const mid = (a + b) / 2; a = mid - .035; b = mid + .035; }
          const span = w.up(a + .01, b - .01); if (!span) continue; const lo = max(span[0], ya - 4), hi = min(span[1], yb + 4); if (hi - lo < 1) continue;
          for (const [y0, y1] of w.low > lo && w.low < hi ? [[lo, w.low], [w.low, hi]] : [[lo, hi]]) w.box(a, b, y0, y1, 0, masonry ? out : .16, plain(y0, y1), 'flr', 0, masonry || b - a > .3 ? w.id : plain(y0, y1)); }
        if (r.old && (1 - bw + bz) * cy > .35) { const t = trim(); for (const [u0, u1] of cols) { if (u1 < ua || u0 > ub) continue; for (let j = j0; j <= j1; j++) { const y0 = start + cy * (j + bz); if (y0 < ya || y0 > yb || gap((u0 + u1) / 2, y0) > reach * .6 || !w.holds(u0, u1, y0 - .12, y0 + .3)) continue; w.box(u0, u1, y0 - .10, y0, 0, .07, t, 'f' + lies(y0)); } } }
      } else if (r.kind === 1 && masonry && !r.old) {   // ribbons of windows: the bands of wall between them stand out a little
        for (let j = j0; j <= j1 + 1; j++) { const y0 = start + cy * (j + bw - 1), y1 = start + cy * (j + bz); if (y1 - y0 < .25 || y0 < w.ya + .05 || y1 > w.yb - .05 || y1 < ya || y0 > yb) continue; const a = w.across(y0, y1); if (!a || a[1] < ua || a[0] > ub) continue; w.box(a[0], a[1], y0, y1, 0, .12, w.id, 'ftb'); }
      }
      // Balconies one above the other, where terraces() paints them.
      if (r.old && w.by > 0 && r.every > -.5 && cy > 2.72 && cy < 3.02 && w.peak > 34 && fract(own * 5.3 + .11) < .5) {
        const whim = fract(own * 5.3 + .11) * 2, by = w.by, flats = r.x1 - r.x0 > .5, m = by > 2 ? 4 : by + 1, a = by > 2 && !flats ? 1 : .06, b = by > 2 ? flats ? 1.94 : 3 : m - .06, every = whim < .4 && by !== 2 ? 2 : 1, shift = flats ? 1 : 0, D = 1.5;
        const slab = this.row(w.id, wall.slice(0, 3).map((v, k) => v * .25 + [.42, .41, .39][k] * .75)), rail = whim < .3 ? this.row(w.id, [.05, .05, .05], .35) : whim < .62 ? this.row(w.id, wall.slice(0, 3).map(v => v * .55 + .42 * .45)) : whim < .8 ? w.id : this.row(w.id, [.10, .13, .14], .7);
        for (let g = floor((ua / cx + shift) / m) - 1; (g * m - shift) * cx < ub; g++) { if (((g % every) + every) % every > .5) continue; const u0 = (g * m + a - shift) * cx + .1, u1 = (g * m + b - shift) * cx - .1; if (u1 < ua || u0 > ub || u1 - u0 < 1) continue;
          for (let j = max(j0, ceil((8 - start) / cy)); j <= j1; j++) { const up = start + j * cy; if (up < 8 || up + 2 > w.peak || up < ya - 2 || up > yb + 2 || gap((u0 + u1) / 2, up) > reach || !w.holds(u0, u1, up - .2, up + 1.1)) continue;
            w.box(u0, u1, up - .17, up + .05, 0, D, slab, 'flr' + lies(up)); w.shade(u0, u1, up - .17, 1.1, .5); const y0 = up + .05, y1 = up + 1.08;
            if (whim < .3) { for (const [p, q] of [[y1 - .05, y1], [y0 + .08, y0 + .12]]) { w.quad([u0, p, D], [u1, p, D], [u1, q, D], [u0, q, D], rail, 3); for (const u of [u0, u1]) w.quad([u, p, 0], [u, p, D], [u, q, D], [u, q, 0], rail, u === u0 ? -1 : 1); } if (close((u0 + u1) / 2, up)) { const n = max(2, round((u1 - u0) / .14)); for (let q = 0; q <= n; q++) { const u = u0 + (u1 - u0) * q / n; w.quad([u - .012, y0, D], [u + .012, y0, D], [u + .012, y1, D], [u - .012, y1, D], rail, 3, 1); } } else for (const u of [u0, (u0 + u1) / 2, u1]) w.quad([u - .02, y0, D], [u + .02, y0, D], [u + .02, y1, D], [u - .02, y1, D], rail, 3); }
            else { w.quad([u0, y0, D], [u1, y0, D], [u1, y1, D], [u0, y1, D], rail, 3); for (const u of [u0, u1]) w.quad([u, y0, 0], [u, y0, D], [u, y1, D], [u, y1, 0], rail, u === u0 ? -1 : 1); }
          } }
      }
    });
    const out = L.done(); this.cost.set(i, out.index.length / 3); return out.index.length ? Object.assign(out, { tall }) : null;
  }
  /** Fire escapes on the brick and stone fronts of the lower drawn buildings, as rows for fronts.js, square by square: { 'i_j': Float32Array }. Which houses have one is made up: those of four to eight floors with windows cut into the wall, a little under half of the brick ones. */
  escapes() {
    const cells = new Map(), L = new Lists();
    for (let i = 0, n = this.list.length; i < n; i++) { if (this.skip[i] || this.box[i * 5 + 4] > 34 || this.box[i * 5 + 4] < 12.5) continue; let wide = 0; const found = [];
      this.walls(i, L, w => { const r = this.read(w); if (!(r.old && (r.same || r.plain)) || w.fit < .01 || w.peak < 12.5 || w.peak > 27 || w.ub - w.ua < 5.5 || w.yb - w.ya < 7 || w.ya > 9 || r.cy < 2.7 || r.cy > 4.6) return; const luck = fract(r.own * 41.3 + this.scatter(round(w.sx), round(w.sz)));
        if (luck > (r.bricks ? .45 : .18)) return; const cols = this.columns(w, r, w.ua, w.ub).filter(c => !c[2] && c[0] > w.ua + .2 && c[1] < w.ub - .2); if (cols.length < 2) return; const at = min(cols.length - 2, floor(cols.length * (luck * 2 % 1 < .5 ? .3 : .6))), a = cols[at], b = cols[at + 1], long = b[1] - a[0] + .5, s = (a[0] + b[1]) / 2; if (long < 2.4 || long > 6.2) return;
        const tone = luck * 7 % 1 < .7 ? [.018, .018, .02] : luck * 7 % 1 < .85 ? [.05, .012, .01] : [.10, .10, .095], real = w.along(s), X = w.sx + w.tx * real + w.nx * (w.w0 + .04), Z = w.sz + w.tz * real + w.nz * (w.w0 + .04), turn = atan2(-w.nz, w.nx), rows = []; let first = true, nr = 0;
        for (let j = ceil((4.6 - r.start) / r.cy - r.bz); ; j++, nr++) { const up = r.start + r.cy * (j + r.bz) - .06; if (up + 1.1 > w.peak - 1.2) break; if (up < 4.6 || !w.holds(s - long / 2, s + long / 2, up, up + 1)) continue; const top = up + r.cy + 1.1 > w.peak - 1.2; rows.push([ESCAPE, X, -Z, up, turn, 1, r.cy, nr % 2 ? -long : long, floor((top ? .7 : .2) * 255.99), pack(tone)]);
          if (first && w.ya > 3.2) { first = false; const e = (nr % 2 ? 1 : -1) * (long / 2 - .45); rows.push([LADDER, X + w.tx * e, -(Z + w.tz * e), up, turn, 1, 1, 1, floor(.5 * 255.99), pack(tone)]); } }
        if (rows.length > 1 && w.ub - w.ua > wide) { wide = w.ub - w.ua; found.length = 0; found.push(...rows); } });   // one to a building, on its widest front
      for (const row of found) { const ci = floor(row[1] / CELL), cj = floor(row[2] / CELL), k = ci + '_' + cj; row[1] -= ci * CELL; row[2] -= cj * CELL; let l = cells.get(k); if (!l) cells.set(k, l = []); l.push(...row); } L.n = L.t = 0; }
    const out = {}; for (const [k, l] of cells) out[k] = new Float32Array(l); return out;
  }
}
