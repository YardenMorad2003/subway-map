// The streets of the suburbs (site/js/suburb-streets.js), tried on a made-up square: a crossing of two streets, a dead end with a turning circle and two driveways.
import test from 'node:test'; import assert from 'node:assert/strict';
import { lanes, read, suburb } from '../site/js/suburb-streets.js';
import { FACE, ROAD, WALK } from '../site/js/street-shapes.js';

/** As tools/suburbs/streets.py writes a square. */
function packed({ streets, drives = [], rounds = [], crossings = [], masts = [], boards = [] }) {
  const b = [], number = v => { v = v >= 0 ? v * 2 : -v * 2 - 1; while (v > 127) { b.push(v & 127 | 128); v = Math.floor(v / 128); } b.push(v); }, line = p => { number(p.length / 2); let x = 0, y = 0; for (let i = 0; i < p.length; i += 2) { const u = Math.round(p[i] * 4), v = Math.round(p[i + 1] * 4); number(u - x); number(v - y); x = u; y = v; } };
  number(streets.length); for (const s of streets) { b.push(s.a, Math.round(s.wide * 4), s.c || 0, s.d || 0); line(s.p); }
  number(drives.length); for (const d of drives) { b.push(d.f); line(d.p); } number(rounds.length); for (const r of rounds) r.forEach(v => number(Math.round(v * 4)));
  number(crossings.length); for (const c of crossings) { number(Math.round(c[0] * 4)); number(Math.round(c[1] * 4)); b.push(c[2], Math.round(c[3] * 4), c[4]); }
  number(masts.length); for (const m of masts) { number(Math.round(m[0] * 4)); number(Math.round(m[1] * 4)); b.push(m[2]); } number(boards.length); for (const [x, y, turn, text] of boards) { number(Math.round(x * 4)); number(Math.round(y * 4)); const q = new TextEncoder().encode(text); b.push(turn, q.length, ...q); } return new Uint8Array(b);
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

test('a highway with a ramp gets lanes, a barrier, a board, and no curb', () => {
  // three lanes one way with shoulders, a ramp that leaves it, a signal mast and the board of the exit
  const b = packed({ streets: [{ a: 6 | 8, wide: 14.4, p: [200, 500, 900, 500] }, { a: 6 | 8, wide: 14.4, p: [900, 500, 1700, 500] }, { a: 7 | 8, wide: 6.6, p: [900, 500, 1100, 480, 1300, 420] }], masts: [[300, 300, 64]], boards: [[914, 489, 128, 'EXIT 9|NJ 18|New Brunswick']] });
  const v = read(b); assert.deepEqual(v.masts, [[300, 300, Math.PI / 2]]); assert.equal(v.boards[0][3], 'EXIT 9|NJ 18|New Brunswick');
  const out = suburb(b, { at: [0, 0] }), A = out.about; assert.ok(out.position.every(Number.isFinite)); for (let i = 0; i < A.length; i += 4) assert.notEqual(A[i], FACE, 'no curb stone on a highway');
  assert.ok(out.walls.length >= 8, 'a barrier along both pieces of the highway'); assert.equal(out.poles.length, 0, 'no wooden poles along a highway'); assert.equal(out.boards.length, 1); const kinds = []; for (let i = 0; i < out.sort.length; i += 4) kinds.push(out.sort[i]);
  assert.ok(kinds.filter(k => k === 1).length >= 4, 'dashes between three lanes'); assert.ok(kinds.includes(0), 'a white line before the shoulder'); assert.ok(kinds.includes(2), 'a yellow line on the left');
  const things = []; for (let i = 0; i < out.along.length; i += 5) things.push(out.along[i]); assert.ok(things.includes(1), 'the signal mast'); assert.ok(!things.includes(0), 'no lamps'); assert.ok(out.ways.length >= 2, 'lanes for cars');
});
test('the roof of a mall gets rows of machines, all of them on the roof', async () => {
  const { machines } = await import('../site/js/low-houses.js'), r = [0, 0, 120, 0, 120, 70, 60, 70, 60, 40, 0, 40], small = machines([0, 0, 30, 0, 30, 20, 0, 20], 8, .37, 600), wide = machines(r, 9, .37, 6600);
  assert.ok(small.length <= 7); assert.ok(wide.length > 15 && wide.length <= 150, `${wide.length} boxes`);
  for (const [corners, faces] of wide) { assert.equal(faces.length, 30); for (const [x, y, z] of corners) { assert.ok(x > 0 && x < 120 && y > 0 && y < 70 && !(x < 60 && y > 40), 'inside the outline'); assert.ok(z >= 9 && z < 12); } }
});
test('a back yard: a fence along the back, one side and a shed, all within the yard', async () => {
  const { shapes } = await import('../site/js/suburb-yard-shapes.js'), yard = (x, y, turn, lb, ls, bits) => [x * 32 & 255, x * 32 >> 8, y * 32 & 255, y * 32 >> 8, turn, lb * 4, ls * 4, bits];
  const out = shapes(new Uint8Array([...yard(500, 400, 0, 20, 10, 0 | 4 | 8 | 32), ...yard(1500, 1400, 64, 16, 8, 2 | 4 | 16)]));
  assert.equal(out.length, 4); const [a, , , d] = out; assert.equal(a.P.length, ((8 + 4) * 6 + 5 * 6) * 3, 'panels of two fences and a shed'); assert.equal(d.P.length, ((7 + 4) * 3 + 2 * 2) * 6 * 3, 'two hedges of bushes'); assert.equal(a.P.length, a.N.length); assert.equal(a.P.length, a.C.length);
  for (let i = 0; i < a.P.length; i += 3) { assert.ok(a.P[i] >= 499.9 && a.P[i] <= 520.1 && -a.P[i + 2] >= 399.9 && -a.P[i + 2] <= 410.1, 'the house side is to the left of the back line'); assert.ok(a.P[i + 1] >= 0 && a.P[i + 1] < 3); }
  for (let i = 0; i < d.P.length; i += 3) assert.ok(d.P[i] > 1490 && d.P[i] < 1501 && -d.P[i + 2] > 1399 && -d.P[i + 2] < 1417);
});
test('courts, a pool, a track and a row of stalls of the suburbs', async () => {
  const { box, read, shapes } = await import('../site/js/suburb-ground-shapes.js'), b = [], number = v => { v = v >= 0 ? v * 2 : -v * 2 - 1; while (v > 127) { b.push(v & 127 | 128); v = Math.floor(v / 128); } b.push(v); };
  const ring = (kind, r) => { b.push(kind); number(r.length / 2); number(r[0] * 4); number(r[1] * 4); for (let i = 2; i < r.length; i++) number((r[i] - r[i - 2]) * 4); };
  number(3); ring(4, [300, 300, 336, 300, 336, 318, 300, 318]); ring(7, [1500, 500, 1510, 500, 1510, 505, 1500, 505]); ring(1, [100, 1100, 200, 1100, 200, 1164, 100, 1164]); number(1); b.push(1 | 2 | 4); for (const v of [400, 800, 54, 0]) number(v * 4);
  const v = read(new Uint8Array(b)); assert.deepEqual(v.areas[1], [7, [1500, 500, 1510, 500, 1510, 505, 1500, 505]]); assert.deepEqual(v.rows, [[7, 400, 800, 454, 800]]);
  const f = box(v.areas[0][1]); assert.ok(Math.abs(f.l - 18) < .01 && Math.abs(f.w - 9) < .01 && Math.abs(f.x - 318) < .01);
  const out = shapes(v); assert.equal(out.length, 4); assert.ok(out[0].P.length > 300, 'two tennis courts with their lines, and the stalls'); assert.equal(out[1].P.length, 2 * 2 * 3 * 3, 'water and its edge'); assert.equal(out[2].P.length, 0, 'grass is left to the photo');
  for (const q of out) { assert.equal(q.P.length, q.N.length); assert.equal(q.P.length, q.C.length); assert.ok(q.P.every(Number.isFinite)); for (let i = 1; i < q.P.length; i += 3) assert.ok(q.P[i] >= 0 && q.P[i] < 2); }
});
