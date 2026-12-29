// Junctions on their posts (tools/bridges/junctions.py): the file junctions.js draws from.
import test from 'node:test'; import assert from 'node:assert'; import fs from 'node:fs';
test('junctions.json: every raised piece has lanes, a width and heights between the ground and 9 m that climb no steeper than a road', () => {
  const { ways } = JSON.parse(fs.readFileSync(new URL('../site/data/junctions.json', import.meta.url))); assert.ok(ways.length >= 20);
  for (const [lanes, wide, ...v] of ways) {
    assert.ok(lanes >= 1 && lanes <= 6 && wide >= 30 && wide <= 300 && wide >= lanes * 28); assert.equal(v.length % 3, 0); assert.ok(v.length >= 12); let h = 0, top = 0;
    for (let i = 0; i < v.length; i += 3) { h += v[i + 2]; top = Math.max(top, h); assert.ok(h > 0 && h <= 90); if (i) assert.ok(Math.abs(v[i + 2]) <= 3 && Math.hypot(v[i], v[i + 1]) <= 45); }
    assert.ok(top >= 20);
  }
});
