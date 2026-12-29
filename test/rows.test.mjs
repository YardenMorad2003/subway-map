// Rows of houses: site/js/rows.js gives the houses of a row one colour, one style and one number.
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs';
import { read, unzip } from '../site/js/shapes.js'; import { together } from '../site/js/rows.js'; import { STYLES } from '../site/js/wall-styles.js'; import { rowLuck } from '../site/js/rowhouses.js';
const data = new URL('../site/data/', import.meta.url), palette = JSON.parse(fs.readFileSync(new URL('looks.json', data))).palette, kindOf = v => STYLES[v]?.kind ?? -1;

test('rows in Park Slope share a number, and nobody gets a colour or style that does not exist', async () => {
  const d = read(await unzip(JSON.parse(fs.readFileSync(new URL('d/-1_-2.json', data)))['-2_-4'])), n = d.roofs.length, [face, wall, style, seeds] = together(d, palette, kindOf); let shared = 0, repainted = 0;
  for (const l of [face, wall, style, seeds]) assert.equal(l.length, n);
  for (let b = 0; b < n; b++) { assert.ok(palette[face[b]] && palette[wall[b]] && STYLES[style[b]]); if (seeds[b] >= 0) { shared++; assert.equal(seeds[b] % 8, 4); assert.ok(seeds[b] < 256); } if (face[b] !== d.face[b]) { repainted++; assert.ok(palette[face[b]][3] <= 8 && palette[d.face[b]][3] <= 8); } }
  assert.ok(shared > n / 5, `${shared} of ${n} houses stand in a row`); assert.ok(repainted > 50 && repainted < n / 8, `${repainted} fronts follow their row`);
});

test('a house without a row keeps everything', () => {
  const d = { roofs: [1, 1], n: [4, 4], x: [0, 60, 0, 0, 5000, 60, 0, 0], y: [0, 0, 100, 0, 0, 0, 100, 0], edge: [3, 3], style: [16, 20], row: [], face: [3, 7], wall: [1, 2], top: [100, 100] }, [face, wall, style, seeds] = together(d, palette, kindOf);
  assert.deepEqual([...face], [3, 7]); assert.deepEqual([...wall], [1, 2]); assert.deepEqual([...style], [16, 20]); assert.deepEqual([...seeds], [-1, -1]);
});

test('the houses of a row have the same luck, a lone house none', () => { assert.equal(rowLuck(12 / 255, 3)(40), rowLuck(12 / 255, 3)(40)); assert.notEqual(rowLuck(12 / 255, 3)(40), rowLuck(20 / 255, 3)(40)); assert.equal(rowLuck(13 / 255, 3), null); });
