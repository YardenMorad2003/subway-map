import test from 'node:test'; import assert from 'node:assert/strict';
import { clip, notch, onRoof, stepped } from '../site/js/flat-roofs.js'; import { frame } from '../site/js/low-houses.js'; import { pack, tops } from '../tools/suburbs/roof-tops.mjs';
const area = r => { let A = 0; for (let q = 0, n = r.length / 2; q < n; q++) { const e = (q + 1) % n; A += (r[q * 2] * r[e * 2 + 1] - r[e * 2] * r[q * 2 + 1]) / 2; } return A; };

test('a lower wing is cut off the outline, and the walls keep their numbers', () => {
  const square = [0, 0, 10, 0, 10, 10, 0, 10], corner = notch(square, [0, 1, 2, 3], [6, 13, 6, 13]); assert.equal(area(corner.ring), 84); assert.deepEqual(corner.from, [2, 3, 0, 1, -1, -1]);
  const side = notch(square, [0, 1, 2, 3], [4, 6, -3, 5]); assert.equal(area(side.ring), 90); assert.equal(side.from.filter(q => q === 0).length, 2);
  const end = notch(square, [0, 1, 2, 3], [-3, 4, -3, 13]); assert.equal(area(end.ring), 60); assert.equal(notch(square, [0, 1, 2, 3], [4, 6, 2, 5]), null, 'not from the middle'); assert.equal(Math.abs(area(clip(square, [6, 13, 6, 13]))), 16);
});
// A school of 80 x 50 m, turned: roof at 6 m, a hall of 20 x 20 m that is 11 m high at one corner, a wing of 20 x 15 m that is 3.5 m high at the other, two machines, and the ground it stands on seems to fall by 3 m.
const turn = Math.PI / 7, c = Math.cos(turn), s = Math.sin(turn), at = (u, v) => [u * c - v * s, u * s + v * c], outline = [[0, 0], [80, 0], [80, 50], [0, 50]].flatMap(p => at(...p));
const height = (u, v) => u < 20 && v < 20 ? 11 : u > 60 && v > 35 ? 3.5 : u > 30 && u < 34 && v > 20 && v < 23 || u > 50 && u < 53 && v > 10 && v < 16 ? 7.8 : 6;
test('the scan of a school gives its wings and machines, also on a slope, and what is packed comes back', () => {
  const f = frame(outline), u = [], v = [], z = []; let k = 1; const chance = () => (k = k * 16807 % 2147483647) / 2147483647; for (let i = 0; i < 14000; i++) { const p = chance() * 80, q = chance() * 50, [x, y] = at(p, q); u.push(x * f.c + y * f.s); v.push(-x * f.s + y * f.c); z.push(height(p, q) + p / 80 * 3 - 1.5 + (chance() - .5) * .1); }
  const t = tops(f, outline, u, v, z, 6); assert.ok(Math.abs(t.roof - 6) < .7); assert.equal(t.steps.length, 1); assert.equal(t.lows.length, 1); assert.equal(t.machines.length, 2); assert.ok(Math.abs(t.steps[0][4] - t.roof - 5) < .4); assert.ok(Math.abs(t.roof - t.lows[0][4] - 2.5) < .4);
  const [none, back] = onRoof(new Uint8Array(pack([null, t], [null, f.box]))); assert.equal(none, null); assert.deepEqual([back.lows.length, back.steps.length, back.machines.length], [1, 1, 2]);
  const got = stepped(outline, back, back.roof, .3); assert.equal(got.wings.length, 2); assert.equal(got.bits.length, 2); assert.ok(Math.abs(area(got.ring) - 3700) < 60, 'the outline without the low wing'); const [low, high] = got.wings; assert.ok(low.low === 0 && Math.abs(Math.abs(area(low.ring)) - 300) < 60); assert.ok(high.low === back.roof && Math.abs(Math.abs(area(high.ring)) - 400) < 60);
  for (const p of got.wings) assert.ok(area(p.ring) > 0, 'turns left, or its walls are seen from inside');
});
test('a flat roof without anything on it stays bare', () => {
  const f = frame(outline), u = [], v = [], z = []; for (let i = 0; i < 80; i++) for (let j = 0; j < 50; j++) { const [x, y] = at(i + .5, j + .5); u.push(x * f.c + y * f.s); v.push(-x * f.s + y * f.c); z.push(5 + (i * 7 + j * 3) % 5 * .02); }
  const t = tops(f, outline, u, v, z, 5); assert.deepEqual([t.lows.length, t.steps.length, t.machines.length], [0, 0, 0]);
});
test('a tower on a wide base is one block with an uneven top, not a bundle of machines', () => {
  const tall = (u, v) => u > 30 && u < 60 && v > 14 && v < 36 ? (u - 30) % 8 < 1.2 ? 52 + u % 3 : u < 38 ? 44 : 45.2 : u > 10 && u < 13 && v > 20 && v < 24 ? 7.6 : 6, f = frame(outline), u = [], v = [], z = [];
  for (let i = 0; i < 160; i++) for (let j = 0; j < 100; j++) { const p = (i + .5) / 2, q = (j + .5) / 2, [x, y] = at(p, q); u.push(x * f.c + y * f.s); v.push(-x * f.s + y * f.c); z.push(tall(p, q)); }
  const t = tops(f, outline, u, v, z, 6), size = t.steps.reduce((n, e) => n + (e[1] - e[0]) * (e[3] - e[2]), 0); assert.ok(t.steps.length < 4 && Math.abs(size - 660) < 130, `${t.steps.length} blocks of ${size} m2`); assert.ok(t.steps.every(e => e[4] > 43 && e[4] < 47));
  const [back] = onRoof(new Uint8Array(pack([t], [f.box]))), got = stepped(outline, back, back.roof, .3); for (const [corners] of got.bits) { const z = corners.map(p => p[2]), low = Math.min(...z); assert.ok(Math.max(...z) - low < 9, 'a machine stands on the tower, not on the base'); }
});
