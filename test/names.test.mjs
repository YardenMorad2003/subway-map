// A name given twice in main.js hides the outer one, also in the lines above it: "Ride along" stood still for two days that way, because frame() had a `behind` of its own.   node --test test/names.test.mjs
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs';
const KNOWN = ['get', 'lit'];   // each of these lives inside two small functions that have nothing to do with each other
for (const file of ['site/js/main.js', 'site/phone/js/main.js']) test(`no function of ${file} has the name of another`, () => {
  const text = fs.readFileSync(new URL('../' + file, import.meta.url), 'utf8'), times = {};
  for (const m of text.matchAll(/(?:const |let |function |, )(\w+)(?: = (?:\w+|\([^()]*\)) =>|\()/g)) if (m[0].endsWith('=>') || m[0].startsWith('function')) times[m[1]] = (times[m[1]] || 0) + 1;
  assert.ok(times.start, 'the file is read'); assert.deepEqual(Object.keys(times).filter(n => times[n] > 1 && !KNOWN.includes(n)), []);
});
