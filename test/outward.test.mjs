// Which walls look outwards: a wall left out by mistake is a hole in a house.
import test from 'node:test'; import assert from 'node:assert/strict'; import { outward, straighten } from '../site/js/outward.js'; import earcut from '../site/vendor/earcut.js'; import { sort } from '../site/js/tiling.js';

/** Faces given by their corners [x, height, z], as outward() wants them. */
const pack = list => { const P = [], F = []; for (const c of list) { let nx = 0, ny = 0, nz = 0; c.forEach((a, i) => { const b = c[(i + 1) % c.length]; nx += (a[1] - b[1]) * (a[2] + b[2]); ny += (a[2] - b[2]) * (a[0] + b[0]); nz += (a[0] - b[0]) * (a[1] + b[1]); }); const l = Math.hypot(nx, nz); F.push(P.length / 3, c.length, nx, ny, nz, Math.abs(ny) > .1 * l ? 0 : 1); P.push(...c.flat()); } return [P, F]; };
const wall = (x, z, X, Z, h, low = 0) => [[x, low, z], [X, low, Z], [X, h, Z], [x, h, z]], roof = (x, z, X, Z, h) => [[x, h, z], [x, h, Z], [X, h, Z], [X, h, z]];
const ask = list => { const [P, F] = pack(list), out = new Map(), way = outward(P, F, F.length, (f, side, round) => out.set(f, [side, round, F[f * 6 + 2] * (round ? -1 : 1), F[f * 6 + 4] * (round ? -1 : 1)])); return { out, way }; };

test('the four walls of a box look outwards, also one that goes round the wrong way', () => {
  const box = [wall(0, 0, 20, 0, 30), wall(20, 0, 20, 12, 30), wall(20, 12, 0, 12, 30).reverse(), wall(0, 12, 0, 0, 30), roof(0, 0, 20, 12, 30)], { out, way } = ask(box); assert.equal(out.size, 4);
  const middle = [[10, 0], [20, 6], [10, 12], [0, 6]], rounds = new Set(); for (const [f, [side, round, nx, nz]] of out) { const [x, z] = middle[f], a = way + side * Math.PI / 2, l = Math.hypot(nx, nz); assert.ok((x - 10) * nx + (z - 6) * nz > 0, 'wall ' + f + ' looks inwards'); assert.ok((Math.cos(a) * nx + Math.sin(a) * nz) / l > .99, 'wall ' + f + ' is on another side'); if (round) rounds.add(f); }
  assert.equal(new Set([...out.values()].map(v => v[0])).size, 4); assert.ok(rounds.size === 1 || rounds.size === 3);
});
test('sheets, walls that stand above their roof and faces without a size stay as they are', () => {
  const walls = [wall(0, 0, 20, 0, 30), wall(20, 0, 20, 12, 36), wall(20, 12, 0, 12, 30), wall(0, 12, 0, 0, 30)], { out } = ask([...walls, roof(0, 0, 20, 12, 30), wall(40, 0, 60, 0, 30), [[5, 5, 5], [5, 5, 5], [5, 5, 5]]]);
  assert.ok(out.has(0) && out.has(2) && out.has(3)); assert.ok(!out.has(1), 'one sees its inner side above the roof'); assert.ok(!out.has(5), 'a sheet has two sides'); assert.equal(ask([wall(0, 0, 20, 0, 30)]).out.size, 0);
});
test('a light court one metre wide does not hide the wall at its end', () => {
  // two blocks, a slit between them, and a sheet that closes it at the far end: from the near end one sees the sheet's inner side
  const { out } = ask([wall(0, 0, 10, 0, 40), wall(11, 0, 21, 0, 40), wall(0, 20, 0, 0, 40), wall(21, 0, 21, 20, 40), wall(10, 20, 0, 20, 40), wall(21, 20, 11, 20, 40), wall(11, 20, 10, 20, 40), roof(0, 0, 10, 20, 40), roof(11, 0, 21, 20, 40)]);
  assert.ok(!out.has(6)); assert.ok(out.has(0) && out.has(1));
});
test('sorted by side, no triangle gets lost and none is on another side', () => {
  const [P] = pack([wall(0, 0, 20, 0, 30), wall(20, 0, 20, 12, 30), roof(0, 0, 20, 12, 30)]), list = Uint32Array.from([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7, 8, 9, 10, 8, 10, 11]), fine = new Uint8Array(12); fine.fill(2 << 3, 0, 4); fine.fill(1 << 3, 4, 8);
  const { list: sorted, parts } = sort(P, list, [0], fine, true); assert.equal(parts.length, 56); assert.deepEqual([...sorted].sort((a, b) => a - b), [...list].sort((a, b) => a - b));
  const at = k => [...sorted.subarray(parts[k * 2], parts[k * 2] + parts[k * 2 + 1])]; assert.deepEqual(new Set(at(12 + 3)), new Set([4, 5, 6, 7])); assert.deepEqual(new Set(at(12 + 4 + 3)), new Set([0, 1, 2, 3])); assert.equal(at(4).length + at(5).length, 6);
  assert.equal(sort(P, list, [0]).parts.length, 24);
});
test('every triangle of a wall with many corners goes round as the wall looks, whatever earcut made of it', () => {
  const shape = [[0, 0], [20, 0], [20, 10], [8, 10], [8, 30], [0, 30]]; for (const along of [0, 1]) for (const back of [false, true]) for (const way of [1, -1]) {
    const c = (back ? [...shape].reverse() : shape), P = c.flatMap(([u, h]) => along ? [0, h, u] : [u, h, 0]), I = [...earcut(c.flat()), 6, 7, 8], own = [0, 0, 0, 1, 0, 0, 0, 1, 0], [nx, nz] = along ? [way, 0] : [0, way], was = [...I]; straighten([...P, ...own], I, 0, I.length, 0, 6, nx, nz);
    for (let i = 0; i < I.length - 3; i += 3) { const [a, b, d] = [0, 1, 2].map(k => P.slice(I[i + k] * 3, I[i + k] * 3 + 3)), u = b.map((v, k) => v - a[k]), w = d.map((v, k) => v - a[k]); assert.ok((u[1] * w[2] - u[2] * w[1]) * nx + (u[0] * w[1] - u[1] * w[0]) * nz > 0); }
    assert.deepEqual(I.slice(-3), [6, 7, 8]); assert.deepEqual([...I].sort((a, b) => a - b), was.sort((a, b) => a - b));
  }
});
