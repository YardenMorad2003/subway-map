import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const held = JSON.parse(readFileSync(new URL('../tools/shapes/large.json', import.meta.url))), closed = r => r.length > 4 && r.length % 2 === 0 && r.every(Number.isInteger);

test('large roofs have sound steps, and the numbers of their walls exist', () => {
  assert.ok(Object.keys(held.drawn).length > 100 && held.houses.length > 300);
  for (const [name, r] of Object.entries(held.drawn)) {
    assert.ok(r.now > r.was && r.at.length === 2 && r.parts.length, name);
    for (const [z, d, ...rings] of r.parts) assert.ok(z > 3 && Math.abs(d) >= 1 && z + d > -2 && rings.length && rings.every(closed), `${name} ${z} ${d}`);
    for (const k of r.low) assert.ok(r.parts[k]?.[1] < 0, `${name}: only a sunken part takes its wall down`);
  }
  for (const h of held.houses) for (const [z, ...rings] of h.flats) assert.ok(z > 0 && rings.length && rings.every(closed), `${h.x} ${h.y}`);
});
