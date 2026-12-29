// A small map of what the street data paves round a place, 3 m to a letter: R road, w walk, P square, # a place where people of life-moves.js may stand (ways.plaza), . nothing.
//   node tools/life/paving.mjs x y metres
import fs from 'node:fs'; import { register } from 'node:module';
const root = new URL('../../site/', import.meta.url); register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) { return s === 'three' ? { url: '${root}vendor/three.module.js', shortCircuit: true } : n(s, c); }`));
const { streets } = await import(root + 'js/street-shapes.js'), { unzip } = await import(root + 'js/shapes.js'), { Things } = await import(root + 'js/things.js'), { BIKE, BUS, Moves, STEP, drive } = await import(root + 'js/life-moves.js');
const packed = async (d, i, j) => { const f = new URL(`data/${d}/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`, root); if (!fs.existsSync(f)) return null; const t = JSON.parse(fs.readFileSync(f))[`${i}_${j}`]; return t && unzip(t); };
const { paved } = await import(root + 'js/life-ways.js');
const [x, y, R] = process.argv.slice(2).map(Number), i = Math.floor(x / 2000), j = Math.floor(y / 2000), v = streets(await packed('g', i, j)), plaza = new Set(v.ways.plaza);
const what = paved(v), X = i * 2000, Y = j * 2000; for (let b = y + R; b >= y - R; b -= 6) { let row = ''; for (let a = x - R; a <= x + R; a += 3) { const w = what(a - X, b - Y), p = plaza.has(Math.floor((a - X) / 3) * 666 + Math.floor((b - Y) / 3)); row += p ? '#' : w & 4 ? 'R' : w & 2 ? 'P' : w & 1 ? 'w' : '.'; } console.log(row); }
