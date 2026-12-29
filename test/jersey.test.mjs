// Fronts of the houses across the Hudson (site/js/street-walls.js), and whether what we know of the houses outside the city still fits their lists.
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs'; import zlib from 'node:zlib'; import { STYLES } from '../site/js/wall-styles.js';
const { FRONT, NO_DOOR, SHOPS, SIDE, Streets, curbs, dressed, known, lanes, level, steep, towards } = await import('../site/js/street-walls.js'); const D = new URL('../site/data/', import.meta.url), json = f => JSON.parse(fs.readFileSync(new URL(f, D))), raw = t => zlib.inflateRawSync(Buffer.from(t, 'base64'));

test('a row of houses has its doors on the street and none between neighbours or at the back', () => {
  const box = (x, y, w, d) => [x, y, x + w, y, x + w, y + d, x, y + d], rings = [box(100, 109, 6, 14), box(106, 109, 6, 14), box(112, 109, 6, 14), box(100, 140, 6, 12)], s = new Streets(rings, new Float32Array([0, 100, 118, 100, 3, 118, 100, 300, 100, 3, 126, 0, 126, 130, 3]));
  assert.deepEqual([...s.of(rings[0]).walls], [FRONT, SIDE, 0, SIDE]); assert.deepEqual([...s.of(rings[1]).walls], [FRONT, SIDE, 0, SIDE]); assert.equal(s.of(rings[1]).wide, 6);
  assert.deepEqual([...s.of(rings[2]).walls], [FRONT, NO_DOOR, SIDE, SIDE], 'the house on the corner has windows on both streets, and one door'); assert.equal(s.of(rings[3]), null, 'a house behind others has no front');
});
test('a shop has its windows on the busy street, not in the alley behind', () => {
  const s = new Streets([[0, 10, 6, 10, 6, 30, 0, 30], [6, 10, 12, 10, 12, 30, 6, 30]], new Float32Array([-50, 0, 60, 0, 3, -50, 42, 60, 42, 1, 20, -20, 20, 60, 3]));
  assert.deepEqual([...s.of([0, 10, 6, 10, 6, 30, 0, 30], 1).walls], [NO_DOOR, SIDE, SHOPS, SIDE]); assert.deepEqual([...s.of([6, 10, 12, 10, 12, 30, 6, 30], 1).walls], [NO_DOOR, NO_DOOR, SHOPS, SIDE]);
});
test('curbs lie on both sides of a street and lead into it', () => {
  const net = curbs(new Float32Array([0, 100, 300, 100, 3])); const a = net.hit(50, 109, 0, -1, 16); assert.ok(Math.abs(a - 4.4) < .01 && net.into); const b = net.hit(50, 90, 0, 1, 16); assert.ok(Math.abs(b - 5.4) < .01 && net.into); net.hit(50, 100, 0, 1, 16); assert.equal(net.into, false);
});
test('brick and wood look like it', () => {
  const brick = 1 | 1 << 3 | 1 << 5, wood = 2 | 1 << 3 | 1 << 5; for (const a of [.1, .5, .9]) for (const b of [.1, .5, .9]) { assert.equal(dressed(brick, 11, 90, 6, .5, a, b)[0], 1); assert.equal(dressed(wood, 9, 90, 7, .5, a, b)[0], 5); assert.equal(dressed(brick | 3 << 5, 18, 400, 16, .5, a, b)[0], 0); }
  assert.equal(dressed(0, 9, 90, 7, .5, .5, .5), null);
});
test('roofs follow the age: new houses and half storeys pitched, three old whole storeys flat with a cornice', () => {
  const wood = age => 2 | age << 3 | 1 << 5; assert.ok(steep(wood(3))); assert.ok(steep(wood(1) | 128)); assert.ok(!steep(wood(1))); assert.ok(level(wood(1), 9.5)); assert.ok(!level(wood(1), 7)); assert.ok(!level(wood(1) | 128, 9.5)); assert.ok(!level(wood(3), 9.5)); assert.ok(!level(0, 9.5)); assert.ok(level(wood(2) | 4, 5)); assert.ok(level(0, 5, 600)); assert.equal(dressed(0, 5, 400, 20, .5, .5, .5)[0], 6); assert.equal(dressed(4 | 2, 5, 100, 6, .5, .5, .5)[0], 6);
  const style = dressed(wood(1), 9.5, 90, 7, .5, .3, .3); assert.equal(STYLES.filter(s => s.kind === 5)[style[1]].name, 'wooden row house');
});
test('streets come from all squares around, in metres from the corner of this one', () => { const all = { '-4_1': [[3, 'A', -79990, 20100, 100, 0]], '-5_1': [[1, 'B', -80100, 25000, 100, 0]], '0_0': [[1, 'C', 0, 0, 100, 0]] }; assert.deepEqual([...lanes(all, -4, 1, 2000)], [-10, 500, 0, 500, 1, 1, 10, 11, 10, 3]); });
test('every square with known houses is asked for', () => { for (const k of Object.keys(json('fronts-nj.json'))) assert.ok(known(...k.replace('f', '').split('_').map(Number)), k); });
test('there is a byte for each house: else the count of houses changed, see tools/photo/fit.py', () => {
  const about = { ...json('fronts-nj.json') }, roofs = {}; for (const f of fs.readdirSync(new URL('r/', D))) Object.assign(roofs, json('r/' + f)); let bad = [];
  for (const kind of 'mf') for (const f of fs.readdirSync(new URL(kind + '/', D))) for (const [k, v] of Object.entries(json(`${kind}/${f}`))) { const b = raw(v), n = b.readUInt32LE(0) + b.readUInt32LE(4), own = kind === 'f' ? k + 'f' : k; for (const list of [about, roofs]) if (list[own] && raw(list[own]).length !== n) bad.push(own); }
  assert.deepEqual(bad.slice(0, 8), []);
});
test('a house further out has its door on the side of its street', () => {
  const house = [0, 0, 10, 0, 10, 14, 0, 14]; for (const [code, wall] of [[1, 1], [5, 2], [8, 3], [12, 0]]) assert.deepEqual([...towards(house, code).walls].map((v, i) => v === 128 ? i : -1).filter(i => i >= 0), [wall]);
  assert.equal(towards(house, 0), null); assert.equal(towards(house, 5).walls.filter(v => v).length, 1);
});
test('each house further out has its four bits: else the count of houses changed, see tools/metro/doors.py', () => {
  const sides = {}, bad = []; let some = 0, all = 0; for (const f of fs.readdirSync(new URL('e/', D))) Object.assign(sides, json('e/' + f));
  for (const f of fs.readdirSync(new URL('m/', D))) for (const [k, v] of Object.entries(json('m/' + f))) { if (!sides[k]) continue; const b = raw(v), n = b.readUInt32LE(0) + b.readUInt32LE(4), own = raw(sides[k]); if (own.length !== n + 1 >> 1) bad.push(k); all += n; for (const c of own) some += (c & 15 ? 1 : 0) + (c > 15 ? 1 : 0); }
  assert.deepEqual(bad.slice(0, 8), []); assert.ok(some > all * .8, `${some} of ${all}`);
});
