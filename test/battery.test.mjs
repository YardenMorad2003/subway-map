// No road runs through the Battery: the tunnel to Brooklyn and the underpass of the FDR Drive lie below the park (tools/streets/tunnels.py, buried() in site/js/street-shapes.js).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { buried, streets } from '../site/js/street-shapes.js';
import { unzip } from '../site/js/shapes.js';

const read = f => JSON.parse(fs.readFileSync(new URL('../site/data/' + f, import.meta.url)));
test('the outline holds the castle and the memorial, but not the streets around the park', () => {
  for (const [x, y] of [[-5640, -2947], [-5550, -3120], [-5500, -2900]]) assert.ok(buried(x, y), `${x}, ${y}`);
  for (const [x, y] of [[-5580, -2795], [-5428, -2900], [-5400, -3150], [-5450, -3195]]) assert.ok(!buried(x, y), `${x}, ${y}`);
});
test('no paint and no lane in the park', async () => {
  const v = streets(await unzip(read('g/-1_-1.json')['-3_-2']), { at: [-6000, -4000] }); let seen = 0;
  for (const w of v.ways) for (let i = 0; i < w.p.length; i += 2) { seen++; assert.ok(!buried(w.p[i] - 6000, w.p[i + 1] - 4000), 'a lane in the park'); }
  assert.ok(seen > 100); for (let i = 0; i < v.place.length; i += 4) if (buried(v.place[i] - 6000, v.place[i + 1] - 4000)) assert.fail('paint in the park');
});
