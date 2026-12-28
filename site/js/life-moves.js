// Who drives, rides and walks near the camera, and how: a small made-up traffic model. life.js draws what it works out.
//
// Everyone is invented and none of it is a measurement; the layers People, Bikes and Cars (walk.js) show the estimates that were fitted to counts. Streets, lanes, stop lines, crosswalks and
// sidewalks are the real ones of life-ways.js, and the signals are those things.js draws, so that cars stop when a light is red. The model takes a step twice a second and says where everybody will be;
// the graphics card moves them smoothly in between, so that a frame costs nothing extra here.
import { CAR, COACH, CYCLE as BIKES } from './life-ways.js';
import { HAS } from './life-shapes.js';
import { make } from './cars.js';
import { MODELS } from './car-shapes.js';

const { abs, cos, sin, min, max, hypot, floor, atan2, PI, sqrt, random } = Math, CELL = 2000, GRID = 60;
export const STEP = .5, TURN = 66, AHEAD = 1;   // seconds: from one step to the next; from green to green, as in things.js; how far the model runs before the picture
export const [SEDAN, SUV, VAN, TRUCK, TAXI, BUS, BIKE, MOPED] = [9, 10, 11, 12, 13, 20, 21, 22];
//                    length  wheel base  back axle to middle  front axle to bumper   pull (m/s2); for all but bikes only the last counts, the others are those of the model (car-shapes.js)
const BUILD = { [SEDAN]: [4.76, 2.82, 1.40, .96, 1.9], [SUV]: [4.66, 2.74, 1.36, .97, 1.8], [VAN]: [5.72, 3.57, 1.62, .91, 1.5], [TRUCK]: [7.24, 4.67, 2.05, .95, 1.1], [TAXI]: [4.76, 2.82, 1.40, .96, 2.1], [BUS]: [12.2, 6.30, 2.75, 2.57, 1.0], [BIKE]: [1.75, 1.04, .50, .33, 1.0], [MOPED]: [1.88, 1.28, .62, .28, 2.0] };
const near2 = (a, b) => { let d = (a - b) % (2 * PI); return d > PI ? d - 2 * PI : d < -PI ? d + 2 * PI : d; }, line = (at, h) => { for (let i = 1; i < at.length; i++) if (h <= at[i][0]) { const [a, u] = at[i - 1], [b, v] = at[i]; return u + (v - u) * (h - a) / (b - a); } return at.at(-1)[1]; };
// How busy it is: by the hour, and by place, from 0 to 1. Rough guesses, nothing more.
const DRIVE = [[0, .42], [2, .24], [4, .2], [6, .55], [8, 1], [18, 1], [20, .8], [22, .62], [24, .42]], STROLL = [[0, .20], [2, .07], [5, .05], [7, .45], [8.5, .95], [12, 1], [14, .95], [17.5, 1.1], [20, .75], [22, .42], [24, .20]];
const SPOTS = [[-2700, 2500, 1700, 1], [-5300, -2500, 1300, .9], [-3700, 400, 1500, .75], [-1200, 5300, 2300, .5], [300, 8800, 1900, .42], [-3300, -4200, 950, .6], [-700, -1300, 950, .45], [1500, 2900, 1700, .36], [10200, 3300, 750, .7], [12700, -2900, 900, .5], [4600, 14600, 1100, .5], [-2800, -6200, 1500, .28]];
const busy = (x, y) => { let v = .10; for (const [a, b, r, k] of SPOTS) v = max(v, k * Math.exp(-((x - a) ** 2 + (y - b) ** 2) / (2 * r * r))); return v; };
const island = (x, y) => { const s = x * sin(.5103) + y * cos(.5103), t = x * cos(.5103) - y * sin(.5103); return t > -5600 && t < -1300 + max(0, s - 6000) * .15 && s > -7600 && s < 13500; };   // Manhattan, roughly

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
    this.streets = streets; this.things = things; this.small = small; this.cars = []; this.folk = []; this.blocks = []; this.active = new Set(); this.crossing = new Set(); this.known = ''; this.ends = new Map(); this.at = null; this.clock = 0; this.month = new Date().getMonth();
    this.far = small ? 300 : 430; this.near = small ? 120 : 220; this.most = small ? [110, 260] : [360, 850];   // metres from the camera that cars and people reach; how many there may be
  }

  // --- the streets ---
  /** Take in squares that have loaded, and forget those that have gone. */
  learn() {
    const now = [...this.streets.cells].filter(([, c]) => c.ways && !c.dead), key = now.map(v => v[0]).sort().join(); if (key === this.known) return false; this.known = key; this.blocks = []; this.ends = new Map();
    for (const [k, c] of now) {
      const [i, j] = k.split('_').map(v => v * CELL); c.blocks ||= c.ways.map(w => {
        const p = w.p.map((v, q) => v + (q % 2 ? j : i)), path = new Path(p), mid = path.at(path.len / 2, {}), b = { ...w, p, path, x: mid.x, y: mid.y, r: path.len / 2, zebra: w.zebra.map(z => z && [z[0] + i, z[1] + j, ...z.slice(2)]), lane: [], signal: [undefined, undefined], tried: [0, 0], walkers: [0, 0], curb: {}, clutter: {}, corner: {}, busy: busy(mid.x, mid.y), town: island(mid.x, mid.y) };
        b.main = b.lanes.filter(l => l[2] !== BIKES).length > 2 || b.wide > 16; b.end = [0, 1].map(e => { const q = path.at(e ? path.len : 0, {}), d = e ? 1 : -1; return { b, e, x: q.x, y: q.y, ux: q.ux * d, uy: q.uy * d }; }); return b;
      });
      this.blocks.push(...c.blocks);
    }
    for (const b of this.blocks) for (const q of b.end) { q.ways = q.into = q.all = null; const k = floor(q.x / GRID) * 4000 + floor(q.y / GRID); if (!this.ends.has(k)) this.ends.set(k, []); this.ends.get(k).push(q); }
    for (const b of this.blocks) { b.corner = {}; for (const l of b.lane) if (l) l.out = new Map(); } return true;
  }
  around(q) { if (q.all) return q.all; const out = [], i = floor(q.x / GRID), j = floor(q.y / GRID); for (let a = -2; a < 3; a++) for (let b = -2; b < 3; b++) for (const o of this.ends.get((i + a) * 4000 + j + b) || []) if (o.b !== q.b && hypot(o.x - q.x, o.y - q.y) < 82) out.push(o); return q.all = out; }
  /** Where one can go on from the end of a street: [straight on, left, right], each the end of another street, or none. */
  onward(q) {
    if (q.ways) return q.ways; const best = [null, null, null], gap = [1e9, 1e9, 1e9];
    for (const o of this.around(q)) {
      const dir = o.e ? -1 : 1; if (!o.b.lanes.some(l => l[1] === dir && l[2] !== BIKES)) continue; const vx = -o.ux, vy = -o.uy, dx = o.x - q.x, dy = o.y - q.y, along = q.ux * vx + q.uy * vy, across = q.ux * vy - q.uy * vx; let k, d;
      if (along > .8) { const s = dx * q.ux + dy * q.uy, t = dy * q.ux - dx * q.uy; if (s < 1 || abs(t) > 5 + min(9, s * .25)) continue; k = 0; d = s + abs(t); }
      else if (abs(across) > .45 && along > -.72) { const h = (dx * vy - dy * vx) / across, s = (q.ux * dy - q.uy * dx) / across; if (h < 1 || h > 52 || s < 1 || s > 52) continue; k = across > 0 ? 1 : 2; d = h + s; } else continue;
      if (d < gap[k]) { gap[k] = d; best[k] = o; }
    } return q.ways = best;
  }
  /** The ends of other streets whose traffic meets that of this one. */
  meeting(q) { if (q.into) return q.into; const x = q.x + q.ux * 11, y = q.y + q.uy * 11; return q.into = this.around(q).filter(o => { const dx = x - o.x, dy = y - o.y, s = dx * o.ux + dy * o.uy; return s > 0 && s < 36 && abs(dy * o.ux - dx * o.uy) < 12 && o.b.lanes.some(l => l[1] === (o.e ? 1 : -1)); }); }
  lane(b, i) { if (b.lane[i]) return b.lane[i]; const [off, dir, sort] = b.lanes[i], p = beside(b.p, off), q = new Path(dir > 0 ? p : flip(p)); return b.lane[i] = Object.assign(q, { b, off: off * dir, dir, sort, list: [], out: new Map(), to: b.end[dir > 0 ? 1 : 0], fast: b.main ? 11 : 8.4, last: null }); }
  /** Lanes leaving through the end o of a street, from right to left. For bikes: the bike lane, or the right-hand edge of the road. */
  leaving(o, sort) {
    const dir = o.e ? -1 : 1, b = o.b; if (sort === BIKES) { let i = b.lanes.findIndex(l => l[1] === dir && l[2] === BIKES); if (i < 0) { const right = b.lanes.filter(l => l[1] === dir && l[2] !== BIKES).sort((a, c) => a[0] * dir - c[0] * dir)[0]; if (!right) return []; i = b.lanes.push([right[0] - dir * 1.45, dir, BIKES]) - 1; } return [this.lane(b, i)]; }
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
  /** One step. (x, y) is where the camera is, `reach` how much of the usual distance to fill, `hour` the hour of the day. */
  step(x, y, up, hour) {
    const jump = !this.at || hypot(x - this.at[0], y - this.at[1]) > 260; this.at = [x, y]; this.hour = hour; const fresh = this.learn(); if (!this.blocks.length) return;
    const first = jump || !this.cars.length && !this.folk.length, reach = up > this.far ? 0 : sqrt(this.far ** 2 - up * up) + 60, walk = up > this.near ? 0 : sqrt(this.near ** 2 - up * up) + 30; this.reach = reach; this.walk = walk;
    if (jump || fresh || !this.swept || this.clock - this.swept > 1) {   // which streets are close
      this.swept = this.clock; const all = this.blocks.filter(b => hypot(b.x - x, b.y - y) - b.r < max(reach, walk)), now = new Set(all); if (jump) { this.empty(); this.active.clear(); }
      for (const b of all.sort((a, c) => hypot(a.x - x, a.y - y) - hypot(c.x - x, c.y - y))) { if (!this.active.has(b)) this.fill(b, true); else this.fill(b, false); } this.active = now;
    }
    this.drive(); if (this.crossing.size > 200) this.crossing.clear(); this.stroll();
    // Let go of those who are far away.
    this.cars = this.cars.filter(v => { const far = hypot(v.x - x, v.y - y) > reach + 60 || v.lost > 3; if (far) this.leave(v); return !far; }); for (const p of this.folk) p.gone = hypot(p.x - x, p.y - y) > walk + 45; this.folk = this.folk.filter(p => !(p.with || p).gone);
    if (first && !this.warming) { this.warming = true; const now = this.clock; for (let i = 60; i > 0; i--) { this.clock = now - i * STEP; this.step(x, y, up, hour); } this.clock = now; this.warming = false; }   // so that cars have already queued at the lights
  }
  empty() { for (const v of this.cars) this.leave(v); this.cars = []; this.folk = []; this.crossing.clear(); }
  /** Put as many on a street as belong there: everywhere when it has just come into reach, else only where nobody sees them come. */
  fill(b, all) {
    const [x, y] = this.at, h = this.hour, drive = line(DRIVE, h), stroll = line(STROLL, h), unseen = (px, py, r) => all || hypot(px - x, py - y) > r;
    if (this.reach) for (let i = 0; i < b.lanes.length && this.cars.length < this.most[0]; i++) {
      const [, dir, sort] = b.lanes[i], per = sort === BIKES ? .0035 + .008 * b.busy : sort === COACH ? .0022 : (b.main ? .007 + .014 * b.busy : .003 + .011 * b.busy), want = b.path.len * per * (sort === BIKES ? .35 + .65 * stroll : drive); if (sort === BIKES && !b.lane[i] && b.lanes.length > 6) continue;
      const l = this.lane(b, i); let n = floor(want + random()) - l.list.length; if (!all && (n < 1 || random() > .35)) continue; if (!all) n = 1;
      for (; n > 0 && this.cars.length < this.most[0]; n--) { const kind = sort === BIKES ? BIKE : sort === COACH ? BUS : this.pick(b), size = BUILD[kind][0], s = all ? size * .5 + random() * max(0, l.len - size * .5) : size; l.at(s, A); if (!unseen(A.x, A.y, this.reach - 45) || l.list.some(v => s - size - 2 < v.s && v.s - v.long - 2 < s)) continue; this.start(kind, l, s, b); }
    }
    if (this.walk && hypot(b.x - x, b.y - y) - b.r < this.walk) for (const side of [1, -1]) {
      const room = b.room[side > 0 ? 0 : 1]; if (room < 1.7) continue; const want = b.path.len * (.007 + .165 * b.busy ** 1.4) * (b.main ? 1.45 : .55) * min(1.4, room / 4.5) * stroll, have = all ? 0 : this.folk.reduce((n, p) => n + (p.b === b && p.side === side), 0);
      let n = floor(want + random()) - have; if (!all) n = min(n, 3); for (; n > 0 && this.folk.length < this.most[1]; n--) { const s = random() * b.path.len; this.curb(b, side).at(s, A); const d = hypot(A.x - x, A.y - y); if (d < this.walk && (all || d > this.walk - 28)) this.enter(b, side, s); }
    }
  }
  pick(b) { const r = random(); if (b.main && r < (b.town ? .045 : .03)) return BUS; if (r > (b.town ? .955 : .975)) return MOPED; const q = random(); return b.town ? q < .30 ? TAXI : q < .50 ? SEDAN : q < .83 ? SUV : q < .93 ? VAN : TRUCK : q < .015 ? TAXI : q < .42 ? SEDAN : q < .86 ? SUV : q < .95 ? VAN : TRUCK; }

  // --- cars, buses and bikes ---
  start(kind, l, s, b) {
    let [long, base, back, front, pull] = BUILD[kind]; let seed = floor(random() * 256), car = kind === BIKE ? null : make(kind, seed, false, this.small); const h = this.hour; while (car?.name === 'school' && !(h > 6.5 && h < 9 || h > 13.5 && h < 16.5)) car = make(kind, seed = floor(random() * 256), false, this.small); if (car) { const [a, b] = MODELS[car.name].axles; long = car.size[0]; base = b - a; back = -a; front = long / 2 - b; }
    const v = { kind, car, long, base, back, front, pull, l, s, v: l.fast * .5, d: random() * 50, trail: [], seed, bold: .85 + random() * .3, brake: 0, was: 0, wait: 0, lost: 0, h: null, look: null, sign: 0, slip: 0, tail: 0, room: 1.5 + random() * 1.3 }; if (kind === BIKE) { v.bold *= random() < .4 ? .62 : .5; v.look = this.dress(true); }
    v.route = 1 + floor(random() * 126); v.town = b.town; l.list.push(v); l.list.sort((a, c) => c.s - a.s); this.cars.push(v); this.choose(v); this.place(v); v.h = [v.now, v.now, v.now, v.now].map(q => [...q]);
  }
  leave(v) { const i = v.l.list.indexOf(v); if (i >= 0) v.l.list.splice(i, 1); this.crossing.delete(v); for (const l of [v.l, ...v.trail]) if (l.last === v) l.last = null; }
  /** Decide where to go at the end of this lane. */
  choose(v) {
    const l = v.l; if (l.curve) { v.next = l.into; return; } const ways = this.onward(l.to), sort = v.kind === BIKE ? BIKES : v.kind === BUS ? BUS : CAR, mates = l.b.lanes.filter(q => q[1] === l.dir && q[2] !== BIKES).map(q => q[0] * l.dir), most = max(...mates), least = min(...mates), may = [];
    if (ways[0]) may.push([0, v.kind === BUS ? 9 : 4]); if (ways[1] && l.off > most - .5 || sort === BIKES && ways[1]) may.push([1, 1]); if (ways[2] && (l.off < least + .5 || sort === BIKES)) may.push([2, l.sort === COACH && sort === CAR ? 9 : 1]);
    if (!may.length) for (const k of [2, 1]) if (ways[k]) may.push([k, 1]); if (!may.length) { v.next = null; return; } if (may.length > 1) for (const m of may) { const o = ways[m[0]]; if (!this.onward(o.b.end[1 - o.e]).some(Boolean)) m[1] *= .04; } let r = random() * may.reduce((n, m) => n + m[1], 0), way = may[0][0]; for (const [k, w] of may) if ((r -= w) <= 0) { way = k; break; }
    const to = this.leaving(ways[way], sort); if (!to.length) { v.next = null; return; } const p = l.at(l.len, {}), same = way === 0 ? to.reduce((a, b) => { const g = q => { q.at(0, B); return abs((B.y - p.y) * p.ux - (B.x - p.x) * p.uy); }; return g(b) < g(a) ? b : a; }) : way === 1 ? to.at(-1) : to[0]; v.next = this.curve(l, same, way);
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
  /** Taxis and vans now and then stop beside the parked cars with all blinkers on, where others can get past: only at the edge of a street with a second lane. Decided when they turn into it. */
  pause(v) {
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
    let go = max(0, min(v.v + a * dt, 16)); const step = max(0, min((v.v + go) / 2 * dt, min(gap - .35, stop + .3))); if (step < (v.v + go) / 2 * dt - .02) go = min(go, step / dt); v.v = go; v.s += step; v.d += step; const aside = v.halt ? v.halt.side : 0; if (v.slip !== aside || v.tail !== v.slip) { const d = aside - v.slip; v.slip += Math.sign(d) * min(abs(d), step * min(.40, .06 + abs(d) * .4)); v.tail += (v.slip - v.tail) * min(1, step / v.base); if (abs(v.tail - v.slip) < .004) v.tail = v.slip; }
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
      const size = { 0: [.3, .3], 3: [.4, .4], 4: [.45, .45], 5: [2.5, 1.1], 6: [.6, .5], 7: [1.2, .5], 8: [.4, .4], 14: [2.7, 1.2], 15: [2.5, 1.3], 16: [.3, .3], 17: [.3, .3], 18: [.4, 2.3], 20: [.4, .5], 21: [.7, .6], 22: [.9, .7], 23: [.3, .3], 24: [.3, .3], 25: [.4, .4], 26: [1, .6], 27: [1.2, .8], 28: [1.5, .9], 29: [.6, .5], 34: [.7, .6], 35: [.3, .3], 36: [1.1, .6] }[c.kind[k]]; if (!size) continue; let x = i * CELL + c.spot[k * 3], y = j * CELL - c.spot[k * 3 + 1]; if (c.kind[k] === 14) { x -= cos(c.spot[k * 3 + 2]) * 2.3; y -= sin(c.spot[k * 3 + 2]) * 2.3; }
      const [s, off] = path.find(x, y), lat = off * side; if (lat > 0 && lat < room + .5 && s > 0 && s < path.len) out.push([s - size[0], s + size[0], lat + size[1]]); } return out;
  }
  dress(bike) {
    const r = random, cold = this.month < 3 || this.month > 9, warm = this.month > 4 && this.month < 9, one = l => l[floor(r() * l.length)], dark = ['#1b1c20', '#262b33', '#2d313b', '#3a3d45', '#26324a', '#4a4640'], any = ['#7c2f2c', '#3d5470', '#5b6b4a', '#8a7558', '#b8a888', '#6d7076', '#c9c4b8', '#e7e4dc', '#9a4f35', '#47687a', '#c79a3c', '#69405a', '#2f5a4c', '#a9b7c4', '#d9d6cf'];
    const skirt = !bike && r() < (cold ? .10 : .20), short = r() < (warm ? .72 : cold ? .02 : .25), coat = !bike && !short && r() < (cold ? .52 : .14), long = r() < .42 || skirt && r() < .7, has = (long ? 1 << HAS.LONG : 0) | (r() < (bike ? .6 : cold ? .30 : .16) ? 1 << HAS.HAT : 0) | (r() < (bike ? .32 : .24) ? 1 << HAS.PACK : 0) | (!bike && r() < .22 ? 1 << HAS.BAG : 0) | (coat ? 1 << HAS.COAT : 0) | (skirt ? 1 << HAS.SKIRT : 0) | (!bike && r() < .15 ? 1 << HAS.PHONE : 0) | (short ? 1 << HAS.SHORT : 0);
    return { has, top: r() < (coat ? .46 : .24) ? one(dark) : one(any), low: r() < .42 ? one(['#1d2533', '#25344d', '#33465f', '#50647c', '#2b3a55']) : r() < .7 ? one(dark) : one(['#8b7a5c', '#a89a7d', '#5c5a52', '#6d6f72', '#c2bcae', '#4d4436']), skin: one(['#f0cdb4', '#e6b896', '#d9a580', '#c68c64', '#a86f49', '#865534', '#63402a', '#4a2f20']), hair: one(['#17130f', '#1d1713', '#2c1e15', '#3d2a1c', '#5a3d25', '#7d5a35', '#a68453', '#8d8a85', '#c9c6c0', '#6a2f1b']), bag: r() < .55 ? one(dark) : one(['#6b4a2e', '#8a5a34', '#7c2f2c', '#2f4a6b', '#4c5a3c', '#c4b594', '#b5452e']), tall: .90 + r() * .17, seed: floor(r() * 256), broad: .94 + r() * .16 };
  }
  /** The nearest and furthest from the curb that people walk. */
  band(b, side) { const room = b.room[side > 0 ? 0 : 1]; return room > 4.2 ? [2.0, min(room - .7, 7)] : [min(1.5, room * .5), max(room - .55, room * .55)]; }
  enter(b, side, s) {
    const [lo, hi] = this.band(b, side), idle = random() < .07, pal = random() < .24, dir = random() < .5 ? 1 : -1, right = dir * side < 0 ? 0 : 1, p = { b, side, dir, s, own: lo + (hi - lo) * min(1, random() * .72 + .28 * (right ? 0 : 1)), v: 1.3, pace: 1.12 + random() * .5, legs: [], d: random() * 20, look: this.dress(), nudge: 0, up: 0, mode: idle ? 'idle' : 'walk', lost: 0 };
    p.lat = p.own; if (idle) { p.pace = p.v = 0; p.lat = p.own = random() < .7 ? hi + .15 : lo; p.face = random() < .7 ? 0 : random() * 6.3; } this.folk.push(p); this.stand(p); p.h = [0, 0, 0, 0].map(() => [...p.now]); p.ups = [0, 0, 0, 0];
    if (pal && this.folk.length < this.most[1]) { const o = { with: p, look: this.dress(), b, side, d: p.d + random(), lost: 0, gap: (random() < .5 ? -1 : 1) * (.58 + random() * .12), up: 0, mode: p.mode, turn: p.turn }; this.folk.push(o); this.follow(o); o.h = [0, 0, 0, 0].map(() => [...o.now]); o.ups = [0, 0, 0, 0]; }
  }
  /** Work out where someone is from how far they have come. */
  stand(p) {
    let ux, uy; if (p.mode === 'leg') { const [x0, y0, x1, y1] = p.leg, l = p.long || 1; ux = (x1 - x0) / l; uy = (y1 - y0) / l; p.x = x0 + ux * p.s - uy * p.nudge; p.y = y0 + uy * p.s + ux * p.nudge; p.up = p.leg[4] ? -.15 * min(1, max(0, min(p.s - .6, l - .6 - p.s) / .9)) : 0; }
    else { const path = this.curb(p.b, p.side); path.at(p.s, A); ux = A.ux * (p.dir || 1); uy = A.uy * (p.dir || 1); p.x = A.x - A.uy * p.side * p.lat; p.y = A.y + A.ux * p.side * p.lat; if (p.mode === 'idle') { const a = atan2(-A.ux * p.side, A.uy * p.side) + p.face; ux = cos(a); uy = sin(a); } }
    const turn = p.v > .12 || p.mode === 'idle' || p.turn === undefined || p.gate ? atan2(uy, ux) : p.turn; p.ux = ux; p.uy = uy; p.turn = p.turn === undefined ? turn : p.turn + max(-1.1, min(1.1, near2(turn, p.turn))); p.now = [p.x, p.y, p.turn, p.d];
  }
  follow(o) { const p = o.with, idle = p.mode === 'idle', a = p.turn; o.x = p.x - sin(a) * o.gap + (idle ? cos(a) * .35 : 0); o.y = p.y + cos(a) * o.gap + (idle ? sin(a) * .35 : 0); o.up = p.up; const turn = idle ? atan2(p.y - o.y, p.x - o.x) : a; o.turn += near2(turn, o.turn); o.d += p.moved || 0; o.b = p.b; o.side = p.side; o.now = [o.x, o.y, o.turn, o.d]; }
  /** The corner that one end of a sidewalk shares with that of the next street, without crossing a road: [end, side], or null. */
  corner(q, side) {
    const k = q.e * 2 + (side > 0 ? 1 : 0), b = q.b; if (b.corner[k] !== undefined) return b.corner[k]; const spot = (o, s) => { const l = this.curb(o.b, s); l.at(o.e ? l.len : 0, B); return [B.x - B.uy * s * 2.4, B.y + B.ux * s * 2.4, -B.uy * s, B.ux * s]; }, [x, y, nx, ny] = spot(q, side); let best = 26, got = null, on = 44, go = null;
    for (const o of this.around(q)) for (const s of [1, -1]) { if (o.b.room[s > 0 ? 0 : 1] < 1.7) continue; const [X, Y, mx, my] = spot(o, s), d = hypot(X - x, Y - y), f = (X - x) * q.ux + (Y - y) * q.uy; if (mx * q.ux + my * q.uy < -.5 && nx * o.ux + ny * o.uy < -.5 && d < best) { best = d; got = [o, s]; } if (mx * nx + my * ny > .85 && f > 0 && d < on && abs((X - x) * nx + (Y - y) * ny) < 5) { on = d; go = [o, s]; } }
    return b.corner[k] = got || go;
  }
  /** At the end of a sidewalk or a crosswalk: where next? */
  plan(p, q, side, came) {
    for (let k = 0; k < 4; k++) {
      const b = q.b, turn = came !== 'corner' && this.corner(q, side), over = came !== 'cross' && b.zebra[q.e] && b.room[side > 0 ? 1 : 0] > 1.7, may = []; if (came !== 'walk' && b.path.len > 8) may.push(['walk', came === 'corner' ? .45 : .5]); if (over) may.push(['cross', came === 'walk' ? .2 : .55]); if (turn) may.push(['corner', came === 'walk' ? .8 : .5]);
      if (!may.length) may.push(['walk', 1]); let r = random() * may.reduce((n, m) => n + m[1], 0), what = may[0][0]; for (const [w, v] of may) if ((r -= v) <= 0) { what = w; break; }
      if (what === 'corner') { [q, side] = turn; came = 'corner'; continue; }
      const [x, y] = p.legs.length ? p.legs.at(-1).slice(2, 4) : [p.x, p.y];
      if (what === 'walk') { p.b = b; p.side = side; const [lo, hi] = this.band(b, side); p.own = lo + (hi - lo) * random(); const l = this.curb(b, side); p.dir = q.e ? -1 : 1; l.at(q.e ? l.len - .5 : .5, A); p.legs.push([x, y, A.x - A.uy * side * p.own, A.y + A.ux * side * p.own, 0]); p.goal = ['walk', q.e]; return; }
      const [zx, zy, a, long, deep] = b.zebra[q.e], c = this.curb(b, side); c.at(q.e ? c.len : 0, A); const s = (-A.uy * side) * cos(a) + (A.ux * side) * sin(a) > 0 ? 1 : -1, ux = cos(a) * s, uy = sin(a) * s, w = (random() - .5) * deep * .85, e = long / 2 + .95 + random() * random() * 1.8, f = long / 2 + 1.2;
      p.legs.push([x, y, zx + ux * e - uy * w, zy + uy * e + ux * w, 0], [zx + ux * e - uy * w, zy + uy * e + ux * w, zx - ux * f - uy * w, zy - uy * f + ux * w, 1]); p.goal = ['cross', q, -side]; p.b = b; p.side = side; return;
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
      if (p.with || p.mode === 'idle') continue; let pace = p.pace, push = 0;
      if (p.gate) { if (this.walkable(p.gate, p.long, p.pace)) p.gate = null; else pace = 0; }
      if (pace) for (const f of [.7, 1.9]) for (const o of net.get(key(p.x + p.ux * f, p.y + p.uy * f)) || []) { if (o === p || o.with === p) continue; const dx = o.x - p.x, dy = o.y - p.y, s = dx * p.ux + dy * p.uy, t = dy * p.ux - dx * p.uy; if (s > 0 && s < 2.6 && abs(t) < .72) { push += (t > 0 || t === 0 && p.d > o.d ? -1 : 1) * (.72 - abs(t)) * .8; if (s < .9 && (o.ux || 0) * p.ux + (o.uy || 0) * p.uy > .3) pace = min(pace, (o.v || 0) * .9); } }
      push = max(-.45, min(.45, push)); p.v += max(-1.4, min(.8, pace - p.v)); const step = p.v * STEP; p.moved = step; p.s += step * (p.mode === 'walk' ? p.dir : 1); p.d += step;
      if (p.mode === 'walk') {
        const [lo, hi] = this.band(p.b, p.side); let want = p.own; for (const [a, c, out] of this.round(p.b, p.side)) if (p.s > a - 2.2 && p.s < c + 2.2 && want < out + .35) want = min(hi + .1, out + .35); p.lat = max(lo - .3, min(hi + .2, p.lat + max(-.4, min(.4, want - p.lat)) + push * p.dir * p.side));
        const len = this.curb(p.b, p.side).len; if (p.dir > 0 ? p.s > len - .4 : p.s < .4) { p.s = max(0, min(len, p.s)); this.stand(p); p.legs = []; this.plan(p, p.b.end[p.dir > 0 ? 1 : 0], p.side, 'walk'); this.next(p); }
      } else { p.nudge = p.nudge * .85 + push; if (p.leg[4]) { const [, q] = p.goal; if (p.goal[0] === 'cross' && !p.gate && p.s > .3 && p.s < p.long - 1.1) q.b.walkers[q.e]++; } if (p.s >= p.long) { this.stand(p); this.next(p); } }
      this.stand(p);
    }
    for (const p of this.folk) { if (p.with) this.follow(p); else if (p.mode === 'idle') { p.moved = 0; this.stand(p); } p.h.shift(); p.h.push(p.now); p.ups.shift(); p.ups.push(p.up); }
  }
  /** On to the next stretch of the plan. */
  next(p) {
    if (p.lost) { p.mode = 'idle'; p.v = p.moved = 0; p.face = 0; p.s = max(0, min(p.s, this.curb(p.b, p.side).len)); return; }
    if (!p.legs.length) {
      const [what, q, side] = p.goal; if (what === 'walk') { p.mode = 'walk'; const l = this.curb(p.b, p.side); p.s = q ? l.len - .5 : .5; p.lat = p.own; return; }
      p.legs = []; p.side = side; this.plan(p, q, side, 'cross'); if (p.lost) return this.next(p);
    }
    const leg = p.legs.shift(); leg[0] = p.x; leg[1] = p.y; p.leg = leg; p.long = hypot(leg[2] - leg[0], leg[3] - leg[1]); p.s = 0; p.nudge = 0; p.mode = 'leg'; if (leg[4]) p.gate = p.goal[1];
  }
}
