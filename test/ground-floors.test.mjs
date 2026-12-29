// Ground floors for drawn buildings without a lobby (job 175).
import test from 'node:test'; import assert from 'node:assert/strict';
import { ground } from '../site/js/ground-floors.js';
const luck = s => q => (Math.sin(q * 12.9898 + s * 78.233) * 43758.5453 % 1 + 1) % 1, wall = { peak: 40, bay: 1.5, floor: 3.9, glass: false, low: 1, kind: 0 };

test('pieces stay on the wall, in whole bays, and never lie over one another or over a shop', () => {
  for (let s = 0; s < 300; s++) { const long = 6 + s % 70, shops = s % 3 ? [[long * .3, long * .3 + 5]] : [], l = ground(long, shops, { ...wall, bay: 1.1 + s % 5 }, s % 2 === 0, luck(s)), n = Math.max(1, Math.round(long / (1.1 + s % 5))), w = long / n;
    for (const [a, b, what] of l) { assert.ok(a >= -1e-6 && b <= long + 1e-6 && b > a, what); assert.ok(Math.abs(a / w - Math.round(a / w)) < 1e-6 && Math.abs(b / w - Math.round(b / w)) < 1e-6); for (const [c, d] of shops) assert.ok(b <= c + w || a >= d - w, 'over a shop'); }
    const sorted = [...l].sort((p, q) => p[0] - q[0]); for (let i = 1; i < sorted.length; i++) assert.ok(sorted[i][0] >= sorted[i - 1][1] - 1e-6); assert.ok(l.filter(t => t[2] === 'entrance').length <= 1); }
});
test('the entrance goes on the main wall only, near its middle', () => {
  const l = ground(30, [], wall, true, luck(1)), e = l.find(t => t[2] === 'entrance'); assert.ok(e && Math.abs((e[0] + e[1]) / 2 - 15) < 2); assert.ok(!ground(30, [], wall, false, luck(1)).some(t => t[2] === 'entrance'));
});
test('small houses, short walls and walls without windows stay as they are; glass gets an entrance and nothing else', () => {
  assert.equal(ground(30, [], { ...wall, peak: 9 }, true, luck(2)).length, 0); assert.equal(ground(4, [], wall, true, luck(2)).length, 0); assert.equal(ground(30, [], { ...wall, kind: 3 }, true, luck(2)).length, 0);
  for (let s = 0; s < 40; s++) assert.ok(ground(40, [], { ...wall, glass: true }, true, luck(s)).every(t => t[2] === 'entrance'));
});
