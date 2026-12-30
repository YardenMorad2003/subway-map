// Shared by tools/streets/check.mjs and beside.mjs: a list of trees packed as tools/tight.py does it, and a trunk that moves away from under its crown.
import zlib from 'zlib';
/** The trees [x, y, kind] of a square, in steps of 2000 / 4096 m and in the order of the file. */
export function packed(trees) {
  const m = trees.length, crowns = trees.some(r => r[2] > 255), spare = crowns ? (7 - m * 7 % 5) % 5 : 0, out = new Uint8Array(crowns ? m * 7 + spare + 1 : m * 5);
  const step = c => trees.forEach((r, q) => { const d = r[c] - (q ? trees[q - 1][c] : 0), v = d >= 0 ? 2 * d : -2 * d - 1; out[m * 2 * c + q] = v & 255; out[m * (2 * c + 1) + q] = v >> 8; }); step(0); step(1);
  trees.forEach((r, q) => { out[m * 4 + q] = r[2] & 255; if (crowns) { out[m * 5 + q] = r[2] >> 8 & 255; out[m * 6 + q] = r[2] >> 16; } }); if (crowns) out[out.length - 1] = spare;
  return zlib.deflateRawSync(out, { level: 9 }).toString('base64');
}
/** The number of a tree whose trunk moves by (x, y) metres while its crown stays where it was measured, up to 2.4 m off the trunk. */
export function leaned(kind, x, y) {
  if (!(kind >> 8 & 15)) return kind; const off = (at, by) => { let v = kind >> at & 7; if (v > 3) v -= 8; return (Math.max(-3, Math.min(3, Math.round(v - by / .8))) & 7) << at; }; return kind & ~(63 << 16) | off(16, x) | off(19, y);
}
