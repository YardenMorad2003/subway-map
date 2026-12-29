// Trees outside the five boroughs, see site/js/suburb-trees.js. The photo is a made-up one: woods in the west half of the square, a yard full of containers in the north east, asphalt in the south east.
import test from 'node:test'; import assert from 'node:assert/strict';
const N = 522, noise = k => { const v = Math.sin(k * 12.9898) * 43758.5453; return v - Math.floor(v); }, clamp = v => Math.max(0, Math.min(255, v));
const photo = () => { const veil = v => pale ? 100 + v * .5 : v; const d = new Uint8ClampedArray(N * N * 4); for (let y = 0, k = 0; y < N; y++) for (let x = 0; x < N; x++, k++) { const n = noise(k) * 40, [r, g, b] = x < N / 2 ? [38 + n, 62 + n, 34 + n] : y < N / 2 ? [[150, 60, 50], [50, 80, 45], [60, 80, 150]][Math.floor(noise(k + .5) * 3)] : [120 + n / 4, 120 + n / 4, 118 + n / 4]; d.set([r, g, b, 255].map((v, c) => c < 3 ? clamp(veil(v)) : v), k * 4); } return { data: d }; };
globalThis.OffscreenCanvas = class { getContext() { return { clearRect() {}, drawImage() {}, getImageData: photo }; } }; globalThis.createImageBitmap = async () => ({ width: 256, close() {} });
let shore, pale = false; globalThis.fetch = async url => ({ ok: true, blob: async () => 0, json: async () => ({ land: shore[url] || shore }) });
const { planted, suburban } = await import('../site/js/suburb-trees.js');
const all = [[[-9e5, -9e5, 18e5, 0, 0, 18e5, -18e5, 0]]], ask = (i, j, url, rings = [], hazy = false) => planted({ from: null, i, j, rings, land: [url].flat(), hazy }), spots = t => Array.from(t.x, (x, k) => [x / 4096 * 2000, t.y[k] / 4096 * 2000]);

test('trees stand in woods, not on asphalt, between containers or in houses', async () => {
  shore = all; const house = [100, 100, 400, 100, 400, 400, 100, 400], list = spots(await ask(-11, 5, 'dry.json', [house]));
  assert.ok(list.length > 5000, `only ${list.length} trees`); assert.equal(list.filter(([x]) => x > 1040).length, 0); assert.equal(list.filter(([x, y]) => x > 100 && x < 400 && y > 100 && y < 400).length, 0);
});
test('no suburb trees in the water', async () => {
  shore = [[[-22e4, 1e5, 2e4, 0, 0, 1e4, -2e4, 0]]];   // land only in the south of the square, 1 km deep
  const list = spots(await ask(-11, 5, 'wet.json')); assert.ok(list.length > 2000); assert.ok(list.every(([, y]) => y < 1006), 'a tree in the water');
});
test('trees on both sides of the line where one file of land ends and the next begins', async () => {
  shore = { 'south.json': [[[-22e4, 1e5, 2e4, 0, 0, 1e4, -2e4, 0]]], 'north.json': [[[-22e4, 11e4, 2e4, 0, 0, 1e4, -2e4, 0]]] };
  const list = spots(await ask(-11, 5, ['south.json', 'north.json'])); assert.ok(list.some(([, y]) => y < 900) && list.some(([, y]) => y > 1100));
});
test('a pale photo shows its woods too', async () => {
  shore = all; pale = true; try { const list = spots(await ask(-11, 5, 'dry.json', [], true)); assert.ok(list.length > 2000, `only ${list.length} trees`); assert.ok(list.filter(([x]) => x > 1040).length < list.length * .1); } finally { pale = false; }
});
test('inside the five boroughs only listed trees stand', async () => {
  shore = all; assert.equal(suburban(0, 0), false); assert.equal(suburban(-11, 5), true); assert.equal((await ask(0, 0, 'dry.json')).n, 0);
});
