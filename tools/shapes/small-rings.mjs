// First step for the measured small houses of the city: writes for every square of site/data/d/ which buildings are small houses and where, for tools/shapes/small-scan.py.
//   node tools/shapes/small-rings.mjs WORK site/data        WORK/rings/I_J.json: for each building [number, is it small, rings...] in decimetres from the square's corner
import fs from 'fs'; import { read, unzip } from '../../site/js/shapes.js';
/** Every building of a square: { first: its first corner, parts: [{ X, Y, feet, top, kind, step, eaves, rise }], area }, lengths in decimetres, as city() in shapes.js reads them. */
export function buildings(d) {
  let r = 0, c = 0, f = 0, s = 0, bx = 0, by = 0; const edge = i => d.edge[i >> 2] >> (i & 3) * 2 & 3, out = [];
  for (let b = 0; b < d.roofs.length; b++) {
    bx += d.x[c]; by += d.y[c]; const first = r, end = r + d.roofs[b], parts = []; let all = 0;
    for (; r < end; r++) {
      const m = d.n[r], X = [], Y = [], feet = [], front = []; let x = bx, y = by;
      for (let q = 0; q < m; q++, c++) { if (q === 3 && m === 4) { x = X[0] + X[2] - X[1] + d.x[c]; y = Y[0] + Y[2] - Y[1] + d.y[c]; } else if (q || r > first) { x += d.x[c]; y += d.y[c]; } const w = edge(c); X.push(x); Y.push(y); feet.push(w === 1 ? -1 : w === 2 ? d.foot[f++] : 0); front.push(w === 3 ? 1 : 0); }
      let a = 0; for (let q = 0; q < m; q++) a += X[q] * Y[(q + 1) % m] - X[(q + 1) % m] * Y[q]; const kind = d.kind[r] & 7, p = { X, Y, feet, front, top: d.top[r], kind, step: (d.kind[r] >> 3) - 2, area: Math.abs(a) / 200 }; if (kind) { p.eaves = d.eaves[s]; p.rise = (d.rise[s] << 24 >> 24) / 48; s++; } parts.push(p); all += p.area;
    }
    out.push({ b, first: [bx, by], parts, area: all, wall: d.wall[b], small: d.small[b] });
  }
  return out;
}
export const isSmall = h => h.area < 500 && h.parts.every(p => p.top < 150);
export async function* squares(site) { for (const f of fs.readdirSync(`${site}/d`)) { const t = JSON.parse(fs.readFileSync(`${site}/d/${f}`)); for (const cell in t) yield [cell, read(await unzip(t[cell]))]; } }
if (process.argv[1]?.endsWith('small-rings.mjs')) {
  const [, , work, site] = process.argv; fs.mkdirSync(`${work}/rings`, { recursive: true }); let n = 0, small = 0; for await (const [cell, d] of squares(site)) { const l = buildings(d); n += l.length; small += l.filter(isSmall).length; fs.writeFileSync(`${work}/rings/${cell}.json`, JSON.stringify(l.map(h => [h.b, isSmall(h) ? 1 : 0, ...h.parts.map(p => p.X.flatMap((x, q) => [x, p.Y[q]]))]))); } console.log(n, 'buildings,', small, 'small');
}
