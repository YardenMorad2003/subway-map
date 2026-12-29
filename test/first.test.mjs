// The data written again for a quick first picture (tools/first.mjs): nothing may be lost on the way, and it must not be older than what it was made from.   node --test test/first.test.mjs
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs'; import { register } from 'node:module';
const root = new URL('../site/', import.meta.url), data = f => new URL('data/' + f, root); register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) { return s === 'three' ? { url: '${root}vendor/three.module.js', shortCircuit: true } : n(s, c); }`));
const { faces } = await import('../site/js/shapes.js'), { part } = await import('../site/js/parts.js'), { packed, sorted } = await import('../tools/icons/parts.mjs'), { heights } = await import('../tools/hills/parts.mjs'), { mixed } = await import('../tools/first.mjs'), { row } = await import('../site/js/hills.js');
const text = fs.readFileSync(data('icons.json')), raw = JSON.parse(text), v = await faces(raw), index = JSON.parse(fs.readFileSync(data('index.json'))), same = (a, b) => a.length === b.length && !Buffer.compare(Buffer.from(a.buffer, a.byteOffset, a.byteLength), Buffer.from(b.buffer, b.byteOffset, b.byteLength));

test('drawn buildings come back from their file as they were', async () => {
  const list = raw.list.filter((_, i) => i % 40 < 3), own = []; let at = 0, keep = new Set(list); for (const l of raw.list) { const from = at; for (let f = 0; f < l[4]; f++) at += 2 + v[at + 1] * 3; if (keep.has(l)) own.push(...v.subarray(from, at)); }
  const back = await part(packed(list, Int16Array.from(own))); assert.deepEqual(back.list, list); assert.ok(same(back.faces, Int16Array.from(own)));
  const odd = Int16Array.from([3, 4, 32767, -32768, 0, -32768, 32767, 0, -32768, 32767, 90, 32767, -32768, 90, 3, 3, 32767, -32768, 0, 5, 5, 5, 32767, -32768, 0, 9, 4, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]), few = [['Corners far apart, one twice in a face, and all four the same', 0, 0, 1, 3]]; assert.ok(same((await part(packed(few, odd))).faces, odd));
});
test('every building lies in one file', () => { const all = sorted(raw.list, v); assert.equal(all.reduce((n, p) => n + p.list.length, 0), raw.list.length); assert.equal(all.reduce((n, p) => n + p.faces.length, 0), v.length); });
test('hills.js reads both ways of writing heights', () => { const w = 5, h = 4, n = w * h, put = l => { const d = new Uint8Array(2 * n); l.forEach((v, i) => { d[i] = v & 255; d[n + i] = v >> 8 & 255; }); return d; }, a = Int16Array.from({ length: n }, (_, i) => i * 37 % 11 * 100 - 300), left = (i, k) => i % w ? a[i - 1] : i >= w ? a[i - w] : 0, plane = i => i % w && i >= w ? a[i - 1] + a[i - w] - a[i - w - 1] : left(i), zig = v => v < 0 ? -2 * v - 1 : 2 * v;
  for (const [plain, d] of [[0, put([...a].map((v, i) => v - left(i)))], [1, put([...a].map((v, i) => zig(v - plane(i))))]]) { const b = new Int16Array(n); for (let j = 0; j < h; j++) row(d, 0, b, j, w, n, plain); assert.deepEqual(b, a); } });

const made = index.icons && fs.existsSync(data('hills-city.bin')), skip = made ? false : 'not made yet: node tools/first.mjs site/data, the last step of a build';
test('the files are as new as icons.json, hills.bin and m/', { skip }, async () => {
  const all = sorted(raw.list, v), { files, from, near, styles } = index.icons, bare = f => f.split('?')[0], again = 'run node tools/first.mjs site/data again'; assert.equal(files.length, all.length); assert.ok(near > 0 && near < files.length); let n = 0;
  const table = JSON.parse(fs.readFileSync(data(bare(styles)))); assert.deepEqual(table, { base: raw.base, styles: raw.styles }, again);
  for (const [k, f] of files.entries()) { const p = await part(fs.readFileSync(data(bare(f)))); assert.equal(from[k], n); n += p.list.length; assert.ok(JSON.stringify(p.list) === JSON.stringify(all[k].list) && same(p.faces, all[k].faces), `${f}: ${again}`); }
  const old = heights(fs.readFileSync(data('hills.bin'))), now = ['hills-city.bin', 'hills-wide.bin'].flatMap(f => heights(fs.readFileSync(data(f)))); old.forEach(([area, grids], k) => { assert.deepEqual(now[k][0].slice(0, 6), area); grids.forEach((a, q) => assert.ok(same(a, now[k][1][q]), again)); });
  assert.deepEqual(index.mixed, mixed(new URL('data/', root).pathname, index), again);
});
