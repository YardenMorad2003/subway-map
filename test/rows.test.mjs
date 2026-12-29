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

test('fire escapes at the back only on houses of four to seven floors that look on a yard', async () => {
  const { behind, LOW, HIGH } = await import('../site/js/rear.js'), { wallOf, W, ESCAPE } = await import('../site/js/front-places.js'), wall = (high, flag) => { const w = new Float32Array(W); w.set([0, 0, 12, 0, high, 0, 40, flag, 3, 4, 150, 120, 100, 1]); return wallOf(w, 0); }; let tried = 0, hung = 0;
  for (let q = 0; q < 40; q++) { const w = new Float32Array(W); w.set([q * 20, 0, q * 20 + 12, 0, 16, 0, 40, 0, q, 4, 150, 120, 100, 1]); const v = wallOf(w, 0), out = []; tried++; if (behind(v, (...a) => out.push(a), () => 9, () => false)) { hung++; for (const a of out) if (a[0] === ESCAPE) assert.ok(a[3] >= 2.6 && a[3] + 1.1 <= 16); } assert.equal(behind(v, () => assert.fail(), () => 1, () => false), 0); assert.equal(behind(v, () => assert.fail(), () => 9, () => true), 0); }
  assert.ok(hung > tried / 2 && hung < tried, `${hung} of ${tried}`); assert.ok(LOW < 16 && HIGH > 16); assert.equal(behind(wall(9, 0), () => assert.fail(), () => 9, () => false), 0); assert.equal(behind(wall(40, 0), () => assert.fail(), () => 9, () => false), 0);
});
