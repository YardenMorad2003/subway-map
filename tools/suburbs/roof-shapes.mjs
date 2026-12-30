// Works out from the points of the federal laser scan (kept by tools/suburbs/roof-scan.py) of which blocks every house outside the city is made, and which roof each block has.
//   node tools/suburbs/roof-shapes.mjs WORK site/data [square ...]        writes site/data/q/, see below at pack()
import fs from 'fs'; import { blocks, unzip } from '../../site/js/shapes.js'; import { ring } from '../../site/js/cut.js'; import { frame } from '../../site/js/low-houses.js';
const { abs, min, max, round, floor, ceil } = Math;
/** The lists of an .npz file that was not compressed. */
export function npz(path) {
  const b = fs.readFileSync(path), out = {}; let at = b.readUInt32LE(b.length - 6);
  while (b.readUInt32LE(at) === 0x02014b50) {
    const n = b.readUInt16LE(at + 28), name = b.toString('latin1', at + 46, at + 46 + n).replace('.npy', ''), from = b.readUInt32LE(at + 42), data = from + 30 + b.readUInt16LE(from + 26) + b.readUInt16LE(from + 28), head = b.readUInt16LE(data + 8), text = b.toString('latin1', data + 10, data + 10 + head), many = text.match(/'shape': \(([^)]*)\)/)[1].split(',').filter(v => v.trim()).reduce((a, v) => a * +v, 1);
    const T = text.includes("f4'") ? Float32Array : text.includes("u4'") ? Uint32Array : Uint8Array, start = data + 10 + head; out[name] = new T(b.buffer.slice(b.byteOffset + start, b.byteOffset + start + many * T.BYTES_PER_ELEMENT)); at += 46 + n + b.readUInt16LE(at + 30) + b.readUInt16LE(at + 32);
  }
  return out;
}
const median = a => { if (!a.length) return 0; a = Float64Array.from(a).sort(); return a[a.length >> 1]; };
const E = new Float64Array(4096), T = new Float64Array(4096), F = new Float64Array(4096);
/** z = top - slope * f, with little weight for what lies far off (trees, chimneys, walls): [top, slope, middle of the error, of which nothing counts more than a metre]. */
export function line(f, z, n, least) {
  let lo = Infinity, hi = -Infinity, a, b = 0; for (let i = 0; i < n; i++) { if (f[i] < lo) lo = f[i]; if (f[i] > hi) hi = f[i]; }
  if (hi - lo < .5) a = median(z.subarray(0, n)); else {   // a first guess that some spoiled points don't move: the middle heights in four steps of f
    const q = [[], [], [], []], k = 4 / (hi - lo); for (let i = 0; i < n; i++) q[min(3, (f[i] - lo) * k | 0)].push(z[i]); const P = [], s = []; q.forEach((v, i) => { if (v.length > 1) P.push([lo + (i + .5) / k, median(v)]); }); for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) s.push((P[i][1] - P[j][1]) / (P[j][0] - P[i][0])); b = max(least, median(s)); a = median(P.map(p => p[1] + b * p[0]));
  }
  for (let k = 0, w = 1.6; k < 5; k++, w = max(.45, w * .6)) {   // each time points further off than w count less
    let S = 0, X = 0, Z = 0, XX = 0, XZ = 0; for (let i = 0; i < n; i++) { const t = (z[i] - a + b * f[i]) / w, u = t < 1 && t > -1 ? (1 - t * t) * (1 - t * t) : 0; S += u; X += u * f[i]; Z += u * z[i]; XX += u * f[i] * f[i]; XZ += u * f[i] * z[i]; }
    if (S < 4) break; const d = S * XX - X * X; b = hi - lo > .5 && d > 1e-6 * S * S ? max(least, -(S * XZ - X * Z) / d) : 0; a = (Z + b * X) / S;
  }
  let err = 0; for (let i = 0; i < n; i++) { const e = abs(z[i] - a + b * f[i]); err += e < 1 ? e : 1; } return [a, b, err / n];
}
export const FLAT = 0, ALONG = 1, ACROSS = 2, HIP = 3, EAST = 4, WEST = 5, NORTH = 6, SOUTH = 7, NONE = 8;   // flat; a ridge along u, or along v; a hip; a lean-to that is highest at the end of u or v where these are large (EAST, NORTH) or small; nothing there
/** The best roof over a rectangle [u0, u1, v0, v1] from the points `at` (their numbers): { box, form, eaves, slope, err: the sum of the errors, n }. */
function fit(box, u, v, z, at) {
  const [a, b, c, d] = box, um = (a + b) / 2, vm = (c + d) / 2, L = (b - a) / 2, W = (d - c) / 2, n = at.length; if (!n) return { box, form: NONE, eaves: 0, slope: 0, err: 0, n }; for (let i = 0; i < n; i++) T[i] = z[at[i]];
  const m = median(T.subarray(0, n)); let low = 0; for (let i = 0; i < n; i++) low += min(1, abs(T[i])); let best = { box, form: NONE, eaves: 0, slope: 0, err: low, n }; if (m < 1.3) return best;
  const take = (form, half, more, least = .1) => { let [top, slope, err] = line(F, T, n, least); err = err * n + more * n; if (err < best.err) { let e = top - slope * half; if (form >= EAST) { if (slope < 0) { form++; slope = -slope; } e = top - slope * half; } best = { box, form, eaves: e, slope, err, n }; } };
  for (let i = 0; i < n; i++) F[i] = 0; take(FLAT, 0, 0, 0); if (min(L, W) < 1.1) return best;
  for (let i = 0; i < n; i++) F[i] = um - u[at[i]]; take(EAST, L, .03, -9); for (let i = 0; i < n; i++) F[i] = vm - v[at[i]]; take(NORTH, W, .03, -9); if (min(L, W) < 1.5) return best;
  for (let i = 0; i < n; i++) F[i] = abs(v[at[i]] - vm); take(ALONG, W, .02); for (let i = 0; i < n; i++) F[i] = abs(u[at[i]] - um); take(ACROSS, L, .02); if (max(L, W) > 14 && min(L, W) > 9) return best;
  for (let i = 0; i < n; i++) F[i] = max(abs(v[at[i]] - vm) + min(0, L - W), abs(u[at[i]] - um) + min(0, W - L), 0); take(HIP, min(L, W), .03); return best;
}
/** Where a rectangle is best cut in two: places where the height jumps, along u (axis 0) and v, the clearest first. */
export function jumps([a, b, c, d], u, v, z, at) {
  const out = []; for (const axis of [0, 1]) {
    const p = axis ? v : u, q = axis ? u : v, from = axis ? c : a, to = axis ? d : b, q0 = axis ? a : c, q1 = axis ? b : d, N = floor((to - from) / .5), M = max(1, floor((q1 - q0) / 1)); if (N < 6) continue; const s = new Float64Array(N * M), n = new Float64Array(N * M);
    for (const k of at) { const i = floor((p[k] - from) / (to - from) * N), j = floor((q[k] - q0) / (q1 - q0) * M); if (i < 0 || j < 0 || i >= N || j >= M) continue; s[i * M + j] += max(0, z[k]); n[i * M + j]++; }
    const g = new Float64Array(N); for (let i = 2; i <= N - 2; i++) { let sum = 0; for (let j = 0; j < M; j++) { const lo = i * M + j, l = n[lo - M] + n[lo - 2 * M], h = n[lo] + n[lo + M]; if (l && h) sum += max(0, min(3, abs((s[lo - M] + s[lo - 2 * M]) / l - (s[lo] + s[lo + M]) / h)) - .75); } g[i] = sum / M; }
    for (let i = 2; i <= N - 2; i++) if (g[i] > .22 && g[i] >= g[i - 1] && g[i] >= (g[i + 1] || 0)) out.push([g[i], axis, from + i * (to - from) / N]);
  }
  return out.sort((x, y) => y[0] - x[0]).slice(0, 5);
}
/** The blocks of a house: cut where that makes the errors clearly smaller, up to `left` blocks. */
function split(whole, u, v, z, at, left, all) {
  if (left < 2 || whole.n < 24 || whole.err < whole.n * .13) return [whole]; let best = null, gain = max(whole.err * .16, all * .012);
  for (const [, axis, c0] of jumps(whole.box, u, v, z, at)) for (const c of [c0 - .25, c0 + .25]) {
    const p = axis ? v : u, A = [...whole.box], B = [...whole.box]; A[axis * 2 + 1] = c; B[axis * 2] = c; if (A[axis * 2 + 1] - A[axis * 2] < 1 || B[axis * 2 + 1] - B[axis * 2] < 1) continue;
    const one = [], two = []; for (const k of at) (p[k] < c ? one : two).push(k); if (one.length < 6 || two.length < 6) continue; const f = fit(A, u, v, z, one), g = fit(B, u, v, z, two), won = whole.err - f.err - g.err; if (won > gain) { gain = won; best = [f, g, one, two]; }
  }
  if (!best) return [whole]; const [f, g, one, two] = best, big = f.err > g.err, first = split(big ? f : g, u, v, z, big ? one : two, left - 1, all); return [...first, ...split(big ? g : f, u, v, z, big ? two : one, left - first.length, all)];
}
/** How high a block's roof is at (x, y), or nothing outside of it. */
export function height({ box: [a, b, c, d], form, eaves, slope }, x, y) {
  if (form === NONE || x < a || x > b || y < c || y > d) return 0; const e = min(x - a, b - x), f = min(y - c, d - y); return eaves + slope * [0, f, e, min(e, f), x - a, b - x, y - c, d - y][form];
}
const wide = ([a, b, c, d]) => min(b - a, d - c), size = ([a, b, c, d]) => (b - a) * (d - c), inside = (r, x, y) => { let odd = false; for (let i = 0, j = r.length - 2; i < r.length; j = i, i += 2) if (r[i + 1] > y !== r[j + 1] > y && x < (r[j] - r[i]) * (y - r[i + 1]) / (r[j + 1] - r[i + 1]) + r[i]) odd = !odd; return odd; };
/** Gables across the ridge of a block and dormers: where the points stand above its roof. Up to `most` of { side: 0 towards large v (or u), 1 towards small, 2 both; mid: along the ridge; half: half as wide; front: how far from the ridge its face stands, as a share; top; slope: 0 for a dormer with a flat top }. */
function gables(p, u, v, z, at, most) {
  const out = []; if (p.form < ALONG || p.form > HIP || wide(p.box) < 4) return out; const along = p.form === ALONG || p.form === HIP && p.box[1] - p.box[0] >= p.box[3] - p.box[2], [a, b, c, d] = along ? p.box : [p.box[2], p.box[3], p.box[0], p.box[1]], ym = (c + d) / 2, W = (d - c) / 2, X = along ? u : v, Y = along ? v : u;
  let now = at.map(k => height(p, u[k], v[k])); const err = (m, k) => min(1, abs(z[k] - m));
  while (out.length < most) {
    let best = null, gain = max(3, at.length * .02);
    for (let x = a + .75; x <= b - .75; x += .5) for (const side of [2, 0, 1]) {
      const near = []; at.forEach((k, i) => { const y = Y[k] - ym; if (abs(X[k] - x) < 4 && (side === 2 || (side ? y < 0 : y > 0))) near.push(i); }); if (near.length < 6) continue;
      for (const half of [1, 1.5, 2, 2.75, 3.5]) { if (x - half < a - .3 || x + half > b + .3) continue; const own = near.filter(i => abs(X[at[i]] - x) < half), up = own.filter(i => z[at[i]] - now[i] > .3); if (up.length < 4 || up.length < own.length * .25) continue;
        for (const slope of [0, max(.45, p.slope)]) { const top = median(up.map(i => z[at[i]] + slope * abs(X[at[i]] - x))); if (top > p.eaves + p.slope * W + .5 || top - slope * half < p.eaves - 1.2) continue; const reach = up.map(i => abs(Y[at[i]] - ym)).sort((m, n) => m - n)[floor(up.length * .92)]; let won = 0; for (const i of own) { const k = at[i]; if (abs(Y[k] - ym) > reach + .2) continue; won += err(now[i], k) - err(max(now[i], top - slope * abs(X[k] - x)), k); } if (won > gain) { gain = won; best = { side, mid: x, half, front: min(1, (reach + .25) / W), top, slope }; } } }
    }
    if (!best) break; out.push(best); const { side, mid, half, front, top, slope } = best; now = now.map((m, i) => { const k = at[i], y = Y[k] - ym; return abs(X[k] - mid) < half && abs(y) < front * W && (side === 2 || (side ? y < 0 : y > 0)) ? max(m, top - slope * abs(X[k] - mid)) : m; });
  }
  p.err = at.reduce((s, k, i) => s + err(now[i], k), 0); return out;
}
/** All blocks of one house, the largest first, from its points u, v, z in the frame of its outline `f`; null where the scan does not say enough. */
/** The box of an outline without those edges where the scan met no roof: many outlines lie a metre or two beside their house. */
export function trimmed(f, u, v, z) {
  const box = [...f.box], up = Array.from(z).filter(h => h > 1.8), low = max(1.6, (up.length ? median(up) : 0) * .45);
  for (let round = 0; round < 6; round++) for (const s of [0, 1, 2, 3]) { const [t, w, a] = s < 2 ? [u, v, 2] : [v, u, 0], way = s & 1 ? -1 : 1; let n = 0, bad = 0; for (let i = 0; i < z.length; i++) { const d = (t[i] - box[s]) * way; if (d >= 0 && d < .5 && w[i] > box[a] + .3 && w[i] < box[a + 1] - .3) { n++; if (z[i] < low) bad++; } } if (n && bad > n * .55 && abs(box[s ^ 1] - box[s]) > 4) box[s] += way * .5; }
  return box;
}
/** house(), and where that fails again on the trimmed box and less strictly. */
export function shape(f, u, v, z, tight) {
  const first = house(f, u, v, z, tight); if (first || size(f.box) > 400) return first; const box = trimmed(f, u, v, z), keep = Array.from(z.keys()).filter(i => u[i] >= box[0] && u[i] <= box[1] && v[i] >= box[2] && v[i] <= box[3]), g = a => Float64Array.from(keep, i => a[i]); const got = house({ ...f, box }, g(u), g(v), g(z), tight, .5);
  if (got) for (const p of got.slice(1)) if (p.eaves > got[0].eaves + got[0].slope * wide(got[0].box) / 2 + 4) Object.assign(p, { form: FLAT, eaves: got[0].eaves, slope: 0, more: [] });   // a tree over one corner
  return got;
}
export function house(f, u, v, z, tight, loose = 0) {
  const box = f.box, all = size(box); let at = Array.from(z.keys()); if (at.length < 15 || at.length < all * .9) return null; if (at.length > 420) { const step = at.length / 420; at = Array.from({ length: 420 }, (_, i) => at[floor(i * step)]); }
  if (!tight) {   // an outline with corners of its own: the ground around it, within its box, is empty
    const r = []; f.U.forEach((a, i) => r.push(a, f.V[i])); const g = max(.6, Math.sqrt(all / 420)), more = []; for (let x = box[0] + g / 2; x < box[1]; x += g) for (let y = box[2] + g / 2; y < box[3]; y += g) if (!inside(r, x, y)) more.push([x, y]); const n = u.length; u = Float64Array.from([...u, ...more.map(p => p[0])]); v = Float64Array.from([...v, ...more.map(p => p[1])]); z = Float64Array.from([...z, ...more.map(() => 0)]); more.forEach((_, i) => at.push(n + i));
  }
  let parts = split(fit(box, u, v, z, at), u, v, z, at, 6, at.length).filter(p => p.form !== NONE).sort((p, q) => size(q.box) - size(p.box));
  for (let i = parts.length - 1; i > 0; i--) if (wide(parts[i].box) < 1.4) {   // a strip belongs to the block it lies along
    const s = parts[i].box, on = parts.find((p, j) => j < i && [0, 2].some(o => { const q = 2 - o; return (abs(p.box[o + 1] - s[o]) < .01 || abs(p.box[o] - s[o + 1]) < .01) && s[q] < p.box[q] + 1 && s[q + 1] > p.box[q + 1] - 1; }) && abs(p.eaves - parts[i].eaves) < 1.6); if (on) { const o = abs(on.box[1] - s[0]) < .01 || abs(on.box[0] - s[1]) < .01 ? 0 : 2; on.box = [...on.box]; on.box[o] = min(on.box[o], s[o]); on.box[o + 1] = max(on.box[o + 1], s[o + 1]); } if (on || size(s) < 5) parts.splice(i, 1);
  }
  parts = parts.slice(0, 5); const there = parts.reduce((s, p) => s + size(p.box), 0); if (!parts.length || there < all * (tight ? .4 : .3) || parts.some(p => p.eaves + p.slope * wide(p.box) > 25)) return null;
  let left = 3; for (const p of parts) { const own = at.filter(k => u[k] >= p.box[0] && u[k] <= p.box[1] && v[k] >= p.box[2] && v[k] <= p.box[3]); p.more = left && p.err > p.n * .05 && p.n > 30 ? gables(p, u, v, z, own, left) : []; left -= p.more.length; }
  let err = 0; for (const k of at) { let h = 0; for (const p of parts) h = max(h, full(p, u[k], v[k])); err += min(1, abs(z[k] - h)); } if (err / at.length < .5) return Object.assign(parts, { err: err / at.length });
  // Walls and the ground beside a house that is drawn a metre off spoil the sum: it also counts if half of what is as high as a roof lies within half a metre of ours.
  let up = 0, on = 0; for (const k of at) if (z[k] > 1.8) { let h = 0; for (const p of parts) h = max(h, full(p, u[k], v[k])); up++; if (abs(z[k] - h) < .5) on++; } return loose && up > at.length * .6 && on > up * loose ? Object.assign(parts, { err: err / at.length }) : null;
}
/** The same as height(), with gables and dormers. */
export function full(p, x, y) {
  const h = height(p, x, y); if (!h || !p.more?.length) return h; const along = p.form === ALONG || p.form === HIP && p.box[1] - p.box[0] >= p.box[3] - p.box[2], [X, Y, c, d] = along ? [x, y, p.box[2], p.box[3]] : [y, x, p.box[0], p.box[1]], o = Y - (c + d) / 2; let best = h; for (const g of p.more) if (abs(X - g.mid) < g.half && abs(o) < g.front * (d - c) / 2 && (g.side === 2 || (g.side ? o < 0 : o > 0))) best = max(best, g.top - g.slope * abs(X - g.mid)); return best;
}
export async function read(site, kind, cell) { const [i, j] = cell.split('_').map(Number), n = kind === 'm' ? 6 : 12, f = `${site}/${kind}/${floor(i / n)}_${floor(j / n)}.json`; if (!fs.existsSync(f)) return []; const t = JSON.parse(fs.readFileSync(f))[cell]; return t ? blocks(await unzip(t)) : []; }
/** The points of house k of a square, in the frame of its outline. */
export function points(P, kind, k, t) { const xyz = P[kind + 'xyz'], a = P[kind + 'start'][k], n = P[kind + 'start'][k + 1] - a, u = new Float64Array(n), v = new Float64Array(n), z = new Float64Array(n); for (let i = 0; i < n; i++) { const x = xyz[(a + i) * 3], y = xyz[(a + i) * 3 + 1]; u[i] = x * t.c + y * t.s; v[i] = y * t.c - x * t.s; z[i] = xyz[(a + i) * 3 + 2]; } return { u, v, z }; }
/** Bytes for scanned() in site/js/scanned.js: the numbers of houses, blocks and gables; for each house its number of blocks and eight times that of its gables, or 7 where the outline stays and only the height is new; then for all blocks how far each side lies inside the outline's box (quarters of a metre), the eaves (tenths), the form and eight times the slope (twentieths); for all gables the block, eight times the side and 32 for a sloping one, the middle from the block's start (quarters), 16 times half the width (quarters) and how far forward it stands (fifteenths of the way to the wall), and the top (tenths). */
export const DEEP = [.6, 1.2, 2, 3, 5, 8, 14, 25];   // how far a raised front goes back, in metres
/** Raised fronts on a flat roof of `roof` metres, as shopping strips have them to carry their signs, and shops higher than their neighbours: { edge: number of the wall in the outline `r`, from, long, top, deep: which of DEEP }. Points in metres as the outline. */
export function fronts(r, x, y, z, roof) {
  const n = r.length / 2, out = []; let turn = 0; for (let q = 0; q < n; q++) { const e = (q + 1) % n; turn += r[q * 2] * r[e * 2 + 1] - r[e * 2] * r[q * 2 + 1]; }
  for (let q = 0; q < min(n, 32); q++) {
    const e = (q + 1) % n, X = r[q * 2], Y = r[q * 2 + 1], L = Math.hypot(r[e * 2] - X, r[e * 2 + 1] - Y); if (L < 6 || L > 127) continue; const a = (r[e * 2] - X) / L, b = (r[e * 2 + 1] - Y) / L, w = turn > 0 ? 1 : -1, m = floor(L), back = Array.from({ length: m }, () => []);
    for (let i = 0; i < z.length; i++) { const dx = x[i] - X, dy = y[i] - Y, t = dx * a + dy * b, d = (dy * a - dx * b) * w; if (t < 0 || t >= m || d < -.4 || d > 26 || z[i] < 2) continue; back[floor(t)].push([d, z[i]]); }
    const near = (t, lo, hi, wide = 2) => { const v = []; for (let s = max(0, t - wide); s <= min(m - 1, t + wide); s++) for (const [d, h] of back[s]) if (d >= lo && d < hi) v.push(h); return v.length > 5 ? median(v) : NaN; };
    const tops = back.map((_, t) => max(...[0, 1, 2, 3].map(d => near(t, d - .4, d + 1.2, 1) || 0)) || NaN); for (let gap = 0; gap < 2; gap++) { const was = tops.slice(); for (let t = 1; t < m - 1; t++) if (Number.isNaN(was[t])) tops[t] = Number.isNaN(was[t - 1]) ? was[t + 1] : was[t - 1]; }   // the outline may be off by a metre or two, so the highest strip along the edge counts
    for (let t = 0; t < m;) {
      if (!(tops[t] > roof + .7 && tops[t] < roof + 7)) { t++; continue; } let to = t + 1, sum = tops[t]; while (to < m && abs(tops[to] - sum / (to - t)) < .7) { sum += tops[to]; to++; }
      const long = to - t, top = median(tops.slice(t, to)), rough = tops.slice(t + 1, to).reduce((s, v, i) => s + abs(v - tops[t + i]), 0) / max(1, long - 1);
      if (long >= 4 && rough < .3 && top > roof + .7) { let deep = 0; const c = t + (long >> 1); while (deep < 7 && (DEEP[deep] < 3 || min(near(c, DEEP[deep], DEEP[deep] + 1.5), near(c, DEEP[deep + 1] - 1.5, DEEP[deep + 1])) > (top + roof) / 2)) deep++; out.push({ edge: q, from: t, long: L - to < 1.5 ? L - t : long, top, deep }); }
      t = to;
    }
  }
  return out.sort((a, b) => b.long - a.long).slice(0, 31);
}
/** A large house that no few blocks fit, such as a strip of shops with units of their own heights: a flat roof at the height most of it has, with what stands above that at its edges. Null if it isn't flat, or the scan hardly met it. */
export function level(r, x, y, z) {
  let A = 0; for (let q = 0, n = r.length / 2; q < n; q++) { const e = (q + 1) % n; A += (r[q * 2] * r[e * 2 + 1] - r[e * 2] * r[q * 2 + 1]) / 2; } A = abs(A); if (A < 250 || z.length < A * .9) return null;
  const bins = new Float64Array(300); let up = 0; for (const h of z) if (h > 2 && h < 59) { bins[floor(h * 5)]++; up++; } let best = 0, at = 0; for (let b = 4; b < 296; b++) { let s = 0; for (let k = -4; k <= 4; k++) s += bins[b + k]; if (s > best) { best = s; at = b; } }
  if (best < z.length * .35) return null; const whole = median(Array.from(z).filter(h => abs(h - (at + .5) / 5) < .9)), list = fronts(r, x, y, z, whole); return best > z.length * .5 || list.length ? { whole, fronts: list } : null;
}
export function pack(list) {
  const byte = v => max(0, min(255, round(v))), heads = [], B = Array.from({ length: 6 }, () => []), A = Array.from({ length: 4 }, () => []);
  for (const h of list) {
    if (!h) { heads.push(0); continue; } if (h.whole) { const more = h.fronts || []; heads.push(7 | more.length << 3); for (const g of more) [g.edge | g.deep << 5, byte(g.from * 2), byte(g.long * 2), byte(g.top * 10)].forEach((v, q) => A[q].push(v)); [0, 0, 0, 0, byte(h.whole * 10), 0].forEach((v, q) => B[q].push(v)); continue; } heads.push(h.parts.length | h.parts.reduce((n, p) => n + p.more.length, 0) << 3);
    h.parts.forEach((p, k) => {
      const inner = [0, 1, 2, 3].map(q => byte(4 * (q & 1 ? h.box[q] - p.box[q] : p.box[q] - h.box[q]))), slope = min(31, round(p.slope * 20)); inner.forEach((v, q) => B[q].push(v)); B[4].push(byte(p.eaves * 10)); B[5].push((slope ? p.form : FLAT) | (p.form && slope) << 3);
      const along = p.form === ALONG || p.form === HIP && p.box[1] - p.box[0] >= p.box[3] - p.box[2]; for (const g of p.more) { A[0].push(k | g.side << 3 | (g.slope ? 32 : 0)); A[1].push(byte(4 * (g.mid - p.box[along ? 0 : 2]))); A[2].push(min(15, round(g.half * 4)) << 4 | min(15, round(g.front * 15))); A[3].push(byte(g.top * 10)); }
    });
  }
  return Buffer.concat([Buffer.from(new Uint32Array([list.length, B[0].length, A[0].length]).buffer), Buffer.from(heads), ...B.map(v => Buffer.from(v)), ...A.map(v => Buffer.from(v))]);
}
/** What the scan tells of house `b`, number k of its list: { box, parts }, { whole, fronts } or null. */
export function one(b, P, kind, k) {
  const f = frame(ring(b, 2)), { u, v, z } = points(P, kind, k, f), tight = b.length === 10, parts = b[0] > 250 ? null : shape(f, u, v, z, tight), flatly = () => { const r = ring(b, 2), xy = points(P, kind, k, { c: 1, s: 0 }); return level(r, xy.u, xy.v, xy.z); }; if (!parts) return size(f.box) > 250 && b[0] < 250 ? flatly() : null;
  if (!tight) { const flat = parts.filter(p => p.form === FLAT || p.slope < .12), all = parts.reduce((n, p) => n + size(p.box), 0), most = parts.reduce((n, p) => n + (abs(p.eaves - parts[0].eaves) < 1.2 && flat.includes(p) ? size(p.box) : 0), 0); if (most > all * .85 || size(f.box) > 900) { const near = median(Array.from(z).filter(h => h > 1.5)); if (abs(near - parts[0].eaves) >= 1.5 && most <= all * .5) return flatly(); const whole = parts[0].form === FLAT ? parts[0].eaves : near, r = ring(b, 2), xy = size(f.box) > 300 && points(P, kind, k, { c: 1, s: 0 }); return { whole, fronts: xy ? fronts(r, xy.u, xy.v, xy.z, whole) : [] }; } }   // one flat roof: the outline is truer than its box
  return { box: f.box, parts };
}
if (process.argv[1]?.endsWith('roof-shapes.mjs')) {
  const [, , work, site, ...rest] = process.argv, zlib = await import('zlib'); fs.mkdirSync(`${work}/out`, { recursive: true });
  if (rest[0] === 'one') {   // some squares, in a process of their own
    for (const cell of rest.slice(1)) {
      const P = npz(`${work}/pts/${cell}.npz`), got = {}, told = {}; for (const kind of 'mf') {
        const list = await read(site, kind, cell); if (!list.length) continue; if (P[kind + 'start']?.length !== list.length + 1) { console.log(cell, kind, 'other houses than when the scan was read'); continue; }
        const all = list.map((b, k) => one(b, P, kind, k)); told[kind] = [all.length, all.filter(Boolean).length, all.reduce((n, h) => n + (h?.parts?.length || 0), 0)]; if (told[kind][1]) got[kind] = zlib.deflateRawSync(pack(all), { level: 9 }).toString('base64');
      }
      fs.writeFileSync(`${work}/out/${cell}.json`, JSON.stringify({ got, told }));
    }
  } else {
    const pack = rest[0] === 'pack'; const { spawn } = await import('child_process'), cells = (pack ? [] : rest.length ? rest : fs.readdirSync(`${work}/pts`).filter(f => /^-?\d+_-?\d+\.npz$/.test(f)).map(f => f.slice(0, -4))).filter(c => rest.length || !fs.existsSync(`${work}/out/${c}.json`)), todo = []; while (cells.length) todo.push(cells.splice(0, 4));
    await Promise.all(Array.from({ length: +process.env.CORES || 4 }, async () => { while (todo.length) { const c = todo.shift(); await new Promise(r => spawn(process.execPath, [process.argv[1], work, site, 'one', ...c], { stdio: 'inherit' }).on('exit', r)); } }));
    const files = {}, sum = [0, 0, 0]; for (const f of fs.readdirSync(`${work}/out`)) { const cell = f.slice(0, -5), [i, j] = cell.split('_').map(Number), { got, told } = JSON.parse(fs.readFileSync(`${work}/out/${f}`)), own = files[`${floor(i / 6)}_${floor(j / 6)}`] ||= {}; if (got.m) own[cell] = got.m; if (got.f) own[cell + 'f'] = got.f; if (got.t) own[cell + 't'] = got.t; if (got.ft) own[cell + 'ft'] = got.ft; (told.m || []).forEach((v, q) => sum[q] += v); }
    fs.rmSync(`${site}/q`, { recursive: true, force: true }); fs.mkdirSync(`${site}/q`); const names = Object.keys(files).filter(k => Object.keys(files[k]).length).sort(); let bytes = 0; for (const k of names) { const t = JSON.stringify(files[k]); bytes += t.length; fs.writeFileSync(`${site}/q/${k}.json`, t); }
    const index = JSON.parse(fs.readFileSync(`${site}/index.json`)); index.q = names; fs.writeFileSync(`${site}/index.json`, JSON.stringify(index)); console.log(sum[0], 'houses,', sum[1], 'with a shape from the scan,', sum[2], 'blocks,', names.length, 'files,', round(bytes / 1000), 'KB');
  }
}
