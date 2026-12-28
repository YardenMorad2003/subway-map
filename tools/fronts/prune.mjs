// Drops the sheds and sidewalk tables whose wall is no longer in site/data/d/, because the building is drawn one by one now.   node tools/fronts/prune.mjs site/data
// Quick, and needs no downloads: run it after tools/icons/clear.py. pack.mjs finds all of them anew.
import { inflateRawSync } from 'zlib'; import fs from 'fs';
import { city, read } from '../../site/js/shapes.js';
const site = process.argv[2], load = f => JSON.parse(fs.readFileSync(f)), real = load(`${site}/fronts.json`), palette = load(`${site}/looks.json`).palette, packs = {}; let gone = 0, all = 0;
const mids = k => {   // the middles of a square's walls, as front-places.js writes them
  const [i, j] = k.split('_').map(Number), f = `${site}/d/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`, out = new Set(); packs[f] ??= fs.existsSync(f) ? load(f) : {}; if (!packs[f][k]) return out;
  const w = city(read(new Uint8Array(inflateRawSync(Buffer.from(packs[f][k], 'base64')))), palette, 2000)[0]?.walls || []; for (let q = 0; q < w.length; q += 14) out.add([0, 1].map(d => Math.round(((w[q + d] + w[q + 2 + d]) / 2 + 200) / 2400 * 65535)).join('_')); return out;
}, known = new Map();
for (const [kind, size] of [['sheds', 2], ['cafes', 3]]) for (const [k, text] of Object.entries(real[kind])) {
  if (!known.has(k)) known.set(k, mids(k)); const has = known.get(k), a = new Uint16Array(new Uint8Array(Buffer.from(text, 'base64')).buffer), keep = [];
  for (let q = 0; q < a.length; q += size) { all++; if ([-1, 0, 1].some(i => [-1, 0, 1].some(j => has.has(a[q] + i + '_' + (a[q + 1] + j))))) keep.push(...a.subarray(q, q + size)); else gone++; }
  real[kind][k] = Buffer.from(new Uint8Array(Uint16Array.from(keep).buffer)).toString('base64'); if (!keep.length) delete real[kind][k];
}
fs.writeFileSync(`${site}/fronts.json`, JSON.stringify(real)); console.log(`${gone} of ${all} sheds and rows of tables had lost their wall`);
