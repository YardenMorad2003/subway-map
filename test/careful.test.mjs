// The safety net for phones lives in three places, js/careful.js, the top of index.html and phone/js/note.js: they must agree.
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs';
const read = f => fs.readFileSync(new URL('../site/' + f, import.meta.url), 'utf8'), page = read('index.html'), code = read('js/careful.js'), there = read('phone/js/note.js'), [, KEY, MAKE] = code.match(/KEY = '([^']+)', MAKE = (\d+)/), make = +MAKE;
const line = [...page.matchAll(/<script>([^]*?)<\/script>/g)].map(m => m[1]).find(v => v.includes(KEY));
/** Opens the page with a note from the time before: where it goes, and what the note says then. */
function open(note, { search = '', hostname = 'someone.github.io', type = 'navigate', touch = true } = {}) {
  let to = null; const kept = { [KEY]: note && JSON.stringify(note) }, heard = {}, window = {};
  new Function('location', 'localStorage', 'performance', 'matchMedia', 'window', 'navigator', 'addEventListener', 'setTimeout', line)({ hostname, search, hash: '#a', replace: v => to = v }, { getItem: k => kept[k] ?? null, setItem: (k, v) => kept[k] = v }, { getEntriesByType: () => [{ type }] }, () => ({ matches: touch }), window, { onLine: true }, (k, f) => heard[k] = f, () => {});
  return { get to() { return to; }, get note() { return kept[KEY] && JSON.parse(kept[KEY]); }, heard, window };
}
test('index.html, careful.js and note.js mean the same note', () => {
  assert.equal(page.split(`'${KEY}'`).length, 3); assert.ok(page.includes(`v.make === ${make})`)); assert.ok(page.includes(`make: ${make},`)); assert.ok(there.includes(`KEY = '${KEY}', MAKE = ${make},`));
});
test('a phone that closed the map gets the lighter one at once, others stay', () => {
  const at = Date.now(), fell = open({ make, level: 0, open: true, at }, { search: '?full&test' }); assert.equal(fell.to, 'phone/?full&test#a'); assert.equal(fell.note.level, 1); assert.ok(fell.note.gone && !fell.note.open);
  assert.equal(open(null).to, null); assert.equal(open({ make, level: 0, open: false, at }).to, null);   // left in the usual way
  assert.equal(open({ make, level: 0, open: true, at: at - 3e5 }).to, null); assert.ok(open({ make, level: 0, open: true, at: at - 3e5 }, { type: 'reload' }).to);   // a tab closed some time ago is no fall, a page that Safari opens again by itself is
  assert.equal(open({ make: make - 1, level: 2, open: true, at }).to, null); assert.equal(open({ make, level: 0, open: true, at }, { hostname: 'localhost' }).to, null);
});
test('it stays there until the visitor wants to try again, which starts lighter', () => {
  const gone = open({ make, level: 0, open: true, at: Date.now() }).note; assert.ok(open(gone).to); const again = open(gone, { search: '?full&again' }); assert.equal(again.to, null); assert.equal(again.note.level, 1); assert.ok(!again.note.gone);
  const twice = open({ ...again.note, open: true, at: Date.now() }, { search: '?full&again', type: 'reload' }); assert.ok(twice.to); assert.equal(twice.note.level, 2);
});
test('an error before the map stands leads to the lighter map too, on phones only', () => {
  const v = open(null); v.heard.error({ message: 'no graphics' }); assert.equal(v.to, 'phone/#a'); assert.match(v.note.why, /no graphics/); const w = open(null); w.window.subway = {}; w.heard.error({ message: 'later' }); assert.equal(w.to, null); assert.equal(open(null, { touch: false }).heard.error, undefined);
});
import './pace.test.mjs';   // the rule that fits the detail to the device; here so that package.json need not name it
import './lean-file.test.mjs';   // reading the drawn buildings' file without holding its long text
import './unfold.test.mjs';   // the drawn buildings unfolded one at a time, as phones do
import './maker.test.mjs';   // two geometries from the same lists
