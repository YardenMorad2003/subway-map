// The city's buildings as they really are: every step of a roof, slopes, parapets, stair heads and water towers.
// tools/shapes/pack.py describes the packed form. Lengths are in 0.1 m until they become corners.
import { Grown, apart, facing, bytes, free } from './bytes.js';
import earcut from '../vendor/earcut.js';
import { CUTS, FINE, crossed, fill, lows } from './hidden.js';
import { SHINGLE } from './low-houses.js';
import { dormer, porch } from './measured.js';
import { FIRST_OF, STYLES, likely } from './wall-styles.js';
import { wallOf } from './front-places.js';
import { together } from './rows.js';
import { crowd } from './roof-crowd.js';
import { sloped } from './house-depth.js';

const GABLE = 1, GABLE_ACROSS = 2, HIP = 3, SHED_ACROSS = 4, SHED = 5, CUT_HIP = 6, PLAIN = 9;
export const THING = 3;   // the mark of what stands on a roof, in the place of how far along its wall a corner is
const METAL = [150, 150, 146], WOOD = [98, 84, 71], STEEL = [70, 68, 66];

export async function unzip(text) {
  return new Uint8Array(await new Response(new Blob([typeof text === 'string' ? bytes(text) : text]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer());
}
/** The faces of all buildings in icons.json, unfolded from what tools/icons/fold.py writes: for each its style, its number of corners and the corners, in 16 bits. */
export async function faces({ list, faces }) {
  const b = await unzip(faces); if (typeof faces !== 'string') free(faces);   // from lean-file.js: packed bytes that nobody needs again
  const h = new DataView(b.buffer, b.byteOffset), [F, C, U] = [0, 4, 8].map(k => h.getUint32(k, true)), out = new Int16Array(F * 2 + C * 3), P = new Int16Array(U * 3), many = 12 + F * 2, ago = many + F * 2, X = ago + C * 2, Y = X + U * 2, Z = Y + U * 2;
  const step = (from, k) => { const v = b[from + k] | b[from + U + k] << 8; return v & 1 ? -(v + 1 >> 1) : v >> 1; }; let f = 0, c = 0, u = 0, at = 0;
  for (const [, , , , n] of list) { let x = 0, y = 0, z = 0; for (const end = f + n; f < end; f++) {
    out[at++] = b[12 + f] | b[12 + F + f] << 8; let left = out[at++] = b[many + f] | b[many + F + f] << 8; for (; left--; c++) {
      const back = b[ago + c] | b[ago + C + c] << 8; let p = (u - back) * 3; if (!back) { P[p] = x += step(X, u); P[p + 1] = y += step(Y, u); P[p + 2] = z += step(Z, u); u++; } out[at++] = P[p]; out[at++] = P[p + 1]; out[at++] = P[p + 2];
    }
  } }
  free(b); free(P); return out;
}

/** The same file still folded, for phones: the unfolded faces of all buildings are 43 MB, and with the lists used on the way there 100 MB at once. Folded they are about 30, and unfold() opens one building at a time.
 *  `at`: for each building where its faces, corners and own corners begin; `size`: how many numbers its faces take unfolded. */
export async function folded({ list, faces }) {
  const b = await unzip(faces); if (typeof faces !== 'string') free(faces);
  const h = new DataView(b.buffer, b.byteOffset), [F, C, U] = [0, 4, 8].map(k => h.getUint32(k, true)), many = 12 + F * 2, ago = many + F * 2, at = new Int32Array(list.length * 3 + 3), size = new Int32Array(list.length); let f = 0, c = 0, u = 0, most = 0;
  list.forEach(([, , , , n], k) => { const c0 = c, u0 = u; for (const end = f + n; f < end; f++) for (let left = b[many + f] | b[many + F + f] << 8; left--; c++) if (!(b[ago + c] | b[ago + C + c] << 8)) u++; size[k] = n * 2 + (c - c0) * 3; if (u - u0 > most) most = u - u0; at[k * 3 + 3] = f; at[k * 3 + 4] = c; at[k * 3 + 5] = u; });
  return { b, F, C, U, at, size, own: new Int16Array(most * 3), all: size.reduce((n, v) => n + v, 0) };
}
/** Writes the faces of building `k` into `out` from `o` on, as faces() has them, and returns where they end. */
export function unfold({ b, F, C, U, at, own: P }, k, out, o) {
  const many = 12 + F * 2, ago = many + F * 2, X = ago + C * 2, Y = X + U * 2, Z = Y + U * 2, u0 = at[k * 3 + 2]; let c = at[k * 3 + 1], u = u0, x = 0, y = 0, z = 0;
  for (let f = at[k * 3], end = at[k * 3 + 3]; f < end; f++) {
    out[o++] = b[12 + f] | b[12 + F + f] << 8; let left = out[o++] = b[many + f] | b[many + F + f] << 8; for (; left--; c++) {
      const back = b[ago + c] | b[ago + C + c] << 8; let p = (u - u0 - back) * 3; if (p < 0) throw new Error('a corner of another building');
      if (!back) { let v = b[X + u] | b[X + U + u] << 8; P[p] = x += v & 1 ? -(v + 1 >> 1) : v >> 1; v = b[Y + u] | b[Y + U + u] << 8; P[p + 1] = y += v & 1 ? -(v + 1 >> 1) : v >> 1; v = b[Z + u] | b[Z + U + u] << 8; P[p + 2] = z += v & 1 ? -(v + 1 >> 1) : v >> 1; u++; }
      out[o++] = P[p]; out[o++] = P[p + 1]; out[o++] = P[p + 2];
    }
  }
  return o;
}
/** All of them unfolded after all, for the one job that needs them side by side; the folded file is given back. */
export function unfolded(fd) { const out = new Int16Array(fd.all); let o = 0; for (let k = 0; k < fd.size.length; k++) o = unfold(fd, k, out, o); free(fd.b); free(fd.own); return out; }

/** The houses of a square as tools/tight.py packs them: for each its height in dm, 0, x and y of the first corner in dm from the square's corner, then steps from corner to corner. */
export function blocks(b) {
  const list = [], [boxes, shapes, corners] = new Uint32Array(b.slice(0, 12).buffer), { one, two, signed, steps } = columns(b, 12), X = steps(boxes), Y = steps(boxes), wide = one(boxes), deep = one(boxes), step = one(boxes), high = one(boxes); let way = 0;
  for (let k = 0; k < boxes; k++) {
    way = way + step[k] & 255; const x = X[k] / 16384 * 2000, y = Y[k] / 16384 * 2000, w = wide[k] * .2, d = deep[k] * .2, turn = way * Math.PI / 256, c = Math.cos(turn), s = Math.sin(turn), b = [high[k] * 2.5, 0]; let px = 0, py = 0;
    for (let i = 0; i < 4; i++) { const u = i === 0 || i === 3 ? -w : w, v = i < 2 ? -d : d, qx = (x + u * c - v * s) * 10, qy = (y + u * s + v * c) * 10; b.push(qx - px, qy - py); px = qx; py = qy; }
    list.push(b);
  }
  const many = one(shapes), tall = two(shapes), x0 = steps(shapes), y0 = steps(shapes), dx = signed(corners), dy = signed(corners); let at = 0;
  for (let k = 0; k < shapes; k++) { const b = [tall[k], 0, x0[k] * 2.5 + 10000, y0[k] * 2.5 + 10000]; for (let i = 1; i < many[k]; i++, at++) b.push(dx[at] * 2.5, dy[at] * 2.5); list.push(b); }
  return list;
}
/** Reads the columns of tools/tight.py: numbers of two bytes with all low bytes first, or steps from one number to the next. */
export function columns(b, at = 0) {
  const one = n => b.subarray(at, at += n), two = n => { const lo = one(n), hi = one(n), out = new Int32Array(n); for (let i = 0; i < n; i++) out[i] = lo[i] | hi[i] << 8; return out; };
  const signed = n => { const v = two(n); for (let i = 0; i < n; i++) v[i] = v[i] & 1 ? -(v[i] + 1) / 2 : v[i] / 2; return v; }, steps = n => { const v = signed(n); for (let i = 1; i < n; i++) v[i] += v[i - 1]; return v; };
  return { one, two, signed, steps };
}
/** The trees of a square: places in units of 2000 / 4096 m, and a number whose lowest byte says size and kind, and the two bytes above it how wide the crown is, where it starts and which way it leans, 0 if nobody measured it (trees-near.js, `crown`). */
export function felled(b) { const more = b.length % 5 === 3, n = more ? (b.length - 1 - b[b.length - 1]) / 7 : b.length / 5, c = columns(b), x = c.steps(n), y = c.steps(n), kind = Int32Array.from(c.one(n)); if (more) c.two(n).forEach((v, q) => kind[q] |= v << 8); return { n, x, y, kind }; }

/** The packed numbers, list by list. */
export function read(bytes) {
  const [B, R, C, S, F, T, styled] = new Uint32Array(bytes.slice(0, 28).buffer); let at = 28;
  const one = n => bytes.subarray(at, at += n), two = n => { const lo = one(n), hi = one(n), out = new Int32Array(n); for (let i = 0; i < n; i++) out[i] = lo[i] | hi[i] << 8; return out; };
  const signed = n => { const v = two(n); for (let i = 0; i < n; i++) v[i] = v[i] & 1 ? -(v[i] + 1 >> 1) : v[i] >> 1; return v; };
  const d = { roofs: one(B), wall: one(B), face: one(B), many: one(B), small: one(B), n: two(R), top: two(R), kind: one(R), x: signed(C), y: signed(C), edge: one(Math.ceil(C / 4)), foot: two(F), eaves: two(S), rise: one(S), on: one(T), tx: signed(T), ty: signed(T), w: one(T), d: one(T), turn: one(T), h: one(T), style: one(styled && B), row: one(Math.max(0, styled - 1)) };   // the last two from tools/windows/put.py
  if (at !== bytes.length) throw new Error('This square is not packed as expected'); return d;
}

/** One square's signs, as packed by tools/signs/pack.py, in metres from its corner. */
/** What stands on the hand-drawn buildings of a square, from tops.json (tools/shapes/on_roofs.py): [x, y, height of the roof, half width, half depth, angle, height, colour], in 0.1 m but for the heights. */
export function readTops(bytes) {
  const n = new DataView(bytes.buffer, bytes.byteOffset).getUint32(0, true); let at = 4; const one = () => bytes.subarray(at, at += n), two = () => { const lo = one(), hi = one(); return i => lo[i] | hi[i] << 8; };
  const up = two(), x = two(), y = two(), w = one(), d = one(), turn = one(), h = one(), r = one(), g = one(), b = one(); return Array.from(w, (_, i) => [x(i), y(i), up(i) / 10, w[i] * 2, d[i] * 2, turn[i] * Math.PI / 256, h[i] / 10, [r[i], g[i], b[i]], turn[i] & 1]);   // an odd angle marks a machine of the city's own list (tools/shapes/machines.py)
}
/** The number of a thing's roof when it stands on another thing: the last one before it that doesn't. */
export const STACKED = 255;
/** Small things are left to roof-things.js, which draws them close to the camera: from further away nobody can tell. */
const slight = (w, d, h) => d > 0 && w * d < (h > 1.4 ? 80 : 160);
export function readSigns(bytes) {
  const n = new DataView(bytes.buffer, bytes.byteOffset).getUint32(0, true); let at = 4; const one = () => bytes.subarray(at, at += n), two = () => { const lo = one(), hi = one(); return Array.from(lo, (v, i) => (v | hi[i] << 8) / 10); };
  const x = two(), y = two(), z = one(), turn = one(), w = one(), size = one(), colour = one(), long = one(), text = new TextDecoder(), out = [];
  for (let i = 0; i < n; i++) out.push({ x: x[i], y: y[i], z: z[i] * (size[i] > 40 ? 2 : .1), turn: turn[i] * Math.PI / 128, w: w[i] / 5, size: size[i] / 20, colour: colour[i], text: text.decode(bytes.subarray(at, at += long[i])) }); return out;
}

/** What the last number of `look` says: where a wall is, 0 to 5, for a `front` of 0, 32, 64, 128, 160 or 255, and six times its style. */
const PLACE = [0, 1, 2, 2, 3, 4, 5, 5];

/** Corners and triangles, growing as needed. From nearby the map draws `fine` and `close`, from further off only `tall`, `far` and `small`, which make do with fewer of the same corners. Each list is kept apart for 3 x 3 tiles, so that those out of sight can be left out. */
const LISTS = ['tall', 'far', 'small', 'fine', 'close', 'towers', 'blocks'];
class Pile {
  constructor() { this.n = 0; this.room(4096); this.tiles = Array.from({ length: 9 }, () => Object.fromEntries(LISTS.map(k => [k, new Grown()]))); this.open(0); }
  open(tile) { Object.assign(this, this.tiles[tile]); }
  room(n) { for (const [k, Kind, size] of [['position', Float32Array, 3], ['wall', Uint8Array, 4], ['look', Uint8Array, 4], ['spot', Int16Array, 2]]) { const v = new Kind(n * size); if (this[k]) { v.set(this[k]); free(this[k]); } this[k] = v; } this.max = n; }
  /** `up` is the height in metres, `share` how far up its wall this corner is, 0 to 1. `way` is how far along its wall, 1 to 7, or 0 if that isn't known: facade.js reads the length of the wall from it. It rides along with the kind of wall. */
  corner(x, y, up, share, way = 0) {
    const n = this.n; if (n === this.max) this.room(n * 2); const b = this.brush;
    this.position[n * 3] = x / 10; this.position[n * 3 + 1] = up; this.position[n * 3 + 2] = -y / 10; for (let k = 0; k < 4; k++) this.wall[n * 4 + k] = b.rgb[k]; this.wall[n * 4 + 3] += way; this.look[n * 4] = b.axis; this.look[n * 4 + 1] = share * 255; this.look[n * 4 + 2] = b.seed; this.look[n * 4 + 3] = PLACE[b.front >> 5] + 6 * b.style; this.spot[n * 2] = b.x; this.spot[n * 2 + 1] = b.y; return this.n++;
  }
  /** The triangles come in the order tall, far, small, and then for each tile its full shape, the walls before the roofs; last the tall ones once more, and then both the tall ones and `far`, with still fewer corners, their walls by the way they face, for shadows and views from afar (see facing() in bytes.js; `turned` and `turned2` say where each sector begins, where the roofs begin and where they end). `tiles` holds fourteen numbers for each: x, y, x, y and height of the box around it, where its tall, far, small and full triangles begin and how many corners they take, and how many of the last belong to walls. */
  done() {
    const { n } = this, tiles = this.tiles.map(t => Object.fromEntries(LISTS.map(k => [k, t[k].all]))), sum = names => tiles.reduce((s, t) => s + names.reduce((q, k) => q + t[k].length, 0), 0), tall = sum(['tall']), big = tall + sum(['far']), far = big + sum(['small']), about = new Float32Array(9 * 14), P = this.position, faced = [tiles.map(t => t.towers), tiles.flatMap(t => [t.towers, t.blocks])].map(l => facing(P, l)), index = new (n < 65536 ? Uint16Array : Uint32Array)(far + sum(['fine', 'close', 'towers', 'towers', 'blocks'])); let at = 0;
    const put = (...lists) => { const from = at; for (const l of lists) { index.set(l, at); at += l.length; } return [from, at - from]; }, split = (...lists) => { const [walls, roofs] = apart(P, ...lists); const out = [...put(walls, roofs), walls.length]; free(walls); free(roofs); return out; }, where = [...['tall', 'far', 'small'].map(k => tiles.map(t => put(t[k]))), tiles.map(t => split(t.fine, t.close))];
    tiles.forEach((t, k) => { let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity, top = 0; for (const l of [t.fine, t.close]) for (const v of l) { const x = P[v * 3], up = P[v * 3 + 1], y = -P[v * 3 + 2]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (up > top) top = up; } about.set([x0, y0, x1, y1, top, ...where.flatMap(w => w[k])], k * 14); });
    const [turned, turned2] = faced.map(({ list, starts, rest }) => { const from = at; put(list, rest); const all = [...starts, list.length + rest.length].map(v => v + from); free(list); free(rest); return all; }), out = { position: P.slice(0, n * 3), wall: this.wall.slice(0, n * 4), look: this.look.slice(0, n * 4), spot: this.spot.slice(0, n * 2), index, tall, big, far, tiles: about, turned, turned2 };
    for (const k of ['position', 'wall', 'look', 'spot']) free(this[k]); for (const t of this.tiles) for (const k of LISTS) t[k].end(); return out;
  }
}

/** Which way an outline faces, by its longest side: 0 to 1 for a quarter turn from the map's x. */
export function axis(X, Y) {
  let best = -1, a = 0; for (let q = 0, m = X.length; q < m; q++) { const e = (q + 1) % m, dx = X[e] - X[q], dy = Y[e] - Y[q], d = dx * dx + dy * dy; if (d > best) { best = d; a = Math.atan2(dy, dx); } } return (a / Math.PI * 2 % 1 + 1) % 1;
}

/** The planes of a sloping roof, [a, b, c] for height = a + b x + c y in metres; the roof is the lowest of them. They hang on a box along the longest edge, as in tools/shapes/roofs.py. */
export function planes(X, Y, kind, step, eaves, rise) {
  const m = X.length; let best = -1, c = 1, s = 0;
  for (let q = 0; q < m; q++) { const dx = X[(q + 1) % m] - X[q], dy = Y[(q + 1) % m] - Y[q], d = Math.sqrt(dx * dx + dy * dy); if (d > best + 1e-6) { best = d; c = dx / d; s = dy / d; } }
  let u0 = Infinity, u1 = -Infinity, v0 = Infinity, v1 = -Infinity;
  for (let q = 0; q < m; q++) { const u = X[q] * c + Y[q] * s, v = Y[q] * c - X[q] * s; u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, v); v1 = Math.max(v1, v); }
  let U = (u1 - u0) / 20, V = (v1 - v0) / 20; const mu = (u0 + u1) / 20, mv = (v0 + v1) / 20, x = mu * c - mv * s, y = mu * s + mv * c; if (U < V) { [U, V] = [V, U]; [c, s] = [-s, c]; }
  const plane = (a, bu, bv) => { const b = bu * c - bv * s, d = bu * s + bv * c; return [eaves + a - b * x - d * y, b, d]; }, r = rise, k = step * .15;
  const along = [plane(r * V * (1 + k), 0, -r), plane(r * V * (1 - k), 0, r)], across = [plane(r * U * (1 + k), -r, 0), plane(r * U * (1 - k), r, 0)];
  if (kind === GABLE) return along; if (kind === GABLE_ACROSS) return across; if (kind === SHED_ACROSS) return [plane(0, 0, r)]; if (kind === SHED) return [plane(0, r, 0)];
  const hip = [plane(r * V, 0, -r), plane(r * V, 0, r), plane(r * U, -r, 0), plane(r * U, r, 0)]; return kind === CUT_HIP ? [...hip, plane(r * step * .3 * V, 0, 0)] : hip;
}
const on = (p, x, y) => p[0] + p[1] * x / 10 + p[2] * y / 10;
const lowest = (P, x, y) => { let h = Infinity; for (const p of P) h = Math.min(h, on(p, x, y)); return h; };

/** The part of an outline where plane k is the lowest. */
function under(P, k, ring) {
  for (let j = 0; j < P.length && ring.length > 4; j++) {
    if (j === k) continue; const out = [], n = ring.length, over = i => on(P[k], ring[i], ring[i + 1]) - on(P[j], ring[i], ring[i + 1]);
    for (let i = 0; i < n; i += 2) {
      const e = (i + 2) % n, a = over(i), b = over(e); if (a <= 0) out.push(ring[i], ring[i + 1]);
      if (a < 0 && b > 0 || a > 0 && b < 0) { const t = a / (a - b); out.push(ring[i] + (ring[e] - ring[i]) * t, ring[i + 1] + (ring[e + 1] - ring[i + 1]) * t); }
    }
    ring = out;
  }
  return ring;
}

/** Where the roof line bends along a wall, from 0 to 1. */
function bends(P, x0, y0, x1, y1) {
  const ts = [0, 1], x = t => x0 + (x1 - x0) * t, y = t => y0 + (y1 - y0) * t;
  for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) { const a = on(P[i], x0, y0) - on(P[j], x0, y0), b = on(P[i], x1, y1) - on(P[j], x1, y1), t = a / (a - b); if (t > .01 && t < .99 && on(P[i], x(t), y(t)) - lowest(P, x(t), y(t)) < .01) ts.push(t); }
  return ts.sort((a, b) => a - b);
}

/** How far along its wall a corner is goes in whole sixths. A ridge elsewhere left the wall without a door, and steps in front of nothing: so its lower floors, up to the last one below the eaves, are drawn apart. Metres, or 0 if none fits. */
function floors(x0, y0, x1, y1, high, eaves, front, { rgb, style, seed, x, y }) {
  const v = wallOf(Float32Array.of(x0 / 10, y0 / 10, x1 / 10, y1 / 10, high, rgb[3] / 16 + style / 32, Math.floor(seed), front, x, y, rgb[0], rgb[1], rgb[2], 0), 0), n = Math.min(v.last, Math.floor((eaves - v.foot) / v.cy + .02)); return n < 1 ? 0 : Math.min(eaves, v.foot + n * v.cy);
}

function slopes(pile, small, away, ring, X, Y, feet, P, turn) {
  const m = X.length, to = small ? pile.close : pile.fine, from = to.length;
  for (let q = 0; q < m; q++) {
    if (feet[q] < 0) continue; const front = turn(q), e = (q + 1) % m, ts = bends(P, X[q], Y[q], X[e], Y[e]), x = t => X[q] + (X[e] - X[q]) * t, y = t => Y[q] + (Y[e] - Y[q]) * t, foot = feet[q] / 10; const even = ts.every(t => Math.abs(t * 2 - Math.round(t * 2)) < .06), way = t => even ? 1 + Math.round(t * 2) * 3 : 0, h = ts.map(t => Math.max(lowest(P, x(t), y(t)), foot + .1)), high = Math.max(...h), seam = even || foot || front !== 128 && front !== 255 ? 0 : floors(X[q], Y[q], X[e], Y[e], high, Math.min(h[0], h[h.length - 1]), front, pile.brush), mark = t => seam ? 0 : way(t);
    if (seam) { const at = (t, up) => pile.corner(x(t), y(t), up, up / high, 1 + t * 6), a = at(0, 0), b = at(1, 0), c = at(1, seam); to.push(a, b, c, a, c, at(0, seam)); }
    const a = pile.corner(X[q], Y[q], seam || foot, (seam || foot) / high, mark(0)); let last = pile.corner(X[e], Y[e], seam || foot, (seam || foot) / high, mark(1));
    for (let i = ts.length - 1; i >= 0; i--) { const v = pile.corner(x(ts[i]), y(ts[i]), h[i], h[i] / high, mark(ts[i])); to.push(a, last, v); last = v; }
  }
  turn(-1);
  for (let k = 0; k < P.length; k++) {
    const part = P.length > 1 ? under(P, k, ring) : ring; if (part.length < 6) continue; const first = pile.n; for (let i = 0; i < part.length; i += 2) pile.corner(part[i], part[i + 1], on(P[k], part[i], part[i + 1]), 1);
    if (part.length === 6) to.push(first, first + 1, first + 2); else for (const t of earcut(part)) to.push(first + t);
  }
  for (const l of rougher(pile, away)) for (let i = from; i < to.length; i++) l.push(to.v[i]);
}

const ROUGH = 28;   // tenths of a metre: from 2 km away that is less than two pixels
/** The lists that a house belongs in for views from afar: its own, and the one with still fewer corners. */
const rougher = (pile, away) => !away ? [] : away === pile.small ? [away] : [away, away === pile.tall ? pile.towers : pile.blocks];
/** The corners worth keeping from afar: those that stick out by a metre, or as many tenths as `by` says, and those where the foot of the wall changes. */
function fewer(X, Y, feet, by = 10) {
  const m = X.length, out = []; if (m < 5) { for (let q = 0; q < m; q++) out.push(q); return out; }
  for (let q = 0; q < m;) {
    out.push(q); let e = q + 1;
    while (e < m && feet[e] === feet[q]) {
      const z = (e + 1) % m, dx = X[z] - X[q], dy = Y[z] - Y[q], d = Math.hypot(dx, dy); let fits = d > 0;
      for (let w = q + 1; w <= e && fits; w++) { const a = X[w] - X[q], b = Y[w] - Y[q], along = a * dx + b * dy; fits = Math.abs(a * dy - b * dx) < by * d && along >= -by * d && along <= d * d + by * d; } if (!fits) break; e++;
    }
    q = e;
  }
  return out;
}

// Neighbouring walls share corners, so corners count as the start and the end of a wall in turns. With an odd number of corners the last wall needs one of its own to end at.
function level(pile, small, away, ring, X, Y, feet, top, rim, turn) {
  const m = X.length, to = small ? pile.close : pile.fine, starts = new Int32Array(m), ends = new Int32Array(m), high = (top + rim) / 10, up = new Int32Array(m * 8).fill(-1), way = (q, last) => q % 2 || last ? 7 : 1, crest = (q, last) => { const k = q * 8 + (last ? 3 : pile.brush.front >> 5); return up[k] < 0 ? up[k] = pile.corner(X[q], Y[q], high, 1, way(q, last)) : up[k]; }; let end = -1, first = -1, last = -1, side = -1;
  for (let q = 0; q < m; q++) {
    if (feet[q] < 0) { end = -1; continue; } const now = turn(q); if (now !== last) end = -1; last = now; if (!q) side = now;
    const e = (q + 1) % m, own = !e && m % 2 > 0, foot = Math.min(feet[q], top) / 10, at = (r, last) => pile.corner(X[r], Y[r], foot, foot / high, way(r, last)), a = end >= 0 && feet[q - 1] === feet[q] ? end : at(q); if (!q) first = a;
    const b = e || own || first < 0 || feet[0] !== feet[q] || side !== now ? at(e, own) : first, c = crest(q), d = crest(e, own); to.push(a, b, c, c, b, d); end = b; starts[q] = a; ends[q] = b;
  }
  turn(-1); const flat = pile.n; if (rim) for (let q = 0; q < m; q++) pile.corner(X[q], Y[q], top / 10, 1); const v = q => { if (rim) return flat + q; for (let k = q * 8; k < q * 8 + 8; k++) if (up[k] >= 0) return up[k]; return crest(q); };
  const cut = m === 3 ? [0, 1, 2] : earcut(ring); for (const t of cut) to.push(v(t)); if (!away) return;
  for (const list of rougher(pile, away)) { let few = fewer(X, Y, feet, list === away ? 10 : ROUGH); if (few.length < 3) few = fewer(X, Y, feet); const n = few.length; if (n < 3) continue;
    for (let i = 0; i < n; i++) { const q = few[i], e = few[(i + 1) % n]; if (feet[q] < 0 || feet[q] > 0 && top + rim - feet[q] < 32) continue; turn(q); const own = !e && m % 2 > 0 && q === m - 1, c = crest(q), d = crest(e, own), drop = feet[q] > 0 && feet[q] < 50, a = drop ? pile.corner(X[q], Y[q], 0, 0, way(q)) : starts[q], b = drop ? pile.corner(X[e], Y[e], 0, 0, way(e, own)) : ends[(e || m) - 1]; list.push(a, b, c, c, b, d); } turn(-1);   // low walls between roofs are too small to see
    if (n === m) for (const t of cut) list.push(crest(t)); else { const part = []; for (const q of few) part.push(X[q], Y[q]); for (const t of earcut(part)) list.push(crest(few[t])); }
  }
}

/** The colour of a lift or stair house on a building of colour [r, g, b]: of the same kind, but nobody cleans it, and much of it is coated. */
export const plain = ([r, g, b]) => { const l = r * .3 + g * .59 + b * .11; return [r, g, b].map(v => (v + (l - v) * .45) * .84); };
/** What stands on a roof: a box, or a wooden water tank on legs. */
function thing(pile, x, y, up, w, d, turn, h) {
  const to = pile.close, b = pile.brush, own = b.rgb, c = Math.cos(turn), s = Math.sin(turn), paint = rgb => { b.rgb = [...rgb, PLAIN * 16 + THING]; }, { x: bx, y: by } = b; b.x = Math.round(x / 10); b.y = Math.round(-y / 10);   // roof-things.js draws it instead from close by, and finds it by this place
  if (d) {
    paint(h > 2.1 && w * d > 200 ? plain(own) : METAL); const at = [];
    for (const [i, j] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const px = x + (w * i * c - d * j * s), py = y + (w * i * s + d * j * c); at.push(pile.corner(px, py, up, 0), pile.corner(px, py, up + h, 1)); }
    for (let i = 0; i < 4; i++) { const a = at[i * 2], e = at[(i * 2 + 2) % 8]; to.push(a, e, a + 1, a + 1, e, e + 1); } to.push(at[1], at[3], at[5], at[1], at[5], at[7]);
  } else {
    const low = up + h * .34, high = up + h * .8, ring = (r, z, share) => { const f = pile.n; for (let i = 0; i < 8; i++) pile.corner(x + Math.cos(i * Math.PI / 4) * r, y + Math.sin(i * Math.PI / 4) * r, z, share); return f; }, band = (a, e) => { for (let i = 0; i < 8; i++) { const j = (i + 1) % 8; to.push(a + i, a + j, e + i, e + i, a + j, e + j); } };
    paint(WOOD); band(ring(w, low, .3), ring(w * .96, high, .9)); paint(WOOD.map(v => v * .8)); const edge = ring(w * 1.08, high, .8), tip = pile.corner(x, y, up + h, 1); for (let i = 0; i < 8; i++) to.push(edge + i, edge + (i + 1) % 8, tip);
    paint(STEEL); for (let i = 0; i < 4; i++) { const a = turn + Math.PI / 4 + i * Math.PI / 2, px = x + Math.cos(a) * w * .8, py = y + Math.sin(a) * w * .8, tx = -Math.sin(a) * 1.8, ty = Math.cos(a) * 1.8, f = pile.corner(px - tx, py - ty, up, 0); pile.corner(px + tx, py + ty, up, 0); pile.corner(px - tx, py - ty, low, 1); pile.corner(px + tx, py + ty, low, 1); to.push(f, f + 1, f + 2, f + 2, f + 1, f + 3); }
  }
  b.rgb = own; b.x = bx; b.y = by;
}

/** Marks a roof on a coarse map of heights, 5 m to a step and 2 m to a number, which tells what hides behind what. */
export const STEP = 5, WIDE = 400;
function mark(high, X, Y, top) {
  const k = STEP * 10, h = Math.min(255, Math.ceil(top / 20)); let y0 = Infinity, y1 = -Infinity; for (const y of Y) { if (y < y0) y0 = y; if (y > y1) y1 = y; }
  for (let r = Math.max(0, Math.ceil(y0 / k - .5)); r < WIDE && (r + .5) * k <= y1; r++) {
    const n = crossed(X, Y, (r + .5) * k), cuts = CUTS;
    for (let i = 0; i + 1 < n; i += 2) for (let c = Math.max(0, Math.ceil(cuts[i] / k - .5)); c < WIDE && (c + .5) * k <= cuts[i + 1]; c++) if (high[r * WIDE + c] < h) high[r * WIDE + c] = h;
  }
}

/** What `front` is for a wall on a street that has windows but no door. */
const NO_DOOR = 160;
/** A house whose front has several faces, as with a bay, has its door in one of them: a wide one, rather set back than pushed out. Marks the others. */
function oneDoor(parts) {
  const all = []; for (const [X, Y, feet, , front] of parts) for (let q = 0, m = X.length; q < m; q++) if (front[q] && !feet[q]) { const e = (q + 1) % m, dx = X[e] - X[q], dy = Y[e] - Y[q], l = Math.hypot(dx, dy); if (l) all.push({ front, q, l, nx: dy / l, ny: -dx / l, x: (X[e] + X[q]) / 2, y: (Y[e] + Y[q]) / 2 }); }
  if (all.length < 2) return; const sides = []; for (const w of all.sort((a, b) => b.l - a.l)) { const g = sides.find(g => g[0].nx * w.nx + g[0].ny * w.ny > .5); if (g) g.push(w); else sides.push([w]); }
  for (const g of sides) { const out = w => w.x * g[0].nx + w.y * g[0].ny, most = Math.max(...g.map(out)), good = w => (w.l < 17 ? -9 : 0) + Math.min(12, most - out(w)) * .12 + Math.min(60, w.l) * .06; let best = g[0]; for (const w of g) if (good(w) > good(best)) best = w; for (const w of g) if (w !== best || g[0].l < 17) w.front[w.q] = 2; }
}

/** Builds one square in nine parts, so that those out of view can be skipped. `more`: from readTops(). `side` is the square's side in metres, `palette` that of looks.json, `behind` yards() from yards.js, if there is room for that. */
const within = (X, Y, x, y) => { let c = false; for (let q = 0, e = X.length - 1; q < X.length; e = q++) if (Y[q] > y !== Y[e] > y && x < (X[e] - X[q]) * (y - Y[q]) / (Y[e] - Y[q]) + X[q]) c = !c; return c; };
/** Siding of small houses. Half of them came out tan, the middle of all guesses: seven in ten of those get another colour one sees on the city's frame houses, just as light or dark as before. Made up; which house has which is not known. */
const SIDING = [[.30, 1, 1, 1], [.52, 1.09, 1.07, 1.02], [.66, .98, 1.0, 1.02], [.74, 1.13, 1.06, .85], [.82, .90, .99, 1.10], [.88, .95, 1.02, .92], [1, 1.24, .92, .80]];
export function siding(p, k, seed, i) {
  const [r, g, b] = p, light = r * .3 + g * .59 + b * .11; if (r - b < 38 || light < 112) return p.slice(0, 3).map(v => Math.min(255, v * k));
  const v = Math.sin(Math.floor(seed) * 12.9898 + i * 4.1414) * 43758.5453, a = v - Math.floor(v), [, ...hue] = SIDING.find(([to]) => a < to); return a < .30 ? [r, g, b].map(v => Math.min(255, v * k)) : hue.map(h => Math.min(255, light * h * k));
}

export function city(d, palette, side, more = [], behind = null) {
  const high = new Uint8Array(WIDE * WIDE), fine = new Uint8Array(FINE * FINE), piles = Array.from({ length: 9 }, () => new Pile()), ninth = v => Math.max(0, Math.min(8, Math.floor(v * .9 / side))), third = v => ninth(v) / 3 | 0, edge = i => d.edge[i >> 2] >> (i & 3) * 2 & 3; let r = 0, c = 0, f = 0, s = 0, t = 0, row = 0, bx = 0, by = 0; const walls = new Grown(Float64Array, 4096), [fronts, backs, forms, shared] = together(d, palette, v => STYLES[v]?.kind ?? -1);   // walls that reach the ground, for front-places.js
  for (let b = 0; b < d.roofs.length; b++) {
    bx += d.x[c]; by += d.y[c]; const pile = piles[third(bx) + third(by) * 3], small = d.small[b] & 1, v = Math.sin(bx * 1.29898 + by * 7.8233) * 43758.5453, own = v - Math.floor(v), k = .97 + own * .06, first = r, parts = [], streets = [], end = r + d.roofs[b];
    const known = STYLES[forms[b]], given = d.style[b] > 127 ? d.row[row++] * 8 + 4 : own * 255, seed = shared[b] < 0 ? given : shared[b];   // houses of one row share their number
    let style = 0; const paint = i => { const p = palette[i] || palette[0], kind = p[3] > 8 ? p[3] : known ? known.kind : p[3]; style = p[3] > 8 ? 0 : known ? forms[b] - FIRST_OF[kind] : likely(kind, d.top[first] / 10, own); return [...kind === 5 && p[3] === 5 && style !== 2 ? siding(p, k, seed, i) : [Math.min(255, p[0] * k), Math.min(255, p[1] * k), Math.min(255, p[2] * k)], kind * 16]; }, wall = paint(backs[b]), face = paint(fronts[b]), shops = d.small[b] & 2 ? 255 : 128;
    pile.open(ninth(bx) % 3 + ninth(by) % 3 * 3); pile.brush = { rgb: wall, front: 0, axis: 0, seed, style, x: Math.round(bx / 10), y: Math.round(-by / 10) };
    for (; r < end; r++) {
      const m = d.n[r], X = new Array(m), Y = new Array(m), feet = new Array(m), ring = new Array(m * 2), front = new Uint8Array(m); let x = bx, y = by;
      for (let q = 0; q < m; q++, c++) {
        if (q === 3 && m === 4) { x = X[0] + X[2] - X[1] + d.x[c]; y = Y[0] + Y[2] - Y[1] + d.y[c]; } else if (q || r > first) { x += d.x[c]; y += d.y[c]; }
        const w = edge(c); X[q] = ring[q * 2] = x; Y[q] = ring[q * 2 + 1] = y; feet[q] = w === 1 ? -1 : w === 2 ? d.foot[f++] : 0; front[q] = w === 3 ? 1 : 0;
      }
      for (let q = 0; q < m; q++) if (front[q]) { const e = (q + 1) % m, dx = X[e] - X[q], dy = Y[e] - Y[q], l = Math.hypot(dx, dy); if (l > 15) streets.push([dx / l, dy / l]); }
      parts.push([X, Y, feet, ring, front]);
    }
    if (shops === 128 && (face[3] === 16 || face[3] === 80)) oneDoor(parts);
    const lone = d.top[first] > 200 && streets.length && !parts.some(([X, Y, feet], i) => feet.some((v, q) => { if (!v) return false; const e = (q + 1) % X.length, dx = X[e] - X[q], dy = Y[e] - Y[q], l = Math.hypot(dx, dy) || 1, x = (X[q] + X[e]) / 2 + dy / l * 4, y = (Y[q] + Y[e]) / 2 - dx / l * 4; return l > 20 && !parts.some((p, j) => j !== i && within(p[0], p[1], x, y)); }));   // a tower on a lawn has no blank side walls: nothing of it is hidden by a neighbour
    pile.brush.axis = axis(parts[0][0], parts[0][1]) * 255; const extra = d.extra?.get(b); if (extra) { for (const g of extra.porches) porch(pile, small ? pile.close : pile.fine, g); }   // measured by the laser scan: measured.js
    for (let i = 0; i < parts.length; i++) {
      const [X, Y, feet, ring, front] = parts[i], m = X.length, at = first + i, brush = pile.brush; mark(high, X, Y, d.top[at]); let area = 0; for (let q = 0; q < m; q++) area += X[q] * Y[(q + 1) % m] - X[(q + 1) % m] * Y[q];
      // Walls that look onto a street have their own colour; so do those further up that look the same way, unless they are narrow, as in light courts.
      const turn = q => {
        let flag = 0; if (q >= 0 && front[q]) flag = front[q] > 1 ? NO_DOOR : shops; else if (q >= 0 && streets.length) { const e = (q + 1) % m, dx = X[e] - X[q], dy = Y[e] - Y[q], l = Math.hypot(dx, dy); let near = 0; for (const [a, b] of streets) { const v = a * dx + b * dy; if (feet[q] > 0 && l > 50 && v > .94 * l) flag = 64; near = Math.max(near, Math.abs(v)); } if (!flag && !lone && near < .4 * l) flag = 32; }
        brush.rgb = flag > 32 ? face : wall; return brush.front = flag;
      };
      const kind = d.kind[at] & 7, more = d.kind[at] >> 3, away = small || parts.length > 1 && area < 6000 && d.top[at] < 60 ? null : d.top[at] > 180 ? pile.tall : d.top[at] > 130 || area > 50000 ? pile.far : pile.small;   // porches and sheds don't show from afar, and houses of less than 250 square metres only up to some distance
      const over = d.over?.get(at), P = kind ? planes(over ? over[0] : X, over ? over[1] : Y, kind, more - 2, d.eaves[s] / 10, (d.rise[s] << 24 >> 24) / 48) : null; if (P && extra) for (const g of extra.dormers) if (g.part === i) dormer(pile, small ? pile.close : pile.fine, P, g, streets.some(([a, b]) => { const p = P.reduce((m, q) => q[0] + q[1] * g.x + q[2] * g.y < m[0] + m[1] * g.x + m[2] * g.y ? q : m); return -p[1] * b + p[2] * a > .9 * Math.hypot(p[1], p[2]); }) ? face : wall);
      fill(fine, X, Y, P ? Math.min(...X.map((x, q) => lowest(P, x, Y[q]))) * 10 : d.top[at]);
      for (let q = 0; q < m; q++) if (!feet[q]) { const e = (q + 1) % m; turn(q); const tops = P ? bends(P, X[q], Y[q], X[e], Y[e]).map(t => lowest(P, X[q] + (X[e] - X[q]) * t, Y[q] + (Y[e] - Y[q]) * t)) : null; walls.push(X[q] / 10, Y[q] / 10, X[e] / 10, Y[e] / 10, P ? Math.max(...tops) : (d.top[at] + more) / 10, brush.rgb[3] / 16 + style / 32, Math.floor(brush.seed), brush.front, brush.x, brush.y, brush.rgb[0], brush.rgb[1], brush.rgb[2], b); if (P && Math.max(...tops) - Math.min(...tops) > .3) sloped(X[e] / 10, Y[e] / 10, Math.max(...tops)); }   // a wall under a gable, for house-depth.js
      if (kind) { slopes(pile, small, away, ring, X, Y, feet, P, turn); s++; } else level(pile, small, away, ring, X, Y, feet, d.top[at], more, turn);
    }
    if (!small && parts.some(([X, Y]) => X.length > 2)) { const scan = []; for (let i = t; i < t + d.many[b]; i++) scan.push([bx + d.tx[i], by + d.ty[i], Math.max(d.w[i], d.d[i]) * 2]); for (const [, x, y, top, w, dd, turn, h] of crowd(parts.map(([X, Y], i) => ({ X, Y, top: d.top[first + i], flat: !(d.kind[first + i] & 7) })), scan, bx, by, (palette[d.wall[b]] || palette[0])[3])) if (!slight(w, dd, h)) thing(pile, x, y, top / 10, w, dd, turn, h); }   // made-up machines on large bare roofs: roof-crowd.js
    let deck = 0; for (let e = t + d.many[b]; t < e; t++) { const h = d.h[t] / 10, on = d.on[t], up = on === STACKED ? deck : d.top[first + on] / 10; if (on !== STACKED) deck = up + h; if (!slight(d.w[t] * 2, d.d[t] * 2, h)) thing(pile, bx + d.tx[t], by + d.ty[t], up, d.w[t] * 2, d.d[t] * 2, d.turn[t] * Math.PI / 256, h); }
  }
  for (const [x, y, up, w, dd, turn, h, rgb] of more) if (!slight(w, dd, h)) { const pile = piles[third(x) + third(y) * 3], v = Math.sin(x * 1.29898 + y * 7.8233) * 43758.5453; pile.open(ninth(x) % 3 + ninth(y) % 3 * 3); pile.brush = { rgb: [...rgb, 16], front: 0, axis: turn / Math.PI * 2 % 1 * 255, seed: (v - Math.floor(v)) * 255, style: 0, x: 0, y: 0 }; thing(pile, x, y, up, w, dd, turn, h); }
  behind?.(walls.all, (x, y) => {
    const pile = piles[third(x * 10) + third(y * 10) * 3]; pile.open(ninth(x * 10) % 3 + ninth(y * 10) % 3 * 3); const b = pile.brush = { rgb: null, front: 0, axis: 0, seed: 0, style: 0, x: Math.round(x), y: Math.round(-y) };
    return [pile.close, (x, y, up, rgb) => { b.rgb = [...rgb, SHINGLE * 16]; return pile.corner(x * 10, y * 10, up, 1); }];
  });
  const parts = piles.filter(p => p.n).map(p => p.done()); if (parts.length) { parts[0].high = high; parts[0].low = lows(fine); parts[0].walls = new Float32Array(walls.all); } walls.end(); return parts;
}
/** The walls of a drawn building are cut into pieces, one above the other. For every piece how high the whole wall goes that it belongs to, in steps of 5 cm, or 0 if nothing of the same colour stands right on it: rain, soot and the ledge at the top in styled() go by that. */
// Room for the walls of one building, kept from building to building: an object for each wall of 9,000 buildings was 100 MB of waste on the way.
let wN = 0, wf, wid, wnext, wrank, whead, wtail, wfoot, wpeak, wtx, wty, wa, wb, wo; const wgroup = new Map(), worder = [];
const wroom = n => { if (n <= wN) return; wN = n * 2; [wf, wid, wnext, wrank, whead, wtail] = [0, 1, 2, 3, 4, 5].map(() => new Int32Array(wN)); [wfoot, wpeak, wtx, wty, wa, wb, wo] = [0, 1, 2, 3, 4, 5, 6].map(() => new Float64Array(wN)); };
const higher = (p, q) => wpeak[q] - wpeak[p] || wrank[p] - wrank[q] || p - q;
export function wholly(v, at, faces, styles, W) {
  wroom(faces); wgroup.clear(); let n = 0, groups = 0;
  for (let f = 0; f < faces; f++) {
    const s = styles[v[at]], c = v[at + 1], end = at + 2 + c * 3; W[f] = 0; if (!s || s[11] >= .3 || c < 3) { at = end; continue; }
    let nx = 0, ny = 0, nz = 0, foot = 1e9, peak = -1e9; for (let i = at + 2, j = end - 3; i < end; j = i, i += 3) { const x = v[i], y = v[i + 1], z = v[i + 2], X = v[j], Y = v[j + 1], Z = v[j + 2]; nx += (Y - y) * (z + Z); ny += (Z - z) * (x + X); nz += (X - x) * (y + Y); if (z < foot) foot = z; if (z > peak) peak = z; }
    const l = Math.sqrt(nx * nx + ny * ny); if (l > 0 && Math.abs(nz) < .1 * l) {
      const tx = -ny / l, ty = nx / l; let a = 1e9, b = -1e9; for (let i = at + 2; i < end; i += 3) { const u = v[i] * tx + v[i + 1] * ty; if (u < a) a = u; if (u > b) b = u; }
      const i = n++; wf[i] = f; wid[i] = v[at]; wfoot[i] = foot; wpeak[i] = peak; wtx[i] = tx; wty[i] = ty; wa[i] = a; wb[i] = b; wo[i] = v[at + 2] * ty - v[at + 3] * tx; wnext[i] = -1;
      let g = wgroup.get(foot); if (g === undefined) { g = groups++; wgroup.set(foot, g); whead[g] = i; } else wnext[wtail[g]] = i; wtail[g] = i; wrank[i] = g;   // walls with the same foot, in their order
    }
    at = end;
  }
  if (n < 2) return; worder.length = n; for (let i = 0; i < n; i++) worder[i] = i; worder.sort(higher);
  for (let k = 0; k < n; k++) {
    const p = worder[k], g = wgroup.get(wpeak[p]); if (g === undefined) continue; let part = 0, top = 0; const ps = styles[wid[p]];
    for (let q = whead[g]; q >= 0; q = wnext[q]) {
      if (wtx[p] * wtx[q] + wty[p] * wty[q] < .99) continue; const qs = styles[wid[q]]; if (qs !== ps && Math.abs(ps[8] - qs[8]) + Math.abs(ps[9] - qs[9]) + Math.abs(ps[10] - qs[10]) > .1) continue; const mid = (wa[q] + wb[q]) / 2, x = mid * wtx[q] + wo[q] * wty[q], y = mid * wty[q] - wo[q] * wtx[q]; if (Math.abs(x * wty[p] - y * wtx[p] - wo[p]) > 5) continue;   // in the same plane, to 25 cm
      const m = x * wtx[p] + y * wty[p], h = (wb[q] - wa[q]) / 2, both = Math.min(m + h, wb[p]) - Math.max(m - h, wa[p]); if (both > 0) { part += both; top = Math.max(top, W[wf[q]] || wpeak[q]); }
    }
    if (part > .5 * (wb[p] - wa[p])) W[wf[p]] = top;
  }
}
