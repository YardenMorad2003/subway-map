// Unpacks one square of parks and yards: ground, painted lines, the water's edge, and where fences, shrubs and other things stand. Runs in city-worker.js.
// The data, site/data/l/, comes from tools/lawns/pack.py, which describes it. Drawn by lawns.js.
import earcut from '../vendor/earcut.js';

export const [GRAVES, WOODS, ROUGH, GRASS, FIELD, GARDEN, EARTH, GRAVEL, SAND, TURF, CLAY, TRACK, COURT, RUBBER, ROCK, POOL, PAVED, LOT, PARKLAND] = Array.from({ length: 19 }, (_, i) => i);   // kinds of ground, in the order they are drawn, but for LOT, a paved yard, which comes after ROUGH, and for PARKLAND, the rest of a park, where the photo tells grass from paving, which comes first
export const BOARDWALK = 19;   // the wooden ones by the sea, from tools/lawns/boards.py; drawn last
export const PARKED = 20;   // car parks inside parks, from tools/lawns/lots.py: the photo as it is, or asphalt would be taken for a dull lawn
export const [FULL, HALF, TENNIS, HANDBALL, VOLLEY, SOCCER, FOOTBALL, DIAMOND] = Array.from({ length: 8 }, (_, i) => i);   // painted lines
export const [BENCH, LAMP, CLIMBER, SWINGS, SPRING, SEESAW, HOOP, TENNIS_NET, VOLLEY_NET, WALL, GOAL, BACKSTOP, TABLE] = Array.from({ length: 13 }, (_, i) => i);   // things
export const [MESH, LOW_MESH, IRON, HOOPS, BOARDS, STONE, HEDGE, GUARD] = Array.from({ length: 8 }, (_, i) => 13 + i), [BUSH, FLOWERS, REEDS, FERN, BOULDER] = [21, 22, 23, 24, 25], [BASKET, FOUNTAIN] = [26, 27], PARASOL = 28, KINDS = 29;   // pieces of fence, and what grows; these follow the things; the basket and the fountain stand beside some of the benches, parasols on the beaches, from tools/lawns/beaches.py
const CELL = 2000, UNIT = 4, BAY = [3, 2.6, 2.4, 2, 2.4, 3, 1.6, 2.4], ROOM = 26000;   // metres; steps to a metre; the length of a piece of each fence; how many plants and stones a square may have
const chance = (x, y) => { const v = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - Math.floor(v); };
const area = r => { let s = 0; for (let i = 0, n = r.length; i < n; i += 2) s += r[i] * r[(i + 3) % n] - r[(i + 2) % n] * r[i + 1]; return s / 2; };

/** Reads whole numbers of one byte for every 7 bits, the sign last, and places as steps from the last one. */
function reader(b) {
  let at = 0, x = 0, y = 0; const next = () => { let v = 0, k = 1, c; do { c = b[at++]; v += (c & 127) * k; k *= 128; } while (c > 127); return v & 1 ? -(v + 1) / 2 : v / 2; };
  return { next, line(n, rough) { const by = rough ? 8 : 1, out = []; if (rough) { x = Math.floor((x + 4) / 8) * 8; y = Math.floor((y + 4) / 8) * 8; } for (; n > 0; n--) { x += next() * by; y += next() * by; out.push(x / UNIT, y / UNIT); } return out; } };
}

/** The low fenders round the foot of the Brooklyn Bridge's western tower, which the city's records count as piers: from the air they looked like rafts. */
const fender = q => { let x = 0, y = 0; for (let i = 0; i < q.length; i += 2) { x += q[i]; y += q[i + 1]; } return Math.hypot(x * 2 / q.length + 4083, y * 2 / q.length + 2524) < 45; };

/** Around Manhattan the shore is built: sea walls, bulkheads, stone slopes with a promenade and a railing on top. The records call some of it a bank, and then the river lapped at the railings as on a beach.
 * So within 3.4 km of the island's middle line, from the Battery to Inwood (which takes in Governors and Roosevelt Island, the Jersey side of the Hudson and the Brooklyn and Queens side of the East River), a bank is drawn as a wall. A rule of ours, not a record. Beaches stay. */
const CORE = [[-5700, -4600], [-3000, 2500], [500, 9000], [2500, 16000]];
const core = (x, y) => { for (let i = 0; i + 1 < CORE.length; i++) { const [ax, ay] = CORE[i], [bx, by] = CORE[i + 1], dx = bx - ax, dy = by - ay, t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy))); if (Math.hypot(x - ax - dx * t, y - ay - dy * t) < 3400) return true; } return false; };

/** The piers missing from the map's land and the edges round them, and in blocks of 5 km the strips where a beach or a bank meets the water. `banks` says which sides of the rings of `ground`, the map's land, are one, and `sands` which are a beach with surf; without them only the piers come back. */
export function piers(b, banks, ground, rim, sands) {
  const r = reader(b), land = [], edges = []; for (let n = r.next(); n > 0; n--) { const rings = []; for (let m = r.next(); m > 0; m--) rings.push(r.line(r.next())); if (fender(rings[0])) continue; land.push(rings); rings.forEach((q, k) => { if (area(q) > 0 === k > 0) { const back = []; for (let i = q.length - 2; i >= 0; i -= 2) back.push(q[i], q[i + 1]); q = back; } edges.push([...q, q[0], q[1]]); }); }
  const P = [], I = []; for (const rings of land) { const flat = [], holes = [], q = P.length / 3; rings.forEach((g, k) => { if (k) holes.push(flat.length / 2); for (const v of g) flat.push(v); }); for (let i = 0; i < flat.length; i += 2) P.push(flat[i], 0, -flat[i + 1]); for (const t of earcut(flat, holes)) I.push(q + t); }
  const own = { position: new Float32Array(P), index: new Uint32Array(I) }; if (!banks) return { land: own };
  const blocks = {}, outlines = edges.map(l => [l, null]), told = [banks, sands].filter(v => v).map(v => { const s = reader(v), left = s.next(), t = { s, left, from: 0, many: 0 }; if (left) { t.from = s.next(); t.many = s.next(); } return t; }); let at = 0;
  for (const rings of ground) rings.forEach((d, k) => {
    const n = d.length / 2, c = new Float64Array(d.length); let x = 0, y = 0; for (let i = 0; i < n; i++) { x += d[i * 2]; y += d[i * 2 + 1]; c[i * 2] = x / 10; c[i * 2 + 1] = y / 10; }
    const soft = new Uint8Array(n), back = area(c) > 0 === k > 0;
    told.forEach((t, q) => { for (; t.left > 0 && t.from < at + n; t.from += t.many + (--t.left ? t.s.next() : 0), t.many = t.left ? t.s.next() : 0) {
      const l = [], { from, many } = t; for (let i = 0; i <= many; i++) { const j = (from - at + (back ? many - i : i)) % n; l.push(c[j * 2], c[j * 2 + 1]); }
      if (rim && !q && core(l[0], l[1])) continue;   // a wall after all, see CORE
      for (let i = 0; i < many; i++) soft[(from - at + i) % n] = 1 + q; (blocks[Math.floor(l[0] / 5000) + '_' + Math.floor(l[1] / 5000)] ||= []).push([q ? 3 : 1, l]);
    } });
    if (rim && Math.abs(c[0] + 2400) < 26000 && Math.abs(c[1] + 2000) < 26000) for (let i = 0; i < n;) {   // the sides that are neither bank nor beach are sea walls: in pieces of at most 48 sides, the land to the left as for the piers. Only where rims are made, so not on phones, and only in and near the city
      if (soft[i]) { i++; continue; } let j = i; while (j < n && !soft[j] && j - i < 48) j++; const l = []; for (let k2 = 0; k2 <= j - i; k2++) { const q = (back ? j - k2 : i + k2) % n; l.push(c[q * 2], c[q * 2 + 1]); }
      (blocks[Math.floor(l[0] / 5000) + '_' + Math.floor(l[1] / 5000)] ||= []).push([0, l]); i = j;
    }
    if (rim) { const l = new Float64Array(n * 2 + 2), t = new Uint8Array(n); for (let i = 0; i <= n; i++) { const j = (back ? n - i : i) % n; l[i * 2] = c[j * 2]; l[i * 2 + 1] = c[j * 2 + 1]; if (i < n) t[i] = soft[back ? n - 1 - i : i]; } outlines.push([l, t]); }
    at += n;
  });
  return { land: own, edge: walls(edges.map(l => [2, l])), banks: Object.values(blocks).map(walls), rims: rim ? rims(outlines) : [] };
}

/** The outlines as strips for shore.js, in blocks of 4 km: at each corner a point for the land's side and one for the water's, with the direction out to the water. `soft`: which sides are natural banks (1) and beaches (2), which end in the width of a bank. The land lies to the left. */
function rims(rings) {
  const blocks = new Map(), S = 8192;
  for (const [l, soft] of rings) {
    const m = l.length / 2 - 1, side = i => { const j = (i + m) % m, x = l[j * 2 + 2] - l[j * 2], y = l[j * 2 + 3] - l[j * 2 + 1], d = Math.hypot(x, y); return d ? [y / d, -x / d] : [0, 0]; }; let last = null, end = -1, was = -1;
    const corner = (b, i, bank) => { const p = side(i - 1), n = side(i), x = p[0] + n[0], y = p[1] + n[1], k = Math.max(.6, (x * x + y * y) / 2), q = b.P.length / 3; for (const z of [-1, 1]) { b.P.push(l[i * 2], 0, -l[i * 2 + 1]); b.A.push(x / k * S, -y / k * S, z, bank); } return q; };
    for (let i = 0; i < m; i++) {
      const x = l[i * 2], y = l[i * 2 + 1]; if (x === l[i * 2 + 2] && y === l[i * 2 + 3]) continue; const key = Math.floor(x / 4000) + '_' + Math.floor(y / 4000), bank = soft ? soft[i] : 0; let b = blocks.get(key); if (!b) blocks.set(key, b = { P: [], A: [], I: [] });
      const beach = j => bank === 2 && soft[(j + m) % m] !== 2 ? 1 : bank, q = b === last && was === bank && end >= 0 ? end : corner(b, i, beach(i - 1)), e = corner(b, i + 1, beach(i + 1)); b.I.push(q, q + 1, e + 1, q, e + 1, e); last = b; was = bank; end = e;
    }
  }
  return [...blocks.values()].map(b => ({ position: new Float32Array(b.P), away: new Int16Array(b.A), index: new Uint32Array(b.I) }));
}

/** Upright faces below the edge of the land, seen from the water; for a natural shore a flat strip from 4 m inland to 7 m out, for a beach (3) from 9 m inland to 46 m out, narrower at its ends. The land lies to the left of each line. */
function walls(list) {
  const P = [], A = [], I = [];
  for (const [kind, l] of list) {
    let run = 0; const seed = Math.floor(chance(l[0], l[1]) * 255), m = l.length / 2, side = i => { const x = l[i * 2 + 2] - l[i * 2], y = l[i * 2 + 3] - l[i * 2 + 1], d = Math.hypot(x, y) || 1; return [y / d, -x / d]; };
    for (let i = 0; i < m - 1; i++) {
      const x = l[i * 2], y = l[i * 2 + 1], X = l[i * 2 + 2], Y = l[i * 2 + 3], long = Math.hypot(X - x, Y - y); if (long < .05) continue; const q = P.length / 3;
      if (kind === 1 || kind === 3) { const loose = kind === 3 && (l[0] !== l[m * 2 - 2] || l[1] !== l[m * 2 - 1]), wide = [i || !loose, i < m - 2 || !loose].map(v => kind !== 3 ? [4, 7] : v ? [9, 46] : [3, 4]), [[IN, OUT], [IN2, OUT2]] = wide, s = side(i), a = i ? side(i - 1) : s, b = i < m - 2 ? side(i + 1) : s, u = [(a[0] + s[0]) / 2, (a[1] + s[1]) / 2], v = [(b[0] + s[0]) / 2, (b[1] + s[1]) / 2]; P.push(x - u[0] * IN, 0, -y + u[1] * IN, X - v[0] * IN2, 0, -Y + v[1] * IN2, X + v[0] * OUT2, 0, -Y - v[1] * OUT2, x + u[0] * OUT, 0, -y - u[1] * OUT); A.push(kind, seed, run, -IN, kind, seed, run + long, -IN2, kind, seed, run + long, OUT2, kind, seed, run, OUT); }
      else { P.push(x, 0, -y, X, 0, -Y, X, -1.7, -Y, x, -1.7, -y); A.push(kind, seed, run, 0, kind, seed, run + long, 0, kind, seed, run + long, 1.7, kind, seed, run, 1.7); }
      I.push(q, q + 2, q + 1, q, q + 3, q + 2); run += long;
    }
  }
  return { position: new Float32Array(P), about: new Float32Array(A), index: new Uint32Array(I) };
}

/** @param b the unpacked bytes of a square */
export function lawns(b) {
  const r = reader(b), P = [], A = [], parts = [], T = [], M = [], shore = []; let room = ROOM;
  const corner = (x, y, kind, way, edge, seed) => { P.push(x, 0, -y); A.push(kind, way, edge, seed); return P.length / 3 - 1; }, piece = kind => parts[kind] ||= [];
  for (let n = r.next(); n > 0; n--) {
    const kind = r.next(), rings = []; for (let m = r.next(); m > 0; m--) rings.push(r.line(r.next(), kind < 3 || kind === PARKLAND)); const flat = [], holes = [], q = P.length / 3, first = rings[0]; if (!first || first.length < 6) continue; let best = 0, way = 0;
    for (let i = 0; i < first.length; i += 2) { const x = first[(i + 2) % first.length] - first[i], y = first[(i + 3) % first.length] - first[i + 1], l = x * x + y * y; if (l > best) { best = l; way = Math.atan2(y, x); } }
    const turn = Math.round(way / Math.PI * 256 + 512) % 256, seed = Math.floor(chance(first[0], first[1]) * 255); rings.forEach((g, k) => { if (k) holes.push(flat.length / 2); for (let i = 0; i < g.length; i += 2) { flat.push(g[i], g[i + 1]); corner(g[i], g[i + 1], kind, turn, 0, seed); } });
    const list = piece(kind); for (const i of earcut(flat, holes)) list.push(q + i); room -= plant(kind, rings, way, T, room);
  }
  for (let n = r.next(); n > 0; n--) {
    const kind = r.next(), wide = r.next() / 10, l = r.line(r.next(), kind === 11); if (kind < 10) fence(kind, l, T); else if (kind < 20) shore.push([kind - 10, l]); else path(kind - 20, wide / 2, l, corner, piece(kind - 20));
  }
  const n = r.next(), column = () => { let v = 0; return Array.from({ length: n }, () => v += r.next()); }, kinds = column(), more = column(), turns = column(); for (let i = 0; i < n; i++) { const [x, y] = r.line(1); T.push(kinds[i], x, y, turns[i] / 64 * Math.PI, more[i]); }
  beside(T);
  for (let m = r.next(); m > 0; m--) { const kind = r.next(), [x, y] = r.line(1); M.push(kind, x, y, r.next() / 2048 * Math.PI, r.next() / 10, r.next() / 10); }
  for (let i = 0; i < M.length; i += 6) if (M[i] === FULL || M[i] > HALF && M[i] < SOCCER) {   // the court under the lines
    const [k, x, y, a, l, w] = M.slice(i, i + 6), c = Math.cos(a), s = Math.sin(a), room = k === TENNIS ? 2.4 : k === FULL ? .6 : 0, q = P.length / 3; for (const [u, v] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const X = u * (l / 2 + room), Y = v * (w / 2 + room * .6); corner(x + X * c - Y * s, y + X * s + Y * c, COURT, Math.round(a / Math.PI * 256 + 512) % 256, 0, 0); } piece(COURT).push(q, q + 1, q + 2, q, q + 2, q + 3);
  }
  const marks = M.length / 6, place = new Float32Array(marks * 4), sort = new Float32Array(marks * 3); for (let i = 0; i < marks; i++) { const [k, x, y, a, l, w] = M.slice(i * 6, i * 6 + 6), big = k === DIAMOND ? l * 1.7 : 0; place.set([x, y, a, big || l + .3], i * 4); sort.set([k, big || w + .3, l], i * 3); }
  const I = []; for (const k of [PARKLAND, 0, 1, 2, PARKED, LOT, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, BOARDWALK]) if (parts[k]) for (const i of parts[k]) I.push(i); const edge = walls(shore);
  return { position: new Float32Array(P), about: new Uint8Array(A), index: new Uint32Array(I), edgePosition: edge.position, edgeAbout: edge.about, edgeIndex: edge.index, place, sort, things: new Float32Array(T) };
}

/** Litter baskets and drinking fountains at the end of some benches, made up. */
function beside(T) {
  const seats = []; for (let i = 0; i < T.length; i += 5) if (T[i] === BENCH) seats.push(T.slice(i, i + 5)); const near = new Map(), key = (x, y) => Math.floor(x / 4) + ',' + Math.floor(y / 4); for (const s of seats) { const k = key(s[1], s[2]); if (!near.has(k)) near.set(k, []); near.get(k).push(s); }
  for (const [, x, y, turn] of seats) {
    const c = chance(x * .71, y * .43), what = c < .15 ? BASKET : c < .175 ? FOUNTAIN : 0; if (!what) continue; const X = x + Math.sin(turn) * 1.75, Y = y - Math.cos(turn) * 1.75; let free = true;
    for (const dx of [-4, 0, 4]) for (const dy of [-4, 0, 4]) for (const s of near.get(key(X + dx, Y + dy)) || []) if (Math.hypot(s[1] - X, s[2] - Y) < 1.6) free = false; if (free) T.push(what, X, Y, turn, Math.floor(c * 1700) % 256);
  }
}

/** A strip `half` metres to each side of a line. `edge` tells the shader how near the side is, so that a trail can fray. */
function path(kind, half, l, corner, list) {
  const m = l.length / 2, seed = Math.floor(chance(l[0], l[1]) * 255), side = i => { const x = l[i * 2 + 2] - l[i * 2], y = l[i * 2 + 3] - l[i * 2 + 1], d = Math.hypot(x, y) || 1; return [-y / d, x / d]; }; let last = null;
  for (let i = 0; i < m; i++) {
    const a = side(Math.max(i - 1, 0)), b = side(Math.min(i, m - 2)); let x = a[0] + b[0], y = a[1] + b[1]; const d = Math.max(.8, (x * x + y * y) / 2), s = side(Math.min(i, m - 2)), turn = Math.round(Math.atan2(-s[0], s[1]) / Math.PI * 256 + 512) % 256; x /= d; y /= d;
    const now = [half, 0, -half].map(o => corner(l[i * 2] + x * o, l[i * 2 + 1] + y * o, kind, turn, o ? 255 : 0, seed)); if (last) for (const k of [0, 1]) list.push(last[k], last[k + 1], now[k + 1], last[k], now[k + 1], now[k]); last = now;
  }
}

/** Cuts a fence into pieces of about the same length, each from one post to the next. */
function fence(kind, l, T) {
  for (let i = 0; i + 3 < l.length; i += 2) { const x = l[i], y = l[i + 1], dx = l[i + 2] - x, dy = l[i + 3] - y, long = Math.hypot(dx, dy); if (long < .15) continue; const n = Math.max(1, Math.round(long / BAY[kind])), turn = Math.atan2(dy, dx) + Math.PI / 2; for (let k = 0; k < n; k++) T.push(MESH + kind, x + dx * k / n, y + dy * k / n, turn, long / n); }
}

/** Plants and boulders for a surface, made up. Returns how many. */
function plant(kind, rings, way, T, room) {
  const step = { [GARDEN]: 1.7, [ROUGH]: 3.1, [WOODS]: 5.2, [ROCK]: 2.1 }[kind]; if (!step || room <= 0) return 0; const g = rings[0]; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, n = 0; for (let i = 0; i < g.length; i += 2) { x0 = Math.min(x0, g[i]); x1 = Math.max(x1, g[i]); y0 = Math.min(y0, g[i + 1]); y1 = Math.max(y1, g[i + 1]); }
  const by = Math.max(step, Math.sqrt(Math.abs(area(g)) / Math.min(room, 6000)));
  for (let y = y0 + by / 2; y < y1; y += by) {
    const cuts = []; for (const r of rings) for (let i = 0, m = r.length; i < m; i += 2) { const a = r[i + 1], b = r[(i + 3) % m]; if (a > y !== b > y) cuts.push(r[i] + (y - a) / (b - a) * (r[(i + 2) % m] - r[i])); } cuts.sort((a, b) => a - b);
    for (let q = 0; q + 1 < cuts.length; q += 2) for (let x = Math.ceil(cuts[q] / by) * by; x < cuts[q + 1]; x += by) {
      const c = chance(x * .37, y * .53), d = chance(y * .71, x * .29), X = x + (c - .5) * by * .9, Y = y + (d - .5) * by * .7; if (X < cuts[q] + .5 || X > cuts[q + 1] - .5) continue; const bed = chance(Math.floor(X / 6), Math.floor(Y / 6)), e = chance(c * 91, d * 57);
      const what = kind === ROCK ? BOULDER : kind === WOODS ? (e < .72 ? FERN : BUSH) : kind === ROUGH ? (bed < .55 ? REEDS : BUSH) : bed < .42 ? FLOWERS : bed < .60 ? REEDS : bed < .72 ? FERN : BUSH; T.push(what, X, Y, e * 6.283, Math.floor(d * 255)); n++;
    }
  }
  return n;
}
