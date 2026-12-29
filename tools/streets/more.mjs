// Finds streets of the city whose lanes site/data/g/ lacks, and writes them to site/data/lanes.json (loaded with pave.json, drawn by site/js/street-shapes.js).
//   node tools/streets/more.mjs WORK site/data      (WORK/raw/mid.geojson, bike.geojson; see fetch.sh. After pack.py and bus.mjs; a minute)
// lines.py paints a street between two steady curbs. It leaves out streets with an island in the middle, very wide ones, and pieces whose curbs change; those are found here, and measured every 4 m on each side of the island.
// Known, from the city's lists: how many lanes a street has, which way they run, where cars park, where a bike lane is and of which kind. Worked out from the curbs: where exactly each line lies.
// For each square of 2000 m, six numbers for each line: kind (see street-shapes.js), x, y of its middle from the square's corner and its length in steps of 10 cm, direction in 1/4096 of a turn, width in steps of 5 cm.
import fs from 'fs'; import zlib from 'zlib';
import { BIKE, DASH, DOUBLE, FACE, GREEN, HATCH, RED, SOLID, streets } from '../../site/js/street-shapes.js'; import { paved } from '../../site/js/life-ways.js'; import { bytes } from '../../site/js/bytes.js';

const [work, data] = process.argv.slice(2), CELL = 2000, NET = 25, STEP = 4, REACH = 26, { floor, round, hypot, abs, min, max, atan2, cos, sin, PI, ceil } = Math, edges = new Map(), paint = new Map(), roads = new Map(), read = f => JSON.parse(fs.readFileSync(f));
const at = (x, y) => floor(x / NET) + '_' + floor(y / NET), put = (m, k, v) => m.get(k)?.push(v) || m.set(k, [v]), pave = read(data + '/pave.json');
const line = (kind, x, y, a, l) => { const u = cos(a), v = sin(a); for (let s = -l / 2; s <= l / 2; s += 3) put(paint, at(x + u * s, y + v * s), [x + u * s, y + v * s, a, kind]); };
for (const f of fs.readdirSync(data + '/g')) for (const [k, text] of Object.entries(read(data + '/g/' + f))) {
  const s = streets(new Uint8Array(zlib.inflateRawSync(bytes(text)))), { position: P, about: A, place, sort } = s, [i, j] = k.split('_').map(Number), X = i * CELL, Y = j * CELL;
  for (let i = 0; i < A.length / 4; i++) if (A[i * 4] === FACE) { const e = [P[i * 3] + X, Y - P[i * 3 + 2], P[i * 3 + 3] + X, Y - P[i * 3 + 5]], n = ceil(hypot(e[2] - e[0], e[3] - e[1]) / 10), seen = new Set(); for (let q = 0; q <= n; q++) seen.add(at(e[0] + (e[2] - e[0]) * q / n, e[1] + (e[3] - e[1]) * q / n)); for (const t of seen) put(edges, t, e); i += 3; }
  for (let i = 0; i < sort.length; i += 4) if ([SOLID, DASH, DOUBLE, GREEN, RED, BIKE].includes(sort[i]) && sort[i + 1] < 5) line(sort[i], place[i] + X, place[i + 1] + Y, place[i + 2], place[i + 3]);
  for (let b = pave.bus?.[k] || [], i = 0; i < b.length; i += 4) line(RED, b[i] / 10 + X, b[i + 1] / 10 + Y, b[i + 3] / 256 * PI, b[i + 2] / 10);
  const what = paved(s), on = new Uint8Array(CELL * CELL / 8); for (let y = 0, n = 0; y < CELL; y++) for (let x = 0; x < CELL; x++, n++) if ((what(x + .5, y + .5) & 7) === 4) on[n >> 3] |= 1 << (n & 7); roads.set(k, on);
}
const road = (x, y) => { const i = floor(x / CELL), j = floor(y / CELL), on = roads.get(i + '_' + j), n = floor(y - j * CELL) * CELL + floor(x - i * CELL); return on && on[n >> 3] >> (n & 7) & 1; };
/** Where the line across a street meets curbs, in metres to the left of the middle. */
function across(x, y, u, v) {
  const out = [], seen = new Set(); for (let s = -REACH; s <= REACH; s += 6) for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { const k = at(x - v * s + a * 6, y + u * s + b * 6); if (seen.has(k)) continue; seen.add(k); for (const e of edges.get(k) || []) { const p = (e[0] - x) * u + (e[1] - y) * v, q = (e[2] - x) * u + (e[3] - y) * v; if (p > 0 === q > 0) continue; const t = p / (p - q), o = -(e[0] + (e[2] - e[0]) * t - x) * v + (e[1] + (e[3] - e[1]) * t - y) * u; if (abs(o) < REACH) out.push(o); } }
  out.sort((a, b) => a - b); const beds = []; for (let i = 1; i < out.length; i++) if (out[i] - out[i - 1] > 3 && road(x - v * (out[i] + out[i - 1]) / 2, y + u * (out[i] + out[i - 1]) / 2)) beds.push([out[i - 1], out[i]]); return beds;
}
const M = ([lon, lat]) => [(lon + 73.95) * 84478, (lat - 40.73) * 111049], parts = g => (g.type === 'LineString' ? [g.coordinates] : g.coordinates).map(c => c.map(M));
// bike lanes belong to the street they run along
const bikes = new Map(); for (const { geometry: g, properties: p } of read(work + '/raw/bike.geojson').features) if (g && p.status === 'Current' && p.onoffst === 'ON') {
  const f = [p.ft_facilit, p.tf_facilit].map(v => /Protected/.test(v) ? 3 : /Buffered/.test(v) ? 2 : /Conventional|Curbside/.test(v) ? 1 : 0); if (!max(...f)) continue;
  for (const c of parts(g)) for (let i = 1; i < c.length; i++) { const [x, y] = c[i - 1], l = hypot(c[i][0] - x, c[i][1] - y), a = atan2(c[i][1] - y, c[i][0] - x); for (let s = 1; s < l; s += 4) put(bikes, at(x + cos(a) * s, y + sin(a) * s), [x + cos(a) * s, y + sin(a) * s, a, ...f]); }
}
const close = (m, x, y) => { const out = []; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) out.push(...m.get(floor(x / NET) + a + '_' + (floor(y / NET) + b)) || []); return out; };
/** A curved street is listed in pieces of a few metres, too short each to be trusted alone. Where the bed goes on unchanged from one piece to the next, they count as one: `all` is how often the whole stretch was measured, `before` and `after` say that the paint runs through to the piece's end. */
function joined(pieces) {
  const turn = (p, q) => abs(sin(q.a - p.a)) < .5 && cos(q.a - p.a) > 0;
  for (let k = 0; k < 3; k++) {
    let chain = [];
    const close_ = () => { const all = chain.reduce((n, r) => n + r.n, 0); for (const r of chain) r.all = all; chain = []; };
    for (let i = 0; i < pieces.length; i++) {
      const p = pieces[i], list = p ? p.runs[k] : [];
      for (let j = 0; j < list.length; j++) {
        const r = list[j], last = chain.at(-1), prev = pieces[i - 1];
        const on = j === 0 && last && prev && last === prev.runs[k].at(-1) && r.from <= STEP / 2 + .01 && last.to + STEP > prev.long && turn(prev, p) && abs(last.lo - r.lo) < 1.6 && abs(last.hi - r.hi) < 1.6;
        if (on) { last.after = true; r.before = true; } else close_();
        chain.push(r);
      }
      if (!list.length) close_();
    }
    close_();
  }
}
const out = {}, count = {}; let streets_ = 0;
for (const { geometry: g, properties: p } of read(work + '/raw/mid.geojson').features) {
  if (!g || p.from_level_code !== '13' || p.to_level_code !== '13') continue; const both = p.trafdir === 'TW', flow = p.trafdir === 'TF' ? -1 : 1, told = +p.number_travel_lanes || 0, park = +p.number_park_lanes || 0; let did = false;
  for (const c of parts(g)) { const pieces = [];
  for (let i = 1; i < c.length; i++) {
    const [x0, y0] = c[i - 1], long = hypot(c[i][0] - x0, c[i][1] - y0); if (long < 5) { pieces.push(null); continue; } const a = atan2(c[i][1] - y0, c[i][0] - x0), u = cos(a), v = sin(a), runs = [[], [], []];   // the bed in the middle, the one to the right of an island, the one to the left
    for (let s = STEP / 2; s < long; s += STEP) {
      const x = x0 + u * s, y = y0 + v * s, beds = across(x, y, u, v), mid = beds.find(b => b[0] < 0 && b[1] > 0), own = both && !mid ? [null, beds.filter(b => b[1] <= 0 && b[1] > -8).at(-1), beds.find(b => b[0] >= 0 && b[0] < 8)] : both && mid && min(-mid[0], mid[1]) < 2 ? [] : [mid || (both ? null : beds.find(b => abs(b[0] + b[1]) / 2 - (b[1] - b[0]) / 2 < 3))];
      for (let k = 0; k < 3; k++) { const b = own[k], list = runs[k], last = list.at(-1); if (!b || b[1] - b[0] > 36) { if (last) last.over = true; continue; } if (last && !last.over && abs(last.lo - b[0]) < (k === 2 ? 1.6 : .8) && abs(last.hi - b[1]) < (k === 1 ? 1.6 : .8)) { last.to = s; last.n++; last.lo += (b[0] - last.lo) / last.n; last.hi += (b[1] - last.hi) / last.n; } else list.push({ from: s, to: s, lo: b[0], hi: b[1], n: 1 }); }
    }
    pieces.push({ x0, y0, long, a, u, v, runs });
  }
  joined(pieces);
  for (const piece of pieces) { if (!piece) continue; const { x0, y0, long, a, u, v, runs } = piece;
    runs.forEach((list, k) => { for (const r of list) {
      if (r.all < 4) continue; let { lo, hi } = r; const two = both && k === 0, way = two ? 0 : both ? k === 1 ? 1 : -1 : flow, s0 = r.before ? 0 : r.from - STEP / 2 + .5, s1 = r.after ? long : r.to + STEP / 2 - .5, m = (s0 + s1) / 2, cx = x0 + u * m, cy = y0 + v * m;
      const inside = []; for (let s = r.from; s <= r.to; s += STEP) for (const q of close(paint, x0 + u * s, y0 + v * s)) { const dx = q[0] - x0, dy = q[1] - y0, o = dy * u - dx * v, along = dx * u + dy * v; if (abs(along - s) < 2.5 && o > lo + .3 && o < hi - .3 && abs(sin(q[2] - a)) < .12) inside.push([q[3], o]); }
      const has = (...kinds) => inside.some(q => kinds.includes(q[0])), lay = (kind, off, wide, l = s1 - s0, s = m, turn = 0) => { const x = x0 + u * s - v * off, y = y0 + v * s + u * off, i = floor(x / CELL), j = floor(y / CELL); (out[i + '_' + j] ||= []).push(kind, round((x - i * CELL) * 10), round((y - j * CELL) * 10), round(l * 10), round(((a + turn) / PI / 2 + 2) * 4096) % 4096, round(wide * 20)); count[kind] = (count[kind] || 0) + l; did = true; };
      const near = close(bikes, cx, cy).filter(b => hypot(b[0] - cx, b[1] - cy) < 5 && abs(sin(b[2] - a)) < .2).sort((p, q) => hypot(p[0] - cx, p[1] - cy) - hypot(q[0] - cx, q[1] - cy))[0], ft = near ? cos(near[2] - a) > 0 ? near[3] : near[4] : 0, tf = near ? cos(near[2] - a) > 0 ? near[4] : near[3] : 0;
      const bare = !has(SOLID, DASH, DOUBLE), each = told ? two ? told : both ? max(1, round(told / 2)) : told : 0, sides = two ? min(2, park) : both ? min(1, park) : min(2, park); let left = two || !both ? sides > 1 || sides === 1 && !two ? 2.4 : 0 : way < 0 && sides ? 2.4 : 0, right = two || !both ? sides > 1 || sides === 1 && two ? 2.4 : 0 : way > 0 && sides ? 2.4 : 0; if (way < 0 && !both) [left, right] = [right, left];
      const bus = inside.filter(q => q[0] === RED).map(q => q[1]); if (bus.length) { const o = bus.reduce((a, b) => a + b) / bus.length; if (o > (lo + hi) / 2) { hi = o - 1.6; left = 0; } else { lo = o + 1.6; right = 0; } }
      let lanes = each || max(1, round((hi - lo - left - right) / 3.3)); if (bus.length) lanes = max(1, lanes - 1);
      // bike lanes
      const ridden = () => { for (let s = m - 50; s <= m + 50; s += 12) if (close(paint, x0 + u * s, y0 + v * s).some(q => { const dx = q[0] - x0, dy = q[1] - y0, o = dy * u - dx * v; return (q[3] === BIKE || q[3] === GREEN) && o > lo - 1 && o < hi + 1 && abs(dx * u + dy * v - m) < 60 && abs(sin(q[2] - a)) < .2; })) return true; };   // the bicycles on a lane are up to 55 m apart
      if ((ft || tf) && (max(ft, tf) < 3 || r.all > 5) && !(max(ft, tf) === 3 ? has(GREEN) : ridden())) {
        const list = ft === 3 && tf === 3 && way ? [[way, 3, true]] : [[-1, ft], [1, tf]].filter(b => b[1] && (two || !both || b[0] === (way > 0 ? -1 : 1))).map(([side, kind]) => [way && !both ? way : side, kind, false]);   // on the left of a one-way street, else on the right of each direction
        for (const [side, kind, double] of list) {
          const w = double ? 2.6 : 1.6, room = hi - lo - left - right - 2.8 * max(1, lanes - (lanes > (two ? 2 : 1) ? 1 : 0)); if (room < w * .9) continue; if (hi - lo - left - right - w < 2.8 * lanes && lanes > 1) lanes--;
          const gap = kind > 1 && hi - lo - left - right - w - 2.8 * lanes > 1 ? .9 : 0, edge = side > 0 ? hi - (kind === 3 ? 0 : left) : lo + (kind === 3 ? 0 : right), o = edge - side * (w / 2 + .15), inner = edge - side * (w + .3); if (kind === 3) lay(GREEN, o, w); else if (left + right) lay(SOLID, o + side * w / 2, .15); lay(SOLID, o - side * w / 2, .15); if (gap) { lay(HATCH, inner - side * gap / 2, gap); }
          for (let s = s0 + 6; s < s1 - 3; s += 50) lay(BIKE, o, 1.1, 2.6, s, (double ? 1 : two ? -side : way) > 0 ? 0 : PI);
          if (side > 0) { hi = inner - gap - (kind === 3 ? left : 0); left = 0; } else { lo = inner + gap + (kind === 3 ? right : 0); right = 0; }
        }
      }
      if (!bare) continue; lo += right; hi -= left; const wide = hi - lo; if (wide < 2.8 * lanes) lanes = max(1, floor(wide / 2.8));
      if (two) { if (lanes < 2 || wide < 6.4) continue; lay(DOUBLE, (lo + hi) / 2, .5); const half = lanes >> 1; for (let t = 1; t < half; t++) for (const e of [lo, hi]) lay(DASH, (lo + hi) / 2 + (e - (lo + hi) / 2) * t / half, .12); }
      else { for (let t = 1; t < lanes; t++) lay(DASH, lo + wide * t / lanes, .12); }
    } });
  } }
  if (did) streets_++;
}
fs.writeFileSync(data + '/lanes.json', JSON.stringify(out)); const t = fs.readFileSync(data + '/lanes.json'); console.log(streets_, 'pieces of street;', Object.entries(count).map(([k, v]) => k + ': ' + round(v / 1000) + ' km').join(', '), ';', round(t.length / 1000), 'KB, gz', round(zlib.gzipSync(t).length / 1000));
