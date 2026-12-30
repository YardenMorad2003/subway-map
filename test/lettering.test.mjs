// What is written on buildings (site/js/lettering.js, tools/signs/lettering.py): the table names a source for every wording, the two programs agree on the kinds, and the built file, where there is one, is sound.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const read = f => fs.readFileSync(new URL('../' + f, import.meta.url), 'utf8');

test('every wording on a building names where it was read', () => {
  const rows = read('tools/signs/lettering_rows.py').split('\n').filter(l => l.startsWith('    L('));
  assert.ok(rows.length >= 50, 'rows ' + rows.length);
  for (const r of rows) { assert.match(r, /'(carved|bronze|steel|gilt|neon|painted|roof|bulbs)', '(LP-\d{4}|https:\/\/[^']+)', ['"]/, r.slice(0, 80)); assert.ok(r.length > 150, 'the source\'s own words: ' + r.slice(0, 60)); }
});

test('the drawing code knows every kind of lettering the table uses', () => {
  const kinds = read('tools/signs/lettering.py').match(/STYLE = dict\(([^)]*)\)/)[1].split(',').length, drawn = read('site/js/lettering.js').match(/^  \{ face: /gm).length;
  assert.equal(kinds, drawn);
});

test('with hills a line of words stands at the level of its house', () => {
  assert.match(read('site/js/lettering.js'), /defines = \{ LETTERED: 1 \}/); assert.match(read('site/js/hills.js'), /#define LETTERED'\) \? 'words'/);
});

test('the built file of words on buildings is sound', () => {
  const f = new URL('../site/data/lettering.json', import.meta.url); if (!fs.existsSync(f)) return;   // made by tools/signs/lettering.py after the buildings are built
  const list = JSON.parse(fs.readFileSync(f, 'utf8')).list; assert.ok(list.length >= 50);
  for (const r of list) { assert.ok(r.length === 11 || r.length === 12 && /^[0-9a-f]{6}$/.test(r[11]) || r.length === 13 && /^([0-9a-f]{6})?$/.test(r[11]) && r[12] > 0 && r[12] < 30, r[10]); const [x, y, z, turn, wide, tall, kind, face, colour, night, text] = r; assert.ok(Math.abs(x) < 60000 && Math.abs(y) < 60000 && z > 0 && z < 450 && turn >= 0 && turn < 360 && wide > .5 && tall > .1 && tall < 13 && kind >= 0 && kind < 8 && face >= -1 && face < 7 && /^[0-9a-f]{6}$/.test(colour) && (night === 0 || night === 1) && text.length > 1, text); }
});

test('the signs on the tops of towers say what hangs there today, each with its source', () => {
  const rows = read('tools/signs/lettering_rows.py'), tool = read('tools/signs/lettering.py');
  for (const word of ["L('H&M', '4 Times Square'", "L('COMCAST', '30 Rockefeller Plaza'", "L('optimum', 'One Court Square'", "L('WELCOME', '30 Columbia Heights'", "L('EMPIRE', 'The Empire Hotel"]) assert.ok(rows.includes(word), word);
  assert.ok(!read('tools/icons/midtown_west.py').includes("'NYC'"), 'the made-up word is gone'); assert.match(tool, /row\.get\('roof'\)/); assert.match(read('site/js/lettering.js'), /if \(s\.legs && !this\.small\)/);
  for (const l of rows.split('\n').filter(l => /^    \*?\[?L\(/.test(l) && /'roof'/.test(l))) assert.match(l, /https:\/\/|LP-\d+/, l.slice(0, 60));
});
