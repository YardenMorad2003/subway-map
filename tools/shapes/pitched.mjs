// The fitting half of pitched.py: takes the points of the laser scan on churches, halls and villas and lays level, two-sided, four-sided and leaning roofs on them, with the cuts and forms of small-shapes.mjs.
//   node tools/shapes/pitched.mjs IN.json OUT.json      IN: [{ X, Y: outline in decimetres, x, y, z: points in metres, z above the ground }], OUT: for each one { err, parts: [{ X, Y, kind, step, eaves, rise, top, err }] } or null
import fs from 'fs'; import { inManhattan } from '../../site/js/small-houses.js'; import { WIDEST, cover, roof, split } from './small-shapes.mjs';
const { min, abs, floor, round } = Math, MANY = 4000; WIDEST.of = +process.env.WIDEST || 17;
export function fitted({ X, Y, x, y, z, small, at: [a, b] = [0, 0] }, most = 14) {
  if (small && !inManhattan(a, b)) return null;   // measured by small-shapes.mjs
  let at = Array.from(z, (_, i) => i); if (at.length > MANY) { const s = at.length / MANY; at = Array.from({ length: MANY }, (_, i) => floor(i * s)); }
  if (at.length < 60) return null; const got = split(cover({ X, Y, at }, x, y, z), x, y, z, most, at.length, true); if (got.some(p => p.none && p.at.length > at.length * .2)) return null;
  const err = got.reduce((s, p) => s + p.err, 0) / at.length; return { err: round(err * 1000) / 1000, parts: got.filter(p => !p.none).map(({ X, Y, kind, step, eaves, rise, top, err, at }) => ({ X, Y, kind, step, eaves, rise, top, err: round(err / at.length * 1000) / 1000 })) };
}
if (process.argv[1]?.endsWith('pitched.mjs')) { const [, , from, to] = process.argv; fs.writeFileSync(to, JSON.stringify(JSON.parse(fs.readFileSync(from)).map(h => fitted(h)))); }
