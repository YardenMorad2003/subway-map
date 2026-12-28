// Puts the layers of cars, bikes and people onto the decks of site/data/bridges.json: a piece of street that was raised before now follows the measured deck beside it.
//   node tools/bridges/lifts.mjs site/data      (run it again after tools/cars, tools/bike or tools/walk)
import fs from 'fs'; import { great, raised, TILE } from '../../site/js/bridge-shapes.js'; import { unzip } from '../../site/js/shapes.js';
const site = process.argv[2], read = f => JSON.parse(fs.readFileSync(`${site}/${f}.json`)), file = read('bridges'), NEAR = 9, EDGE = 20, grid = new Map(), key = (x, y) => Math.floor(x / EDGE) + '_' + Math.floor(y / EDGE), { hypot, min, max, abs, round } = Math;
/** Remember a line of [x, y, height] every 4 m, with its direction. */
const line = (p, x0, y0, foot) => { for (let i = 3; i < p.length; i += 3) { const [ax, ay, ah, bx, by, bh] = p.slice(i - 3, i + 3), l = hypot(bx - ax, by - ay); if (l < .1) continue; for (let s = 0; s <= l; s += 4) { const t = s / l, x = x0 + ax + (bx - ax) * t, y = y0 + ay + (by - ay) * t, k = key(x, y); if (!grid.has(k)) grid.set(k, []); grid.get(k).push([x, y, ah + (bh - ah) * t, (bx - ax) / l, (by - ay) / l, foot]); } } };
file.great.forEach((b, k) => {
  for (const r of great(file, k, null, false).traffic) line(r.path, ...b.at, false);
  const l = hypot(...b.way), [u, v] = b.way.map(q => q / l); for (const [o0, o1, kind, dh] of b.decks) if (kind === 2) { const o = (o0 + o1) / 2; line(b.high.flatMap((h, i) => { const s = min(b.s[1], b.s[0] + i * 20); return [u * s - v * o, v * s + u * o, h + dh]; }), ...b.at, true); }
});
for (const t in file.tiles) { const [i, j] = t.split('_').map(Number); for (const r of raised(await unzip(file.tiles[t]), false, t).traffic) line(r.path, i * TILE, j * TILE, false); }
const deck = (x, y, ux, uy, foot) => { let best = null; for (let a = -1; a < 2; a++) for (let c = -1; c < 2; c++) for (const q of grid.get(key(x + a * EDGE, y + c * EDGE)) || []) if (hypot(q[0] - x, q[1] - y) < NEAR && abs(q[3] * ux + q[4] * uy) > .85) { const as = q[5] === foot; if (!best || as > best[1] || as === best[1] && q[2] > best[0]) best = [q[2], as]; } return best && best[0]; };
for (const f of ['cars', 'bike', 'walk']) {
  const d = read(f), P = new Int16Array(Uint8Array.from(Buffer.from(d.pieces, 'base64')).buffer), count = Buffer.from(d.count, 'base64'), was = new Map((d.lifts || []).map(([k, a, b]) => [k, [a, b]])), whole = new Map(d.bridges || []); let k = 0, moved = 0, most = 0; count.forEach((c, i) => { for (let j = c & 63; j--; k++) if (whole.has(i) && !was.has(k)) was.set(k, [whole.get(i), whole.get(i)]); });
  for (const [k, h] of was) { const [ax, ay, bx, by] = P.subarray(k * 4, k * 4 + 4), l = hypot(bx - ax, by - ay) || 1; for (const [e, x, y] of [[0, ax, ay], [1, bx, by]]) { const z = deck(x, y, (bx - ax) / l, (by - ay) / l, f !== 'cars'); if (z !== null) { const n = round((z + .2) * 10) / 10; most = max(most, abs(n - h[e])); if (n !== h[e]) moved++; h[e] = n; } } }
  d.lifts = [...was].map(([k, [a, b]]) => [k, a, b]); fs.writeFileSync(`${site}/${f}.json`, JSON.stringify(d)); console.log(f, was.size, 'raised pieces,', moved, 'ends moved, at most', round(most), 'm');
}
