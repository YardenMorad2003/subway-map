// Streets that tools/streets/drives.mjs gave lanes, and the bus stops: unpacked rightly, and cars, parked cars and buses use them.
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs'; import { register } from 'node:module';
const root = new URL('../site/', import.meta.url); register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) { return s === 'three' ? { url: '${root}vendor/three.module.js', shortCircuit: true } : n(s, c); }`));
const { streets } = await import(root + 'js/street-shapes.js'), { unzip } = await import(root + 'js/shapes.js'), { drives } = await import(root + 'js/life-ways.js'), { BIKE, BUS, Moves, STEP } = await import(root + 'js/life-moves.js');
const read = f => JSON.parse(fs.readFileSync(new URL('data/' + f, root))), all = read('drives.json');

test('the numbers unpack to streets with lanes on their beds', () => {
  let km = 0, n = 0; for (const [k, list] of Object.entries(all)) { if (k === 'stops') continue; for (const s of drives(list)) {
    n++; assert.ok(s.wide > 5 && s.wide < 33 && s.lanes.some(l => l[2] !== 2)); for (const [off, dir, who] of s.lanes) assert.ok(Math.abs(off) < s.wide / 2 && Math.abs(dir) === 1 && who < 3); assert.equal(s.curbs.length % 5, 0);
    assert.equal(s.runs[0].from, 1); assert.equal(s.runs.at(-1).to, 1); for (const r of s.runs) { km += r.l / 1000; assert.ok(r.x0 > -400 && r.x0 < 2400 && r.y0 > -400 && r.y0 < 2400); }
  } } assert.ok(n > 15000 && km > 1000 && km < 1300, `${n} streets, ${km} km`);
});

test('Ocean Avenue has cars, parked cars and buses that stop', async t => {
  const k = '-1_-7', g = await unzip(read('g/-1_-3.json')[k]), pave = { at: [-2000, -14000] }, before = streets(g.slice(), pave), v = streets(g.slice(), { ...pave, drives: all[k], stops: all.stops[k] }), cars = s => { let n = 0; for (let q = 0; q < s.along.length; q += 5) n += s.along[q] > 8 && s.along[q] < 14; return n; };
  assert.ok(v.ways.length > before.ways.length + 30); assert.ok(cars(v) > cars(before) * 1.05);
  let seed = 7; const chance = Math.random; Math.random = () => (seed = (seed * 16807) % 2147483647) / 2147483647; t.after(() => { Math.random = chance; });   // the same traffic every time: with real chance the test failed now and then (2 of 25 runs, reason not caught)
  const m = new Moves({ cells: new Map([[k, { ways: v.ways }]]), stops: all.stops }, { cells: new Map() }, false); m.clock = 1000; const stopped = new Set(); let bikes = 0;
  for (let n = 0; n < 1000; n++) { m.clock += STEP; m.step(-276, -13413, 2, 12); for (const c of m.cars) if (c.kind === BUS && c.halt && c.v < .1) stopped.add(c); } bikes = m.cars.filter(c => c.kind === BIKE).length;
  assert.ok(m.cars.length > 60); assert.ok(stopped.size > 0, 'no bus stopped'); assert.ok(bikes < m.cars.length / 2);
});
