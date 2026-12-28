// The safety net for phones lives in two places, js/careful.js and the first line of index.html: they must agree.
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs';
const page = fs.readFileSync(new URL('../site/index.html', import.meta.url), 'utf8'), code = fs.readFileSync(new URL('../site/js/careful.js', import.meta.url), 'utf8');
test('index.html and careful.js mean the same note', () => {
  const [, key, make] = code.match(/KEY = '([^']+)', MAKE = (\d+)/); assert.ok(page.includes(`localStorage.getItem('${key}')`)); assert.ok(page.includes(`v.make === ${make} &&`));
});
test('a phone that closed the map twice goes to the lighter map, others stay', () => {
  const line = [...page.matchAll(/<script>([^]*?)<\/script>/g)].map(m => m[1]).find(v => v.includes('subway-map-open')), go = (note, search = '', hostname = 'someone.github.io') => { let to = null; const kept = { 'subway-map-open': note && JSON.stringify(note) }; new Function('location', 'localStorage', line)({ hostname, search, hash: '', replace: v => to = v }, { getItem: k => kept[k] ?? null, setItem: (k, v) => kept[k] = v }); return [to, kept['subway-map-open'] && JSON.parse(kept['subway-map-open']).level]; };
  const at = Date.now(), make = +code.match(/MAKE = (\d+)/)[1]; assert.deepEqual(go(null), [null, null]); assert.deepEqual(go({ make, level: 0, open: true, at }), [null, 0]); assert.deepEqual(go({ make, level: 1, open: true, at }), ['phone/', 3]); assert.deepEqual(go({ make, level: 3, open: false, at: 0 }), ['phone/', 3]);
  assert.deepEqual(go({ make, level: 1, open: false, at }), [null, 1]); assert.deepEqual(go({ make: 1, level: 3, open: true, at }), [null, 3]); assert.deepEqual(go({ make, level: 3, open: true, at }, '?full'), [null, 3]); assert.deepEqual(go({ make, level: 3, open: true, at }, '', 'localhost'), [null, 3]);
});
