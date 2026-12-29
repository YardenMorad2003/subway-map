// The streets of the suburbs (site/js/suburb-streets.js), tried on a made-up square: a crossing of two streets, a dead end with a turning circle and two driveways.
import test from 'node:test'; import assert from 'node:assert/strict';
import { lanes, read, suburb } from '../site/js/suburb-streets.js';
import { FACE, ROAD, WALK } from '../site/js/street-shapes.js';

/** As tools/suburbs/streets.py writes a square. */
function packed({ streets, drives = [], rounds = [], crossings = [] }) {
  const b = [], number = v => { v = v >= 0 ? v * 2 : -v * 2 - 1; while (v > 127) { b.push(v & 127 | 128); v = Math.floor(v / 128); } b.push(v); }, line = p => { number(p.length / 2); let x = 0, y = 0; for (let i = 0; i < p.length; i += 2) { const u = Math.round(p[i] * 4), v = Math.round(p[i + 1] * 4); number(u - x); number(v - y); x = u; y = v; } };
  number(streets.length); for (const s of streets) { b.push(s.a, Math.round(s.wide * 4), s.c || 0, s.d || 0); line(s.p); }
  number(drives.length); for (const d of drives) { b.push(d.f); line(d.p); } number(rounds.length); for (const r of rounds) r.forEach(v => number(Math.round(v * 4)));
  number(crossings.length); for (const c of crossings) { number(Math.round(c[0] * 4)); number(Math.round(c[1] * 4)); b.push(c[2], Math.round(c[3] * 4), c[4]); } return new Uint8Array(b);
}
const BOTH = 16 | 32 | 64 | 128;   // sidewalks, curb, lamps
const square = packed({
  streets: [{ a: 3 | BOTH, wide: 10.5, c: 1, d: 8 << 4 | 2 << 4, p: [600, 1000, 1000, 1000] }, { a: 3 | BOTH, wide: 10.5, c: 1, p: [1000, 1000, 1400, 1000] }, { a: 0 | BOTH, wide: 9, c: 4, d: 2 << 4, p: [1000, 700, 1000, 1000] }, { a: 0 | 64, wide: 9, p: [1000, 1000, 1000, 1150, 1040, 1300] }, { a: 0 | BOTH, wide: 9, c: 16, p: [1400, 1000, 2300, 1000] }],
  drives: [{ f: 1 | 2, p: [1004.2, 1100, 1022, 1100] }, { f: 16, p: [800, 1004.95, 800, 1020] }], rounds: [[1040, 1300, 11]], crossings: [[1200, 1000, 0, 10.5, 2]],
});

test('reads back what the tool wrote', () => {
  const v = read(square); assert.equal(v.streets.length, 5); assert.equal(v.streets[0].wide, 10.5); assert.deepEqual(v.streets[0].walk, [true, true]); assert.equal(v.streets[4].guest, true); assert.deepEqual(v.streets[3].p, [1000, 1000, 1000, 1150, 1040, 1300]); assert.equal(v.drives[0].box, true); assert.deepEqual(v.rounds, [[1040, 1300, 11]]);
});

test('a crossing, a dead end and driveways become roads, curbs, sidewalks and paint', () => {
  const out = suburb(square, { at: [40000, 40000] }), P = out.position, A = out.about, I = out.index; assert.ok(P.every(Number.isFinite)); assert.ok(I.length > 300);
  let road = 0, walk = 0, face = 0; for (let t = 0; t < I.length; t += 3) {
    const [a, b, c] = [I[t], I[t + 1], I[t + 2]], kind = A[a * 4], size = ((P[b * 3] - P[a * 3]) * -(P[c * 3 + 2] - P[a * 3 + 2]) + (P[b * 3 + 2] - P[a * 3 + 2]) * (P[c * 3] - P[a * 3])) / 2;   // seen from above, in square metres
    if (kind === ROAD || kind === WALK) assert.ok(size > -1e-6, 'a surface looks down'); if (kind === ROAD) road += size; if (kind === WALK) walk += size; if (kind === FACE) face++;
  }
  // 1,250 m of street, 10.5 and 9 m wide, a turning circle and two driveways
  assert.ok(road > 13500 && road < 14800, `roads cover ${road} m2`); assert.ok(walk > 2800 && walk < 4200, `sidewalks cover ${walk} m2`); assert.ok(face > 100);
  for (const t of out.tiles) for (const [from, n] of t.parts) assert.ok(from + n <= I.length);
  const kinds = new Set(); for (let i = 0; i < out.sort.length; i += 4) kinds.add(out.sort[i]); assert.ok(kinds.has(2), 'a double yellow line'); assert.ok(kinds.has(3), 'a zebra'); assert.ok(kinds.has(5), 'a stop line');
  assert.ok(out.ways.length >= 3, 'lanes for cars'); assert.equal(out.boxes.length, 4); const cars = []; for (let i = 0; i < out.along.length; i += 5) cars.push(out.along[i]); assert.ok(cars.includes(0), 'a lamp'); assert.ok(cars.some(k => k >= 9), 'a car');
  // nothing of the neighbour's street beyond the corner at x = 1400 is drawn here
  for (let i = 0; i < P.length; i += 3) assert.ok(P[i] < 1425, 'a neighbouring square draws its own streets');
});

test('the trees learn where the roads are', () => { const rings = lanes(square); assert.ok(rings.length >= 5); assert.equal(rings[0][0].length, 8); });
