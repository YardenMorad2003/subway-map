// The blocks of house-depth.js: every row names a shape there is, lies on its wall, and a house stays cheap.
import test from 'node:test';
import assert from 'node:assert/strict';
import { BLOCK, BRACKET, COLUMN, FINE, HOUSE, note, sloped, trimmed } from '../site/js/house-depth.js';
import { KINDS } from '../site/js/front-shapes.js';
import { ROW } from '../site/js/front-places.js';

const house = (k, sub, seed, long = 12, high = 18, flags = 2) => { const cx = 2.4, n = Math.round(long / cx), cy = 3.05; return new Float32Array([100, 200, .3, long, high, 0, n, long / n, cy, Math.floor((high - .9) / cy), seed, k, sub, 0x808080, flags, 150]); };

test('the kinds are those of front-shapes.js', () => { assert.equal(KINDS[BLOCK].name, 'block'); assert.equal(KINDS[FINE].name, 'small block'); assert.equal(KINDS[BRACKET].name, 'cornice bracket'); assert.equal(KINDS[COLUMN].name, 'half column'); assert.equal(HOUSE, 16); });

test('rows lie on the wall and name shapes there are', () => {
  for (const k of [0, 2, 4, 6, 7]) for (let sub = 0; sub < 13; sub++) for (const seed of [.1, .3, .52, .77, .93]) {
    const h = house(k, sub, seed), r = trimmed(h, 0, ROW); assert.equal(r.length % ROW, 0); assert.ok(r.length / ROW < 400, `too many blocks: ${r.length / ROW}`);
    for (let o = 0; o < r.length; o += ROW) {
      assert.ok([BLOCK, FINE, BRACKET, COLUMN].includes(r[o])); assert.ok(r[o + 9] > 0, 'a colour'); const along = (r[o + 1] - 100) * Math.sin(.3) - (r[o + 2] - 200) * Math.cos(.3);
      assert.ok(along > -.5 && along < 12.5, `beside the wall: ${along}`); assert.ok(r[o + 3] >= 0 && r[o + 3] < 18.2, `height ${r[o + 3]}`); assert.ok(r[o + 5] > 0 && r[o + 5] < .7 && r[o + 6] > 0 && r[o + 7] > 0 && r[o + 7] <= 8.01, `size ${r.subarray(o, o + ROW)}`);
    }
  }
});

test('an old tenement has sills, lintels and a cornice on brackets', () => {
  const r = trimmed(house(0, 0, .3), 0, ROW), count = q => { let n = 0; for (let o = 0; o < r.length; o += ROW) if (r[o] === q) n++; return n; };
  assert.ok(count(BLOCK) >= 20); assert.ok(count(BRACKET) >= 10);
});

test('row houses, glass and low sheds are left alone', () => {
  const list = [], v = (k, more) => ({ x: 0, y: 0, turn: 0, long: 10, high: 15, foot: 0, n: 4, cx: 2.5, cy: 3, last: 4, seed: .5, k, sub: 0, trim: [.3, .3, .3], shops: false, flag: 150, ...more });
  note(v(1), true, list); note(v(3), true, list); note(v(5), true, list); note(v(0, { high: 4 }), true, list); assert.equal(list.length, 0); note(v(0), true, list); note(v(1, { shops: true }), true, list); assert.equal(list.length, 2 * HOUSE);
});

test('a wall under a gable gets no cornice', () => {
  const list = [], v = { x: 5, y: 7, turn: 0, long: 10, high: 15, foot: 0, n: 4, cx: 2.5, cy: 3, last: 4, seed: .3, k: 0, sub: 0, trim: [.3, .3, .3], shops: false, flag: 150 };
  note(v, true, list); sloped(5, 7, 15); note(v, true, list); const tops = [0, HOUSE].map(o => { const r = trimmed(new Float32Array(list), o, ROW); let top = 0; for (let i = 0; i < r.length; i += ROW) top = Math.max(top, r[i + 3]); return top; });
  assert.ok(tops[0] > 14); assert.ok(tops[1] < 13);
});
