// Writes the heights of the ground (site/data/hills.bin, from heights.py) again in two thirds of the space, without changing any: hills-city.bin, which the first picture needs, and hills-wide.bin for the suburbs, which comes after it.
// Run by tools/first.mjs.
// The form is that of hills.bin, but each number is told from three neighbours (row() in site/js/hills.js): what is written is the step from the plane through them, with the sign in the last bit. A seventh number in the first line says so.
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib';

/** The numbers of all grids in a file of heights: [[x, y, step, columns, rows, steps in a metre, form], [ground, what to add for bridges]] for each area. */
export function heights(file) {
  const cut = file.indexOf(10), areas = JSON.parse(file.subarray(0, cut).toString()), d = zlib.inflateRawSync(file.subarray(cut + 1)); let from = 0;
  const out = areas.map(area => { const [, , , w, h, , plain] = area, n = w * h; return [area, [0, 1].map(() => { const a = new Int16Array(n); for (let i = 0; i < n; i++) { const v = d[from + i] | d[from + n + i] << 8, left = i % w ? a[i - 1] : 0, down = i >= w ? a[i - w] : 0; a[i] = plain ? (i % w && i >= w ? left + down - a[i - w - 1] : i % w ? left : down) + (v & 1 ? -(v + 1 >> 1) : v >> 1) : (i % w ? left : down) + v; } from += 2 * n; return a; })]; });
  if (from !== d.length) throw new Error('something is left over'); return out;
}
function packed([[x, y, step, w, h, per], grids]) {
  const n = w * h, b = Buffer.alloc(4 * n); grids.forEach((a, k) => { for (let i = 0; i < n; i++) { const left = i % w ? a[i - 1] : 0, down = i >= w ? a[i - w] : 0, e = a[i] - (i % w && i >= w ? left + down - a[i - w - 1] : i % w ? left : down) << 16 >> 16, v = e < 0 ? -2 * e - 1 : 2 * e; b[2 * n * k + i] = v & 255; b[2 * n * k + n + i] = v >> 8; } });
  return Buffer.concat([Buffer.from(JSON.stringify([[x, y, step, w, h, per, 1]]) + '\n'), zlib.deflateRawSync(b, { level: 9, memLevel: 9 })]);
}
/** Writes both files from hills.bin. */
export function parts(data) {
  const file = f => path.join(data, f), all = heights(fs.readFileSync(file('hills.bin'))); if (all.length !== 2) throw new Error('two areas are expected, the city first');
  for (const [k, name] of ['hills-city.bin', 'hills-wide.bin'].entries()) { const z = packed(all[k]), [[, back]] = heights(z); if (back.some((a, q) => Buffer.compare(Buffer.from(a.buffer), Buffer.from(all[k][1][q].buffer)))) throw new Error(name + ' does not come back as it was'); fs.writeFileSync(file(name), z); console.log(name, (z.length / 1e6).toFixed(2), 'MB'); }
}
