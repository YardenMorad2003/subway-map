// What grows and stands on the roofs, site/data/u/: see tools/roofs/pack.py.
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs'; import zlib from 'node:zlib';
const dir = new URL('../site/data/u/', import.meta.url), list = JSON.parse(fs.readFileSync(new URL('index.json', dir)));

test('every file with life on the roofs is listed and holds what its first numbers say', () => {
  assert.deepEqual(fs.readdirSync(dir).filter(f => f !== 'index.json').sort(), list.map(f => f + '.json').sort()); let things = 0;
  for (const f of list) for (const [k, text] of Object.entries(JSON.parse(fs.readFileSync(new URL(f + '.json', dir))))) {
    const b = zlib.inflateRawSync(Buffer.from(text, 'base64')), [P, S, R, C] = [0, 4, 8, 12].map(o => b.readUInt32LE(o)), [i, j] = k.split('_').map(Number); assert.equal(b.length, 16 + P * 14 + S * 10 + R + C * 4, k); assert.equal(f, `${Math.floor(i / 3)}_${Math.floor(j / 3)}`);
    const word = (at, n, q) => b[at + q] | b[at + n + q] << 8; for (let q = 0; q < P; q++) { assert.ok(b[16 + q] < 11, 'a kind that exists'); assert.ok(word(16 + P, P, q) <= 20000 && word(16 + P * 3, P, q) <= 20000, 'inside its square'); assert.ok(word(16 + P * 5, P, q) > 30, 'on a roof, not on the ground'); } things += P + S;
  }
  assert.ok(things > 50000);
});
