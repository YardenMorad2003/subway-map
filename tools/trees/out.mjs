// Outside the city: takes the trees out of site/data/z/ that would stand in something, as tools/places/clear_trees.py does for t/.   node tools/trees/out.mjs site/data LIST.json
// LIST.json: {"trees": [[x, y, half width, half depth, turn in degrees], ...]}. Called by tools/works/tanks.py; safe to run again, and needed again after crowns.py put-outside.
import fs from 'fs'; import zlib from 'zlib'; import { felled } from '../../site/js/shapes.js'; import { packed } from './lean.mjs';
const site = process.argv[2].replace(/\/?$/, '/'), CELL = 2000, STEP = CELL / 4096, cells = {}; let count = 0;
for (const [x, y, w, d, turn] of JSON.parse(fs.readFileSync(process.argv[3])).trees) {
  const r = Math.hypot(w, d), a = turn * Math.PI / 180, v = [x, y, w, d, Math.cos(a), Math.sin(a)];
  for (const k of new Set([[-r, -r], [r, -r], [-r, r], [r, r]].map(([p, q]) => `${Math.floor((x + p) / CELL)}_${Math.floor((y + q) / CELL)}`))) (cells[k] ??= []).push(v);
}
for (const f of fs.readdirSync(site + 'z')) {
  const all = JSON.parse(fs.readFileSync(site + 'z/' + f)); let fresh = false;
  for (const k in all) {
    if (!cells[k]) continue; const [i, j] = k.split('_').map(Number), { n, x, y, kind } = felled(new Uint8Array(zlib.inflateRawSync(Buffer.from(all[k], 'base64')))), keep = [];
    for (let q = 0; q < n; q++) { const X = i * CELL + x[q] * STEP, Y = j * CELL + y[q] * STEP; if (!cells[k].some(([a, b, w, d, c, s]) => Math.abs((X - a) * c + (Y - b) * s) <= w && Math.abs((Y - b) * c - (X - a) * s) <= d)) keep.push([x[q], y[q], kind[q]]); }
    if (keep.length < n) { count += n - keep.length; all[k] = packed(keep); fresh = true; }
  }
  if (fresh) fs.writeFileSync(site + 'z/' + f, JSON.stringify(all));
}
console.log(count, 'trees outside the city make room');
