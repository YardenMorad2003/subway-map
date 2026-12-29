// Finds the red bus lanes that the painted lines in site/data/g/ lack, and adds them to site/data/pave.json as `bus`.
//   node tools/streets/bus.mjs WORK/raw/bus.geojson site/data      (after pave.py, which writes the file anew; see fetch.sh)
// The city's list says on which streets a lane is painted red (where it gives no color, red is assumed, as in lines.py), for buses in which direction, and whether it runs along the curb or beside parked cars. Where exactly it lies is worked out from the curbs.
// `bus`, for each square of 2000 m: x, y of the middle from the square's corner and the length in steps of 10 cm, and the direction in 1/256 of half a turn.
import fs from 'fs'; import zlib from 'zlib';
import { FACE, RED, streets } from '../../site/js/street-shapes.js'; import { bytes } from '../../site/js/bytes.js';

const [list, data] = process.argv.slice(2), CELL = 2000, NET = 25, WIDE = 3.1, STEP = 4, edges = new Map(), red = new Map(), at = (x, y) => Math.floor(x / NET) + '_' + Math.floor(y / NET), put = (m, k, v) => m.get(k)?.push(v) || m.set(k, [v]);
for (const f of fs.readdirSync(data + '/g')) for (const [k, text] of Object.entries(JSON.parse(fs.readFileSync(data + '/g/' + f)))) {
  const { position: P, about: A, place, sort } = streets(new Uint8Array(zlib.inflateRawSync(bytes(text)))), [X, Y] = k.split('_').map(v => v * CELL);
  for (let i = 0; i < A.length / 4; i++) if (A[i * 4] === FACE) { const e = [P[i * 3] + X, Y - P[i * 3 + 2], P[i * 3 + 3] + X, Y - P[i * 3 + 5]], n = Math.ceil(Math.hypot(e[2] - e[0], e[3] - e[1]) / 10), seen = new Set(); for (let q = 0; q <= n; q++) seen.add(at(e[0] + (e[2] - e[0]) * q / n, e[1] + (e[3] - e[1]) * q / n)); for (const s of seen) put(edges, s, e); i += 3; }
  for (let i = 0; i < sort.length; i += 4) if (sort[i] === RED && sort[i + 1] > 2) { const [x, y, a, l] = place.subarray(i, i + 4), u = Math.cos(a), v = Math.sin(a); for (let s = -l / 2; s <= l / 2; s += 3) put(red, at(x + X + u * s, y + Y + v * s), [x + X + u * s, y + Y + v * s]); }
}
/** Metres from a place to the nearest curb in a direction, or nothing within 24. */
function curb(x, y, u, v) {
  let best = 24; const seen = new Set();
  for (let s = 0; s <= 24; s += 6) for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { const k = at(x + u * s + a * 6, y + v * s + b * 6); if (seen.has(k)) continue; seen.add(k); for (const e of edges.get(k) || []) { const ex = e[2] - e[0], ey = e[3] - e[1], over = u * ey - v * ex; if (Math.abs(over) < 1e-6) continue; const wx = e[0] - x, wy = e[1] - y, d = (wx * ey - wy * ex) / over, t = (wx * v - wy * u) / over; if (d > 0 && d < best && t >= 0 && t <= 1) best = d; } }
  return best < 24 ? best : null;
}
const out = {}; let n = 0, metres = 0, had = 0;
for (const { geometry, properties: p } of JSON.parse(fs.readFileSync(list)).features) {
  if (!geometry || p.lane_color && p.lane_color !== 'Red' || !['Curbside', 'Offset', 'Busway', 'Contraflow'].includes(p.lane_type)) continue;
  for (const line of geometry.coordinates) {
    let pts = line.map(([lon, lat]) => [(lon + 73.95) * 84478, (lat - 40.73) * 111049]); const a = pts[0], b = pts.at(-1), dx = b[0] - a[0], dy = b[1] - a[1], one = p.bltrafdir === 'W' || p.bltrafdir === 'A', along = one ? p.bltrafdir === 'W' : { NB: dy, SB: -dy, EB: dx, WB: -dx }[p.direction] > 0; if (!one && !p.direction) continue; if (!along) pts = pts.reverse();
    for (let i = 1; i < pts.length; i++) {
      const [x0, y0] = pts[i - 1], long = Math.hypot(pts[i][0] - x0, pts[i][1] - y0); if (long < 8) continue; const u = (pts[i][0] - x0) / long, v = (pts[i][1] - y0) / long, gaps = [];
      for (let s = STEP / 2; s < long; s += STEP) gaps.push([s, curb(x0 + u * s, y0 + v * s, v, -u)]);   // buses keep to the right
      const known = gaps.map(g => g[1]).filter(g => g !== null).sort((a, b) => a - b); if (known.length < 2) continue; const usual = known[known.length >> 1], off = usual - (p.lane_type === 'Offset' ? 2.4 : 0) - WIDE / 2 - .1; if (off < WIDE / 2 - (one ? 9 : 0)) continue;
      const lay = (s0, s1) => { if (s1 - s0 < 7) return; const m = (s0 + s1) / 2, x = x0 + u * m + v * off, y = y0 + v * m - u * off, i = Math.floor(x / CELL), j = Math.floor(y / CELL); (out[i + '_' + j] ||= []).push(Math.round((x - i * CELL) * 10), Math.round((y - j * CELL) * 10), Math.round((s1 - s0) * 10), Math.round((Math.atan2(v, u) / Math.PI + 2) * 256) % 512); n++; metres += s1 - s0; };
      let from = null; for (const [s, g] of [...gaps, [long, null]]) {   // broken off at crossings, and where a lane is drawn already
        const x = x0 + u * s + v * off, y = y0 + v * s - u * off, there = [-1, 0, 1].some(a => [-1, 0, 1].some(b => (red.get(at(x + a * 5, y + b * 5)) || []).some(r => Math.hypot(r[0] - x, r[1] - y) < 4))); if (there) had += STEP;
        const good = g !== null && Math.abs(g - usual) < 1.2 && !there; if (good) from ??= s - STEP / 2; else if (from !== null) { lay(from + 1, s - STEP / 2 - 1); from = null; }
      }
    }
  }
}
const f = data + '/pave.json', all = JSON.parse(fs.readFileSync(f)); all.bus = out; const text = JSON.stringify(all); fs.writeFileSync(f, text); console.log(n, 'red lanes,', Math.round(metres / 1000), 'km;', Math.round(had / 1000), 'km were there;', Math.round(JSON.stringify(out).length / 1000), 'KB, gz', Math.round(zlib.gzipSync(JSON.stringify(out)).length / 1000));
