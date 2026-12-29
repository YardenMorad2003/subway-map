// Trailers placed by hand: the table is sane and says what is by eye.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const text = readFileSync(new URL('../tools/works/lots_by_eye.py', import.meta.url), 'utf8');

test('rows of trailers placed by eye lie inside the map, are short and say what they are', () => {
  assert.match(text, /By eye:/); assert.match(text, /Made up:/); assert.match(text, /safe to run twice/);
  const rows = [...text.matchAll(/\((-?[\d.]+), (-?[\d.]+), (-?[\d.]+), (-?[\d.]+), (\d+), (-?[\d.]+)\)/g)].map(m => m.slice(1).map(Number)); assert.ok(rows.length > 40);
  for (const [x0, y0, x1, y1, n, deg] of rows) { assert.ok(Math.abs(x0) < 30000 && Math.abs(y0) < 30000); assert.ok(n >= 1 && n <= 30); assert.ok(deg > -180 && deg <= 180); const long = Math.hypot(x1 - x0, y1 - y0); assert.ok(long < 120, `row of ${long} m`); if (n > 1) assert.ok(long / (n - 1) > 2.4 && long / (n - 1) < 12, `pitch ${long / (n - 1)} at ${x0}, ${y0}`); else assert.equal(long, 0); }
});
