import test from 'node:test'; import assert from 'node:assert/strict';
import { find, parse, unbase } from '../site/js/lean-file.js'; import { bytes } from '../site/js/bytes.js';

const text = s => new TextEncoder().encode(s);
test('base64 from bytes gives what atob gives, for every length of the tail', () => {
  for (let n = 0; n < 40; n++) { const raw = Uint8Array.from({ length: n }, (_, i) => (i * 73 + n * 31) & 255), b64 = Buffer.from(raw).toString('base64'); assert.deepEqual([...unbase(text(b64))], [...raw]); assert.deepEqual([...unbase(text(b64))], [...bytes(b64 || 'AA==')].slice(0, n)); }
});
test('the long entry comes back as bytes and the rest as it was', () => {
  const raw = Uint8Array.from({ length: 5000 }, (_, i) => (i * i) & 255), file = { base: { first: 3 }, list: [['a "quoted" name', 1, 2]], faces: Buffer.from(raw).toString('base64'), last: true };
  for (const order of [['base', 'list', 'faces', 'last'], ['faces', 'base', 'list', 'last'], ['base', 'list', 'last', 'faces']]) { const out = parse(text(JSON.stringify(Object.fromEntries(order.map(k => [k, file[k]])))), 'faces'); assert.deepEqual([...out.faces], [...raw]); assert.deepEqual(out.list, file.list); assert.deepEqual(out.base, file.base); assert.equal(out.last, true); }
});
test('a file without the entry is read as it is', () => { assert.deepEqual(parse(text('{"a":[1,2]}'), 'faces'), { a: [1, 2] }); assert.equal(find(text('{"a":1}'), 'faces'), null); });
