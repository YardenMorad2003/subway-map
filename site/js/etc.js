// Packs pictures for the graphics card of a phone in ETC2 (the part of it that ETC1 already had): half a byte for a pixel instead of two, and it stays that small in memory.
// Each block of 4 x 4 pixels is two halves; a half has one colour, and each of its pixels is that colour a little lighter or darker by one of four steps.
const STEPS = [[2, 8], [5, 17], [9, 29], [13, 42], [18, 60], [24, 80], [33, 106], [47, 183]].flat(), LEFT = [0, 1, 4, 5, 8, 9, 12, 13], RIGHT = LEFT.map(k => k + 2), TOP = [0, 1, 2, 3, 4, 5, 6, 7], BOTTOM = TOP.map(k => k + 8), HALVES = [LEFT, RIGHT, TOP, BOTTOM];
const R = new Float64Array(16), G = new Float64Array(16), B = new Float64Array(16), sum = new Float64Array(12), light = new Float64Array(8), clamp = (v, top) => v < 0 ? 0 : v > top ? top : v;
let high = 0, low = 0;

/** Which step fits each pixel of a half best around the colour (r, g, b), and the best of the eight sets of steps. */
function half(list, r, g, b) {
  const own = .3 * r + .59 * g + .11 * b; let most = 0; for (let i = 0; i < 8; i++) { const k = list[i], d = light[i] = .3 * R[k] + .59 * G[k] + .11 * B[k] - own; if (d > most) most = d; else if (-d > most) most = -d; }
  let best = Infinity, table = 0; for (let t = 0; t < 8; t++) {
    const s = STEPS[t * 2], l = STEPS[t * 2 + 1], cut = (s + l) / 2; let e = 0; for (let i = 0; i < 8; i++) { const d = Math.abs(light[i]), q = d - (d > cut ? l : s); e += q * q; } if (e < best) { best = e; table = t; } if (l > most * 2 + 8) break;
  }
  const cut = (STEPS[table * 2] + STEPS[table * 2 + 1]) / 2; for (let i = 0; i < 8; i++) { const k = list[i], at = (k & 3) * 4 + (k >> 2), d = light[i]; if (d < 0) high |= 1 << at; if (d > cut || -d > cut) low |= 1 << at; }
  return table;
}
/** One block, eight bytes at out[o]. */
function block(out, o) {
  for (let h = 0; h < 4; h++) { let r = 0, g = 0, b = 0; for (const k of HALVES[h]) { r += R[k]; g += G[k]; b += B[k]; } sum[h * 3] = r / 8; sum[h * 3 + 1] = g / 8; sum[h * 3 + 2] = b / 8; }
  const gap = h => Math.abs(sum[h] - sum[h + 3]) + 2 * Math.abs(sum[h + 1] - sum[h + 4]) + Math.abs(sum[h + 2] - sum[h + 5]), flip = gap(6) > gap(0) ? 1 : 0, a = flip * 6; let fine = true; high = low = 0;   // cut it where the halves differ most
  const c = [0, 1, 2, 3, 4, 5].map(k => clamp(Math.round(sum[a + k] * 31 / 255), 31)), d = [0, 1, 2].map(k => { const v = c[k + 3] - c[k]; if (v < -4 || v > 3) fine = false; return v; });
  let one, two; if (fine) { for (let k = 0; k < 3; k++) out[o + k] = c[k] << 3 | d[k] & 7; one = [0, 1, 2].map(k => c[k] << 3 | c[k] >> 2); two = [3, 4, 5].map(k => c[k] << 3 | c[k] >> 2); }
  else { const q = [0, 1, 2, 3, 4, 5].map(k => clamp(Math.round(sum[a + k] / 17), 15)); for (let k = 0; k < 3; k++) out[o + k] = q[k] << 4 | q[k + 3]; one = [0, 1, 2].map(k => q[k] * 17); two = [3, 4, 5].map(k => q[k] * 17); }
  const t = half(HALVES[flip * 2], ...one), u = half(HALVES[flip * 2 + 1], ...two); out[o + 3] = t << 5 | u << 2 | (fine ? 2 : 0) | flip; out[o + 4] = high >> 8; out[o + 5] = high; out[o + 6] = low >> 8; out[o + 7] = low;
}
/** A square picture (RGBA) with its `copies` of half the size each, one after another. */
export function pack(px, side, copies) {
  let total = 0; for (let l = 0, s = side; l < copies; l++, s >>= 1) total += s * s / 2; const out = new Uint8Array(total); let o = 0;
  for (let l = 0, s = side; l < copies; l++, s >>= 1) {
    if (l) { const v = new Uint8ClampedArray(s * s * 4), w = s * 8; for (let y = 0, q = 0; y < s; y++) for (let x = 0; x < s; x++, q += 4) { const p = y * 2 * w + x * 8; for (let k = 0; k < 3; k++) v[q + k] = (px[p + k] + px[p + 4 + k] + px[p + w + k] + px[p + w + 4 + k]) / 4; } px = v; }
    for (let y = 0; y < s; y += 4) for (let x = 0; x < s; x += 4, o += 8) { for (let k = 0; k < 16; k++) { const p = ((y + (k >> 2)) * s + x + (k & 3)) * 4; R[k] = px[p]; G[k] = px[p + 1]; B[k] = px[p + 2]; } block(out, o); }
  }
  return out;
}
