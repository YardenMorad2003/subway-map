// Packs pictures for the graphics card of a computer in BC1 (also called DXT1): half a byte for a pixel instead of four, and it stays that small in memory. For phones see etc.js.
// Each block of 4 x 4 pixels has two colours, and each pixel is one of them or one of the two steps between.
const R = new Float32Array(16), G = new Float32Array(16), B = new Float32Array(16), ALONG = [0, 2, 3, 1];

/** One block, eight bytes at out[o]. */
function block(out, o) {
  let r = 0, g = 0, b = 0; for (let k = 0; k < 16; k++) { r += R[k]; g += G[k]; b += B[k]; } r /= 16; g /= 16; b /= 16;
  let rr = 0, rg = 0, rb = 0, gg = 0, gb = 0, bb = 0; for (let k = 0; k < 16; k++) { const x = R[k] - r, y = G[k] - g, z = B[k] - b; rr += x * x; rg += x * y; rb += x * z; gg += y * y; gb += y * z; bb += z * z; }
  // The line through the colours: the direction in which they differ most.
  let u = rr + rg + rb, v = rg + gg + gb, w = rb + gb + bb; if (Math.abs(u) + Math.abs(v) + Math.abs(w) < .01) { u = rr; v = gg; w = bb; } for (let k = 0; k < 3; k++) { const x = u * rr + v * rg + w * rb, y = u * rg + v * gg + w * gb, z = u * rb + v * gb + w * bb, l = Math.max(Math.abs(x), Math.abs(y), Math.abs(z)) || 1; u = x / l; v = y / l; w = z / l; }
  const n = Math.hypot(u, v, w) || 1; u /= n; v /= n; w /= n; let low = 0, high = 0; for (let k = 0; k < 16; k++) { const t = (R[k] - r) * u + (G[k] - g) * v + (B[k] - b) * w; if (t < low) low = t; else if (t > high) high = t; } const cut = (high - low) / 24; low += cut; high -= cut;
  const five = q => q < 0 ? 0 : q > 255 ? 31 : Math.round(q * 31 / 255), six = q => q < 0 ? 0 : q > 255 ? 63 : Math.round(q * 63 / 255);
  let a = five(r + u * high) << 11 | six(g + v * high) << 5 | five(b + w * high), c = five(r + u * low) << 11 | six(g + v * low) << 5 | five(b + w * low); if (a < c) { const t = a; a = c; c = t; }
  out[o] = a; out[o + 1] = a >> 8; out[o + 2] = c; out[o + 3] = c >> 8; if (a === c) { out[o + 4] = out[o + 5] = out[o + 6] = out[o + 7] = 0; return; }
  const ar = (a >> 11) * 255 / 31, ag = (a >> 5 & 63) * 255 / 63, ab = (a & 31) * 255 / 31, dr = (c >> 11) * 255 / 31 - ar, dg = (c >> 5 & 63) * 255 / 63 - ag, db = (c & 31) * 255 / 31 - ab, k3 = 3 / (dr * dr + dg * dg + db * db);
  for (let y = 0; y < 4; y++) { let row = 0; for (let x = 0; x < 4; x++) { const k = y * 4 + x, t = ((R[k] - ar) * dr + (G[k] - ag) * dg + (B[k] - ab) * db) * k3; row |= ALONG[t < .5 ? 0 : t < 1.5 ? 1 : t < 2.5 ? 2 : 3] << x * 2; } out[o + 4 + y] = row; }
}
/** A square picture (RGBA) with its `copies` of half the size each, one after another. */
export function pack(px, side, copies) {
  let total = 0; for (let l = 0, s = side; l < copies; l++, s >>= 1) total += s * s / 2; const out = new Uint8Array(total); let o = 0;
  for (let l = 0, s = side; l < copies; l++, s >>= 1) {
    if (l) { const v = new Uint8ClampedArray(s * s * 4), w = s * 8; for (let y = 0, q = 0; y < s; y++) for (let x = 0, p = y * 2 * w; x < s; x++, q += 4, p += 8) { v[q] = (px[p] + px[p + 4] + px[p + w] + px[p + w + 4]) / 4; v[q + 1] = (px[p + 1] + px[p + 5] + px[p + w + 1] + px[p + w + 5]) / 4; v[q + 2] = (px[p + 2] + px[p + 6] + px[p + w + 2] + px[p + w + 6]) / 4; } px = v; }
    for (let y = 0; y < s; y += 4) for (let x = 0; x < s; x += 4, o += 8) { for (let k = 0, p = (y * s + x) * 4; k < 16; k++, p += (k & 3) ? 4 : s * 4 - 12) { R[k] = px[p]; G[k] = px[p + 1]; B[k] = px[p + 2]; } block(out, o); }
  }
  return out;
}
