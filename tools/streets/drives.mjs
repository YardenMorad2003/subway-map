// Gives lanes to the streets of the city that had none, and writes them to site/data/drives.json (loaded with pave.json, on computers only; read by drives() in site/js/life-ways.js).
//   node --max-old-space-size=9000 tools/streets/drives.mjs WORK site/data [5_-6]      (four minutes; with the name of a square only that one, printed and not written. WORK/raw/mid.geojson, see fetch.sh. After pack.py, painted.py, bus.mjs and more.mjs; then tools/life/far.mjs)
// Cars, parked cars, lamps and walkers go by the lanes and curbs that lines.py worked out. It leaves out streets with an island in the middle, very wide ones and pieces whose curbs change: one kilometre in nine had nobody on it
// (Ocean Avenue, Webster Avenue, half of the Grand Concourse). Here each of them is walked every 4 m along the city's centre line and its bed measured from curb to curb, on each side of an island by itself.
// Known, from the city's list: how many lanes, which way they run, on how many sides cars park. Worked out: where each lane lies, by the paint where there is some (also that of lanes.json), else shared out evenly.
// Each street from crossing to crossing is one row of numbers: how many follow; flags (1, 2 cars park on the left, right; 4, 8 an island is on the left, right; 16, 32 they park beyond a bike lane there); how wide the bed is, in decimetres;
// how many lanes, and for each its middle in decimetres to the left of the middle of the bed and who drives there (life-ways.js: 0 everyone, 1 buses, 2 bikes; + 4 against the line); then the middle of the bed as x, y from the square's corner, in decimetres, each point after the first as the step from the one before.
import fs from 'fs'; import zlib from 'zlib';
import { BIKE, DASH, DOUBLE, FACE, GREEN, HATCH, LADDER, LINES, RED, SOLID, STOP, ZEBRA, streets } from '../../site/js/street-shapes.js'; import { paved } from '../../site/js/life-ways.js'; import { bytes } from '../../site/js/bytes.js';

const [work, data, only] = process.argv.slice(2), CELL = 2000, NET = 25, STEP = 4, REACH = 26, { floor, round, hypot, abs, min, max, atan2, cos, sin, PI, ceil, sign } = Math;
const read = f => JSON.parse(fs.readFileSync(f)), at = (x, y) => floor(x / NET) + '_' + floor(y / NET), put = (m, k, v) => m.get(k)?.push(v) || m.set(k, [v]);
const taken = [], tips = new Map(), edges = new Map(), paint = new Map(), across_ = new Map(), roads = new Map(), pave = read(data + '/pave.json'), more = read(data + '/lanes.json');
const line = (kind, x, y, a, l, w) => { const u = cos(a), v = sin(a), n = max(1, ceil(l / 3)); for (let k = 0; k <= n; k++) { const s = l * (k / n - .5); put(paint, at(x + u * s, y + v * s), { x: x + u * s, y: y + v * s, a, kind, w }); } };
/** The end of a street at (x, y), seen from (ax, ay): the bed of the crossing goes on from there. */
const tip = (ax, ay, x, y, half) => { const l = hypot(x - ax, y - ay) || 1, t = { x, y, u: (x - ax) / l, v: (y - ay) / l, half }; put(tips, at(x, y), t); return t; };
for (const f of fs.readdirSync(data + '/g')) for (const [k, text] of Object.entries(read(data + '/g/' + f))) {
  if (only && k !== only) continue; const s = streets(new Uint8Array(zlib.inflateRawSync(bytes(text)))), { position: P, about: A, place, sort } = s, [i, j] = k.split('_').map(Number), X = i * CELL, Y = j * CELL;
  for (let i = 0; i < A.length / 4; i++) if (A[i * 4] === FACE) { const e = [P[i * 3] + X, Y - P[i * 3 + 2], P[i * 3 + 3] + X, Y - P[i * 3 + 5]], n = ceil(hypot(e[2] - e[0], e[3] - e[1]) / 10), seen = new Set(); for (let q = 0; q <= n; q++) seen.add(at(e[0] + (e[2] - e[0]) * q / n, e[1] + (e[3] - e[1]) * q / n)); for (const t of seen) put(edges, t, e); i += 3; }
  for (let i = 0; i < sort.length; i += 4) {
    const [x, y, a, l] = [place[i] + X, place[i + 1] + Y, place[i + 2], place[i + 3]]; if (sort[i + 1] > 5 && sort[i] !== STOP) continue;
    if ([SOLID, DASH, DOUBLE, GREEN, RED, BIKE, HATCH].includes(sort[i])) line(sort[i], x, y, a, l, sort[i + 1]); else if ([STOP, ZEBRA, LINES, LADDER].includes(sort[i])) put(across_, at(x, y), { x, y, a, l, deep: sort[i + 1], stop: sort[i] === STOP });
  }
  for (let b = pave.bus?.[k] || [], i = 0; i < b.length; i += 4) line(RED, b[i] / 10 + X, b[i + 1] / 10 + Y, b[i + 3] / 256 * PI, b[i + 2] / 10, 3);
  for (let b = more[k] || [], i = 0; i < b.length; i += 6) line(b[i], b[i + 1] / 10 + X, b[i + 2] / 10 + Y, b[i + 4] / 2048 * PI, b[i + 3] / 10, b[i + 5] / 20);
  for (const w of s.ways) { const p = w.p, n = p.length; tip(p[2] + X, p[3] + Y, p[0] + X, p[1] + Y, w.wide / 2); tip(p[n - 4] + X, p[n - 3] + Y, p[n - 2] + X, p[n - 1] + Y, w.wide / 2); }
  const what = paved(s), on = new Uint8Array(CELL * CELL);
  for (const w of s.ways) taken.push([w.p.map((v, q) => v + (q % 2 ? Y : X)), w.wide / 2 + .5]);
  roads.set(k, [on, what]);
}
// 2: a lane is there already; 3: within 20 m of the end of one, that is mostly the crossing. Streets reach over the edge of their square, so this waits until all are read.
for (const [p, h] of taken) for (let i = 2; i < p.length; i += 2) { const [ax, ay, bx, by] = p.slice(i - 2, i + 2), l = hypot(bx - ax, by - ay) || 1, u = (bx - ax) / l, v = (by - ay) / l, before = i === 2 ? 20 : 1, after = i === p.length - 2 ? 20 : 1, r = h + 20;
  for (let y = floor(min(ay, by) - r); y < max(ay, by) + r; y++) for (let x = floor(min(ax, bx) - r); x < max(ax, bx) + r; x++) { const dx = x + .5 - ax, dy = y + .5 - ay, q = dx * u + dy * v; if (!(q > -before && q < l + after && abs(dy * u - dx * v) < h)) continue; const on = roads.get(floor(x / CELL) + '_' + floor(y / CELL))?.[0]; if (!on) continue; const n = (y - floor(y / CELL) * CELL) * CELL + x - floor(x / CELL) * CELL, k = q > -1 && q < l + 1 ? 2 : 3; if (on[n] !== 2) on[n] = k; } }
const road = (x, y) => { const i = floor(x / CELL), j = floor(y / CELL), r = roads.get(i + '_' + j); if (!r) return 0; const [X, Y] = [x - i * CELL, y - j * CELL]; return (r[1](X, Y) & 7) === 4 ? r[0][floor(Y) * CELL + floor(X)] || 1 : 0; };
/** Where the line across a street meets curbs, in metres to the left of the middle: the beds of road between them (as in more.mjs). */
function across(x, y, u, v) {
  const out = [], seen = new Set(); for (let s = -REACH; s <= REACH; s += 6) for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { const k = at(x - v * s + a * 6, y + u * s + b * 6); if (seen.has(k)) continue; seen.add(k); for (const e of edges.get(k) || []) { const p = (e[0] - x) * u + (e[1] - y) * v, q = (e[2] - x) * u + (e[3] - y) * v; if (p > 0 === q > 0) continue; const t = p / (p - q), o = -(e[0] + (e[2] - e[0]) * t - x) * v + (e[1] + (e[3] - e[1]) * t - y) * u; if (abs(o) < REACH) out.push(o); } }
  out.sort((a, b) => a - b); const beds = []; for (let i = 1; i < out.length; i++) if (out[i] - out[i - 1] > 3 && road(x - v * (out[i] + out[i - 1]) / 2, y + u * (out[i] + out[i - 1]) / 2)) beds.push([out[i - 1], out[i]]); return beds;
}
const near = (m, x, y) => { const out = []; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) out.push(...m.get(floor(x / NET) + a + '_' + (floor(y / NET) + b)) || []); return out; };
const M = ([lon, lat]) => [(lon + 73.95) * 84478, (lat - 40.73) * 111049], parts = g => (g.type === 'LineString' ? [g.coordinates] : g.coordinates).map(c => c.map(M)), middle = l => [...l].sort((a, b) => a - b)[l.length >> 1], low = l => [...l].sort((a, b) => a - b)[floor(l.length * .25)];

/** The lanes of a bed: [metres to the left of its middle, 1 or -1, who], by the paint in it. `way`: 1 or -1, or 0 for both. park: metres of parked cars at the left and right curb; `bikes`: lines of the bike lanes. */
function lanes(wide, way, told, park, list) {
  const half = wide / 2, of = k => list.filter(m => m.kind === k).map(m => m.o), solid = of(SOLID), green = of(GREEN), out = [], beyond = [0, 0];
  const rim = [1, -1].map((side, k) => {   // how far from the middle the cars may drive on each side
    const bus = of(RED).filter(o => o * side > half * .3).map(o => o * side); if (bus.length) return max(...bus) + 1.65; const bike = green.filter(o => o * side > half - 4.5).map(o => o * side), own = solid.filter(o => o * side > half * .25 && o * side > half - 7).map(o => o * side);
    if (bike.length) { beyond[k] = park[k] ? 1 : 0; return min(...bike, ...own) - .9 - (park[k] ? 2.5 : 0); } return min(half - park[k], own.length ? min(...own) : 99);
  });
  const lay = (lo, hi, dir, many, least = 2.3) => {
    const w = hi - lo; if (w < least) return; let cuts = of(DASH).filter(o => o > lo + 2.4 && o < hi - 2.4).sort((a, b) => a - b); { let was = lo; cuts = cuts.filter(o => o - was > 2.4 && (was = o, true)); } /* narrower than that is no lane, but the edge of parked cars */ if (!cuts.length) { const n = max(1, min(many, floor(w / 2.9))); cuts = Array.from({ length: n - 1 }, (_, i) => lo + w * (i + 1) / n); } cuts = [lo, ...cuts, hi];
    for (let i = 1; i < cuts.length; i++) { let l = cuts[i - 1], h = cuts[i]; if (cuts.length > 2) { if (i === 1) l = max(l, h - 3.6); if (i === cuts.length - 1) h = min(h, l + 3.6); } if (h - l > 6) { if (dir > 0) h = l + 3.8 + (h - l - 3.8) / 2; else l = h - 3.8 - (h - l - 3.8) / 2; } const m = (l + h) / 2; out.push([m, dir, of(RED).some(r => abs(r - m) < 1.6) ? 1 : 0]); }
  };
  if (way) {
    // Where that is too narrow, or a quarter of it hatched or a bike lane: the widest part between curbs, parked cars, bike lanes and hatching (Cross Bay Boulevard in Broad Channel, where cars drive beyond the bike lane).
    let lo = -rim[1], hi = rim[0]; const wide_ = list.filter(m => m.kind === HATCH && m.w > .7), over = [...wide_, ...green.map(o => ({ o, w: 1.8 }))].reduce((s, m) => s + max(0, min(hi, m.o + m.w / 2) - max(lo, m.o - m.w / 2)), 0);
    if (hi - lo < 2.3 || over > (hi - lo) * .25) { const shut = [...wide_.map(m => [m.o - m.w / 2, m.o + m.w / 2]), ...green.map(o => [o - .9, o + .9])].sort((a, b) => a[0] - b[0]); let from = -half + park[1], best = [0, 0]; for (const [a, b] of [...shut, [half - park[0], half]]) { if (min(a, half - park[0]) - from > best[1] - best[0]) best = [from, min(a, half - park[0])]; from = max(from, b); } if (best[1] - best[0] > max(2.3, hi - lo - over)) { const l = max(best[0], -rim[1]), h = min(best[1], rim[0]); [lo, hi] = h - l > 2.3 ? [l, h] : best; } }
    lay(lo, hi, way, told || 1);
  } else {
    const mid = list.filter(m => m.kind === DOUBLE && abs(m.o) < half * .55).map(m => m.o), hatch = list.filter(m => m.kind === HATCH && m.w > .7 && abs(m.o) < half * .45), n = max(1, round((told || 2) / 2)); let lo = 0, hi = 0; if (hatch.length > 2) { lo = middle(hatch.map(m => m.o - m.w / 2)); hi = middle(hatch.map(m => m.o + m.w / 2)); } else if (mid.length) lo = hi = middle(mid);
    const least = rim[0] + rim[1] > 3.8 ? 1.7 : 2.3; lay(-rim[1], lo, 1, n, least); lay(hi, rim[0], -1, n, least);
  }
  for (const m of list) if (m.kind === BIKE) { const dir = m.along ? 1 : -1; if (!out.some(l => l[2] === 2 && l[1] === dir && abs(l[0] - m.o) < 1)) out.push([m.o, dir, 2]); } return [out, beyond];
}
/** Leaves out the points that hardly bend a line. */
const plain = p => { const keep = new Set([0, p.length - 1]), go = (a, b) => { const [ax, ay] = p[a], [bx, by] = p[b], l = hypot(bx - ax, by - ay) || 1; let far = .3, k = 0; for (let i = a + 1; i < b; i++) { const d = abs((p[i][0] - ax) * (by - ay) - (p[i][1] - ay) * (bx - ax)) / l; if (d > far) { far = d; k = i; } } if (k) { keep.add(k); go(a, k); go(k, b); } }; go(0, p.length - 1); return [...keep].sort((a, b) => a - b).map(i => p[i]); };

console.log('read', round(performance.now() / 1000), 's'); const mark = (x, y) => { const i = floor(x / CELL), j = floor(y / CELL), r = roads.get(i + '_' + j); if (r) r[0][floor(y - j * CELL) * CELL + floor(x - i * CELL)] = 2; };
const all_ = read(work + '/raw/mid.geojson').features.filter(({ geometry: g, properties: p }) => g && p.from_level_code === '13' && p.to_level_code === '13').map(({ geometry: g, properties: p }) => [parts(g), p]).sort((a, b) => (b[1].trafdir === 'TW') - (a[1].trafdir === 'TW'));
const single = new Map(); for (const [list, p] of all_) if (p.trafdir !== 'TW') for (const c of list) for (let i = 1; i < c.length; i++) { const [ax, ay] = c[i - 1], dx = c[i][0] - ax, dy = c[i][1] - ay, l = hypot(dx, dy) || 1; for (let s = 2; s < l; s += 4) put(single, at(ax + dx / l * s, ay + dy / l * s), { x: ax + dx / l * s, y: ay + dy / l * s, u: dx / l, v: dy / l, id: c, flow: p.trafdir === 'TF' ? -1 : 1, told: +p.number_travel_lanes || 0 }); }
const out = {}, tell = { streets: 0, km: 0, had: 0, cars: 0, bikes: 0, islands: 0, pairs: 0, narrow: 0 };
for (const [lines_, p] of all_) {
  const both = p.trafdir === 'TW', flow = p.trafdir === 'TF' ? -1 : 1, told = +p.number_travel_lanes || 0, park = +p.number_park_lanes || 0;
  for (const c of lines_) {
    const S = [0]; for (let i = 1; i < c.length; i++) S.push(S[i - 1] + hypot(c[i][0] - c[i - 1][0], c[i][1] - c[i - 1][1])); const all = S.at(-1), rows = []; if (all < 16) continue;
    const spot = s => { let i = 1; while (i < S.length - 1 && s > S[i]) i++; const t = (s - S[i - 1]) / (S[i] - S[i - 1] || 1); return [c[i - 1][0] + (c[i][0] - c[i - 1][0]) * t, c[i - 1][1] + (c[i][1] - c[i - 1][1]) * t]; };
    for (let s = STEP / 2; s < all; s += STEP) {
      const [x, y] = spot(s); if (road(x, y) === 2) continue; const [x0, y0] = spot(max(0, s - 3)), [x1, y1] = spot(min(all, s + 3)), l = hypot(x1 - x0, y1 - y0) || 1, u = (x1 - x0) / l, v = (y1 - y0) / l, beds = across(x, y, u, v), mid = beds.find(b => b[0] < 0 && b[1] > 0);
      const own = both && !mid ? [null, beds.filter(b => b[1] <= 0 && b[1] > -8).at(-1), beds.find(b => b[0] >= 0 && b[0] < 8)] : both && mid && min(-mid[0], mid[1]) < 2 ? [] : [mid || (both ? null : beds.find(b => abs(b[0] + b[1]) / 2 - (b[1] - b[0]) / 2 < 3))]; rows.push({ s, x, y, u, v, own });
    }
    for (let k = 0; k < 3; k++) {   // the bed in the middle, the one to the right of an island, the one to the left
      const chains = []; let chain = null, miss = 0;
      for (const r of rows) {
        if (chain && r.s - chain.at(-1).s > 3.5 * STEP) chain = null; const b = r.own[k]; if (!b || b[1] - b[0] > 32 || b[1] - b[0] < 5.2) { if (++miss > 2) chain = null; continue; } const m = (b[0] + b[1]) / 2, w = b[1] - b[0], last = chain?.at(-1);
        if (!last || abs(m - last.m) > 2.6 || abs(w - last.w) > 5.2) chains.push(chain = []); miss = 0; chain.push({ ...r, m, w, x: r.x - r.v * m, y: r.y + r.u * m });
      }
      for (let list of chains) {
        // Only where no lane is yet: the longest stretch of it.
        const had = r => [0, .28, -.28].some(q => road(r.x - r.v * r.w * q, r.y + r.u * r.w * q) === 2); let best = [], run = []; for (const r of list) { if (had(r)) run = []; else { run.push(r); if (run.length > best.length) best = run; } } if (best.length < list.length) tell.had += (list.length - best.length) * STEP / 1000; list = best; if (list.length < 6 || list.filter(r => road(r.x, r.y) === 1).length < 5) continue;
        // Its middle, without the steps of single bays and bulbs.
        let way = both ? k === 0 ? 0 : k === 1 ? 1 : -1 : flow; const wide = low(list.map(r => r.w)), off = list.map((_, i) => middle(list.slice(max(0, i - 2), i + 3).map(r => r.m))), mean = off.map((_, i) => { const q = off.slice(max(0, i - 2), i + 3); return q.reduce((a, b) => a + b) / q.length; });
        const line_ = list.map((r, i) => { const [x, y] = [r.x - (mean[i] - r.m) * r.v, r.y + (mean[i] - r.m) * r.u]; return [x, y]; }), ends = [[list[0], line_[0], -1], [list.at(-1), line_.at(-1), 1]];
        // Both ends: up to the stop line or the crosswalk there, or a little short of where the curbs turn away.
        const cut = ends.map(([r, [x, y], d]) => {
          let stop = null, walk = null; for (const m of near(across_, x, y)) { const dx = m.x - x, dy = m.y - y, s = (dx * r.u + dy * r.v) * d, o = dy * r.u - dx * r.v; if (abs(cos(m.a - atan2(r.v, r.u))) > .5 || s < -16 || s > 20 || abs(o) > wide / 2 + (m.stop ? 0 : 2)) continue; if (m.stop) { if (stop === null || s < stop) stop = s; } else { const e = s - m.deep / 2; if (walk === null || e < walk) walk = e; } }
          return stop !== null && (walk === null || stop < walk + 1) ? stop - .6 : walk !== null ? walk - 1.1 : -.5;
        });
        // Paint inside, for the lanes.
        const inside = []; for (const r of list) for (const m of near(paint, r.x, r.y)) { const dx = m.x - r.x, dy = m.y - r.y, s = dx * r.u + dy * r.v, o = dy * r.u - dx * r.v, a = atan2(r.v, r.u); if (abs(s) < (m.kind === BIKE ? 2.01 : 1.6) && abs(o) < wide / 2 - .2 && abs(sin(m.a - a)) < .14) inside.push({ kind: m.kind, o, w: m.w, along: cos(m.a - a) > 0 }); }
        const often = []; for (const m of inside) { const f = often.find(q => q.kind === m.kind && abs(q.o - m.o) < .6 && (m.kind !== BIKE || q.along === m.along)); if (f) { f.o += (m.o - f.o) / ++f.n; f.w += (m.w - f.w) / f.n; } else often.push({ ...m, n: 1 }); }
        const lines = often.filter(m => m.kind === BIKE || m.n >= list.length * .3), sides = way && both ? min(1, park) : min(2, park), first = !both && flow < 0 ? 0 : 1; let parks = sides > 1 ? [1, 1] : sides ? way && both ? way > 0 ? [0, 1] : [1, 0] : first ? [0, 1] : [1, 0] : [0, 0]; if (wide < 5.8) parks = [0, 0]; else if (wide < 8) parks = parks[1] ? [0, 1] : parks;
        const red = lines.filter(m => m.kind === RED); parks = parks.map((v, i) => v && !red.some(m => m.o * (i ? -1 : 1) > wide / 2 - 4) ? 1 : 0); 
        // Two lines of the list, one for each way, on one bed that only paint divides: one street with traffic both ways.
        let more_ = 0; if (!both) { let n = 0; for (const r of list) { const o = near(single, r.x, r.y).find(o => o.id !== c && abs((o.x - r.x) * r.u + (o.y - r.y) * r.v) < 4.1 && abs((o.y - r.y) * r.u - (o.x - r.x) * r.v) < wide / 2 && (o.u * r.u + o.v * r.v) * o.flow * flow < -.8); if (o) { n++; more_ = o.told; } } if (n > list.length / 2) { way = 0; if (parks[0] + parks[1]) parks = [1, 1]; tell.pairs++; } else more_ = 0; }
        const share = way && both ? max(1, round((told || 2) / 2)) : told + more_, [drive, beyond] = lanes(wide, way, share, parks.map(v => v * 2.4), lines); if (!drive.some(l => l[2] !== 2)) { tell.narrow++; continue; }
        // The line itself, with its new ends.
        const shape = plain(line_), length = q => { let s = 0; for (let i = 1; i < q.length; i++) s += hypot(q[i][0] - q[i - 1][0], q[i][1] - q[i - 1][1]); return s; }, trim = (q, d) => { q = q.map(v => [...v]); if (d >= 0) { const [a, b] = [q.at(-2), q.at(-1)], l = hypot(b[0] - a[0], b[1] - a[1]) || 1; b[0] += (b[0] - a[0]) / l * d; b[1] += (b[1] - a[1]) / l * d; return q; } let left = -d; while (q.length > 1) { const [a, b] = [q.at(-2), q.at(-1)], l = hypot(b[0] - a[0], b[1] - a[1]); if (l > left + .5) { b[0] += (a[0] - b[0]) / l * left; b[1] += (a[1] - b[1]) / l * left; return q; } left -= l; q.pop(); } return q; };
        let q = trim(shape, cut[1]); if (q.length < 2) continue; q = trim(q.reverse(), cut[0]).reverse(); const long = length(q); if (q.length < 2 || long < 18) continue;
        const flags = parks[0] | parks[1] << 1 | (k === 1 ? 4 : 0) | (k === 2 ? 8 : 0) | beyond[0] << 4 | beyond[1] << 5, spot = d => { let i = 1, s = 0; for (; ; i++) { const l = hypot(q[i][0] - q[i - 1][0], q[i][1] - q[i - 1][1]); if (s + l >= d || i === q.length - 1) return [i, q[i - 1][0] + (q[i][0] - q[i - 1][0]) * (d - s) / l, q[i - 1][1] + (q[i][1] - q[i - 1][1]) * (d - s) / l]; s += l; } }, cell = d => { const [, x, y] = spot(d); return floor(x / CELL) + '_' + floor(y / CELL); };
        // Cut where it leaves its square, as parked cars and walkers only know the curbs and sidewalks of their own.
        const cuts = [0]; for (let d = 41; d < long - 40; d++) if (cell(d) !== cell(d - 1) && d - cuts.at(-1) > 40) cuts.push(d); cuts.push(long);
        for (let c = 1; c < cuts.length; c++) {
          const from = spot(cuts[c - 1] + (c > 1 ? .8 : 0)), to = spot(cuts[c] - (c < cuts.length - 1 ? .8 : 0)), part = [from.slice(1), ...q.slice(from[0], to[0]), to.slice(1)], [i, j] = cell((cuts[c - 1] + cuts[c]) / 2).split('_').map(Number);
          if (roads.has(i + '_' + j)) { const row = [flags, round(wide * 10), drive.length, ...drive.flatMap(([o, d, who]) => [round(o * 10), who + (d < 0 ? 4 : 0)]), ...part.map(([x, y]) => [round((x - i * CELL) * 10), round((y - j * CELL) * 10)]).flatMap(([x, y], i, a) => i ? [x - a[i - 1][0], y - a[i - 1][1]] : [x, y])]; (out[i + '_' + j] ||= []).push(row.length, ...row); }
        }
        for (const r of list) for (let o = -wide / 2 + .5; o < wide / 2; o += .7) for (let s = -STEP / 2; s < STEP / 2; s += .7) mark(r.x - r.v * o + r.u * s, r.y + r.u * o + r.v * s); tell.streets++; tell.km += long / 1000; tell.cars += drive.filter(l => l[2] !== 2).length * long / 1000; tell.bikes += drive.filter(l => l[2] === 2).length * long / 1000; if (k) tell.islands++;
      }
    }
  }
}
// Some ran on into the crossing, where the curbs of a wide street beside it looked like their own, and their cars waited for green in the middle of it. Ends that lie in the bed of a street across are taken back to before it.
{
  const rows = []; for (const [k, list] of Object.entries(out)) { const [X, Y] = k.split('_').map(v => v * CELL); for (let i = 0; i < list.length; i += list[i] + 1) { const row = list.slice(i + 1, i + 1 + list[i]), head = 3 + row[2] * 2, p = []; let x = X, y = Y; for (let q = head; q < row.length; q += 2) p.push([x += row[q] / 10, y += row[q + 1] / 10]); rows.push({ k, X, Y, head: row.slice(0, head), p, half: row[1] / 20 }); } }
  for (const r of rows) { const p = r.p; r.own = [tip(...p[1], ...p[0], r.half), tip(...p.at(-2), ...p.at(-1), r.half)]; } let shut = 0, metres = 0, dropped = 0; for (const k in out) out[k] = [];
  const within = (r, x, y, u, v) => { for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const t of tips.get(floor(x / NET) + a + '_' + (floor(y / NET) + b)) || []) { if (r.own.includes(t) || abs(t.u * u + t.v * v) > .75) continue; const dx = x - t.x, dy = y - t.y, on = dx * t.u + dy * t.v; if (on > -1 && on < 24 && abs(dy * t.u - dx * t.v) < t.half + 1.5) return true; } return false; };
  for (const r of rows) { let all = 0; for (let i = 1; i < r.p.length; i++) all += hypot(r.p[i][0] - r.p[i - 1][0], r.p[i][1] - r.p[i - 1][1]);
    for (let e = 0; e < 2; e++) { const q = r.p; q.reverse(); let left = 0; for (; left < 22 && q.length > 1; left += .5) { const [a, b] = [q.at(-2), q.at(-1)], l = hypot(b[0] - a[0], b[1] - a[1]) || 1, u = (b[0] - a[0]) / l, v = (b[1] - a[1]) / l; if (!within(r, b[0], b[1], u, v)) break; if (l > 1) { b[0] -= u * .5; b[1] -= v * .5; } else q.pop(); } if (left) { shut++; metres += left; all -= left; } }
    if (r.p.length < 2 || all < 14) { dropped++; continue; } const row = [...r.head, ...r.p.map(([x, y]) => [round((x - r.X) * 10), round((y - r.Y) * 10)]).flatMap(([x, y], i, a) => i ? [x - a[i - 1][0], y - a[i - 1][1]] : [x, y])]; out[r.k].push(row.length, ...row); }
  for (const k in out) if (!out[k].length) delete out[k]; console.log(shut, 'ends taken back from crossings,', round(metres), 'm;', dropped, 'pieces left out');
}
if (only) { console.log(tell, JSON.stringify(out[only])); process.exit(); } for (const k of ['stops', 'cars']) { const was = fs.existsSync(data + '/drives.json') && read(data + '/drives.json')[k]; if (was) out[k] = was; }   // from stops.mjs and tools/life/far.mjs
fs.writeFileSync(data + '/drives.json', JSON.stringify(out)); const t = fs.readFileSync(data + '/drives.json'); console.log(Object.entries(tell).map(([k, v]) => k + ' ' + round(v)).join(', '), ';', round(t.length / 1000), 'KB, gz', round(zlib.gzipSync(t).length / 1000));
