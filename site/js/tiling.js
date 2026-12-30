// Cuts large shapes, above all the drawn buildings of icons.json, into tiles, in city-worker.js. No three.js in here, which workers can't load.
import { boxOf, free } from './bytes.js';
import { FAMOUS } from './famous-list.js';

const UNIT = .05;   // metres: the steps in which phones keep the corners of drawn buildings, the same as in icons.json

/** Does the middle of a triangle lie in one of these boxes, which stand in the building's own axes? */
function within(p, boxes, t, at, ox, oz) {
  const [X, Z, H] = [0, 2, 1].map(k => (at[t[0] * 3 + k] + at[t[1] * 3 + k] + at[t[2] * 3 + k]) / 3), dx = X + ox - p.x, dy = -Z - oz - p.y, a = p.turn * Math.PI / 180, x = dx * Math.cos(a) + dy * Math.sin(a), y = dy * Math.cos(a) - dx * Math.sin(a);
  return boxes.some(b => x > b[0] && y > b[1] && H > b[2] && x < b[3] && y < b[4] && H < b[5]);
}
/** Must this piece go whatever it is, a roof for instance, when the detail of place p is shown? */
export function bare(p, t, at, ox, oz) {
  return Array.isArray(p.bare) ? within(p, p.bare, t, at, ox, oz) : !!p.bare;
}
/** Takes the walls of the famous ones out of the shapes of icons.json, so that they can step aside; roofs with the photo on them stay, and so does what is higher than the detail goes: walls that reach past it are cut in two. The walls taken out stand at the end of g.index, as buildings of their own in g.ends; g.owner says which place in FAMOUS each belongs to. */
function split(g) {
  const { index, names, ends } = g, out = [], more = { position: [], wall: [], look: [], spot: [], ...g.home && { home: [] } }, size = { position: 3, wall: 4, look: 4, spot: 2, home: 1 }, count = g.position.length / 3; let n = count, at = 0, stay = 0, room = index.length; for (const { name } of FAMOUS) { const i = names.indexOf(name); if (i >= 0) room += ends[i] - (ends[i - 1] || 0); } const left = new Uint32Array(room);   // cutting makes one triangle two at the most
  const get = (k, i, o) => i < count ? g[k][i * size[k] + o] : more[k][(i - count) * size[k] + o], between = (a, b, t) => { for (const k in more) for (let o = 0; o < size[k]; o++) more[k].push(get(k, a, o) + (get(k, b, o) - get(k, a, o)) * (k === 'wall' ? 0 : t)); return n++; };
  const leans = t => { const q = g.position, [a, b, c] = t.map(k => k * 3), x = q[b] - q[a], y = q[b + 1] - q[a + 1], z = q[b + 2] - q[a + 2], u = q[c] - q[a], v = q[c + 1] - q[a + 1], w = q[c + 2] - q[a + 2], up = z * u - x * w; return up * up > 4e-4 * ((y * w - z * v) ** 2 + up * up + (x * v - y * u) ** 2); };   // anything but an upright wall
  names.forEach((name, i) => {
    const own = FAMOUS.findIndex(p => p.name === name), p = FAMOUS[own], to = ends[i], low = [], cut = p?.cut ?? 1e4; if (!p) { left.set(index.subarray(at, to), stay); stay += to - at; at = to; ends[i] = stay; return; }
    for (; at < to; at += 3) {
      const t = [index[at], index[at + 1], index[at + 2]], h = t.map(k => g.position[k * 3 + 1]); if (p.takes && !within(p, p.takes, t, g.position, 0, 0) || !bare(p, t, g.position, 0, 0) && (g.wall[t[0] * 4 + 3] === 144 || Math.min(...h) >= cut - .06 || p.tops && Math.min(...h) >= p.tops && leans(t))) { left.set(t, stay); stay += 3; continue; } if (Math.max(...h) <= cut + .06 || bare(p, t, g.position, 0, 0)) { low.push(...t); continue; }
      const under = [], over = []; for (let q = 0; q < 3; q++) { const a = t[q], b = t[(q + 1) % 3], ha = h[q], hb = h[(q + 1) % 3]; (ha > cut ? over : under).push(a); if (ha > cut !== hb > cut) { const m = between(a, b, (cut - ha) / (hb - ha)); under.push(m); over.push(m); } } for (let q = 2; q < under.length; q++) low.push(under[0], under[q - 1], under[q]); for (let q = 2; q < over.length; q++, stay += 3) left.set([over[0], over[q - 1], over[q]], stay);
    } ends[i] = stay; if (low.length) out.push([own, low]);
  }); if (n > count) for (const k in more) { const v = new g[k].constructor(n * size[k]); v.set(g[k]); v.set(more[k], count * size[k]); free(g[k]); g[k] = v; } if (g.fine && n > count) { const v = new Uint8Array(n); v.set(g.fine); g.fine = v; } g.owner = []; for (const [own, low] of out) { left.set(low, stay); stay += low.length; g.owner[ends.length] = own; ends.push(stay); if (g.fine) for (const v of low) g.fine[v] = 0; } g.index = left.slice(0, stay);
}
/** Sorts the triangles of a tile, which come building after building (`begins` says where each starts), into twelve kinds, and in each kind the buildings by place, so that neighbours can be drawn together: walls that are thin, middling, wider or large (see `fine` in city-worker.js), then what is neither a wall nor level, large; level roofs, large and wider; the others, wider; level roofs, middling; the others, middling and thin; and thin level ones. What a view, a shadow or the mirror needs lies side by side, see dress() in city.js.
 *  Returns the triangles in that order; `parts`: where each kind of each building begins and how many corners it has, 24 numbers for each building; `boxes`, see boxOf; and `leans`: 1 if much of its walls shows from straight above. */
const WALL = [3, 2, 1, 0], ROOF = [5, 6, 8, 11], OTHER = [4, 7, 9, 10], KINDS = 12, SMALL = [0, 3, 3, 2, 1], SIDES = 28;
/** With `sided`, upright walls that surely look outwards (outward.js; the side stands in `fine` above its lowest three bits) are 16 kinds of their own, 12 to 27, by side and in each side by size, and come first in the list; `parts` then has 56 numbers for each building. */
export function sort(p, list, begins, fine, sided = false) {
  const KINDS = sided ? SIDES : 12, B = begins.length, kind = new Uint8Array(list.length / 3), many = new Uint32Array(B * KINDS), boxes = new Float32Array(B * 5), parts = new Uint32Array(B * KINDS * 2), out = new Uint32Array(list.length), leans = new Uint8Array(B); let start = 0;
  for (let i = 0; i < B; i++) {
    const to = begins[i + 1] ?? list.length; boxes.set(boxOf(p, list, undefined, begins[i], to), i * 5); let seen = 0;
    for (let t = begins[i]; t < to; t += 3) {
      const a = list[t] * 3, b = list[t + 1] * 3, c = list[t + 2] * 3, x = p[b] - p[a], y = p[b + 1] - p[a + 1], z = p[b + 2] - p[a + 2], u = p[c] - p[a], v = p[c + 1] - p[a + 1], w = p[c + 2] - p[a + 2], nx = y * w - z * v, ny = z * u - x * w, nz = x * v - y * u, all = nx * nx + ny * ny + nz * nz, g = fine ? fine[list[t]] : 0, f = g & 7;
      let k = (ny * ny <= .25 * all ? WALL : ny > 0 && ny * ny > .99 * all ? ROOF : OTHER)[SMALL[f]]; if (sided && g > 7 && k < 4) k += 8 + (g >> 3) * 4; kind[t / 3] = k; many[i * KINDS + k] += 3; if (k < 4 && ny * ny > 4e-4 * all) seen += Math.abs(ny) / 2;
    } const [x0, y0, x1, y1] = boxes.subarray(i * 5); leans[i] = seen > 40 && seen > .06 * (x1 - x0) * (y1 - y0) ? 1 : 0;
  }
  const place = i => { let x = (boxes[i * 5] + boxes[i * 5 + 2]) / 200 + 4096, y = (boxes[i * 5 + 1] + boxes[i * 5 + 3]) / 200 + 4096, n = 0; for (let b = 0; b < 13; b++) n += ((x >> b & 1) + (y >> b & 1) * 2) * 4 ** b; return n; }, places = begins.map((_, i) => place(i)), order = begins.map((_, i) => i).sort((a, b) => places[a] - places[b]);
  for (let q = 0; q < KINDS; q++) for (let k = sided ? (q + 12) % SIDES : q, o = 0; o < B; o++) { const i = order[o]; const n = many[i * KINDS + k]; parts[(i * KINDS + k) * 2] = start; parts[(i * KINDS + k) * 2 + 1] = n; many[i * KINDS + k] = start; start += n; }
  for (let i = 0; i < B; i++) for (let t = begins[i], to = begins[i + 1] ?? list.length; t < to; t += 3) { const q = i * KINDS + kind[t / 3]; for (let k = 0; k < 3; k++) out[many[q]++] = list[t + k]; }
  // The buildings themselves in the same order, so that those drawn together follow each other here too.
  const P = new Uint32Array(parts.length), X = new Float32Array(boxes.length), L = new Uint8Array(B); order.forEach((i, n) => { L[n] = leans[i]; P.set(parts.subarray(i * KINDS * 2, (i + 1) * KINDS * 2), n * KINDS * 2); X.set(boxes.subarray(i * 5, i * 5 + 5), n * 5); }); return { list: out, parts: P, boxes: X, leans: L, order };
}
/** Cuts a shape { position, wall, look, spot, index } into tiles of `size` metres with corners of their own, so that tiles out of view are skipped: a list of the same, each with its box (see boxOf) and a ball around it as [x, y, z, radius]. `ends` says where in the list of triangles each building ends. In each tile the triangles are sorted, see sort(), by the corners marked in `fine`.
 *  The simple walls of famous buildings count as buildings of their own; `famous` has their numbers in FAMOUS, and -1 for all others. `who`: the numbers of the buildings that stand in a tile, for skyline.js. `tight`: corners as whole numbers of 16 bits, counted in steps of `unit` metres from `at`, the tile's middle [x, z]. */
export function tiles(g, size, tight) {
  if (g.names) split(g); const { position: p, wall, look, spot, index: all, ends, fine, names, home, axes, owner = [] } = g, small = new Map(), lists = new Map(), mine = new Uint16Array(all.length / 3), to = new Int32Array(p.length / 3).fill(-1); let who = 0;
  for (let i = 0; i < all.length; i += 3) { const a = all[i] * 3, b = all[i + 1] * 3, c = all[i + 2] * 3, x = Math.floor((p[a] + p[b] + p[c]) / 3 / size), z = Math.floor((p[a + 2] + p[b + 2] + p[c + 2]) / 3 / size), k = x * 1000 + z; let l = small.get(k); if (!l) small.set(k, l = { id: small.size, x, z, n: 0, in: k }); l.n += 3; mine[i / 3] = l.id; }
  const cells = [...small.values()]; if (ends) for (let wide = 2; wide < 9; wide *= 2) { const sums = new Map(), of = l => Math.floor(l.x / wide) + '_' + Math.floor(l.z / wide); for (const l of cells) sums.set(of(l), (sums.get(of(l)) || 0) + l.n); for (const l of cells) if (sums.get(of(l)) < 3e4) l.in = wide + '_' + of(l); }   // where little stands, up to 8 x 8 of them become one, since each costs a call
  for (let i = 0; i < all.length; i += 3) { const c = cells[mine[i / 3]]; let l = c.list; if (!l) { l = lists.get(c.in); if (!l) lists.set(c.in, l = { id: lists.size, n: 0 }); c.list = l; } mine[i / 3] = l.id; if (ends) { while (i >= ends[who]) who++; if (l.who !== who) { l.who = who; (l.runs ||= []).push(l.n); (l.whose ||= []).push(owner[who] ?? -1); if (axes) (l.axes ||= []).push(axes[who] || 0); (l.houses ||= new Set()).add(owner[who] >= 0 ? names.indexOf(FAMOUS[owner[who]].name) : who); } } l.n += 3; }
  const made = [...lists.values()]; for (const l of made) { l.list = new Uint32Array(l.n); l.n = 0; } for (let i = 0; i < all.length; i += 3) { const l = made[mine[i / 3]]; for (let q = 0; q < 3; q++) l.list[l.n++] = all[i + q]; }
  const piece = ({ list, runs: begins = [0], whose, axes: ways }) => {
    const { list: sorted, parts, boxes, leans, order } = sort(p, list, begins, fine, !!ways);
    let n = 0; const from = new Uint32Array(sorted.length), lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity]; for (let i = 0; i < sorted.length; i++) { const v = sorted[i]; if (to[v] < 0) { to[v] = n; from[n++] = v; for (let k = 0; k < 3; k++) { const c = p[v * 3 + k]; if (c < lo[k]) lo[k] = c; if (c > hi[k]) hi[k] = c; } } sorted[i] = to[v]; }
    const x = tight ? Math.round((lo[0] + hi[0]) / 2) : 0, z = tight ? Math.round((lo[2] + hi[2]) / 2) : 0, unit = tight ? UNIT : 1, wide = tight ? 4 : 3, t = { parts, boxes, leans, box: [lo[0], -hi[2], hi[0], -lo[2], Math.max(0, hi[1])], ball: [...lo.map((v, k) => ((v + hi[k]) / 2 - [x, 0, z][k]) / unit), Math.hypot(...lo.map((v, k) => hi[k] - v)) / 2 / unit], position: new (tight ? Int16Array : Float32Array)(n * wide), wall: new Uint8Array(n * 4), look: new Uint8Array(n * 4), spot: new (tight ? Int16Array : spot.constructor)(n * 2), index: n < 65535 ? new Uint16Array(sorted) : sorted }; if (home) t.home = Uint16Array.from({ length: n }, (_, i) => home[from[i]]); if (ways) t.axes = Float32Array.from(order, i => ways[i]); if (tight) { t.at = [x, z]; t.unit = unit; } if (whose?.some(v => v >= 0)) t.famous = order.map(i => whose[i]);
    for (let i = 0; i < n; i++) { const v = from[i]; to[v] = -1; for (let k = 0; k < 4; k++) { t.wall[i * 4 + k] = wall[v * 4 + k]; t.look[i * 4 + k] = look[v * 4 + k]; }
      if (tight) { t.position[i * 4] = Math.round((p[v * 3] - x) / UNIT); t.position[i * 4 + 1] = Math.round(p[v * 3 + 1] / UNIT); t.position[i * 4 + 2] = Math.round((p[v * 3 + 2] - z) / UNIT); t.spot[i * 2] = Math.round((spot[v * 2] - x) / UNIT); t.spot[i * 2 + 1] = Math.round((spot[v * 2 + 1] - z) / UNIT); }
      else { for (let k = 0; k < 3; k++) t.position[i * 3 + k] = p[v * 3 + k]; t.spot[i * 2] = spot[v * 2]; t.spot[i * 2 + 1] = spot[v * 2 + 1]; } } free(from); free(list); if (t.index !== sorted) free(sorted); return t;
  };
  const out = made.map(piece); if (names) out.forEach((t, i) => { t.who = [...made[i].houses]; }); for (const a of [p, wall, look, spot, all, fine, home, mine, to]) if (a) free(a); return out;   // at once, or the waste of 200 MB would wait for the next clearing up
}
