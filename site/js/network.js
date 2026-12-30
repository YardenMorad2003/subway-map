// The fixed part of the railway: stations, track shapes, and the stop patterns trains follow.
// Units are metres: x is east, y is north, h is height above the street.
import { pieces } from './helper.js';
export const KX = 84478, KY = 111049, LON0 = -73.95, LAT0 = 40.73;
export const toXY = (lat, lon) => [(lon - LON0) * KX, (lat - LAT0) * KY];

const PARK = 'MN1,MN2,MN3,MN4,MN5';   // Metro-North's trunk below and above Park Avenue has four tracks, the timetable's line shows two
// Cars per train and car length in metres. The MTA mixes fleets on some lines, so these are the usual ones.
const LONG = { B: [8, 22.9], D: [8, 22.9], FS: [2, 22.9], H: [4, 22.9] }, CARS = { 7: 11, GS: 6, C: 8, L: 8, M: 8, J: 8, Z: 8, G: 5, SI: 5 };
const RAIL = { LI: [10, 25.9], MN: [8, 25.9], PA: [8, 15.5], NJ: [8, 25.9], AM: [8, 25.9] };   // railroads: typical trains
const OWN = { NJ4: [2, 27.4], NJ13: [1, 27.4], NJ8: [6, 25.9], NJ15: [2, 25.9], NJ6: [6, 25.9], NJ14: [6, 25.9],
  AM36921: [5, 25.9], AM68: [5, 25.9], AM95: [5, 25.9], AM36949: [5, 25.9], AM94: [5, 25.9], AM41042: [3, 25.9], AM41044: [3, 25.9] };   // NJ Transit's light rail and shorter trains, Amtrak's trains to Albany, Harrisburg and Springfield
const SYSTEM = { LI: 'LIRR', MN: 'MNR', PA: 'PATH', NJ: 'NJT', AM: 'Amtrak', Am: 'Amtrak', NJ6: 'MNR', NJ14: 'MNR' };   // NJ Transit runs two of Metro-North's lines
const system = route => SYSTEM[route] || SYSTEM[route.slice(0, 2)];
export function consist(route) {
  const rail = OWN[route] || RAIL[route.slice(0, 2)]; if (rail) return rail;
  const r = route.length === 2 && route[1] === 'X' ? route[0] : route;
  return LONG[r] || [CARS[r] || 10, /^[1-7]$|^GS$/.test(r) ? 15.6 : 18.4];
}

/** The raised lines are drawn with small kinks in the source, which show once their rails can be seen. Moves those nodes by at most 1.6 m; junctions stay. */
function straighten(raw) {
  const n = raw.nodes, N = n.length / 3, next = Array.from({ length: N }, () => new Set()), out = Float64Array.from(n); for (const [, , ids] of raw.tracks) for (let i = 1; i < ids.length; i++) if (ids[i] !== ids[i - 1]) { next[ids[i]].add(ids[i - 1]); next[ids[i - 1]].add(ids[i]); }
  const free = []; for (let k = 0; k < N; k++) if (n[k * 3 + 2] > 4 && next[k].size === 2) free.push([k * 3, ...[...next[k]].map(v => v * 3)]);
  for (let turn = 0; turn < 40; turn++) for (const [k, a, b] of free) {
    const la = Math.hypot(out[k] - out[a], out[k + 1] - out[a + 1]) || 1, lb = Math.hypot(out[k] - out[b], out[k + 1] - out[b + 1]) || 1, t = la / (la + lb); let x = out[k] + (out[a] + (out[b] - out[a]) * t - out[k]) * .6 - n[k], y = out[k + 1] + (out[a + 1] + (out[b + 1] - out[a + 1]) * t - out[k + 1]) * .6 - n[k + 1]; const far = Math.hypot(x, y), keep = far > 16 ? 16 / far : 1; out[k] = n[k] + x * keep; out[k + 1] = n[k + 1] + y * keep;
  }
  return out;
}

export class Network {
  constructor(raw) {
    const n = straighten(raw), was = raw.nodes, pair = new Set(raw.pair), bank = new Set(raw.bank);   // pair: corners on bridges with only two tracks to a line; bank: between two of these the line lies on a bank
    this.routes = raw.routes;
    this.node = i => [n[i * 3] / 10, n[i * 3 + 1] / 10, n[i * 3 + 2] / 10];
    this.stations = raw.stations.map(([id, name, x, y, h, complex, routes, north, south], i) =>
      ({ i, id, name, x: x / 10, y: y / 10, h: h / 10, complex, routes, north, south }));
    this.byId = new Map(this.stations.map(s => [s.id, s]));
    const before = []; this.shapes = raw.shapes.map(([name, ids]) => {   // before: how far along the line each corner was, before it was straightened
      const pts = new Float32Array(ids.length * 3), cum = new Float32Array(ids.length), old = new Float64Array(ids.length);
      ids.forEach((k, i) => {
        pts.set(this.node(k), i * 3);
        if (i) cum[i] = cum[i - 1] + Math.hypot(pts[i * 3] - pts[i * 3 - 3], pts[i * 3 + 1] - pts[i * 3 - 2]), old[i] = old[i - 1] + Math.hypot(was[k * 3] - was[ids[i - 1] * 3], was[k * 3 + 1] - was[ids[i - 1] * 3 + 1]) / 10;
      });
      const on = ids.flatMap((k, i) => pair.has(k) ? [i] : []), narrow = on.length ? [cum[on[0]], cum[on.at(-1)]] : null;
      before.push(old); return { name, pts, cum, narrow, length: cum[cum.length - 1] };
    });
    const node = this.node; this.tracks = raw.tracks.map(([lanes, routes, ids]) => { const own = Uint32Array.from(ids); return { lanes: routes === PARK ? 4 : lanes, routes: routes.split(','), get pts() { return Array.from(own, i => [...node(i), bank.has(i)]); } }; });   // made anew each time it is read, which is seldom: kept ready, these 42,000 corners took 6 MB
    this.patterns = raw.patterns.map(([route, shape, dir, head, stops, pos, lanes], i) => {
      // Two trains running opposite ways share one centre line; lanes push each to its right.
      const [cars, carLength] = consist(route), { cum } = this.shapes[shape], old = before[shape]; let k = 0;
      const moved = v => { while (k < old.length - 2 && old[k + 1] < v) k++; return cum[k] + (v - old[k]) * (old[k + 1] > old[k] ? (cum[k + 1] - cum[k]) / (old[k + 1] - old[k]) : 1); };   // stops keep their place on the straightened line
      return { i, route, shape: this.shapes[shape], dir, head, stops, pos: pos.map(v => moved(v / 10)), lanes, cars, carLength, length: cars * carLength };
    });
    before.length = 0;   // node() keeps all that stands in here alive
    this.byShape = new Map();
    for (const p of this.patterns) this.byShape.set(p.shape.name, [...(this.byShape.get(p.shape.name) || []), p]);
    // Stations that are one place to a rider: same transfer complex and same name.
    const groups = new Map();
    for (const s of this.stations) {
      if (s.name === '~edge') continue;   // where a train leaves the map
      const k = s.complex + '|' + s.name;
      if (!groups.has(k)) groups.set(k, { key: k, name: s.name, complex: s.complex, members: [], routes: [] });
      const g = groups.get(k); g.members.push(s); s.group = g;
      for (const r of s.routes) if (!g.routes.includes(r)) g.routes.push(r);
    }
    this.groups = [...groups.values()];
    for (const g of this.groups) {
      for (const k of ['x', 'y', 'h']) g[k] = g.members.reduce((a, s) => a + s[k], 0) / g.members.length;
      g.routes = [...new Set(g.routes.map(r => bullet(r).letter))].sort();
    }
  }
}

/** Which parts of each pattern's way are tunnel, from under.json (tools/trains/under.py): pairs of distances, start and end. */
export function tunnels(net, v) { for (const _ of dig(net, v)); }
/** The same in pieces, for the page: between two pieces it can draw and answer. */
export async function tunnelsGently(net, v) { const rest = pieces(); for (const _ of dig(net, v)) await rest(); }
function* dig(net, { stations, mouths }) {
  const below = new Set(stations), found = new Map(), p = {};
  const holes = shape => { if (found.has(shape)) return found.get(shape); const out = [], { pts, cum } = shape;
    for (const [x, y] of mouths) { let best = 300, d = -1; for (let i = 0; i < cum.length; i++) { const u = pts[i * 3] - x; if (u > best || u < -best) continue; const e = Math.hypot(u, pts[i * 3 + 1] - y); if (e < best) { best = e; d = cum[i]; } } if (d >= 0) out.push({ d, mouth: true, below: true }); }
    found.set(shape, out); return out; };
  for (const t of net.patterns) {
    const stops = t.stops.map((i, k) => ({ d: t.pos[k], below: below.has(net.stations[i].id) })), all = [...stops, ...holes(t.shape).filter(m => m.d > stops[0].d - 400 && m.d < stops.at(-1).d + 400)].sort((a, b) => a.d - b.d), way = t.under = [];
    const add = (a, b) => {   // whatever stands above the street is out in the open, such as the Manhattan Bridge between two tunnels
      for (let s = a; s < b; s += 40) { const e = Math.min(b, s + 40); if (at(t.shape, (s + e) / 2, p).h > .6) continue; const last = way.at(-1); if (last && s - last[1] < 1) last[1] = e; else way.push([s, e]); }
    };
    if (all[0].below) add(all[0].d - 400, all[0].d); all.forEach((a, k) => { const b = all[k + 1]; if (!b) { if (a.below) add(a.d, a.d + 400); return; } if (a.below && b.below) add(a.d, b.d); else if (a.below && !a.mouth) add(a.d, (a.d + b.d) / 2); else if (b.below && !b.mouth) add((a.d + b.d) / 2, b.d); }); yield;
  }
}
export const under = (pattern, d) => pattern.under?.some(([a, b]) => d >= a && d <= b) || false;

export function bullet(route) {
  if (system(route)) return { letter: system(route), diamond: false };
  if (route === 'GS' || route === 'FS' || route === 'H') return { letter: 'S', diamond: false };
  if (route === 'SI' || route === 'SS') return { letter: 'SIR', diamond: false };
  if (route.length === 2 && route[1] === 'X') return { letter: route[0], diamond: true };
  return { letter: route, diamond: false };
}

/** Is this route on the chosen line? The line can be one route or a whole railroad (such as LIRR or Amtrak). */
export const serves = (line, route) => route === line || line.length > 2 && bullet(route).letter === line;

/** Point on a shape at distance d; runs straight on past either end. */
export function at(shape, d, out) {
  const { cum, pts } = shape; let lo = 0, hi = cum.length - 2;
  while (lo < hi) { const m = (lo + hi + 1) >> 1; if (cum[m] <= d) lo = m; else hi = m - 1; }
  const a = lo * 3, L = cum[lo + 1] - cum[lo] || 1, t = (d - cum[lo]) / L, tc = Math.max(0, Math.min(1, t));
  const dx = pts[a + 3] - pts[a], dy = pts[a + 4] - pts[a + 1];
  out.x = pts[a] + dx * t; out.y = pts[a + 1] + dy * t; out.h = pts[a + 2] + (pts[a + 5] - pts[a + 2]) * tc;
  out.tx = dx / L; out.ty = dy / L;
  return out;
}

/** How far right of the centre line a train on this pattern runs at distance d. */
export function laneAt(p, d) {
  const own = laneOf(p, d), only = p.shape.narrow; if (!only) return own;
  const t = Math.max(0, 1 - Math.max(only[0] - d, d - only[1], 0) / 110); return own + (Math.sign(own) * Math.min(2, Math.abs(own)) - own) * t * t * (3 - 2 * t);
}
function laneOf(p, d) {
  const n = p.lanes.length; let i = 0;
  while (i < n - 1 && d > p.pos[i + 1]) i++;
  const B = 110, here = p.lanes[i];
  const mix = (a, b, t) => a + (b - a) * t * t * (3 - 2 * t);
  if (i < n - 1 && p.pos[i + 1] - d < B) return mix(here, (here + p.lanes[i + 1]) / 2, 1 - (p.pos[i + 1] - d) / B);
  if (i > 0 && d - p.pos[i] < B) return mix((here + p.lanes[i - 1]) / 2, here, Math.max(0, (d - p.pos[i]) / B));
  return here;
}
