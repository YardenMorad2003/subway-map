// Houses from the laser scan: site/js/scanned.js and tools/suburbs/roof-shapes.mjs.   node --test test/scanned.test.mjs
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs';
import { onRoof } from '../site/js/flat-roofs.js';
const { ALONG, FLAT, HIP, fronts, house, pack } = await import('../tools/suburbs/roof-shapes.mjs'), { fronts: drawn, raised, scanned } = await import('../site/js/scanned.js'), { frame } = await import('../site/js/low-houses.js');
const noise = k => { const v = Math.sin(k * 12.9898) * 43758.5453; return v - Math.floor(v); }, near = (a, b, by, what) => assert.ok(Math.abs(a - b) <= by, `${what}: ${a}, not ${b}`);
/** Points of a made-up scan, five a square metre, over an outline 14 by 9 m; `top` gives the height at a place. */
const flown = top => { const u = [], v = [], z = []; for (let i = 0; i < 630; i++) { const x = noise(i) * 14, y = noise(i + 7777) * 9; u.push(x); v.push(y); z.push(top(x, y) + (noise(i + 333) - .5) * .1); } return [u, v, z].map(l => Float64Array.from(l)); };
const RING = [0, 0, 14, 0, 14, 9, 0, 9], OUT = frame(RING);

test('a gabled house with a low porch at its end', () => {
  const list = house(OUT, ...flown((x, y) => x > 11 ? 2.8 : 5 + .6 * (4.5 - Math.abs(y - 4.5))), true); assert.equal(list.length, 2); const [a, b] = list; assert.equal(a.form, ALONG); near(a.eaves, 5, .25, 'eaves'); near(a.slope, .6, .06, 'slope'); near(a.box[1], 11, .4, 'where the house ends'); assert.equal(b.form, FLAT); near(b.eaves, 2.8, .15, 'the porch');
});
test('a hip, a flat roof, a dormer, a house that is gone', () => {
  const hip = house(OUT, ...flown((x, y) => 6 + .5 * Math.min(x, 14 - x, y, 9 - y)), true); assert.equal(hip[0].form, HIP); near(hip[0].slope, .5, .06, 'slope'); const flat = house(OUT, ...flown(() => 8), true); assert.deepEqual([flat.length, flat[0].form], [1, FLAT]); near(flat[0].eaves, 8, .1, 'height');
  const [one] = house(OUT, ...flown((x, y) => Math.max(5 + .8 * (4.5 - Math.abs(y - 4.5)), Math.abs(x - 6) < 1.5 && y > 5.5 && y < 8 ? 7.9 : 0)), true); assert.ok(one.more.length >= 1); near(one.more[0].mid, 6, .6, 'the dormer'); assert.equal(one.more[0].side, 0); assert.equal(house(OUT, ...flown(() => 0), true), null);
});
test('what is packed comes back', () => {
  const list = house(OUT, ...flown((x, y) => x > 11 ? 2.8 : 5 + .6 * (4.5 - Math.abs(y - 4.5))), true), back = scanned(new Uint8Array(pack([null, { box: OUT.box, parts: list }, { whole: 12.3 }, null]))); assert.equal(back.length, 4); assert.equal(back[0], null); near(back[2].whole, 12.3, .06, 'height'); assert.equal(back[1].length, 2);
  back[1].forEach((p, k) => { near(p.eaves, list[k].eaves, .06, 'eaves'); near(p.slope, list[k].slope, .026, 'slope'); near(p.in[0], list[k].box[0], .13, 'side'); assert.equal(p.form, list[k].form); });
});
test('a strip of shops with a raised front for its signs', () => {
  const x = [], y = [], z = []; for (let i = 0; i < 4500; i++) { const a = noise(i) * 60, b = noise(i + 7777) * 15; x.push(a); y.push(b); z.push((a > 20 && a < 36 && b < 3 ? 7 : 5) + (noise(i + 333) - .5) * .1); }
  for (const r of [[0, 0, 60, 0, 60, 15, 0, 15], [0, 15, 60, 15, 60, 0, 0, 0]]) {   // also the other way round
    const list = fronts(r, x, y, z, 5).filter(g => g.long > 8); assert.equal(list.length, 1); const [g] = list; near(g.long, 16, 2, 'length'); near(g.top, 7, .1, 'height'); const [back] = scanned(new Uint8Array(pack([{ whole: 5, fronts: [g] }]))); near(back.fronts[0].from, g.from, .26, 'where it starts'); assert.equal(back.fronts[0].edge, g.edge); near(back.fronts[0].deep, 3, .01, 'depth');
    const { gables, bits } = drawn(r, back.fronts, 5, .4, q => q === g.edge), all = [...gables, ...bits.map(b => b[0])].flat(); assert.equal(gables.length, 8); near(Math.min(...all.map(p => p[0])), 20, 1.1, 'its left end'); near(Math.max(...all.map(p => p[0])), 36, 1.1, 'its right end'); near(Math.min(...all.map(p => p[1])), -.2, .01, 'the signs stand out'); near(Math.max(...all.map(p => p[1])), 3, .01, 'its back'); assert.ok(bits.length > 1); assert.equal(drawn(r, back.fronts, 5, .4, () => false).bits.length, 1, 'no shop, no sign');
  }
});
test('roofs look up, and every form can be drawn', () => {
  for (let form = 0; form < 8; form++) for (const side of [0, 1, 2]) for (const slope of [0, .6]) for (const front of [.6, 1]) {
    const h = raised(RING, [{ in: [0, 3, 0, 0], eaves: 5, form, slope: .5, more: form && form < 4 ? [{ side, slope, mid: 4, half: 1.5, front, top: 6.4 }] : [] }, { in: [11, 0, 1, 1], eaves: 2.6, form: FLAT, slope: 0, more: [] }], .3); assert.equal(h.parts.length, 1); assert.equal(h.parts[0].open[3], 0, 'the wall between house and porch is left out'); near(h.size, 11 * 9 + 21, .01, 'size');
    for (const [c, f, colour] of h.bits) for (const v of c) { assert.ok(v.every(Number.isFinite)); if (!colour) for (let k = 0; k < f.length; k += 3) { const [a, b, d] = [0, 1, 2].map(i => c[f[k + i]]); assert.ok((b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0]) > -1e-9, `a roof that looks down, form ${form}`); } }
  }
});
test('the files fit the houses', { skip: !fs.existsSync(new URL('../site/data/q', import.meta.url)) }, async () => {
  const at = new URL('../site/data/', import.meta.url), json = f => JSON.parse(fs.readFileSync(new URL(f, at))), index = json('index.json'), { unzip } = await import('../site/js/shapes.js'); assert.ok(index.q?.length); let all = 0, told = 0;
  for (const f of index.q.slice(0, 6)) { const q = json(`q/${f}.json`), m = json(`m/${f}.json`); for (const cell of Object.keys(q).filter(c => /\d$/.test(c)).slice(0, 4)) { const list = scanned(await unzip(q[cell])), b = await unzip(m[cell]), [boxes, shapes] = new Uint32Array(b.slice(0, 12).buffer); assert.equal(list.length, boxes + shapes, `${cell}: the houses have changed, run tools/suburbs/roof-scan.py and roof-shapes.mjs again`); all += list.length; told += list.filter(Boolean).length; if (q[cell + 't']) { const tops = onRoof(await unzip(q[cell + 't'])); assert.equal(tops.length, list.length, `${cell}: run tools/suburbs/roof-tops.mjs again`); assert.ok(tops.every(t => !t || t.roof > 2 && t.steps.every(s => s[4] > 2)), cell); } } }
  assert.ok(told > all * .5, `${told} of ${all}`);
});
test('the worker builds whole squares of suburbs, with shops, scan and all', async () => {
  const D = new URL('../site/data/', import.meta.url).pathname; let done; globalThis.onmessage = null; globalThis.postMessage = m => done(m); globalThis.fetch = async u => ({ ok: fs.existsSync(u), json: async () => JSON.parse(fs.readFileSync(u)), arrayBuffer: async () => fs.readFileSync(u).buffer }); await import('../site/js/city-worker.js');
  for (const [i, j] of [[-8, 14], [-6, 12], [-7, -4], [18, -1]]) for (const scan of [true, false]) {
    const f = (d, n) => { const p = `${D}${d}/${Math.floor(i / n)}_${Math.floor(j / n)}.json`; return fs.existsSync(p) ? p : undefined; }, cell = `${i}_${j}`, facts = `${D}w/f_${Math.floor(i / 6)}_${Math.floor(j / 6)}.json`;
    const m = await new Promise(r => { done = r; globalThis.onmessage({ data: { id: 1, looks: D + 'looks.json', kind: 'packed', url: f('m', 6), cell, by: cell, ox: i * 2000, oy: j * 2000, tops: f('r', 24), facts: fs.existsSync(facts) ? facts : undefined, streets: f('w', 6), doors: f('e', 24), shapes: scan ? f('q', 6) : undefined } }); });
    assert.equal(m.error, undefined, cell); assert.ok(m.out.index.length > 30000, cell); assert.ok(m.out.position.every(Number.isFinite), cell);
  }
});
