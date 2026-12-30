// The simple shapes that stand in for the drawn buildings far away: nobody may lose its height, its place or its walls.
import test from 'node:test'; import assert from 'node:assert/strict'; import { readFile } from 'node:fs/promises';
import { faces } from '../site/js/shapes.js'; import { houses } from '../site/js/casts.js'; import { skyline } from '../site/js/skyline.js';

test('every drawn building keeps its height and its outline in the skyline', async () => {
  const f = JSON.parse(await readFile(new URL('../site/data/icons.json', import.meta.url))), v = await faces(f), last = f.base.first + f.base.kinds.length, some = f.list.map((_, k) => k), whose = some.map(k => [[k], []]), out = skyline(f.list, v, last, f.styles, whose), lost = [];
  const at = new Map(some.map((k, i) => [k, out[i]])); let before = 0, after = 0;
  houses(f.list, v, last, ({ tall, F, faces: all, k }) => {
    const g = at.get(k); if (g === undefined) return; if (!g) { lost.push(f.list[k][0] + ' is gone'); return; } const p = g.position; let top = 0, x0 = 1e9, x1 = -1e9, X0 = 1e9, X1 = -1e9;
    for (let i = 0; i < p.length; i += 3) { top = Math.max(top, p[i + 1]); x0 = Math.min(x0, p[i]); x1 = Math.max(x1, p[i]); } for (const [from, n] of all) { before += n - 2; for (let i = from * 3; i < (from + n) * 3; i += 3) { X0 = Math.min(X0, F[i]); X1 = Math.max(X1, F[i]); } }
    after += g.index.length / 3; if (top < tall * .8 - 6) lost.push(`${f.list[k][0]}: ${Math.round(top)} of ${Math.round(tall)} m high`); if (x1 - x0 < (X1 - X0) * .7 - 8) lost.push(`${f.list[k][0]}: ${Math.round(x1 - x0)} of ${Math.round(X1 - X0)} m wide`);
    assert.equal(g.starts.length, 2); assert.equal(g.starts[0].at(-1), g.index.length); assert.equal(g.starts[1].at(-1), g.index.length); assert.ok(g.index.every(i => i < p.length / 3)); assert.ok(p.every(Number.isFinite));
  });
  for (const name of ['30 Hudson Yards', 'One57', 'One Vanderbilt']) { const k = f.list.findIndex(l => l[0] === name), g = at.get(k); let glass = 0; for (let i = 0; i < g.look.length; i += 4) if (g.look[i + 2] + 256 * g.look[i + 3] >= last) glass++; assert.ok(glass > g.look.length / 16, name + ' lost its glass'); }   // styles behind the ground floors: the glass of newer towers
  assert.deepEqual(lost, []); assert.ok(after < before / 4, `${after} of ${before} triangles`);
});
