// The drawn buildings of icons.json cut into files by place (site/data/icons/, written by tools/icons/parts.mjs), for computers: those that the first view shows come first, the others once it stands.
// Nothing is rounded: list and faces are the same as in icons.json, only written in three quarters of the space, because each corner is told from what is around it:
//  - a corner that was there before is named by its place among the neighbours of the corner before it: nearly every edge belongs to two faces, which go along it in opposite directions;
//  - a new corner is told by the step from where it would be expected; the fourth of a face, where it makes a parallelogram.
// No three.js in here, which workers can't load.
const MOST = 8, FAR = 15, zig = v => v & 1 ? -(v + 1 >> 1) : v >> 1;   // MOST: how many neighbours of a corner are kept in mind; FAR: the corner is none of them

/** What reader and writer both know at each corner: the corners of this building so far, their neighbours, and where in the list a corner of these coordinates is. `most`: corners of the largest building, `widest`: of the largest face. */
class Corners {
  constructor(most, widest) {
    this.P = new Int16Array(most * 3 + 3); this.near = new Int32Array(most * MOST).fill(-1); this.n = 0; let size = 1024; while (size < most * 2) size *= 2; this.table = new Int32Array(size).fill(-1); this.mask = size - 1; this.slots = new Int32Array(most);
    this.mark = new Int32Array(most).fill(-1); this.face = 0; this.ids = new Int32Array(widest); this.before = new Int32Array(widest); this.k = this.had = 0; this.ask = [0, 0, 0];
  }
  /** The next building: everything is forgotten. */
  building() { const { table, slots, n } = this; for (let i = 0; i < n; i++) table[slots[i]] = -1; this.near.fill(-1, 0, n * MOST); this.n = this.had = this.k = 0; }
  slot(x, y, z) { let h = Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(z, 83492791); h ^= h >>> 15; const { P, table, mask } = this; for (h &= mask; table[h] >= 0; h = h + 1 & mask) { const q = table[h] * 3; if (P[q] === x && P[q + 1] === y && P[q + 2] === z) break; } return h; }
  find(x, y, z) { return this.table[this.slot(x, y, z)]; }
  add(x, y, z) { const i = this.n++, q = i * 3, h = this.slot(x, y, z); this.table[h] = i; this.slots[i] = h; this.P[q] = x; this.P[q + 1] = y; this.P[q + 2] = z; return i; }
  /** Where a new corner is expected: number `i` of a face with `n` corners. */
  guess(i, n) {
    const { P, ids, ask } = this, last = (this.n - 1) * 3, a = i ? ids[i - 1] * 3 : last; if (last < 0) { ask[0] = ask[1] = ask[2] = 0; return ask; }
    if (n === 4 && i === 3) { const p = ids[0] * 3, q = ids[1] * 3, r = ids[2] * 3; for (let k = 0; k < 3; k++) ask[k] = P[p + k] + P[r + k] - P[q + k] << 16 >> 16; } else { ask[0] = P[a]; ask[1] = P[a + 1]; ask[2] = P[(n === 4 && i === 2 ? last : a) + 2]; } return ask;
  }
  /** The neighbours of the corner before, the likeliest first. Gives number `rank` of them (from 1), or, if `want` is a corner, which number it has, else FAR. */
  nth(i, n, rank, want = -1) {
    const { near, ids, mark, face } = this, from = ids[i - 1] * MOST; let r = 0, g = -1; if (n === 4 && i === 3) { const [x, y, z] = this.guess(3, 4); g = this.find(x, y, z); if (g >= 0 && mark[g] !== face) { r = 1; if (want >= 0 ? g === want : rank === 1) return want >= 0 ? 1 : g; } else g = -1; }
    for (let back = 1; back >= 0; back--) for (let q = from; q < from + MOST && near[q] >= 0; q++) { const c = near[q] >> 1; if ((near[q] & 1) !== back || c === g || mark[c] === face) continue; r++; if (want >= 0 ? c === want : r === rank) return want >= 0 ? Math.min(FAR, r) : c; } return want >= 0 ? FAR : -1;
  }
  put(id) { this.ids[this.k++] = id; this.mark[id] = this.face; }
  /** Notes the edges of the face that is now complete. */
  end() { const { ids, k } = this; for (let i = 0; i < k; i++) { const a = ids[i], b = ids[i + 1 < k ? i + 1 : 0]; this.edge(a, b * 2); this.edge(b, a * 2 + 1); } this.ids = this.before; this.before = ids; this.had = k; this.k = 0; this.face++; }
  edge(a, v) { const { near } = this, from = a * MOST; let hold = v; for (let q = from; q < from + MOST; q++) { const was = near[q]; near[q] = hold; if (was < 0 || was >> 1 === v >> 1) return; hold = was; } }
}

/** Writes `list` (rows of icons.json) and their faces `v` as columns of numbers: [name, bytes per number, numbers], with what the reader has to know: how many corners all faces have, how many different ones the largest building, and how many the largest face. */
export function columns(list, v) {
  const S = { rank: [], style: [], many: [] }, at_ = k => 'at' + k, step = 'xyz'; for (let k = 0; k < 5; k++) { S[at_(k)] = []; S['far' + k] = []; for (const c of step) S[c + k] = []; }
  let at = 0, widest = 0, corners = 0, own = 0, most = 0; for (const l of list) { const from = corners; for (let f = 0; f < l[4]; f++) { const n = v[at + 1]; widest = Math.max(widest, n); corners += n; at += 2 + n * 3; } own = Math.max(own, corners - from); }
  const C = new Corners(own, widest); at = 0; for (const l of list) { C.building(); const styles = []; for (let f = 0; f < l[4]; f++) {
    const style = v[at++], n = v[at++], had = styles.indexOf(style); if (had >= 0 && had < 255) { S.rank.push(had + 1); styles.splice(had, 1); } else { S.rank.push(0); S.style.push(style); if (had >= 0) styles.splice(had, 1); } styles.unshift(style); S.many.push(n);
    for (let i = 0; i < n; i++, at += 3) { const k = n === 4 ? i : 4, x = v[at], y = v[at + 1], z = v[at + 2]; let id = C.find(x, y, z);
      if (id < 0) { S[at_(k)].push(0); const p = C.guess(i, n), kind = i || n === 4 ? k : 0; for (let q = 0; q < 3; q++) { const d = v[at + q] - p[q] << 16 >> 16; S[step[q] + kind].push(d < 0 ? -2 * d - 1 : 2 * d); } id = C.add(x, y, z); }
      else if (!i) { const w = C.before.subarray(0, Math.min(C.had, 200)).indexOf(id); S[at_(k)].push(w < 0 ? 1 : 2 + w); if (w < 0) S['far' + k].push(C.n - id); }
      else { const r = C.nth(i, n, 0, id); S[at_(k)].push(r); if (r === FAR) S['far' + k].push(C.n - id); } C.put(id); } C.end(); } most = Math.max(most, C.n); }
  return { corners, most, widest, columns: Object.entries(S).map(([name, l]) => [name, l.some(v => v > 255) ? 2 : 1, l]) };
}

/** Reads a file of site/data/icons/: { list, faces }, both as faces() in shapes.js gives them. `file`: the bytes as they come. */
export async function part(file) {
  const b = new Uint8Array(await new Response(new Blob([file]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer()), head = new DataView(b.buffer).getUint32(0, true), { list, columns, corners, most, widest } = JSON.parse(new TextDecoder().decode(b.subarray(4, 4 + head))), S = {}; let at = 4 + head;
  for (const [name, size, n] of columns) { const a = new Uint16Array(n); for (let i = 0; i < n; i++) a[i] = b[at + i]; at += n; if (size > 1) { for (let i = 0; i < n; i++) a[i] |= b[at + i] << 8; at += n; } S[name] = a; }
  const of = name => [0, 1, 2, 3, 4].map(k => S[name + k]), A = of('at'), E = of('far'), X = of('x'), Y = of('y'), Z = of('z'), a = [0, 0, 0, 0, 0], e = [0, 0, 0, 0, 0], w = [0, 0, 0, 0, 0], { rank, style, many } = S, out = new Int16Array(rank.length * 2 + corners * 3), C = new Corners(most, widest), { P } = C; let f = 0, s = 0, o = 0;
  for (const l of list) { C.building(); const styles = []; for (const end = f + l[4]; f < end; f++) {
    const r = rank[f], n = many[f], id = r ? styles[r - 1] : style[s++]; if (r !== 1) { const had = r ? r - 1 : styles.indexOf(id); if (had >= 0) styles.splice(had, 1); styles.unshift(id); } out[o++] = id; out[o++] = n;
    for (let i = 0; i < n; i++) { const k = n === 4 ? i : 4, r = A[k][a[k]++]; let c;
      if (!r) { const p = C.guess(i, n), kind = i || n === 4 ? k : 0, q = w[kind]++; c = C.add(p[0] + zig(X[kind][q]) << 16 >> 16, p[1] + zig(Y[kind][q]) << 16 >> 16, p[2] + zig(Z[kind][q]) << 16 >> 16); }
      else c = i ? r === FAR ? C.n - E[k][e[k]++] : C.nth(i, n, r) : r === 1 ? C.n - E[k][e[k]++] : C.before[r - 2];
      C.put(c); out[o++] = P[c * 3]; out[o++] = P[c * 3 + 1]; out[o++] = P[c * 3 + 2]; } C.end(); } }
  return { list, faces: out };
}
