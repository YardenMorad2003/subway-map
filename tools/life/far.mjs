// Writes site/data/v/: where cars park and drive in each square, for the cars seen from the air (site/js/far-cars.js). It takes both from what is drawn close by, so that a row of cars stays the same when one comes down.
//   node tools/life/far.mjs            all squares, about 75 seconds; run it again after site/data/g/, o/ or cars.json has changed. The packed form is described in site/js/far-cars-data.js.
import fs from 'node:fs'; import zlib from 'node:zlib'; import { register } from 'node:module';
const root = new URL('../../site/', import.meta.url); register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) { return s === 'three' ? { url: '${root}vendor/three.module.js', shortCircuit: true } : n(s, c); }`));
const { streets } = await import(root + 'js/street-shapes.js'), { unzip } = await import(root + 'js/shapes.js'), { Things } = await import(root + 'js/things.js'), { make } = await import(root + 'js/cars.js'), { Moves, busy, island } = await import(root + 'js/life-moves.js'), { paved } = await import(root + 'js/life-ways.js'), D = await import(root + 'js/far-cars-data.js');
const { CELL, TINTS, MANY, TURN, HOUR, PACE, SLOW, ON, REST, BEGIN, END, CAR, SUV, VAN, BOX, BUS, drives } = D, FILES = 6, { hypot, abs, min, max, round, floor, atan2, PI } = Math, read = f => fs.existsSync(f) ? JSON.parse(fs.readFileSync(f)) : {};
const SHAPE = { sedan: CAR, hatch: CAR, taxisedan: CAR, cross: SUV, large: SUV, minivan: SUV, police: SUV, taxi: SUV, taxivan: SUV, pickup: SUV, van: VAN, oldvan: VAN, steps: VAN, box: BOX, garbage: BOX, school: BUS, bus: BUS };
const rgb = TINTS.map(t => [1, 3, 5].map(i => parseInt(t.slice(i, i + 2), 16))), looks = new Map(), look = (kind, seed) => { const k = kind * 256 + seed; let v = looks.get(k); if (v === undefined) { const m = make(kind, seed, true); let best = 1e9, to = 0; rgb.forEach((c, i) => { const d = hypot(c[0] - m.rgb[0], c[1] - m.rgb[1], c[2] - m.rgb[2]); if (d < best) { best = d; to = i; } }); looks.set(k, v = SHAPE[m.name] * MANY + to); } return v; };
const none = { unlight() {}, was: {}, glow: { attributes: { position: null } }, lights: { add() {}, remove() {} }, gleam: null };

const squares = new Map(); for (const f of fs.readdirSync(new URL('data/g/', root))) {
  const g = read(new URL('data/g/' + f, root)), o = read(new URL('data/o/' + f, root)); for (const k of Object.keys(g)) {
    const [i, j] = k.split('_').map(Number), v = streets(await unzip(g[k])), c = { i, j, n: 0, zone: o[k + 'z'] ? await unzip(o[k + 'z']) : null }; Things.prototype.fill.call(none, c, o[k] ? await unzip(o[k]) : new Uint8Array(0), v.along);
    const here = new Map(); for (let q = 0; q < c.n; q++) if (c.kind[q] > 8 && c.kind[q] < 14) here.set(c.spot[q * 3] + ' ' + -c.spot[q * 3 + 1], q);
    // Cars come curb by curb. A row ends where the next car is not straight ahead.
    const rows = []; let row = null, last = null; for (let q = 0; q < v.along.length; q += 5) {
      const t = here.get(v.along[q + 1] + ' ' + v.along[q + 2]); if (t === undefined || v.along[q] < 9) continue; const x = v.along[q + 1], y = v.along[q + 2], one = { x, y, turn: v.along[q + 3], look: look(c.kind[t], c.seed[t]) };
      if (last) { const dx = x - last.x, dy = y - last.y, d = hypot(dx, dy), u = Math.cos(last.turn), w = Math.sin(last.turn); if (d > 25 || abs(dy * u - dx * w) > .1 + d * .03 || abs(Math.sin(one.turn - last.turn)) > .06 || row.length > 254) row = null; } if (!row) rows.push(row = []); row.push(one); last = one;
    }
    const what = paved(v), road = new Uint8Array(CELL / 2 * CELL / 2 / 8); for (let x = 0; x < CELL / 2; x++) for (let y = 0; y < CELL / 2; y++) if (what(x * 2 + 1, y * 2 + 1) & 4) { const n = x * CELL / 2 + y; road[n >> 3] |= 1 << (n & 7); }
    squares.set(k, { rows, ways: v.ways, runs: [], trips: [], road, things: { start: c.start, kind: c.kind, spot: c.spot, seed: c.seed } });
  }
}

// Lanes, joined across the crossings, so that cars drive on from block to block and from square to square.
const moves = new Moves({ cells: new Map([...squares].map(([k, s]) => [k, { ways: s.ways }])) }, { cells: new Map([...squares].map(([k, s]) => [k, s.things])) }, false); moves.learn();
const lanes = []; for (const b of moves.blocks) b.lanes.forEach(([, , sort], i) => { if (sort === 2) return; const l = moves.lane(b, i), p = l.p, n = p.length; if (l.len > 6) lanes.push({ p, coach: sort === 1, main: b.main, to: l.to, halt: b.halt[l.to.e], buses: b.lanes.some(q => q[2] === 1), beside: b.lanes.filter(q => q[2] === 0 && q[1] === b.lanes[i][1]).length || 1, two: b.lanes.filter(q => q[2] !== 2 && q[1] === b.lanes[i][1]).length > 1, len: l.len, a0: atan2(p[3] - p[1], p[2] - p[0]), a1: atan2(p[n - 1] - p[n - 3], p[n - 2] - p[n - 4]), next: null, before: null }); });
// Where the lanes of a block are not known, those before and behind it are joined if all between them is road.
const REACH = 330, road = (x, y) => { const i = floor(x / CELL), j = floor(y / CELL), s = squares.get(i + '_' + j), n = floor((x - i * CELL) / 2) * CELL / 2 + floor((y - j * CELL) / 2); return s ? s.road[n >> 3] >> (n & 7) & 1 : 0; }, open = (x0, y0, x1, y1) => { const n = Math.ceil(hypot(x1 - x0, y1 - y0) / 4); let good = 0; for (let k = 0; k <= n; k++) good += road(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n); return good > n * .93; };
const net = new Map(), key = (x, y) => floor(x / REACH) * 100000 + floor(y / REACH), pairs = []; for (const l of lanes) { const k = key(l.p[0], l.p[1]); if (!net.has(k)) net.set(k, []); net.get(k).push(l); }
for (const l of lanes) { const x = l.p.at(-2), y = l.p.at(-1), u = Math.cos(l.a1), v = Math.sin(l.a1); for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const o of net.get(key(x + i * REACH, y + j * REACH)) || []) { const dx = o.p[0] - x, dy = o.p[1] - y, on = dx * u + dy * v, off = abs(dy * u - dx * v), bend = abs(atan2(Math.sin(o.a0 - l.a1), Math.cos(o.a0 - l.a1))); if (o !== l && l.coach === o.coach && on > -1.5 && (on < 75 ? off < 1.6 + on * .06 && bend < .3 : on < REACH && off < 3.2 && bend < .12 && open(x, y, o.p[0], o.p[1]))) pairs.push([on + off * 9 + bend * 40, l, o]); } }
pairs.sort((a, b) => a[0] - b[0]); for (const [, a, b] of pairs) if (!a.next && !b.before) { a.next = b; b.before = a; }
/** Leaves out the points that hardly bend a line: the numbers of those that stay. */
const plain = p => { const keep = new Set([0, p.length - 1]), go = (a, b) => { const [ax, ay] = p[a], [bx, by] = p[b], l = hypot(bx - ax, by - ay) || 1; let far = .6, at = 0; for (let i = a + 1; i < b; i++) { const d = abs((p[i][0] - ax) * (by - ay) - (p[i][1] - ay) * (bx - ax)) / l; if (d > far) { far = d; at = i; } } if (at) { keep.add(at); go(a, at); go(at, b); } }; go(0, p.length - 1); return [...keep].sort((a, b) => a - b); };

// How many cars an hour a lane carries at the busiest time: our estimate for every street of the city, site/data/cars.json, which rests on the traffic counts. Shared out evenly among the lanes of one direction.
const raw = read(new URL('data/cars.json', root)), bytes = t => new Uint8Array(Buffer.from(t, 'base64')), counted = new Map(), GRID = 100, grid = (x, y) => floor(x / GRID) * 100000 + floor(y / GRID); {
  const P = new Int16Array(bytes(raw.pieces).buffer), shape = bytes(raw.shape), shapes = bytes(raw.shapes), level = bytes(raw.level), ahead = bytes(raw.forward), mph = bytes(raw.mph); let k = 0; bytes(raw.count).forEach((c, i) => {
    let peak = 0; for (let h = 24; h < 120; h++) peak = max(peak, (shapes[shape[i] * 168 + h] / 255) ** 2); peak *= raw.shapeScale * Math.exp(level[i] / 255 * Math.log(1e4));
    for (let j = c & 63; j--; k++) { const [ax, ay, bx, by] = P.subarray(k * 4, k * 4 + 4), l = hypot(bx - ax, by - ay); if (l < 3) continue; const one = { ax, ay, l, u: (bx - ax) / l, v: (by - ay) / l, on: peak * ahead[i] / 255, back: peak * (1 - ahead[i] / 255), pace: mph[i] * .44704 }; for (let s = 0; s <= l; s += 50) { const q = grid(ax + one.u * s, ay + one.v * s); if (!counted.has(q)) counted.set(q, new Set()); counted.get(q).add(one); } }
  });
}
let known = 0, unknown = 0; const street = l => {
  const m = floor(l.p.length / 4) * 2, x = (l.p[m] + l.p[m - 2]) / 2, y = (l.p[m + 1] + l.p[m - 1]) / 2, u = Math.cos(l.a0), v = Math.sin(l.a0); let best = 17, got = null; for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const c of counted.get(grid(x + i * GRID, y + j * GRID)) || []) {
    const along = c.u * u + c.v * v, s = (x - c.ax) * c.u + (y - c.ay) * c.v; if (abs(along) < .9) continue; const d = abs((y - c.ay) * c.u - (x - c.ax) * c.v) + max(0, -s, s - c.l), n = along > 0 ? c.on : c.back; if (n > 0 && d < best) { best = d; got = [n, c.pace]; } }
  if (got === null) { unknown++; return [(l.main ? 160 : 60) + 300 * busy(x, y), 5.4]; } known++; return [got[0] / l.beside, got[1]];
};

// The timetable. Lights turn green every TURN seconds, so the traffic of a lane repeats after that time: each of its cars drives from red light to red light, waits behind those that came before it, and goes on when the light that things.js draws turns green and there is room behind the next one.
const GAP = 2, GREEN = [1.5, 28], hash = (a, b) => { const v = Math.sin(a * 12.9898 + b * 78.233) * 43758.5453; return v - floor(v); };
const LONG = { [CAR]: 4.7, [SUV]: 4.7, [VAN]: 5.7, [BOX]: 7.2, [BUS]: 12.2 }, CAB = 9, [WHITE, BLACK, GRAY] = [0, 1, 2];
/** Which vehicle one of a lane's cars is, by lot: in Manhattan every third a yellow cab. The colour of a private car (tint 0) is left to the picture. */
const pick = (town, main, r) => { if (main && r < .035) return BUS * MANY; const q = (r * 7.31) % 1; return town ? q < .30 ? (q < .1 ? CAR : SUV) * MANY + CAB : q < .50 ? CAR * MANY : q < .85 ? SUV * MANY : q < .945 ? VAN * MANY : BOX * MANY : q < .02 ? SUV * MANY + CAB : q < .42 ? CAR * MANY : q < .86 ? SUV * MANY : q < .95 ? VAN * MANY : BOX * MANY; };
function timetable({ stops, end, pace, looks, seed }) {
  const N = looks.length, long = looks.map(k => LONG[floor(k / MANY)]), passed = stops.map(() => []), trips = [], since = (t, p) => (((t / TURN + p) % 1) + 1) % 1 * TURN;
  for (let j = 0; j < 45 * N; j++) {
    const c = j % N, own = long[c], hops = []; let t = floor(j / N) * TURN + TURN * (c + .75 * hash(seed, c)) / N, s = 0, rest = 0; const pass = [];
    for (let k = 0; k < stops.length; k++) {
      const { at, phase, halt } = stops[k], here = passed[k], before = here.at(-1), there = t + (at - s) / pace + rest; let p = max(there, before ? before.t + before.long / 8.5 + 1.3 : 0);
      for (let n = 0; n < 20; n++) {
        const was = p; if (phase !== null) { const g = since(p, phase); if (g < GREEN[0]) p += GREEN[0] - g; else if (g > GREEN[1]) p += TURN - g + GREEN[0]; } else if (halt && !n) p = max(p, there + 2.4);
        const next = stops[k + 1]; if (next) { let room = next.at - next.from - own - 1; const on = p + (next.from - at) / pace; for (let q = passed[k + 1].length - 1, all = passed[k + 1]; q >= 0 && all[q].t > on; q--) if ((room -= all[q].long + GAP) < 0) { p = max(p, all[q].t - (next.from - at) / pace + .6); break; } }
        if (p === was) break;
      }
      if (p - there > 1.4) {
        let ahead = .8; for (let q = here.length - 1; q >= 0 && here[q].t > there - ahead / pace; q--) ahead += here[q].long + GAP; const spot = at - ahead - own / 2;
        if (spot > s + 2) { const move = (spot - s) / pace + rest + SLOW, go = max(t + move + .2, p - (at - spot) / (pace * .62) - .7); hops.push({ t, s, to: spot, move, stay: go - t }); t = go; s = spot; rest = SLOW; } else if (hops.length) { const last = hops.at(-1), go = max(t, p - (at - s) / (pace * .62) - .7); last.stay += go - t; t = go; rest = SLOW; }
      } else if (p - there > .4 || at - s > pace * 45) { hops.push({ t, s, to: at, move: p - t, stay: p - t }); t = p; s = at; rest = 0; }
      here.push({ t: p, long: own }); pass.push(p); if (here.length > 60) here.splice(0, 30);
    }
    for (; end - s > .5;) { const to = min(end, s + pace * 45), move = (to - s) / pace + rest; hops.push({ t, s, to, move, stay: move }); t += move; s = to; rest = 0; }
    trips.push({ hops, pass }); if (j >= 6 * N && c === N - 1) { let off = 0; for (let q = 0; q < N; q++) trips[j - q].pass.forEach((v, k) => off = max(off, abs(v - trips[j - q - N].pass[k] - TURN))); if (off < .1) return trips.slice(-N).map((v, c) => ({ look: looks[c], hops: v.hops.map(h => ({ ...h, t: h.t - floor(j / N) * TURN })) })); }
  } return null;   // more cars than the lane can take
}

const done = new Set(); let chains = 0, metres = 0, going = 0, driving = 0, waiting = 0, fewer = 0, wish = 0, real = 0; const paces = PACE.map(() => 0); const chain = first => {
  const p = [], all = [], ends = []; for (let l = first; l && !done.has(l); l = l.next) { done.add(l); all.push(l); const from = p.length; for (let i = 0; i < l.p.length; i += 2) p.push([l.p[i], l.p[i + 1]]); ends.push([from, p.length - 1]); } const long = all.reduce((s, l) => s + l.len, 0); if (long < 45) return; chains++; metres += long;
  const most = of => all.reduce((s, l) => s + (l[of] ? l.len : -l.len), 0) > 0, main = most('main') || long > 700 && most('two'), coach = first.coach, keep = plain(p), line = keep.map(i => p[i]), S = [0], seed = p[0][0] * 1.7 + p[0][1] * 2.3; for (let i = 1; i < line.length; i++) S.push(S.at(-1) + hypot(line[i][0] - line[i - 1][0], line[i][1] - line[i - 1][1]));
  const spot = i => { let k = keep.findIndex(v => v >= i); if (keep[k] === i) return S[k]; const [ax, ay] = line[k - 1]; return min(S[k], S[k - 1] + hypot(p[i][0] - ax, p[i][1] - ay)); }, end = S.at(-1), stops = all.map((l, k) => ({ from: spot(ends[k][0]), at: spot(ends[k][1]) - .5, phase: moves.phase(l.to), halt: l.halt })); stops.forEach((q, k) => { if (k) q.from = min(q.from, stops[k - 1].at + 24); });   // where a lane is missing behind a crossing, cars can stand all the same
 
  const per = all.map(street), flows = all.map((l, i) => coach ? island(l.p[0], l.p[1]) ? 44 : 16 : per[i][0]), due = long / all.reduce((s, l, i) => s + l.len / per[i][1], 0), sorted = all.map((l, i) => [flows[i], l.len]).sort((a, b) => a[0] - b[0]); let sum = 0, top = 0; for (const [f, len] of sorted) { sum += len; top = f; if (sum > long * .85) break; }
  const town = island(...p[p.length >> 1]), mean = v => v.reduce((s, c) => s + c.hops.at(-1).to - c.hops[0].s, 0) / v.reduce((s, c) => s + c.hops.reduce((t, h) => t + h.stay, 0), 0); let kind = +!main, N = max(1, min(13, Math.ceil(top * TURN / 3600 - .15))), cars = null; for (; N > 0 && !cars; N--) { const looks = Array.from({ length: N }, (_, c) => coach ? BUS * MANY : pick(town, main && !first.buses, hash(seed + c * 3.7, 5))), at = q => timetable({ stops, end, pace: PACE[q], seed, looks }); cars = at(kind); if (!cars) { fewer++; continue; }
    for (let q = kind + 1; q < PACE.length && mean(cars) > due * 1.05; q++) { const slow = at(q); if (!slow) continue; if (abs(mean(slow) - due) < abs(mean(cars) - due)) { cars = slow; kind = q; } } break; } if (!cars) return; wish += long / due; real += long / mean(cars); paces[kind] += long;
  const share = i => { let k = all.findIndex((_, k) => stops[k].at >= i); if (k < 0) k = all.length - 1; return min(1, flows[k] * TURN / 3600 / N); };
  for (const c of cars) for (const h of c.hops) { going++; driving += h.move; waiting += h.stay - h.move; }
  // The road in straight pieces, square by square; with each run of pieces in one square go the cars that pass there.
  let part = null; const close = () => { if (!part) return; const { s, a, b } = part, had = s.trips.length; part.cars = cars.map((c, n) => { const h0 = c.hops.findIndex(h => h.to >= a), h1 = c.hops.findLastIndex(h => h.s < b); return h0 < 0 || h1 < h0 ? { look: c.look, hops: [] } : { look: c.look, first: h0 === 0, last: h1 === c.hops.length - 1, rest: h0 > 0 && c.hops[h0 - 1].stay > c.hops[h0 - 1].move + .1, s: c.hops[h0].s - a, hops: c.hops.slice(h0, h1 + 1) }; }); s.trips.push(part); part = null; };
  for (let i = 1; i < line.length; i++) { const [ax, ay] = line[i - 1], [bx, by] = line[i], l = S[i] - S[i - 1], n = Math.ceil(l / 320); for (let k = 0; k < n; k++) {
    const at = t => [ax + (bx - ax) * t, ay + (by - ay) * t], [x0, y0] = at(k / n), [x1, y1] = at((k + 1) / n), i_ = floor((x0 + x1) / 2 / CELL), j_ = floor((y0 + y1) / 2 / CELL), s = squares.get(i_ + '_' + j_), a = S[i - 1] + l * k / n, b = S[i - 1] + l * (k + 1) / n;
    if (!s) { close(); continue; } if (l < .05) continue; const goes = part?.s === s; if (!goes) { close(); part = { s, a, kind, chain: chains }; } part.b = b; s.runs.push([x0, y0, x1, y1].map((v, c) => round((v - (c % 2 ? j_ : i_) * CELL + 1000) * 16)).concat(goes ? ON : 0, round(share((a + b) / 2) * 255))); } } close();
}; for (const l of lanes) if (!l.before) chain(l); for (const l of lanes) if (!done.has(l)) chain(l);

const files = new Map(); let cars = 0, runs = 0; for (const [k, s] of squares) {
  const [i, j] = k.split('_').map(Number), columns = [], one = a => columns.push(Uint8Array.from(a)), two = a => { one(a.map(v => v & 255)); one(a.map(v => v >> 8 & 255)); }, R = s.rows.map(r => { const a = r.at(-1), b = r[0], flat = r.length < 2, way = flat ? b.turn : atan2(a.y - b.y, a.x - b.x); return { r, way: round((way / 2 / PI + 2) * 4096) & 4095 }; });
  two(R.map(q => min(65535, max(0, round(q.r[0].x * 16))))); two(R.map(q => min(65535, max(0, round(q.r[0].y * 16))))); two(R.map(q => q.way)); one(R.map(q => q.r.length));
  const gaps = [], look = []; for (const { r, way } of R) { const u = Math.cos(way / 4096 * 2 * PI), v = Math.sin(way / 4096 * 2 * PI); let at = 0; for (const c of r) { const s = (c.x - r[0].x) * u + (c.y - r[0].y) * v, g = min(255, max(0, round(s * 5 - at))); at += g; gaps.push(g); look.push(c.look + (Math.cos(c.turn) * u + Math.sin(c.turn) * v < 0 ? 128 : 0)); } } one(gaps); one(look);
  const starts = s.runs.filter(r => !(r[4] & ON)); for (const c of [4, 5]) one(s.runs.map(r => r[c])); for (const c of [2, 3]) two(s.runs.map(r => r[c])); for (const c of [0, 1]) two(starts.map(r => r[c])); cars += gaps.length; runs += s.runs.length;
  const T = s.trips.flatMap(t => t.cars), tick = v => round(v * 10), half = v => round(v * 2), G = s.trips.flatMap(t => t.cars.flatMap(c => c.hops.map((h, i) => { const far = half(h.to) - half(h.s), wait = round((h.t + h.stay) * 5) - round((h.t + h.move) * 5), rest = i ? c.hops[i - 1].stay > c.hops[i - 1].move + .1 : c.rest; return [far, tick(h.move) - tick(drives(far / 2, PACE[t.kind], rest, wait)) + 100, wait]; }))), full = T.filter(t => t.hops.length); if (s.trips.length !== starts.length) throw Error(k); one(s.trips.map(t => t.cars.length)); one(s.trips.map(t => t.kind)); two(s.trips.map(t => t.chain % 65536)); one(T.map(t => t.look)); one(T.map(t => (t.rest ? REST : 0) | (t.first ? BEGIN : 0) | (t.last ? END : 0))); one(T.map(t => { if (t.hops.length > 255) throw Error('hops'); return t.hops.length; })); two(full.map(t => tick(((t.hops[0].t % HOUR) + HOUR) % HOUR) % (HOUR * 10))); two(full.map(t => half(t.s + 2000)));
  for (const c of [0, 1, 2]) two(G.map(h => { if (h[c] < 0 || h[c] > 65535) throw Error(`${k}: ${h}`); return h[c]; }));
  const b = Buffer.concat([Buffer.from(new Uint32Array([R.length, gaps.length, s.runs.length, starts.length]).buffer), ...columns.map(c => Buffer.from(c))]), f = `${floor(i / FILES)}_${floor(j / FILES)}`; if (!files.has(f)) files.set(f, {}); files.get(f)[k] = zlib.deflateRawSync(b, { level: 9 }).toString('base64');
}
for (const f of fs.readdirSync(new URL('data/v/', root))) for (const [k, v] of Object.entries(read(new URL('data/v/' + f, root)))) if (!squares.has(k)) { const q = f.slice(0, -5); if (!files.has(q)) files.set(q, {}); files.get(q)[k] = v; }   // New Jersey, by jersey.py
fs.rmSync(new URL('data/v/', root), { recursive: true, force: true }); fs.mkdirSync(new URL('data/v/', root)); let size = 0; for (const [f, v] of files) { const t = JSON.stringify(v); size += t.length; fs.writeFileSync(new URL(`data/v/${f}.json`, root), t); }
console.log(`${squares.size} squares in ${files.size} files, ${(size / 1024).toFixed(0)} KB: ${cars} parked cars, ${chains} lanes of ${(metres / 1000).toFixed(0)} km in ${runs} stretches; ${known} lanes with a count, ${unknown} without; ${going} hops, ${(waiting / (driving + waiting) * 100).toFixed(0)}% of the time at red lights, ${((driving + waiting) / TURN).toFixed(0)} cars on the road at the busiest hour; ${fewer} times too many cars; ${(metres / real * 2.237).toFixed(1)} miles an hour where ${(metres / wish * 2.237).toFixed(1)} are due, paces ${paces.map(v => (v / metres * 100).toFixed(0) + '%')}`);
