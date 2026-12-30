// Where the city's stop signs stand on the map (site/data/c/, made by tools/corners/pack.py), as places in metres. Reads them with the page's own code, without the part that draws.
import fs from 'fs'; import { site } from './ground.mjs';
const text = fs.readFileSync(new URL('../../site/js/corner-signs.js', import.meta.url), 'utf8').replace(/^import .*$/gm, '').replace(/export class CornerSigns[^]*$/, ''), { open, unpack } = await import('data:text/javascript;base64,' + Buffer.from(text).toString('base64'));
export async function stops() {
  const index = JSON.parse(fs.readFileSync(site + 'c/index.json')), faces = await open(index), out = [];
  for (const f of fs.readdirSync(site + 'c')) if (f !== 'index.json') for (const [k, v] of Object.entries(JSON.parse(fs.readFileSync(site + 'c/' + f)))) if (/^-?\d+_-?\d+$/.test(k)) { const [i, j] = k.split('_').map(Number); for (const [x, y, , signs] of unpack(v, faces)) if (signs.some(s => s[0] === '=stop')) out.push([x + i * 2000, y + j * 2000]); }
  return out;
}
