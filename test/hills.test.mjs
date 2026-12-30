// The heights of the ground for ?hills (site/data/hills.bin, tools/hills/heights.py) and what hills.js counts on in other files.   node --test test/hills.test.mjs
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs'; import zlib from 'node:zlib';
const all = fs.readFileSync(new URL('../site/data/hills.bin', import.meta.url)), cut = all.indexOf(10), areas = JSON.parse(all.subarray(0, cut).toString()), d = zlib.inflateRawSync(all.subarray(cut + 1)); let from = 0;
const grids = areas.map(([x, y, step, w, h, per]) => { const n = w * h, a = new Int16Array(n); for (let j = 0, i = 0; j < h; j++) for (let k = 0; k < w; k++, i++) a[i] = (k ? a[i - 1] : j ? a[i - w] : 0) + ((d[from + i] | d[from + n + i] << 8) << 16 >> 16); from += 4 * n; return { x, y, step, w, h, per, a }; });
const at = (g, x, y) => g.a[Math.round((y - g.y) / g.step) * g.w + Math.round((x - g.x) / g.step)] / g.per, place = (lon, lat) => [(lon + 73.95) * 84478, (lat - 40.73) * 111049];

test('two areas, the city finer than the suburbs, and nothing left over', () => { assert.equal(grids.length, 2); assert.ok(grids[0].step < grids[1].step); assert.equal(from, d.length); for (const g of grids) assert.ok(g.w <= 4096 && g.h <= 4096, 'a texture of this size fits every graphics card'); });
test('the suburbs reach around the city', () => { const [c, w] = grids; assert.ok(w.x < c.x && w.y < c.y && w.x + w.w * w.step > c.x + c.w * c.step && w.y + w.h * w.step > c.y + c.h * c.step); });
test('known heights', () => {
  const [c, w] = grids, near = (v, want, by, what) => assert.ok(Math.abs(v - want) <= by, `${what}: ${v} m, not ${want}`);
  { let top = 0; const [x0, y0] = place(-74.14, 40.57), [x1, y1] = place(-74.08, 40.63); for (let y = y0; y < y1; y += c.step) for (let x = x0; x < x1; x += c.step) top = Math.max(top, at(c, x, y)); near(top, 122, 8, 'Todt Hill, the top of Staten Island'); } near(at(c, ...place(-73.9383, 40.8528)), 78, 12, 'Bennett Park, Washington Heights'); near(at(c, ...place(-73.9855, 40.7580)), 16, 8, 'Times Square');
  near(at(c, ...place(-74.0200, 40.7000)), 0, .5, 'the harbour'); near(at(c, ...place(-73.9690, 40.6710)), 45, 12, 'Grand Army Plaza, Brooklyn'); near(at(w, ...place(-74.2640, 40.7700)), 170, 40, 'the ridge of West Orange'); near(at(w, ...place(-73.0, 40.2)), 0, .5, 'the sea');
  for (const g of grids) for (const v of g.a) assert.ok(v >= 0, 'nothing below the sea');
});
test('city and suburbs agree where they meet', () => { const [c, w] = grids; let off = 0, n = 0; for (let j = 40; j < c.h - 40; j += 97) for (const i of [40, c.w - 40]) { off += Math.abs(at(c, c.x + i * c.step, c.y + j * c.step) - at(w, c.x + i * c.step, c.y + j * c.step)); n++; } assert.ok(off / n < 6, `${off / n} m apart on average`); });
test('walls still say where their house is, as hills.js expects', () => { const city = fs.readFileSync(new URL('../site/js/city.js', import.meta.url), 'utf8'), hills = fs.readFileSync(new URL('../site/js/hills.js', import.meta.url), 'utf8'), WALL = /attribute vec4 wall, look;\s*attribute vec2 spot;/g;
  assert.ok(hills.includes(String(WALL).slice(1, -2)), 'the same pattern as in hills.js'); assert.ok((city.match(WALL) || []).length >= 2, 'both programs for walls declare wall, look and spot'); assert.ok(city.includes('position - vec3(spot.x, 0., spot.y)'), 'spot is a place in the units of position');
  for (const part of ['roofs', 'roofLife', 'shops', 'signs', 'fronts', 'famous']) assert.ok(new RegExp(`this\\.${part} = `).test(city), `city.${part} is still there`); });
test('the ways to lift things use no name that the code around them has', () => {
  const src = fs.readFileSync(new URL('../site/js/hills.js', import.meta.url), 'utf8'), names = v => [...v.matchAll(/(?:float|vec[234]) ([^;]*);/g)].flatMap(m => m[1].replace(/\([^()]*(?:\([^()]*(?:\([^()]*(?:\([^()]*\)[^()]*)*\)[^()]*)*\)[^()]*)*\)/g, '').split(',').map(n => n.trim().split(/\s|=/)[0]));
  const lift = src.slice(src.indexOf('const LIFT'), src.indexOf('`;', src.indexOf('const LIFT'))), around = new Set(names(lift.replace(/\$\{[^\n]*?'to\.xy'\)\}/, ''))); assert.ok(around.has('g_') && around.has('d_') && around.has('w_'));
  const kinds = src.slice(src.indexOf('const KINDS'), src.indexOf('const LIFT')); let n = 0; for (const [, name, code] of kinds.matchAll(/(\w+): '([^']*)'/g)) { n++; const own = names(code); assert.ok(own.includes('h_'), name); assert.equal(new Set(own).size, own.length, name); for (const k of own) assert.ok(!around.has(k), name + ' ' + k); } assert.ok(n >= 9);
});
test('every corner of a drawn building keeps the number of its building when the shapes are cut into tiles, or the building tears', async () => {
  const { tiles } = await import('../site/js/tiling.js'), N = 40, C = N * 6, position = new Float32Array(C * 3), home = new Uint16Array(C), index = new Uint32Array(C), ends = [];
  for (let b = 0; b < N; b++) { for (let i = 0; i < 6; i++) { const c = b * 6 + i; position.set([b * 50 + (i % 3) * 5, i < 3 ? 0 : 9, (i & 1) * 7], c * 3); home[c] = b + 1; index[c] = c; } ends.push((b + 1) * 6); }
  const out = tiles({ position, home, index, ends, wall: new Uint8Array(C * 4), look: new Uint8Array(C * 4), spot: new Float32Array(C * 2), fine: new Uint8Array(C) }, 100); let n = 0;
  assert.ok(out.length > 1); for (const t of out) { assert.equal(t.home.length * 3, t.position.length); for (let i = 0; i < t.home.length; i++, n++) assert.equal(t.home[i], Math.floor(t.position[i * 3] / 50) + 1); } assert.equal(n, C);
});
test('the walls of houses, near and far, are told how far their foot was pulled down', () => {
  const city = fs.readFileSync(new URL('../site/js/city.js', import.meta.url), 'utf8'), hills = fs.readFileSync(new URL('../site/js/hills.js', import.meta.url), 'utf8'), rule = hills.match(/\/(\\bvFoot\\b)\/\.test\(text\)/); assert.ok(rule);   // a rule that only knew 'vec2 vFoot' left the near walls out, and they were stretched to the ground
  const shaders = city.split('s.vertexShader = s.vertexShader').slice(1).map(t => t.slice(0, t.indexOf('s.fragmentShader'))).filter(t => t.includes('attribute vec4 wall, look; attribute vec2 spot;')); assert.equal(shaders.length, 2); for (const t of shaders) { assert.match(t, new RegExp(rule[1])); assert.match(t, /vFoot = vec2\(0\.\)/); }
});
test('cliffs.bin fits cliffs.js: whole squares, known kinds, and heights a cliff here can have', { skip: !fs.existsSync(new URL('../site/data/cliffs.bin', import.meta.url)) }, () => {
  const all = fs.readFileSync(new URL('../site/data/cliffs.bin', import.meta.url)), cut = all.indexOf(10), { tiles, side, step, from } = JSON.parse(all.subarray(0, cut).toString()), d = zlib.inflateRawSync(all.subarray(cut + 1)), n = (side / step + 1) ** 2, wide = side / step + 1, js = fs.readFileSync(new URL('../site/js/cliffs.js', import.meta.url), 'utf8');
  assert.ok(js.includes(`SIDE = ${side}, CELLS = ${side / step},`)); assert.deepEqual(from, [-27200, -27200]); assert.equal(d.length, tiles.length * n * 3); assert.equal(new Set(tiles.map(String)).size, tiles.length); let top = 0;
  for (let k = 0; k < tiles.length; k++) { const h = new Int16Array(n); for (let q = 0; q < n; q++) { h[q] = (q % wide ? h[q - 1] : q ? h[q - wide] : 0) + (d[k * 2 * n + q] | d[k * 2 * n + n + q] << 8); top = Math.max(top, Math.abs(h[q]) / 4); } } assert.ok(top > 20 && top < 80, `${top} m`); assert.ok(d.subarray(tiles.length * 2 * n).every(v => v < 3));
});
