// Outside the city: sets the trunks of measured trees (site/data/z/) that stand in a road beside it, and leaves out those in the middle of a wide one. The scan shows crowns, not trunks, and many hang over the street.
//   node tools/trees/beside.mjs site/data      after crowns.py put-outside, and after new streets in g/ or w/; safe to run again
import fs from 'fs'; import zlib from 'zlib'; import { felled } from '../../site/js/shapes.js'; import { roads } from '../../site/js/street-shapes.js'; import { lanes } from '../../site/js/suburb-streets.js'; import { built } from '../../site/js/suburb-trees.js'; import { leaned, packed } from './lean.mjs';
const site = process.argv[2].replace(/\/?$/, '/'), CELL = 2000, STEP = CELL / 4096, raw = s => new Uint8Array(zlib.inflateRawSync(Buffer.from(s, 'base64'))), kept = new Map(), read = f => { if (!kept.has(f)) { if (kept.size > 8) kept.clear(); kept.set(f, fs.existsSync(site + f) ? JSON.parse(fs.readFileSync(site + f)) : {}); } return kept.get(f); }, sum = { trees: 0, 'set beside the road': 0, 'left out': 0, 'squares without streets': 0 };
for (const f of fs.readdirSync(site + 'z')) {
  const all = JSON.parse(fs.readFileSync(site + 'z/' + f));
  for (const k in all) {
    const [i, j] = k.split('_').map(Number), g = read(`g/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`)[k], w = g ? null : read(`w/${Math.floor(i / 6)}_${Math.floor(j / 6)}.json`)[k], { n, x, y, kind } = felled(raw(all[k])); sum.trees += n; if (!g && !w) { sum['squares without streets']++; continue; }
    const road = built((g ? roads : lanes)(raw(g || w)), 1), keep = [];
    for (let q = 0; q < n; q++) {
      const X = x[q] * STEP, Y = y[q] * STEP; if (!road(X, Y, .7)) { keep.push([x[q], y[q], kind[q]]); continue; }
      let to = null; for (let d = .5; d < 7 && !to; d += .5) for (let a = 0; a < 16; a++) { const u = X + Math.cos(a * Math.PI / 8) * d, v = Y + Math.sin(a * Math.PI / 8) * d; if (u > 0 && v > 0 && u < CELL - 1 && v < CELL - 1 && !road(u, v, .8)) { to = [u, v]; break; } }
      if (!to) { sum['left out']++; continue; } sum['set beside the road']++; keep.push([Math.floor(to[0] / STEP), Math.floor(to[1] / STEP), leaned(kind[q], to[0] - X, to[1] - Y)]);
    }
    all[k] = packed(keep);
  }
  fs.writeFileSync(site + 'z/' + f, JSON.stringify(all));
}
console.log(sum);
