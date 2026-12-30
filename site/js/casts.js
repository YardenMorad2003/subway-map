// Much simpler shapes of the drawn buildings, for their shadows from afar, made in city-worker.js. No three.js in here, which workers can't load.
//
// A shadow map keeps the walls that face away from the sun (BackSide). Such a wall may as well reach down to the ground: what it adds there lies inside the house, where all is dark anyway. So the heights of a house in steps of a few metres, along its own walls, say enough: wherever a step stands well above the next one there is a wall, and roofs don't matter.
import { SECTORS, boxOf, sector } from './bytes.js';

const SIDE = 4, STEP = 6, UNIT = .1;
/** The heights of one building in squares of about `side` metres, along most of its edges, or null. `F`: corners of its faces, x, y, z over and over; `faces`: [where a face begins, how many corners, its way nx, ny, nz (of any length), whether it is level, that length]. `H` holds the heights with an empty row all around, `by` which face each comes from; put(u, w) says where a place counted in squares lies. */
export function grid(F, faces, side, by2 = 1) {
  const turns = new Float64Array(90); for (const [from, n, , ny, , flat] of faces) if (flat) for (let i = 0; i < n; i++) { const a = (from + i) * 3, b = (from + (i + 1) % n) * 3, x = F[b] - F[a], z = F[b + 2] - F[a + 2], l = Math.hypot(x, z); if (l > 2) turns[Math.floor((Math.atan2(z, x) * 180 / Math.PI + 360) % 90)] += l; }
  let best = 0; for (let k = 1; k < 90; k++) if (turns[k] + turns[(k + 1) % 90] > turns[best] + turns[(best + 1) % 90]) best = k; const a = (best + 1) * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);   // along most of its edges
  let u0 = 1e9, u1 = -1e9, w0 = 1e9, w1 = -1e9; const roofs = faces.filter(f => Math.abs(f[3]) > .1 * f[6]); for (const [from, n] of roofs) for (let i = from * 3; i < (from + n) * 3; i += 3) { const u = F[i] * c + F[i + 2] * s, w = F[i + 2] * c - F[i] * s; u0 = Math.min(u0, u); u1 = Math.max(u1, u); w0 = Math.min(w0, w); w1 = Math.max(w1, w); }
  if (!(u1 > u0)) return null; const nu = by2 * Math.max(1, Math.round((u1 - u0) / side / by2)), nw = by2 * Math.max(1, Math.round((w1 - w0) / side / by2)), du = (u1 - u0) / nu, dw = (w1 - w0) / nw; if (nu * nw > 4e4) return null; const W = nu + 2, H = new Float32Array(W * (nw + 2)), by = new Int32Array(W * (nw + 2)).fill(-1);
  for (const f of roofs) {   // even-odd, a row at a time
    const [from, n, nx, ny, nz] = f, own = faces.indexOf(f), h0 = (nx * F[from * 3] + nz * F[from * 3 + 2]) / ny + F[from * 3 + 1], U = [], V = []; let lo = 1e9, hi = -1e9; for (let i = 0; i < n; i++) { const k = (from + i) * 3; U.push((F[k] * c + F[k + 2] * s - u0) / du); const v = (F[k + 2] * c - F[k] * s - w0) / dw; V.push(v); lo = Math.min(lo, v); hi = Math.max(hi, v); }
    for (let j = Math.max(0, Math.ceil(lo - .5)); j < nw && j + .5 < hi; j++) { const v = j + .5, cuts = []; for (let i = 0, e = n - 1; i < n; e = i++) if (V[i] > v !== V[e] > v) cuts.push(U[i] + (v - V[i]) / (V[e] - V[i]) * (U[e] - U[i])); cuts.sort((p, q) => p - q);
      for (let q = 0; q + 1 < cuts.length; q += 2) for (let i = Math.max(0, Math.ceil(cuts[q] - .5)); i < nu && i + .5 < cuts[q + 1]; i++) { const u = u0 + (i + .5) * du, w = w0 + v * dw, x = u * c - w * s, z = w * c + u * s, h = h0 - (nx * x + nz * z) / ny, k = (j + 1) * W + i + 1; if (h > H[k]) { H[k] = h; by[k] = own; } } }
  }
  return { nu, nw, W, H, by, du, dw, put: (u, w) => [(u0 + u * du) * c - (w0 + w * dw) * s, (w0 + w * dw) * c + (u0 + u * du) * s] };
}
/** Its walls, as [x0, z0, x1, z1, height, which of the four sides] over and over, from left to right as seen from outside; steps of less than `step` metres don't count. */
export function walls({ nu, nw, W, H, put: place }, step) {
  const out = [], put = (u, w, U, V, h, way) => out.push(...place(u, w), ...place(U, V), h, way);
  for (const [way, [di, dj]] of [[1, 0], [-1, 0], [0, 1], [0, -1]].entries()) {
    const along = di ? nw : nu, lines = di ? nu : nw; for (let l = 1; l <= lines; l++) { let from = 0, top = 0, low = 0; const end = q => { if (top) { const at = l + (di + dj > 0 ? 0 : -1), a = from - 1, b = q - 1; if (di) di > 0 ? put(at, b, at, a, top, way) : put(at, a, at, b, top, way); else dj > 0 ? put(a, at, b, at, top, way) : put(b, at, a, at, top, way); } top = 0; };
      for (let q = 1; q <= along + 1; q++) { const k = di ? q * W + l : l * W + q, h = q > along ? 0 : H[k], next = q > along ? 0 : H[di ? k + di : k + dj * W], up = h - next > step ? h : 0; if (top && up && Math.max(top, up) - Math.min(low, up) <= step) { top = Math.max(top, up); low = Math.min(low, up); continue; } end(q); if (up) { from = q; top = low = up; } } }
  }
  return out;
}
/** Whether a face of a style behind the ground floors counts from afar: parapets and small things on roofs stand there, but the glass of many towers too. Its corners are in steps of 5 cm. */
const broad = (v, at, n) => {
  let low = 1e9, high = -1e9, left = 1e9, right = -1e9, front = 1e9, back = -1e9, X = 0, Y = 0, Z = 0; for (let i = 0, a = at + n * 3 - 3; i < n; i++) {
    const b = at + i * 3, x = v[b], y = v[b + 1], z = v[b + 2]; low = Math.min(low, z); high = Math.max(high, z); left = Math.min(left, x); right = Math.max(right, x); front = Math.min(front, y); back = Math.max(back, y); X += v[a + 1] * z - y * v[a + 2]; Y += v[a + 2] * x - z * v[a]; Z += v[a] * y - x * v[a + 1]; a = b;
  } const size = Math.hypot(X, Y, Z) / 800, long = Math.hypot(right - left, back - front, high - low) / 20; return high - low < 40 ? Math.abs(Z) > 80 * 400 ? 1 : 0 : size > 40 && size > 2 * long ? 2 : 0;   /* 1 a roof, 2 a wall, which keeps its own style */
};
/** Goes through the buildings of icons.json: each({ ox, oy, tall, F, faces, feet, k }), with `F` and `faces` as grid() wants them and the style of each face as its last number; `feet`: how many metres of its walls stand on the ground. From style `last` on come parapets and small things on roofs, which nobody misses from afar, but also the roofs of newer buildings, which the photo does not show yet: what is level there and larger than 40 m2 counts as a roof. */
export function houses(list, v, last, each) {
  let at = 0, F = new Float64Array(9e3);
  list.forEach(([, ox, oy, tall, many], k) => {
    const faces = []; let q = 0, feet = 0;
    for (let f = 0; f < many; f++) {
      const own = v[at++], n = v[at++], from = q, what = own < last ? 2 : n > 2 ? broad(v, at, n) : 0, id = what > 1 ? own : 0; if (!what) { at += n * 3; continue; } if ((q + n) * 3 > F.length) { const w = new Float64Array(F.length * 2 + n * 3); w.set(F); F = w; } let low = 1e9; for (let i = 0; i < n; i++, at += 3, q++) { F[q * 3] = ox + v[at] / 20; low = Math.min(low, F[q * 3 + 1] = v[at + 2] / 20); F[q * 3 + 2] = -oy - v[at + 1] / 20; }
      let nx = 0, ny = 0, nz = 0, long = 0; for (let i = 0; i < n; i++) { const a = (from + i) * 3, b = (from + (i + 1) % n) * 3; nx += (F[a + 1] - F[b + 1]) * (F[a + 2] + F[b + 2]); ny += (F[a + 2] - F[b + 2]) * (F[a] + F[b]); nz += (F[a] - F[b]) * (F[a + 1] + F[b + 1]); if (F[a + 1] < 3 && F[b + 1] < 3) long += Math.hypot(F[a] - F[b], F[a + 2] - F[b + 2]); }
      const all = Math.hypot(nx, ny, nz); if (all > 0) faces.push([from, n, nx, ny, nz, Math.abs(ny) > .9 * all, all, id]); if (low < 3 && Math.abs(ny) < .3 * all) feet += long;
    }
    each({ ox, oy, tall, F, faces, feet, k });
  });
}
/** The shadow shapes of all buildings of icons.json, joined into squares of 1 km, the rougher ones of 2 km: [{ position (whole numbers in steps of `unit` metres from `at`), index, starts: where in it each sector begins (see facing() in bytes.js) and, as the last, what is drawn whatever the sun does, box }]. What stands on legs, such as a bridge or a crane, keeps its own faces. */
export function casts(list, v, last, side = SIDE, step = STEP) {
  const CELL = side > SIDE ? 2000 : 1000, squares = new Map(); houses(list, v, last, ({ ox, oy, tall, F, faces, feet }) => {
    const g = grid(F, faces, side), w = g ? walls(g, step) : []; let round = 0; for (let i = 0; i < w.length; i += 6) round += Math.hypot(w[i] - w[i + 2], w[i + 1] - w[i + 3]) * (w[i + 4] < tall * .5 ? .5 : 1);
    const k = Math.floor(ox / CELL) + '_' + Math.floor(-oy / CELL); let s = squares.get(k); if (!s) squares.set(k, s = { x: (Math.floor(ox / CELL) + .5) * CELL, z: (Math.floor(-oy / CELL) + .5) * CELL, corners: new Map(), P: [], I: Array.from({ length: SECTORS + 1 }, () => []) });
    const corner = (x, y, z) => { const a = Math.max(-32767, Math.min(32767, Math.round((x - s.x) / UNIT))), b = Math.round(y / UNIT), c = Math.max(-32767, Math.min(32767, Math.round((z - s.z) / UNIT))), k = ((a + 32768) * 65536 + c + 32768) * 32768 + b; let i = s.corners.get(k); if (i === undefined) { s.corners.set(k, i = s.P.length / 4); s.P.push(a, b, c, 0); } return i; };
    if (feet > .3 * round) for (let i = 0; i < w.length; i += 6) { const [x, z, X, Z, h] = w.slice(i, i + 5), a = corner(x, 0, z), b = corner(X, 0, Z), c = corner(X, h, Z), d = corner(x, h, z); s.I[sector(z - Z, X - x)].push(a, b, c, a, c, d); }
    else for (const [from, n, nx, ny, nz, , all] of faces) if (all > 12) { const l = Array.from({ length: n }, (_, i) => corner(F[(from + i) * 3], F[(from + i) * 3 + 1], F[(from + i) * 3 + 2])); for (let i = 2; i < n; i++) s.I[SECTORS].push(l[0], l[i - 1], l[i]); }
  });
  return [...squares.values()].map(({ x, z, P, I }) => { const starts = [0]; for (const l of I) starts.push(starts.at(-1) + l.length); const index = new (P.length < 262140 ? Uint16Array : Uint32Array)(starts.at(-1)); I.forEach((l, k) => index.set(l, starts[k])); const position = new Int16Array(P), [x0, y0, x1, y1, h] = boxOf(P.filter((_, i) => i % 4 < 3), index); return { at: [x, z], unit: UNIT, rough: side > SIDE, position, index, starts, box: [x0 * UNIT + x, y0 * UNIT - z, x1 * UNIT + x, y1 * UNIT - z, h * UNIT] }; });
}
