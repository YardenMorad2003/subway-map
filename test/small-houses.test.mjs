// Front yards, porches, awnings and garages of small houses (site/js/small-houses.js, small-house-shapes.js) and their siding (shapes.js).
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs';
const { KINDS } = await import('../site/js/front-shapes.js'), { SMALL } = await import('../site/js/small-house-shapes.js'), S = await import('../site/js/small-houses.js'), D = new URL('../site/data/', import.meta.url).pathname;
let done; globalThis.postMessage = m => done(m); globalThis.fetch = async u => ({ ok: true, json: async () => JSON.parse(fs.readFileSync(u)), arrayBuffer: async () => fs.readFileSync(u).buffer }); globalThis.onmessage = null; await import('../site/js/city-worker.js');
const ask = data => new Promise(r => { done = r; globalThis.onmessage({ data: { id: 1, looks: D + 'looks.json', kind: 'fronts', url: D + 'd/1_-1.json', cell: '4_-3', by: '4_-3', roads: D + 'g/1_-1.json', real: D + 'fronts.json', ...data } }); }), row = 10;

test('the shapes stand where small-houses.js looks for them', () => {
  assert.ok(KINDS.length > S.DECK && S.DECK >= S.SMALL_FIRST + SMALL.length); for (const [n, name] of [[S.DECK, 'porch posts'], [S.CLOSED, 'closed porch'], [S.VISOR, 'metal awning'], [S.GARAGE, 'garage door'], [S.FENCE, 'low fence'], [S.HEDGE, 'hedge'], [S.SHRUB, 'shrub']]) assert.equal(KINDS[n].name, name);
});

test('a house 5 m behind the sidewalk gets a yard that ends there, with openings at its door', () => {
  let yards = 0, fences = 0; for (let e = 0; e < 60; e++) {
    // The wall runs along x, the way out is up: sidewalk from y = 5, curb at 8.5, neighbours 1.5 m away.
    const X = e * 40, wall = { x: X, y: 0, tx: 1, ty: 0, nx: 0, ny: 1, turn: Math.PI / 2, long: 6, high: 6.4, k: 5, sub: e % 8, n: 2, cx: 3, cy: 2.75, foot: 0, last: 2, seed: (e * 37 % 251) / 255, own: e % 2 ? .2 : .8, flag: 128, shops: false, wall: [.3, .3, .3], style: { pane: [.3, .7, .3, .8], by: 0, rhythm: 0 }, at: s => [X + s, 0] };
    const out = [], lots = []; let way = 0; const beside = (x, dx) => dx > 0 ? X + 7.5 - x : x - X + 1.5;
    S.smallHouse([wall], { chance: (x, y) => { const v = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - Math.floor(v); }, walk: (x, y, dx, dy, far) => dy > .5 ? 5 - y : far, curb: (x, y) => 8.5 - y, solid: (x, y, dx, dy, far) => Math.abs(dx) > .5 ? Math.min(far, beside(x, dx)) : far, inside: () => way, clear: () => true, lot: (...a) => lots.push(a), push: (...a) => out.push(a) });
    if (!lots.length) continue; yards++; assert.ok(wall.yard); for (const [, , c] of lots) for (const [x, y] of c) assert.ok(y < 5.2 && x > X - .8 && x < X + 6.8, `${x - X} ${y}`);
    for (const [kind, x, y, , , sx, , sz] of out) { if (kind === S.CLOSED) { assert.ok(sx < 4.2 && Math.abs(sz) <= 6); assert.equal(sz > 0, wall.own > .5); assert.ok(lots[0][0] === S.PAVED || lots.some(([ground, , c]) => ground === S.PAVED && Math.abs((c[0][0] + c[1][0]) / 2 - X - (sz > 0 ? 5.28 : .72)) < .01)); } if (kind === S.FENCE || kind === S.HEDGE) { fences++; assert.ok(y > 0 && y < 5); if (Math.abs(y - 4.88) < .01) assert.ok(Math.abs(x - X - wall.doorway) > sz / 2 + .5 || wall.gate !== undefined); } }
  }
  assert.ok(yards > 55); assert.ok(fences > 60);
});

test('Ozone Park has yards, and phones do not', async () => {
  const { out } = await ask({}), many = new Array(KINDS.length).fill(0); for (let o = 0; o < out.list.length; o += row) many[out.list[o]]++; assert.ok(!out.list.some(Number.isNaN)); assert.ok(out.yardIndex.length > 30000); assert.equal(out.yards.length / 3, out.yardKinds.length / 4); assert.ok(many[S.GARAGE] > 50 && many[S.FENCE] > 3000 && many[S.VISOR] > 1000);
  const scan = JSON.parse(fs.readFileSync(D + 'index.json')).j?.includes('1_-1'); if (scan) { assert.ok(many[S.DECK] > 1000); assert.equal(many[S.CLOSED], 0); } else { assert.ok(many[S.CLOSED] > 300); assert.equal(many[S.DECK], 0); }   // porches: those of the laser scan (measured.js), or made-up ones without it, never both
  const phone = (await ask({ few: true })).out; assert.equal(phone.yardIndex.length, 0); for (let o = 0; o < phone.list.length; o += row) assert.ok(phone.list[o] < S.SMALL_FIRST);
});

test('new siding is as light as the tan it replaces', async () => {
  const { siding } = await import('../site/js/shapes.js'), light = ([r, g, b]) => r * .3 + g * .59 + b * .11; let other = 0; for (let seed = 0; seed < 200; seed++) { const was = [172, 151, 127, 5], now = siding(was, 1, seed, 70); assert.ok(Math.abs(light(now) / light(was) - 1) < .08); other += now[0] !== 172; assert.deepEqual(siding([132, 139, 143, 5], 1, seed, 68), [132, 139, 143]); } assert.ok(other > 110 && other < 170, other);
});

test('Manhattan is left out', () => { for (const [x, y] of [[-4562, 444], [-1500, 5000], [0, 8500], [2000, 15500]]) assert.ok(S.inManhattan(x, y)); for (const [x, y] of [[8701, -5281], [-3497, -13148], [2606, 4350], [8210, 13287], [3500, 9000], [-300, 2600], [-8500, 1000]]) assert.ok(!S.inManhattan(x, y)); });
