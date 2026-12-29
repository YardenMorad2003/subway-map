// The sums that shapes on walls share with the walls' shader are written twice, once for the graphics card and once for the worker. The numbers in both must be the same.
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'fs'; import zlib from 'zlib'; import { balcony, pane, trimOf, wallColour } from '../site/js/walls-same.js'; import { FIRST_OF, MANY, STYLES, THREES, WIDE, likely, styleOf, together } from '../site/js/wall-styles.js'; import { read as unpack, wholly } from '../site/js/shapes.js';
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

test('windows in groups fill the wall in whole groups and never leave it', () => {
  const style = (o = {}) => { const s = [2.6, 3.4, 0, 0, .25, .75, .25, .8, .3, .2, .15, 0, .3, .2, .15, 0, .02, .02, .02, .7, .5, .3, 0, 0]; for (const k in o) s[k] = o[k]; return s; }, seen = new Set();
  for (let long = 8; long < 90; long += 1.3) for (let whim = 0; whim < 1; whim += .05) {
    const by = together(style(), whim, long), m = by > 2 ? 4 : by + 1, fit = long / Math.max(1, Math.round(long / 2.6 / m)) / m / 2.6; seen.add(by); if (!by) continue;
    assert.ok(fit > .84 && fit < 1.19, `${long} m, ${by}`); const n = long / (2.6 * fit); assert.ok(Math.abs(n / m - Math.round(n / m)) < 1e-9);
  }
  assert.deepEqual([...seen].sort(), [0, 1, 2, 3]);
  for (const o of [{ 3: -1 }, { 3: 4 }, { 2: 2 }, { 2: 3 }, { 11: .4 }, { 21: 0 }, { 6: .1, 7: .95 }]) for (let whim = 0; whim < 1; whim += .1) assert.equal(together(style(o), whim, 40), 0);   // looked up, with thick piers, nets, blank walls, metal, flush glass, from floor to floor
});
test('groups of windows stay where only the balconies are ruled out', () => { const s = [2.6, 2.8, 1, -2, .1, .7, .3, .8, .3, .2, .15, 0, .3, .2, .15, 0, .02, .02, .02, .7, .5, .3, 0, 0]; let some = 0; for (let whim = 0; whim < 1; whim += .05) { const by = together(s, whim, 42); assert.equal(by, together(s.with(3, 0), whim, 42)); some += by === 3; } assert.ok(some > 10);
  for (const whim of [0, .5, .99]) for (const long of [5, 24, 90]) { assert.equal(together(s.with(3, -3), whim, long), 1); assert.equal(together(s.with(3, -4), whim, long), 2); }   // pairs and threes that a report counts, whatever the length
});
test('a wall cut into pieces knows how high all of it goes', () => {
  const stone = [2, 3, 0, 0, 0, 1, 0, 1, .4, .4, .4, 0], dark = stone.with(8, .1), box = (style, a, b, low, high, y = 0) => [style, 4, a, y, low, b, y, low, b, y, high, a, y, high], W = new Int32Array(8);
  const walls = [box(0, 0, 400, 0, 300), box(0, 0, 200, 300, 500), box(0, 200, 400, 300, 500), box(0, 0, 400, 500, 520, 100), box(1, 0, 400, 500, 600), box(0, 600, 1000, 0, 300), box(0, 600, 700, 300, 400)]; wholly([7, 7, ...walls.flat()], 2, walls.length, [stone, dark], W);
  assert.deepEqual([...W], [500, 0, 0, 0, 0, 0, 0, 0]);   // two strips above count together; not what stands back, has another colour or covers little of it
});
