// Names over the doors of public buildings (site/js/public.js, tools/signs/public.py): the list names its source and holds only kinds the programs know, and the built file, where there is one, is sound.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const read = f => fs.readFileSync(new URL('../' + f, import.meta.url), 'utf8');

test('the list of public buildings names its source and holds only known kinds', () => {
  const v = JSON.parse(read('tools/signs/public_list.json')), kinds = read('tools/signs/public.py').match(/^KINDS = \[([^\]]*)\]/m)[1].split(',').length;
  assert.match(v.source, /Facilities Database/); assert.ok(v.list.length > 1500);
  for (const [name, kind, lat, lon] of v.list) assert.ok(name.length > 2 && kind >= 0 && kind < kinds && lat > 40.4 && lat < 41 && lon > -74.3 && lon < -73.6, name);
});

test('the drawing code knows every kind of public building', () => {
  const kinds = read('tools/signs/public.py').match(/^KINDS = \[([^\]]*)\]/m)[1].split(',').length, drawn = read('site/js/public.js').match(/^  \{ face: /gm).length;
  assert.equal(kinds, drawn); assert.match(read('site/js/city.js'), /new Public\(this\.base, this\.signs, this\.lettering, small, /);
});

test('the built file of names of public buildings is sound', () => {
  const f = new URL('../site/data/public.json', import.meta.url); if (!fs.existsSync(f)) return;   // made by tools/signs/public.py after the buildings are built
  const list = JSON.parse(fs.readFileSync(f, 'utf8')).list; assert.ok(list.length >= 300);
  for (const r of list) { const [x, y, z, turn, room, kind, text, sub] = r; assert.ok(r.length >= 7 && r.length <= 8 && Math.abs(x) < 60000 && Math.abs(y) < 60000 && z > 2 && z < 8 && turn >= 0 && turn < 360 && room > 2 && kind >= 0 && kind < 7 && text.length > 2 && text === text.toUpperCase() && (sub === undefined || sub.length > 5), JSON.stringify(r)); }
});
