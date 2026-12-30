// Houses outside the city as the federal laser scan saw them (USGS 3DEP, flown between 2014 and 2022; everything within about 60 km of Manhattan): of which blocks a house is made (the house itself, porches, garages, lower wings), how high each one's eaves are,
// what roof it has and how steep, and where a gable or a dormer stands on it. tools/suburbs/roof-scan.py fetches the points, roof-shapes.mjs fits the blocks and packs them into site/data/q/.
// Measured: all of that, to about 0.3 m. Made up: how far the eaves stick out, the windows and colours of dormers, chimneys, how walls look, and the tall signs of shops by the road (pylon()).
import { frame } from './low-houses.js';
export const FLAT = 0, ALONG = 1, ACROSS = 2, HIP = 3, EAST = 4, WEST = 5, NORTH = 6, SOUTH = 7;   // flat; a ridge along u, or along v; a hip; a lean-to that is highest where u or v is large (EAST, NORTH) or small
const DEEP = [.6, 1.2, 2, 3, 5, 8, 14, 25];   // how far a raised front goes back, in metres
const { min, max, hypot } = Math, OVER = .4, lot = v => { v = Math.abs(v); return v - Math.floor(v); };

/** What roof-shapes.mjs packs, for each house in the order of blocks() in shapes.js: null where the scan does not tell, or its blocks, the main one first, or { whole: height, fronts } for a flat roof on the outline as it is, with the raised fronts at its edges, as strips of shops have them for their signs: { in: how far each side lies inside the outline's box, eaves, form, slope, more: gables and dormers }. */
export function scanned(b) {
  const [n, nb, na] = new Uint32Array(b.slice(0, 12).buffer); let at = 12; const one = k => b.subarray(at, at += k), heads = one(n), sides = [one(nb), one(nb), one(nb), one(nb)], eaves = one(nb), forms = one(nb), [which, mid, size, top] = [one(na), one(na), one(na), one(na)], out = []; let B = 0, A = 0;
  for (let k = 0; k < n; k++) {
    const many = heads[k] & 7, adds = heads[k] >> 3; if (!many) { out.push(null); continue; } if (many === 7) { const h = { whole: eaves[B++] * .1, fronts: [] }; for (let i = 0; i < adds; i++, A++) h.fronts.push({ edge: which[A] & 31, deep: DEEP[which[A] >> 5], from: mid[A] / 2, long: size[A] / 2, top: top[A] * .1 }); out.push(h); continue; } const list = [];
    for (let i = 0; i < many; i++, B++) list.push({ in: sides.map(s => s[B] * .25), eaves: eaves[B] * .1, form: forms[B] & 7, slope: (forms[B] >> 3) * .05, more: [] });
    for (let i = 0; i < adds; i++, A++) { const w = which[A], p = list[w & 7]; p.more.push({ side: w >> 3 & 3, slope: w >> 5 ? max(.45, p.slope) : 0, mid: mid[A] * .25, half: (size[A] >> 4) * .25, front: (size[A] & 15) / 15, top: top[A] * .1 }); } out.push(list);
  }
  return out;
}

/** The house `list` (from scanned()) on its outline `r`: { main: { ring, eaves, flat }, parts: the lower or smaller blocks the same way, slopes and gables as pitched() has them, bits: flat and sloping pieces [corners, faces, colour or null for the roof's], size, high }. */
export function raised(r, list, seed) {
  const { c, s, box } = frame(r), slopes = [], gables = [], bits = [], out = [], quad = [0, 1, 2, 0, 2, 3];
  list.forEach((p, k) => {
    const a = box[0] + p.in[0], b = box[1] - p.in[1], u0 = box[2] + p.in[2], d = box[3] - p.in[3], W = b - a, D = d - u0, at = (u, v, z) => [u * c - v * s, u * s + v * c, z]; let { eaves, slope, form } = p;
    if (form >= ALONG && form <= HIP && W * D > 50) { const half = form === ALONG || form === HIP && W >= D ? D / 2 : W / 2, lift = min(2.75 - eaves, (slope - .2) * half); if (lift > 0) { eaves += lift; slope -= lift / half; } }   // walls under 2.7 m have no room for a window: the ridge stays where it is, the roof gets flatter
    const ring = [...at(a, u0).slice(0, 2), ...at(b, u0).slice(0, 2), ...at(b, d).slice(0, 2), ...at(a, d).slice(0, 2)], me = { ring, eaves, flat: form === FLAT, box: [a, b, u0, d], open: [1, 1, 1, 1] }; out.push(me); let high = eaves;
    if (form === FLAT) { if (k) bits.push([[at(a, u0, eaves), at(b, u0, eaves), at(b, d, eaves), at(a, d, eaves)], quad, null]); }
    else if (form >= EAST) {
      const turn = form >= NORTH, back = form & 1, far = turn ? D : W, rise = slope * far, o = OVER * .7, side = turn ? W : D, P = (x, y, z) => turn ? at(a + y, back ? d - x : u0 + x, z) : at(back ? b - x : a + x, u0 + y, z), low = eaves - slope * o, flip = turn !== !!back; high = eaves + rise;   // x: from the low side up, y: along it
      const roof = [P(-o, -o * .6, low), P(-o, side + o * .6, low), P(far, side + o * .6, high), P(far, -o * .6, high)], f = flip ? quad : [0, 2, 1, 0, 3, 2]; bits.push([roof, f, null]);
      const tri = (p, q, t) => gables.push(flip ? [q, p, t] : [p, q, t]); tri(P(0, 0, eaves), P(far, 0, eaves), P(far, 0, high)); tri(P(far, side, eaves), P(0, side, eaves), P(far, side, high)); tri(P(far, 0, eaves), P(far, side, eaves), P(far, side, high)); tri(P(far, 0, eaves), P(far, side, high), P(far, 0, high));
    } else {
      const turn = form === ACROSS || form === HIP && W < D, half = (turn ? W : D) / 2, [from, to] = turn ? [u0, d] : [a, b], m = turn ? (a + b) / 2 : (u0 + d) / 2, o = OVER, drop = eaves - slope * o, xyz = (x, off, z) => turn ? at(m - off, x, z) : at(x, m + off, z), hip = form === HIP ? half : 0; high = eaves + slope * half;
      const e0 = from - (hip ? o : o * .6), e1 = to + (hip ? o : o * .6), r0 = hip ? min(from + hip, (from + to) / 2) : e0, r1 = hip ? max(to - hip, (from + to) / 2) : e1, w = half + o; slopes.push([xyz(e0, -w, drop), xyz(e1, -w, drop), xyz(e1, w, drop), xyz(e0, w, drop), xyz(r0, 0, high), xyz(r1, 0, high), hip ? 1 : 0]);
      if (!hip) gables.push([xyz(from, half, eaves), xyz(from, -half, eaves), xyz(from, 0, high)], [xyz(to, -half, eaves), xyz(to, half, eaves), xyz(to, 0, high)]);
      if (!hip && W * D > 50 && high - eaves > 2.1) for (const [end, q] of [[from, -1], [to, 1]]) pane((i, j, z) => xyz(end + q * j, -q * i, z), .42, eaves + .3, eaves + .3 + min(1.2, (high - eaves) * .42), bits);   // a window in the attic, made up
      for (const g of p.more) for (const q of g.side === 2 ? [1, -1] : [(g.side ? -1 : 1) * (turn ? -1 : 1)]) dormer(g, q, { from, half, eaves, slope, high, xyz, gables, bits });
      if (!k && W * D > 60 && lot(seed * 7.13) > .5) { const x = lot(seed * 31.7) < .5 ? .14 : .86, y = (lot(seed * 211.9) < .5 ? 1 : -1) * half * .16, z = high - slope * half * .3, L = .45, T = .32, ends = [[-L, -T], [L, -T], [L, T], [-L, T]].map(([i, j]) => [from + (to - from) * (hip ? .3 + x * .4 : x) + i, y + j]); bits.push([[...ends.map(([i, j]) => xyz(i, j, z)), ...ends.map(([i, j]) => xyz(i, j, high + .75))], [0, 1, 5, 0, 5, 4, 1, 2, 6, 1, 6, 5, 2, 3, 7, 2, 7, 6, 3, 0, 4, 3, 4, 7, 4, 5, 6, 4, 6, 7], lot(seed * 57.7) > .3 ? [128, 78, 62] : [150, 146, 140]]); }   // a chimney, made up
    }
    me.high = high;
  });
  // A wall inside a block that is at least as high is never seen.
  out.forEach((p, k) => { const [a, b, c0, d] = p.box; [[a, b, c0, c0], [b, b, c0, d], [a, b, d, d], [a, a, c0, d]].forEach(([x0, x1, y0, y1], i) => { if (out.some((q, j) => j !== k && (q.eaves > p.eaves + .01 || q.eaves >= p.eaves - .01 && j < k) && x0 > q.box[0] - .05 && x1 < q.box[1] + .05 && y0 > q.box[2] - .05 && y1 < q.box[3] + .05)) p.open[i] = 0; }); });
  return { main: out[0], parts: out.slice(1), slopes, gables, bits, size: out.reduce((n, { box: [a, b, c0, d] }) => n + (b - a) * (d - c0), 0) };
}
const BOARDS = [[178, 38, 34], [178, 38, 34], [28, 66, 128], [28, 66, 128], [32, 104, 64], [236, 234, 226], [236, 234, 226], [226, 170, 36], [44, 44, 48], [214, 104, 30], [104, 44, 92]];
/** The raised fronts of a flat house on its outline `r` with the roof at `h`: walls (triangles, as gables) and tops. On walls with shops (`shop` tells) they carry the boards of signs: made up, without words. */
export function fronts(r, list, h, seed, shop) {
  const n = r.length / 2, gables = [], bits = []; let turn = 0; for (let q = 0; q < n; q++) { const e = (q + 1) % n; turn += r[q * 2] * r[e * 2 + 1] - r[e * 2] * r[q * 2 + 1]; } const w = turn > 0 ? 1 : -1;
  list.forEach((g, i) => {
    if (g.edge >= n) return; const e = (g.edge + 1) % n, X = r[g.edge * 2], Y = r[g.edge * 2 + 1], L = hypot(r[e * 2] - X, r[e * 2 + 1] - Y) || 1, a = (r[e * 2] - X) / L, b = (r[e * 2 + 1] - Y) / L, t0 = min(g.from, L), t1 = min(g.from + g.long, L); if (t1 - t0 < 1) return;
    const P = (t, d, z) => [X + a * t - b * d * w, Y + b * t + a * d * w, z], wall = (p, q, s, t) => { gables.push(w > 0 ? [p, q, s] : [q, p, s], w > 0 ? [p, s, t] : [s, p, t]); }, o = -.04, D = g.deep, z = g.top;   // d: into the house
    wall(P(t0, o, h - .3), P(t1, o, h - .3), P(t1, o, z), P(t0, o, z)); wall(P(t1, o, h - .3), P(t1, D, h - .3), P(t1, D, z), P(t1, o, z)); wall(P(t1, D, h - .3), P(t0, D, h - .3), P(t0, D, z), P(t1, D, z)); wall(P(t0, D, h - .3), P(t0, o, h - .3), P(t0, o, z), P(t0, D, z));
    const flat = (c, rgb) => bits.push([c, w > 0 ? [0, 1, 2, 0, 2, 3] : [0, 2, 1, 0, 3, 2], rgb]); flat([P(t0, o, z), P(t1, o, z), P(t1, D, z), P(t0, D, z)], null);
    const room = t1 - t0, tall = min(1.3, (z - h) * .62); if (!shop(g.edge) || tall < .4 || room < 4) return; const many = max(1, Math.round(room / 11)), each = room / many;
    for (let k = 0; k < many; k++) { const luck = lot(seed * 97.3 + i * 5.31 + k * 1.77), half = min(each * (.24 + .16 * lot(luck * 31.3)), 5), m = t0 + each * (k + .5), c = (z + h) / 2 + .05, t = tall / 2 * (.75 + .25 * lot(luck * 77.7)), f = -.2, rgb = BOARDS[luck * BOARDS.length | 0], dark = rgb.map(v => v * .7);
      const at = (s, d, y) => P(m + s * half, d, c + y * t); flat([at(-1, f, -1), at(1, f, -1), at(1, f, 1), at(-1, f, 1)], rgb); flat([at(-1, f, 1), at(1, f, 1), at(1, o, 1), at(-1, o, 1)], dark); flat([at(1, f, -1), at(1, o, -1), at(1, o, 1), at(1, f, 1)], dark); flat([at(-1, o, -1), at(-1, f, -1), at(-1, f, 1), at(-1, o, 1)], dark); }
  });
  return { gables, bits };
}
/** The tall sign of a shopping strip or a large store beside its street, made up: posts, a board for the whole, and below it one for each of `shops` shops. `at`: [x, y, the way to the street]; it is read by those who drive along. */
export function pylon([X, Y, a, b], shops, seed) {
  const bits = [], n = min(5, max(0, shops - 1)), wide = 1.5 + .5 * lot(seed * 17.9), foot = 2.2 + 1.2 * lot(seed * 5.7), big = 1.5 + .6 * lot(seed * 71.3), rgb = k => BOARDS[lot(seed * 97.3 + k * 1.77) * BOARDS.length | 0], P = (s, d, z) => [X + a * s - b * d, Y + b * s + a * d, z];
  const box = (s0, s1, d, z0, z1, face, side) => { const put = (c, f, t) => bits.push([c, f, t]), q = [0, 1, 2, 0, 2, 3]; put([P(s0, -d, z0), P(s1, -d, z0), P(s1, -d, z1), P(s0, -d, z1)], q, face); put([P(s1, d, z0), P(s0, d, z0), P(s0, d, z1), P(s1, d, z1)], q, face); put([P(s1, -d, z0), P(s1, d, z0), P(s1, d, z1), P(s1, -d, z1)], q, side); put([P(s0, d, z0), P(s0, -d, z0), P(s0, -d, z1), P(s0, d, z1)], q, side); put([P(s0, -d, z1), P(s1, -d, z1), P(s1, d, z1), P(s0, d, z1)], q, side); };
  const steel = [128, 126, 122], top = foot + n * .72 + big; for (const s of [-wide * .72, wide * .72]) box(s - .14, s + .14, .14, 0, top - .1, steel, steel); for (let k = 0; k < n; k++) box(-wide, wide, .2, foot + k * .72, foot + k * .72 + .62, rgb(k + 1), steel); box(-wide - .15, wide + .15, .26, top - big, top, rgb(0), steel); return bits;
}
/** A window with a light frame on a wall: `P` takes how far along the wall, how far before it, and the height. */
function pane(P, n, z0, z1, bits) { for (const [w, o, rgb] of [[.1, .02, [226, 224, 218]], [0, .04, [58, 66, 74]]]) bits.push([[P(-n - w, o, z0 - w), P(n + w, o, z0 - w), P(n + w, o, z1 + w), P(-n - w, o, z1 + w)], [0, 2, 1, 0, 3, 2], rgb]); }
/** A gable that comes forward to the wall, or a dormer in the roof, on side `q` of the ridge. */
function dormer(g, q, { from, half: W, eaves, slope, high, xyz, gables, bits }) {
  const x = from + g.mid, y = g.front > (g.slope && g.half > 1.6 ? .7 : .93) ? W : max(W * g.front, .8), h = g.half, top = min(g.top, high - .05), te = max(top - g.slope * h, eaves - (y === W ? 0 : .6)), foot = high - slope * y, low = min(foot, te), P = (i, j, z) => xyz(x + i * q, j * q, z), back = z => max(0, min(y, (high - z) / slope)), b0 = back(top), b1 = back(te); if (top - low < .5 || slope < .08) return;
  const a = P(-h, y, low), b = P(h, y, low), c = P(h, y, te), d = P(-h, y, te), t = P(0, y, top), o = .2, T0 = P(0, y + o, top + .04), T1 = P(0, b0, top + .04), k = g.slope, L0 = P(-h - .15, y + o, te - k * .15 + .04), L1 = P(-h - .15, b1, te - k * .15 + .04), R0 = P(h + .15, y + o, te - k * .15 + .04), R1 = P(h + .15, b1, te - k * .15 + .04);
  bits.push([[L0, T0, T1, L1, R0, R1], [0, 1, 2, 0, 2, 3, 1, 4, 5, 1, 5, 2].map((v, i, f) => f[i - i % 3 + (3 - i % 3) % 3]), null]);
  const wall = te > low + .05 ? [[b, a, d], [b, d, c]] : []; if (k) wall.push([c, d, t]); const cheeks = foot < te - .05 || y === W && te > low + .05 ? [[P(-h, y, low), P(-h, b1, te), d], [P(h, y, low), c, P(h, b1, te)]] : [];
  for (const v of [...wall, ...cheeks]) gables.push(v);
  const room = k ? te + (top - te) * .45 - low : te - low; if (room > .6) { const tall = min(1.25, room - .16), sill = low + (room - tall) * .6; pane((i, j, z) => P(i, y + j, z), min(.48, h * .55), sill, sill + tall, bits); }   // its window, made up
}
