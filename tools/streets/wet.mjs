// Finds where the lines of site/data/streets.json cross water, on a bridge or in a tunnel, and writes it into site/data/index.json as `wet`. Seen from the air no coat of asphalt belongs there: bridges.js draws the bridges. Where it draws none, as in most of New Jersey, the line stays.
//   node tools/streets/wet.mjs site/data      (again after a new streets.json, base.json, piers.json or index.json)
// `wet`, for each square: number of the line in its list, and from where to where in metres along it, one after the other.
import fs from 'fs'; import zlib from 'zlib'; import { bytes } from '../../site/js/bytes.js'; import { piers } from '../../site/js/lawn-shapes.js'; import { TILE, plan, raised } from '../../site/js/bridge-shapes.js';
const data = process.argv[2] + '/', json = f => JSON.parse(fs.readFileSync(data + f)), base = json('base.json'), docks = json('piers.json').map(s => new Uint8Array(zlib.inflateRawSync(bytes(s)))), SIDE = 100, STEP = 5, LEAST = 25, rows = new Map();
// Land is known by crossing its outlines on the way east; the outlines are kept by rows of 100 m.
const edge = (shape, x, y, u, v) => { for (let r = Math.floor(Math.min(y, v) / SIDE); r <= Math.floor(Math.max(y, v) / SIDE); r++) { let m = rows.get(r); if (!m) rows.set(r, m = new Map()); m.get(shape)?.push(x, y, u, v) || m.set(shape, [x, y, u, v]); } };
base.land.forEach((rings, k) => rings.forEach(d => { let x = 0, y = 0; const p = []; for (let i = 0; i < d.length; i += 2) p.push([(x += d[i]) / 10, (y += d[i + 1]) / 10]); p.forEach((a, i) => { const b = p[(i + 1) % p.length]; edge(k, ...a, ...b); }); }));
const { position: P, index: I } = piers(...docks, base.land).land; for (let i = 0; i < I.length; i += 3) for (let q = 0; q < 3; q++) { const a = I[i + q] * 3, b = I[i + (q + 1) % 3] * 3; edge('pier' + i, P[a], -P[a + 2], P[b], -P[b + 2]); }
const dry = (x, y) => { for (const list of rows.get(Math.floor(y / SIDE))?.values() || []) { let in_ = false; for (let i = 0; i < list.length; i += 4) if (list[i + 1] > y !== list[i + 3] > y && x < (list[i + 2] - list[i]) * (y - list[i + 1]) / (list[i + 3] - list[i + 1]) + list[i]) in_ = !in_; if (in_) return true; } return false; };
const decks = new Set(), far = 30, at = (x, y) => Math.floor(x / far) + '_' + Math.floor(y / far), built = json('bridges.json');
for (const [k, v] of Object.entries(built.tiles)) { const { position: D } = raised(new Uint8Array(zlib.inflateRawSync(bytes(v))), false, k), [i, j] = k.split('_').map(Number); for (let q = 0; q < D.length; q += 3) if (D[q + 1] > 2) decks.add(at(D[q] + i * TILE, j * TILE - D[q + 2])); }
for (const { x, y, way, long: [a, b] } of plan(built).great) { const l = Math.hypot(...way); for (let s = a; s <= b; s += 10) for (const o of [-15, 0, 15]) decks.add(at(x + (way[0] * s - way[1] * o) / l, y + (way[1] * s + way[0] * o) / l)); }
const carried = (x, y) => [-1, 0, 1].some(a => [-1, 0, 1].some(b => decks.has(at(x + a * far, y + b * far))));
/** The city's tunnels, where nothing is to be seen either. */
const tunnel = name => /tunnel/i.test(name);
const wet = {}; let n = 0, metres = 0;
for (const [k, lines] of Object.entries(json('streets.json'))) lines.forEach(([, name, ...v], l) => {
  let x = v[0] / 10, y = v[1] / 10, s = 0, from = null, late = 0, up = 0, all = 0; const stop = () => { if (from !== null && late - from > LEAST && (tunnel(name) || up > all * .4)) { (wet[k] ||= []).push(l, Math.round(from), Math.round(late)); n++; metres += late - from; } from = null; up = all = 0; };
  for (let q = 2; q < v.length; q += 2) { const dx = v[q] / 10, dy = v[q + 1] / 10, long = Math.hypot(dx, dy), m = Math.ceil(long / STEP); for (let i = 0; i < m; i++) { const t = (i + .5) / m; if (dry(x + dx * t, y + dy * t)) stop(); else { all++; up += carried(x + dx * t, y + dy * t); from ??= s + long * i / m; late = s + long * (i + 1) / m; } } x += dx; y += dy; s += long; } stop();
});
const index = json('index.json'); index.wet = wet; fs.writeFileSync(data + 'index.json', JSON.stringify(index)); console.log(n, 'stretches over water,', Math.round(metres / 1000), 'km,', JSON.stringify(wet).length, 'bytes'); if (process.argv[3]) console.log(JSON.stringify(wet));
