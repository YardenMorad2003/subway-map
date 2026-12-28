// Finds the walls that have a sidewalk shed or tables outside, and writes site/data/fronts.json.   node tools/fronts/pack.mjs WORK_DIR site/data   (see fetch.sh)
//
// { sheds: { "i_j": text }, cafes: { "i_j": text } } for squares of 2000 m. Each text is the base64 of 16-bit numbers, low byte first: for every wall the place of its middle, x and y (0 = 200 m before the square's corner, 65535 = 2200 m after it, because buildings reach over the edge), and for a
// cafe also the most tables to put there. front-places.js looks for the wall with that middle, so run this again after tools/shapes/pack.py.
// Real: which buildings have a permit for a shed, and where the city licensed a sidewalk cafe. Not known: whether the shed stands yet or still, how far along the building it goes (we take all of its street walls), and the number of tables.
import { inflateRawSync } from 'zlib'; import fs from 'fs';
import { city, read } from '../../site/js/shapes.js';
const [work, site] = process.argv.slice(2), load = f => JSON.parse(fs.readFileSync(f)), CELL = 2000, W = 14, KX = 84478, KY = 111049, xy = (lon, lat) => [(lon + 73.95) * KX, (lat - 40.73) * KY], palette = load(`${site}/looks.json`).palette, square = v => Math.floor(v / CELL);
const feet = new Map(); for (const r of load(`${work}/feet.json`)) feet.set(r.bin, [...feet.get(r.bin) || [], ...r.the_geom.coordinates.flat().map(ring => ring.map(p => xy(...p)))]);
const walls = new Map(), packs = {}; function wallsOf(k) {   // street walls of a square: x, y of the middle, length, height, way out
  if (walls.has(k)) return walls.get(k); const [i, j] = k.split('_').map(Number), f = `${site}/d/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`, out = []; if (!(f in packs)) packs[f] = fs.existsSync(f) ? load(f) : {};
  if (packs[f][k]) { const w = city(read(new Uint8Array(inflateRawSync(Buffer.from(packs[f][k], 'base64')))), palette, CELL)[0]?.walls || []; for (let q = 0; q < w.length; q += W) if (w[q + 7] > 100) out.push({ k, x: (w[q] + w[q + 2]) / 2 + i * CELL, y: (w[q + 1] + w[q + 3]) / 2 + j * CELL, long: Math.hypot(w[q + 2] - w[q], w[q + 3] - w[q + 1]), high: w[q + 4], u: [(w[q + 2] - w[q]), (w[q + 3] - w[q + 1])] }); }
  walls.set(k, out); return out;
}
const around = (x, y, r) => { const out = []; for (let i = square(x - r); i <= square(x + r); i++) for (let j = square(y - r); j <= square(y + r); j++) out.push(...wallsOf(`${i}_${j}`)); return out; };
const off = (x, y, a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1], t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy || 1))); return Math.hypot(a[0] + dx * t - x, a[1] + dy * t - y); };
const found = { sheds: {}, cafes: {} }, put = (kind, w, ...more) => { const l = found[kind][w.k] ||= new Map(), [i, j] = w.k.split('_').map(Number), n = [(w.x - i * CELL + 200) / 2400 * 65535, (w.y - j * CELL + 200) / 2400 * 65535, ...more].map(v => Math.max(0, Math.min(65535, Math.round(v)))); l.set(n[0] + '_' + n[1], n); };
let sheds = 0, all = 0; for (const { bin } of load(`${work}/sheds.json`)) {
  const rings = feet.get(bin); if (!rings) continue; const p = rings.flat(), x0 = Math.min(...p.map(q => q[0])), x1 = Math.max(...p.map(q => q[0])), y0 = Math.min(...p.map(q => q[1])), y1 = Math.max(...p.map(q => q[1])); let hit = 0;
  for (const w of around((x0 + x1) / 2, (y0 + y1) / 2, Math.max(x1 - x0, y1 - y0) / 2 + 5)) { if (w.x < x0 - 2 || w.x > x1 + 2 || w.y < y0 - 2 || w.y > y1 + 2 || w.high < 6 || w.long < 2) continue; if (rings.some(r => r.some((a, q) => { const b = r[q + 1]; if (!b) return false; const l = Math.hypot(b[0] - a[0], b[1] - a[1]); return l > 1 && Math.abs((b[0] - a[0]) * w.u[0] + (b[1] - a[1]) * w.u[1]) > .96 * l * w.long && off(w.x, w.y, a, b) < 1.2; }))) { put('sheds', w); hit++; } }
  all++; if (hit) sheds++;
}
let cafes = 0; const places = load(`${work}/cafes.json`).filter(r => r.lat); for (const r of places) {   // the nearest street wall, on the right building if we can tell
  const [x, y] = xy(+r.lon, +r.lat), rings = r.bin && feet.get(r.bin); let best = null, gap = 22; for (const w of around(x, y, 25)) { if (w.long < 3) continue; const l = w.long / 2, a = [w.x - w.u[0] / 2, w.y - w.u[1] / 2], b = [w.x + w.u[0] / 2, w.y + w.u[1] / 2]; let d = off(x, y, a, b) - Math.min(l, 4) * .2; if (rings && !rings.some(r => r.some((p, q) => r[q + 1] && off(w.x, w.y, p, r[q + 1]) < 1.5))) d += 12; if (d < gap) { gap = d; best = w; } }
  if (best) { cafes++; put('cafes', best, 5); }
}
const out = {}; for (const kind of ['sheds', 'cafes']) { out[kind] = {}; for (const [k, l] of Object.entries(found[kind]).sort()) out[kind][k] = Buffer.from(new Uint16Array([...l.values()].sort((a, b) => a[0] - b[0]).flat()).buffer).toString('base64'); }
fs.writeFileSync(`${site}/fronts.json`, JSON.stringify(out)); const many = o => Object.values(o).reduce((n, l) => n + l.size, 0);
console.log(`sheds: ${sheds} of ${all} buildings, ${many(found.sheds)} walls; cafes: ${cafes} of ${places.length}, ${many(found.cafes)} walls; ${fs.statSync(`${site}/fronts.json`).size >> 10} KB`);
