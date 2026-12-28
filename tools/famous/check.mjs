// Is there exactly one simple shape for each building of famous-list.js? Run it after tools/icons/build.py and tools/shapes/pack.py: node tools/famous/check.mjs
// It prints the ones that lost their shape (a name or a first corner that is gone) and shapes of another name in the same place, which would show through the detail.
import fs from 'fs'; import { FAMOUS } from '../../site/js/famous-list.js'; import { read, unzip } from '../../site/js/shapes.js';
const data = new URL('../../site/data/', import.meta.url).pathname, icons = JSON.parse(fs.readFileSync(data + 'icons.json')).list, packs = {}, corners = new Map(); let bad = 0; const say = t => { bad++; console.log(t); };
/** The first corners of all houses in a square of the city's shapes. */
const square = async k => {
  if (corners.has(k)) return corners.get(k); const out = [], [i, j] = k.split('_').map(Number), f = `d/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`; corners.set(k, out); if (!fs.existsSync(data + f)) return out; packs[f] ||= JSON.parse(fs.readFileSync(data + f)); if (!packs[f][k]) return out; const d = read(await unzip(packs[f][k])); let r = 0, c = 0, bx = 0, by = 0;
  for (let b = 0; b < d.roofs.length; b++) { bx += d.x[c]; by += d.y[c]; out.push([i * 2000 + bx / 10, j * 2000 + by / 10]); for (const end = r + d.roofs[b]; r < end; r++) c += d.n[r]; } return out;
};
for (const p of FAMOUS) {
  if (!icons.some(v => v[0] === p.name) && !p.bins) say(`${p.name}: not in icons.json, and no bins: nothing stands there from afar`);
  if (!icons.some(v => v[0] === p.name)) for (const [x, y] of p.bins || []) if (!(await square(`${Math.floor(x / 2000)}_${Math.floor(y / 2000)}`)).some(q => Math.abs(q[0] - x) < 1.5 && Math.abs(q[1] - y) < 1.5)) say(`${p.name}: no house begins at ${x}, ${y} any more`);
  for (const [name, x, y] of icons) if (!FAMOUS.some(q => q.name === name) && Math.hypot(x - p.x, y - p.y) < p.r * .4) say(`${p.name}: "${name}" stands in the same place`);
}
console.log(bad ? `${bad} to look at` : 'all in order'); process.exit(bad ? 1 : 0);
