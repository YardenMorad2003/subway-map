// Works out where cars, bikes and people can go on one square's streets: lanes between the curbs, stop lines, crosswalks and how wide the sidewalks are. Runs in city-worker.js, for life.js.
// It reads back from the packed lines (tools/streets/pack.py) what tools/streets/lines.py knew about each street: a left and a right curb of the same stretch, and the paint between them.
import { BIKE, BUS, DASH, DOUBLE, GREEN, LADDER, LINES, PLAZA, RED, ROAD, SOLID, STOP, WALK, ZEBRA } from './street-shapes.js';

const CELL = 2000, NET = 25, { abs, cos, sin, min, max, hypot, floor } = Math;
export const SQUARE = floor(CELL / 3), [CAR, COACH, CYCLE] = [0, 1, 2], EVERY = 2;   // EVERY: metres between two measurements of a sidewalk's width   // who a lane is for: everyone, buses, bikes
const turnBy = (a, b) => { const d = (a - b) % (2 * Math.PI); return d > Math.PI ? d - 2 * Math.PI : d < -Math.PI ? d + 2 * Math.PI : d; };

/** Which square metres are sidewalk (1), square (2) or road (4), by bits. */
export function paved({ position: P, about: A, index: I }) {
  const on = new Uint8Array(CELL * CELL);
  for (let t = 0; t < I.length; t += 3) {
    const kind = A[I[t] * 4]; if (kind !== WALK && kind !== PLAZA && kind !== ROAD) continue; const bit = kind === ROAD ? 4 : kind === PLAZA ? 2 : 1; const [ax, ay, bx, by, cx, cy] = [0, 1, 2].flatMap(k => [P[I[t + k] * 3] - .5, -P[I[t + k] * 3 + 2] - .5]), size = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay); if (abs(size) < 1e-6) continue;
    for (let y = max(0, Math.ceil(min(ay, by, cy))), Y = min(CELL - 1, max(ay, by, cy)); y <= Y; y++) for (let x = max(0, Math.ceil(min(ax, bx, cx))), X = min(CELL - 1, max(ax, bx, cx)); x <= X; x++) {
      const u = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / size, v = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / size; if (u >= -1e-6 && v >= -1e-6 && u + v <= 1 + 1e-6) on[y * CELL + x] |= bit;
    }
  }
  return (x, y) => x >= 0 && y >= 0 && x < CELL && y < CELL ? on[floor(y) * CELL + floor(x)] : 0;
}

/** The streets of a square that tools/streets/drives.mjs gave lanes, unpacked from its numbers: {wide, lanes, shut, runs, curbs}. `lanes` as in ways(); `shut`: an island is on the left, on the right; `runs`: its straight pieces;
 *  `curbs`: the same for kerbs() in street-shapes.js, so that cars park and lamps stand there. */
export function drives(list = []) {
  const out = []; for (let at = 0; at < list.length; at += list[at] + 1) {
    const [flags, w, n] = list.slice(at + 1, at + 4), lanes = [], runs = [], sides = [], end = at + 1 + list[at], wide = w / 10; let q = at + 4; for (let k = 0; k < n; k++, q += 2) lanes.push([list[q] / 10, list[q + 1] & 4 ? -1 : 1, list[q + 1] & 3]); let X = list[q], Y = list[q + 1];
    const drive = lanes.filter(l => l[2] !== CYCLE).map(l => l[1]), along = [drive.every(d => d > 0) ? 1 : -1, drive.every(d => d < 0) ? -1 : 1], shut = [flags & 4, flags & 8].map(Boolean);   // which way cars at the left and the right curb face
    const line = [X / 10, Y / 10]; for (q += 2; q < end; q += 2) if (list[q] || list[q + 1]) line.push((X += list[q]) / 10, (Y += list[q + 1]) / 10);
    for (let c = 2; c < line.length; c += 2) {
      const [x0, y0, x1, y1] = line.slice(c - 2, c + 2), l = hypot(x1 - x0, y1 - y0), a = Math.atan2(y1 - y0, x1 - x0), from = +(c === 2), to = +(c === line.length - 2); runs.push({ x0, y0, x1, y1, a, l, from, to });
      for (const k of [0, 1]) if (!shut[k]) { const o = (k ? -1 : 1) * wide / 2; sides.push((x0 + x1) / 2 - sin(a) * o, (y0 + y1) / 2 + cos(a) * o, a, l, (flags >> k & 1) | 2 | (k ? 0 : 4) | (along[k] > 0 ? 8 : 0) | (flags >> 4 + k & 1) << 4 | from << 5 | to << 6); }
    } if (runs.length) out.push({ wide, lanes, shut, runs, curbs: sides });
  } return out;
}

/** Streets from one crossing to the next, each {p, wide, room, lanes, halt, zebra}: the middle of the road as x, y, x, y ... from the square's corner; metres from curb to curb; metres of sidewalk to the left and right;
 *  lanes as [metres to the left of the middle, 1 or -1 for along or against the line, who it is for]; whether traffic arriving at the start and at the end has a stop line; the crosswalk there as [x, y, angle, length, depth]; `isle`: an island lies on one side. `more`: from drives().
 *  `plaza` holds the squares without cars: places i * SQUARE + j, three metres apart. */
export function ways(marks, curbs, ground, more = []) {
  const net = new Map(), key = (x, y) => floor(x / NET) * 1000 + floor(y / NET), put = (x, y, v) => { const k = key(x, y); let l = net.get(k); if (!l) net.set(k, l = []); l.push(v); };
  const near = function* (x, y) { for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) yield* net.get(key(x + i * NET, y + j * NET)) || []; };
  const lines = [], rights = [], lefts = [], rims = []; for (let i = 0; i < marks.length; i += 7) { const m = { kind: marks[i], x: marks[i + 1], y: marks[i + 2], a: marks[i + 3], l: marks[i + 4], w: marks[i + 5] }; lines.push(m); put(m.x, m.y, m); if (m.kind === SOLID && marks[i + 6] > 11.9) rims.push(m); }
  for (let i = 0; i < curbs.length; i += 5) { const c = { curb: true, x: curbs[i], y: curbs[i + 1], a: curbs[i + 2], l: curbs[i + 3], f: curbs[i + 4] }; if (c.f & 4) { put(c.x, c.y, c); lefts.push(c); } else rights.push(c); }
  // Where a painted median or the buffer of a bike lane lies along the lanes there is no curb (tools/streets/painted.py took it away), but the line around the paint ends the lanes as well. For a curb without a partner:
  // how far off the nearest such line runs beside it for half its length, and that line as a curb (not if it is nearer than 5.9 m: between curb and buffer lies a bike lane). Without this whole avenues stood empty. Two ways where a double line lies in between, else one, and nobody parks there.
  const rim = c => {
    const u = cos(c.a), v = sin(c.a), side = c.f & 4 ? -1 : 1, found = []; for (const m of rims) { if (abs(m.x - c.x) + abs(m.y - c.y) > 160 || abs(sin(m.a - c.a)) > .08) continue; const dx = m.x - c.x, dy = m.y - c.y, off = (dy * u - dx * v) * side, s = dx * u + dy * v, long = min(s + m.l / 2, c.l / 2) - max(s - m.l / 2, -c.l / 2); if (off > 3.5 && off < 36 && long > 0) found.push([off, long]); }
    found.sort((a, b) => a[0] - b[0]); const hit = found.find(([off]) => found.reduce((s, q) => s + (abs(q[0] - off) < .8 ? q[1] : 0), 0) > c.l * .5); if (!hit || hit[0] < 5.9) return null; const off = hit[0], double = lines.some(m => m.kind === DOUBLE && abs((m.x - c.x) * u + (m.y - c.y) * v) < (c.l + m.l) / 2 && (w => w > 1 && w < off - 1)(((m.y - c.y) * u - (m.x - c.x) * v) * side));
    return [{ curb: true, x: c.x - v * off * side, y: c.y + u * off * side, a: c.a, l: c.l, f: ((c.f ^ 4) & ~17) ^ (double ? 8 : 0) }, off];
  };
  const pieces = [], taken = new Set(), pairs = [];
  for (const r of rights) {
    const u = cos(r.a), v = sin(r.a); let best = null, gap = 1e9;   // the left curb of the same stretch
    for (const o of [0, 20]) for (const c of near(r.x - v * o, r.y + u * o)) { if (!c.curb || abs(turnBy(c.a, r.a)) > .08 || abs(c.l - r.l) > .6 + r.l * .12) continue; const dx = c.x - r.x, dy = c.y - r.y, off = dy * u - dx * v; if (abs(dx * u + dy * v) < 1.6 && off > 3.5 && off < 36 && off < gap) { best = c; gap = off; } }
    if (best) taken.add(best); else [best, gap] = rim(r) || []; if (best) pairs.push([r, best, gap]);
  }
  if (rims.length) for (const c of lefts) if (!taken.has(c)) { const [r, gap] = rim(c) || []; if (r) pairs.push([r, c, gap]); }
  for (const [r, best, gap] of pairs) {
    const u = cos(r.a), v = sin(r.a), x = (r.x + best.x) / 2, y = (r.y + best.y) / 2, half = gap / 2, inside = new Set(); for (const o of [-13, 0, 13]) for (const m of near(x - v * o, y + u * o)) if (!m.curb && m.l > 0) { const dx = m.x - x, dy = m.y - y, off = dy * u - dx * v, s = dx * u + dy * v; if (abs(off) < half && (m.kind === BIKE || m.kind === BUS ? abs(s) < r.l / 2 : abs(turnBy(m.a, r.a)) < .08 && abs(s) < 1.6 && abs(m.l - r.l) < .6 + r.l * .12)) { m.off = off; inside.add(m); } }
    pieces.push({ x0: x - u * r.l / 2, y0: y - v * r.l / 2, x1: x + u * r.l / 2, y1: y + v * r.l / 2, a: r.a, l: r.l, wide: gap, from: r.f >> 5 & 1, to: r.f >> 6 & 1, lanes: between([...inside].map(m => ({ ...m })), half, best.f, r.f, r.a) });
  }
  for (const s of more) for (const c of s.runs) pieces.push({ ...c, wide: s.wide, lanes: s.lanes, shut: s.shut });   // the streets of drives.json
  // Join the stretches of a bent street.
  const starts = new Map(), at = (x, y) => Math.round(x / 3) * 1000 + Math.round(y / 3); for (const p of pieces) if (!p.from) { const k = at(p.x0, p.y0); if (!starts.has(k)) starts.set(k, []); starts.get(k).push(p); }
  const what = paved(ground), on = (x, y) => what(x, y) & 3, square = (x, y) => { const v = what(x, y); return v & 2 && !(v & 4); }, out = [], used = new Set(), follow = p => { for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const n of starts.get(at(p.x1, p.y1) + i * 1000 + j) || []) if (!used.has(n) && hypot(n.x0 - p.x1, n.y0 - p.y1) < 1.6 && abs(turnBy(n.a, p.a)) < .9) return n; };
  pieces.sort((a, b) => b.from - a.from);
  for (const first of pieces) {
    if (used.has(first)) continue; const chain = [first]; used.add(first); for (let p = first, n; !p.to && (n = follow(p)); p = n) { used.add(n); chain.push(n); }
    const main = chain.reduce((a, b) => b.l > a.l ? b : a), p = [first.x0, first.y0]; for (const c of chain) p.push(c.x1, c.y1); const long = chain.reduce((s, c) => s + c.l, 0); if (long < 6 || !main.lanes.length) continue;
    const ends = [[p[0], p[1], first.a + Math.PI], [p.at(-2), p.at(-1), chain.at(-1).a]], half = main.wide / 2, halt = [], zebra = [];
    ends.forEach(([x, y, a], e) => {   // what lies at this end, seen by someone arriving there
      const u = cos(a), v = sin(a); halt[e] = 0; zebra[e] = null; let best = 9;
      for (const m of near(x + u * 3, y + v * 3)) { if (m.curb) continue; const dx = m.x - x, dy = m.y - y, s = dx * u + dy * v, off = dy * u - dx * v; if (abs(cos(m.a - a)) > .5) continue;
        if (m.kind === STOP) { if (abs(s) < 3 && abs(off) < half) halt[e] = 1; } else if ((m.kind === ZEBRA || m.kind === LINES || m.kind === LADDER) && s > 0 && s < best && abs(off) < 5) { best = s; zebra[e] = [m.x, m.y, m.a, m.l, m.w]; } }
    });
    const room = [1, -1].map(side => { const got = []; for (const c of chain) { const u = cos(c.a), v = sin(c.a); for (let s = 3; s < c.l - 2; s += 5) { let d = .7; for (; d < 9 && on(c.x0 + u * s - v * side * (c.wide / 2 + d), c.y0 + v * s + u * side * (c.wide / 2 + d)); d += .5); got.push(d - .2); } } got.sort((a, b) => a - b); return got[floor(got.length * .25)] || 0; });
    // How wide the sidewalk really is every two metres along the street, in tenths of a metre from the curb of the main stretch: where a house or a fence stands closer than `room`, people keep to this (life-moves.js, width()).
    const edge = [1, -1].map(side => { const got = new Uint8Array(Math.ceil(long / EVERY) + 1).fill(255); let from = 0; for (const c of chain) { const u = cos(c.a), v = sin(c.a), by = c.wide / 2 - half; for (let s = 0; s <= c.l; s += 1) { let d = .25; for (; d < 9 && on(c.x0 + u * s - v * side * (c.wide / 2 + d), c.y0 + v * s + u * side * (c.wide / 2 + d)); d += .25); const k = Math.round((from + s) / EVERY), w = max(0, min(25, (d - .25 + by))) * 10; if (w < got[k]) got[k] = w; } from += c.l; } return got; });
    if (main.shut) for (const k of [0, 1]) if (main.shut[k]) { room[k] = 0; edge[k].fill(0); }   // nobody walks on the island between two roads
    out.push({ p, wide: main.wide, isle: !!main.shut?.some(Boolean), room, edge, lanes: main.lanes, halt, zebra, long });
  }
  // Squares without cars, as a grid of places 3 m apart that have room on all sides.
  // Paving for people that the data calls a walk counts too where it is wide and away from the cars: paved for 6 m all round, no road within 12 m. That is the middle of Washington Square or Union Square's south end, not a sidewalk.
  const RING = [0, 1, 2, 3, 4, 5, 6, 7].map(k => [cos(k * Math.PI / 4), sin(k * Math.PI / 4)]), court = (x, y) => { if (what(x, y) !== 1) return false; for (const [u, v] of RING) { if (what(x + u * 6, y + v * 6) !== 1 && !square(x + u * 6, y + v * 6) || what(x + u * 12, y + v * 12) & 4) return false; } return true; };
  out.plaza = []; for (let i = 0; i < SQUARE; i++) for (let j = 0; j < SQUARE; j++) { const x = i * 3 + 1.5, y = j * 3 + 1.5; if (square(x, y) && square(x - 1.4, y) && square(x + 1.4, y) && square(x, y - 1.4) && square(x, y + 1.4) || court(x, y)) out.plaza.push(i * SQUARE + j); }
  return out;
}

/** The lanes between two curbs, from the paint there. */
function between(paint, half, fl, fr, way) {
  const of = kind => paint.filter(m => m.kind === kind).map(m => m.off).sort((a, b) => a - b), solid = of(SOLID), red = of(RED), dash = of(DASH), double = of(DOUBLE), green = of(GREEN), out = [];
  const edge = (side, f) => { const own = solid.filter(o => o * side > half * .25).map(abs), bus = red.filter(o => o * side > 0).map(abs), parked = f & 1 || f & 16 ? 2.4 : 0; if (bus.length) return max(...bus) + 1.65; let e = half - parked; if (own.length) { const line = min(...own); e = min(e, f & 16 ? line - 2.4 : line); } return e; };
  const hi = edge(1, fl), lo = -edge(-1, fr); if (hi - lo < 2.2) return out; const ahead = f => f & 8 ? 1 : -1, one = ahead(fl) === ahead(fr);
  const lay = (a, b, dir) => { const cuts = [a, ...dash.filter(d => d > a + 1.6 && d < b - 1.6), b]; for (let i = 1; i < cuts.length; i++) { let l = cuts[i - 1], h = cuts[i]; if (cuts.length > 2) { if (i === 1) l = max(l, h - 3.6); if (i === cuts.length - 1) h = min(h, l + 3.6); } const m = (l + h) / 2; out.push([m, dir, red.some(r => abs(r - m) < 1.6) ? COACH : CAR]); } };
  if (one) lay(lo, hi, ahead(fl)); else { const mid = double.length ? double[floor(double.length / 2)] : (lo + hi) / 2; lay(lo, mid, 1); lay(mid, hi, -1); }
  const bikes = paint.filter(m => m.kind === BIKE && (green.some(g => abs(g - m.off) < .6) || solid.some(s => abs(abs(s - m.off) - .8) < .4))); for (const m of bikes) { const dir = cos(m.a - way) > 0 ? 1 : -1; if (!out.some(l => l[2] === CYCLE && l[1] === dir && abs(l[0] - m.off) < 1)) out.push([m.off, dir, CYCLE]); }
  return out;
}
