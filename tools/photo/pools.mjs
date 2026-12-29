// Fills the public pools: the city's photo shows them empty and white, as it was taken in spring. Adds the outlines of all pools of site/data/l/ (measured by the city) to site/data/p/new.json with 99 instead of a year; earth-worker.js paints those blue.
// Also gives a few famous lawns that every photo shows brown their green (98).
// node tools/photo/pools.mjs site/data      after tools/photo/newer.py; can be run again
import fs from 'fs'; import zlib from 'zlib'; import { POOL, PARKLAND } from '../../site/js/lawn-shapes.js';
const site = process.argv[2], CELL = 2000, C = 500, file = site + '/p/new.json', all = JSON.parse(fs.readFileSync(file)); let n = 0; for (const k in all) { all[k] = all[k].filter(q => q[0] < 90); if (!all[k].length) delete all[k]; }
for (const f of fs.readdirSync(site + '/l')) for (const [k, v] of Object.entries(JSON.parse(fs.readFileSync(`${site}/l/${f}`)))) {
  const [i, j] = k.split('_').map(Number), b = zlib.inflateRawSync(Buffer.from(v, 'base64')); let at = 0, x = 0, y = 0;   // as lawns() in lawn-shapes.js reads it
  const next = () => { let v = 0, m = 1, c; do { c = b[at++]; v += (c & 127) * m; m *= 128; } while (c > 127); return v & 1 ? -(v + 1) / 2 : v / 2; };
  const line = (n, rough) => { const by = rough ? 8 : 1, out = []; if (rough) { x = Math.floor((x + 4) / 8) * 8; y = Math.floor((y + 4) / 8) * 8; } for (; n > 0; n--) { x += next() * by; y += next() * by; out.push([i * CELL + x / 4, -j * CELL - y / 4]); } return out; };
  for (let m = next(); m > 0; m--) {
    const kind = next(), rings = []; for (let r = next(); r > 0; r--) rings.push(line(next(), kind < 3 || kind === PARKLAND)); if (kind !== POOL || !rings[0] || rings[0].length < 3) continue;
    const p = rings[0], a = p.reduce((s, [u, w], q) => { const [e, g] = p[(q + 1) % p.length]; return s + u * g - e * w; }, 0) / 2; if (Math.abs(a) < 60) continue; n++;
    const X = p.map(q => Math.floor(q[0] / C)), Y = p.map(q => Math.floor(q[1] / C)); for (let u = Math.min(...X); u <= Math.max(...X); u++) for (let w = Math.min(...Y); w <= Math.max(...Y); w++) (all[u + '_' + w] ||= []).push([99, ...p.flatMap(([e, g]) => [Math.round((e - u * C) * 10) / 10, Math.round((g - w * C) * 10) / 10])]);
  }
}
// Lawns of the harbor's two famous islands, brown in every photo of the city, as those are taken before spring: drawn by eye after the photo of 2016, places on the map in metres.
const LAWNS = [[[-8064, -4540], [-8048, -4564], [-7999, -4591], [-7962, -4594], [-7934, -4589], [-7913, -4568], [-7903, -4535], [-7903, -4482], [-7921, -4461], [-7960, -4457], [-8020, -4500]]];
for (const p of LAWNS) for (let u = Math.floor(Math.min(...p.map(q => q[0])) / C); u <= Math.max(...p.map(q => q[0])) / C; u++) for (let w = Math.floor(Math.min(...p.map(q => -q[1])) / C); w <= Math.max(...p.map(q => -q[1])) / C; w++) (all[u + '_' + w] ||= []).push([98, ...p.flatMap(([x, y]) => [x - u * C, -y - w * C])]);
fs.writeFileSync(file, JSON.stringify(all)); console.log(n, 'pools');
