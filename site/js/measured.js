// The city's own small houses as the laser scan of 2017 saw them (NOAA, New York City, public domain; about 13 points a square metre), where the city's 3-D model of 2014 has them wrong or has less: roofs of another form or height, higher and lower pieces, one roof over a pair of houses, gables across the ridge, dormers, porches.
// tools/shapes/small-scan.py fetches the points, small-shapes.mjs fits the shapes and packs them into site/data/j/. On computers only; without those files the houses look as the city's model has them.
// Measured: all of that, to about 0.2 m. Made up: the windows of dormers, how thick a porch's roof is, and what stands under it (small-houses.js).
import { SHINGLE } from './low-houses.js';
import { free } from './bytes.js';
const { min, max, hypot, PI } = Math, BLIND = 32, PANE = [44, 52, 60], TRIM = [205, 203, 197], THICK = .24;

/** Tells houses with the same first corner apart: by the number of corners of the first part and where the second one is. */
export const mark = (n, dx, dy) => n * 7 + dx * 31 + dy * 17 & 255;
/** What small-shapes.mjs packs, as lists. A house is found by its first corner (decimetres) and mark(). `parts` have the form of read() in shapes.js, from the first corner of each house on; 0 parts: the model's own stay. */
export function unpacked(b) {
  const [H, R, C, F, S, O, D, A] = new Uint32Array(b.slice(0, 32).buffer); let at = 32; const one = n => b.subarray(at, at += n), two = n => { const lo = one(n), hi = one(n), out = new Int32Array(n); for (let i = 0; i < n; i++) out[i] = lo[i] | hi[i] << 8; return out; }, signed = n => { const v = two(n); for (let i = 0; i < n; i++) v[i] = v[i] & 1 ? -(v[i] + 1 >> 1) : v[i] >> 1; return v; };
  const j = { x: signed(H), y: signed(H), mark: one(H), many: one(H), dormers: one(H), porches: one(H), n: one(R), kind: one(R), top: two(R), dx: signed(C), dy: signed(C), edge: one(Math.ceil(C / 4)), foot: two(F), eaves: two(S), rise: one(S), over: [signed(O), signed(O)], dormer: { part: one(D), x: signed(D), y: signed(D), half: one(D), top: one(D) }, porch: { x: signed(A), y: signed(A), way: two(A), half: one(A), deep: one(A), top: one(A), low: one(A), street: one(A) } }; if (at !== b.length) throw new Error('These shapes are not packed as expected'); return j;
}

/** The square `d` (from read() in shapes.js) with the measured houses `j` in it. Adds `over`: for some parts the four corners over which their roof is laid, by the part's number; `extra`: dormers and porches by the house's number, in metres. */
export function remade(d, j) {
  const own = new Map(); for (let h = 0, x = 0, y = 0, r = 0, c = 0, f = 0, s = 0, o = 0, dd = 0, a = 0, cc = 0; h < j.x.length; h++) {
    x += j.x[h]; y += j.y[h]; own.set(name(x, y, j.mark[h]), { h, x, y, r, c, f, s, o, dd, a }); for (let k = 0; k < j.many[h]; k++, r++) { c += j.n[r]; if (j.kind[r] & 7) s++; if (j.kind[r] & 128 && j.kind[r] & 7) o += 3; for (; cc < c; cc++) if ((j.edge[cc >> 2] >> (cc & 3) * 2 & 3) === 2) f++; } dd += j.dormers[h]; a += j.porches[h];
  }
  const B = d.roofs.length, R = d.n.length + j.n.length, C = d.x.length + j.dx.length, F = d.foot.length + j.foot.length, S = d.rise.length + j.rise.length, e = { ...d, roofs: new Uint8Array(B), n: new Int32Array(R), top: new Int32Array(R), kind: new Uint8Array(R), x: new Int32Array(C), y: new Int32Array(C), edge: new Uint8Array(Math.ceil(C / 4)), foot: new Int32Array(F), eaves: new Int32Array(S), rise: new Uint8Array(S), on: d.on.slice(), over: new Map(), extra: new Map() };
  let r = 0, c = 0, f = 0, s = 0, t = 0, R2 = 0, C2 = 0, F2 = 0, S2 = 0, bx = 0, by = 0; const edge = (l, i) => l[i >> 2] >> (i & 3) * 2 & 3, put = v => { e.edge[C2 >> 2] |= v << (C2 & 3) * 2; };
  for (let b = 0; b < B; b++) {
    const many = d.roofs[b], r0 = r, x0 = d.x[c], y0 = d.y[c]; bx += x0; by += y0; const m = own.get(name(bx, by, mark(d.n[r], d.x[c + 1], d.y[c + 1]))), fresh = m && j.many[m.h];
    if (fresh) {
      let q = m.c, g = m.f, v = m.s, o = m.o; e.roofs[b] = fresh; const rings = d.many[b] ? [] : null;
      for (let k = 0; k < fresh; k++) {
        const p = m.r + k, n = j.n[p], kind = j.kind[p]; e.n[R2] = n; e.top[R2] = j.top[p]; const over = kind & 7 && kind & 128; e.kind[R2] = over ? kind & 127 : kind; let fx = 0, fy = 0, X = bx, Y = by; const xs = [], ys = [];
        for (let i = 0; i < n; i++, q++, C2++) { const first = !k && !i, w = edge(j.edge, q); e.x[C2] = first ? x0 : j.dx[q]; e.y[C2] = first ? y0 : j.dy[q]; put(w); if (w === 2) e.foot[F2++] = j.foot[g++]; if (i === 3 && n === 4) { X = xs[0] + xs[2] - xs[1] + j.dx[q]; Y = ys[0] + ys[2] - ys[1] + j.dy[q]; } else { X += j.dx[q]; Y += j.dy[q]; } if (!i) { fx = X; fy = Y; } xs.push(X); ys.push(Y); }
        if (kind & 7) { e.eaves[S2] = j.eaves[v]; e.rise[S2++] = j.rise[v++]; } if (over) { const [x, y] = j.over, U = [0, 1, 2].map(i => fx + x[o + i]), V = [0, 1, 2].map(i => fy + y[o + i]); o += 3; e.over.set(R2, [[...U, U[0] + U[2] - U[1]], [...V, V[0] + V[2] - V[1]]]); } R2++; rings?.push([xs, ys]);
      }
      for (let i = r0; i < r0 + many; i++) { for (let q = 0; q < d.n[i]; q++, c++) if (edge(d.edge, c) === 2) f++; if (d.kind[i] & 7) s++; } r += many; if (rings) for (let i = t; i < t + d.many[b]; i++) if (d.on[i] !== 255) e.on[i] = max(0, rings.findIndex(([X, Y]) => within(X, Y, bx + d.tx[i], by + d.ty[i])));
    } else {
      e.roofs[b] = many; for (let k = 0; k < many; k++, r++, R2++) { e.n[R2] = d.n[r]; e.top[R2] = d.top[r]; e.kind[R2] = d.kind[r]; for (let i = 0; i < d.n[r]; i++, c++, C2++) { const w = edge(d.edge, c); e.x[C2] = d.x[c]; e.y[C2] = d.y[c]; put(w); if (w === 2) e.foot[F2++] = d.foot[f++]; } if (d.kind[r] & 7) { e.eaves[S2] = d.eaves[s]; e.rise[S2++] = d.rise[s++]; } }
    }
    t += d.many[b]; if (m && (j.dormers[m.h] || j.porches[m.h])) { const D = j.dormer, A = j.porch; e.extra.set(b, { dormers: Array.from({ length: j.dormers[m.h] }, (_, i) => { const q = m.dd + i, w = D.part[q]; return { part: w & 31, slope: w >> 6 & 1, wall: w >> 7, x: (bx + D.x[q]) / 10, y: (by + D.y[q]) / 10, half: D.half[q] / 20, top: D.top[q] / 10 }; }), porches: Array.from({ length: j.porches[m.h] }, (_, i) => { const q = m.a + i; return { x: (bx + A.x[q]) / 10, y: (by + A.y[q]) / 10, way: A.way[q] / 65535 * 2 * PI, half: A.half[q] / 20, deep: A.deep[q] / 20, top: A.top[q] / 20, low: A.low[q] / 20, street: A.street[q] }; }) }); }
  }
  const cut = (k, n) => { const v = e[k]; e[k] = v.slice(0, n); free(v); }; for (const k of ['n', 'top', 'kind']) cut(k, R2); for (const k of ['x', 'y']) cut(k, C2); cut('foot', F2); for (const k of ['eaves', 'rise']) cut(k, S2); return e;
}
const name = (x, y, mark) => (x * 65536 + y) * 256 + mark, within = (X, Y, x, y) => { let c = false; for (let q = 0, e = X.length - 1; q < X.length; e = q++) if (Y[q] > y !== Y[e] > y && x < (X[e] - X[q]) * (y - Y[q]) / (Y[e] - Y[q]) + X[q]) c = !c; return c; };

/** Puts a dormer or a gable `g` on the roof with the planes `P` into the triangles `to` of a pile (shapes.js). `wall`: its colour, of four numbers. */
export function dormer(pile, to, P, g, wall) {
  let p = P[0], foot = Infinity; for (const q of P) { const h = q[0] + q[1] * g.x + q[2] * g.y; if (h < foot) { foot = h; p = q; } } const r = hypot(p[1], p[2]); if (r < .08) return; const ox = -p[1] / r, oy = -p[2] / r, k = g.slope ? max(.45, r) : 0, top = g.top; if (top - foot < .5) return;
  const h = k ? min(g.half, (top - foot) / k) : g.half, te = top - k * h, o = .2, out = g.wall ? .03 : 0, back = z => max(0, (z - foot) / r), b = pile.brush, own = b.rgb, front = b.front, at = (i, j, z, share) => pile.corner((g.x - oy * i - ox * j) * 10, (g.y + ox * i - oy * j) * 10, z, share), tri = (...v) => to.push(...v);
  b.front = BLIND; b.rgb = wall; const low = min(foot, te), A = at(-h, -out, low, .8), B = at(h, -out, low, .8), side = te - foot > .15; let c = B, d = A;
  if (side) { c = at(h, -out, te, .9); d = at(-h, -out, te, .9); tri(A, B, c, A, c, d); } if (k) tri(d, c, at(0, -out, top, .95));
  if (side) { tri(at(-h, back(te), te, .9), at(-h, 0, low, .8), at(-h, 0, te, .9)); tri(at(h, back(te), te, .9), at(h, 0, te, .9), at(h, 0, low, .8)); }
  if (k) { const w = .14, l = te - k * w + .03, T0 = at(0, -o, top + .03, 1), T1 = at(0, back(top), top + .03, 1), L0 = at(-h - w, -o, l, 1), L1 = at(-h - w, back(l), l, 1), R0 = at(h + w, -o, l, 1), R1 = at(h + w, back(l), l, 1); tri(L0, T0, T1, L0, T1, L1, T0, R0, R1, T0, R1, T1); }
  else { const L0 = at(-h - .1, -o, top, 1), R0 = at(h + .1, -o, top, 1), R1 = at(h + .1, back(top), top, 1), L1 = at(-h - .1, back(top), top, 1); tri(L0, R0, R1, L0, R1, L1); }
  const room = (k ? te + (top - te) * .5 : te - .12) - low; if (room > .7) { const tall = min(1.2, room - .2), z = low + (room - tall) * .6, many = !k && h > 1.5 ? min(4, Math.floor(h / .75)) : 1, w = min(.45, h * .55); for (let q = 0; q < many; q++) { const m = many > 1 ? (q + .5) / many * 2 * h - h : 0; for (const [e, off, rgb] of [[.09, .02, TRIM], [0, .04, PANE]]) { b.rgb = [...rgb, SHINGLE * 16]; const v = [[-w - e, z - e], [w + e, z - e], [w + e, z + tall + e], [-w - e, z + tall + e]].map(([i, u]) => at(m + i, -out - off, u, .9)); tri(v[0], v[1], v[2], v[0], v[2], v[3]); } } }   // its windows, made up
  b.rgb = own; b.front = front;
}
/** The roof of a porch, or an awning on posts: a slab that leans against the wall. */
export function porch(pile, to, g) {
  const ox = Math.cos(g.way), oy = Math.sin(g.way), b = pile.brush, own = b.rgb, front = b.front, { half: h, deep: D, top, low } = g, at = (i, j, z) => pile.corner((g.x - oy * i + ox * j) * 10, (g.y + ox * i + oy * j) * 10, z, 1), all = [[-h, D, low], [h, D, low], [h, -.1, top], [-h, -.1, top]]; b.front = 0; b.rgb = [...TRIM, SHINGLE * 16];
  const [A, B, C, E] = all.map(v => at(...v)), [a, b2, c, e] = all.map(([i, j, z]) => at(i, j, z - THICK)); to.push(A, B, C, A, C, E, a, b2, B, a, B, A, e, a, A, e, A, E, b2, c, C, b2, C, B, e, c, b2, e, b2, a); b.rgb = own; b.front = front;
}
