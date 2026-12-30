// Looks for things that stand where they can't: cars on the sidewalk or in a building, lamps, trees and hydrants in the road, paint outside the road, buildings in the road.
//   node tools/streets/check.mjs [--fix] [CELL ...]      without names: every square of the city (about 3 minutes)
// --fix moves trees and small things in site/data/t/ and o/ out of the road and out of buildings, and leaves out those with no room near by. Run it once after tools/things/pack.py or a new set of trees.
// Works on the files in site/data as the page uses them, so it also checks the code that places cars and lamps. Prints how many of each kind are wrong, and the worst places.
import fs from 'fs'; import zlib from 'zlib'; import { FACE, GUTTER, ROAD, STONE, streets } from '../../site/js/street-shapes.js'; import { city, felled, read } from '../../site/js/shapes.js';
const site = new URL('../../site/data/', import.meta.url).pathname, CELL = 2000, PX = .4, N = CELL / PX, json = f => JSON.parse(fs.readFileSync(site + f)), index = json('index.json'), fix = process.argv.includes('--fix'), only = process.argv.slice(2).filter(v => v !== '--fix'), raw = s => new Uint8Array(zlib.inflateRawSync(Buffer.from(s, 'base64')));
const NAMES = ['lamp', 'signal', 'corner signal', 'hydrant', 'basket', 'shelter', 'kiosk', 'bench', 'mailbox', 'sedan', 'SUV', 'van', 'truck', 'taxi', 'subway stairs', 'newsstand'], LONG = { 9: [2.3, .85], 10: [2.3, .9], 11: [2.8, .95], 12: [3.4, 1.05], 13: [2.3, .85] };
const files = {}, changed = new Map(), pack = (dir, k) => { const [i, j] = k.split('_').map(Number), n = dir === 't' ? 6 : 3, f = `${dir}/${Math.floor(i / n)}_${Math.floor(j / n)}.json`; if (files[dir]?.f !== f) files[dir] = { f, v: changed.get(f) || (fs.existsSync(site + f) ? json(f) : {}) }; return files[dir].v[k]; };
/** Fill a triangle, given in metres from the square's corner. */
function fill(map, v, ax, ay, bx, by, cx, cy) {
  const y0 = Math.max(0, Math.ceil(Math.min(ay, by, cy) / PX - .5)), y1 = Math.min(N - 1, Math.floor(Math.max(ay, by, cy) / PX - .5));
  for (let y = y0; y <= y1; y++) { const Y = (y + .5) * PX; let lo = 1e9, hi = -1e9; for (const [px, py, qx, qy] of [[ax, ay, bx, by], [bx, by, cx, cy], [cx, cy, ax, ay]]) if (py > Y !== qy > Y) { const x = px + (qx - px) * (Y - py) / (qy - py); lo = Math.min(lo, x); hi = Math.max(hi, x); } for (let x = Math.max(0, Math.ceil(lo / PX - .5)), e = Math.min(N - 1, Math.floor(hi / PX - .5)); x <= e; x++) map[y * N + x] |= v; }
}
/** The nearest place with nothing on it, and nothing `room` metres around it either; null if there is none within `far` metres. */
function settle(at, x, y, room, far) {
  const open = (x, y) => at(x, y) === 0; for (let r = PX; r <= far; r += PX) for (let k = 0, n = Math.ceil(r * 5); k < n; k++) { const a = k / n * 2 * Math.PI, px = x + Math.cos(a) * r, py = y + Math.sin(a) * r; if (open(px, py) && open(px + room, py) && open(px - room, py) && open(px, py + room) && open(px, py - room)) return [px, py]; }
  return null;
}
const deflate = b => zlib.deflateRawSync(b, { level: 9 }).toString('base64'), put = (dir, k, text) => { const f = files[dir].f; if (!changed.has(f)) changed.set(f, files[dir].v); files[dir].v[k] = text; }, moved = {};
const total = {}, wrong = {}, worst = {}, count = (k, bad, x, y, how) => { total[k] = (total[k] || 0) + 1; if (bad) { wrong[k] = (wrong[k] || 0) + 1; (worst[k] ||= []).push([how, +x.toFixed(1), +y.toFixed(1)]); } };
for (const k of only.length ? only : index.g) {
  const [i, j] = k.split('_').map(Number), X = i * CELL, Y = j * CELL, map = new Uint8Array(N * N), s = streets(raw(pack('g', k))), P = s.position, A = s.about, I = s.index;   // 1 road, 2 building
  for (let t = 0; t < I.length; t += 3) { const a = I[t], b = I[t + 1], c = I[t + 2]; if (A[a * 4] === ROAD) fill(map, 1, P[a * 3], -P[a * 3 + 2], P[b * 3], -P[b * 3 + 2], P[c * 3], -P[c * 3 + 2]); }
  const d = pack('d', k); if (d) for (const g of Object.values(city(read(raw(d)), [[196, 188, 176, 0]], CELL))) { const p = g.position, q = g.index; if (!p || !q) continue; for (let t = 0; t < q.length; t += 3) { const a = q[t] * 3, b = q[t + 1] * 3, c = q[t + 2] * 3; if (Math.max(p[a + 1], p[b + 1], p[c + 1]) > 3) fill(map, 2, p[a], -p[a + 2], p[b], -p[b + 2], p[c], -p[c + 2]); } }
  const at = (x, y) => x < 0 || y < 0 || x >= CELL || y >= CELL ? -1 : map[Math.floor(y / PX) * N + Math.floor(x / PX)];
  let both = 0; for (let q = 0; q < N * N; q++) if (map[q] === 3) both++; total['road under a building, m2'] = (total['road under a building, m2'] || 0) + Math.round(both * PX * PX);
  const things = []; for (let q = 0; q < s.along.length; q += 5) things.push(s.along.slice(q, q + 4));
  // City streets have no firs: a needle tree (kind 6 in the fourth byte) with a road within 4 m, so on the sidewalk, is one of the list's hollies and pines, or a guess from the land cover.
  const fir = (x, y, kind) => { if ((kind >> 4 & 7) !== 6) return false; for (const d of [2, 4]) for (let a = 0; a < 8; a++) if (at(x + Math.cos(a * Math.PI / 4) * d, y + Math.sin(a * Math.PI / 4) * d) === 1) return true; return false; };
  // Subway stairs are 4.8 m long behind the point they are stored at: how much of them lies in a building, or in the road.
  const stairs = (x, y, turn, what) => { let n = 0, bad = 0; for (let u = -4.7; u <= .05; u += .475) for (const w of [-1, 0, 1]) { const v = at(x + Math.cos(turn) * u - Math.sin(turn) * w, y + Math.sin(turn) * u + Math.cos(turn) * w); if (v < 0) continue; n++; if (v & what) bad++; } return n ? bad / n : 0; };
  if (fix) {
    const o = pack('o', k); if (o) {
      const b = raw(o), n = b.length / 8, keep = []; let any = false; for (let q = 0; q < n; q++) {
        const kind = b[q], r = Array.from({ length: 8 }, (_, c) => b[n * c + q]), x = (r[2] | r[3] << 8) / 65536 * CELL, y = (r[4] | r[5] << 8) / 65536 * CELL, v = at(x, y);
        if (kind === 14) {   // stairs that run into a house: turn them, a quarter at first, or move them up to 8 m, so that they lie on the sidewalk; where nothing helps they stay
          const turn = r[6] / 128 * Math.PI, cost = (x, y, t) => stairs(x, y, t, 2) * 4 + stairs(x, y, t, 1); if (stairs(x, y, turn, 2) > .05) { let best = [cost(x, y, turn), x, y, r[6]]; for (const far of [0, 2, 4, 6, 8]) for (let d = 0; d < (far ? 8 : 1); d++) for (const more of [64, 192, 128, 0, 32, 96, 160, 224]) { const px = x + Math.cos(d * Math.PI / 4) * far, py = y + Math.sin(d * Math.PI / 4) * far, t = (r[6] + more) & 255, c = cost(px, py, t / 128 * Math.PI) + far * .004 + (more % 64 ? .01 : 0); if (px > 0 && py > 0 && px < CELL && py < CELL && c < best[0] - .001) best = [c, px, py, t]; }
            const name = 'subway stairs ' + (best[3] !== r[6] || best[1] !== x ? stairs(best[1], best[2], best[3] / 128 * Math.PI, 2) > .05 ? 'bettered' : 'turned or moved' : 'left as they are'); moved[name] = (moved[name] || 0) + 1; if (best[3] !== r[6] || best[1] !== x) { any = true; const X = Math.min(65535, Math.round(best[1] / CELL * 65536)), Y = Math.min(65535, Math.round(best[2] / CELL * 65536)); r[2] = X & 255; r[3] = X >> 8; r[4] = Y & 255; r[5] = Y >> 8; r[6] = best[3]; } }
          keep.push(r); continue; }
        if (kind < 1 || kind > 8 || v < 1) { keep.push(r); continue; }
        any = true; const to = settle(at, x, y, .3, kind < 3 ? 5 : 4); moved[NAMES[kind] + (to ? ' moved' : ' left out')] = (moved[NAMES[kind] + (to ? ' moved' : ' left out')] || 0) + 1; if (!to) continue; const X = Math.min(65535, Math.round(to[0] / CELL * 65536)), Y = Math.min(65535, Math.round(to[1] / CELL * 65536)); r[2] = X & 255; r[3] = X >> 8; r[4] = Y & 255; r[5] = Y >> 8; keep.push(r);
      }
      if (any) { const out = new Uint8Array(keep.length * 8); keep.forEach((r, q) => r.forEach((v, c) => out[keep.length * c + q] = v)); put('o', k, deflate(out)); }
    }
    const t = pack('t', k); if (t) {
      const { n, x: tx, y: ty, kind } = felled(raw(t)), keep = []; let any = false; for (let q = 0; q < n; q++) {
        const x = tx[q] / 4096 * CELL, y = ty[q] / 4096 * CELL; if (fir(x, y, kind[q])) { kind[q] = kind[q] & ~112 | [5, 2, 0, 3, 5, 4][(tx[q] * 7 + ty[q] * 13) % 6] << 4; any = true; moved['fir beside a road made a leaf tree'] = (moved['fir beside a road made a leaf tree'] || 0) + 1; } if (at(x, y) < 1) { keep.push([tx[q], ty[q], kind[q]]); continue; }
        any = true; const to = settle(at, x, y, .8, 6) || settle(at, x, y, .4, 4); moved[to ? 'tree moved' : 'tree left out'] = (moved[to ? 'tree moved' : 'tree left out'] || 0) + 1; if (to) keep.push([...to.map(v => Math.min(4095, Math.round(v / CELL * 4096))), kind[q]]);
      }
      if (any) { const m = keep.length, crowns = keep.some(r => r[2] > 255), spare = crowns ? (7 - m * 7 % 5) % 5 : 0, out = new Uint8Array(crowns ? m * 7 + spare + 1 : m * 5), step = c => keep.forEach((r, q) => { const d = r[c] - (q ? keep[q - 1][c] : 0), v = d >= 0 ? 2 * d : -2 * d - 1; out[m * 2 * c + q] = v & 255; out[m * (2 * c + 1) + q] = v >> 8; }); step(0); step(1); keep.forEach((r, q) => { out[m * 4 + q] = r[2] & 255; if (crowns) { out[m * 5 + q] = r[2] >> 8 & 255; out[m * 6 + q] = r[2] >> 16; } }); if (crowns) out[out.length - 1] = spare; put('t', k, deflate(out)); }
    }
  }
  const o = pack('o', k); if (o) { const b = raw(o), n = b.length / 8, two = (q, c) => (b[n * c + q] | b[n * (c + 1) + q] << 8) / 65536 * CELL; for (let q = 0; q < n; q++) things.push([b[q], two(q, 2), two(q, 4), b[n * 6 + q] / 128 * Math.PI]); }
  for (const [kind, x, y, turn] of things) {
    if (kind > 15) { if (kind !== 18 && kind !== 21) { const v = at(x, y); count('newer things in the road or a building', v > 0, X + x, Y + y, 1); } continue; }   // docks and racks may stand on the road: tools/things/more.mjs sees to those
    const size = LONG[kind]; if (!size) { const v = at(x, y); count(NAMES[kind] + ' in the road', kind !== 14 && kind !== 15 && v & 1 && v >= 0, X + x, Y + y, 1); count(NAMES[kind] + ' in a building', v & 2 && v >= 0, X + x, Y + y, 1); if (kind === 14) { const deep = stairs(x, y, turn, 2); count('subway stairs reaching into a building', deep > .05, X + x, Y + y, deep); } continue; }
    let off = 0, inside = 0, n = 0; for (const u of [-1, -.5, 0, .5, 1]) for (const w of [-1, 0, 1]) { const px = x + Math.cos(turn) * u * size[0] - Math.sin(turn) * w * size[1], py = y + Math.sin(turn) * u * size[0] + Math.cos(turn) * w * size[1], v = at(px, py); if (v < 0) continue; n++; if (!(v & 1)) off++; if (v & 2) inside++; }
    if (n) { count('car off the road', off / n > .34, X + x, Y + y, off / n); count('car in a building', inside / n > .1, X + x, Y + y, inside / n); }
  }
  const cars = things.filter(v => LONG[v[0]]), net = new Map(); for (const c of cars) { const key = Math.floor(c[1] / 8) + '_' + Math.floor(c[2] / 8); (net.get(key) || net.set(key, []).get(key)).push(c); }
  for (const c of cars) { let near = 9; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const e of net.get(Math.floor(c[1] / 8) + a + '_' + (Math.floor(c[2] / 8) + b)) || []) if (e !== c) near = Math.min(near, Math.hypot(e[1] - c[1], e[2] - c[2])); count('car touching another', near < 3.4, X + c[1], Y + c[2], -near); }
  for (let q = 0; q < s.place.length; q += 4) { const [x, y, turn, long] = s.place.slice(q, q + 4), kind = s.sort[q / 4 * 3]; let off = 0, n = 0, in_ = 0; for (let u = -.48; u < .5; u += .08) { const v = at(x + Math.cos(turn) * u * long, y + Math.sin(turn) * u * long); if (v < 0) continue; n++; if (!(v & 1)) off++; if (v & 2) in_++; } if (n) { count('paint off the road, kind ' + kind, off / n > .15, X + x, Y + y, off / n * long); count('paint under a building', in_ / n > .1, X + x, Y + y, in_ / n * long); } }
  const t = pack('t', k); if (t) { const { n, x: tx, y: ty, kind: sort } = felled(raw(t)); for (let q = 0; q < n; q++) { const x = tx[q] / 4096 * CELL, y = ty[q] / 4096 * CELL, v = at(x, y); if ((sort[q] >> 4 & 7) === 6) count('fir beside a road', fir(x, y, sort[q]), X + x, Y + y, 1); let deep = v & 1 && v >= 0; if (deep) for (const [u, w] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) if (!(at(x + u, y + w) & 1)) deep = 0; count('tree in the road', deep, X + x, Y + y, 1); count('tree in a building', v & 2 && v >= 0, X + x, Y + y, 1); } }
}
for (const k of Object.keys(total)) { const l = (worst[k] || []).sort((a, b) => b[0] - a[0]); console.log(`${k}: ${wrong[k] || 0} of ${total[k]}`, l.length ? '  e.g. ' + [0, .1, .5].map(f => l[Math.floor(f * (l.length - 1))]).map(v => `[${v[1]}, ${v[2]}]`).join(' ') : ''); }
if (fix) { for (const [f, v] of changed) fs.writeFileSync(site + f, JSON.stringify(v)); console.log(changed.size, 'files changed:', moved); }
