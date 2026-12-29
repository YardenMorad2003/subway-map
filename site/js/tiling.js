// Cuts large shapes, above all the drawn buildings of icons.json, into tiles, in city-worker.js. No three.js in here, which workers can't load.
import { apart, boxOf, free } from './bytes.js';
import { FAMOUS } from './famous-list.js';

const UNIT = .05;   // metres: the steps in which phones keep the corners of drawn buildings, the same as in icons.json

/** Must this piece of roof go as well, when the detail of place p is shown? */
export function bare(p, t, at, ox, oz) {
  if (!Array.isArray(p.bare)) return !!p.bare; const [X, Z, H] = [0, 2, 1].map(k => (at[t[0] * 3 + k] + at[t[1] * 3 + k] + at[t[2] * 3 + k]) / 3), dx = X + ox - p.x, dy = -Z - oz - p.y, a = p.turn * Math.PI / 180, x = dx * Math.cos(a) + dy * Math.sin(a), y = dy * Math.cos(a) - dx * Math.sin(a);
  return p.bare.some(b => x > b[0] && y > b[1] && H > b[2] && x < b[3] && y < b[4] && H < b[5]);
}
/** Takes the walls of the famous ones out of the shapes of icons.json, so that they can step aside; roofs with the photo on them stay, and so does what is higher than the detail goes: walls that reach past it are cut in two. Leaves the triangles that stay in g.index, with g.ends to say whose they are, and returns [number of the place in FAMOUS, its triangles]. */
function split(g) {
  const { index, names, ends } = g, out = [], more = { position: [], wall: [], look: [], spot: [] }, size = { position: 3, wall: 4, look: 4, spot: 2 }, count = g.position.length / 3; let n = count, at = 0, stay = 0, room = index.length; for (const { name } of FAMOUS) { const i = names.indexOf(name); if (i >= 0) room += ends[i] - (ends[i - 1] || 0); } const left = new Uint32Array(room);   // cutting makes one triangle two at the most
  const get = (k, i, o) => i < count ? g[k][i * size[k] + o] : more[k][(i - count) * size[k] + o], between = (a, b, t) => { for (const k in more) for (let o = 0; o < size[k]; o++) more[k].push(get(k, a, o) + (get(k, b, o) - get(k, a, o)) * (k === 'wall' ? 0 : t)); return n++; };
  names.forEach((name, i) => {
    const own = FAMOUS.findIndex(p => p.name === name), p = FAMOUS[own], to = ends[i], low = [], cut = p?.cut ?? 1e4; if (!p) { left.set(index.subarray(at, to), stay); stay += to - at; at = to; ends[i] = stay; return; }
    for (; at < to; at += 3) {
      const t = [index[at], index[at + 1], index[at + 2]], h = t.map(k => g.position[k * 3 + 1]); if (g.wall[t[0] * 4 + 3] === 144 && !bare(p, t, g.position, 0, 0) || Math.min(...h) >= cut - .06) { left.set(t, stay); stay += 3; continue; } if (Math.max(...h) <= cut + .06) { low.push(...t); continue; }
      const under = [], over = []; for (let q = 0; q < 3; q++) { const a = t[q], b = t[(q + 1) % 3], ha = h[q], hb = h[(q + 1) % 3]; (ha > cut ? over : under).push(a); if (ha > cut !== hb > cut) { const m = between(a, b, (cut - ha) / (hb - ha)); under.push(m); over.push(m); } } for (let q = 2; q < under.length; q++) low.push(under[0], under[q - 1], under[q]); for (let q = 2; q < over.length; q++, stay += 3) left.set([over[0], over[q - 1], over[q]], stay);
    } ends[i] = stay; if (low.length) out.push([own, new Uint32Array(low)]);
  }); if (n > count) for (const k in more) { const v = new g[k].constructor(n * size[k]); v.set(g[k]); v.set(more[k], count * size[k]); free(g[k]); g[k] = v; } if (g.fine && n > count) { const v = new Uint8Array(n); v.set(g.fine); g.fine = v; } g.index = left.slice(0, stay); return out;
}
/** Triangles that show from far away, and those that don't. */
function coarse(list, fine) {
  if (!fine) return [list, new Uint32Array(0)]; let n = 0, a = 0, b = 0; for (let i = 0; i < list.length; i += 3) if (fine[list[i]]) n += 3; const large = new Uint32Array(list.length - n), small = new Uint32Array(n);
  for (let i = 0; i < list.length; i += 3) for (let k = 0, f = fine[list[i]]; k < 3; k++) if (f) small[b++] = list[i + k]; else large[a++] = list[i + k]; free(list); return [large, small];
}
/** Cuts a shape { position, wall, look, spot, index } into tiles of `size` metres with corners of their own, so that tiles out of view are skipped: a list of the same, each with its box (see boxOf) and a ball around it as [x, y, z, radius]. `ends` says where in the list of triangles each building ends. In each tile all walls come first, and its `runs` say whose they are; then follow the roofs, and at the end what is too small to see from far away, by the corners marked in `fine`.
 *  The simple walls of famous buildings become pieces of their own, with `famous` as their number in FAMOUS. `tight`: corners as whole numbers of 16 bits, counted in steps of `unit` metres from `at`, the tile's middle [x, z]. */
export function tiles(g, size, tight) {
  const own = g.names ? split(g) : [], { position: p, wall, look, spot, index: all, ends, fine } = g, lists = new Map(), mine = new Uint16Array(all.length / 3), to = new Int32Array(p.length / 3).fill(-1); let who = 0;
  for (let i = 0; i < all.length; i += 3) {
    const a = all[i] * 3, b = all[i + 1] * 3, c = all[i + 2] * 3, k = Math.floor((p[a] + p[b] + p[c]) / 3 / size) * 1000 + Math.floor((p[a + 2] + p[b + 2] + p[c + 2]) / 3 / size); let l = lists.get(k); if (!l) lists.set(k, l = { id: lists.size, n: 0 }); mine[i / 3] = l.id; if (ends) { while (i >= ends[who]) who++; if (l.who !== who) { l.who = who; (l.runs ||= []).push(l.n); } } l.n += 3;
  }
  const made = [...lists.values()]; for (const l of made) { l.list = new Uint32Array(l.n); l.n = 0; } for (let i = 0; i < all.length; i += 3) { const l = made[mine[i / 3]]; for (let q = 0; q < 3; q++) l.list[l.n++] = all[i + q]; }
  const piece = (list, begins, fine) => {
    const sorted = new Uint32Array(list.length), each = begins.map((from, i) => apart(p, list.subarray(from, begins[i + 1])).flatMap(l => coarse(l, fine))), runs = begins.map((from, i) => ({ box: boxOf(p, list.subarray(from, begins[i + 1])) })); let start = 0;
    for (const [k, at, many] of [[0, 'start', 'count'], [2, 'roof', 'roofs'], [1, 'ledge', 'ledges'], [3, 'rim', 'rims']]) each.forEach((v, i) => { sorted.set(v[k], start); runs[i][at] = start; runs[i][many] = v[k].length; start += v[k].length; free(v[k]); });
    let n = 0; const from = new Uint32Array(sorted.length), lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity]; for (let i = 0; i < sorted.length; i++) { const v = sorted[i]; if (to[v] < 0) { to[v] = n; from[n++] = v; for (let k = 0; k < 3; k++) { const c = p[v * 3 + k]; if (c < lo[k]) lo[k] = c; if (c > hi[k]) hi[k] = c; } } sorted[i] = to[v]; }
    const x = tight ? Math.round((lo[0] + hi[0]) / 2) : 0, z = tight ? Math.round((lo[2] + hi[2]) / 2) : 0, unit = tight ? UNIT : 1, wide = tight ? 4 : 3, t = { runs, box: boxOf(p, list), ball: [...lo.map((v, k) => ((v + hi[k]) / 2 - [x, 0, z][k]) / unit), Math.hypot(...lo.map((v, k) => hi[k] - v)) / 2 / unit], position: new (tight ? Int16Array : Float32Array)(n * wide), wall: new Uint8Array(n * 4), look: new Uint8Array(n * 4), spot: new (tight ? Int16Array : spot.constructor)(n * 2), index: n < 65535 ? new Uint16Array(sorted) : sorted }; if (tight) { t.at = [x, z]; t.unit = unit; }
    for (let i = 0; i < n; i++) { const v = from[i]; to[v] = -1; for (let k = 0; k < 4; k++) { t.wall[i * 4 + k] = wall[v * 4 + k]; t.look[i * 4 + k] = look[v * 4 + k]; }
      if (tight) { t.position[i * 4] = Math.round((p[v * 3] - x) / UNIT); t.position[i * 4 + 1] = Math.round(p[v * 3 + 1] / UNIT); t.position[i * 4 + 2] = Math.round((p[v * 3 + 2] - z) / UNIT); t.spot[i * 2] = Math.round((spot[v * 2] - x) / UNIT); t.spot[i * 2 + 1] = Math.round((spot[v * 2 + 1] - z) / UNIT); }
      else { for (let k = 0; k < 3; k++) t.position[i * 3 + k] = p[v * 3 + k]; t.spot[i * 2] = spot[v * 2]; t.spot[i * 2 + 1] = spot[v * 2 + 1]; } } free(from); free(list); if (t.index !== sorted) free(sorted); return t;
  };
  const out = [...own.map(([famous, l]) => ({ ...piece(l, [0]), famous })), ...made.map(({ list, runs = [0] }) => piece(list, runs, fine))]; for (const a of [p, wall, look, spot, all, fine, mine, to]) free(a); return out;   // at once, or the waste of 200 MB would wait for the next clearing up
}
