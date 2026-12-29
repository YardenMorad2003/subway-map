// Bytes written as text, because the data are JSON, and how to let go of them. Either base64, or the denser writing that tools/dense.mjs gives the copy for the Claude page, where space is short.
const PLACE = new Uint8Array(128); { let n = 0; for (let c = 32; c < 127; c++) if (c !== 34 && c !== 92) PLACE[c] = n++; }   // the 93 characters that JSON leaves as they are

/** The dense writing: two characters hold a number up to 93 * 93, which stands for 13 bits, or for 14 where that leaves no doubt. It begins with ! or, if the last byte is only filling, with #. */
export function bytes(text) {
  const first = text.charCodeAt(0);
  if (first !== 33 && first !== 35) { const s = atob(text), out = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) out[i] = s.charCodeAt(i); return out; }
  const out = new Uint8Array(text.length * 7 >> 3); let v = 0, n = 0, o = 0;
  for (let i = 1; i < text.length; i += 2) { const x = PLACE[text.charCodeAt(i)] + PLACE[text.charCodeAt(i + 1)] * 93; v |= x << n; n += x < 457 || x > 8191 ? 14 : 13; do { out[o++] = v; v >>= 8; n -= 8; } while (n > 7); }
  return out.slice(0, first === 35 ? o - 1 : o);
}

/** Gives the memory of a list back at once, for lists that nobody reads any more. Otherwise Safari keeps it until it next clears up everything, which can be 200 MB later. */
export const free = list => { const b = list?.buffer; if (b?.transfer && !b.detached && b.byteLength === list.byteLength) b.transfer(0); };
/** A list of shapes that is let go of as soon as the graphics card has it. */
export const once = a => { a.lean = true; return a.onUpload(function () { free(this.array); this.array = null; }); };
/** The same for all lists of a geometry, once it is known how large it is, which three.js would ask too late. */
export const lean = g => { if (!g.boundingSphere) g.computeBoundingSphere(); for (const a of [g.index, ...Object.values(g.attributes)]) if (a) once(a); return g; };

/** Sorts triangles into walls, those that stand upright, and roofs: close by they are drawn by different programs, see city.js. p: the places of all corners. */
export function apart(p, ...lists) {
  const all = lists.reduce((n, l) => n + l.length, 0), upright = new Uint8Array(all / 3); let n = 0, t = 0;
  for (const l of lists) for (let i = 0; i < l.length; i += 3, t++) {
    const a = l[i] * 3, b = l[i + 1] * 3, c = l[i + 2] * 3, x = p[b] - p[a], y = p[b + 1] - p[a + 1], z = p[b + 2] - p[a + 2], u = p[c] - p[a], v = p[c + 1] - p[a + 1], w = p[c + 2] - p[a + 2], nx = y * w - z * v, ny = z * u - x * w, nz = x * v - y * u;
    if (ny * ny <= .25 * (nx * nx + ny * ny + nz * nz)) { upright[t] = 1; n += 3; }
  }
  const walls = new Uint32Array(n), roofs = new Uint32Array(all - n); let q = 0, r = 0; t = 0;   // counted first, so that no list has to grow
  for (const l of lists) for (let i = 0; i < l.length; i += 3) if (upright[t++]) for (let k = 0; k < 3; k++) walls[q++] = l[i + k]; else for (let k = 0; k < 3; k++) roofs[r++] = l[i + k];
  return [walls, roofs];
}
export const SECTORS = 16;
/** Which part of a circle the way (nx, nz) belongs to. They begin in the south, so that the walls turned away from the sun lie side by side. */
export const sector = (nx, nz) => Math.floor((Math.atan2(nx, nz) / (2 * Math.PI) + 1) % 1 * SECTORS) % SECTORS;
/** The upright triangles of these lists sorted by the way they face, where in the new list each sector begins, with its end as the last number, and the other triangles. */
export function facing(p, lists) {
  const all = lists.reduce((n, l) => n + l.length, 0) / 3, of = new Uint8Array(all).fill(255), many = new Uint32Array(SECTORS + 1); let t = 0;
  for (const l of lists) for (let i = 0; i < l.length; i += 3, t++) { const a = l[i] * 3, b = l[i + 1] * 3, c = l[i + 2] * 3, x = p[b] - p[a], y = p[b + 1] - p[a + 1], z = p[b + 2] - p[a + 2], u = p[c] - p[a], v = p[c + 1] - p[a + 1], w = p[c + 2] - p[a + 2], nx = y * w - z * v, ny = z * u - x * w, nz = x * v - y * u; if (ny * ny > .25 * (nx * nx + ny * ny + nz * nz)) continue; many[(of[t] = sector(nx, nz)) + 1] += 3; }
  for (let k = 0; k < SECTORS; k++) many[k + 1] += many[k]; const list = new Uint32Array(many[SECTORS]), rest = new Uint32Array(all * 3 - many[SECTORS]), at = many.slice(); let r = 0; t = 0;
  for (const l of lists) for (let i = 0; i < l.length; i += 3, t++) for (let k = 0; k < 3; k++) if (of[t] < 255) list[at[of[t]]++] = l[i + k]; else rest[r++] = l[i + k]; return { list, starts: [...many], rest };
}
/** Which parts of such a list face away from the sun, which stands in the direction `way`, written into `groups` from the pair [a, b]. `rest`: what follows the last sector is drawn as well, up to here. */
export function shaded(starts, way, [a, b], groups, rest = starts[SECTORS]) {
  const from = Math.floor((Math.atan2(way.x, way.z) / (2 * Math.PI) + 1.25) % 1 * SECTORS), to = from + SECTORS / 2 + 1, over = to > SECTORS;
  a.start = starts[from]; a.count = (over ? rest : starts[to]) - a.start; b.start = over ? starts[0] : starts[SECTORS]; b.count = (over ? starts[to - SECTORS] : rest) - b.start; groups.length = 0; if (a.count) groups.push(a); if (b.count) groups.push(b);
}
/** Which parts face somebody who stands in the direction `way`, as shaded() does it; `wide`: by how much of a circle that direction differs from one end of the things to the other. */
export function faced(starts, way, wide, [a, b], groups, rest = starts[SECTORS]) {
  const at = (Math.atan2(way.x, way.z) / (2 * Math.PI) + 1.75 - wide / 2) * SECTORS, from = Math.floor(at), to = Math.min(from + SECTORS, Math.ceil(at + (.5 + wide) * SECTORS)), i = from % SECTORS, j = to - from + i, over = j > SECTORS;
  a.start = starts[i]; a.count = (over ? rest : starts[j]) - a.start; b.start = over ? starts[0] : starts[SECTORS]; b.count = (over ? starts[j - SECTORS] : rest) - b.start; groups.length = 0; if (a.count) groups.push(a); if (b.count) groups.push(b);
}
/** The box around some triangles of a mesh, as [x, y, x, y, height] of the map. */
export function boxOf(p, all, at = { x: 0, z: 0 }, from = 0, to = all.length) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity, top = 0;
  for (let i = from; i < to; i++) { const v = all[i] * 3, x = p[v] + at.x, y = -p[v + 2] - at.z; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (p[v + 1] > top) top = p[v + 1]; } return [x0, y0, x1, y1, top];
}
/** A growing list of numbers for work in a helper. A plain list takes eight bytes for each number and leaves its old copy lying around each time it grows, until the engine clears up; this one takes four (or what `Kind` takes) and hands the old copy back at once. */
export class Grown {
  constructor(Kind = Uint32Array, n = 48) { this.v = new Kind(n); this.length = 0; }
  push() { const n = arguments.length; let k = this.length; if (k + n > this.v.length) { const old = this.v, v = new old.constructor(Math.max(old.length * 2, k + n)); v.set(old); free(old); this.v = v; } const v = this.v; for (let i = 0; i < n; i++) v[k++] = arguments[i]; return this.length = k; }
  /** What it holds, without a copy; not to be used after end(). */
  get all() { return this.v.subarray(0, this.length); }
  end() { free(this.v); this.v = null; }
}
