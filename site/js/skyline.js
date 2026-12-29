// The drawn buildings as one sees them from kilometres away: their heights in steps of a few metres, with the colours of the walls and roofs that cover most of them. Made in city-worker.js, tile by tile as tiling.js cut them. No three.js in here, which workers can't load.
import { grid, houses, walls } from './casts.js';
import { SECTORS, sector } from './bytes.js';

const SIDE = 8, STEP = 8;
/** The level parts of a grid of heights (see grid() in casts.js) as rectangles: [column, row, wide, deep, height, face]. */
function lids({ nu, nw, W, H, by }, faces) {
  const out = [], done = new Uint8Array(H.length); for (let j = 1; j <= nw; j++) for (let i = 1; i <= nu; i++) {
    const k = j * W + i, h = H[k]; if (done[k] || !h) continue; const id = faces[by[k]][7], same = q => !done[q] && Math.abs(H[q] - h) <= STEP && H[q] && faces[by[q]][7] === id; let wide = 1, deep = 1, top = h; while (i + wide <= nu && same(k + wide)) wide++;
    more: while (j + deep <= nw) { for (let q = 0; q < wide; q++) if (!same(k + deep * W + q)) break more; deep++; } for (let r = 0; r < deep; r++) for (let q = 0; q < wide; q++) { done[k + r * W + q] = 1; top = Math.max(top, H[k + r * W + q]); } out.push([i - 1, j - 1, wide, deep, top, by[k]]);
  } return out;
}
const largest = (faces, n) => faces.length > n ? faces.sort((a, b) => b[6] - a[6]).slice(0, n) : faces;
/** The heights in squares of SIDE metres: in each the second highest of four places, so that a narrow wing counts and a chimney does not. */
function coarse(F, faces) {
  const G = grid(F, faces, SIDE / 2, 2); if (!G) return null; const { W: w, H: fine, by: from, put } = G, nu = G.nu / 2, nw = G.nw / 2, W = nu + 2, H = new Float32Array(W * (nw + 2)), by = new Int32Array(W * (nw + 2)).fill(-1);
  for (let j = 0; j < nw; j++) for (let i = 0; i < nu; i++) { const a = (2 * j + 1) * w + 2 * i + 1, k = [a, a + 1, a + w, a + w + 1].sort((p, q) => fine[q] - fine[p])[1], at = (j + 1) * W + i + 1; H[at] = fine[k]; by[at] = from[k]; }
  return { nu, nw, W, H, by, du: G.du * 2, dw: G.dw * 2, put: (u, v) => put(u * 2, v * 2) };
}
/** Fills what is one square wide between higher parts of houses that are not very tall, such as light courts, and takes off single squares that stand out a little. */
function smooth({ nu, nw, W, H, by }) {
  for (const [a, b, of, on] of [[1, W, nu, nw], [W, 1, nw, nu]]) for (let j = 1; j <= on; j++) for (let i = 2; i < of; i++) { const k = i * a + j * b, l = H[k - a] < H[k + a] ? k - a : k + a; if (H[l] < 45 && H[l] - H[k] > STEP) { H[k] = H[l]; by[k] = by[l]; } }
  for (let j = 1; j <= nw; j++) for (let i = 1; i <= nu; i++) { const k = j * W + i, l = [k - 1, k + 1, k - W, k + W].reduce((a, b) => H[b] > H[a] ? b : a); if (H[l] && H[k] > H[l] && H[k] - H[l] < 15) { H[k] = H[l]; by[k] = by[l]; } }
}
/** The colour of a style from so far away that walls and windows melt together, and whether two of these look different. */
const melt = s => { const glass = (s[5] - s[4]) * (s[7] - s[6]); return [0, 1, 2].map(k => Math.sqrt(s[8 + k] + (s[16 + k] - s[8 + k]) * glass)); }, apart = (a, b) => Math.max(...a.map((v, k) => Math.abs(v - b[k]))) > .06;
/** `whose`: for each square its tiles, and for each of those the buildings in it, by their number in the list. Returns for each square { position, wall, look, spot, index } as icons() in city-worker.js does, or null where nothing stands. `starts` says where in the index each tile begins, with the end of the last. */
export function skyline(list, v, last, styles, whose) {
  const melted = styles.map(melt), shapes = whose.map(tiles => ({ P: [], W: [], L: [], A: [], O: [], I: tiles.map(() => Array.from({ length: SECTORS + 1 }, () => [])) })), where = list.map(() => new Map()); whose.forEach((tiles, t) => tiles.forEach((l, i) => { for (const k of l) { const m = where[k], s = shapes[t]; if (!m.has(s)) m.set(s, []); m.get(s).push(s.I[i]); } }));
  houses(list, v, last, ({ ox, oy, tall, F, faces, feet, k }) => {
    if (!where[k].size) return; const G = coarse(F, faces); if (G) smooth(G); const w = G ? walls(G, STEP) : []; let round = 0; for (let i = 0; i < w.length; i += 6) round += Math.hypot(w[i] - w[i + 2], w[i + 1] - w[i + 3]) * (w[i + 4] < tall * .5 ? .5 : 1);
    /** One flat face with its corners as [x, y, z], facing (nx, ny, nz), in style `id`: the same numbers as in icons(). */
    const face = (id, c, nx, ny, nz, side = SECTORS) => {
      const l = Math.hypot(nx, nz) || 1, size = Math.hypot(nx, ny, nz), tx = -nz / l, tz = nx / l; let least = 1e9, most = -1e9, peak = 0; for (const [x, y, z] of c) { const u = (x - ox) * tx + (z + oy) * tz; least = Math.min(least, u); most = Math.max(most, u); peak = Math.max(peak, y); }
      const s = styles[id], bay = s[0], bays = Math.max(1, Math.round((most - least) / bay)); let fit = (most - least) / bays / bay; if (fit < (s[19] > .5 ? .02 : .45)) fit = 0; fit = Math.min(3.98, fit); const wide = Math.floor(fit * 64), rest = Math.min(63, Math.round((fit * 64 - wide) * 64)) * 4, way = Math.round(Math.atan2(nz, nx) / Math.PI * 128 + 256) & 255;
      for (const [{ P, W, L, A, O }, lists] of where[k]) { const q = P.length / 3; for (const [x, y, z] of c) { P.push(x, y, z); O.push(k + 1); A.push(ox + tx * least, -oy + tz * least); W.push(...id ? [wide, rest, way, 160] : [176, 171, 162, 144]); L.push(Math.abs(ny) > .97 * size ? 236 : 225, Math.min(255, (peak - y) / 2), id & 255, id >> 8); } for (const l of lists) for (let i = 2; i < c.length; i++) l[side].push(q, q + i - 1, q + i); }
    }, corners = ([from, n]) => Array.from({ length: n }, (_, i) => [F[(from + i) * 3], F[(from + i) * 3 + 1], F[(from + i) * 3 + 2]]), whole = f => face(f[7], corners(f), f[2], f[3], f[4]);
    if (!G || !(feet > .3 * round)) { const l = faces.filter(f => f[6] > 60 && f[1] < 9); for (const f of l.length ? l : largest(faces, 200)) whole(f); return; }   // on legs, or no walls at all
    if (tall > 200) { const l = faces.filter(f => f[6] > 40), area = l => l.reduce((n, f) => n + f[6], 0); if (l.reduce((n, f) => n + f[1] - 2, 0) < 2100 && area(l) > .75 * area(faces)) { for (const f of l) whole(f); return; } }   // the towers that everybody knows keep all but their small faces
    if (tall > 25) {   // squares make stairs of steep roofs and of large leaning walls: such a building keeps its large faces
      let cells = 0, steep = 0, area = 0, large = 0, walls = 0, lean = 0, n = 0; for (let q = 0; q < G.H.length; q++) if (G.H[q]) { cells++; const f = faces[G.by[q]]; if (Math.abs(f[3]) < .92 * f[6]) steep++; }
      for (const f of faces) { const up = Math.abs(f[3]) / f[6]; area += f[6]; if (up < .5) { walls += f[6]; if (up > .02 && f[6] > 300) lean += f[6]; } if (f[6] > 40 && f[1] < 12) { large += f[6]; n += f[1] - 2; } }
      if ((steep > .2 * cells || lean > .2 * walls) && large > .7 * area && n < 500) { const rest = []; for (const f of faces) if (f[6] > 40 && f[1] < 12) whole(f); else if (F[f[0] * 3 + 1] > .6 * tall) rest.push(f); for (const f of largest(rest, 40)) whole(f); return; }
    }
    const [x0, z0] = G.put(0, 0), [x1, z1] = G.put(1, 0), side = [x1 - x0, z1 - z0].map(q => q / Math.hypot(x1 - x0, z1 - z0)), ways = [side, side.map(q => -q), [-side[1], side[0]], [side[1], -side[0]]], hung = [[], [], [], []];
    for (const f of faces) if (f[7] && Math.abs(f[3]) < .95 * f[6]) {   // the walls and steep roofs on each side: [style, how much wall, how far out, from, to, foot, top]
      const a = f[2] * side[0] + f[4] * side[1], b = f[4] * side[0] - f[2] * side[1], way = Math.abs(a) > Math.abs(b) ? a > 0 ? 0 : 1 : b > 0 ? 2 : 3, [c, d] = ways[way], at = [0, 1e9, -1e9, 1e9, -1e9]; for (let i = f[0] * 3; i < (f[0] + f[1]) * 3; i += 3) { const x = F[i], y = F[i + 1], z = F[i + 2], u = z * c - x * d; at[0] += (x * c + z * d) / f[1]; at[1] = Math.min(at[1], u); at[2] = Math.max(at[2], u); at[3] = Math.min(at[3], y); at[4] = Math.max(at[4], y); }
      if (at[4] - at[3] > 1) hung[way].push([f[7], Math.hypot(f[2], f[4]), ...at]);
    }
    if (!hung.some(l => l.length)) { for (const f of faces) whole(f); return; }
    /** Which style stands best for a stretch of wall between two heights, and how far down its faces there reach: [style, foot], or null. */
    const sum = new Map(), main = (way, out, a, b, low, high) => {
      sum.clear(); for (const [id, size, at, from, to, foot, top] of hung[way]) { const up = Math.min(high, top) - Math.max(low, foot); if (up <= 0) continue; const off = (at - out) / SIDE, n = size * up / (top - foot) * Math.max(.02, (Math.min(b, to) - Math.max(a, from)) / Math.max(1, to - from)) / (1 + off * off), l = sum.get(id); if (l) { l[0] += n; l[1] += n * foot; } else sum.set(id, [n, n * foot]); }
      let all = 0, most = 1e9, best = null; const mean = [0, 0, 0]; for (const [id, [n]] of sum) { all += n; melted[id].forEach((v, k) => mean[k] += n * v); } for (const [id, [n, foot]] of sum) if (n > .15 * all) { const far = Math.hypot(...melted[id].map((v, k) => v - mean[k] / all)); if (far < most) { most = far; best = [id, foot / n]; } } return best;   // of those that cover enough of it, the one nearest to the colour of the whole stretch
    }, most = hung.flat().reduce((p, q) => q[1] > p[1] ? q : p)[0];
    for (let i = 0; i < w.length; i += 6) {
      const x = w[i], z = w[i + 1], X = w[i + 2], Z = w[i + 3], h = w[i + 4], way = w[i + 5], [c, d] = ways[way], out = x * c + z * d, u = z * c - x * d, U = Z * c - X * d, a = Math.min(u, U), b = Math.max(u, U), put = (id, low, high) => face(id, [[x, low, z], [X, low, Z], [X, high, Z], [x, high, z]], c, 0, d, sector(c, d));
      const top = main(way, out, a, b, h - STEP, h), from = top?.[1] > 5 && h - top[1] > 5 ? top[1] : 0, rest = main(way, out, a, b, from ? from - 40 : h - 40, from || h) || top || [most];
      if (from && apart(melted[top[0]], melted[rest[0]])) { put(top[0], from, h); put(rest[0], 0, from); } else put(rest[0], 0, h);   // a crown or a steep roof of its own colour
    }
    for (const [i, j, wide, deep, h, f] of lids(G, faces)) face(faces[f][7], [[i, j], [i, j + deep], [i + wide, j + deep], [i + wide, j]].map(q => { const [x, z] = G.put(...q); return [x, h, z]; }), 0, 1, 0);
    const { nu, nw, W, H, du, dw } = G, under = (x, z) => {   // the highest square around this place
      const i = Math.floor(((x - x0) * side[0] + (z - z0) * side[1]) / du), j = Math.floor(((z - z0) * side[0] - (x - x0) * side[1]) / dw); let top = 0; for (let b = Math.max(0, j - 1); b <= Math.min(nw - 1, j + 1); b++) for (let a = Math.max(0, i - 1); a <= Math.min(nu - 1, i + 1); a++) top = Math.max(top, H[(b + 1) * W + a + 1]); return top;
    };
    const more = []; if (tall > 10) for (const f of faces) if (!f[5]) {   // spires, steeples and masts are too thin for the squares
      let a = 1e9, b = -1e9, d = 1e9, e = -1e9, g = 1e9, h = -1e9; for (let i = f[0] * 3; i < (f[0] + f[1]) * 3; i += 3) { a = Math.min(a, F[i]); b = Math.max(b, F[i]); d = Math.min(d, F[i + 1]); e = Math.max(e, F[i + 1]); g = Math.min(g, F[i + 2]); h = Math.max(h, F[i + 2]); }
      const thin = Math.hypot(b - a, h - g) < (tall > 150 ? 14 : 9), out = e - under((a + b) / 2, (g + h) / 2);
      if (out > STEP && tall >= 45 && e > (thin && tall > 150 ? .72 : .88) * tall && (thin ? e - d > 8 : f[6] > 40)) whole(f); else if (out > Math.max(6, .25 * tall)) more.push(f);
    } for (const f of largest(more, 24)) whole(f);
  });
  return shapes.map(({ P, W, L, A, O, I }) => {
    if (!P.length) return null; let at = 0; const starts = I.map(t => { const own = t.map(l => (at += l.length) - l.length); own.push(at); return own; }), index = new (P.length < 196608 ? Uint16Array : Uint32Array)(at); I.forEach((t, i) => t.forEach((l, k) => index.set(l, starts[i][k])));
    return { position: new Float32Array(P), wall: new Uint8Array(W), look: new Uint8Array(L), spot: new Float32Array(A), home: new Uint16Array(O), index, starts };
  });
}
