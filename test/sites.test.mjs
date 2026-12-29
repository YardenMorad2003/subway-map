// Building sites: the list is from the city's footprints, the tool and the drawing keep to their rules.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';

const root = new URL('..', import.meta.url).pathname, list = JSON.parse(readFileSync(root + 'tools/sites/list.json', 'utf8'));

test('the list of sites names its source and holds only places in the city, 12 m and higher', () => {
  assert.match(list.source, /5zhs-2jue/); assert.ok(list.list.length > 200);
  for (const [lat, lon, high, year] of list.list) { assert.ok(lat > 40.45 && lat < 40.95 && lon > -74.3 && lon < -73.65, `${lat}, ${lon}`); assert.ok(high >= 12 && high < 500); assert.ok(year === 0 || year >= 1800); }
});

test('the drawing says what is made up, waits for its file and stands with its house on hills', () => {
  const js = readFileSync(root + 'site/js/sites.js', 'utf8'), tool = readFileSync(root + 'tools/sites/build.py', 'utf8');
  assert.match(js, /Made up/); assert.match(tool, /Made up/); assert.match(js, /LETTERED/); assert.match(js, /r\.ok \? r\.json\(\) : null/);
  assert.match(readFileSync(root + 'site/js/city.js', 'utf8'), /new Sites\(/);
});

test('a built list, where there is one, has closed outlines and a mark for each wall', () => {
  const p = root + 'site/data/sites.json'; if (!existsSync(p)) return;
  for (const [x, y, high, crane, ring, street] of JSON.parse(readFileSync(p, 'utf8')).list) { assert.ok(ring.length >= 6 && ring.length % 2 === 0); assert.equal(street.length, ring.length / 2); assert.ok(high >= 12); assert.ok(crane === 0 || crane === 1); }
});
