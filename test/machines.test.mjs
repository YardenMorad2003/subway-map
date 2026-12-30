// The city's own list of cooling machines is on the roofs (tools/shapes/machines.py). If this fails, on_roofs.py or another tool wrote d/ or tops.json anew: run `python3 tools/shapes/machines.py site/data`.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'fs';
import { read, readTops, unzip } from '../site/js/shapes.js';

const json = f => JSON.parse(fs.readFileSync(new URL('../site/data/' + f, import.meta.url)));

test('machines of the city\'s list are marked by an odd angle, on plain and on drawn buildings', async () => {
  const tops = json('tops.json'); let cool = 0, boxes = 0; for (const v of Object.values(tops)) for (const t of readTops(await unzip(v))) if (t[4]) { boxes++; cool += t[8]; }
  assert.ok(cool > 8000 && cool < boxes * .3, `${cool} of ${boxes}`);
  let more = 0, all = 0; for (const f of ['-1_-1', '0_0', '0_-1']) for (const v of Object.values(json(`d/${f}.json`))) { const d = read(await unzip(v)); d.d.forEach((w, t) => { if (w) { all++; more += d.turn[t] & 1; } }); }
  assert.ok(more > 8000 && more < all * .4, `${more} of ${all}`);
});
