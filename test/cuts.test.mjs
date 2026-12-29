// Open cuts (tools/trains/cuts.py): the file cuts.js draws from, and the heights below zero in the lines.
import { register } from 'node:module'; import test from 'node:test'; import assert from 'node:assert'; import fs from 'node:fs';
const read = f => JSON.parse(fs.readFileSync(new URL('../site/data/' + f, import.meta.url)));
test('cuts.json: every cut has a floor below the ground, walls outside its floor and bridges inside its length', () => {
  const { runs } = read('cuts.json'); assert.ok(runs.length >= 20);
  for (const [half, v, bridges, ends, kind = 0, lanes] of runs) {   // kind 2: a sunken highway, with its carriageways
    assert.ok(kind === 2 ? half > 2 && half < 25 && lanes.length === v.length / 9 * 6 : half === 4.4 || half === 8.6); assert.equal(v.length % 9, 0); assert.ok(v.length >= 36); assert.equal(bridges.length % 3, 0); assert.equal(ends.length, 2); let deep = 0;
    for (let i = 0; i < v.length; i += 9) { const [, , d, fl, tl, fr, tr, ll, lr] = v.slice(i, i + 9); deep = Math.max(deep, d); assert.ok(d >= 0 && d <= 90); assert.ok(kind === 2 ? fl > 0 && fr > 0 : fl >= half * 10 && fr >= half * 10); assert.ok(tl === 0 || tl > fl); assert.ok(tr === 0 || tr > fr); assert.ok(ll >= 0 && ll <= 250 && lr >= 0 && lr <= 250); }
    assert.ok(deep >= 40); for (let k = 0; k < bridges.length; k += 3) assert.ok(bridges[k] > 0 && bridges[k] < v.length / 9 * 20 && bridges[k + 1] > 2 && Math.abs(bridges[k + 2]) <= 1.2);
  }
});
test('the lines in a cut lie below zero, and nowhere deeper than 9 m', () => {
  for (const f of ['network.json', 'rail.json']) { const net = read(f); assert.ok(net.cut.length > 100); for (const i of net.cut) { const h = net.nodes[i * 3 + 2]; assert.ok(h < 0 && h >= -90, `${f} corner ${i}: ${h}`); } let low = 0; for (let i = 2; i < net.nodes.length; i += 3) if (net.nodes[i] < 0) low++; assert.equal(low, net.cut.length); }
});

test('painted lines of a sunken highway run on past a ramp and past a gap', async () => {
  const root = new URL('../site/', import.meta.url); register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) { return s === 'three' ? { url: '${root}vendor/three.module.js', shortCircuit: true } : n(s, c); }`));
  const { steady } = await import('../site/js/cuts.js'), road = [0, 116, 3, 105, 105, 3], ramp = [0, 116, 3, -75, 47, 1], gap = [0, 0, 0, 0, 0, 0];
  assert.deepEqual(steady([...road, ...ramp, ...gap, ...road]), [...road, ...road, ...road, ...road]);
  assert.deepEqual(steady([...ramp, ...road, ...gap]), [...ramp, ...road, ...gap]);   // nothing on the other side to go by
});
