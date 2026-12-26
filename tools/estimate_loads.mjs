// Estimates how many riders are aboard trains, hour by hour through the week.
//
// The MTA publishes estimated trips between every pair of stations by hour, but not riders per train.
// This sends each of those trips along its quickest route through the timetable, counts riders on every
// stretch of every line, and divides by the number of trains running there that hour. It repeats this
// with varied waits and with crowded trains made less attractive, so riders spread over the lines
// that would serve them, as they do in life.
//
// usage: node tools/estimate_loads.mjs OD_CSV_GZ STATIONS_JSON OUT_JSON
import fs from 'node:fs'; import zlib from 'node:zlib'; import readline from 'node:readline';
import { fork } from 'node:child_process';
import { Network } from '../site/js/network.js'; import { Timetable } from '../site/js/timetable.js';
const [odFile, stationFile, out, shard] = process.argv.slice(2), SHARDS = 4, ROUNDS = 10, json = f => JSON.parse(fs.readFileSync(f)), site = f => json(new URL('../site/data/' + f, import.meta.url));
const net = new Network(site('network.json')), tt = new Timetable(site('timetable.json'), net);
const cars = site('stations.json').cars, TRANSFER = 150, BOARD = 40, MAXWAIT = 900;

// --- complexes ---
const list = (v => Array.isArray(v) ? v : v.stations || Object.entries(v).map(([id, s]) => ({ id, ...s })))(json(stationFile));
const cx = new Map(); list.forEach((s, i) => cx.set(String(s.complex_id ?? s.id), i));
const members = list.map(s => (s.stops || s.stop_ids || s.gtfs_stop_ids).map(id => net.byId.get(id)?.i).filter(i => i !== undefined));

// --- edges: one per route, direction and pair of stops in a row ---
const edges = [], eidx = new Map(), count = {}, time = [];
for (const day of ['Weekday', 'Saturday', 'Sunday']) {
  const c = count[day] = [];
  for (const trip of tt.services[day]) {
    const { pattern: p, offsets: o } = tt.profiles[trip.profile];
    for (let i = 1; i < o.length; i++) {
      const k = `${p.route}|${p.dir}|${p.stops[i - 1]}|${p.stops[i]}`; let e = eidx.get(k);
      if (e === undefined) { eidx.set(k, e = edges.length); edges.push([p.route, p.dir, p.stops[i - 1], p.stops[i]]); time.push([0, 0]); }
      const h = Math.floor((trip.start + o[i - 1]) / 3600) % 24; (c[h] ||= new Map()).set(e, (c[h].get(e) || 0) + 1); time[e][0] += o[i] - o[i - 1]; time[e][1]++;
    }
  }
}
// Trains actually passing each stretch in each hour of the week; runs after midnight belong to the next day.
const passing = edges.map(() => new Float64Array(168));
for (let d = 0; d < 7; d++) for (const trip of tt.services[d < 5 ? 'Weekday' : d === 5 ? 'Saturday' : 'Sunday']) {
  const { pattern: p, offsets: o } = tt.profiles[trip.profile];
  for (let i = 1; i < o.length; i++) passing[eidx.get(`${p.route}|${p.dir}|${p.stops[i - 1]}|${p.stops[i]}`)][(d * 24 + Math.floor((trip.start + o[i - 1]) / 3600)) % 168]++;
}
const run = time.map(([a, b]) => a / b);
// Nodes: platforms (one per station), then "on board route r, direction d, at station s".
const S = net.stations.length, board = new Map(); const nodeOf = (r, d, s) => { const k = `${r}|${d}|${s}`; let n = board.get(k); if (n === undefined) board.set(k, n = S + board.size); return n; };
const ends = edges.map(([r, d, a, b]) => [nodeOf(r, d, a), nodeOf(r, d, b)]), N = S + board.size;
const near = Array.from({ length: S }, () => []); for (const m of members) for (const a of m) for (const b of m) if (a !== b) near[a].push(b);

const flow = edges.map(() => new Float64Array(168));
class Heap { constructor() { this.a = []; } push(k, v) { const a = this.a; let i = a.length; a.push([k, v]); while (i) { const p = (i - 1) >> 1; if (a[p][0] <= k) break; a[i] = a[p]; i = p; } a[i] = [k, v]; }
  pop() { const a = this.a, top = a[0], x = a.pop(); if (a.length) { let i = 0; for (;;) { let c = 2 * i + 1; if (c >= a.length) break; if (c + 1 < a.length && a[c + 1][0] < a[c][0]) c++; if (a[c][0] >= x[0]) break; a[i] = a[c]; i = c; } a[i] = x; } return top; } get size() { return this.a.length; } }

if (shard !== undefined) {
// --- demand[complex][hour of week] = Map(dest -> riders) kept as flat arrays ---
const demand = Array.from({ length: list.length * 168 }, () => null); let total = 0, lost = 0;
const lines = readline.createInterface({ input: fs.createReadStream(odFile).pipe(zlib.createGunzip()) }); let head = true;
for await (const l of lines) {
  if (head) { head = false; if (/[a-z]/i.test(l)) continue; }
  const [d, h, o, t, r] = l.split(','), a = cx.get(o), b = cx.get(t), v = +r; if (a === undefined || b === undefined || !members[a].length || !members[b].length) { lost += v; continue; }
  if (a === b) continue; const k = a * 168 + d * 24 + +h; (demand[k] ||= []).push(b, v); total += v;
}
console.log('trips', Math.round(total), 'not placed', Math.round(lost));

let served = 0, unserved = 0, seed = 7; const rand = () => (seed = seed * 16807 % 2147483647) / 2147483647;
const limit = edges.map(([r]) => { const c = cars[r[1] === 'X' ? r[0] : r]; return c[0] * c[1]; });
function work(day, days, h) {
  const n = count[day][h]; if (!n) return;
  const out = new Map(), wait = new Map();
  for (const [e, c] of n) out.set(ends[e][0], Math.max(out.get(ends[e][0]) || 0, c));
  const use = [...n.keys()].filter(e => n.get(e) >= out.get(ends[e][0]) * .3);       // nobody plans around a rare diversion
  for (const e of use) wait.set(ends[e][0], (wait.get(ends[e][0]) || 0) + n.get(e));
  const A = [], B = [], W = [], V = [], add = (a, b, w, e) => { A.push(a); B.push(b); W.push(w); V.push(e); };
  for (const e of use) add(ends[e][0], ends[e][1], run[e], e);
  for (const [k, m] of board) { const st = +k.split('|')[2]; add(m, st, 10, -1); if (wait.has(m)) add(st, m, Math.min(MAXWAIT, 1800 / wait.get(m)), -2); }
  for (let st = 0; st < S; st++) for (const b of near[st]) add(st, b, TRANSFER, -1);
  const E = A.length, start = new Int32Array(N + 1), order = [...A.keys()].sort((x, y) => A[x] - A[y]); for (const x of A) start[x + 1]++; for (let i = 0; i < N; i++) start[i + 1] += start[i];
  const to = Int32Array.from(order, i => B[i]), via = Int32Array.from(order, i => V[i]), base = Float64Array.from(order, i => W[i]), cost = new Float64Array(E), here = new Float64Array(edges.length);
  const D = new Float64Array(N), from = new Int32Array(N), by = new Int32Array(N), done = new Uint8Array(N), load = new Float64Array(N);
  for (let round = 0; round < ROUNDS; round++) {
    for (let i = 0; i < E; i++) {
      const e = via[i];
      if (e >= 0) { const full = round ? here[e] / round / days.length / n.get(e) / limit[e] : 0; cost[i] = base[i] * (.92 + .16 * rand()) * (1 + .9 * Math.min(8, full ** 3)); }
      else cost[i] = e === -2 ? base[i] * (.3 + 1.4 * rand()) + BOARD : base[i];
    }
    for (let o = 0; o < list.length; o++) {
      const want = days.map(d => demand[o * 168 + d * 24 + h]); if (!want.some(Boolean)) continue;
      D.fill(Infinity); from.fill(-1); by.fill(-1); done.fill(0); const seq = [], q = new Heap();
      for (const st of members[o]) { D[st] = 0; q.push(0, st); }
      while (q.size) { const [d, m] = q.pop(); if (done[m]) continue; done[m] = 1; seq.push(m); for (let i = start[m]; i < start[m + 1]; i++) { const t = to[i], w = d + cost[i]; if (w < D[t]) { D[t] = w; from[t] = m; by[t] = via[i]; q.push(w, t); } } }
      days.forEach((d, di) => {
        const list = want[di]; if (!list) return; load.fill(0);
        for (let i = 0; i < list.length; i += 2) { let best = -1; for (const st of members[list[i]]) if (D[st] < Infinity && (best < 0 || D[st] < D[best])) best = st; if (best < 0) unserved += list[i + 1] / ROUNDS; else { load[best] += list[i + 1]; served += list[i + 1] / ROUNDS; } }
        for (let i = seq.length - 1; i >= 0; i--) {
          const m = seq[i], v = load[m]; if (!v || from[m] < 0) continue; load[from[m]] += v; const e = by[m];
          if (e >= 0) { here[e] += v; const later = Math.min(5, D[from[m]] / 3600), k = Math.floor(later), f = later - k, t = d * 24 + h + k; flow[e][t % 168] += v * (1 - f) / ROUNDS; flow[e][(t + 1) % 168] += v * f / ROUNDS; }
        }
      });
    }
  }
}
const jobs = []; for (let h = 0; h < 24; h++) jobs.push(['Weekday', [0, 1, 2, 3, 4], h], ['Saturday', [5], h], ['Sunday', [6], h]);
jobs.filter((_, i) => i % SHARDS === +shard).forEach(j => work(...j));
await new Promise(sent => process.send({ flow: flow.map(f => [...f]), served, unserved }, sent)); process.exit();     // a worker must stop here, or it would start workers of its own
}
let served = 0, unserved = 0;
await Promise.all([...Array(SHARDS).keys()].map(i => new Promise((ok, no) => {
  const c = fork(new URL(import.meta.url), [odFile, stationFile, out, i], { execArgv: ['--max-old-space-size=3500'] });
  c.on('message', m => { m.flow.forEach((f, e) => f.forEach((v, t) => flow[e][t] += v)); served += m.served; unserved += m.unserved; ok(); }); c.on('exit', code => code && no(new Error('exit ' + code)));
})));
// --- riders per train ---
// Trains on a rare diversion carry what the usual trains leaving that stop carry.
const main = new Map(); edges.forEach(([r, d, a], e) => { const k = `${r}|${d}|${a}`; main.set(k, [...(main.get(k) || []), e]); });
const rows = []; let peak = [0], sum = 0, n = 0;
edges.forEach(([r, d, a, b], e) => {
  const smooth = (x, t) => x[(t + 167) % 168] * .5 + x[t] + x[(t + 1) % 168] * .5;     // softens hours when a service starts or stops
  const v = Array.from({ length: 168 }, (_, t) => {
    const c = passing[e][t]; if (!c) return 0; let x = e, m = c;
    for (const y of main.get(`${r}|${d}|${a}`)) { const w = passing[y][t]; if (w > m && c < w * .3) { x = y; m = w; } }
    const per = Math.round(smooth(flow[x], t) / smooth(passing[x], t));
    if (per > peak[0]) peak = [per, r, net.stations[a].name, net.stations[b].name, t]; sum += per * c; n += c; return per;
  });
  if (v.some(Boolean) && r !== 'SI') rows.push([r, d, net.stations[a].id, net.stations[b].id, v]);
});
fs.writeFileSync(out, JSON.stringify(rows));
console.log({ served: Math.round(served), unserved: Math.round(unserved), segments: rows.length, meanLoad: Math.round(sum / n), peak, MB: +(fs.statSync(out).size / 1e6).toFixed(2) });
const tops = rows.map(r => [Math.max(...r[4].slice(0, 120)), r[0], net.byId.get(r[2]).name, net.byId.get(r[3]).name]).sort((a, b) => b[0] - a[0]); console.log(tops.filter((x, i, a) => a.findIndex(y => y[1] === x[1]) === i).slice(0, 24).map(x => x.join(' | ')).join('\n'));
