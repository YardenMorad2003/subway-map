// The rules of the streets: speed limits, truck routes, cabs, people on foot and open streets (site/js/rules.js, open-streets.js), and what the cars and people near the camera make of them.
import test from 'node:test'; import assert from 'node:assert/strict'; import zlib from 'node:zlib'; import { register } from 'node:module';
const root = new URL('../site/', import.meta.url); register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) { return s === 'three' ? { url: '${root}vendor/three.module.js', shortCircuit: true } : n(s, c); }`));
let seed = 7; Math.random = () => (seed = seed * 16807 % 2147483647) / 2147483647;   // the same cars and people in every run
const { Rules, pace, shut, within } = await import('../site/js/rules.js'), { BIKE, Moves, TAXI, TRUCK, cabs, trucks } = await import('../site/js/life-moves.js'), { OpenStreets, days, when } = await import('../site/js/open-streets.js');

const base = a => Buffer.from(a).toString('base64'), pack = cols => zlib.deflateRawSync(Buffer.from(cols.flat())).toString('base64'), unzip = async t => new Uint8Array(zlib.inflateRawSync(Buffer.from(t, 'base64')));
const flat = Array(168).fill(255), PLAN = [96, 10, 18, 401, 1031, 1];   // Saturday and Sunday, 10 AM to 6 PM, April to October
/** A cross of four streets of 180 m round (1000, 1000), the northern one an open street; one lane each way. */
const ends = [[1000, 1012, 1000, 1192], [1012, 1000, 1192, 1000], [1000, 988, 1000, 808], [988, 1000, 808, 1000]], ways = () => ends.map(p => ({ p: [...p], wide: 10, isle: 0, lanes: [[2.2, -1, 0], [-2.2, 1, 0]], room: [4, 4], zebra: [null, null], halt: [false, false] }));
const middle = p => [Math.floor((p[0] + p[2]) / 2 / 2000 * 256), Math.floor((p[1] + p[3]) / 2 / 2000 * 256)], raw = (list = ends) => ({ yellow: .3, trucks: [.3, 1.8], shapeScale: 1, shapes: base(flat), plans: [PLAN], open: { '0_0': [0, 0] },
  blocks: { '0_0': pack([list.map(p => middle(p)[0]), list.map(p => middle(p)[1]), [5, 7 | 16, 4, 5], [80, 160, 0, 80], [0, 0, 255, 0], [170, 170, 170, 0], [0, 0, 0, 0]]) } });
const load = async r => { const rules = new Rules(r, unzip); rules.square('0_0'); await rules.squares.get('0_0'); return rules; }, SAT = 5 * 24;

test('an open street holds on its days, hours and in its season', () => {
  assert.equal(shut(PLAN, SAT + 12, 704), 1); assert.equal(shut(PLAN, SAT + 18, 704), 0); assert.equal(shut(PLAN, 12, 704), 0); assert.equal(shut(PLAN, SAT + 12, 1230), 0);
  const school = [31, 8, 15, 101, 1231, 5]; assert.equal(shut(school, 9, 1015), 1); assert.equal(shut(school, 9, 1228), 0); assert.equal(shut([127, 8, 20, 101, 1231, 2], 9, 1228), 2);
  assert.ok(within(1230, 1101, 215) && within(110, 1101, 215) && !within(601, 1101, 215));
});
test('plans in words', () => {
  assert.equal(when(PLAN), 'On Saturdays and Sundays, 10 AM to 6 PM, from April 1 to October 31.'); assert.equal(days(112), 'from Friday to Sunday'); assert.equal(when([127, 7.5, 24, 101, 1231, 1]), 'Every day, 7:30 AM to midnight, all year.');
});
test('every street gets its own rules, also when the streets were made anew in another order', async () => {
  const w = ways(), b = (p, k) => ({ x: (p[0] + p[2]) / 2, y: (p[1] + p[3]) / 2, k }), rules = await load(raw()), list = ends.map(b), turned = [...list].reverse().map(v => ({ ...v }));
  assert.equal(rules.learn('0_0', list), true); assert.equal(rules.learn('0_0', turned), true); assert.deepEqual(list.map(v => v.rule.mph), [25, 35, 20, 25]); assert.deepEqual(turned.map(v => v.rule.mph), [25, 20, 35, 25]); assert.equal(list[1].rule.route, 1); assert.deepEqual(list[0].rule.plan, PLAN); assert.equal(w.length, 4);
  assert.equal(rules.square('5_5'), null); assert.equal(rules.square('5_5'), null, 'a square without records stays empty'); assert.equal(rules.learn('5_5', [b(ends[0])]), true);
  assert.ok(Math.abs(rules.walking(list[0].rule, 30) - Math.exp(170 / 255 * Math.log(1e4))) < 1e-6);
});
test('cars keep to the limit, shares follow the records, and an open street empties', async () => {
  const rules = await load(raw()); rules.day = 704; const m = Object.assign(new Moves({ cells: new Map([['0_0', { ways: ways() }]]) }, { cells: new Map() }, false), { rules }); m.clock = 1000;
  let most = 0; for (let n = 0; n < 60; n++) { m.clock += .5; m.step(1000, 1000, 2, 10); most = Math.max(most, m.cars.length); } const [north, east, south, west] = m.blocks; assert.ok(north && !north.shut);
  assert.ok(Math.abs(m.fast(east) - pace(35, east.main)) < 1e-9 && m.fast(east) > m.fast(north) && m.fast(south) < m.fast(north)); for (const b of m.blocks) for (const l of b.lane) if (l) assert.equal(l.fast, m.fast(b));
  assert.ok(Math.abs(cabs(east, 12, rules) / cabs(north, 12, rules) - 2) < 1e-9 && cabs(south, 12, rules) === 0); assert.ok(Math.abs(trucks(east, 12, rules) / trucks(north, 12, rules) - 6) < 1e-9); assert.ok(cabs({ x: 0, y: 0, town: false }, 12, null) === .015);
  assert.ok(m.wanted(north, 1, 1) > 0 && most > 0); for (const v of m.cars) assert.ok(v.v <= 16);
  for (let n = 0; n < 40; n++) { m.clock += .5; m.step(1000, 1000, 2, SAT + 12); } assert.equal(north.shut, 1); assert.equal(m.cars.filter(v => v.kind !== BIKE && v.l.b === north).length, 0); assert.ok(m.folk.some(p => p.b === north && p.road), 'people take the road');
  for (let n = 0; n < 40; n++) { m.clock += .5; m.step(1000, 1000, 2, SAT + 20); } assert.equal(north.shut, 0); assert.ok(!m.folk.some(p => p.b === north && p.road && p.mode === 'still'));
  assert.ok(TAXI && TRUCK);
});
test('no rules, no change: phones and other places keep the rough ones', () => {
  const m = new Moves({ cells: new Map([['0_0', { ways: ways() }]]) }, { cells: new Map() }, false); m.clock = 1000; let most = 0; for (let n = 0; n < 40; n++) { m.clock += .5; m.step(1000, 1000, 2, 12); most = Math.max(most, m.cars.length); } assert.equal(m.fast(m.blocks[0]), m.blocks[0].main ? 11 : 8.4); assert.ok(most > 0);
});
test('the green band knows what holds now', () => {
  const o = new OpenStreets(); o.take({ plans: [PLAN], streets: [['Berry Street', 0, 0, 0, 100, 0], ['', 0, 0, 50, 100, 50]] }); o.object.visible = true; assert.equal(o.update(SAT + 12, 704), true); assert.equal(o.update(SAT + 12.1, 704), false); assert.equal(o.object.children.length, 1); assert.equal(o.update(SAT + 19, 704), true);
  const b = o.nearest(40, 3, 10); assert.equal(b.name, 'Berry Street'); assert.equal(b.open, true); assert.equal(o.at(b, SAT + 12, 704), 1); assert.equal(o.nearest(40, 25, 10), null); assert.equal(o.all[1].name, 'Open Street');
});
