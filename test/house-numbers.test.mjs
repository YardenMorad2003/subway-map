// House numbers (site/js/house-numbers.js, tools/signs/house_numbers.py): both sides agree on the record, the map is wired to draw them, and the built files, where there are any, are sound.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const read = f => fs.readFileSync(new URL('../' + f, import.meta.url), 'utf8');
// number() of house-numbers.js, cut out of the file: the module itself needs three.js
const number = new Function('v', read('site/js/house-numbers.js').match(/export function number\(v\) \{ (return [^\n]*?;) \}/)[1]);

test('a record says its number as the tool packed it', () => {
  assert.equal(number(1560), '1560'); assert.equal(number(1 << 23 | 156 * 100 + 2), '156-02'); assert.equal(number(1 << 23 | 34 * 100 + 16), '34-16'); assert.equal(number(7), '7');
  const tool = read('tools/signs/house_numbers.py'); assert.match(tool, /1 << 23 \| int\(m\[1\]\) \* 100 \+ int\(m\[2\]\)/); assert.match(tool, /uf93-f8nk/); assert.match(tool, /Made up: the plate/);
});

test('the map draws house numbers on computers only and with the signs', () => {
  assert.match(read('site/js/city.js'), /this\.numbers = new HouseNumbers\(this\.base, this\.signs, this\.lettering, small\)/); assert.match(read('site/js/house-numbers.js'), /if \(small\) return;/);
});

test('the built files of house numbers are sound', () => {
  const dir = new URL('../site/data/n/', import.meta.url); if (!fs.existsSync(dir)) return;   // made by tools/signs/house_numbers.py after the houses are built
  let all = 0;
  for (const f of fs.readdirSync(dir)) {
    assert.match(f, /^-?\d+_-?\d+\.bin$/); const u = fs.readFileSync(new URL(f, dir)); assert.equal(u.length % 8, 0, f); all += u.length / 8;
    for (let o = 0; o < u.length; o += 8) { const x = u[o] | u[o + 1] << 8, y = u[o + 2] | u[o + 3] << 8, text = number(u[o + 5] | u[o + 6] << 8 | u[o + 7] << 16); if (x >= 20000 || y >= 20000 || !/^\d{1,5}$|^\d{1,3}-\d\d$/.test(text)) assert.fail(f + ' ' + o + ' ' + text); }
  }
  assert.ok(all > 100000);
});
