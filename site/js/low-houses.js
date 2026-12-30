// Pitched roofs for the low houses outside the city, for which there is only an outline and one height.
//
// The colour of a roof and, where the light shows it, the way its ridge runs are read from photos (tools/photo/roofs.py). How steep it is, and whether its ends are hipped, is made up; the same house always gets the same roof.
// The height we have counts as the middle of the slope: eaves lie below it, the ridge above. An L or a T becomes up to three wings with a roof each, cut into each other by the drawing itself.

export const SHINGLE = 11;   // in the place of the kind of wall: this is a roof, with its own colour
const OVER = .4;   // how far the eaves stick out
const inside = (r, x, y) => { let odd = false; for (let i = 0, j = r.length - 2; i < r.length; j = i, i += 2) if (r[i + 1] > y !== r[j + 1] > y && x < (r[j] - r[i]) * (y - r[i + 1]) / (r[j + 1] - r[i + 1]) + r[i]) odd = !odd; return odd; };
const lot = v => { v = Math.abs(v); return v - Math.floor(v); };

/** Which houses share a wall: rows like those have flat roofs. `rings` are outlines in metres. */
export function rows(rings) {
  const at = new Map(), G = 25, key = (x, y) => Math.floor(x / G) * 4096 + Math.floor(y / G), box = rings.map(r => { let a = Infinity, b = Infinity, c = -Infinity, d = -Infinity; for (let i = 0; i < r.length; i += 2) { a = Math.min(a, r[i]); c = Math.max(c, r[i]); b = Math.min(b, r[i + 1]); d = Math.max(d, r[i + 1]); } return [a, b, c, d]; }), out = new Uint8Array(rings.length);
  box.forEach(([a, b, c, d], k) => { for (let x = Math.floor(a / G); x <= Math.floor(c / G); x++) for (let y = Math.floor(b / G); y <= Math.floor(d / G); y++) { const q = x * 4096 + y; if (at.has(q)) at.get(q).push(k); else at.set(q, [k]); } });
  const taken = (x, y, own) => at.get(key(x, y))?.some(k => k !== own && x > box[k][0] && x < box[k][2] && y > box[k][1] && y < box[k][3] && inside(rings[k], x, y));
  rings.forEach((r, k) => {
    for (let i = 0, n = r.length; i < n && !out[k]; i += 2) { const x = r[i], y = r[i + 1], dx = r[(i + 2) % n] - x, dy = r[(i + 3) % n] - y, l = Math.hypot(dx, dy); if (l < 5) continue; const ox = dy / l * .8, oy = -dx / l * .8; if (taken(x + dx * .3 + ox, y + dy * .3 + oy, k) && taken(x + dx * .7 + ox, y + dy * .7 + oy, k)) out[k] = 1; }
  });
  return out;
}

/** The outline seen along its longest edge: [cos, sin, x and y of its box in that frame, corners in it]. */
function turned(r) {
  let best = 0, c = 1, s = 0; for (let i = 0, n = r.length; i < n; i += 2) { const dx = r[(i + 2) % n] - r[i], dy = r[(i + 3) % n] - r[i + 1], d = Math.hypot(dx, dy); if (d > best) { best = d; c = dx / d; s = dy / d; } }
  const U = [], V = []; for (let i = 0; i < r.length; i += 2) { U.push(r[i] * c + r[i + 1] * s); V.push(r[i + 1] * c - r[i] * s); } return { c, s, U, V };
}
/** The same with the box itself, [u0, u1, v0, v1]. tools/suburbs/roof-shapes.mjs says in this frame where the blocks of a house stand, so it must stay as it is. */
export function frame(r) { const t = turned(r); return { ...t, box: [Math.min(...t.U), Math.max(...t.U), Math.min(...t.V), Math.max(...t.V)] }; }
const steps = list => { const out = []; for (const v of [...list].sort((a, b) => a - b)) if (!out.length || v - out[out.length - 1] > .9) out.push(v); return out; };
/** The rectangles whose roofs cover the outline best: [u0, u1, v0, v1], the largest first; and how much of it stays bare. */
function wings({ U, V }, all) {
  const u = steps(U), v = steps(V), n = u.length - 1, m = v.length - 1, ring = []; if (n < 1 || m < 1 || n > 9 || m > 9) return null; U.forEach((a, i) => ring.push(a, V[i]));
  const cell = []; let there = 0; for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const full = inside(ring, (u[i] + u[i + 1]) / 2, (v[j] + v[j + 1]) / 2), a = (u[i + 1] - u[i]) * (v[j + 1] - v[j]); cell.push(full ? a : -1); if (full) there += a; }
  if (Math.abs(there - all) > all * .1) return null;   // not made of right angles
  const out = [], bare = cell.map(a => Math.max(a, 0)); let left = there;
  while (out.length < 3 && left > there * .07) {
    let best = 0, most = null;
    for (let a = 0; a < n; a++) for (let b = a; b < n; b++) for (let c = 0; c < m; c++) for (let d = c; d < m; d++) { let fresh = 0, size = 0; for (let i = a; i <= b && fresh >= 0; i++) for (let j = c; j <= d; j++) { const k = i * m + j; if (cell[k] < 0) { fresh = -1; break; } fresh += bare[k]; size += cell[k]; } if (fresh > 0 && fresh + size * .05 > best) { best = fresh + size * .05; most = [a, b, c, d, fresh]; } }
    if (!most || most[4] < 7 || most[4] < there * .05) break; const [a, b, c, d] = most; for (let i = a; i <= b; i++) for (let j = c; j <= d; j++) bare[i * m + j] = 0; left -= most[4]; out.push([u[a], u[b + 1], v[c], v[d + 1]]);
  }
  return { list: out, left };
}

/** The roof of one house: how high its walls go, whether they need a flat lid, and its slopes and gables as lists of corners [x, y, z, ...]. Null for a flat roof. `sign` is from roofs.py: 1 the ridge runs along the longer side, 2 across it, 3 even light, 0 unknown. */
export function pitched(r, h, seed, sign, size) {
  if (h < 2.2 || size < 12) return null; const t = turned(r), one = lot(seed * 7.13), two = lot(seed * 31.7), three = lot(seed * 113.3); let list, left = 0;
  if (r.length === 8) list = [[Math.min(...t.U), Math.max(...t.U), Math.min(...t.V), Math.max(...t.V)]];
  else { const w = wings(t, size); if (w) ({ list, left } = w); else { const b = [Math.min(...t.U), Math.max(...t.U), Math.min(...t.V), Math.max(...t.V)]; if (size < (b[1] - b[0]) * (b[3] - b[2]) * .86) return null; list = [b]; left = size * .1; } }
  if (!list.length) return null; const [a, b, c, d] = list[0], wide = Math.min(b - a, d - c), long = Math.max(b - a, d - c); if (wide > 17) return null;
  const across = sign === 2 && wide > long * .62 || !sign && wide > long * .8 && one < .5, half = (across ? long : wide) / 2, hipped = !across && (sign === 3 ? .75 : wide > long * .86 ? .4 : .22) > two;
  let steep = Math.min((size < 45 ? .42 : hipped ? .5 : .62) + .22 * three, h * .62 / half), eaves = Math.max(h - steep * half * .55, 2.1); const lift = size > 50 ? Math.min(2.75 - eaves, (steep - .22) * half) : 0; if (lift > 0) { eaves += lift; steep -= lift / half; }   // walls under 2.7 m have no room for a window: the ridge stays where it is, the roof gets flatter
  const slopes = [], gables = [], xyz = (u, v, z) => [u * t.c - v * t.s, u * t.s + v * t.c, z];
  list.forEach(([a, b, c, d], k) => {
    let turn = b - a < d - c; if (!k && across) turn = !turn; const half = (turn ? b - a : d - c) / 2, top = eaves + steep * half, mid = turn ? (a + b) / 2 : (c + d) / 2, [from, to] = turn ? [c, d] : [a, b], o = OVER, drop = eaves - steep * o, at = (along, off, z) => turn ? xyz(mid - off, along, z) : xyz(along, mid + off, z);
    const hip = hipped && to - from > half * 1.7 ? half : 0, e0 = from - (hip ? o : o * .6), e1 = to + (hip ? o : o * .6), r0 = hip ? Math.min(from + hip, (from + to) / 2) : e0, r1 = hip ? Math.max(to - hip, (from + to) / 2) : e1, w = half + o;
    const A = at(e0, -w, drop), B = at(e1, -w, drop), C = at(e1, w, drop), D = at(e0, w, drop), E = at(r0, 0, top), F = at(r1, 0, top); slopes.push([A, B, C, D, E, F, hip ? 1 : 0]);
    if (!hip) gables.push([at(from, half, eaves), at(from, -half, eaves), at(from, 0, top)], [at(to, -half, eaves), at(to, half, eaves), at(to, 0, top)]);
  });
  // On the largest wing: a chimney near one end, and now and then dormers. Small ones on sheds and garages would look odd.
  const [[A, B, , D, E, F, hip]] = slopes, bits = [], ex = F[0] - E[0], ey = F[1] - E[1], ridge = Math.hypot(ex, ey); if (size > 60 && ridge > 1.5) {
    const c = ex / ridge, s = ey / ridge, w = Math.hypot(D[0] - A[0], D[1] - A[1]) / 2 - OVER, spot = (along, off, z) => [E[0] + ex * along - s * off, E[1] + ey * along + c * off, z], pick = lot(seed * 211.9), side = pick < .5 ? 1 : -1;
    if (one > .55) bits.push(block(...spot(hip ? .1 : two < .5 ? .14 : .86, side * w * .16, 0).slice(0, 2), E[2] - steep * w * .3, E[2] + .75, .45, .32, c, s, two > .3 ? [128, 78, 62] : [150, 146, 140]));
    if (!hip && three > .66 && w > 3 && ridge > 7) for (const at of ridge > 9.5 ? [.27, .73] : [.5]) {
      const off = w * .66, low = E[2] - steep * off, up = low + Math.min(1.45, steep * off * .8), back = Math.max(off - (up - low + .1) / steep, 0), l = 1.05 / ridge, a = spot(at - l, side * off, low), b = spot(at + l, side * off, low), d = spot(at - l, side * off, up), e = spot(at + l, side * off, up), f = spot(at - l, side * back, up + .1), g = spot(at + l, side * back, up + .1);
      bits.push([[a, b, d, e, f, g], [0, 1, 3, 0, 3, 2, 0, 2, 4, 1, 5, 3], [222, 219, 212]], [[d, e, f, g], [0, 1, 3, 0, 3, 2], null]);
      if (up - low > .7) { const n = .62 / ridge, sill = low + (up - low) * .26, head = up - .16, o = side * (off + .03); bits.push([[spot(at - n, o, sill), spot(at + n, o, sill), spot(at - n, o, head), spot(at + n, o, head)], [0, 1, 3, 0, 3, 2], [58, 66, 74]]); }   // its window
    }
  }
  return { eaves, lid: left > size * .03, slopes, gables, bits };
}
/** A box without a floor: its corners, its triangles and its colour. Half as long as `l` along (c, s), half as deep as `d`. */
export function block(x, y, low, high, l, d, c, s, rgb) {
  const at = [[-l, -d], [l, -d], [l, d], [-l, d]].map(([u, v]) => [x + u * c - v * s, y + u * s + v * c]); return [[...at.map(p => [...p, low]), ...at.map(p => [...p, high])], [0, 1, 5, 0, 5, 4, 1, 2, 6, 1, 6, 5, 2, 3, 7, 2, 7, 6, 3, 0, 4, 3, 4, 7, 4, 5, 6, 4, 6, 7], rgb];
}
const WIDE = 1400, MOST = 150;   // square metres from which a roof gets rows of machines; how many boxes one roof may have
/** Machines for air on a large flat roof, more on a larger one, and from WIDE on in rows, with roof lights on wide low halls. Made up: the photos show that shops, schools and warehouses have them, not where; a parking deck gets them too, which is wrong there. */
export function machines(r, h, seed, size) {
  const n = size < 320 ? h > 6.5 && size > 45 && lot(seed * 31.3) < .4 ? 1 : 0 : Math.min(7, 1 + Math.floor(size / 520)), out = []; if (!n) return out; const { c, s, U, V } = turned(r), a = Math.min(...U), b = Math.max(...U), d = Math.min(...V), e = Math.max(...V), fits = (u, v) => [[-4, -4], [4, -4], [4, 4], [-4, 4]].every(([p, q]) => inside(r, (u + p) * c - (v + q) * s, (u + p) * s + (v + q) * c)), row = d + (e - d) * (.3 + .4 * lot(seed * 17.9));
  if (size < 320) {   // one thing on a small flat roof: the head of the stairs, a hatch or an air machine
    const which = lot(seed * 73.1), u = a + (b - a) * (.24 + .52 * lot(seed * 19.3)), v = d + (e - d) * (.24 + .52 * lot(seed * 57.7)), long = b - a > e - d, box = (l, w, tall, rgb) => { if ([[-l, -w], [l, -w], [l, w], [-l, w]].every(([p, q]) => inside(r, (u + p * 1.4) * c - (v + q * 1.4) * s, (u + p * 1.4) * s + (v + q * 1.4) * c))) out.push(block(u * c - v * s, u * s + v * c, h, h + tall, l, w, c, s, rgb)); };
    if (which < .27) box(long ? 1.6 : .95, long ? .95 : 1.6, 2.3, which < .13 ? [126, 99, 86] : [172, 166, 156]); else if (which < .65) box(.6, .5, .5, [118, 120, 122]); else box(.55, .55, .95, [186, 187, 184]);
    return out;
  }
  if (size >= WIDE) {   // the roof of a store, a mall or a warehouse: machines in rows as the bays of the hall run, a few larger ones, and on wide low halls rows of roof lights
    const long = b - a > e - d, [p0, p1, q0, q1] = long ? [a, b, d, e] : [d, e, a, b], at = (p, q) => long ? [p, q] : [q, p], gap = 11 + 7 * lot(seed * 3.3), bay = 15 + 8 * lot(seed * 5.9), halls = h < 13 && size > 3200 && lot(seed * 29.1) < .6;
    const put = (p, q, l, w, tall, rgb) => { const [u, v] = at(p, q); if (out.length < MOST && fits(u, v)) out.push(block(u * c - v * s, u * s + v * c, h, h + tall, long ? l : w, long ? w : l, c, s, rgb)); };
    for (let q = q0 + bay * (.35 + .3 * lot(seed * 11.1)), j = 0; q < q1 - 5; q += bay, j++) for (let p = p0 + gap * (.4 + .5 * lot(seed * 13.3 + j)), i = 0; p < p1 - 5; p += gap, i++) {
      const x = lot(seed * 91.7 + i * .618 + j * .377); if (x < .28) continue; const big = x > .93, grey = 142 + 62 * lot(x * 37.3);
      put(p + (lot(x * 9.1) - .5) * 3, q + (lot(x * 7.3) - .5) * 2.4, big ? 3.6 : 1.3 + .9 * lot(x * 13.7), big ? 2.6 : 1 + .5 * lot(x * 3.1), big ? 2.6 : 1 + .8 * lot(x * 5.3), big ? [150, 146, 138] : [grey, grey, grey * .98]);
    }
    if (halls) for (let q = q0 + bay * (.85 + .3 * lot(seed * 11.1)); q < q1 - 5; q += bay) for (let p = p0 + 7; p < p1 - 6; p += 9) put(p, q, 2.2, .75, .32, [196, 210, 216]);   // roof lights, between the rows of machines
    return out;
  }
  for (let k = 0; k < n; k++) { const x = lot(seed * 91.7 + k * .618), u = a + (b - a) * (.08 + .84 * x), v = lot(seed * 7.7 + k * .377) < .6 ? row : d + (e - d) * lot(seed * 47.1 + k * .713); if (!fits(u, v)) continue; const big = .8 + .6 * lot(x * 13.7), grey = 150 + 60 * lot(x * 37.3); out.push(block(u * c - v * s, u * s + v * c, h, h + 1.1 + .7 * lot(x * 5.3), 1.5 * big, 1. * big, c, s, [grey, grey, grey * .98])); }
  return out;
}
