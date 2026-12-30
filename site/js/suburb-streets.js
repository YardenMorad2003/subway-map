// The streets of the suburbs, shaped in the worker from their middle lines: roads, round corners, curbs, sidewalks, driveways, turning circles, paint. Runs in city-worker.js.
// The data, site/data/w/, comes from tools/suburbs/streets.py, which describes it. What comes out has the form of streets() in street-shapes.js, so streets.js draws both alike.
// Known: where a street runs, its sort, crossings, signals. Worked out or made up: widths, most sidewalks and curbs, driveways, cars, mailboxes, lamps; see the tool.
import earcut from '../vendor/earcut.js';
import { CURB, DASH, DOUBLE, SOLID, FACE, GUTTER, LINES, ROAD, STONE, STOP, SUNK, WALK, ZEBRA, dressed, quarter } from './street-shapes.js';

const TILE = 500, NET = 25, U = 4, { PI, abs, atan2, ceil, cos, floor, hypot, max, min, round, sin, sqrt, tan } = Math;
const STRIP = 1.1, WALKS = 1.5, DRIVE = 3, TURN = [4.5, 3.5, 4.5, 6, 7.5, 9, 9, 9], FAST = 6, LANE = 3.6, GORE = 45;   // metres: grass between curb and sidewalk, the sidewalk, a driveway; how round a corner is, by the sort of street
const chance = (x, y) => { const v = sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - floor(v); };

/** Undo tools/suburbs/streets.py: lengths come out in metres from the square's corner. */
export function read(b) {
  let at = 0; const number = () => { let v = 0, k = 1, c; do { c = b[at++]; v += (c & 127) * k; k *= 128; } while (c > 127); return v & 1 ? -(v + 1) / 2 : v / 2; }, line = () => { const p = []; let x = 0, y = 0; for (let n = number(); n > 0; n--) { x += number(); y += number(); p.push(x / U, y / U); } return p; };
  const streets = [], drives = [], rounds = [], crossings = [];
  for (let n = number(); n > 0; n--) { const [a, w, c, d] = b.subarray(at, at += 4); streets.push({ sort: a & 7, one: !!(a & 8), walk: [!!(a & 16), !!(a & 32)], curb: !!(a & 64), lamps: !!(a & 128), wide: w / 4, paint: c & 3, park: !!(c & 4), deck: !!(c & 8), guest: !!(c & 16), ends: [d & 15, d >> 4], p: line() }); }
  for (let n = number(); n > 0; n--) { const f = b[at++]; drives.push({ car: !!(f & 1), box: !!(f & 2), pale: !!(f & 4), walk: !!(f & 16), p: line() }); }
  for (let n = number(); n > 0; n--) rounds.push([number() / U, number() / U, number() / U]);
  for (let n = number(); n > 0; n--) { const x = number() / U, y = number() / U; crossings.push([x, y, b[at] / 256 * PI, b[at + 1] / 4, b[at + 2]]); at += 3; }
  const masts = [], boards = [], words = new TextDecoder(); if (at < b.length) {
    for (let n = number(); n > 0; n--) masts.push([number() / U, number() / U, b[at++] / 128 * PI]);
    for (let n = number(); n > 0; n--) { const x = number() / U, y = number() / U, turn = b[at++] / 128 * PI, long = b[at++]; boards.push([x, y, turn, words.decode(b.subarray(at, at += long))]); }
  }
  return { streets: streets.filter(s => s.p.length > 3), drives, rounds, crossings, masts, boards };
}

/** A street seen from one of its ends: `at(t)` is the place t metres from that end and the way it runs there, away from the end. */
function leg(s, end) {
  const p = s.p, n = p.length / 2, X = i => p[(end ? n - 1 - i : i) * 2], Y = i => p[(end ? n - 1 - i : i) * 2 + 1], far = [0]; for (let i = 1; i < n; i++) far.push(far[i - 1] + hypot(X(i) - X(i - 1), Y(i) - Y(i - 1)));
  const at = t => { let i = 1; while (i < n - 1 && far[i] < t) i++; const l = far[i] - far[i - 1] || 1, f = (t - far[i - 1]) / l, dx = (X(i) - X(i - 1)) / l, dy = (Y(i) - Y(i - 1)) / l; return [X(i - 1) + (X(i) - X(i - 1)) * f, Y(i - 1) + (Y(i) - Y(i - 1)) * f, dx, dy]; };
  const [, , dx, dy] = at(min(4, far[n - 1] / 2)); return { s, end, at, long: far[n - 1], x: X(0), y: Y(0), dx, dy, turn: atan2(dy, dx), half: s.wide / 2, trim: 0, left: s.walk[end ? 1 : 0], right: s.walk[end ? 0 : 1], far, X, Y, n };
}

/** The shapes of one square. @param b its unpacked bytes; @param pave `at`: the square's corner on the map */
export function suburb(b, pave = {}) {
  const { streets, drives, rounds, crossings, masts, boards } = read(b), walls = [], rails = [], P = [], A = [], edges = new Map(), marks = [], curbs = [], parked = [], extra = [], boxes = [], poles = [];
  const lists = Array.from({ length: 16 }, () => [[], [], [], [], []]), boxOf = Array.from({ length: 16 }, () => [1e9, 1e9, -1e9, -1e9]);   // 4: driveways, drawn before the sidewalks
  const tileOf = (x, y) => max(0, min(3, floor(y / TILE))) * 4 + max(0, min(3, floor(x / TILE)));
  const corner = (t, x, h, y, kind, way = 0, more = 0, aged = 0) => { P.push(x, h, -y); A.push(kind, way, more, aged); const q = boxOf[t]; if (x < q[0]) q[0] = x; if (y < q[1]) q[1] = y; if (x > q[2]) q[2] = x; if (y > q[3]) q[3] = y; return P.length / 3 - 1; };
  const inside = (x, y) => x >= 0 && y >= 0 && x < 2000 && y < 2000, way256 = (dx, dy) => round((atan2(dy, dx) / PI + 2) * 256) & 255;
  /** A flat surface from a ring of corners. */
  const flat = (ring, kind, h, list, way) => { if (ring.length < 6) return; const t = tileOf(ring[0], ring[1]), q = P.length / 3; for (let i = 0; i < ring.length; i += 2) corner(t, ring[i], h, ring[i + 1], kind, way); for (const i of earcut(ring)) lists[t][list].push(q + i); };
  /** A band between two lines with the same number of points. */
  const band = (a, b, kind, h, list, way) => { for (let i = 0; i + 3 < a.length; i += 2) { if (hypot(a[i + 2] - a[i], a[i + 3] - a[i + 1]) + hypot(b[i + 2] - b[i], b[i + 3] - b[i + 1]) < .02) continue; const t = tileOf(a[i], a[i + 1]), q = [corner(t, a[i], h, a[i + 1], kind, way), corner(t, a[i + 2], h, a[i + 3], kind, way), corner(t, b[i + 2], h, b[i + 3], kind, way), corner(t, b[i], h, b[i + 1], kind, way)]; const up = (a[i + 2] - a[i]) * (b[i + 3] - a[i + 1]) - (b[i + 2] - a[i]) * (a[i + 3] - a[i + 1]) + (b[i + 2] - a[i]) * (b[i + 1] - a[i + 1]) - (b[i] - a[i]) * (b[i + 3] - a[i + 1]) > 0; lists[t][list].push(q[0], up ? q[1] : q[2], up ? q[2] : q[1], q[0], up ? q[2] : q[3], up ? q[3] : q[2]); } };   // the face looks up
  /** The edge of a road, which lies to the left of the line: noted for within(), and with `stone` a curb, its face and the gutter. */
  const kerb = (p, stone) => {
    const n = p.length / 2; if (n < 2) return; const side = i => { const x = p[i * 2 + 2] - p[i * 2], y = p[i * 2 + 3] - p[i * 2 + 1], l = hypot(x, y) || 1; return [y / l, -x / l]; }, out = [];
    for (let i = 0; i < n; i++) { const a = side(max(0, i - 1)), c = side(min(n - 2, i)), x = a[0] + c[0], y = a[1] + c[1], l = max(.7, (x * x + y * y) / 2); out.push(x / l, y / l); }
    for (let i = 0; i < n - 1; i++) {
      const x = p[i * 2], y = p[i * 2 + 1], x2 = p[i * 2 + 2], y2 = p[i * 2 + 3], long = hypot(x2 - x, y2 - y); if (long < .01) continue;
      const steps = ceil(long / 12); let last = -1; for (let f = 0; f <= steps; f++) { const k = floor((x + (x2 - x) * f / steps) / NET) * 1000 + floor((y + (y2 - y) * f / steps) / NET); if (k === last) continue; last = k; let l = edges.get(k); if (!l) edges.set(k, l = []); l.push(x, y, x2, y2); }
      if (!stone || !inside((x + x2) / 2, (y + y2) / 2)) continue; const t = tileOf(x, y), way = round(atan2(y2 - y, x2 - x) / PI * 128 + 256) & 255, u = [out[i * 2], out[i * 2 + 1]], v = [out[i * 2 + 2], out[i * 2 + 3]];
      let a = corner(t, x, -SUNK, y, FACE, way), c = corner(t, x2, -SUNK, y2, FACE, way), d = corner(t, x2, 0, y2, FACE, way), e = corner(t, x, 0, y, FACE, way); lists[t][2].push(a, e, c, c, e, d);
      a = corner(t, x, 0, y, STONE, way); c = corner(t, x2, 0, y2, STONE, way); d = corner(t, x2 + v[0] * CURB, 0, y2 + v[1] * CURB, STONE, way); e = corner(t, x + u[0] * CURB, 0, y + u[1] * CURB, STONE, way); lists[t][2].push(a, d, c, a, e, d);
      a = corner(t, x, -SUNK, y, GUTTER, way, 255); c = corner(t, x2, -SUNK, y2, GUTTER, way, 255); d = corner(t, x2 - v[0] * .7, -SUNK, y2 - v[1] * .7, GUTTER, way); e = corner(t, x - u[0] * .7, -SUNK, y - u[1] * .7, GUTTER, way); lists[t][3].push(a, c, d, a, d, e);
    }
  };

  // Corners: the streets that meet in one place, round the clock.
  const nodes = new Map(), key = (x, y) => round(x * U) + ',' + round(y * U), legs = []; for (const s of streets) { s.legs = [leg(s, 0), leg(s, 1)]; for (const l of s.legs) { legs.push(l); const k = key(l.x, l.y); nodes.has(k) ? nodes.get(k).push(l) : nodes.set(k, [l]); } }
  const circle = new Map(rounds.map(r => [key(r[0], r[1]), r[2]]));
  for (const [k, own] of nodes) {
    own.sort((a, b) => a.turn - b.turn); const n = own.length; for (const l of own) l.many = n;
    if (n === 2 && own[0].s.sort >= FAST && own[1].s.sort >= FAST) own[0].meet = own[1].meet = (own[0].half + own[1].half) / 2;   // where a lane is added or ends, the road widens over a stretch
    if (n > 2 && own.every(l => l.s.sort >= FAST)) { own.fast = true; for (const l of own) l.gore = true; continue; }   // a ramp leaves or joins a highway: the roads run into each other, no corner
    if (n === 1) { const l = own[0], r = circle.get(k); if (r > l.half + 1 && !(l.s.ends[l.end] & 1)) { l.bulb = r; l.trim = min(sqrt(r * r - l.half * l.half), l.long * .6); } continue; }
    own.wedges = own.map((a, i) => {
      const c = own[(i + 1) % n]; let d = c.turn - a.turn; if (d <= 0) d += 2 * PI; if (n === 2 && i === 1) d = 2 * PI - (own[1].turn - own[0].turn); if (d > PI - .26) return { a, c, round: true, d };
      const sd = sin(d), cd = cos(d), ta = (c.half + cd * a.half) / sd, tc = (a.half + cd * c.half) / sd, r = min(TURN[max(a.s.sort, c.s.sort)], 10 * tan(d / 2)), far = r / tan(d / 2); return { a, c, d, ta, tc, r, sd, far };
    });
    for (const w of own.wedges) if (!w.round) { w.a.trim = max(w.a.trim, w.ta + w.far); w.c.trim = max(w.c.trim, w.tc + w.far); }
  }
  for (const s of streets) { const [a, c] = s.legs, most = a.long; for (const l of s.legs) l.trim = max(0, min(l.trim, l.bulb ? most * .6 : 28, most * .45)); }
  /** The edge of the road between two streets at a corner, `off` metres outside it; always with the same number of points. */
  const path = (w, off) => {
    const { a, c } = w, [ax, ay, adx, ady] = a.at(a.trim), [cx, cy, cdx, cdy] = c.at(c.trim), out = [ax - ady * (a.half + off), ay + adx * (a.half + off)], end = [cx + cdy * (c.half + off), cy - cdx * (c.half + off)], x = a.x, y = a.y;
    if (w.round) { const from = a.turn + PI / 2, sweep = w.d - PI; out.push(x - a.dy * (a.half + off), y + a.dx * (a.half + off)); for (let i = 1; i < 4; i++) { const f = i / 4, r = a.half + (c.half - a.half) * f + off, t = from + max(0, sweep) * f; out.push(x + cos(t) * r, y + sin(t) * r); } out.push(x + c.dy * (c.half + off), y - c.dx * (c.half + off)); }
    else {
      const r = max(0, min(w.r, (a.trim - w.ta) * tan(w.d / 2), (c.trim - w.tc) * tan(w.d / 2))), h = sin(w.d / 2), bx = a.dx + c.dx, by = a.dy + c.dy, bl = hypot(bx, by) || 1, c0x = x + (a.dx * c.half + c.dx * a.half) / w.sd, c0y = y + (a.dy * c.half + c.dy * a.half) / w.sd;
      if (w.ta > a.trim + .01 || w.tc > c.trim + .01) for (let i = 0; i < 5; i++) out.push((out[0] + end[0]) / 2, (out[1] + end[1]) / 2);   // no room for the corner on a very short street: cut straight across
      else if (r - off < .05) for (let i = 0; i < 5; i++) out.push(c0x + bx / bl * off / h, c0y + by / bl * off / h);
      else { const ox = c0x + bx / bl * r / h, oy = c0y + by / bl * r / h, from = atan2(-a.dx, a.dy), sweep = PI - w.d; for (let i = 0; i < 5; i++) { const t = from - sweep * i / 4; out.push(ox + cos(t) * (r - off), oy + sin(t) * (r - off)); } }   // from -n of the first street round to +n of the second
    }
    out.push(...end); return out;
  };
  for (const [k, own] of nodes) {
    const n = own.length, l = own[0], mine = inside(l.x, l.y); if (own.fast) continue;
    if (n === 1) {
      if (l.s.ends[l.end] & 1) continue; const [x, y, dx, dy] = l.at(l.trim), ring = [];
      if (l.bulb) { const r = l.bulb, from = atan2(l.half, l.trim), to = 2 * PI - from, steps = 28; for (let i = 0; i <= steps; i++) { const t = l.turn + from + (to - from) * i / steps; ring.push(l.x + cos(t) * r, l.y + sin(t) * r); } }
      else ring.push(x - dy * l.half, y + dx * l.half, x + dy * l.half, y - dx * l.half);
      if (mine) { if (l.bulb) flat(ring, ROAD, -SUNK, 1, way256(dx, dy)); kerb(ring, l.s.curb); } continue;
    }
    const ring = []; for (const w of own.wedges) {
      const edge = path(w, 0), stone = w.a.s.curb || w.c.s.curb; ring.push(...edge); if (!mine) continue; kerb(edge, stone);
      if (w.a.left && w.c.right && n > 2) band(path(w, w.round ? STRIP : .05), path(w, STRIP + WALKS), WALK, 0, 0, way256(w.a.dx, w.a.dy));   // paved from the curb at a corner, where people step down
    }
    if (mine && n > 2) { const clean = []; for (let i = 0; i < ring.length; i += 2) { const j = (i + 2) % ring.length; if (hypot(ring[i] - ring[j], ring[i + 1] - ring[j + 1]) > .02) clean.push(ring[i], ring[i + 1]); } flat(clean, ROAD, -SUNK, 1, way256(l.dx, l.dy)); }
  }

  const mouths = new Map(); for (const d of drives) { const k = floor(d.p[0] / 6) * 4096 + floor(d.p[1] / 6); if (!mouths.has(k)) mouths.set(k, []); mouths.get(k).push(d.p[0], d.p[1]); } const inDrive = (x, y) => { for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { const l = mouths.get((floor(x / 6) + a) * 4096 + floor(y / 6) + b); if (l) for (let q = 0; q < l.length; q += 2) if (hypot(l[q] - x, l[q + 1] - y) < 3.1) return true; } return false; };   // where driveways leave the curb, for the wooden poles
  // Each street between its corners.
  for (const s of streets) {
    if (s.guest) continue; const [a, c] = s.legs, from = a.trim, to = a.long - c.trim; if (to - from < .05) continue;
    const mid = [], add = t => { const [x, y, dx, dy] = a.at(t); mid.push(x, y, dx, dy, t); }; add(from); for (let i = 1; i < a.n - 1; i++) if (a.far[i] > from + .3 && a.far[i] < to - .3) { const t = a.far[i], last = mid[mid.length - 1]; for (let k = 1, m = ceil((t - last) / 40); k < m; k++) add(last + (t - last) * k / m); mid.push(a.X(i), a.Y(i), 0, 0, t); } { const last = mid[mid.length - 1]; for (let k = 1, m = ceil((to - last) / 40); k < m; k++) add(last + (to - last) * k / m); } add(to);
    const m = mid.length / 5, nx = [], ny = []; for (let i = 0; i < m; i++) {   // the way across at each point, longer in a bend
      const q = i * 5, back = i ? [mid[q] - mid[q - 5], mid[q + 1] - mid[q - 4]] : null, on = i < m - 1 ? [mid[q + 5] - mid[q], mid[q + 6] - mid[q + 1]] : null, unit = v => { const l = hypot(v[0], v[1]) || 1; return [v[0] / l, v[1] / l]; }, u = unit(back || on), v = unit(on || back); let x = -(u[1] + v[1]), y = u[0] + v[0]; const l = max(.6, (x * x + y * y) / 2); nx.push(x / l); ny.push(y / l);
    }
    const off = o => { const out = []; for (let i = 0; i < m; i++) out.push(mid[i * 5] + nx[i] * o, mid[i * 5 + 1] + ny[i] * o); return out; }, half = s.wide / 2, wider = (o, side) => { const out = []; for (let i = 0; i < m; i++) { const t = mid[i * 5 + 4], h = o + (a.meet ? (a.meet - o) * max(0, 1 - (t - from) / 60) : 0) + (c.meet ? (c.meet - o) * max(0, 1 - (to - t) / 60) : 0); out.push(mid[i * 5] + nx[i] * h * side, mid[i * 5 + 1] + ny[i] * h * side); } return out; }, L = a.meet || c.meet ? wider(half, 1) : off(half), R = a.meet || c.meet ? wider(half, -1) : off(-half), way = way256(a.dx, a.dy), back = p => { const out = []; for (let i = p.length - 2; i >= 0; i -= 2) out.push(p[i], p[i + 1]); return out; };
    band(L, R, ROAD, -SUNK, 1, way); kerb(R, s.curb); kerb(back(L), s.curb);
    if (s.sort < FAST && !s.deck && to - from > 34 && chance(a.X(0) + 7, a.Y(0)) < .85) { const side = chance(a.X(0), a.Y(0) + 3) < .5 ? 1 : -1, n = max(1, round((to - from - 18) / 42)); for (let k = 0; k <= n; k++) { let spot = from + 9 + (to - from - 18) * k / n, [x, y, dx, dy] = a.at(spot); for (let tries = 0; tries < 3 && inDrive(x - dy * side * (half + .75), y + dx * side * (half + .75)); tries++) [x, y, dx, dy] = a.at(spot += 3.4);   /* not in the mouth of a driveway */ poles.push(x - dy * side * (half + .75), y + dx * side * (half + .75), atan2(dy, dx), k ? 1 : 0); } }   /* wooden poles with wires along one side, made up: 1 = a wire comes from the pole before */
    if (s.walk[0]) band(off(half + STRIP), off(half + STRIP + WALKS), WALK, 0, 0, way); if (s.walk[1]) band(off(-half - STRIP), off(-half - STRIP - WALKS), WALK, 0, 0, way);
    // paint and the stretches of curb, in straight runs
    const zone = [a, c].map((l, e) => { const f = s.ends[e], cross = l.many > 2 ? f >> 2 : 0, arrives = !s.one || e === 1; let free = .5;
      if (cross) { const [x, y, dx, dy] = l.at(l.trim + 2.1); marks.push(cross === 1 ? LINES : ZEBRA, x, y, atan2(dx, -dy), s.wide - .3, 3, 0); free = 4.4; }
      if (f & 2 && arrives && l.many > 2) { const t = l.trim + (cross ? 4.9 : .8), [x, y, dx, dy] = l.at(t), o = s.one ? 0 : half / 2, w = (s.one ? s.wide : half) - .5; marks.push(STOP, x - dy * o, y + dx * o, atan2(dx, -dy), w, .45, 0); free = max(free, t - l.trim + .6); }   // on the right of those who arrive, which is the left seen from the corner
      return free; });
    const lo = from + zone[0], hi = to - zone[1]; let i = 0; while (i < m - 1) {
      let j = i + 1; const ux = mid[j * 5] - mid[i * 5], uy = mid[j * 5 + 1] - mid[i * 5 + 1], ul = hypot(ux, uy) || 1; while (j < m - 1 && mid[(j + 1) * 5 + 4] - mid[i * 5 + 4] < 90) { const k = j + 1, px = mid[k * 5] - mid[i * 5], py = mid[k * 5 + 1] - mid[i * 5 + 1]; if (abs(px * uy - py * ux) / ul > .25 || px * ux + py * uy < 0) break; j = k; }
      const x0 = mid[i * 5], y0 = mid[i * 5 + 1], x1 = mid[j * 5], y1 = mid[j * 5 + 1], long = hypot(x1 - x0, y1 - y0), turn = atan2(y1 - y0, x1 - x0), dx = (x1 - x0) / long, dy = (y1 - y0) / long, t0 = mid[i * 5 + 4], t1 = mid[j * 5 + 4];
      if (long > .5 && s.sort >= FAST) {   // a highway: a white line before the shoulder on the right, yellow on the left where it runs one way, dashes between the lanes
        const gap = s.sort > FAST ? [1.5, 1.5] : s.one ? [1.2, 2.4] : [1.2, 1.2], lanes = max(1, round((s.wide - gap[0] - gap[1]) / LANE)), room = (s.wide - gap[0] - gap[1]) / lanes;
        const draw = (kind, o, w, p0, p1) => { if (p1 - p0 > 1.5) marks.push(kind, x0 + dx * ((p0 + p1) / 2 - t0) - dy * o, y0 + dy * ((p0 + p1) / 2 - t0) + dx * o, turn, p1 - p0, w, t0 % 12); };
        const cut = (both, right) => { const g0 = a.gore && (both || right) ? GORE : 0, g1 = c.gore && (both || right) ? GORE : 0; return [max(t0, lo + g0), min(t1, hi - g1)]; }, whole = [max(t0, lo), min(t1, hi)], most = s.sort > FAST;
        draw(SOLID, -half + gap[1], .15, ...cut(most, true)); if (s.one) draw(DOUBLE, half - gap[0], .34, ...cut(most, false)); else { draw(SOLID, half - gap[0], .15, ...whole); draw(DOUBLE, 0, .5, ...whole); }
        for (let k = 1; k < lanes; k++) if (s.one || k * 2 !== lanes) draw(DASH, half - gap[0] - room * k, .12, ...whole);
        if (!s.paint) for (const side of [1, -1]) curbs.push((x0 + x1) / 2 - dy * (half - gap[side > 0 ? 0 : 1]) * side, (y0 + y1) / 2 + dx * (half - gap[side > 0 ? 0 : 1]) * side, turn, long, (side > 0 ? 4 : 0) | ((s.one ? 1 : -side) > 0 ? 8 : 0) | (i === 0 && a.many !== 2 ? 32 : 0) | (j === m - 1 && c.many !== 2 ? 64 : 0));
        if (s.sort === FAST && s.one && inside((x0 + x1) / 2, (y0 + y1) / 2)) walls.push(x0 - dy * (half - .35), y0 + dx * (half - .35), x1 - dy * (half - .35), y1 + dx * (half - .35));   // a concrete barrier in the middle
        if (s.sort > FAST && inside((x0 + x1) / 2, (y0 + y1) / 2)) { const r0 = max(t0, from + (a.many > 2 ? GORE : 0)) - t0, r1 = min(t1, to - (c.many > 2 ? GORE : 0)) - t0; if (r1 - r0 > 3) rails.push(x0 + dx * r0 + dy * (half + .35), y0 + dy * r0 - dx * (half + .35), x0 + dx * r1 + dy * (half + .35), y0 + dy * r1 - dx * (half + .35)); }   // a steel rail outside a ramp
      } else if (long > .5) {
        if (s.deck && inside((x0 + x1) / 2, (y0 + y1) / 2)) for (const side of [1, -1]) { const o = (half + (s.walk[side > 0 ? 0 : 1] ? STRIP + WALKS + .25 : .3)) * side; walls.push(x0 - dy * o, y0 + dx * o, x1 - dy * o, y1 + dx * o); }   // the walls of a bridge
        for (const side of [1, -1]) curbs.push((x0 + x1) / 2 - dy * half * side, (y0 + y1) / 2 + dx * half * side, turn, long, (side > 0 ? 4 : 0) | ((s.one ? 1 : -side) > 0 ? 8 : 0) | (i === 0 && a.many !== 2 ? 32 : 0) | (j === m - 1 && c.many !== 2 ? 64 : 0));
        const p0 = max(t0, lo), p1 = min(t1, hi); if (p1 - p0 > 1.5 && s.paint) { const cx = x0 + dx * ((p0 + p1) / 2 - t0), cy = y0 + dy * ((p0 + p1) / 2 - t0), draw = (kind, o, w) => marks.push(kind, cx - dy * o, cy + dx * o, turn, p1 - p0, w, t0 % 12);
          if (s.paint === 1 || s.paint === 2) draw(DOUBLE, 0, .5); if (s.paint === 2) { draw(DASH, half / 2, .12); draw(DASH, -half / 2, .12); } if (s.paint === 3) { const lanes = max(2, round(s.wide / 3.5)); for (let k = 1; k < lanes; k++) draw(DASH, -half + s.wide * k / lanes, .12); } }
        // where a few cars stand, and a lamp now and then, on one side and the other in turn
        for (let t = ceil(t0 / 46) * 46; t < t1; t += 46) for (const side of [1, -1]) { const f = t + (side > 0 ? 0 : 23), r = chance(f + s.p[0], side + s.p[1]); if (f < t0 + 9 || f > t1 - 9 || f < lo + 6 || f > hi - 6) continue; const px = x0 + dx * (f - t0) - dy * half * side, py = y0 + dy * (f - t0) + dx * half * side, flags = (side > 0 ? 4 : 0) | ((s.one ? 1 : -side) > 0 ? 8 : 0);
          if (s.park && r < .42) parked.push(px, py, turn, 10 + r * 14, flags | 1); else if (s.lamps && (round(f / 23) + (side > 0 ? 0 : 1)) % 4 === 0) parked.push(px, py, turn, 18, flags | 2); }
      }
      i = j;
    }
  }
  for (const [x, y, turn, wide, kind] of crossings) if (inside(x, y)) marks.push(kind === 1 ? LINES : ZEBRA, x, y, turn + PI / 2, wide - .3, 3, 0);

  // Driveways lie under the sidewalk, which runs on across them.
  for (const d of drives) {
    const p = d.p, n = p.length / 2; if (n < 2 || !inside(p[0], p[1])) continue; const dx = p[2] - p[0], dy = p[3] - p[1], long = hypot(dx, dy) || 1, ux = dx / long, uy = dy / long, kind = d.pale ? WALK : ROAD, way = way256(dx, dy), L = [], R = [];
    const cut = (t, h) => { L.push(p[0] + ux * t - uy * h, p[1] + uy * t + ux * h); R.push(p[0] + ux * t + uy * h, p[1] + uy * t - ux * h); }, done = () => { band(L, R, kind, -SUNK, 4, way); L.length = R.length = 0; };   // as low as the road, on which the cars are drawn
    if (long > 4.5) { cut(0, DRIVE / 2 + .9); if (d.walk) { cut(.3 + STRIP + .04, DRIVE / 2 + .15); done(); cut(.3 + STRIP + WALKS - .04, DRIVE / 2); } else cut(1.6, DRIVE / 2); } else cut(0, DRIVE / 2);   // wider where it meets the road; the sidewalk runs on across it
    for (let i = 1; i < n; i++) { const a = i - 1, c = min(n - 1, i + 1), ex = p[c * 2] - p[a * 2], ey = p[c * 2 + 1] - p[a * 2 + 1], l = hypot(ex, ey) || 1, w = DRIVE / 2; L.push(p[i * 2] - ey / l * w, p[i * 2 + 1] + ex / l * w); R.push(p[i * 2] + ey / l * w, p[i * 2 + 1] - ex / l * w); } done();
    if (d.car && long > 8) { const last = [p[n * 2 - 2], p[n * 2 - 1]], bx = last[0] - p[n * 2 - 4], by = last[1] - p[n * 2 - 3], bl = hypot(bx, by) || 1, r = chance(p[0], p[1]), back = 3.2 + r * min(4, max(0, bl - 9)); extra.push(r < .5 ? 9 : r < .93 ? 10 : 11, last[0] - bx / bl * back, last[1] - by / bl * back, atan2(by, bx) + (chance(p[1], p[0]) < .3 ? PI : 0), 0); }
    if (d.box) { const side = chance(p[1], p[0] + 5) < .5 ? 1 : -1; boxes.push(p[0] + dx / long * .9 - dy / long * side * (DRIVE / 2 + .9), p[1] + dy / long * .9 + dx / long * side * (DRIVE / 2 + .9), atan2(-dy, -dx), chance(p[0] + 3, p[1])); }
  }

  // The form of surfaces() in street-shapes.js.
  const I = [], tiles = [], drawn = [], put = (tile, l, k) => { tile.parts[k] = [I.length, l.length]; for (const i of l) I.push(i); };
  for (let t = 0; t < 16; t++) { const [d, r, k, g, first] = lists[t], [x0, y0, x1, y1] = boxOf[t]; if (x1 < x0) continue; const tile = { t, parts: [], ball: [(x0 + x1) / 2, -(y0 + y1) / 2, hypot(x1 - x0, y1 - y0) / 2] }; tiles.push(tile); drawn.push([tile, [first.concat(d), r, k, g]]); }
  const quarters = []; for (let q = 0; q < 4; q++) { const own = drawn.filter(([v]) => quarter(v.t) === q), from = I.length; for (const k of [0, 1]) for (const [tile, l] of own) put(tile, l[k], k); quarters.push([from, I.length - from]); }
  for (const k of [2, 3]) for (const [tile, l] of drawn) put(tile, l[k], k);
  for (const [x, y, turn] of masts) if (inside(x, y)) extra.push(1, x, y, turn, 0);
  const out = dressed({ quarters, position: new Float32Array(P), about: new Uint8Array(A), index: new Uint32Array(I), tiles }, edges, { marks, curbs }, pave, parked, extra); out.boxes = new Float32Array(boxes); out.poles = new Float32Array(poles); out.walls = new Float32Array(walls); out.rails = new Float32Array(rails); out.boards = boards.filter(v => inside(v[0], v[1]));
  return out;
}

/** The outlines of a square's roads alone, as rings in metres from its corner, for the trees: a strip for every street, a little narrower than the road, so that a tree moved off it stands in the grass before the sidewalk. */
export function lanes(b) {
  const v = read(b), out = [], strip = (p, h, more) => { for (let i = 0; i + 3 < p.length; i += 2) { const dx = p[i + 2] - p[i], dy = p[i + 3] - p[i + 1], l = hypot(dx, dy) || 1, nx = -dy / l * h, ny = dx / l * h, ex = dx / l * more, ey = dy / l * more; out.push([[p[i] - ex + nx, p[i + 1] - ey + ny, p[i] - ex - nx, p[i + 1] - ey - ny, p[i + 2] + ex - nx, p[i + 3] + ey - ny, p[i + 2] + ex + nx, p[i + 3] + ey + ny]]); } }, disc = (x, y, r) => { const ring = []; for (let k = 0; k < 8; k++) ring.push(x + r * cos(k * PI / 4), y + r * sin(k * PI / 4)); out.push([ring]); };
  for (const s of v.streets) { const p = s.p, h = s.wide / 2 - .7; strip(p, h, h * .5); if (s.sort < FAST) for (const e of [0, p.length - 2]) disc(p[e], p[e + 1], h + TURN[s.sort] * .7); }   // and the round corners where streets meet, or trees stand in the mouth of a side street
  for (const d of v.drives) strip(d.p, DRIVE / 2 - .3, 0); for (const [x, y, r] of v.rounds) disc(x, y, max(3, r - .7));   // driveways and turning circles
  return out;
}

/** The middle lines of a square's streets in the form of lanes() in street-walls.js, which finds the fronts of houses by them: [x0, y0, x1, y1, class] over and over, the class by how wide the street is (0: 7.5 m to the curb, 1: 6 m, 2: 4.6 m; 8: a highway, onto which only shops look). */
export function middles(b) {
  const out = []; for (const s of read(b).streets) { const p = s.p, k = s.sort >= FAST ? 8 : s.wide > 13.5 ? 0 : s.wide > 10.8 ? 1 : 2; for (let i = 0; i + 3 < p.length; i += 2) out.push(p[i], p[i + 1], p[i + 2], p[i + 3], k); }
  return new Float32Array(out);
}
