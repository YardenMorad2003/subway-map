// The far city: its files fit the reader, and its blocks lie where they should.
import test from 'node:test'; import assert from 'node:assert'; import fs from 'node:fs'; import zlib from 'node:zlib'; import { opened } from '../site/js/far-blocks.js';
const dir = new URL('../site/data/x/', import.meta.url), index = JSON.parse(fs.readFileSync(new URL('../site/data/index.json', import.meta.url)));
test('the far city: every file listed is there, whole and in its bounds', { skip: !index.x && 'site/data/x is not built, see tools/far/masses.mjs' }, () => {
  let blocks = 0, clumps = 0;
  for (const k of index.x) {
    const b = new Uint8Array(zlib.inflateRawSync(fs.readFileSync(new URL(k + '.bin', dir)))), n = (b.length - 288) / 12; assert.ok(Number.isInteger(n) && n > 0, k); let sum = 0; const head = new Uint32Array(b.slice(0, 288).buffer); for (const v of head) sum += v; assert.equal(sum, n, k);
    const [I, J] = k.slice(0, -1).split('_').map(Number); for (const s of opened(b, I, J)) { assert.ok(s.i >= I * 6 && s.i < I * 6 + 6 && s.j >= J * 6 && s.j < J * 6 + 6); assert.ok(s.high > 2 && s.high < 25, k + ' ' + s.high); for (let i = 0; i < s.n; i++) { assert.ok((s.place[i * 4 + 2] & 255) && s.place[i * 4 + 2] >> 8 && s.paint[i * 2]); s.paint[i * 2 + 1] ? blocks++ : clumps++; } }
  }
  assert.ok(blocks > 1e6 && clumps > 5e5, `${blocks} blocks, ${clumps} clumps`);
});
