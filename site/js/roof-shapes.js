// Works out, for one square of the city, what its roofs need close to the camera: the edges of flat roofs, and what stands on them. Runs in city-worker.js; roof-things.js draws it.
// Measured: outlines, heights, parapets, and the boxes and tanks (tools/shapes/on_roofs.py). A guess: which box is a lift house, a chimney or an air conditioner. Which of them are cooling machines comes from the city's own list (tools/shapes/machines.py). Made up: pipes and vents, and where the scan of 2017 was not read also small coolers, ducts, skylights and dishes.
import { STACKED, plain } from './shapes.js';
import { PATCH, SIDE, SORT, SPARE } from './roof-models.js';
import { crowd } from './roof-crowd.js';
import { free } from './bytes.js';

const area = (X, Y) => { let a = 0; for (let q = 0, m = X.length; q < m; q++) { const e = (q + 1) % m; a += X[q] * Y[e] - X[e] * Y[q]; } return a / 200; };   // from 0.1 m to m²
const inside = (X, Y, x, y) => { let on = false; for (let q = 0, m = X.length, e = m - 1; q < m; e = q++) if (Y[q] > y !== Y[e] > y && x < X[q] + (X[e] - X[q]) * (y - Y[q]) / (Y[e] - Y[q])) on = !on; return on; };
const gap = (X, Y, x, y) => { let d = 1e9; for (let q = 0, m = X.length, e = m - 1; q < m; e = q++) { const dx = X[q] - X[e], dy = Y[q] - Y[e], t = Math.max(0, Math.min(1, ((x - X[e]) * dx + (y - Y[e]) * dy) / (dx * dx + dy * dy || 1))); d = Math.min(d, Math.hypot(X[e] + dx * t - x, Y[e] + dy * t - y)); } return d; };
/** Moves a box that hangs over the edge of its roof inwards, and says whether there is room for its shade as well. */
function settle({ X, Y }, x, y, w, d, turn) {
  const c = Math.cos(turn), s = Math.sin(turn), m = X.length, corners = more => [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([i, j]) => [i * (w + more) * c - j * (d + more) * s, i * (w + more) * s + j * (d + more) * c]), out = (px, py) => !inside(X, Y, px, py);
  for (let k = 0; k < 4; k++) {
    let mx = 0, my = 0; for (const [a, b] of corners(2)) { const px = x + a, py = y + b; if (!out(px, py)) continue; let best = 1e9, gx = 0, gy = 0; for (let q = 0, e = m - 1; q < m; e = q++) { const dx = X[q] - X[e], dy = Y[q] - Y[e], t = Math.max(0, Math.min(1, ((px - X[e]) * dx + (py - Y[e]) * dy) / (dx * dx + dy * dy || 1))), ax = X[e] + dx * t - px, ay = Y[e] + dy * t - py, l = Math.hypot(ax, ay); if (l < best) { best = l; gx = ax; gy = ay; } } if (best < 40) { if (Math.abs(gx) > Math.abs(mx)) mx = gx; if (Math.abs(gy) > Math.abs(my)) my = gy; } }
    if (!mx && !my) break; x += mx * 1.02; y += my * 1.02;
  }
  return [x, y, corners(5).every(([a, b]) => !out(x + a, y + b))];
}
const chance = (x, y) => { const v = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - Math.floor(v); };

/** Rows of `size` numbers in one long list that grows, because a square has 70,000 of them; as objects of their own they would take ten times the room. */
class Rows {
  constructor(size) { this.size = size; this.n = 0; this.all = new Float64Array(4096 * size); this.slot = new Uint32Array(4096); }
  push(slot, ...v) {
    const { n, size } = this; if (n === this.slot.length) for (const k of ['all', 'slot']) { const was = this[k]; this[k] = new was.constructor(was.length * 2); this[k].set(was); free(was); }
    this.slot[n] = slot; for (let i = 0; i < size; i++) this.all[n * size + i] = v[i]; this.n++;
  }
  /** Sorted by slot, the lowest first, and where each slot starts: one for each patch of each kind. */
  sorted(slots) {
    const { n, size, all, slot } = this, start = new Uint32Array(slots + 1), out = new Float32Array(n * size), order = new Uint32Array(n).map((_, i) => i).sort((a, b) => slot[a] - slot[b] || all[a * size + 1] - all[b * size + 1] || a - b);
    order.forEach((r, k) => { start[slot[r] + 1]++; for (let i = 0; i < size; i++) out[k * size + i] = all[r * size + i]; }); for (let k = 1; k < start.length; k++) start[k] += start[k - 1]; for (const v of [all, slot, order]) free(v); return [out, start];
  }
}

/** `d` is what read() in shapes.js returns, `side` the square's side in metres, `more` what readTops() returns, or null where the scan was not read. */
export function tops(d, palette, side, more, few) {   // few: for a phone, which never draws the tops of parapets from further away
  const all = [], grid = new Map(), BOX = 250, cells = (x0, y0, x1, y1, f) => { for (let i = Math.floor(x0 / BOX); i <= Math.floor(x1 / BOX); i++) for (let j = Math.floor(y0 / BOX); j <= Math.floor(y1 / BOX); j++) f(i * 4096 + j); };
  const buildings = []; let r = 0, c = 0, s = 0, t = 0, bx = 0, by = 0;
  for (let b = 0; b < d.roofs.length; b++) {   // the same walk over the lists as in city()
    bx += d.x[c]; by += d.y[c]; const first = r, end = r + d.roofs[b], v = Math.sin(bx * 1.29898 + by * 7.8233) * 43758.5453, seed = v - Math.floor(v), k = .97 + seed * .06, p = palette[d.wall[b]] || palette[0], B = { bx, by, seed, kind: p[3], rgb: [0, 1, 2].map(i => Math.min(255, p[i] * k)), roofs: [], top: 0, things: [] };
    for (; r < end; r++) {
      const m = d.n[r], X = new Array(m), Y = new Array(m), shut = new Uint8Array(m); let x = bx, y = by, x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
      for (let q = 0; q < m; q++, c++) {
        if (q === 3 && m === 4) { x = X[0] + X[2] - X[1] + d.x[c]; y = Y[0] + Y[2] - Y[1] + d.y[c]; } else if (q || r > first) { x += d.x[c]; y += d.y[c]; }
        X[q] = x; Y[q] = y; shut[q] = (d.edge[c >> 2] >> (c & 3) * 2 & 3) === 1 ? 1 : 0; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
      }
      const R = { X, Y, shut, B, top: d.top[r], rim: d.kind[r] & 7 ? 0 : d.kind[r] >> 3, flat: !(d.kind[r] & 7), box: [x0, y0, x1, y1], size: Math.abs(area(X, Y)) }; B.roofs.push(R); B.top = Math.max(B.top, R.top); all.push(R); cells(x0, y0, x1, y1, k => { const l = grid.get(k); l ? l.push(R) : grid.set(k, [R]); });
    }
    let deck = null; for (const e = t + d.many[b]; t < e; t++) { const on = d.on[t] === STACKED ? deck?.[0] : B.roofs[d.on[t]], up = d.on[t] === STACKED ? deck?.[1] : on.top, h = d.h[t] / 10; if (!on) continue; if (d.on[t] !== STACKED) deck = [on, up + h * 10]; B.things.push([bx + d.tx[t], by + d.ty[t], on, d.w[t] * 2, d.d[t] * 2, d.turn[t] * Math.PI / 256, h, up, d.turn[t] & 1]); } buildings.push(B);
  }
  /** The highest other roof over a place, if any. */
  const over = (x, y, own) => { let best = null; for (const R of grid.get(Math.floor(x / BOX) * 4096 + Math.floor(y / BOX)) || []) if (R !== own && (!best || R.top > best.top) && x >= R.box[0] && x <= R.box[2] && y >= R.box[1] && y <= R.box[3] && inside(R.X, R.Y, x, y)) best = R; return best; };
  const at = v => Math.max(0, Math.min(SIDE - 1, Math.floor(v / PATCH) + SPARE)), patch = (x, z) => at(x) * SIDE + at(z + side), edges = new Rows(10), things = new Rows(9), rims = new Rows(8), high = new Float32Array(SIDE * SIDE), low = new Float32Array(SIDE * SIDE).fill(1e4);

  const third = v => Math.max(0, Math.min(2, Math.floor(v / side * 3)));
  // Edges. Each is [x, top, z, ex, ez, height of its parapet, how much longer (or shorter) it is for each metre inwards at its two ends, sort + colour].
  for (const R of all) {
    if (!R.flat || R.top < 25 || R.size < 14) continue; const { X, Y, B } = R, m = X.length, type = new Uint8Array(m), ux = new Float64Array(m), uy = new Float64Array(m), long = new Float64Array(m);
    for (let q = 0; q < m; q++) {
      const e = (q + 1) % m, dx = X[e] - X[q], dy = Y[e] - Y[q], l = long[q] = Math.hypot(dx, dy) || 1e-6; ux[q] = dx / l; uy[q] = dy / l; if (!R.shut[q]) continue;
      const next = over((X[q] + X[e]) / 2 + uy[q] * 5, (Y[q] + Y[e]) / 2 - ux[q] * 5, R); if (!next) continue; type[q] = next.top > R.top + R.rim + 3 ? 2 : next.top < R.top - 4 ? 0 : next.B === B ? 3 : 1;   // 0 free, 1 a neighbour as high, 2 against a wall, 3 the same roof going on
    }
    for (let q = 0; q < m; q++) {
      if (type[q] === 3 || long[q] < 3) continue; const e = (q + 1) % m, w = (q + m - 1) % m, meet = o => { const cross = ux[q] * uy[o] - uy[q] * ux[o], cos = ux[q] * ux[o] + uy[q] * uy[o]; if (Math.abs(cross) < .12) return 0; return Math.max(-1.6, Math.min(1.6, (type[o] > 1 ? -cos : 1 - cos) / Math.abs(cross) * -Math.sign(cross))); };
      const x = X[q] / 10, z = -Y[q] / 10, sort = type[q] + (R.size < 160 ? 4 : 0);   // small roofs have thinner parapets
      edges.push(patch(X[q] / 10, z), x, R.top / 10, z, X[e] / 10, -Y[e] / 10, R.rim / 10, meet(w), meet(e), sort + Math.floor(B.seed * 31) * 8, Math.round(B.rgb[0]) * 65536 + Math.round(B.rgb[1]) * 256 + Math.round(B.rgb[2]));
      if (!few && R.rim > 2 && R.size > 70 && type[q] < 2 && long[q] > 30) rims.push(third(x) * 3 + third(z + side), x, (R.top + R.rim) / 10, z, X[e] / 10, -Y[e] / 10, meet(w), meet(e), Math.floor(B.seed * 31) / 31);   // from further away only the top of a parapet shows
    }
    if (R.size > 25) for (let q = 0; q < m; q++) { const p = patch(X[q] / 10, -Y[q] / 10); high[p] = Math.max(high[p], R.top / 10 + 4); low[p] = Math.min(low[p], R.top / 10); }
  }

  // Things: [x, up, z, turn, half width, half depth, height, seed, colour].
  let spot = null;   // where the plain box stands, which says what patch it goes by
  const put = (kind, x, y, up, turn, w, d, h, rgb, shade = true) => { if (kind && d > w) { [w, d] = [d, w]; turn += Math.PI / 2; } const [sx, sz] = spot || [Math.round(x / 10), Math.round(-y / 10)]; things.push(kind * SIDE * SIDE + patch(sx, sz), x / 10, up / 10, -y / 10, turn, w / 10, d / 10, h, (chance(x, y) * .98 + .01) * (shade ? 1 : -1), Math.round(rgb[0]) * 65536 + Math.round(rgb[1]) * 256 + Math.round(rgb[2])); };
  const METAL = [150, 150, 146], SHUT = [150, 150, 145];   // SHUT: a box that is not on the city's list of cooling machines, so no fans on it
  const DULL = [[106, 82, 73], [98, 78, 71], [112, 99, 88]];   // old chimney bricks, dark with soot
  /** What a box most likely is, by its size and place. */
  const stand = (x0, y0, x, y, shade, up, w, d2, turn, h, homes, low, rgb, cool) => {
    spot = [Math.round(x0 / 10), Math.round(-y0 / 10)]; const a = chance(x, y); if (!d2) { put(SORT.TANK, x, y, up, turn, w, w, h, [98, 84, 71], shade); return; }
    const size = w * d2 * .04; if (cool) { put(size > 8 && h > 2.5 && Math.max(w, d2) > 1.6 * Math.min(w, d2) && Math.max(w, d2) < 3.2 * Math.min(w, d2) ? SORT.COOLER : size < 7 && h < 2.6 ? SORT.CONDENSER : SORT.UNIT, x, y, up, turn, w, d2, h, METAL, shade); return; }
    const long = Math.max(w, d2) / Math.min(w, d2), own = h > 2.1 && size > 8 || h > 3.4;   // what is high and narrow is a shaft or a stack of the house's own brick, no machine
    const kind = own ? size < 3.5 ? SORT.CHIMNEY : SORT.HOUSE : h > 1.5 && size < 5.5 && low && homes && a < .75 ? SORT.CHIMNEY : h < 1.65 && size > 1.6 && size < 34 && low && a < (size < 6 ? .2 : .3) ? SORT.SKYLIGHT : size < 7 && h < 2.2 ? SORT.CONDENSER : SORT.UNIT;
    put(kind, x, y, up, turn, w, d2, h, kind === SORT.CHIMNEY && homes && up < 600 ? DULL[Math.floor(chance(y, x) * 3) % 3] : own && rgb ? plain(rgb) : own ? METAL : SHUT, shade);   // only houses have brick chimneys; a tower's shafts are like its walls, or metal
  };
  for (const [x, y, up, w, d2, turn, h, rgb, cool] of more || []) stand(x, y, x, y, true, up * 10, w, d2, turn, h, false, false, rgb, cool);
  for (const B of buildings) {
    const homes = B.kind < 2 || B.kind === 5, taken = [];
    for (const [x0, y0, R, w, d2, turn, h, up, cool] of B.things) { const [x, y, shade] = more ? [x0, y0, settle(R, x0, y0, w, d2 || w, turn)[2]] : settle(R, x0, y0, w, d2 || w, turn); taken.push([x, y, Math.max(w, d2) + 6]); stand(x0, y0, x, y, shade, up, w, d2, turn, h, homes, B.top < 300, B.kind === 3 ? null : B.rgb, cool); }
    for (const [sort, x, y, top, w, d2, turn, h, rgb] of crowd(B.roofs, B.things.map(v => [v[0], v[1], Math.max(v[3], v[4])]), B.bx, B.by, B.kind)) { spot = [Math.round(x / 10), Math.round(-y / 10)]; taken.push([x, y, Math.max(w, d2) + 6]); put(sort, x, y, top, turn, w, d2, h, rgb || plain(B.rgb)); }   // made-up machines on large bare roofs, the same as city() draws from afar
    spot = null; for (const R of B.roofs) {
      if (!R.flat || R.size < 32 || R.top < 40) continue; const [x0, y0, x1, y1] = R.box, few = more ? Math.min(5, 1 + Math.floor(R.size / 90)) : Math.min(9, 2 + Math.floor(R.size / 70)), way = facing(R);
      for (let k = 0; k < few; k++) {
        const x = x0 + (x1 - x0) * chance(x0 + k * 7.1, y1 + k * 3.7), y = y0 + (y1 - y0) * chance(y0 + k * 5.3, x1 - k * 2.9), a = chance(x * 1.7, y * 2.3), b = chance(y, x), office = !homes || B.top > 350;
        const [kind, w, d2, h] = a < .34 || more && a > .5 ? [SORT.PIPE, .9, .9, .5 + b * .5] : a < .52 ? [SORT.CAP, 2.4 + b, 2.4 + b, .55 + b * .4] : a < .74 ? [SORT.CONDENSER, 4.4 + b * 2, 3.8 + b, .75 + b * .35] : a < .86 && R.size > 90 ? [SORT.RUN, 16 + 40 * b, .9, .28] : a < .92 || office ? [SORT.PIPE, 1.3, 1.3, .8 + b * .6] : a < .96 ? [SORT.DISH, 4, 4, 1.1] : [SORT.SKYLIGHT, 5 + 3 * b, 4.5, .55], need = Math.max(w, d2) + 5;
        if (!inside(R.X, R.Y, x, y) || gap(R.X, R.Y, x, y) < need + 2 || taken.some(o => Math.hypot(o[0] - x, o[1] - y) < o[2] + need)) continue; const top = over(x, y, R); if (top && top.top >= R.top) continue; taken.push([x, y, need]); put(kind, x, y, R.top, way + (b < .5 ? 0 : Math.PI / 2), w, d2, h, METAL);
      }
    }
  }
  const [edge, edgeAt] = edges.sorted(SIDE * SIDE), [thing, thingAt] = things.sorted(Object.keys(SORT).length * SIDE * SIDE), [rim, rimAt] = rims.sorted(9); return { rim, rimAt, edge, edgeAt, thing, thingAt, high, low };
}
function facing({ X, Y }) { let best = -1, a = 0; for (let q = 0, m = X.length; q < m; q++) { const e = (q + 1) % m, dx = X[e] - X[q], dy = Y[e] - Y[q], d = dx * dx + dy * dy; if (d > best) { best = d; a = Math.atan2(dy, dx); } } return a; }
