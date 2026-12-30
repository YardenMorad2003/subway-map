// Which walls of a drawn building surely look outwards, and to which of four sides, so that those at its back need not be drawn (see dress() in city.js). Runs in city-worker.js.
//
// The faces of icons.json come from many hands: most go round so that they look outwards, about one in eight the other way, and some are sheets with nothing behind them. So the roofs decide: on the inner side of such a wall something stands at least as high as the wall itself, on its outer side nothing does. All others are drawn from every side.
const OFF = Math.sin(3.5 * Math.PI / 180), WIDE = 44, WRAP = -16 * Math.PI / 180, { abs, ceil, floor, sqrt, max, min, atan2 } = Math;   // how far a wall may be off the main directions of its building; most squares along a building; and where the count of the main directions begins, far from those of Manhattan's streets, so that neighbours there have the same first side
const EDGES = 128, H = new Float32Array((WIDE + 3) ** 2), cuts = new Float64Array((WIDE + 3) * EDGES), many_ = new Uint16Array(WIDE + 3); let lids = new Float64Array(9 * 1024);

/** `P`: corners, x, y, z over and over; `faces`: [first corner, how many, nx, ny, nz, 1 for a wall that may count] over and over, of which the first `n` numbers count; each(face, side, turned round) for each wall that looks outwards, with side 0 to 3, or -1 if it is askew. Returns the way side 0 looks, in radians from x to z, or null. */
export function outward(P, faces, n, each) {
  let c = 0, s = 0, x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9, some = false;
  for (let pass = 0, a = 1, b = 0; pass < 2; pass++) {   // four directions a quarter turn apart are one to the fourth power; the second time without the walls that are far off
    c = s = 0; for (let f = 0; f < n; f += 6) { const x = faces[f + 2], z = faces[f + 4]; if (!faces[f + 5]) continue; const l = sqrt(x * x + z * z); if (pass) { const u = abs(x * a + z * b), w = abs(z * a - x * b); if ((u < w ? u : w) > .2 * l) continue; } const p = (x * x - z * z) / l, q = 2 * x * z / l; c += (p * p - q * q) / l; s += 2 * p * q / l; some = true; }
    if (!some) return null; const way = atan2(s, c) / 4; a = Math.cos(way); b = Math.sin(way);
  }
  let main = atan2(s, c) / 4; if (main < WRAP) main += Math.PI / 2; const a = Math.cos(main), b = Math.sin(main);
  for (let f = 0; f < n; f += 6) if (faces[f + 5] === 0) for (let i = faces[f] * 3, to = i + faces[f + 1] * 3; i < to; i += 3) { const x = P[i], z = P[i + 2]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (z < z0) z0 = z; if (z > z1) z1 = z; }
  if (!(x1 > x0 && z1 > z0)) return null; const side = max(1.25, max(x1 - x0, z1 - z0) / WIDE), nu = ceil((x1 - x0) / side) + 2, nw = ceil((z1 - z0) / side) + 2; x0 -= side; z0 -= side; H.fill(0, 0, nu * nw);
  let many = 0; for (let f = 0; f < n; f += 6) {   // the roofs from above, even-odd, a row at a time
    if (faces[f + 5]) continue; const from = faces[f] * 3, to = from + faces[f + 1] * 3, ny = faces[f + 3], gx = faces[f + 2] / ny, gz = faces[f + 4] / ny; let lo = 1e9, hi = -1e9, left = 1e9, right = -1e9; for (let i = from; i < to; i += 3) { const x = P[i], z = P[i + 2]; if (z < lo) lo = z; if (z > hi) hi = z; if (x < left) left = x; if (x > right) right = x; } const h0 = P[from + 1] + gx * P[from] + gz * P[from + 2]; if (many + 9 > lids.length) { const more = new Float64Array(lids.length * 2); more.set(lids); lids = more; } lids[many] = from; lids[many + 1] = to; lids[many + 2] = lo; lids[many + 3] = hi; lids[many + 4] = gx; lids[many + 5] = gz; lids[many + 6] = h0; lids[many + 7] = left; lids[many + 8] = right; many += 9;
    const j0 = max(0, ceil((lo - z0) / side - .5)), j1 = min(nw, ceil((hi - z0) / side - .5)); for (let j = j0; j < j1; j++) many_[j] = 0;
    for (let i = from, e = to - 3; i < to; e = i, i += 3) {   // where each edge crosses the middles of the rows, kept in order
      const z = P[i + 2], Z = P[e + 2]; if (z === Z) continue; const a = max(j0, ceil((min(z, Z) - z0) / side - .5)), b = min(j1, ceil((max(z, Z) - z0) / side - .5)); if (a >= b) continue; const m = (P[i] - P[e]) / (z - Z);
      for (let j = a; j < b; j++) { const x = P[e] + (z0 + (j + .5) * side - Z) * m, o = j * EDGES; let k = many_[j]; if (k === EDGES) continue; many_[j]++; for (; k > 0 && cuts[o + k - 1] > x; k--) cuts[o + k] = cuts[o + k - 1]; cuts[o + k] = x; }
    }
    for (let j = j0; j < j1; j++) {
      const z = z0 + (j + .5) * side, o = j * EDGES; for (let q = o; q + 1 < o + many_[j]; q += 2) for (let i = max(0, ceil((cuts[q] - x0) / side - .5)); i < nu; i++) { const x = x0 + (i + .5) * side; if (x >= cuts[q + 1]) break; const h = h0 - gx * x - gz * z, at = j * nu + i; if (h > H[at]) H[at] = h; }
    }
  }
  const high = (x, z) => { const i = floor((x - x0) / side), j = floor((z - z0) / side); return i < 0 || j < 0 || i >= nu || j >= nw ? 0 : H[j * nu + i]; }, near = side * .8 + .4, far = side * 1.6 + .4;
  const under = (x, z, top) => {   // the same, but exactly, for walls too narrow for the squares, such as those at the end of a light court one metre wide
    for (let o = 0; o < many; o += 9) { if (z < lids[o + 2] || z > lids[o + 3] || x < lids[o + 7] || x > lids[o + 8] || lids[o + 6] - lids[o + 4] * x - lids[o + 5] * z < top) continue; let on = false; for (let i = lids[o], e = lids[o + 1] - 3; i < lids[o + 1]; e = i, i += 3) if (P[i + 2] > z !== P[e + 2] > z && x < P[e] + (z - P[e + 2]) / (P[i + 2] - P[e + 2]) * (P[i] - P[e])) on = !on; if (on) return true; } return false;
  };
  for (let f = 0; f < n; f += 6) {
    if (!faces[f + 5]) continue; const l = sqrt(faces[f + 2] ** 2 + faces[f + 4] ** 2), ux = faces[f + 2] / l, uz = faces[f + 4] / l, u = ux * a + uz * b, w = uz * a - ux * b;
    let top = -1e9, x = 0, z = 0, u0 = 1e9, u1 = -1e9; const m = faces[f + 1]; for (let i = faces[f] * 3, to = i + m * 3; i < to; i += 3) { x += P[i]; z += P[i + 2]; const t = P[i + 2] * ux - P[i] * uz; if (t < u0) u0 = t; if (t > u1) u1 = t; if (P[i + 1] > top) top = P[i + 1]; } x /= m; z /= m; top -= .4;
    const exact = u1 - u0 < 1.7 * side, right = high(x - ux * near, z - uz * near) >= top, wrong = high(x + ux * near, z + uz * near) >= top; if (!right && !wrong) continue; const inner = right && (!exact || under(x - ux * .3, z - uz * .3, top)), outer = wrong && (!exact || under(x + ux * .3, z + uz * .3, top)); if (inner === outer || !exact && (high(x - ux * far, z - uz * far) >= top !== inner || high(x + ux * far, z + uz * far) >= top !== outer)) continue;
    const way = abs(u) > OFF && abs(w) > OFF ? -1 : abs(u) > abs(w) ? u > 0 ? 0 : 2 : w > 0 ? 1 : 3; each(f / 6, outer && way >= 0 ? way + 2 & 3 : way, outer);
  }
  return main;
}
/** Lets the triangles of one upright wall, those from `from` on in `I` (at most to `to`) whose corners are among the `n` from `first` on, go round so that they look the way (nx, nz). */
export function straighten(P, I, from, to, first, n, nx, nz) {
  for (let i = from; i < to && I[i] >= first && I[i] < first + n; i += 3) {
    const p = I[i] * 3, u = I[i + 1] * 3, w = I[i + 2] * 3, b = P[u + 1] - P[p + 1], c = P[w + 1] - P[p + 1]; if ((b * (P[w + 2] - P[p + 2]) - c * (P[u + 2] - P[p + 2])) * nx + (c * (P[u] - P[p]) - b * (P[w] - P[p])) * nz < 0) { const k = I[i + 1]; I[i + 1] = I[i + 2]; I[i + 2] = k; }
  }
}
