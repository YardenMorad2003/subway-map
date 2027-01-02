// Open cuts (tools/trains/cuts.py): the file cuts.js draws from, and the heights below zero in the lines.
import { register } from 'node:module'; import test from 'node:test'; import assert from 'node:assert'; import fs from 'node:fs';
const read = f => JSON.parse(fs.readFileSync(new URL('../site/data/' + f, import.meta.url)));
test('cuts.json: every cut has a floor below the ground, walls outside its floor and bridges inside its length', () => {
  const { runs } = read('cuts.json'); assert.ok(runs.length >= 20);
  for (const [half, v, bridges, ends, kind = 0, lanes] of runs) {   // kind 2: a sunken highway, with its carriageways
    assert.ok(kind === 2 ? half > 2 && half < 25 && lanes.length === v.length / 9 * 6 : half === 4.4 || half === 8.6); assert.equal(v.length % 9, 0); assert.ok(v.length >= 36); assert.equal(bridges.length % 3, 0); assert.equal(ends.length, 2); let deep = 0;
    for (let i = 0; i < v.length; i += 9) { const [, , d, fl, tl, fr, tr, ll, lr] = v.slice(i, i + 9); deep = Math.max(deep, d); assert.ok(d >= 0 && d <= 90); assert.ok(kind === 2 ? fl > 0 && fr > 0 : fl >= half * 10 && fr >= half * 10); assert.ok(tl === 0 || tl > fl); assert.ok(tr === 0 || tr > fr); assert.ok(ll >= 0 && ll <= 250 && lr >= 0 && lr <= 250); }
    assert.ok(deep >= 40); assert.ok(ends.every(e => e >= 0 && e <= 2)); for (let k = 0; k < bridges.length; k += 3) assert.ok(bridges[k] > 0 && bridges[k] < v.length / 9 * 20 && bridges[k + 1] > 2 && Math.abs(bridges[k + 2]) <= 2.4);
  }
});
test('the lines in a cut or a tunnel lie below zero, and nothing else does; no cut is deeper than 9 m', () => {
  for (const f of ['network.json', 'rail.json']) { const net = read(f); assert.ok(net.cut.length > 100); for (const i of net.cut) { const h = net.nodes[i * 3 + 2]; assert.ok(h < 0 && h >= -90, `${f} corner ${i}: ${h}`); } const known = new Set([...net.cut, ...net.deep]); assert.ok(net.deep.length > 1000); for (let i = 0; i < net.nodes.length / 3; i++) { const h = net.nodes[i * 3 + 2]; if (h < 0) assert.ok(known.has(i), `${f} corner ${i}: ${h}`); assert.ok(h >= -600); } for (const i of net.deep) assert.ok(net.nodes[i * 3 + 2] <= 4, `${f} corner ${i} of a tunnel is raised`); }
});

test('painted lines of a sunken highway run on past a ramp and past a gap', async () => {
  const root = new URL('../site/', import.meta.url); register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) { return s === 'three' ? { url: '${root}vendor/three.module.js', shortCircuit: true } : n(s, c); }`));
  const { steady } = await import('../site/js/cuts.js'), road = [0, 116, 3, 105, 105, 3], ramp = [0, 116, 3, -75, 47, 1], gap = [0, 0, 0, 0, 0, 0];
  assert.deepEqual(steady([...road, ...ramp, ...gap, ...road]), [...road, ...road, ...road, ...road]);
  assert.deepEqual(steady([...ramp, ...road, ...gap]), [...ramp, ...road, ...gap]);   // nothing on the other side to go by
});

test('the ground beside one cut never lies over the opening of another', async () => {
  const { trim } = await import('../site/js/cuts.js'), cut = (x, y, dx, dy) => { const p = Array.from({ length: 6 }, (_, i) => ({ x: x + dx * i * 20, y: y + dy * i * 20, d: 5, fl: 5, tl: 6, fr: 5, tr: 6, ll: 250, lr: 250 })); return { n: 6, p }; };
  const a = cut(0, 0, 1, 0), beside = cut(0, 40, 1, 0), ahead = cut(200, 0, 1, 0), alone = cut(5000, 0, 1, 0); for (const _ of trim([a, beside, ahead, alone]));
  assert.equal(a.p[2].ll, 40 - 9 - 6); assert.equal(a.p[2].lr, 250); assert.equal(beside.p[2].lr, 25); assert.ok(a.beyond[1] > 50 && a.beyond[1] < 100); assert.equal(a.beyond[0], 250); assert.deepEqual(alone.beyond, [250, 250]); assert.equal(alone.p[0].ll, 250);
});
