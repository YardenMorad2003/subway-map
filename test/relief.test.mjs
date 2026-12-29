// Relief on the walls of drawn buildings (site/js/relief-shapes.js): it must stay light, keep to its rows of the table of wall patterns, and leave the famous buildings alone.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { faces, wholly } from '../site/js/shapes.js';
import { REACH, Reliefs } from '../site/js/relief-shapes.js';
import { ROOM } from '../site/js/relief-room.js';
import { FAMOUS } from '../site/js/famous-list.js';

const raw = JSON.parse(fs.readFileSync(new URL('../site/data/icons.json', import.meta.url))), v = await faces(raw), scatter = (x, y) => { const v = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - Math.floor(v); };
const R = new Reliefs(raw.list, v, raw.styles, raw.base, scatter, wholly);
const PLACES = [[-3307, 1465, 2], [-2252, 3982, 2], [-2575, 2590, 2], [-2016, 3013, 30], [-1705, 2448, 40], [-5348, -2792, 2]];   // Broadway at 25th, Central Park South, the library, Park Avenue from a window, East 46th from a balcony, Broadway at Beaver Street

test('a street costs far less than 150,000 triangles, and every list fits', () => {
  for (const [x, y, h] of PLACES) {
    let all = 0, some = 0; for (const [i] of R.near(x, y, h, REACH)) { const g = R.build(i, x, y, h); if (!g) continue; some++; const n = g.out.length; all += g.index.length / 3;
      assert.equal(g.plane.length, n * 3); assert.equal(g.wall.length, n * 4); assert.equal(g.look.length, n * 4); assert.equal(g.spot.length, n * 2); assert.equal(g.dir.length, n * 2); assert.ok(g.index.every(k => k < n)); assert.ok(g.plane.every(Number.isFinite)); assert.ok(g.out.every(o => o >= 0 && o < 2));
      for (let k = 0; k < n; k++) { const d = Math.hypot(g.plane[k * 3] - x, g.plane[k * 3 + 2] + y); assert.ok(d < REACH + 260, 'a corner far from the eye'); } }
    assert.ok(some > 0, `no relief at ${x}, ${y}`); assert.ok(all < 150000, `${all} triangles at ${x}, ${y}`);
  }
});
test('added rows stand behind the styles and within the room kept for them', () => { assert.ok(R.rows.length > 0 && R.rows.length <= ROOM); for (const [id, s] of R.rows) { assert.ok(id >= raw.styles.length && id < raw.styles.length + ROOM); assert.equal(s.length, 24); assert.equal(s[2], 3); } });
test('famous buildings keep their own relief', () => { const names = new Set(FAMOUS.map(f => f.name)); raw.list.forEach(([name], i) => assert.equal(!!R.skip[i], names.has(name))); for (const [i] of R.near(-3352.9, 1230.1, 2, 60)) assert.notEqual(raw.list[i][0], 'Flatiron Building'); });
test('fire escapes are whole rows inside their squares', () => { const cells = R.escapes(); let n = 0; for (const l of Object.values(cells)) { assert.equal(l.length % 10, 0); for (let q = 0; q < l.length; q += 10) { n++; assert.ok(l[q + 1] >= 0 && l[q + 1] < 2000 && l[q + 2] >= 0 && l[q + 2] < 2000 && l[q + 3] > 4 && l[q + 3] < 27); } } assert.ok(n > 300 && n < 20000); });
test('raised frames stand on the painted windows', () => {   // the shader counts along the stored direction, in 256 steps, from a place that may lie 30 m behind the wall
  let walls = 0, far = 0; for (const [i] of R.near(-2442, 2767, 30, 150)) if (!R.skip[i]) R.walls(i, null, w => { walls++; const a = w.bytes[2] * Math.PI / 128, q = [-Math.sin(a), Math.cos(a)];
    for (const u of [w.ua, (w.ua + w.ub) / 2, w.ub]) { const s = w.along(u), x = w.tx * s + w.nx * w.w0, z = w.tz * s + w.nz * w.w0; assert.ok(Math.abs(x * q[0] + z * q[1] - u) < .001, 'beside its window'); far = Math.max(far, Math.abs(s - u)); } });
  assert.ok(walls > 50 && far > .1, `${walls} walls, up to ${far} m`);
});
