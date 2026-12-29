// Two things that a version lost without any test noticing (job 187).
import test from 'node:test'; import assert from 'node:assert/strict'; import { register } from 'node:module';
const root = new URL('../site/', import.meta.url); register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) { return s === 'three' ? { url: '${root}vendor/three.module.js', shortCircuit: true } : n(s, c); }`));
const { Shops } = await import(root + 'js/shops.js'), { ways } = await import(root + 'js/life-ways.js'), { SOLID, DASH } = await import(root + 'js/street-shapes.js');

test('ground floors of drawn buildings stay when a further part of them arrives', async () => {
  const part = (x, name) => [new Float32Array([x, 0, 1, 0, 10, .5, .5, .5]), new Float32Array([x, 0, 1, 0, 10, .5, .5, .5, 4, 3, 0, 0]), [name]], shops = Object.assign(Object.create(Shops.prototype), { cells: new Map(), small: false }), ground = Shops.prototype.ground;
  await Promise.all([ground.apply(shops, part(10, '1 First Street')), ground.apply(shops, part(30, '2 Second Street')), ground.apply(shops, part(50, '3 Third Street'))]);
  const { v, lobby, names, rows } = shops.walls; assert.equal(v.length, 24); assert.deepEqual(names, ['1 First Street', '2 Second Street', '3 Third Street']); assert.deepEqual([11, 23, 35].map(i => names[lobby[i]]), names); assert.equal(rows.get('0_0').length, 9);
});

test('a street whose one curb gave way to a painted median still has its lanes', () => {
  const ground = { position: [], about: [], index: [] }, curb = [500, 500, 0, 60, 4 | 32 | 64], lane = [DASH, 500, 495, 0, 60, .1, 0], paint = [SOLID, 502, 490, 0, 50, .1, 254 / 256 * 12];
  assert.equal(ways([...lane, SOLID, 502, 490, 0, 50, .1, 0], curb, ground).length, 0); const [street, ...more] = ways([...lane, ...paint], curb, ground); assert.equal(more.length, 0); assert.ok(Math.abs(street.wide - 10) < .01); assert.equal(street.lanes.length, 2); assert.ok(street.lanes.every(l => l[1] === street.lanes[0][1]));
});
