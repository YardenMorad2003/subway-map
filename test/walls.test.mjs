// The sums that shapes on walls share with the walls' shader are written twice, once for the graphics card and once for the worker. The numbers in both must be the same.
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'fs'; import zlib from 'zlib'; import { balcony, pane, trimOf, wallColour } from '../site/js/walls-same.js'; import { FIRST_OF, MANY, STYLES, THREES, WIDE, likely, styleOf } from '../site/js/wall-styles.js'; import { read as unpack } from '../site/js/shapes.js';
const read = f => fs.readFileSync(new URL('../site/js/' + f, import.meta.url), 'utf8'), facade = read('facade.js'), stone = read('masonry.js'), same = read('walls-same.js'), styles = read('wall-styles.js');
const part = (s, from, to) => { const i = s.indexOf(from); assert.ok(i >= 0, from); return s.slice(i, s.indexOf(to, i)); }, numbers = s => (s.match(/(?<![\w.])\d*\.\d+/g) || []).map(Number).filter(v => v % 1 && (v < 1 || v % .5));   // fractions only: whole numbers are written with a dot in shaders, and halves tell one choice from the next
const every = f => STYLES.forEach((s, i) => { const sub = i - FIRST_OF[s.kind]; for (let b = 0; b < 256; b += 5) f(s, styleOf(s.kind, sub, b / 255), b / 255); });

test('wall, trim and window rules hold the same numbers', () => {
  const sorted = (a, b) => assert.deepEqual([...new Set(numbers(a))].sort(), [...new Set(numbers(b))].sort());
  sorted(part(stone, 'vec4 pane(', '\n  }'), part(same, 'export function pane', '\n}')); sorted(part(stone, 'bool balcony(', '\n'), part(same, 'export function balcony', '\n'));
  sorted(part(stone, 'vec3 trimOf(', '\n  }'), part(same, 'grey = c', ';') + part(same, 'export function trimOf', '\n}')); sorted(part(facade, 'sA.xy * vec2(', ';'), part(styles, "return { bay: at('bay')", ', pane:'));
  for (const n of ['sash|23.3', 'crown|31.1', 'trim|61.7']) { const [own, by] = n.split('|'); assert.ok(stone.includes(`choice(${{ sash: 'sA.w', crown: 'sE.w', trim: 'sG.x' }[own]}, ${own === 'trim' ? 'a' : `fract(vSeed * ${by})`})`) && styles.includes(`choice(at('${own}'), ${own === 'trim' ? 'a' : `fract(seed * ${by})`})`) && (own !== 'trim' || stone.includes(`a = fract(vSeed * ${by})`) && styles.includes(`a = fract(seed * ${by})`)), own); }
});
test('the table of styles is whole', () => {
  assert.ok(STYLES.length <= 127 && new Set(STYLES.map(s => s.name)).size === STYLES.length); assert.ok(Math.max(...MANY) * 6 < 256, 'a style must fit in a byte with the place of its wall');
  for (const s of STYLES) { assert.equal(s.numbers.length, WIDE * 4); assert.ok(s.numbers.every(Number.isFinite), s.name); } STYLES.forEach((s, i) => assert.ok(i === 0 || s.kind >= STYLES[i - 1].kind, 'styles of one kind stand together'));
  for (let k = 0; k < 9; k++) for (const h of [4, 15, 30, 90]) for (let a = 0; a <= 1; a += .05) assert.ok(likely(k, h, a) < MANY[k]);
});
test('windows stay inside their bay, and pairs mirror each other', () => every((s, own, seed) => {
  for (const n of [1, 3, 4, 6, 7]) for (let y = 0; y < 6; y++) for (let i = 0; i < n; i++) {
    const three = own.rhythm === THREES; if (three && n % 3) continue; const a = pane(own, i, n, y, 6, seed), b = pane(own, n - 1 - i, n, y, 6, seed); assert.ok(a[0] >= 0 && a[1] <= 1 && a[1] - a[0] > .15 && a[3] - a[2] > .15 && a[2] >= 0 && a[3] < 1, `${s.name} ${seed} ${i} ${n}: ${a}`); if (!three) assert.ok(Math.abs(a[0] - (1 - b[1])) < 1e-9, s.name);
  }
}));
test('balconies are the same from both ends', () => { for (let s = .47; s < 1; s += .01) for (const n of [5, 7, 9]) for (let i = 0; i < n; i++) if ((s * 83.1) % 1 > .4) assert.equal(balcony(i, n, s), balcony(n - 1 - i, n, s)); });
test('colours stay colours', () => { for (let s = 0; s < 256; s++) for (const c of [[.32, .10, .06], [.7, .65, .5], [.2, .09, .05]]) for (const made of [0, 1, 2, 3]) { const w = wallColour(1, s / 255, c), t = trimOf(1, s / 255, c, w, made); assert.ok([...w, ...t].every(v => v >= 0 && v < 1.05)); } });
test('every building of a square has a style that exists', () => {
  const file = JSON.parse(fs.readFileSync(new URL('../site/data/d/-1_0.json', import.meta.url))); for (const v of Object.values(file)) { const d = unpack(new Uint8Array(zlib.inflateRawSync(Buffer.from(v, 'base64')))); assert.equal(d.style.length, d.roofs.length); assert.ok(d.style.every(s => (s & 127) < STYLES.length)); assert.equal(d.row.length, d.style.filter(s => s > 127).length); }
});
