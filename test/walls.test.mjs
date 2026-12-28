// The sums that shapes on walls share with the walls' shader are written twice, once for the graphics card and once for the worker. The numbers in both must be the same.
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'fs'; import { pane, threes, trimOf, wallColour } from '../site/js/walls-same.js';
const read = f => fs.readFileSync(new URL('../site/js/' + f, import.meta.url), 'utf8'), facade = read('facade.js'), stone = read('masonry.js'), same = read('walls-same.js'), fronts = read('front-places.js');
const part = (s, from, to) => { const i = s.indexOf(from); assert.ok(i >= 0, from); return s.slice(i, s.indexOf(to, i)); }, numbers = s => (s.match(/(?<![\w.])\d*\.\d+/g) || []).map(Number).filter(v => v % 1);   // fractions only: whole numbers are written with a dot in shaders

test('bays and panes are the same in facade.js, walls-same.js and front-places.js', () => {
  assert.deepEqual(numbers(part(facade, 'PANE[9] = ', ';')), numbers(part(same, 'PANE = ', ', grey')));
  assert.deepEqual(numbers(part(facade, 'GRID[9] = ', ';')), numbers(part(fronts, 'GRID = ', ', CLOTH')));
});
test('wall, trim and window rules hold the same numbers', () => {
  const sorted = (a, b) => assert.deepEqual([...new Set(numbers(a))].sort(), [...new Set(numbers(b))].sort());
  sorted(part(stone, 'vec4 pane(', '\n  }'), part(same, 'export function pane', '\n}'));
  sorted(part(stone, 'vec3 trimOf(', '\n  }'), part(same, 'grey = c', ';') + part(same, 'export function trimOf', '\n}'));
});
test('windows stay inside their bay, and pairs mirror each other', () => {
  for (const k of [0, 2, 4]) for (let s = 0; s < 256; s++) for (const n of [1, 3, 4, 6, 7]) for (let i = 0; i < n; i++) {
    if (threes(k, s / 255) && n % 3) continue; const a = pane(k, i, n, 30, s / 255), b = pane(k, n - 1 - i, n, 30, s / 255); assert.ok(a[0] > .02 && a[1] < .98 && a[0] < a[1] && a[2] < a[3], `${k} ${s} ${i} ${n}: ${a}`); if (!threes(k, s / 255)) assert.ok(Math.abs(a[0] - (1 - b[1])) < 1e-9);
  }
});
test('colours stay colours', () => { for (let s = 0; s < 256; s++) for (const c of [[.32, .10, .06], [.7, .65, .5], [.2, .09, .05]]) { const w = wallColour(1, s / 255, c), t = trimOf(1, s / 255, c, w); assert.ok([...w, ...t].every(v => v >= 0 && v < 1.05)); } });
