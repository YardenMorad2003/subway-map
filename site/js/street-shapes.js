// Builds the shapes of one square's streets: roads a little lower than the sidewalks, curbs, painted lines, ramps and parked cars. Runs in city-worker.js.
// The data, site/data/g/, comes from tools/streets/pack.py, which describes it. Drawn by streets.js.
import earcut from '../vendor/earcut.js';
import { drives, ways } from './life-ways.js';
import { outside } from './suburb-trees.js';
import { DOOR, GRILLE, LID, wear } from './road-wear.js';

export const SUNK = .15, CURB = .16;   // metres: how far the road lies below the sidewalk, how wide the curb stone is
export const [ROAD, WALK, PLAZA, FACE, STONE, GUTTER, SETT] = [0, 1, 2, 3, 4, 5, 6];   // kinds of surface
export const [SOLID, DASH, DOUBLE, ZEBRA, LINES, STOP, GREEN, BIKE, RED, HATCH, BUS, ARROW, LADDER, RAMP, HUMP, BUMP] = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15];   // kinds of paint
const CELL = 2000, TILE = 500, UNIT = 10, NET = 25, [LAMP, SEDAN, SUV, VAN, TRUCK, TAXI] = [0, 9, 10, 11, 12, 13];
export const quarter = t => (t % 4 >> 1) + (t >> 3) * 2;   // which quarter of the square a tile is in
const area = r => { let s = 0; for (let i = 0, n = r.length; i < n; i += 2) s += r[i] * r[(i + 3) % n] - r[(i + 2) % n] * r[i + 1]; return s; };
const chance = (x, y) => { const v = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - Math.floor(v); };

// Under the Battery the tunnel to Brooklyn and the underpass of the FDR Drive run below the park. The city's drawing has their curbs and paint like any street's, and lines lay across the lawns and the East Coast Memorial
// (tools/streets/tunnels.py takes the asphalt and the lanes of through traffic away, inside the same outline). No road runs inside the park, so everything painted there goes. After a change here: node tools/life/far.mjs, for the cars seen from the air.
const BATTERY = [-5712, -2868, -5657, -2863, -5655, -2813, -5513, -2810, -5444, -2833, -5456, -2985, -5439, -3028, -5402, -3075, -5402, -3090, -5417, -3107, -5419, -3181, -5443, -3179, -5446, -3159, -5473, -3149, -5489, -3182, -5483, -3194, -5500, -3250, -5540, -3240, -5570, -3205, -5645, -3118, -5730, -2990, -5745, -2925];
export const buried = (x, y) => { if (x < -5745 || x > -5402 || y < -3250 || y > -2810) return false; const B = BATTERY; let in_ = false; for (let a = 0, b = B.length - 2; a < B.length; b = a, a += 2) if (B[a + 1] > y !== B[b + 1] > y && x < (B[b] - B[a]) * (y - B[a + 1]) / (B[b + 1] - B[a + 1]) + B[a]) in_ = !in_; return in_; };
/** The lines of a square without those of the roads under the Battery. `at`: the square's corner on the map. */
function unburied(all, at) {
  if (!at || at[0] > -5402 || at[0] + CELL < -5745 || at[1] > -2810 || at[1] + CELL < -3250) return all; const keep = (list, step, o) => { const out = []; for (let i = 0; i < list.length; i += step) if (!buried(at[0] + list[i + o], at[1] + list[i + o + 1])) for (let k = 0; k < step; k++) out.push(list[i + k]); return out; };
  return { marks: keep(all.marks, 7, 1), curbs: keep(all.curbs, 5, 0) };
}

/** @param b the unpacked bytes of a square; @param pave what tools/streets/pave.py knows about it: `old`, outlines of historic districts, and `setts`, roads of stone blocks, both in metres from the square's corner, `bus`, red lanes, `more`, other lines that the square lacks, and `drives`, streets that it has no lanes for (tools/streets/drives.mjs); `at`, the square's corner on the map, tells where New York's taxis don't park */
export function streets(b, pave = {}) {
  const head = new DataView(b.buffer, b.byteOffset), ground = head.getUint32(0, true), edges = new Map(), out = surfaces(b.subarray(8, 8 + ground), edges, pave); return dressed(out, edges, unburied(lines(b.slice(8 + ground)), pave.at), pave);
}
/** Paint, wear, lanes, parked cars and lamps for surfaces that are there: the second half of streets(), which suburb-streets.js needs too. `all` holds marks and curbs as lines() gives them, `edges` the rims of the roads;
 *  `parked`: other stretches of curb for cars and lamps than those the lanes are read from; `extra`: more for the list of cars, as kind, x, y, turn, 0. */
export function dressed(out, edges, all, pave = {}, parked, extra = []) {
  const { marks, curbs } = apart(all), late = drives(pave.drives), roads = ways(marks, curbs, out, late), along = kerbs(late.length ? [parked || curbs, ...late.map(s => s.curbs)].flatMap(v => [...v]) : parked || curbs, edges, marks, pave.bus, pave.at, pave.stops); for (const v of extra) along.push(v);
  return Object.assign(out, paint(marks, edges, roads, curbs, among((pave.setts || []).map(p => p[0])), pave.bus, pave.more), { along: new Float32Array(along), ways: roads });
}

/** Whether a place lies in one of the outlines. */
function among(list = []) {
  const boxes = list.map(r => { let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (let i = 0; i < r.length; i += 2) { a = Math.min(a, r[i]); c = Math.max(c, r[i]); b = Math.min(b, r[i + 1]); d = Math.max(d, r[i + 1]); } return [a, b, c, d]; });
  return (x, y) => list.some((r, k) => { const [a, b, c, d] = boxes[k]; if (x < a || x > c || y < b || y > d) return false; let in_ = false; for (let i = 0, j = r.length - 2; i < r.length; j = i, i += 2) if (r[i + 1] > y !== r[j + 1] > y && x < (r[j] - r[i]) * (y - r[i + 1]) / (r[j + 1] - r[i + 1]) + r[i]) in_ = !in_; return in_; });
}
/** Which way a surface runs, 256 for half a turn, by its longest edges. */
function runs(r) { let s = 0, c = 0; for (let i = 0, n = r.length; i < n; i += 2) { const x = r[(i + 2) % n] - r[i], y = r[(i + 3) % n] - r[i + 1], a = Math.atan2(y, x) * 2, l = x * x + y * y; s += Math.sin(a) * l; c += Math.cos(a) * l; } return Math.round((Math.atan2(s, c) / 2 / Math.PI + 1) * 256) & 255; }

const ROUGH = .8;   // metres
/** Which corners of an outline are worth keeping from afar, where a pixel covers half a metre and more: without them no edge moves by more than ROUGH. Those on the edge of a tile all stay, or gaps would open to the next one. */
function kept(r) {
  const n = r.length / 2, keep = new Uint8Array(n), edge = v => v < .01 || v > TILE - .01; if (n < 5) return keep.fill(1);
  let far = 0, most = -1; keep[0] = 1; for (let i = 0; i < n; i++) { const d = Math.hypot(r[i * 2] - r[0], r[i * 2 + 1] - r[1]); if (d > most) { most = d; far = i; } if (edge(r[i * 2]) || edge(r[i * 2 + 1])) keep[i] = 1; } keep[far] = 1;
  const go = (a, c) => {   // between two that stay; c may be n, the first once more
    let worst = 0, at = -1; const x = r[a * 2], y = r[a * 2 + 1], X = r[c % n * 2] - x, Y = r[c % n * 2 + 1] - y, l = X * X + Y * Y || 1;
    for (let i = a + 1; i < c; i++) { const dx = r[i * 2] - x, dy = r[i * 2 + 1] - y, t = Math.max(0, Math.min(1, (dx * X + dy * Y) / l)), d = Math.hypot(dx - X * t, dy - Y * t); if (d > worst) { worst = d; at = i; } }
    if (worst > ROUGH) { keep[at] = 1; go(a, at); go(at, c); }
  };
  let last = 0; for (let i = 1; i <= n; i++) if (i === n || keep[i]) { go(last, i); last = i; } return keep;
}
function surfaces(b, edges, pave) {
  let at = 0; const number = () => { let v = 0, k = 1, c; do { c = b[at++]; v += (c & 127) * k; k *= 128; } while (c > 127); return v; }, signed = () => { const v = number(); return v & 1 ? -(v + 1) / 2 : v / 2; };   // the sign is the last bit
  const P = [], A = [], I = [], tiles = [], drawn = [], old = among(pave.old);
  for (let t = 0; t < 16; t++) {
    const ox = t % 4 * TILE, oy = Math.floor(t / 4) * TILE, lists = [[], [], [], []], afar = pave.far ? [[], []] : lists, from = P.length / 3, corner = (x, h, y, kind, way, more = 0, aged = 0) => { P.push(x + ox, h, -(y + oy)); A.push(kind, way, more, aged); return P.length / 3 - 1; };
    for (let n = signed(); n > 0; n--) {
      const kind = signed(), way = signed(), rings = [], flat = [], holes = []; for (let r = signed(); r > 0; r--) { const ring = []; let x = 0, y = 0; for (let c = signed(); c > 0; c--) { x += signed(); y += signed(); ring.push(x / UNIT, y / UNIT); } rings.push(ring); }
      const q = P.length / 3, r0 = rings[0] || [0, 0]; let mx = 0, my = 0; for (let i = 0; i < r0.length; i += 2) { mx += r0[i]; my += r0[i + 1]; } const aged = kind !== ROAD && old(mx * 2 / r0.length + ox, my * 2 / r0.length + oy) ? 255 : 0; rings.forEach((r, k) => { if (k) holes.push(flat.length / 2); for (let i = 0; i < r.length; i += 2) { flat.push(r[i], r[i + 1]); corner(r[i], 0, r[i + 1], kind, way, 0, aged); } });
      const list = lists[kind === ROAD ? 1 : 0]; for (const i of earcut(flat, holes)) list.push(q + i);
      if (pave.far) { const few = [], gaps = [], who = []; let from = q; rings.forEach((r, k) => { const keep = kept(r); let n = 0; for (const v of keep) n += v; if (n > 2) { if (k) gaps.push(few.length / 2); keep.forEach((v, i) => { if (v) { few.push(r[i * 2], r[i * 2 + 1]); who.push(from + i); } }); } from += r.length / 2; }); const to = afar[kind === ROAD ? 1 : 0]; for (const i of earcut(few, gaps)) to.push(who[i]); }
      if (kind !== ROAD) continue;
      rings.forEach((r, k) => {   // the road is to the left of each edge
        if ((area(r) > 0) === k > 0) { const back = []; for (let i = r.length - 2; i >= 0; i -= 2) back.push(r[i], r[i + 1]); r = back; } const m = r.length / 2, X = i => r[(i + m) % m * 2], Y = i => r[(i + m) % m * 2 + 1], cut = i => X(i) === X(i + 1) && (X(i) === 0 || X(i) === TILE) || Y(i) === Y(i + 1) && (Y(i) === 0 || Y(i) === TILE);
        const side = i => { const x = X(i + 1) - X(i), y = Y(i + 1) - Y(i), l = Math.hypot(x, y) || 1; return [y / l, -x / l]; }, miter = (i, a) => { const p = cut(i - 1) ? a : side(i - 1), n = cut(i) ? a : side(i), x = p[0] + n[0], y = p[1] + n[1], l = Math.max(.7, (x * x + y * y) / 2); return [x / l, y / l]; };
        for (let i = 0; i < m; i++) {
          if (cut(i)) continue; const s = side(i), u = miter(i, s), v = miter(i + 1, s), x = X(i), y = Y(i), x2 = X(i + 1), y2 = Y(i + 1), way2 = Math.round(Math.atan2(y2 - y, x2 - x) / Math.PI * 128 + 256) & 255, granite = old((x + x2) / 2 + ox, (y + y2) / 2 + oy) ? 255 : 0; let a = corner(x, -SUNK, y, FACE, way2, 0, granite), c = corner(x2, -SUNK, y2, FACE, way2, 0, granite), d = corner(x2, 0, y2, FACE, way2, 0, granite), e = corner(x, 0, y, FACE, way2, 0, granite); lists[2].push(a, e, c, c, e, d);
          a = corner(x, 0, y, STONE, way2, 0, granite); c = corner(x2, 0, y2, STONE, way2, 0, granite); d = corner(x2 + v[0] * CURB, 0, y2 + v[1] * CURB, STONE, way2, 0, granite); e = corner(x + u[0] * CURB, 0, y + u[1] * CURB, STONE, way2, 0, granite); lists[2].push(a, d, c, a, e, d);
          a = corner(x, -SUNK, y, GUTTER, way2, 255); c = corner(x2, -SUNK, y2, GUTTER, way2, 255); d = corner(x2 - v[0] * .7, -SUNK, y2 - v[1] * .7, GUTTER, way2); e = corner(x - u[0] * .7, -SUNK, y - u[1] * .7, GUTTER, way2); lists[3].push(a, c, d, a, d, e);
          const steps = Math.ceil(Math.hypot(x2 - x, y2 - y) / 12); let last = -1; for (let f = 0; f <= steps; f++) { const k = Math.floor((x + (x2 - x) * f / steps + ox) / NET) * 1000 + Math.floor((y + (y2 - y) * f / steps + oy) / NET); if (k === last) continue; last = k; let l = edges.get(k); if (!l) edges.set(k, l = []); l.push(x + ox, y + oy, x2 + ox, y2 + oy); }
        }
      });
    }
    for (const rings of pave.setts || []) {   // stone blocks lie on the road, each piece in the tile of its first corner
      if (Math.min(3, Math.floor(rings[0][0] / TILE)) !== t % 4 || Math.min(3, Math.floor(rings[0][1] / TILE)) !== Math.floor(t / 4)) continue; const q = P.length / 3, way = runs(rings[0]), flat = [], holes = []; rings.forEach((r, k) => { if (k) holes.push(flat.length / 2); for (let i = 0; i < r.length; i += 2) { flat.push(r[i], r[i + 1]); corner(r[i] - ox, 0, r[i + 1] - oy, SETT, way); } }); for (const i of earcut(flat, holes)) { lists[1].push(q + i); if (pave.far) afar[1].push(q + i); }
    }
    if (P.length / 3 === from) continue; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (let i = from * 3; i < P.length; i += 3) { x0 = Math.min(x0, P[i]); x1 = Math.max(x1, P[i]); y0 = Math.min(y0, P[i + 2]); y1 = Math.max(y1, P[i + 2]); }
    const tile = { t, parts: [], ball: [(x0 + x1) / 2, (y0 + y1) / 2, Math.hypot(x1 - x0, y1 - y0) / 2] }; tiles.push(tile); drawn.push([tile, lists, afar]);
  }
  // From far off a quarter of the square is drawn at once, so its sidewalks and then its roads follow each other in the list. Curbs and gutters, two thirds of all triangles, are only for close by.
  const quarters = [], put = (tile, l, k) => { tile.parts[k] = [I.length, l.length]; for (const i of l) I.push(i); };
  for (let q = 0; q < 4; q++) { const own = drawn.filter(([v]) => quarter(v.t) === q), from = I.length; for (const k of [0, 1]) for (const [tile, lists] of own) put(tile, lists[k], k); quarters.push([from, I.length - from]); }
  if (pave.far) for (let q = 0; q < 4; q++) { const from = I.length; for (const k of [0, 1]) for (const [v, , afar] of drawn) if (quarter(v.t) === q) for (const i of afar[k]) I.push(i); quarters[q] = [from, I.length - from]; }   // of the same corners, but only those that still show: round curbs take most of them
  for (const k of [2, 3]) for (const [tile, lists] of drawn) put(tile, lists[k], k);
  return { quarters, position: new Float32Array(P), about: new Uint8Array(A), index: new Uint32Array(I), tiles };
}

/** The outlines of a square's roads alone, each with its holes, in metres from the square's corner. @param b the unpacked bytes of a square */
export function roads(b) {
  let at = 8; const out = [], number = () => { let v = 0, k = 1, c; do { c = b[at++]; v += (c & 127) * k; k *= 128; } while (c > 127); return v & 1 ? -(v + 1) / 2 : v / 2; };
  for (let t = 0; t < 16; t++) for (let n = number(); n > 0; n--) { const kind = number(), rings = []; number(); for (let r = number(); r > 0; r--) { const ring = []; let x = t % 4 * TILE, y = Math.floor(t / 4) * TILE; for (let c = number(); c > 0; c--) { x += number() / UNIT; y += number() / UNIT; ring.push(x, y); } rings.push(ring); } if (kind === ROAD) out.push(rings); }
  return out;
}

/** Undo the bundles of pack.py: marks as kind, x, y, angle, length, width and start of the dashes; curbs as x, y, angle, length and flags. x and y are the middle. */
function lines(b) {
  const [bundles, all, sorts] = new Uint32Array(b.buffer, 0, 3), marks = [], curbs = []; let at = 12; const one = n => { at += n; return b.subarray(at - n, at); }, two = n => { const lo = one(n), hi = one(n); return i => lo[i] | hi[i] << 8; };
  const sort = one(sorts * 2), dx = two(bundles), y = two(bundles), turn = two(bundles), long = two(bundles), phase = one(bundles), many = one(bundles), which = one(all), off = two(all);
  for (let i = 0, k = 0, x = 0; i < bundles; i++) {
    x += dx(i); const a = turn(i) / 65536 * 2 * Math.PI, X = x / 65536 * CELL, Y = y(i) / 65536 * CELL, l = long(i) / 100;
    for (const end = k + many[i]; k < end; k++) { const o = (off(k) - 32768) / 100, px = X - Math.sin(a) * o, py = Y + Math.cos(a) * o, kind = sort[which[k] * 2], wide = sort[which[k] * 2 + 1]; if (kind === 64) curbs.push(px, py, a, l, wide); else marks.push(kind, px, py, a, l, wide / 20, phase[i] / 256 * 12); }
  }
  return { marks, curbs };
}

/** What is painted on a square's streets, as kind, x, y, angle, length, width and start of the dashes. @param b the unpacked bytes of a square */
export const marked = b => apart(lines(b.slice(8 + new DataView(b.buffer, b.byteOffset).getUint32(0, true)))).marks;

/** Where streets meet at a sharp angle, or an island splits one, crosswalks were painted over each other, and stop lines over them. Each ends here where the other begins, and one that is mostly covered goes. */
function apart(all) {
  const { marks } = all, cross = [], net = new Map(), key = (x, y) => Math.floor(x / 24) * 1000 + Math.floor(y / 24), walk = k => k === ZEBRA || k === LINES || k === LADDER; for (let i = 0; i < marks.length; i += 7) if (walk(marks[i]) || marks[i] === STOP) { cross.push(i); const k = key(marks[i + 1], marks[i + 2]); net.has(k) ? net.get(k).push(i) : net.set(k, [i]); }
  /** The part of mark i that lies on crosswalk o, in metres along i. */
  const covered = (i, o) => { const [, x, y, a, l, w] = marks.slice(i, i + 6), [, p, q, b, m, d] = marks.slice(o, o + 6), u = Math.cos(a), v = Math.sin(a), s = Math.cos(b), t = Math.sin(b); let lo = 1e9, hi = -1e9; for (let k = .15 - l / 2; k < l / 2; k += .3) for (const e of [-.42, 0, .42]) { const dx = x + u * k - v * e * w - p, dy = y + v * k + u * e * w - q; if (Math.abs(dx * s + dy * t) < m / 2 && Math.abs(dy * s - dx * t) < d / 2) { lo = Math.min(lo, k - .15); hi = Math.max(hi, k + .15); } } return hi > lo ? [lo, hi] : null; };
  for (const i of cross) for (let c = -1; c < 2; c++) for (let d = -1; d < 2; d++) for (const o of net.get(key(marks[i + 1] + c * 24, marks[i + 2] + d * 24)) || []) {
    if (o <= i || !marks[i + 4] || !marks[o + 4] || Math.hypot(marks[o + 1] - marks[i + 1], marks[o + 2] - marks[i + 2]) > (marks[i + 4] + marks[o + 4]) / 2 + 4) continue; let best = null;
    for (const [n, by] of [[i, o], [o, i]]) { if (!walk(marks[by])) continue; const r = covered(n, by); if (!r) continue; const h = marks[n + 4] / 2, front = r[0] + h, back = h - r[1], loss = 2 * h - Math.max(front, back); if (!best || loss < best.loss) best = { n, loss, from: front > back ? -h : r[1], long: Math.max(front, back) }; }
    if (!best) continue; const { n, from, long } = best; if (long < 3 || long < marks[n + 4] * .3) { marks[n + 4] = 0; continue; } const m = from + long / 2; marks[n + 1] += Math.cos(marks[n + 3]) * m; marks[n + 2] += Math.sin(marks[n + 3]) * m; marks[n + 4] = long;
  }
  // Two crosswalks side by side on one side of a crossing, as where an avenue has a median (Park Avenue at 50th Street): the city's centre lines end twice there. The shorter one goes.
  for (const i of cross) if (walk(marks[i]) && marks[i + 4]) for (let c = -1; c < 2; c++) for (let d = -1; d < 2; d++) for (const o of net.get(key(marks[i + 1] + c * 24, marks[i + 2] + d * 24)) || []) {
    if (o <= i || !walk(marks[o]) || !marks[o + 4] || !marks[i + 4] || Math.abs(Math.sin(marks[o + 3] - marks[i + 3])) > .3) continue; const u = Math.cos(marks[i + 3]), v = Math.sin(marks[i + 3]), dx = marks[o + 1] - marks[i + 1], dy = marks[o + 2] - marks[i + 2], along = Math.abs(dx * u + dy * v), beside = Math.abs(dy * u - dx * v), short = Math.min(marks[i + 4], marks[o + 4]);
    if (beside < (marks[i + 5] + marks[o + 5]) / 2 + 3.5 && (marks[i + 4] + marks[o + 4]) / 2 - along > .6 * short) marks[(marks[o + 4] < marks[i + 4] ? o : i) + 4] = 0;
  }
  const kept = []; for (let i = 0; i < marks.length; i += 7) if (marks[i + 4]) for (let k = 0; k < 7; k++) kept.push(marks[i + k]); return { ...all, marks: kept };
}

/** Everything flat that is a rectangle, by tile and in the order of drawing: wear of the road, painted lines, patches and lids over them, and ramps. Each is four numbers for its place (x, y, angle, length) and four for its sort (kind, width, start of the pattern, one more). */
function paint(marks, edges, ways, curbs, stone, bus = [], more = []) {
  const lists = Array.from({ length: 64 }, () => [[], []]), put = (layer, kind, x, y, turn, long, wide, start, more = 0) => { const [p, s] = lists[(Math.max(0, Math.min(3, Math.floor(y / TILE))) * 4 + Math.max(0, Math.min(3, Math.floor(x / TILE)))) * 4 + layer]; p.push(x, y, turn, long); s.push(kind, wide, start, more); };
  const off = (x, y) => within(edges, x, y) < -.1;   // null, where no curb is near, counts as road
  wear(ways, curbs, (over, ...v) => { const walk = v[0] === LID ? v[7] >= 3 : v[0] === DOOR || v[0] === GRILLE; if (off(v[1], v[2]) === walk) put(over ? 2 : 0, ...v); }, stone);
  for (let i = 0; i < bus.length; i += 4) {   // first, so that lines lie on top; see tools/streets/bus.mjs
    const [x, y, long] = [bus[i] / 10, bus[i + 1] / 10, bus[i + 2] / 10], turn = bus[i + 3] / 256 * Math.PI, u = Math.cos(turn), v = Math.sin(turn); put(1, RED, x, y, turn, long, 3.1, 0, chance(x, y)); for (let s = 12 - long / 2; s < long / 2 - 6; s += 60) put(1, BUS, x + u * s, y + v * s, turn, 5, 2.4, 0, chance(y, s));
  }
  for (let i = 0; i < more.length; i += 6) { const x = more[i + 1] / 10, y = more[i + 2] / 10; if (!off(x, y)) put(1, more[i], x, y, more[i + 4] / 2048 * Math.PI, more[i + 3] / 10, more[i + 5] / 20, 0, chance(x, y)); }   // see tools/streets/more.mjs
  for (let i = 0; i < marks.length; i += 7) {
    const [kind, x, y, turn, long, wide, start] = marks.slice(i, i + 7); if (kind !== ZEBRA && kind !== LINES && kind !== LADDER && off(x, y)) continue; put(1, kind, x, y, turn, long, wide, start, chance(x, y));
    if (kind !== ZEBRA && kind !== LINES && kind !== LADDER) continue;
    for (const end of [0, Math.PI]) {   // a ramp down to the road where people step off the curb
      const ux = Math.cos(turn + end), uy = Math.sin(turn + end), px = x + ux * (long / 2 - 2.5), py = y + uy * (long / 2 - 2.5); let best = 7, way = 0; const seen = new Set();
      for (const f of [0, 5]) for (const e of [edges.get(Math.floor((px + ux * f) / NET) * 1000 + Math.floor((py + uy * f) / NET))]) {
        if (!e || seen.has(e)) continue; seen.add(e); for (let q = 0; q < e.length; q += 4) { const ex = e[q + 2] - e[q], ey = e[q + 3] - e[q + 1], over = ux * ey - uy * ex; if (Math.abs(over) < 1e-6) continue; const wx = e[q] - px, wy = e[q + 1] - py, s = (wx * ey - wy * ex) / over, t = (wx * uy - wy * ux) / over; if (s > 0 && s < best && t >= -.02 && t <= 1.02) { best = s; way = Math.atan2(-ex, ey); } }
      }
      if (best < 7 && Math.cos(way - turn - end) > .6) put(3, RAMP, px + ux * best, py + uy * best, way, 1.35, Math.min(wide * .62, 2.4), chance(x, y) * 12);
    }
  }
  const all = lists.reduce((n, l) => n + l[0].length, 0), place = new Float32Array(all), sort = new Float32Array(all), spans = []; let at = 0;
  const far = [0, 1, 2, 3].map(() => [0, 0]); [...lists.keys()].sort((a, b) => a % 4 - b % 4 || quarter(a >> 2) - quarter(b >> 2) || a - b).forEach(k => {   // the lines of a quarter of the square follow each other
    const [p, s] = lists[k]; if (!p.length) return; if (k % 4 === 1) { const q = far[quarter(k >> 2)]; if (!q[1]) q[0] = at; q[1] += p.length; } place.set(p, at); sort.set(s, at); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (let i = 0; i < p.length; i += 4) { const h = p[i + 3] / 2; x0 = Math.min(x0, p[i] - h); x1 = Math.max(x1, p[i] + h); y0 = Math.min(y0, p[i + 1] - h); y1 = Math.max(y1, p[i + 1] + h); }
    spans.push([k % 4, at, p.length, [(x0 + x1) / 2, -(y0 + y1) / 2, Math.hypot(x1 - x0, y1 - y0) / 2 + 12], k >> 2]); at += p.length;
  });
  return { place, sort, spans, far };
}

/** How far a place is inside the road, negative outside; null where no curb is near. The road is to the left of every edge. */
function within(edges, x, y) {
  let best = 1e9, sign = 0; const i = Math.floor(x / NET), j = Math.floor(y / NET);
  for (let a = i - 1; a <= i + 1; a++) for (let b = j - 1; b <= j + 1; b++) {
    const e = edges.get(a * 1000 + b); if (!e) continue; for (let q = 0; q < e.length; q += 4) {
      const ex = e[q + 2] - e[q], ey = e[q + 3] - e[q + 1], px = x - e[q], py = y - e[q + 1], t = Math.max(0, Math.min(1, (px * ex + py * ey) / (ex * ex + ey * ey))), dx = px - ex * t, dy = py - ey * t, d = dx * dx + dy * dy, side = ex * py - ey * px;
      if (d < best - 1e-6) { best = d; sign = side; } else if (d < best + 1e-6 && Math.abs(side) > Math.abs(sign)) sign = side;   // at a corner two edges are equally near
    }
  }
  return best > 1e8 ? null : Math.sqrt(best) * (sign < 0 ? -1 : 1);
}

/** The nearest place on a curb: how far (less than 0 beside the road), x, y; null where none is near. */
function foot(edges, x, y) {
  let best = 1e9, sign = 0, fx = 0, fy = 0; const i = Math.floor(x / NET), j = Math.floor(y / NET);
  for (let a = i - 1; a <= i + 1; a++) for (let b = j - 1; b <= j + 1; b++) {
    const e = edges.get(a * 1000 + b); if (!e) continue; for (let q = 0; q < e.length; q += 4) {
      const ex = e[q + 2] - e[q], ey = e[q + 3] - e[q + 1], px = x - e[q], py = y - e[q + 1], t = Math.max(0, Math.min(1, (px * ex + py * ey) / (ex * ex + ey * ey))), dx = px - ex * t, dy = py - ey * t, d = dx * dx + dy * dy, side = ex * py - ey * px;
      if (d < best - 1e-6) { best = d; sign = side; fx = x - dx; fy = y - dy; } else if (d < best + 1e-6 && Math.abs(side) > Math.abs(sign)) sign = side;
    }
  }
  return best > 1e8 ? null : [Math.sqrt(best) * (sign < 0 ? -1 : 1), fx, fy];
}

const LONG = { [SEDAN]: 4.76, [SUV]: 4.9, [VAN]: 5.72, [TRUCK]: 7.24, [TAXI]: 4.9 }, HALF = { [SEDAN]: .92, [SUV]: .95, [VAN]: 1, [TRUCK]: 1.2, [TAXI]: .94 };   // metres: how long the cars of a kind are, and half as wide (car-shapes.js)
/** Parked cars and lamps along the curbs. The city says where cars may park and how a street runs; which cars stand there, and how full a street is, is made up. tools/life/parked.mjs counts what is wrong with them. */
function kerbs(curbs, edges, marks, bus = [], at_, stops = []) {
  const away = (x, y) => at_ && outside(x + at_[0], y + at_[1]), cap = (v, a, b) => Math.max(a, Math.min(b, v));
  const buses = (x, y) => { for (let i = 0; i < bus.length; i += 4) { const dx = x - bus[i] / 10, dy = y - bus[i + 1] / 10, l = bus[i + 2] / 20; if (dx * dx + dy * dy > l * l + 4) continue; const a = bus[i + 3] / 256 * Math.PI; if (Math.abs(dy * Math.cos(a) - dx * Math.sin(a)) < 1.9) return true; } return false; };   // no parking on a bus lane
  const O = [], taken = new Map(), key = (x, y) => Math.floor(x / 6) * 1000 + Math.floor(y / 6);
  // Crosswalks and bike lanes, noted where they lie: how far from their middle a car may come along and across them.
  const paint = new Map(), spot = (x, y) => Math.floor(x / 12) * 1000 + Math.floor(y / 12); for (let i = 0; i < marks.length; i += 7) {
    const [kind, x, y, turn, long, wide] = marks.slice(i, i + 6), walk = kind === ZEBRA || kind === LINES || kind === LADDER; if (!walk && kind !== GREEN || long < .5) continue; const u = Math.cos(turn), v = Math.sin(turn), one = [x, y, u, v, long / 2 + (walk ? .2 : 0), wide / 2 + (walk ? .6 : -.1)];
    let last = -1; for (let n = Math.ceil(long / 6), k = 0; k <= n; k++) { const q = spot(x + u * long * (k / n - .5), y + v * long * (k / n - .5)); if (q !== last) { last = q; paint.has(q) ? paint.get(q).push(one) : paint.set(q, [one]); } }
  }
  const painted = (x, y, ux, uy, long, half) => { for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const [mx, my, u, v, l, w] of paint.get(spot(x, y) + a * 1000 + b) || []) for (let s = -1; s < 2; s++) for (let t = -1; t < 2; t += 2) { const dx = x + ux * s * long - uy * t * half - mx, dy = y + uy * s * long + ux * t * half - my; if (Math.abs(dx * u + dy * v) < l && Math.abs(dy * u - dx * v) < w) return true; } return false; };
  /** Room for a car that turns `side` (1 left, -1 right) to the curb: all of it on the road, and no other car there. */
  const free = (x, y, ux, uy, long, half, side) => {
    for (const [s, t, least] of [[1, 1, .04], [-1, 1, .04], [0, 1, .04], [1, -1, .1], [-1, -1, .1]]) { const w = half * t * side, d = within(edges, x + ux * s * long - uy * w, y + uy * s * long + ux * w); if (d === null ? t < 0 : d < least) return false; }
    if (painted(x, y, ux, uy, long, half)) return false; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const [px, py, l] of taken.get(key(x + a * 6, y + b * 6)) || []) if (Math.hypot(px - x, py - y) < Math.max(5.1, long + l + .3)) return false;
    const k = key(x, y); if (!taken.has(k)) taken.set(k, []); taken.get(k).push([x, y, long]); return true;
  };
  for (let i = 0; i < curbs.length; i += 5) {
    const [mx, my, turn, long, flags] = curbs.slice(i, i + 5), ends = flags >> 5, ux = Math.cos(turn), uy = Math.sin(turn), x = mx - ux * long / 2, y = my - uy * long / 2, out = flags & 4 ? 1 : -1, nx = -uy * out, ny = ux * out, seed = chance(x, y);   // (nx, ny) points away from the road
    if (flags & 1) {
      const bays = [], ahead = flags & 8 ? 1 : -1; for (let q = 0; q < stops.length; q += 2) { const dx = stops[q] / 10 - mx, dy = stops[q + 1] / 10 - my, s = dx * ux + dy * uy + long / 2, off = dx * nx + dy * ny; if (off > -1.5 && off < 4.5 && s > -30 && s < long + 30) bays.push([s - ahead * 11 - 16, s - ahead * 11 + 16]); }   // free for buses: from 27 m before a stop to 5 m behind it
      // How full: nearly all of the curb in and around Manhattan, about half of it far out. The gaps are what is left between cars, too short for one more, or now and then a free place.
      const far = away(mx, my), full = far || !at_ ? .58 + .34 * chance(y, x) : cap(.90 - cap((Math.hypot(mx + at_[0] + 2500, my + at_[1] - 500) - 4000) / 13000, 0, 1) * .42 + (chance(y, x) - .5) * .26, .3, .97), stop = long - (ends & 2 ? 1.2 + chance(y, x + 1) * 5 : .5); let at = ends & 1 ? 1.2 + seed * 5 : .3 + seed * .6;
      for (let k = 0; at < stop && k < 400; k++) {
        const r = chance(x + k * 3.7, y - k), cab = far ? 0 : at_ && Math.hypot(mx + at_[0] + 3000, my + at_[1] - 1500) < 6500 ? .022 : .006, kind = r < .27 ? SEDAN : r < .905 - cab ? SUV : r < .905 ? TAXI : r < .985 ? VAN : TRUCK, l = LONG[kind] / 2, half = HALF[kind], s = at + l, luck = chance(k + x, y); if (s + l > stop) { if (kind === SEDAN) break; at += .4; continue; }
        // It stands along the curb as it is there, not along the line of the whole block: measured at both axles.
        const bay = bays.find(([a, b]) => s + l > a && s - l < b); if (bay) { at = Math.max(at + .4, bay[1]); continue; }
        let cx, cy, vx = ux, vy = uy; if (flags & 16) { const off = 2.8 + half; cx = x + ux * s - nx * off; cy = y + uy * s - ny * off; } else {
          const [a, b] = [-1.6, 1.6].map(t => { const px = x + ux * (s + t) - nx * 1.2, py = y + uy * (s + t) - ny * 1.2, f = foot(edges, px, py); return f && f[0] > 0 && f[0] < 3 && (f[1] - px) * nx + (f[2] - py) * ny > .7 * f[0] ? f : null; }), dx = a && b ? b[1] - a[1] : 0, dy = a && b ? b[2] - a[2] : 0, d = Math.hypot(dx, dy); if (d < 2.6 || d > 3.8 || Math.abs(dy * ux - dx * uy) > .13 * d) { at += 1.2; continue; }
          vx = dx / d; vy = dy / d; const off = half + .12 + .3 * luck * luck; cx = (a[1] + b[1]) / 2 + vy * out * off; cy = (a[2] + b[2]) / 2 - vx * out * off; }
        if (buses(cx, cy) || !free(cx, cy, vx, vy, l, half, out)) { at += 1.2; continue; }
        O.push(kind, cx, cy, Math.atan2(vy, vx) + (flags & 8 ? 0 : Math.PI) + (chance(k, y) - .5) * .03, 0); const u = chance(k * 1.3 + y, x - k), open = chance(y + k * 1.9, x + k) > full; at = s + l + (open ? 1.4 - Math.log(1 - u * .985) * 6.2 : .5 + 1.1 * u * u);
      }
    }
    if (flags & 2 && long > 16) { const every = 38, first = (flags & 4 ? .25 : .75) * every; for (let s = long < every ? long * (flags & 4 ? .3 : .7) : first; s < long - 3; s += every) for (const out of [.55, 1.2]) { const lx = x + ux * s + nx * out, ly = y + uy * s + ny * out; if (within(edges, lx, ly) < -.3) { O.push(LAMP, lx, ly, Math.atan2(-ny, -nx), 0); break; } } }
  }
  return O;
}
