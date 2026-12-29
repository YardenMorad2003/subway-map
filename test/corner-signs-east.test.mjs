// Street signs east of the map's x = 2000 m (all of Queens, the east of Brooklyn and the Bronx): squares there have no New Jersey list, and that must not stop the city's own signs.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

test('a square without New Jersey\'s or the suburbs\' list still hangs the city\'s signs', () => {
  const js = readFileSync(new URL('../site/js/corner-signs.js', import.meta.url), 'utf8'), at = js.indexOf('Promise.all([city, west, out])'); assert.ok(at > 0);
  const line = js.slice(at, js.indexOf('\n', at)), body = line.match(/\.then\(\(\[a, w, o\]\) => \{ const b = (.*?); if \(a\.length/); assert.ok(body, 'the line that joins the lists');
  for (const [w, o] of [[false, null], [false, false], [null, undefined], [{ cells: {}, book: 1 }, false]]) { const b = new Function('w', 'o', 'k', 'unpack', 'return ' + body[1])(w, o, '1_1', () => ['x']); assert.deepEqual(b, []); }
  assert.deepEqual(new Function('w', 'o', 'k', 'unpack', 'return ' + body[1])({ cells: { '1_1': 'p' }, book: 1 }, false, '1_1', () => ['x']), ['x']);
});
