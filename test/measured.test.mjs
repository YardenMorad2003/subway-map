// Small houses as the laser scan saw them: the fit (tools/shapes/small-shapes.mjs) and what the map makes of it (site/js/measured.js).
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs';
const { square, packed, roof } = await import('../tools/shapes/small-shapes.mjs'), { buildings } = await import('../tools/shapes/small-rings.mjs'), { read, unzip, city } = await import('../site/js/shapes.js'), { remade, unpacked } = await import('../site/js/measured.js');
const D = new URL('../site/data/', import.meta.url).pathname, looks = JSON.parse(fs.readFileSync(D + 'looks.json')), bytes = await unzip(JSON.parse(fs.readFileSync(D + 'd/1_-1.json'))['4_-3']), d = read(bytes), list = buildings(d);

/** A house of 8 by 14 m on ground of 20 m, as the model has it with a flat roof, and points on what stands there: `up(x, y)` is the height above the ground, `at` where it stands. */
const house = (at, up, seed = 1) => {
  const X = [0, 140, 140, 0].map(v => v + at[0] * 10), Y = [0, 0, 80, 80].map(v => v + at[1] * 10), pts = []; let q = seed; const chance = () => (q = (q * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 4200; i++) { const x = -3 + 20 * chance(), y = -3 + 14 * chance(), h = up(x, y); pts.push([x + at[0], y + at[1], 20 + h + (chance() - .5) * .08, h < .1 ? 2 : 1]); }
  return { h: { b: 0, first: [X[0], Y[0]], parts: [{ X, Y, feet: [0, 0, 0, 0], front: [0, 0, 1, 0], top: 65, kind: 0, step: -2, area: 112 }], area: 112 }, get: () => [0, 1, 2, 3].map(k => Float64Array.from(pts, p => p[k])) };
};
const within = (x, y) => x > 0 && x < 14 && y > 0 && y < 8;

test('a gable roof, its dormer and a porch are found where they stand', () => {
  const { h, get } = house([300, 400], (x, y) => { if (y > 8 && y < 10 && x > 3 && x < 11) return 2.9 - (y - 8) * .2; if (!within(x, y)) return 0; const main = 8 - Math.abs(y - 4) * .7; return Math.max(main, Math.abs(x - 7) < 1.2 && y > 5 && y < 7 ? 7.6 : 0); });
  const all = square([h], get), m = all[0]; assert.ok(m.changed); assert.equal(m.parts.length, 1); assert.equal(m.parts[0].kind, 1); for (const [x, y] of [[2, 1], [5, 4], [12, 7]]) assert.ok(Math.abs(roof(m.parts[0], 300 + x, 400 + y) - (8 - Math.abs(y - 4) * .7)) < .25);
  assert.equal(m.dormers.length, 1); const [g] = m.dormers; assert.ok(Math.abs(g.x - 307) < .5 && Math.abs(g.y - 407) < .5 && Math.abs(g.top - 7.6) < .3 && Math.abs(g.half - 1.2) < .4 && Math.sin(g.way) > .99);
  assert.equal(m.more.length, 1); const [p] = m.more; assert.ok(Math.abs(p.x - 307) < .4 && Math.abs(p.y - 408) < .1 && Math.abs(p.half - 4) < .4 && Math.abs(p.deep - 2) < .3 && Math.abs(p.top - 2.9) < .15 && Math.abs(p.low - 2.5) < .15 && p.street);
});

test('a house with a wing gets two sloped roofs for the lid of the model, whatever tree stands beside it', () => {
  const { h } = house([300, 400], () => 0), X = [0, 140, 140, 60, 60, 0].map(v => 3000 + v), Y = [0, 0, 60, 60, 130, 130].map(v => 4000 + v); h.parts[0] = { ...h.parts[0], X, Y, feet: X.map(() => 0), front: X.map(() => 0), top: 95, area: 126 }; h.area = 126;
  const up = (x, y) => x < 0 || y < 0 || x > 14 || y > 13 || x > 6 && y > 6 ? 0 : Math.max(y < 6 ? 9.5 - Math.abs(y - 3) * 1.1 : 0, x < 6 ? 9.5 - Math.abs(x - 3) * 1.1 : 0), pts = []; let q = 7; const chance = () => (q = (q * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 5000; i++) { const x = -3 + 20 * chance(), y = -3 + 19 * chance(), tree = Math.hypot(x - 14, y - 6) < 2.5 && i % 2, z = tree ? 4 + 10 * chance() : up(x, y); pts.push([300 + x, 400 + y, 20 + z, z < .1 ? 2 : 1]); }
  const [m] = square([h], () => [0, 1, 2, 3].map(k => Float64Array.from(pts, p => p[k]))); assert.ok(m.changed && m.parts.length > 1); let err = 0, n = 0; for (let x = .5; x < 14; x++) for (let y = .5; y < 13; y++) if (up(x, y)) { const k = m.parts.find(p => { let c = false; for (let a = 0, b = p.X.length - 1; a < p.X.length; b = a++) if (p.Y[a] > y * 10 + 4000 !== p.Y[b] > y * 10 + 4000 && x * 10 + 3000 < (p.X[b] - p.X[a]) * (y * 10 + 4000 - p.Y[a]) / (p.Y[b] - p.Y[a]) + p.X[a]) c = !c; return c; }); if (k) { err += Math.min(3, Math.abs(roof(k, 300 + x, 400 + y) - up(x, y))); n++; } } assert.ok(n > 100 && err / n < .5, `${err / n}`);
});

test('a house that fits the scan stays as it is, and one torn down too', () => { for (const up of [(x, y) => within(x, y) ? 6.5 : 0, () => 0, (x, y) => within(x, y) ? 6.5 - x * .03 : 0]) { const { h, get } = house([300, 400], up), [m] = square([h], get); assert.ok(!m || !m.changed && !m.dormers.length && !m.more.length); } });

test('a higher half gets walls down to the lower one, none where it is hidden', () => {
  const { h, get } = house([300, 400], (x, y) => within(x, y) ? x < 6 ? 4 : 8 : 0), [m] = square([h], get); assert.equal(m.parts.length, 2); const [low, high] = [...m.parts].sort((a, b) => a.top - b.top); assert.ok(Math.abs(low.top - 40) < 2 && Math.abs(high.top - 80) < 2);
  assert.equal(low.feet.filter(f => f < 0).length, 1); assert.equal(high.feet.filter(f => f > 30 && f < 42).length, 1); assert.equal(low.front.reduce((a, b) => a + b) + high.front.reduce((a, b) => a + b), 2); assert.deepEqual([m.parts[0].X[0], m.parts[0].Y[0]], h.first);
});

test('the map gets the new houses in the place of the old, and leaves the others alone', () => {
  const some = new Set(list.filter(h => h.parts.length === 1 && h.parts[0].X.length === 4 && h.area > 60 && h.area < 200).slice(0, 40)), twins = new Map(); for (const h of list) { const k = h.first.join(); twins.set(k, (twins.get(k) || 0) + 1); } for (const h of list.filter(h => twins.get(h.first.join()) > 1).slice(0, 6)) some.add(h);   // houses that share their first corner too
  const all = [...some].map(h => { const [p] = h.parts, over = { X: p.X.slice(0, 3), Y: p.Y.slice(0, 3) }; return { h, changed: true, parts: [{ ...p, kind: 3, step: 0, eaves: 61, rise: .5, top: 80, over: p.X.length === 4 ? over : null, feet: p.feet.map(f => f && 33) }, ...h.parts.slice(1)], dormers: [{ part: 0, x: p.X[0] / 10 + 2, y: p.Y[0] / 10, half: 1.2, top: 8, slope: 1, wall: false }], more: [{ x: p.X[0] / 10, y: p.Y[0] / 10, way: -1, half: 2, deep: 1.8, top: 3, low: 2.6, street: 1 }] }; });
  const e = remade(read(bytes), unpacked(new Uint8Array(packed(all)))), after = buildings(e); assert.equal(after.length, list.length); const own = new Map(all.map(m => [m.h.b, m])); let same = 0;
  after.forEach((h, b) => { const m = own.get(b); if (!m) { same++; assert.deepEqual(h, list[b]); return; } assert.deepEqual(h.first, list[b].first); assert.deepEqual([h.parts[0].X, h.parts[0].Y, h.parts[0].kind, h.parts[0].eaves, h.parts[0].top, h.parts[0].feet], [m.parts[0].X, m.parts[0].Y, 3, 61, 80, m.parts[0].feet]); assert.equal(h.parts.length, m.parts.length); }); assert.equal(same, list.length - all.length);
  assert.equal(e.extra.size, all.length); const { porches: [p], dormers: [g] } = e.extra.get(all[0].h.b); assert.ok(Math.abs(p.half - 2) < .01 && Math.abs(p.low - 2.6) < .03 && Math.abs(Math.cos(p.way) - Math.cos(-1)) < .001 && p.street); assert.ok(g.slope && !g.wall && Math.abs(g.top - 8) < .01);
  const was = city(d, looks.palette, 2000, []), now = city(e, looks.palette, 2000, []), count = l => l.reduce((n, p) => n + p.index.length, 0); assert.ok(count(now) > count(was)); for (const p of now) for (const v of p.position) assert.ok(Number.isFinite(v) && Math.abs(v) < 4000);
});
