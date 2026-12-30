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
  for (const r of list) { const [x, y, z, turn, room, kind, text, sub] = r; assert.ok(r.length >= 7 && r.length <= 8 && Math.abs(x) < 60000 && Math.abs(y) < 60000 && z > 2 && z < 8 && turn >= 0 && turn < 360 && room > 2 && kind >= 0 && kind < 11 && text.length > 2 && text === text.toUpperCase() && (sub === undefined || sub.length > 1), JSON.stringify(r)); }
});

test('the list of theatres holds names and places only, and each is looked up, not typed in', () => {
  const tool = read('tools/signs/stages.py'), v = JSON.parse(read('tools/signs/stage_list.json'));
  assert.match(tool, /geosearch\.planninglabs\.nyc/); assert.match(tool, /64uk-42ks/); assert.match(v.source, /made up/i); assert.ok(v.list.length >= 40 && v.list.length < 200);
  const seen = new Set();
  for (const [name, kind, lat, lon, boro, bin_, faces] of v.list) { assert.ok(kind === 9 && name === name.toUpperCase() && name.length > 3 && name.length < 30 && lat > 40.4 && lat < 41 && lon > -74.3 && lon < -73.6 && faces >= -1 && faces < 360 && !seen.has(name), name); seen.add(name); }
  assert.match(read('tools/signs/public.py'), /stage_list\.json/); assert.match(read('site/js/public.js'), /s\.kind === 9/);
});

test('names of apartment houses are picked from building names, and addresses, made-up names and other uses are not', async () => {
  const tool = read('tools/signs/public.py'); assert.match(tool, /^def home\(name\):/m); assert.match(tool, /'stage', 'home'\]/);
  assert.match(tool, /NOT_HOME = re\.compile\(r"Hotel\|/); assert.match(tool, /\(House\|Building\|Office building\|Tower\|Block\|Hall\|Loft\)s\? \(of\|near\|on\|at\) /); assert.match(read('site/js/public.js'), /s\.kind !== 10/); assert.match(read('site/js/public.js'), /if \(this\.small\) list = list\.filter\(r => r\[5\] < 9\);/);
});
