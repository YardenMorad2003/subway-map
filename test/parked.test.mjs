// Parked cars: tools/life/parked.mjs counts what is wrong with them; here in one square of Chinatown and the Village and one of small houses in Queens.
import test from 'node:test'; import assert from 'node:assert/strict'; import { execFileSync } from 'node:child_process';
test('parked cars stand on the road, along the curb, clear of crosswalks and hydrants, with gaps of every length', () => {
  const out = execFileSync(process.execPath, [new URL('../tools/life/parked.mjs', import.meta.url).pathname, '-3_-1', '-3_0', '6_1'], { encoding: 'utf8' }), many = s => +(out.match(new RegExp(s + ': (\\d+)'))?.[1] || 0), cars = parseInt(out);
  assert.ok(cars > 9000, out); for (const s of ['on the curb', 'askew', 'on a crosswalk', 'into another car']) assert.ok(many(s) <= cars / 5000, out); assert.ok(many('before a hydrant') < cars * .005, out);
  const gap = +out.match(/ 5 to 8 m ([\d.]+) %/)[1], [yellow, white] = ['yellow', 'white'].map(c => +out.match(new RegExp(c + ' ([\\d.]+)'))[1]); assert.ok(gap < 12, out); assert.ok(yellow < 4 && white < 30, out);
});
