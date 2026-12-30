// Who drives, rides and walks near the camera, and how: a small made-up traffic model. life.js draws what it works out.
//
// Everyone is invented and none of it is a measurement; the layers People, Bikes and Cars (walk.js) show the estimates that were fitted to counts. Streets, lanes, stop lines, crosswalks and
// sidewalks are the real ones of life-ways.js, and the signals are those things.js draws, so that cars stop when a light is red. The model takes a step twice a second and says where everybody will be;
// the graphics card moves them smoothly in between, so that a frame costs nothing extra here.
import { CAR, COACH, CYCLE as BIKES, EVERY, SQUARE } from './life-ways.js';
import { someone } from './person-looks.js';
import { make } from './cars.js';
import { MODELS } from './car-shapes.js';
import { pace, shut } from './rules.js';

const { abs, cos, sin, min, max, hypot, floor, atan2, PI, sqrt, random } = Math, CELL = 2000, GRID = 60;
const ROAD = .55;   // how many of the people take the road of an open street: a guess
const QUIET = .3;   // how much of its traffic an open street keeps that lets local cars in: a guess
const WALK = 4700;   // metres that people walk in an hour, on average
const HIGH = 170;   // metres: above this the simple cars of far-cars.js take over altogether
export const STEP = .5, TURN = 66, AHEAD = 1;   // seconds: from one step to the next; from green to green, as in things.js; how far the model runs before the picture
export const [SEDAN, SUV, VAN, TRUCK, TAXI, BUS, BIKE, MOPED] = [9, 10, 11, 12, 13, 20, 21, 22];
//                    length  wheel base  back axle to middle  front axle to bumper   pull (m/s2); for all but bikes only the last counts, the others are those of the model (car-shapes.js)
const BUILD = { [SEDAN]: [4.76, 2.82, 1.40, .96, 1.9], [SUV]: [4.66, 2.74, 1.36, .97, 1.8], [VAN]: [5.72, 3.57, 1.62, .91, 1.5], [TRUCK]: [7.24, 4.67, 2.05, .95, 1.1], [TAXI]: [4.76, 2.82, 1.40, .96, 2.1], [BUS]: [12.2, 6.30, 2.75, 2.57, 1.0], [BIKE]: [1.75, 1.04, .50, .33, 1.0], [MOPED]: [1.88, 1.28, .62, .28, 2.0] };
const near2 = (a, b) => { let d = (a - b) % (2 * PI); return d > PI ? d - 2 * PI : d < -PI ? d + 2 * PI : d; }, line = (at, h) => { for (let i = 1; i < at.length; i++) if (h <= at[i][0]) { const [a, u] = at[i - 1], [b, v] = at[i]; return u + (v - u) * (h - a) / (b - a); } return at.at(-1)[1]; };
// How busy it is: by the hour, and by place, from 0 to 1. Rough guesses, nothing more.
const DRIVE = [[0, .42], [2, .24], [4, .2], [6, .55], [8, 1], [18, 1], [20, .8], [22, .62], [24, .42]], STROLL = [[0, .20], [2, .07], [5, .05], [7, .45], [8.5, .95], [12, 1], [14, .95], [17.5, 1.1], [20, .75], [22, .42], [24, .20]];
/* Vehicles that drive into Manhattan below 60th Street on weekdays, by the hour from midnight: the share of trucks, of taxis and app cars together, and of buses. Counted by the congestion charge's cameras in 2026 (MTA, data.ny.gov). */
const TRUCKS = [27, 46, 76, 103, 87, 97, 74, 68, 67, 66, 64, 61, 58, 52, 42, 36, 31, 24, 20, 19, 20, 18, 15, 17], HIRED = [616, 640, 573, 465, 320, 296, 256, 269, 287, 324, 340, 342, 347, 346, 344, 353, 373, 387, 417, 473, 518, 512, 533, 576], COACHES = [10, 10, 7, 6, 8, 17, 27, 33, 27, 20, 16, 14, 15, 21, 25, 29, 29, 25, 20, 15, 12, 10, 9, 10], at = (list, h) => list[floor(h) % 24] / 1000;
/** Which share of the cars is yellow. Of the rides that began there on a Wednesday in October 2023 28% were yellow cabs' and the rest app cars' (city records); that those for hire drive about half as much again as their entries tell is a guess, and so is how they thin out uptown. */
export const yellow = (x, y, h) => { const s = x * sin(.5103) + y * cos(.5103); return at(HIRED, h) * .28 * 1.5 * (s < 2400 ? 1 : s < 5300 ? .85 : max(.2, .85 - (s - 5300) / 1800)); };
/** The same by street, where the city's records say how many of the rides near it begin in a yellow or green cab (rules.js); and the share of trucks, of which the truck routes have more. Outside the city, on phones and before the file has come: the rough rule. */
export const cabs = (b, h, rules) => rules && b.rule ? min(.9, at(HIRED, h) * rules.yellow * 1.5 * b.rule.cab) : b.town ? yellow(b.x, b.y, h) : .015, trucks = (b, h, rules) => at(TRUCKS, h) * (b.town ? 1 : .9) * (rules && b.rule ? rules.trucks[b.rule.route ? 1 : 0] : 1);
/** How much of the busiest hour's traffic there is. */
export const drive = hour => line(DRIVE, hour);
const SPOTS = [[-2700, 2500, 1700, 1], [-5300, -2500, 1300, .9], [-3700, 400, 1500, .75], [-1200, 5300, 2300, .5], [300, 8800, 1900, .42], [-3300, -4200, 950, .6], [-700, -1300, 950, .45], [1500, 2900, 1700, .36], [10200, 3300, 750, .7], [12700, -2900, 900, .5], [4600, 14600, 1100, .5], [-2800, -6200, 1500, .28]];
export const busy = (x, y) => { let v = .10; for (const [a, b, r, k] of SPOTS) v = max(v, k * Math.exp(-((x - a) ** 2 + (y - b) ** 2) / (2 * r * r))); return v; };
export const island = (x, y) => { const s = x * sin(.5103) + y * cos(.5103), t = x * cos(.5103) - y * sin(.5103); return t > -5600 && t < -1300 + max(0, s - 6000) * .15 && s > -7600 && s < 13500; };   // Manhattan, roughly

const SIZES = { 0: [.3, .3], 3: [.4, .4], 4: [.45, .45], 5: [2.5, 1.1], 6: [.6, .5], 7: [1.2, .5], 8: [.4, .4], 14: [2.7, 1.2], 15: [2.5, 1.3], 16: [.3, .3], 17: [.3, .3], 18: [.4, 2.3], 20: [.4, .5], 21: [.7, .6], 22: [.9, .7], 23: [.3, .3], 24: [.3, .3], 25: [.4, .4], 26: [1, .6], 27: [1.2, .8], 28: [1.5, .9], 29: [.6, .5], 34: [.7, .6], 35: [.3, .3], 36: [1.1, .6], 48: [.5, .4], 49: [.55, .35], 50: [.55, .35], 51: [.8, .3], 54: [.45, .45] };   // of the street objects that people walk around, by kind: half their length along the curb, half their depth

class Path {   // a line of points with a length
  constructor(p) { this.p = p; this.s = [0]; for (let i = 2; i < p.length; i += 2) this.s.push(this.s.at(-1) + hypot(p[i] - p[i - 2], p[i + 1] - p[i - 1])); this.len = this.s.at(-1); }
  /** The place s metres along it, and which way it runs there: written into `to`. Before the start and after the end it goes straight on. */
  at(s, to) { const { p, s: S } = this; let i = 1; while (i < S.length - 1 && s > S[i]) i++; const a = i * 2 - 2, l = S[i] - S[i - 1] || 1, ux = (p[a + 2] - p[a]) / l, uy = (p[a + 3] - p[a + 1]) / l, d = s - S[i - 1]; to.x = p[a] + ux * d; to.y = p[a + 1] + uy * d; to.ux = ux; to.uy = uy; return to; }
  /** How far along the nearest point is, and how far to the left the place lies. */
  find(x, y) { const { p, s: S } = this; let best = 1e9, s = 0, off = 0; for (let i = 1; i < S.length; i++) { const a = i * 2 - 2, l = S[i] - S[i - 1] || 1, ux = (p[a + 2] - p[a]) / l, uy = (p[a + 3] - p[a + 1]) / l, dx = x - p[a], dy = y - p[a + 1], t = max(0, min(l, dx * ux + dy * uy)), d = hypot(dx - ux * t, dy - uy * t); if (d < best) { best = d; s = S[i - 1] + t; off = dy * ux - dx * uy; } } return [s, off]; }
}
/** The line `off` metres to the left of another. */
function beside(p, off) {
  const n = p.length / 2, out = []; for (let i = 0; i < n; i++) { let x = 0, y = 0; for (const [a, b] of [[i - 1, i], [i, i + 1]]) if (a >= 0 && b < n) { const dx = p[b * 2] - p[a * 2], dy = p[b * 2 + 1] - p[a * 2 + 1], l = hypot(dx, dy) || 1; x -= dy / l; y += dx / l; } const l = max(.5, (x * x + y * y) / (hypot(x, y) || 1)); const k = i && i < n - 1 ? 2 / l / hypot(x, y) : 1 / l; out.push(p[i * 2] + x * off * k, p[i * 2 + 1] + y * off * k); } return out;
}
const flip = p => { const out = []; for (let i = p.length - 2; i >= 0; i -= 2) out.push(p[i], p[i + 1]); return out; }, A = {}, B = {};

export class Moves {
  /** @param streets,things what streets.js and things.js have loaded: their `cells` */
  constructor(streets, things, small) {
    this.streets = streets; this.things = things; this.small = small; this.cars = []; this.folk = []; this.blocks = []; this.lawns = this.fronts = null; this.set = new Set(); this.queues = new Map(); this.active = new Set(); this.crossing = new Set(); this.known = ''; this.ends = new Map(); this.at = null; this.clock = 0; this.month = new Date().getMonth();
    this.far = this.full = small ? 300 : 430; this.near = small ? 120 : 220; this.most = small ? [110, 300] : [1000, 1200]; this.close = this.share = 1; this.high = 0;   // metres from the camera that cars and people reach; how many there may be
  }

  // --- the streets ---
  /** Take in squares that have loaded, and forget those that have gone. */
  learn() {
    if (this.held) return false; const now = [...this.streets.cells].filter(([k, c]) => c.ways && !c.dead && (!this.rules || this.rules.square(k) !== undefined)), key = now.map(v => v[0]).sort().join(); if (key === this.known) return false; this.known = key; this.blocks = []; this.ends = new Map();
    for (const [k, c] of now) {
      const [i, j] = k.split('_').map(v => v * CELL); c.blocks ||= c.ways.map(w => {
        const p = w.p.map((v, q) => v + (q % 2 ? j : i)), path = new Path(p), mid = path.at(path.len / 2, {}), b = { ...w, p, path, x: mid.x, y: mid.y, r: path.len / 2, zebra: w.zebra.map(z => z && [z[0] + i, z[1] + j, ...z.slice(2)]), lane: [], signal: [undefined, undefined], tried: [0, 0], walkers: [0, 0], curb: {}, clutter: {}, corner: {}, busy: busy(mid.x, mid.y), town: island(mid.x, mid.y) };
        b.main = b.lanes.filter(l => l[2] !== BIKES).length > 2 || b.wide > 16 || b.isle || b.wide > 11.5 && b.lanes.every(l => l[2] === BIKES || l[1] === b.lanes[0][1]); b.end = [0, 1].map(e => { const q = path.at(e ? path.len : 0, {}), d = e ? 1 : -1; return { b, e, x: q.x, y: q.y, ux: q.ux * d, uy: q.uy * d }; }); return b;
      });
      if (this.rules && !c.ruled) { c.ruled = this.rules.learn(k, c.blocks); for (const b of c.blocks) this.speed(b); }
      this.blocks.push(...c.blocks);
    }
    for (const b of this.blocks) for (const q of b.end) { q.ways = q.into = q.all = null; const k = floor(q.x / GRID) * 4000 + floor(q.y / GRID); if (!this.ends.has(k)) this.ends.set(k, []); this.ends.get(k).push(q); }
    for (const b of this.blocks) { b.corner = {}; for (const l of b.lane) if (l) l.out = new Map(); } return true;
  }
  around(q) { if (q.all) return q.all; const out = [], i = floor(q.x / GRID), j = floor(q.y / GRID); for (let a = -2; a < 3; a++) for (let b = -2; b < 3; b++) for (const o of this.ends.get((i + a) * 4000 + j + b) || []) if (o.b !== q.b && hypot(o.x - q.x, o.y - q.y) < 82) out.push(o); return q.all = out; }
  /** Where one can go on from the end of a street: [straight on, left, right], each the end of another street, or none. */
  onward(q) {
    if (q.ways) return q.ways; const best = [null, null, null], gap = [1e9, 1e9, 1e9], far = [0, 0, 0];
    for (const o of this.around(q)) {
      const dir = o.e ? -1 : 1; if (!o.b.lanes.some(l => l[1] === dir && l[2] !== BIKES)) continue; const vx = -o.ux, vy = -o.uy, dx = o.x - q.x, dy = o.y - q.y, along = q.ux * vx + q.uy * vy, across = q.ux * vy - q.uy * vx; let k, d;
      if (along > .8) { const s = dx * q.ux + dy * q.uy, t = dy * q.ux - dx * q.uy; if (s < 1 || abs(t) > 5 + min(9, s * .25)) continue; k = 0; d = s + abs(t); if (d < gap[0]) far[0] = s; }
      else if (abs(across) > .45 && along > -.72) { const h = (dx * vy - dy * vx) / across, s = (q.ux * dy - q.uy * dx) / across; if (h < 1 || h > 52 || s < 1 || s > 52) continue; k = across > 0 ? 1 : 2; d = h + s; if (d < gap[k]) far[k] = h; } else continue;
      if (d < gap[k]) { gap[k] = d; best[k] = o; }
    } for (const k of [1, 2]) if (best[0] && far[k] > far[0] + 8) best[k] = null;   // that turn is behind the next piece of this street
    return q.ways = best;
  }
  /** The ends of other streets whose traffic meets that of this one. */
  meeting(q) { if (q.into) return q.into; const x = q.x + q.ux * 11, y = q.y + q.uy * 11; return q.into = this.around(q).filter(o => { const dx = x - o.x, dy = y - o.y, s = dx * o.ux + dy * o.uy; return s > 0 && s < 36 && abs(dy * o.ux - dx * o.uy) < 12 && o.b.lanes.some(l => l[1] === (o.e ? 1 : -1)); }); }
  lane(b, i) { if (b.lane[i]) return b.lane[i]; const [off, dir, sort] = b.lanes[i], p = beside(b.p, off), q = new Path(dir > 0 ? p : flip(p)); return b.lane[i] = Object.assign(q, { b, off: off * dir, dir, sort, list: [], out: new Map(), to: b.end[dir > 0 ? 1 : 0], fast: this.fast(b), last: null }); }
  /** How fast cars go here on a free road, in metres a second: by the speed limit, and at a walk where an open street lets only its own traffic in. */
  fast(b) { const v = b.rule?.mph ? pace(b.rule.mph, b.main) : b.main ? 11 : 8.4; return b.shut === 2 ? min(v, 2.6) : v; }
  speed(b) { const v = this.fast(b); for (const l of b.lane) if (l) l.fast = v; }
  /** Open streets: which are closed to cars, or open to slow ones only, at this hour of the week. Cars that are there when it begins drive out; when someone has turned the clock (`leap`) they are gone. */
  gates(all, leap) {
    if (!this.rules) return; const fresh = new Set(); for (const b of all) { if (!b.rule?.plan) continue; const now = shut(b.rule.plan, this.week, this.rules.day); if (now === (b.shut || 0)) continue; b.shut = now; if (now === 1) fresh.add(b); this.speed(b); if (now !== 1) this.folk = this.folk.filter(p => !(p.b === b && p.road && p.mode === 'still')); }
    if (leap) this.cars = this.cars.filter(v => { if (v.l.b?.shut !== 1 || v.kind === BIKE) return true; this.leave(v); return false; });
    if (leap && fresh.size) for (const p of this.folk) { const o = p.with || p; if (!fresh.has(o.b) || o.mode !== 'walk') continue; if (p === o && this.strolls(p.b) && random() < ROAD) { p.road = true; const [lo, hi] = this.span(p); p.lat = p.own = lo + (hi - lo) * random(); this.stand(p); this.begin(p); } else if (p !== o && o.road) { this.follow(p); this.begin(p); } }
  }
  /** Steel barriers across both ends of the blocks that are closed now, for things.js to draw: [x, y, which way they face]. A narrow road gets one pair with room to pass on its sides, a wide one two with a gap in the middle. That they stand there is made up; the program does ask for barriers. */
  bar(all) {
    const out = []; for (const b of all) if (b.shut === 1 && b.wide > 8.5 && this.strolls(b)) for (const q of b.end) for (const o of b.wide > 15 ? [-3.6, 3.6] : [0]) out.push([q.x - q.ux * 1.2 - q.uy * o, q.y - q.uy * 1.2 + q.ux * o, atan2(q.uy, q.ux)]);
    const key = out.length ? out.map(o => Math.round(o[0]) + ' ' + Math.round(o[1])).sort().join() : ''; if (key !== (this.barred || '')) { this.barred = key; this.fences = out; }
  }
  /** Where someone on the road passes those barriers: metres from the curb, as `lat`. */
  mouth(p) { const half = p.b.wide / 2, c = half + p.own; return p.b.wide <= 8.5 ? p.own : (p.b.wide > 15 ? min(c, .9) : max(c, 2.8)) - half; }
  /** May people walk on the road here? On an open street, once the last car has left. */
  strolls(b) { return b.shut === 1 && b.wide > 7 && !b.lane.some(l => l && l.list.some(v => v.car)); }
  /** Lanes leaving through the end o of a street, from right to left. For bikes: the bike lane, or the right-hand edge of the road: a lane for guests (its last entry is true), who only ride through. fill() puts nobody there, or every street that a bike once took would fill up with them. */
  leaving(o, sort) {
    const dir = o.e ? -1 : 1, b = o.b; if (sort === BIKES) { let i = b.lanes.findIndex(l => l[1] === dir && l[2] === BIKES); if (i < 0) { const right = b.lanes.filter(l => l[1] === dir && l[2] !== BIKES).sort((a, c) => a[0] * dir - c[0] * dir)[0]; if (!right) return []; i = b.lanes.push([right[0] - dir * 1.45, dir, BIKES, true]) - 1; } return [this.lane(b, i)]; }
    const list = b.lanes.map((l, i) => [l, i]).filter(([l]) => l[1] === dir && l[2] !== BIKES), own = list.filter(([l]) => l[2] === (sort === BUS ? COACH : CAR)); return (own.length ? own : list).sort((a, c) => (a[0][0] - c[0][0]) * dir).map(([, i]) => this.lane(b, i));
  }
  /** The curve from the end of one lane to the start of another. */
  curve(a, b, way) {
    let c = a.out.get(b); if (c) return c; const p = a.at(a.len, {}), q = b.at(0, {}), d = hypot(q.x - p.x, q.y - p.y), k = d * (way ? .52 : .35), pts = [], n = way ? 12 : 6;
    for (let i = 0; i <= n; i++) { const t = i / n, s = 1 - t, w = [s * s * s, 3 * s * s * t, 3 * s * t * t, t * t * t]; pts.push(w[0] * p.x + w[1] * (p.x + p.ux * k) + w[2] * (q.x - q.ux * k) + w[3] * q.x, w[0] * p.y + w[1] * (p.y + p.uy * k) + w[2] * (q.y - q.uy * k) + w[3] * q.y); }
    c = Object.assign(new Path(pts), { from: a, into: b, way, list: [], hits: new Map(), last: null, curve: true, fast: way === 0 ? 10 : way === 1 ? 6 : 4.6 }); a.out.set(b, c); return c;
  }
  /** Where two curves meet: how far along the second, or -1. */
  meets(a, b) { let v = a.hits.get(b); if (v !== undefined) return v; v = -1; for (let s = 0; s <= a.len && v < 0; s += 1.5) { a.at(s, A); for (let t = 0; t <= b.len; t += 1.5) { b.at(t, B); if ((A.x - B.x) ** 2 + (A.y - B.y) ** 2 < 5.8) { v = t; break; } } } a.hits.set(b, v); return v; }
  /** When the turn of those arriving at an end begins, as a share of the cycle; null without a signal. The signals are those of things.js. */
  phase(q) {
    const b = q.b; if (b.signal[q.e] !== undefined) return b.signal[q.e]; if (b.tried[q.e] > this.clock) return null; b.tried[q.e] = this.clock + 2; const x = q.x + q.ux * 14, y = q.y + q.uy * 14, i = floor(x / CELL), j = floor(y / CELL), c = this.things.cells.get(i + '_' + j); if (!c?.start) return null;
    let best = 1e9, got = null; const side = 20, X = x - i * CELL, Y = y - j * CELL; for (let u = max(0, floor((X - 40) / 100)); u <= min(side - 1, floor((X + 40) / 100)); u++) for (let v = max(0, floor((Y - 40) / 100)); v <= min(side - 1, floor((Y + 40) / 100)); v++) for (let k = c.start[u * side + v]; k < c.start[u * side + v + 1]; k++) {
      if (c.kind[k] !== 1 && c.kind[k] !== 2) continue; const d = hypot(c.spot[k * 3] - X, -c.spot[k * 3 + 1] - Y); if (d > 34) continue; const same = abs(cos(c.spot[k * 3 + 2]) * q.ux + sin(c.spot[k * 3 + 2]) * q.uy), own = same > .7, score = d + (own ? 0 : 25) + (cos(c.spot[k * 3 + 2]) * q.ux + sin(c.spot[k * 3 + 2]) * q.uy > 0 ? 6 : 0);
      if (score < best) { best = score; const s = c.seed[k]; got = (s % 128 / 128 + .5 * floor(s / 128) + (own ? 0 : .5)) % 1; }
    } return b.signal[q.e] = got;
  }
  /** Seconds since the light at an end turned green, or null without a light. */
  since(q) { const p = this.phase(q); return p === null ? null : (this.clock / TURN + p) % 1 * TURN; }

  // --- everyone ---
  /** How far cars are drawn and driven here when the camera is that high. From up there far-cars.js does it for all of them. */
  sight(up) { return this.far = this.full - (this.full - HIGH) * max(0, min(1, (up - 90) / (HIGH - 90))); }
  /** One step. (x, y) is where the camera is, `up` its height, `week` the hour of the week from Monday at midnight. */
  step(x, y, up, week) {
    const hour = week % 24, jump = !this.at || hypot(x - this.at[0], y - this.at[1]) > 260; this.at = [x, y]; this.hour = hour; this.week = week; this.high = max(0, min(1, (up - 30) / 60)); const fresh = this.learn(); if (!this.blocks.length) return;
    const first = jump || !this.cars.length && !this.folk.length, reach = up > this.far ? 0 : sqrt(this.far ** 2 - up * up) + 60, walk = (up > this.near ? 0 : sqrt(this.near ** 2 - up * up) + 30) * (jump ? 1 : this.close); this.reach = reach; this.walk = walk;
    if (jump || fresh || !this.swept || this.clock - this.swept > 1) {   // which streets are close
      this.swept = this.clock; const all = this.blocks.filter(b => hypot(b.x - x, b.y - y) - b.r < max(reach, walk)), now = new Set(all); if (jump) { this.empty(); this.active.clear(); } if (walk) this.shareOut(all, x, y, fresh); this.over = null;
      const leap = !jump && this.hours !== undefined && abs((hour - this.hours + 36) % 24 - 12) > .6; this.gates(all, leap); if (this.rules) this.bar(all); if (leap) this.thin(this.hours, hour, this.weeks); this.hours = hour; this.weeks = week; if (reach && !this.small) this.weigh(all, x, y); if (walk && !this.small && !jump) this.spread(all);
      for (const b of all.sort((a, c) => hypot(a.x - x, a.y - y) - hypot(c.x - x, c.y - y))) this.fill(b, leap || !this.active.has(b), this.active.has(b)); this.active = now; this.settle(x, y, jump);
    }
    this.drive(); if (this.crossing.size > 200) this.crossing.clear(); this.stroll();
    // Let go of those who are far away.
    this.cars = this.cars.filter(v => { const far = hypot(v.x - x, v.y - y) > reach + 60 || v.lost > 3; if (far) this.leave(v); return !far; }); for (const p of this.folk) p.gone = hypot(p.x - x, p.y - y) > walk + (this.small ? 45 : 20); this.folk = this.folk.filter(p => !(p.with || p).gone);
    if (first && !this.warming) { this.warming = true; const now = this.clock; for (let i = 60; i > 0; i--) { this.clock = now - i * STEP; this.step(x, y, up, week); } this.clock = now; this.warming = false; }   // so that cars have already queued at the lights
  }
  empty() { for (const v of this.cars) this.leave(v); this.cars = []; this.folk = []; this.crossing.clear(); this.set.clear(); for (const q of this.queues.values()) q.live = false; }
  /** shops.js says where people sometimes wait at a door: the first one's place, the way the line runs along the wall, and a number of the shop's own from 0 to 1. settle() puts them there by the hour. */
  queue(kind, x, y, dx, dy, seed) { const key = Math.round(x) + ' ' + Math.round(y); if (this.queues.has(key)) return; for (const q of this.queues.values()) if (abs(q.x - x) < 45 && abs(q.y - y) < 45) return; if (this.queues.size > 300) this.queues.delete(this.queues.keys().next().value); this.queues.set(key, { kind, x, y, dx, dy, seed, live: false }); }
  /** A shop that is open stands here (told by shops.js): streets with many of them get more people than the place alone would. */
  trade(x, y) { const m = this.shops ||= new Map(), k = floor(x / 40) * 100003 + floor(y / 40); let c = m.get(k); if (!c) m.set(k, c = new Set()); const n = c.size; c.add(Math.round(x / 3) * 4099 + Math.round(y / 3)); if (c.size > n) this.traded = (this.traded || 0) + 1; }
  /** How busy a street is for people on foot: the place, or its open shops within 60 m (30 of them count as .35). */
  lively(b) { if (!this.shops) return b.busy; if (b.shopsAt !== this.traded) { b.shopsAt = this.traded; const A = {}, steps = max(1, Math.ceil(b.path.len / 30)); let n = 0; for (let k = 0; k <= steps; k++) { b.path.at(b.path.len * k / steps, A); const i = floor(A.x / 40), j = floor(A.y / 40); for (let u = -1; u < 2; u++) for (let v = -1; v < 2; v++) n += this.shops.get((i + u) * 100003 + j + v)?.size || 0; } b.shopsBusy = min(.35, n / (steps + 1) / 30 * .35); } return max(b.busy, b.shopsBusy); }
  /** How many walk on one side of a street at this hour: by our estimate that was fitted to the city's counts (rules.js), else by a rough rule. */
  wanted(b, side, stroll) {
    const room = b.room[side > 0 ? 0 : 1], other = b.room[side > 0 ? 1 : 0]; if (room < 1.7) return 0;
    if (this.rules && b.rule?.people) { const w = min(room, 6); return this.rules.walking(b.rule, this.week) / WALK * b.path.len * w / (w + (other < 1.7 ? 0 : min(other, 6))); }   // so many pass in an hour, so many are on their way at any moment; the wider sidewalk gets more
    return b.path.len * (.018 + .36 * this.lively(b) ** 1.4) * (b.main ? 1.45 : .7) * min(1.5, room / 4.5) * stroll * (1 + .35 * min(2, this.round(b, side).gates || 0));
  }
  /** Where more would walk than there may be, everyone is a little closer to the camera, and each street gets the same share. Streets that have just loaded take theirs from the others. */
  shareOut(all, x, y, fresh) {
    const stroll = line(STROLL, this.hour), full = this.walk / this.close, most = this.most[1] * .8, sum = r => { let n = 0; for (const b of all) { let part = 0; for (let k = 0; k < 6; k++) { b.path.at((k + .5) / 6 * b.path.len, A); if (hypot(A.x - x, A.y - y) < r) part++; } if (part) n += part / 6 * (this.wanted(b, 1, stroll) + this.wanted(b, -1, stroll)); } return n; }, want = sum(full);
    this.close = min(1, max(.7, sqrt(most / max(want, 1)))); this.walk = full * this.close; this.share = min(1, most / max(this.close < 1 ? sum(this.walk) : want, 1)); if (!fresh || this.folk.length < most * .9) return;
    for (const b of all) for (const side of [1, -1]) { const here = this.folk.filter(p => p.b === b && p.side === side && !p.with && p.mode !== 'still'); for (let n = here.length - Math.ceil(this.wanted(b, side, stroll) * this.share); n > 0; n--) here[n - 1].spare = true; } this.folk = this.folk.filter(p => !(p.with || p).spare);
  }
  /** How many cars belong in each ring of 100 m round the camera, and how many are there: without it the streets at the rim, each of which wants a part of a car and gets a whole one, held twice too many. */
  weigh(all, x, y) {
    const want = [0, 0, 0, 0, 0, 0], have = [0, 0, 0, 0, 0, 0], h = this.hour, plain = line(DRIVE, h), ring = (X, Y) => min(5, floor(hypot(X - x, Y - y) / 100)); for (const b of all) { let n = 0; for (const l of b.lanes) if (l[2] === CAR && !l[3]) n++; if (!n || b.shut === 1) continue; n *= (b.shut ? QUIET : 1) * b.path.len / 3 * (this.counted(b, h) ?? (b.main ? .007 + .014 * b.busy : .003 + .011 * b.busy) * plain * (1 + this.high)); for (const t of [1 / 6, .5, 5 / 6]) { b.path.at(b.path.len * t, A); want[ring(A.x, A.y)] += n; } }
    for (const v of this.cars) if (v.kind !== BIKE && !(v.l.b && v.l.sort === COACH)) have[ring(v.x, v.y)]++; this.over = want.map((n, k) => have[k] - n * 1.1 - 2);   // more than 0: too many
    if (this.over.every((n, k) => n < 4 + want[k] * .25)) return; let left = 6; this.cars = this.cars.filter(v => { if (left < 1 || v.kind === BIKE) return true; const k = ring(v.x, v.y), d = hypot(v.x - x, v.y - y); if (this.over[k] < 1 || !(d > this.reach - 45 || this.hid && d > 70 && d < 260 && this.hid(v.x, v.y))) return true; this.over[k]--; left--; this.leave(v); return false; });   // the evening comes: some go where nobody sees it
  }
  /** Someone has turned the clock: those too many for the new hour go at once, as the light changes as well. */
  thin(from, to, week) {
    const [x, y] = this.at, many = line(DRIVE, to) / line(DRIVE, from), share = this.cars.map(v => { const b = v.l.b || v.l.from?.b, a = b && this.counted(b, from); return min(1, a ? this.counted(b, to) / a : many); }); this.cars = this.cars.filter((v, k) => { if (random() < share[k]) return true; this.leave(v); return false; });
    const walk = min(1, line(STROLL, to) / line(STROLL, from)), stay = b => this.rules && b?.rule?.people ? this.rules.walking(b.rule, this.week) / max(1e-6, this.rules.walking(b.rule, week)) : walk; { for (const p of this.folk) if (!p.with && random() > stay(p.b)) p.spare = true; this.folk = this.folk.filter(p => !(p.with || p).spare); }
  }
  /** Would nobody notice someone who comes or goes here? Beyond `r` metres, behind houses, or behind the camera's back. */
  unseen(px, py, r) { const [x, y] = this.at, d = hypot(px - x, py - y); if (d > r || !!this.hid && d > 70 && d < 260 && this.hid(px, py)) return true; const w = this.view; if (!w || d < 45) return false; const along = (px - x) * w[0] + (py - y) * w[1]; return abs((py - y) * w[0] - (px - x) * w[1]) < 45 && (along < -45 || along > 240); }
  /** People wander: some streets gather more than belong there, and since there may be only so many altogether, the others drained (Times Square lost half in five minutes). Those too many leave where nobody sees it, and fill() puts others where some are missing. */
  spread(all) {
    const n = new Map(), stroll = line(STROLL, this.hour), [x, y] = this.at; for (const b of all) { b.near = 0; if (hypot(b.x - x, b.y - y) - b.r < this.walk) for (let k = 0; k < 6; k++) { b.path.at((k + .5) / 6 * b.path.len, A); if (hypot(A.x - x, A.y - y) < this.walk) b.near += 1 / 6; } }
    for (const p of this.folk) if (p.b) n.set(p.b, (n.get(p.b) || 0) + 1); const over = new Map(); for (const [b, have] of n) { const want = b.near ? (this.wanted(b, 1, stroll) + this.wanted(b, -1, stroll)) * this.share * b.near : 0; if (have > want * 1.12 + 1.5) over.set(b, have - want * 1.06 - 1); }
    let left = 14; if (over.size) { for (const p of this.folk) { if (left < 1) break; if (p.with || p.mode === 'still' || p.mode === 'idle' || p.square || !(over.get(p.b) > 0) || !this.unseen(p.x, p.y, this.walk - 20)) continue; p.spare = true; const k = 1 + (p.mates?.length || 0); over.set(p.b, over.get(p.b) - k); left -= k; } if (left < 14) this.folk = this.folk.filter(p => !(p.with || p).spare); }
  }
  /** Put as many on a street as belong there: everywhere when it has just come into reach, else only where nobody sees them come: at the rim, 70 to 260 m from the camera where `hid(x, y)` says that houses stand in between (city.js sets it), and on the street the camera looks along (`view`, from life.js) behind its back and more than 240 m ahead, where a car is a few dots.
   *  Without the second, cars joined 400 m away only, many were lost at dead ends on their way in, and the streets round the camera drained to a third of what they should hold (tools/life/near.mjs counts it). */
  fill(b, all, had = !all) {
    const [x, y] = this.at, h = this.hour, room = this.most[0] * (this.small ? 1 + .3 * this.high : 1), drive = line(DRIVE, h), stroll = line(STROLL, h), unseen = (px, py, r) => all || this.unseen(px, py, r);
    if (this.reach) for (let i = 0; i < b.lanes.length && this.cars.length < room; i++) {
      const [, dir, sort, guest] = b.lanes[i]; if (guest || b.shut === 1 && sort !== BIKES) continue; const known = sort === BIKES || sort === COACH ? null : this.counted(b, h), per = sort === BIKES ? .0035 + .008 * b.busy : sort === COACH ? b.town ? .0045 : .0022 : known ?? (b.main ? .007 + .014 * b.busy : .003 + .011 * b.busy), want = b.path.len * per * (b.shut && sort !== BIKES ? QUIET : 1) * (sort === BIKES ? .35 + .65 * stroll : sort === COACH ? drive : known !== null ? 1 : drive * (1 + (b.main ? all ? 2.2 : 1 : .7) * this.high)); if (sort === BIKES && !b.lane[i] && b.lanes.length > 6) continue;
      const l = this.lane(b, i); let n = floor(want + random()) - l.list.length; if (!all && (n < 1 || random() > .35)) continue; if (!all) n = 1;
      for (; n > 0 && this.cars.length < room; n--) { const kind = sort === BIKES ? BIKE : sort === COACH ? BUS : this.pick(b, l), size = BUILD[kind][0], s = all ? size * .5 + random() * max(0, l.len - size * .5) : size; l.at(s, A); if (!unseen(A.x, A.y, this.reach - 45) || had && sort === CAR && this.over && this.over[min(5, floor(hypot(A.x - x, A.y - y) / 100))] > 0 || l.list.some(v => s - size - 2 < v.s && v.s - v.long - 2 < s)) continue; this.start(kind, l, s, b); if (this.over && had && sort === CAR) this.over[min(5, floor(hypot(A.x - x, A.y - y) / 100))]++; }
    }
    if (this.walk && hypot(b.x - x, b.y - y) - b.r < this.walk) for (const side of [1, -1]) {
      const want = this.wanted(b, side, stroll) * this.share * (all ? 1 : b.near ?? 1); if (!want) continue; let have = 0, still = 0; if (had) for (const p of this.folk) if (p.b === b && p.side === side) { have++; if (p.mode === 'still') still++; }
      let n = floor(want + random()) - have; if (!all) n = min(n, 3); for (; n > 0 && this.folk.length < this.most[1] * .8; n--) { const s = random() * b.path.len; this.curb(b, side).at(s, A); const d = hypot(A.x - x, A.y - y); if (d < this.walk && (all || unseen(A.x, A.y, this.walk - 28))) { const was = this.folk.length; this.enter(b, side, s, !all && still > want * .12); if (b.rule?.people) n -= max(0, this.folk.length - was - 1); } }
    }
  }
  /** Cars on a metre of lane at this hour, by the traffic counts: flow over speed, worked out by tools/life/far.mjs for main streets and the others in each patch of 200 m. Null where nothing is known: outside the city and on phones. */
  counted(b, h) {
    if (b.many === undefined) { b.many = null; const i = floor(b.x / CELL), j = floor(b.y / CELL), k = i + '_' + j, all = this.streets.counts; if (!all) { b.many = undefined; return null; } const c = (this.tally ||= new Map()); if (!c.has(k)) c.set(k, all[k] ? Uint8Array.from(atob(all[k]), q => q.charCodeAt(0)) : null); const l = c.get(k); if (l) { const u = floor((b.x - i * CELL) / 200), v = floor((b.y - j * CELL) / 200), n = l[24 + (u * 10 + v) * 2 + (b.main ? 0 : 1)]; if (n) b.many = [n / 4000, l]; } }
    if (!b.many) return null; const q = (h + 23.5) % 24, u = floor(q), [n, l] = b.many; return n * (l[u] + (l[(u + 1) % 24] - l[u]) * (q - u)) / 128;
  }
  /** Do buses run here? Yes on a street with a stop of the city's list, and on the blocks before and after it. Only computers have that list, and only for the city: elsewhere any wide street will do. */
  served(b) { if (b.served === undefined) { const c = b.path.at(b.path.len / 2, {}), i = floor(b.x / CELL), j = floor(b.y / CELL), l = this.streets.stops?.[i + '_' + j]; if (!l) return b.served = b.main; b.served = false; for (let q = 0; q < l.length && !b.served; q += 2) { const dx = i * CELL + l[q] / 10 - b.x, dy = j * CELL + l[q + 1] / 10 - b.y; b.served = abs(dx * c.ux + dy * c.uy) < b.r + 140 && abs(dy * c.ux - dx * c.uy) < b.wide / 2 + 7; } } return b.served; }
  pick(b, l) { const r = random(), h = this.hour; if (this.streets.stops ? this.served(b) && !this.beside(l)[1] && r < min(.16, .05 * b.lanes.filter(q => q[1] === l.dir && q[2] !== BIKES).length) * min(1.3, at(COACHES, h) / .022) : b.main && r < (b.town ? .045 : .03)) return BUS; if (r > (b.town ? .98 : .985)) return MOPED;
    const cab = cabs(b, h, this.rules), truck = trucks(b, h, this.rules), van = truck + .10 * drive(h), q = random(); if (q < van) return q < truck ? TRUCK : VAN; const p = random(); return p < cab ? TAXI : p < cab + (1 - cab) * (b.town ? .38 : .48) ? SEDAN : SUV; }

  // --- cars, buses and bikes ---
  start(kind, l, s, b) {
    let [long, base, back, front, pull] = BUILD[kind]; let seed = floor(random() * 256), car = kind === BIKE ? null : make(kind, seed, false, this.small); const h = this.hour; while (car?.name === 'school' && !(h > 6.5 && h < 9 || h > 13.5 && h < 16.5)) car = make(kind, seed = floor(random() * 256), false, this.small); const green = this.rules && b.rule ? random() < b.rule.green : b.town && b.x * sin(.5103) + b.y * cos(.5103) < 5300 ? false : null; while (kind === TAXI && green !== null && car.rgb[1] > car.rgb[0] !== green) car = make(kind, seed = floor(random() * 256), false, this.small); if (car) { const [a, b] = MODELS[car.name].axles; long = car.size[0]; base = b - a; back = -a; front = long / 2 - b; }
    const v = { kind, car, long, base, back, front, pull, l, s, v: l.fast * .5, d: random() * 50, trail: [], seed, bold: .85 + random() * .3, brake: 0, was: 0, wait: 0, lost: 0, h: null, look: null, sign: 0, slip: 0, tail: 0, room: 1.5 + random() * 1.3 }; if (kind === BIKE) { v.bold *= random() < .4 ? .62 : .5; v.look = someone(this.month, this.hour, 'ride'); }
    v.route = 1 + floor(random() * 126); v.town = b.town; l.list.push(v); l.list.sort((a, c) => c.s - a.s); this.cars.push(v); this.choose(v); this.place(v); v.h = [v.now, v.now, v.now, v.now].map(q => [...q]);
  }
  leave(v) { const i = v.l.list.indexOf(v); if (i >= 0) v.l.list.splice(i, 1); this.crossing.delete(v); for (const l of [v.l, ...v.trail]) if (l.last === v) l.last = null; }
  /** Decide where to go at the end of this lane. */
  choose(v) {
    const l = v.l; if (l.curve) { v.next = l.into; return; } let ways = this.onward(l.to); if (v.kind !== BIKE && ways.some(o => o?.b.shut === 1)) { const open = ways.map(o => o?.b.shut === 1 ? null : o); if (open.some(Boolean)) ways = open; } const sort = v.kind === BIKE ? BIKES : v.kind === BUS ? BUS : CAR, mates = l.b.lanes.filter(q => q[1] === l.dir && q[2] !== BIKES).map(q => q[0] * l.dir), most = max(...mates), least = min(...mates), may = [];
    if (ways[0]) may.push([0, v.kind === BUS ? 9 : 4]); if (ways[1] && l.off > most - .5 || sort === BIKES && ways[1]) may.push([1, 1]); if (ways[2] && (l.off < least + .5 || sort === BIKES)) may.push([2, l.sort === COACH && sort === CAR ? 9 : 1]);
    if (!may.length) for (const k of [2, 1]) if (ways[k]) may.push([k, 1]); if (!may.length) { v.next = null; return; } if (may.length > 1) for (const m of may) { const o = ways[m[0]]; if (!this.onward(o.b.end[1 - o.e]).some(Boolean)) m[1] *= .04; } if (sort === BIKES) for (const m of may) { const o = ways[m[0]]; if (o.b.lanes.some(q => q[2] === BIKES && !q[3] && q[1] === (o.e ? -1 : 1))) m[1] *= 5; } else if (v.kind === TRUCK && this.rules) { for (const m of may) if (ways[m[0]].b.rule && !ways[m[0]].b.rule.route) m[1] *= .15; } else if (sort === BUS && this.streets.stops) for (const m of may) if (!this.served(ways[m[0]].b)) m[1] *= .05; if (sort !== BIKES) for (const m of may) if (ways[m[0]].b.shut === 2) m[1] *= .2; let r = random() * may.reduce((n, m) => n + m[1], 0), way = may[0][0]; for (const [k, w] of may) if ((r -= w) <= 0) { way = k; break; }
    const to = this.leaving(ways[way], sort); if (!to.length) { v.next = null; return; } const same = way === 0 ? this.ahead(v, l, to) : this.turn(v, way === 1 ? [...to].reverse() : to); v.next = this.curve(l, same, way);
  }
  /** Round the corner into the nearest lane, or the one beside it if that has clearly more room. */
  turn(v, to) { return v.car && v.kind !== BUS && to.length > 1 && to[1].sort === CAR && !to[1].b.lanes.some(q => q[1] === -to[1].dir) && to[1].list.length + 1.5 < to[0].list.length ? to[1] : to[0]; }
  /** Straight on: into the lane right ahead. Where the street has more lanes there, those that lie nearest to this one are open too, and the emptiest is taken: without that the traffic of Seventh Avenue left Times Square in single file, because a piece before it is narrow. */
  ahead(v, l, to) {
    const p = l.at(l.len, {}), left = q => (q.y - p.y) * p.ux - (q.x - p.x) * p.uy, off = to.map(q => left(q.at(0, B))); let k = 0; off.forEach((o, i) => { if (abs(o) < abs(off[k])) k = i; }); if (!v.car || v.kind === BUS || to.length < 2) return to[k];
    const mates = l.b.lanes.map((q, i) => q[1] === l.dir && q[2] === CAR && !q[3] ? this.lane(l.b, i) : null).filter(m => m && m !== l).map(m => left(m.at(m.len, B))); let best = to[k], least = 1e9; to.forEach((q, i) => { if (q.sort !== CAR || abs(off[i]) > 7.5 || i !== k && mates.some(m => abs(off[i] - m) < abs(off[i]))) return; const n = q.list.length + abs(off[i]) * .06 + random() * .9; if (n < least) { least = n; best = q; } }); return best;
  }
  /** Where it is now: the back axle follows the front one along the way it came. */
  place(v) {
    const on = (s, to) => { let l = v.l, k = 0; while (s < 0 && v.trail[k]) { l = v.trail[k++]; s += l.len; } return l.at(s, to); }; on(v.s - v.front, A); on(v.s - v.front - v.base, B); if (v.slip || v.tail) { A.x -= A.uy * v.slip; A.y += A.ux * v.slip; B.x -= B.uy * v.tail; B.y += B.ux * v.tail; } const dx = A.x - B.x, dy = A.y - B.y, d = hypot(dx, dy) || 1, turn = atan2(dy, dx); v.x = B.x + dx / d * v.back; v.y = B.y + dy / d * v.back;
    v.turn = v.turn === undefined ? turn : v.turn + near2(turn, v.turn); v.now = [v.x, v.y, v.turn, v.d];
  }
  drive() {
    for (let half = 0; half < 2; half++) for (const v of this.cars) this.go(v, STEP / 2);
    for (const v of this.cars) if (v.car) { const l = v.l, way = l.curve ? l.way : v.next && l.len - v.s < 34 ? v.next.way : 0; v.sign = v.halt && v.halt.at - v.s < 25 ? 3 : v.swing > this.clock ? v.sway : way; if (v.swing && v.swing < this.clock) v.swing = 0; }
    for (const v of this.cars) { v.was = v.brake; v.brake = v.pushed < -.9 || v.v < .15 && v.kind !== BIKE ? 1 : 0; this.place(v); v.h.shift(); v.h.push(v.now); if (!v.next && v.l.len - v.s < 6) v.lost += STEP; else if (v.v > .3) v.idle = 0; else { v.idle = (v.idle || 0) + STEP; if (v.idle > 75 && (v.l.curve || v.idle > 150)) v.lost += STEP; } }   // whoever is stuck for good fades away
  }
  /** The lanes beside this one that run the same way: [to the left, to the right], or none. */
  beside(l) { if (l.next) return l.next; const own = l.b.lanes.map(([off, dir, sort], i) => [off * dir, dir, sort, i]).filter(q => q[1] === l.dir && q[2] !== BIKES), near = s => own.filter(q => (q[0] - l.off) * s > .5).sort((a, c) => (a[0] - c[0]) * s)[0]; return l.next = [1, -1].map(s => { const q = near(s); return q && abs(q[0] - l.off) < 5 ? this.lane(l.b, q[3]) : null; }); }
  /** Where a bus in this lane stops: its front just before the first bus stop on the sidewalk to its right, if the lane runs along the curb; else 0. The stops are the real ones (tools/streets/stops.mjs), which bus is whose line's is not known. Phones have no list of them: there it is some metres past the first shelter of things.js. */
  shelter(l) {
    if (l.stop !== undefined) return l.stop; l.stop = 0; if (this.beside(l)[1]) return 0; const b = l.b, i = floor(b.x / CELL), j = floor(b.y / CELL), o = this.streets.stops?.[i + '_' + j];
    if (o) { let best = 1e9; for (let q = 0; q < o.length; q += 2) { const x = i * CELL + o[q] / 10, y = j * CELL + o[q + 1] / 10; if (hypot(x - b.x, y - b.y) > b.r + 12) continue; const [s, off] = l.find(x, y); if (off < -1.5 && off > -9 && s > 17 && s < best) best = s; } return l.stop = best < 1e9 ? min(best - .3, l.len - 1.2) : 0; }
    const c = this.things.cells.get(i + '_' + j); if (!c?.start) { l.stop = undefined; return 0; }
    const lo = v => max(0, floor(v / 100)), hi = v => min(19, floor(v / 100)), X = b.x - i * CELL, Y = b.y - j * CELL, r = b.r + 25; let best = 1e9; for (let u = lo(X - r); u <= hi(X + r); u++) for (let v = lo(Y - r); v <= hi(Y + r); v++) for (let k = c.start[u * 20 + v]; k < c.start[u * 20 + v + 1]; k++) {
      if (c.kind[k] !== 5) continue; const x = i * CELL + c.spot[k * 3], y = j * CELL - c.spot[k * 3 + 1], [s] = l.find(x, y); l.at(s, B); const right = (x - B.x) * B.uy - (y - B.y) * B.ux; if (right > 1.5 && right < 9 && s > 16 && s + 7 < l.len - 8 && s < best) best = s; }
    return l.stop = best < 1e9 ? best + 7 : 0;
  }
  /** Taxis and vans now and then stop beside the parked cars with all blinkers on, where others can get past: only at the edge of a street with a second lane. Decided when they turn into it. */
  pause(v) {
    if (v.kind === BUS) { const at = this.shelter(v.l); if (at > v.s + 15 && random() < .85) { const curb = v.l.b.wide / 2 + v.l.off; v.halt = { at, for: 11 + random() * 14, side: this.streets.stops && curb < 5 ? -max(.05, curb - 1.7) : -.35, near: 15 }; } return; }
    const l = v.l, far = max(26, v.long + 14), share = v.kind === TAXI ? .07 : v.kind === VAN || v.kind === TRUCK ? .10 : 0; if (random() > share || v.car.name === 'school' || l.len < far + 20) return; const [left, right] = this.beside(l); if (!left === !right || l.list.some(o => o.halt)) return;
    v.halt = { at: far + random() * (l.len - 18 - far), for: v.kind === TAXI ? 9 + random() * 14 : 35 + random() * 60, side: (left ? -1 : 1) * .55 };
  }
  /** Go round whoever has stopped ahead, if there is room in the next lane. */
  pass(v) {
    const l = v.l; for (const [k, m] of this.beside(l).entries()) {
      if (!m || m.b !== l.b) continue; l.at(v.s, A); const [s, off] = m.find(A.x, A.y); if (s < v.long + 7 || m.len - s < 14 || m.list.some(o => o.halt && o.s > s - 5 && o.s < s + 45 || o.s - o.long < s + 8 + v.v * .8 && o.s > s - v.long - 3 - max(0, o.v - v.v * .6) * 2.2)) continue;
      l.list.splice(l.list.indexOf(v), 1); v.l = m; v.left = l; v.shift = v.s - s; l.leaver = v; v.s = s; v.slip = v.tail = off; m.list.push(v); m.list.sort((a, c) => c.s - a.s); v.sway = k ? 2 : 1; v.swing = this.clock + 3; this.choose(v); return true;
    } return false;
  }
  go(v, dt) {
    const l = v.l, i = l.list.indexOf(v), left = l.len - v.s; let gap = 1e3, speed = 0, stop = 1e3;   // `gap` to the one in front, who goes at `speed`; `stop`: metres to where it must halt
    let least = v.kind === BIKE ? .8 : v.room; if (i > 0) { const o = l.list[i - 1]; gap = o.s - o.long - v.s; speed = o.v; if (o.halt && o.v < 4 && v.kind !== BIKE) { if (gap < 34 && gap > 6 && v.s > v.long + 7 && !v.halt && this.pass(v)) return this.go(v, dt); least = 9; } }
    else { const o = l.last; if (o && o !== v && o.trail.includes(l)) { const over = o.trail[0] === l ? o.s : o.s + o.trail[0].len; if (over < o.long) { gap = left + over - o.long; speed = o.v; } } let n = v.next, more = left; for (let k = 0; n && k < 2 && more < 45; k++) { const o = n.list.at(-1); if (o) { const g = more + o.s - o.long; if (g < gap) { gap = g; speed = o.v; } break; } more += n.len; n = n.into; } }
    const g = l.leaver; if (g) { if (g.left !== l || abs(g.tail) < .9 || !g.l.list.includes(g)) l.leaver = null; else if (g !== v && g.s + g.shift > v.s) { const to = max(.3, g.s + g.shift - g.long - v.s); if (to < gap) { gap = to; speed = g.v; } } }   // who is changing lanes is still in the way here
    let top = l.fast * v.bold; if (v.next && v.next.fast < top) top = min(top, sqrt(v.next.fast ** 2 + 3.2 * max(0, left))); if (!v.next) stop = left; if (v.halt) { stop = v.halt.at - v.s; if (v.v < .1 && stop < 1) { v.halt.for -= dt; if (v.halt.for < 0) v.halt = null; } }
    if (!l.curve && v.next && left < max(14, v.v * v.v / 3 + 6)) { if (!this.clear(v, left, dt)) stop = left - .2; }
    else if (l.curve && l.way) { const o = l.into, e = o.dir > 0 ? 0 : 1, at = l.len - 6.4 - v.s; if (at > 0 && o.b.walkers[e]) stop = at; }   // people on the crosswalk it turns into
    if (l.curve) for (const o of this.crossing) {   // others on the same crossing: follow who goes to the same lane, and stop short of who is in the way
      if (o === v || o.l === l || !o.l.curve || abs(o.x - v.x) + abs(o.y - v.y) > 45) continue; if (o.l.into === l.into) { const g = left - (o.l.len - o.s) - o.long; if (o.l.len - o.s < left && g < gap && (g > -1 || o.l.from !== l.from)) { gap = max(g, .3); speed = o.v; } continue; }
      if (o.l.from === l.from) continue; const mine = this.meets(o.l, l), theirs = this.meets(l, o.l); if (mine > v.s + .5 && theirs < o.s + 1.5 && theirs > o.s - o.long - 1.5) stop = min(stop, max(0, mine - 2.4 - v.s));
    }
    const want = (g, to, least) => { const s = least + max(0, v.v * 1.05 + v.v * (v.v - to) / (2 * sqrt(v.pull * 2.4))); return (s / max(g, .15)) ** 2; }; let a = v.pull * (1 - (v.v / top) ** 4 - max(gap < 900 ? want(gap, speed, least) : 0, stop < 900 ? want(stop + .6, 0, .6) : 0)); a = max(-6.5, min(v.pull, a)); v.pushed = v.pushed === undefined ? a : v.pushed * .4 + a * .6;
    let go = max(0, min(v.v + a * dt, 16)); const step = max(0, min((v.v + go) / 2 * dt, min(gap - .35, stop + .3))); if (step < (v.v + go) / 2 * dt - .02) go = min(go, step / dt); v.v = go; v.s += step; v.d += step; const aside = v.halt && !(v.halt.at - v.s > v.halt.near) ? v.halt.side : 0; if (v.slip !== aside || v.tail !== v.slip) { const d = aside - v.slip; v.slip += Math.sign(d) * min(abs(d), step * min(.40, .06 + abs(d) * .4)); v.tail += (v.slip - v.tail) * min(1, step / v.base); if (abs(v.tail - v.slip) < .004) v.tail = v.slip; }
    if (v.s >= l.len && v.next) { l.list.splice(l.list.indexOf(v), 1); l.last = v; v.s -= l.len; v.trail.unshift(l); v.trail.length = min(3, v.trail.length); v.l = v.next; v.l.list.push(v); if (v.l.curve) this.crossing.add(v); else this.crossing.delete(v); v.wait = v.held = 0; v.halt = v.left = null; this.choose(v); if (v.car && !v.l.curve) this.pause(v); }
  }
  /** May it cross the stop line, `left` metres ahead? */
  clear(v, left, dt) {
    const l = v.l, q = l.to, t = this.since(q), c = v.next, b = l.b, tired = v.held || 0; if (t !== null) { if (t > 31) return false; if (t > 28 && left > v.v * v.v / 5) return false; if (t < .7) return false; } else if (b.halt[q.e]) { if (left > 1.6) return false; if (v.v < .4) v.wait += dt; if (v.wait < 1) return false; }
    if (v.v < .2) v.held = tired + dt; if (b.walkers[q.e]) return false; if (left > 9 && t !== null && c.way === 0) return true;
    if (tired < 40) for (const o of this.crossing) if (o !== v && o.l.curve && o.l.from !== l && abs(o.x - v.x) + abs(o.y - v.y) < 80) { const at = this.meets(c, o.l); if (at >= 0 && o.s - o.long < at + 1.6) return false; }
    const last = c.into.list.at(-1); let space = last ? last.s - last.long + last.v * 2.5 : c.into.len > v.long + 3 ? c.into.len + 9 : this.jammed(c.into) ? 0 : 99; for (const o of this.crossing) if (o !== v && o.l.into === c.into) space -= o.long + 2 - (last ? 0 : o.v * 1.5); if (space < v.long + 2.2) return false;   // don't block the crossing
    if (tired < 15 && (t === null || c.way === 1)) for (const o of this.meeting(q)) { const s = this.since(o); if (s !== null ? s > 29 : o.b.halt[o.e]) continue; if (t !== null && o.ux * q.ux + o.uy * q.uy > -.6) continue; for (const m of o.b.lane) if (m && m.to === o && m.sort !== BIKES) { const w = m.list[0]; if (w && w.v > 1.2 && (m.len - w.s) / w.v < 3.6 && w.next && this.meets(c, w.next) >= 0) return false; } }
    return true;
  }

  /** Does someone who has left this short lane still stand right behind it? */
  jammed(l) { return !!l.last && l.last.v < 2 && l.last.trail[0] === l && l.last.s < l.last.long + 3; }

  // --- people ---
  curb(b, side) { return b.curb[side] ||= new Path(beside(b.p, side * b.wide / 2)); }
  /** Things on the sidewalk that people walk around: how far along the curb they begin and end, and how far from it. */
  round(b, side) {
    const own = b.clutter[side]; if (own) return own; const i = floor(b.x / CELL), j = floor(b.y / CELL), c = this.things.cells.get(i + '_' + j); if (!c?.start) return []; const out = b.clutter[side] = [], path = this.curb(b, side), room = b.room[side > 0 ? 0 : 1];
    const lo = v => max(0, floor(v / 100)), hi = v => min(19, floor(v / 100)), X = b.x - i * CELL, Y = b.y - j * CELL, r = b.r + 25; for (let u = lo(X - r); u <= hi(X + r); u++) for (let v = lo(Y - r); v <= hi(Y + r); v++) for (let k = c.start[u * 20 + v]; k < c.start[u * 20 + v + 1]; k++) {
      const size = SIZES[c.kind[k]]; if (!size) continue; let x = i * CELL + c.spot[k * 3], y = j * CELL - c.spot[k * 3 + 1]; if (c.kind[k] === 14) { x -= cos(c.spot[k * 3 + 2]) * 2.3; y -= sin(c.spot[k * 3 + 2]) * 2.3; }
      const [s, off] = path.find(x, y), lat = off * side; if (lat > 0 && lat < room + .5 && s > 0 && s < path.len) { out.push([s - size[0], s + size[0], lat + size[1]]); if (c.kind[k] === 14) out.gates = (out.gates || 0) + 1; } } return out;
  }
  /** How many metres of sidewalk there really are beside the curb, s metres along it: the least of the measurements around (life-ways.js took one every two metres). `room` is only what most of the street has, and a house that stands forward would have people walk through its wall. */
  width(b, side, s) { const e = b.edge?.[side > 0 ? 0 : 1]; if (!e) return b.room[side > 0 ? 0 : 1]; const k = max(0, min(e.length - 1, Math.round(s / EVERY))); return min(e[max(0, k - 1)], e[k], e[min(e.length - 1, k + 1)]) / 10; }
  /** The nearest and furthest from the curb that people walk. */
  band(b, side) { const room = b.room[side > 0 ? 0 : 1]; return room > 4.2 ? [2.0, min(room - .7, 7)] : [min(1.5, room * .5), max(room - .55, room * .55)]; }
  /** The same for someone who walks: on an open street some take the road, clear of the parked cars. */
  span(p) { return p.road ? [-p.b.wide / 2 + .2, -2.7] : this.band(p.b, p.side); }
  enter(b, side, s, on = false) {
    if (this.strolls(b) && random() < ROAD) return on ? this.walks(b, side, s, true, on) : this.play(b, side, s); this.walks(b, side, s, false, on);
  }
  /** On the road of an open street: most walk, some stand together. */
  play(b, side, s) {
    if (random() > .22) return this.walks(b, side, s, true); const [lo, hi] = this.span({ road: true, b, side }), lat = lo + (hi - lo) * random(), was = this.folk.length; this.curb(b, side).at(max(4, min(b.path.len - 4, s)), A);
    this.circle(A.x - A.uy * side * lat, A.y + A.ux * side * lat, 2 + floor(random() ** 2 * 3), b, side); for (let k = was; k < this.folk.length; k++) this.folk[k].road = true;
  }
  walks(b, side, s, road, on) {
    const [lo, hi] = this.span({ road, b, side }), day = this.hour > 7 && this.hour < 21, r = random(); if (!road && !on && r < .05 + .05 * b.busy) return this.rest(b, side, s, lo, hi); const dir = random() < .5 ? 1 : -1, right = dir * side < 0 ? 0 : 1, wide = hi - lo > 1.6;
    const look = someone(this.month, this.hour, 'walk', wide), p = { b, side, dir, s, road, own: lo + (hi - lo) * min(1, random() * .72 + .28 * (right ? 0 : 1)), v: look.pace, pace: look.pace, legs: [], d: random() * 20, look, nudge: 0, up: 0, mode: 'walk', lost: 0 };
    p.lat = p.own; this.folk.push(p); this.stand(p); this.begin(p); if (!wide || ['push', 'lead', 'brisk'].includes(look.walk) || this.folk.length > this.most[1] - 2) return;
    // Some walk in pairs or threes, some with a child.
    const child = day && random() < .05, many = child || random() < .25 ? hi - lo > 2.4 && random() < .14 ? 2 : 1 : 0, first = random() < .5 ? -1 : 1; if (child) p.pace = min(p.pace, 1.12);
    for (let i = 0; i < many; i++) { const o = { with: p, look: someone(this.month, this.hour, child && !i ? 'child' : 'pair'), b, side, d: p.d + random(), lost: 0, gap: (i ? -first : first) * (child && !i ? .50 : .62 + random() * .12), back: (random() - .5) * .3, up: 0, mode: p.mode, turn: p.turn }; (p.mates ||= []).push(o.gap); this.folk.push(o); this.follow(o); this.begin(o); }
  }
  begin(p) { p.h = [0, 0, 0, 0].map(() => [...p.now]); p.ups = [0, 0, 0, 0].map(() => p.up); }
  /** Someone who stays where they are; `up` above the ground. */
  stay(x, y, turn, look, up = 0, b = null, side = 0, apart = .5) { if (this.folk.length >= this.most[1]) return null; if (apart) for (const o of this.folk) if (o.v === 0 && abs(o.x - x) < apart && abs(o.y - y) < apart && hypot(o.x - x, o.y - y) < apart) return null; const p = { x, y, turn, look, up, b, side, ux: cos(turn), uy: sin(turn), v: 0, moved: 0, d: random() * 20, lost: 0, mode: 'still', now: [x, y, turn, 0] }; this.begin(p); this.folk.push(p); return p; }
  /** A few who stand together and talk, round (x, y). */
  circle(x, y, many, b, side) { for (const o of this.folk) if (o.v === 0 && hypot(o.x - x, o.y - y) < 1.7) return; const r = many < 3 ? .50 : .34 + many * .14, from = random() * 6.3; for (let i = 0; i < many; i++) { const a = from + (i + (random() - .5) * .25) / many * 2 * PI, q = r * (.92 + random() * .2); this.stay(x + cos(a) * q, y + sin(a) * q, a + PI + (random() - .5) * .5, someone(this.month, this.hour, 'talk'), 0, b, side, 0); } }
  /** Someone at the wall or the curb, mostly with a phone, or a group. */
  rest(b, side, s, lo, hi) {
    const path = this.curb(b, side), wall = random() < .68, group = hi - lo > 2.2 && random() < .42; s = max(3, min(path.len - 3, s)); let lat = group ? wall ? hi - .35 : lo - .25 : wall ? hi + .18 : lo - .7; if (!wall && lat < .75) lat = .75; for (const [a, c, out] of this.round(b, side)) if (s > a - .8 && s < c + .8 && lat < out + .5) lat = out + .55; if (lat > hi + .4) return; const free = min(this.width(b, side, s - 1), this.width(b, side, s + 1)) - (group ? 1.15 : .34); if (lat > free) { if (free < (group ? 1.3 : .6)) return; lat = free; }
    path.at(s, A); const x = A.x - A.uy * side * lat, y = A.y + A.ux * side * lat, out = atan2(-A.ux * side, A.uy * side); if (group) this.circle(x, y, 2 + floor(random() ** 2 * 3), b, side); else this.stay(x, y, out + (random() < .75 ? (random() - .5) * .8 : (random() - .5) * 4), someone(this.month, this.hour, 'stand'), 0, b, side);
  }
  /** Is this the sidewalk of a street close by, clear of what stands there? */
  open(x, y) { for (const b of this.active) { if (hypot(b.x - x, b.y - y) > b.r + 14) continue; for (const side of [1, -1]) { const path = this.curb(b, side), [s, off] = path.find(x, y), lat = off * side; if (s > .5 && s < path.len - .5 && lat > .6 && lat < min(b.room[side > 0 ? 0 : 1], this.width(b, side, s)) - .3) return !this.round(b, side).some(([a, c, out]) => s > a - .3 && s < c + .3 && lat < out + .2); } } return false; }
  /** People on benches and stoops, round the subway stairs and in the squares without cars: patch by patch of 100 m, once each as it comes near. */
  settle(x, y, all) {
    const reach = this.walk + 20, stroll = line(STROLL, this.hour), cold = this.month < 3 || this.month > 9 ? .42 : 1, dark = this.hour > 21 || this.hour < 7 ? .4 : 1; if (this.walk <= 0) return;
    for (const q of this.queues.values()) {   // a line at a door: for coffee in the morning, for lunch and supper; short at other hours
      const d = hypot(q.x - x, q.y - y); if (q.live) { if (d > reach + 60) q.live = false; continue; } if (d > reach) continue; q.live = true; const h = this.hour, rush = q.kind === 'cafe' ? h > 7 && h < 10.5 ? 1 : h > 14 && h < 16.5 ? .6 : h > 6 && h < 19 ? .3 : 0 : h > 11.5 && h < 14 ? 1 : h > 18 && h < 20.5 ? .85 : h > 10 && h < 23 ? .25 : 0;
      for (let i = 0, n = floor(rush * (2 + q.seed * 3.6) + random() * .8); i < n && this.folk.length < this.most[1] - 8; i++) { const s = i * .66 + (random() - .5) * .16, t = (random() - .5) * .22; this.stay(q.x + q.dx * s - q.dy * t, q.y + q.dy * s + q.dx * t, atan2(-q.dy, -q.dx) + (random() - .5) * .6, someone(this.month, this.hour, 'stand'), 0, null, 0, .42); }
    }
    for (const key of this.set) { const [, u, v] = key.split(' '); if (hypot(u * 100 + 50 - x, v * 100 + 50 - y) > reach + 150) this.set.delete(key); }
    for (let u = floor((x - reach) / 100); u <= floor((x + reach) / 100); u++) for (let v = floor((y - reach) / 100); v <= floor((y + reach) / 100); v++) {
      const cx = u * 100 + 50, cy = v * 100 + 50, i = floor(cx / CELL), j = floor(cy / CELL), at = (u - i * 20) * 20 + v - j * 20, hot = busy(cx, cy), X = i * CELL, Y = j * CELL; if (hypot(cx - x, cy - y) > reach + 70) continue;
      const once = (name, cell) => { const key = name + ' ' + u + ' ' + v; if (!cell || this.set.has(key)) return false; this.set.add(key); return true; }, sit = (px, py, turn, up) => { const look = someone(this.month, this.hour, 'sit'); this.stay(px, py, turn, look, up - .46 * look.tall, null, 0, 0).seat = up - .46 * look.tall; }, full = () => this.folk.length > this.most[1] - 8;
      const benches = (c, kind, share) => { for (let k = c.start[at]; k < c.start[at + 1] && !full(); k++) if (c.kind[k] === kind) { const px = X + c.spot[k * 3], py = Y - c.spot[k * 3 + 1], a = c.spot[k * 3 + 2]; for (const z of [-.66, 0, .66]) if (random() < share) { const w = z + (random() - .5) * .16; sit(px + sin(a) * w + cos(a) * .02, py - cos(a) * w + sin(a) * .02, a, .455); } } };
      const c = this.things.cells.get(i + '_' + j), l = this.lawns?.cells.get(i + '_' + j), f = this.fronts?.cells.get(i + '_' + j), g = this.streets.cells.get(i + '_' + j);
      if (once('bench', c?.start)) { benches(c, 7, stroll * cold * dark * (.10 + .55 * hot)); for (let k = c.start[at]; k < c.start[at + 1] && !full(); k++) if (c.kind[k] === 14) { const px = X + c.spot[k * 3], py = Y - c.spot[k * 3 + 1]; for (let n = floor(random() + stroll * (1 + 6 * hot)); n > 0; n--) { const a = random() * 6.3, r = 2.6 + random() * 2.6, qx = px + cos(a) * r, qy = py + sin(a) * r; if (this.open(qx, qy)) random() < .25 ? this.circle(qx, qy, 2) : this.stay(qx, qy, a + (random() - .5) * 2.5, someone(this.month, this.hour, 'stand')); } } }
      if (once('stop', this.streets.stops && this.streets.stops[i + '_' + j])) this.waiting(this.streets.stops[i + '_' + j], u - i * 20, v - j * 20, X, Y, stroll * (.5 + 3.2 * hot), full);
      if (once('park', l?.start)) benches(l, 0, stroll * cold * dark * (.08 + .5 * hot));
      if (once('stoop', f?.start && f.rows)) for (let k = f.start[at * 2]; k < f.start[at * 2 + 2] && !full(); k++) { const o = k * 10, r = f.rows; const tall = r[o] === 0 ? r[o + 6] : r[o] === 16 || r[o] === 17 ? 2.2 : 0; if (!tall || random() > .16 * stroll * cold * cold * dark * (.5 + hot)) continue; const deep = r[o + 5], a = r[o + 4], step = random() < .6 ? 1 : 2, run = (deep - .95) / 10, out = deep - run * (step + .75), z = (random() - .5) * .7, high = tall * (step + 1) / 11; for (const q of random() < .3 ? [-.33, .33] : [z]) sit(X + r[o + 1] + cos(a) * out + sin(a) * q, Y + r[o + 2] + sin(a) * out - cos(a) * q, a, high); }
      if (once('square', g?.ways)) {
        const cells = g.plaza ||= new Set(g.ways.plaza), own = []; const u0 = (u - i * 20) * 100, v0 = (v - j * 20) * 100; for (let a = Math.ceil(u0 / 3); a < (u0 + 100) / 3; a++) for (let b = Math.ceil(v0 / 3); b < (v0 + 100) / 3; b++) if (cells.has(a * SQUARE + b)) own.push([X + a * 3 + 1.5, Y + b * 3 + 1.5]);
        const free = ([px, py]) => { if (!c?.start) return true; for (let k = c.start[at]; k < c.start[at + 1]; k++) if (hypot(X + c.spot[k * 3] - px, Y - c.spot[k * 3 + 1] - py) < 1.3) return false; return true; }, places = own.filter(free); if (!places.length) continue; const want = places.length * 9 * stroll * (.004 + .045 * hot ** 1.3);
        for (let n = floor(want * .5 * cold + random()); n > 0 && !full(); n--) { const [px, py] = places[floor(random() * places.length)]; if (random() < .5) this.circle(px, py, 2 + floor(random() ** 2 * 3)); else this.stay(px, py, random() * 6.3, someone(this.month, this.hour, 'stand')); }
        for (let n = floor(want * .8 + random()); n > 0 && !full(); n--) { const [px, py] = places[floor(random() * places.length)], look = someone(this.month, this.hour), p = { look, b: null, side: 0, x: px, y: py, v: look.pace, pace: look.pace, d: random() * 20, nudge: 0, up: 0, lost: 0, legs: [], square: [cells, X, Y] }; this.wander(p); if (p.mode === 'still') continue; p.s = random() * p.long * .8; this.stand(p); this.begin(p); this.folk.push(p); }
      }
    }
  }
  /** People at the bus stops of a patch of 100 m: on the side the bus comes from, most look at the road, some along it. How many is made up. */
  waiting(list, u, v, X, Y, share, full) {
    for (let q = 0; q < list.length; q += 2) {
      if (floor(list[q] / 1000) !== u || floor(list[q + 1] / 1000) !== v) continue; const x = X + list[q] / 10, y = Y + list[q + 1] / 10; let best = null, near = 5; for (const b of this.active) if (hypot(b.x - x, b.y - y) < b.r + 14) for (const side of [1, -1]) { const path = this.curb(b, side), [s, off] = path.find(x, y); if (off * side > -.6 && off * side < near && s > 1 && s < path.len - .5) { near = off * side; best = [b, side, path, s]; } }
      if (!best) continue; const [b, side, path, s] = best, one = b.lanes.filter(l => l[2] !== BIKES), dir = one.every(l => l[1] === one[0]?.[1]) ? one[0]?.[1] || 1 : -side;
      for (let n = min(7, floor(share * (.5 + random() * 1.3) + random() * .7)); n > 0 && !full(); n--) { const at = s - dir * (.7 + random() * 5.5), lat = min(.85 + random() * 1.5, this.width(b, side, at) - .4); if (at < .5 || at > path.len - .5 || lat < .6) continue; path.at(at, A); const px = A.x - A.uy * side * lat, py = A.y + A.ux * side * lat; if (this.round(b, side).some(([a, c, out]) => at > a - .3 && at < c + .3 && lat < out + .2)) continue; this.stay(px, py, random() < .6 ? atan2(-A.ux * side, A.uy * side) + (random() - .5) : atan2(-A.uy * dir, -A.ux * dir) + (random() - .5) * .7, someone(this.month, this.hour, 'stand'), 0, b, side); }
    }
  }
  /** Cross a square: on to another place of it that can be reached in a straight line. */
  wander(p) {
    const [cells, X, Y] = p.square, on = (x, y) => cells.has(floor((x - X) / 3) * SQUARE + floor((y - Y) / 3)); let to = null; p.turn ??= random() * 6.3;
    for (let k = 0; k < 14 && !to; k++) { const a = p.turn + (random() - .5) * (k < 6 ? 1 : 6.3), far = 8 + random() * 26; let ok = true; for (let q = 1.5; q <= far && ok; q += 1.5) ok = on(p.x + cos(a) * q, p.y + sin(a) * q); if (ok) to = [p.x + cos(a) * far, p.y + sin(a) * far]; }
    if (!to) { p.mode = 'still'; p.v = p.moved = 0; p.now = [p.x, p.y, p.turn, p.d]; return; } p.leg = [p.x, p.y, ...to, 0]; p.long = hypot(to[0] - p.x, to[1] - p.y); p.s = 0; p.nudge = 0; p.mode = 'leg'; p.goal = ['wander'];
  }
  /** Work out where someone is from how far they have come. */
  stand(p) {
    let ux, uy; if (p.mode === 'leg') { const [x0, y0, x1, y1] = p.leg, l = p.long || 1; ux = (x1 - x0) / l; uy = (y1 - y0) / l; p.x = x0 + ux * p.s - uy * p.nudge; p.y = y0 + uy * p.s + ux * p.nudge; p.up = p.leg[4] ? -.15 * min(1, max(0, min(p.s - .6, l - .6 - p.s) / .9)) : 0; }
    else { const path = this.curb(p.b, p.side); path.at(p.s, A); ux = A.ux * (p.dir || 1); uy = A.uy * (p.dir || 1); p.x = A.x - A.uy * p.side * p.lat; p.y = A.y + A.ux * p.side * p.lat; if (p.mode === 'idle') { const a = atan2(-A.ux * p.side, A.uy * p.side) + p.face; ux = cos(a); uy = sin(a); } }
    const turn = p.v > .12 || p.mode === 'idle' || p.turn === undefined || p.gate ? atan2(uy, ux) : p.turn; p.ux = ux; p.uy = uy; p.turn = p.turn === undefined ? turn : p.turn + max(-1.1, min(1.1, near2(turn, p.turn))); p.now = [p.x, p.y, p.turn, p.d];
  }
  follow(o) { const p = o.with, idle = p.mode === 'idle', a = p.turn, on = idle ? .35 : o.back; o.x = p.x - sin(a) * o.gap + cos(a) * on; o.y = p.y + cos(a) * o.gap + sin(a) * on; o.up = p.up; const turn = idle ? atan2(p.y - o.y, p.x - o.x) : a; o.turn += near2(turn, o.turn); o.d += p.moved || 0; o.b = p.b; o.side = p.side; o.now = [o.x, o.y, o.turn, o.d]; }
  /** The corner that one end of a sidewalk shares with that of the next street, without crossing a road: [end, side], or null. */
  corner(q, side) {
    const k = q.e * 2 + (side > 0 ? 1 : 0), b = q.b; if (b.corner[k] !== undefined) return b.corner[k]; const spot = (o, s) => { const l = this.curb(o.b, s); l.at(o.e ? l.len : 0, B); return [B.x - B.uy * s * 2.4, B.y + B.ux * s * 2.4, -B.uy * s, B.ux * s]; }, [x, y, nx, ny] = spot(q, side); let best = 26, got = null, on = 44, go = null;
    for (const o of this.around(q)) for (const s of [1, -1]) { if (o.b.room[s > 0 ? 0 : 1] < 1.7) continue; const [X, Y, mx, my] = spot(o, s), d = hypot(X - x, Y - y), f = (X - x) * q.ux + (Y - y) * q.uy; if (mx * q.ux + my * q.uy < -.5 && nx * o.ux + ny * o.uy < -.5 && d < best) { best = d; got = [o, s]; } if (mx * nx + my * ny > .85 && f > 0 && d < on && abs((X - x) * nx + (Y - y) * ny) < 5) { on = d; go = [o, s]; } }
    return b.corner[k] = got || go;
  }
  /** The way from where someone is to (tx, ty), where they will go on in the direction (dx, dy): straight on to the line they will walk on and then along it, as one goes round the corner of a house, when that is a turn; else straight there. */
  round2(p, x, y, tx, ty, dx, dy) {
    const turn = p.ux * dy - p.uy * dx; if (p.legs.length || abs(turn) < .35 || p.ux === undefined) return [[x, y, tx, ty, 0]]; const a = ((tx - x) * dy - (ty - y) * dx) / turn, b = ((tx - x) * p.uy - (ty - y) * p.ux) / turn;
    return a > .4 && b > .4 && a < 32 && b < 32 ? [[x, y, x + p.ux * a, y + p.uy * a, 0], [x + p.ux * a, y + p.uy * a, tx, ty, 0]] : [[x, y, tx, ty, 0]];
  }
  /** At the end of a sidewalk or a crosswalk: where next? */
  plan(p, q, side, came) {
    const was = p.mode === 'walk' && !p.legs.length ? [p.b, p.side, p.s, p.lat] : null;
    for (let k = 0; k < 4; k++) {
      const b = q.b, turn = came !== 'corner' && this.corner(q, side), over = came !== 'cross' && b.zebra[q.e] && b.room[side > 0 ? 1 : 0] > 1.7, may = []; if (came !== 'walk' && b.path.len > 8) may.push(['walk', came === 'corner' ? .45 : .5]); if (over) may.push(['cross', came === 'walk' ? .2 : .55]); if (turn) may.push(['corner', came === 'walk' ? .8 : .5]);
      if (!may.length) may.push(['walk', 1]); let r = random() * may.reduce((n, m) => n + m[1], 0), what = may[0][0]; for (const [w, v] of may) if ((r -= v) <= 0) { what = w; break; }
      if (what === 'corner') { [q, side] = turn; came = 'corner'; continue; }
      const [x, y] = p.legs.length ? p.legs.at(-1).slice(2, 4) : [p.x, p.y];
      if (what === 'walk') { p.b = b; p.side = side; p.road = this.strolls(b) && random() < ROAD; const [lo, hi] = this.span(p); const l = this.curb(b, side); p.own = max(min(lo, .5), min(lo + (hi - lo) * random(), this.width(b, side, q.e ? l.len - .5 : .5) - .45)); p.dir = q.e ? -1 : 1; l.at(q.e ? l.len - .5 : .5, A); const own = p.road ? this.mouth(p) : p.own, tx = A.x - A.uy * side * own, ty = A.y + A.ux * side * own, way = this.round2(p, x, y, tx, ty, A.ux * p.dir, A.uy * p.dir);
        if (way.length === 1 && was && hypot(tx - x, ty - y) > 7) { const k = max(0, p.own - .7), mx = tx + A.uy * side * k, my = ty - A.ux * side * k; this.curb(was[0], was[1]).at(was[2], B); const j = max(0, was[3] - .7); way[0] = [x, y, (x + B.uy * was[1] * j + mx) / 2, (y - B.ux * was[1] * j + my) / 2, 0]; way.push([0, 0, tx, ty, 0]); }   // a long way round a corner that is no sharp turn: by the curb, where no house stands
        p.legs.push(...way); p.goal = ['walk', q.e]; return; }
      const [zx, zy, a, long, deep] = b.zebra[q.e], c = this.curb(b, side); c.at(q.e ? c.len : 0, A); const s = (-A.uy * side) * cos(a) + (A.ux * side) * sin(a) > 0 ? 1 : -1, ux = cos(a) * s, uy = sin(a) * s, f = long / 2 + 1.2, most = max(.6, min(3.6, this.width(b, side, b.path.find(zx, zy)[0]) - .45)), spots = (b.waits ||= [[], [], [], []])[q.e * 2 + (side > 0 ? 1 : 0)]; let w = 0, e = 0;
      while (spots.length && this.clock - spots[0][2] > 50) spots.shift();   // where others already wait for the light, so that a group stands side by side and not in one spot
      for (let k = 0; k < 7; k++) { w = (random() - .5) * min(deep * .85 + k * .5, deep + 2.4); e = long / 2 + min(most, .75 + random() * random() * 1.8 + k * .22); const X = zx + ux * e - uy * w, Y = zy + uy * e + ux * w; if (!spots.some(o => hypot(o[0] - X, o[1] - Y) < .62)) break; } spots.push([zx + ux * e - uy * w, zy + uy * e + ux * w, this.clock]);
      p.legs.push(...this.round2(p, x, y, zx + ux * e - uy * w, zy + uy * e + ux * w, -ux, -uy), [zx + ux * e - uy * w, zy + uy * e + ux * w, zx - ux * f - uy * w, zy - uy * f + ux * w, 1]); p.goal = ['cross', q, -side]; p.b = b; p.side = side; return;
    } p.lost = 9;
  }
  /** May someone step off the curb at this end? */
  walkable(q, long, pace) {
    const t = this.since(q); if (t !== null) { const w = (t + TURN / 2) % TURN; return w > 1 && w < 14 || w < 30 && w + long / pace < 29; }
    const z = q.b.zebra[q.e]; for (const v of this.cars) { if (v.v < 1 || v.kind === BIKE) continue; const dx = z[0] - v.x, dy = z[1] - v.y, s = dx * cos(v.turn) + dy * sin(v.turn); if (s > -2 && s < 5 + v.v * 2.6 && abs(dy * cos(v.turn) - dx * sin(v.turn)) < z[3] / 2) return false; } return true;
  }
  stroll() {
    const net = new Map(), key = (x, y) => floor(x / 1.6) * 100003 + floor(y / 1.6); for (const p of this.folk) { const k = key(p.x, p.y), l = net.get(k); if (l) l.push(p); else net.set(k, [p]); } for (const b of this.active) b.walkers[0] = b.walkers[1] = 0;
    for (const p of this.folk) {
      if (p.with || p.mode === 'idle' || p.mode === 'still') continue; let pace = p.pace, push = 0;
      if (p.gate) { if (this.walkable(p.gate, p.long, p.pace)) p.gate = null; else pace = 0; }
      // Step aside for whoever is in the way: someone straight ahead is passed on the right, by both, and two who walk shoulder to shoulder move a little apart.
      if (pace) for (const f of [0, .7, 1.9]) for (const o of net.get(key(p.x + p.ux * f, p.y + p.uy * f)) || []) { if (o === p || o.with === p) continue; const dx = o.x - p.x, dy = o.y - p.y, s = dx * p.ux + dy * p.uy, t = dy * p.ux - dx * p.uy; if (!f) { if (abs(s) < .55 && abs(t) < .55 && !(key(p.x + p.ux * .7, p.y + p.uy * .7) === key(p.x, p.y) && s > 0)) push += (t > 0 || t === 0 && p.d > o.d ? -1 : 1) * (.55 - abs(t)); continue; } if (s > 0 && s < 2.6 && abs(t) < .72) { push += (t < -.05 ? 1 : -1) * (.72 - abs(t)) * .8; if (s < .9 && o.v > .3 && !o.gate && (o.ux || 0) * p.ux + (o.uy || 0) * p.uy > .3) pace = min(pace, o.v * .9); } }
      push = max(-.45, min(.45, push)); p.v += max(-1.4, min(.8, pace - p.v)); const step = p.v * STEP; p.moved = step; p.s += step * (p.mode === 'walk' ? p.dir : 1); p.d += step;
      if (p.mode === 'walk') {
        // Round a thing on the sidewalk, each on a line of their own in what is left of it.
        if (p.road && p.b.shut !== 1) { p.road = false; const [lo, hi] = this.band(p.b, p.side); p.own = lo + (hi - lo) * random(); } const [lo, hi] = this.span(p); let want = p.own, top = hi; if (p.road) { const m = this.mouth(p), l = this.curb(p.b, p.side).len; if (min(p.s, l - p.s) < 2.5 + abs(m - p.own) * 1.8) want = m; top = max(hi, m); } else for (const [a, c, out] of this.round(p.b, p.side)) if (p.s > a - 2.2 && p.s < c + 2.2 && want < out + .35) want = min(hi + .1, out + .35 + max(0, hi - out - .35) * (p.own - lo) / max(.1, hi - lo)); if (push) p.own = max(lo, min(hi, p.own + push * p.dir * p.side * .5)); p.lat = max(lo - .3, min(top + .2, p.lat + max(-.4, min(.4, want - p.lat)) + push * p.dir * p.side));
        let out = 0, inn = 0; if (p.mates) for (const g of p.mates) { out = max(out, g * p.dir * p.side); inn = max(inn, -g * p.dir * p.side); } const free = min(this.width(p.b, p.side, p.s), this.width(p.b, p.side, p.s + p.dir * 2.5)) - .45 - out; if (p.lat > free) p.lat = max(free, p.lat - .6, min(p.lat, .35 + inn));   // a house that stands forward: closer to the curb, and those who walk beside come along
        const len = this.curb(p.b, p.side).len; if (p.dir > 0 ? p.s > len - .4 : p.s < .4) { p.s = max(0, min(len, p.s)); this.stand(p); p.legs = []; this.plan(p, p.b.end[p.dir > 0 ? 1 : 0], p.side, 'walk'); this.next(p); }
      } else { p.nudge = p.nudge * .85 + push; if (p.leg[4]) { const [, q] = p.goal; if (p.goal[0] === 'cross' && !p.gate && p.s > .3 && p.s < p.long - 1.1) q.b.walkers[q.e]++; } if (p.s >= p.long) { this.stand(p); this.next(p); } }
      if (p.mode !== 'still') this.stand(p);
    }
    for (const p of this.folk) if (p.mode !== 'still') { if (p.with) this.follow(p); else if (p.mode === 'idle') { p.moved = 0; this.stand(p); } }
    this.apart(net, key);
    for (const p of this.folk) { if (p.mode === 'still') { if (p.h[0] !== p.h[3]) { p.h.shift(); p.h.push(p.now); if (p.h[2] === p.now) p.h.fill(p.now); } continue; } if (p.mode === 'walk') { const was = p.h[3][2], d = near2(p.now[2], was); if (abs(d) > .7) p.now[2] = was + (d > 0 ? .7 : -.7); } p.h.shift(); p.h.push(p.now); p.ups.shift(); p.ups.push(p.up); }   // nobody turns on the spot: at most 40 degrees in half a second, so a corner takes a second or more
  }
  /** Nobody is drawn inside anybody: where two would stand closer than shoulders allow, the places they are drawn at move apart, at most 30 cm each; whoever stands or sits stays, and the other gives way alone.
   *  Only what is drawn moves, not where the model has them, so nobody loses the way. The sidewalks are too full at noon for stepping aside alone to do it. */
  apart(net, key) {
    const R = .47; net.clear(); for (const p of this.folk) { const k = key(p.x, p.y), l = net.get(k); if (l) l.push(p); else net.set(k, [p]); }
    for (const p of this.folk) { if (p.mode === 'still' || p.mode === 'idle' || p.seat !== undefined) continue; let ax = 0, ay = 0; const i = floor(p.x / 1.6), j = floor(p.y / 1.6);
      for (let a = -1; a <= 1; a++) for (let c = -1; c <= 1; c++) { const l = net.get((i + a) * 100003 + j + c); if (l) for (const o of l) { if (o === p || o.seat !== undefined) continue; let dx = p.x - o.x, dy = p.y - o.y; const d = hypot(dx, dy); if (d >= R) continue; if (d < .02) { dx = -(p.uy || 0); dy = p.ux || 1; if (p.d < o.d) { dx = -dx; dy = -dy; } } else { dx /= d; dy /= d; } const w = (R - d) * (o.mode === 'still' || o.mode === 'idle' ? 1 : .5); ax += dx * w; ay += dy * w; } }
      if (ax || ay) { const l = hypot(ax, ay), k = min(1, .3 / l); p.now = [p.x + ax * k, p.y + ay * k, p.now[2], p.now[3]]; } }
  }
  /** On to the next stretch of the plan. */
  next(p) {
    if (p.square) return this.wander(p);
    if (p.lost) { p.mode = 'idle'; p.v = p.moved = 0; p.face = 0; p.s = max(0, min(p.s, this.curb(p.b, p.side).len)); return; }
    if (!p.legs.length) {
      const [what, q, side] = p.goal; if (what === 'walk') { p.mode = 'walk'; const l = this.curb(p.b, p.side); p.s = q ? l.len - .5 : .5; p.lat = p.road ? this.mouth(p) : p.own; return; }
      p.legs = []; p.side = side; this.plan(p, q, side, 'cross'); if (p.lost) return this.next(p);
    }
    const leg = p.legs.shift(); leg[0] = p.x; leg[1] = p.y; p.leg = leg; p.long = hypot(leg[2] - leg[0], leg[3] - leg[1]); p.s = 0; p.nudge = 0; p.mode = 'leg'; if (leg[4]) p.gate = p.goal[1];
  }
}
