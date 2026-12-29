// The rule that fits the detail to the device (site/js/pace.js): it must go down when pictures are slow, come back when they are quick, and not swing between two steps.
import test from 'node:test'; import assert from 'node:assert/strict';
import { LADDER, Pace } from '../site/js/pace.js';

/** A device that takes `cost(step)` ms for a picture, shown on a screen of 60 pictures a second, for `seconds`. Returns the steps it went through. */
function run(cost, seconds, pace, clock, steps = []) {
  const end = clock.ms + seconds * 1000; while (clock.ms < end) { clock.ms += Math.max(1, Math.ceil(cost(pace.step, clock.ms) / 16.667)) * 16.667; if (pace.beat(clock.ms, true)) steps.push(pace.step); } return steps;
}
const make = () => { const clock = { ms: 1000 }, seen = { set: [], plain: 0 }, pace = new Pace(s => seen.set.push(s), () => seen.plain++, () => clock.ms); return { clock, seen, pace }; };

test('a quick device stays on the top step', () => { const { clock, seen, pace } = make(); run(() => 9, 120, pace, clock); assert.equal(pace.step, 0); assert.equal(seen.set.length, 0); });
test('a slow device goes down until pictures come on time, and stays', () => {
  const { clock, pace } = make(), steps = run(step => 40 - step * 9, 300, pace, clock);   // on time from step 3
  assert.equal(pace.step, 3); assert.ok(steps.length <= 9, 'tried to climb at most a few times in five minutes: ' + steps);
  const later = run(step => 40 - step * 9, 600, pace, clock); assert.ok(later.length <= 4, 'and hardly ever afterwards: ' + later);
});
test('it climbs back when the hard place is behind', () => { const { clock, pace } = make(); run(() => 45, 20, pace, clock); assert.ok(pace.step >= 3); run(() => 8, 120, pace, clock); assert.equal(pace.step, 0); });
test('one slow measurement alone changes nothing', () => { const { clock, pace } = make(); run((s, ms) => ms < 2000 ? 40 : 8, 30, pace, clock); assert.equal(pace.step, 0); });
test('pictures that do not count are left out', () => { const { clock, pace } = make(); for (let i = 0; i < 2000; i++) { clock.ms += 50; pace.beat(clock.ms, false); } assert.equal(pace.step, 0); });
test('only a crawl on the last step ends in the plain look, once', () => { const { clock, seen, pace } = make(); run(() => 60, 60, pace, clock); assert.equal(pace.step, LADDER.length - 1); assert.equal(seen.plain, 0); run(() => 120, 60, pace, clock); assert.equal(seen.plain, 1); });
test('every step keeps at least as much as the next', () => { for (let i = 1; i < LADDER.length; i++) assert.ok(LADDER[i].pixels <= LADDER[i - 1].pixels && LADDER[i].share <= LADDER[i - 1].share); });
test('hills go right after the pixels, on a step of their own, and a device without hills passes over it', () => { const first = LADDER.findIndex(s => !s.hills); assert.ok(first > 0 && LADDER.slice(0, first).every(s => s.share === 1) && LADDER.slice(first).every(s => !s.hills)); assert.equal(LADDER[first].share, 1); assert.equal(LADDER[first].pixels, LADDER[first - 1].pixels);
  const { clock, pace } = make(); pace.skip = step => step === first; const seen = new Set(); for (let i = 0; i < 12; i++) { run(() => 60, 60, pace, clock); seen.add(pace.step); } assert.ok(!seen.has(first)); assert.equal(pace.step, LADDER.length - 1); });
