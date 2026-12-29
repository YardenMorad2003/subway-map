import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs';
import { faces, folded, unfold, unfolded } from '../site/js/shapes.js';

// Phones open the drawn buildings one at a time (folded, unfold); computers all at once (faces). Both must give the same numbers for the file as it is built today.
test('the drawn buildings unfold one by one into what they are all at once', async () => {
  const raw = JSON.parse(fs.readFileSync(new URL('../site/data/icons.json', import.meta.url), 'utf8')), all = await faces(raw), fd = await folded(raw);
  assert.equal(fd.all, all.length); let at = 0; const sizes = fd.size;
  for (const k of [0, 1, 17, sizes.length >> 1, sizes.length - 1]) { let from = 0; for (let i = 0; i < k; i++) from += sizes[i]; const one = new Int16Array(sizes[k]); assert.equal(unfold(fd, k, one, 0), sizes[k]); assert.deepEqual(one, all.subarray(from, from + sizes[k])); }
  const again = unfolded(fd); assert.equal(again.length, all.length); for (let i = 0; i < all.length; i++) if (again[i] !== all[i]) assert.fail('differs at ' + i);
});
