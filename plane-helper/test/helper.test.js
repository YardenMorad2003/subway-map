// Runs the helper on this computer against a pretend plane source. Needs no key and no internet.
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { unstable_dev } from 'wrangler';

const SITE = 'https://yardenmorad2003.github.io', calls = []; let helper, source, answer = 200;
const sample = { now: 1, count: 7, ac: [
  { hex: 'aa7f01', flight: 'UAL1826 ', t: 'B39M', alt_baro: 16275, alt_geom: 16325, baro_rate: 3264, gs: 318.2, track: 283.8, lat: 40.85, lon: -74.79, seen_pos: .4, dbFlags: 0, route: { from_iata: 'EWR', to_iata: 'DEN' } },
  { hex: 'a41e90', flight: 'JBU1 ', t: 'A320', alt_baro: 'ground', lat: 40.64, lon: -73.78 },
  { hex: 'ae0001', lat: 40.7, lon: -74, dbFlags: 1 }, { hex: 'a00004', lat: 40.7, lon: -74, dbFlags: 4 }, { hex: 'a00008', lat: 40.7, lon: -74, dbFlags: 8 },
  { hex: 'a0c1c1', lat: 40.64, lon: -73.78, alt_baro: 'ground', category: 'C2' }, { hex: 'a00000', flight: 'NOPLACE' }] };
const ask = (origin = SITE, path = '/planes') => helper.fetch(path, { headers: origin ? { Origin: origin } : {} });

before(async () => {
  source = createServer((q, s) => { calls.push({ url: q.url, key: q.headers['x-api-key'] }); s.writeHead(answer, { 'Content-Type': 'application/json' }); s.end(JSON.stringify(answer === 200 ? sample : { error: 'no' })); });
  await new Promise(r => source.listen(0, '127.0.0.1', r));
  helper = await unstable_dev('src/index.js', { config: 'wrangler.jsonc', vars: { SOURCE: `http://127.0.0.1:${source.address().port}/v2`, SITES: SITE, PLANES_KEY: 'pretend-key' }, experimental: { disableExperimentalWarning: true } });
});
after(async () => { await helper?.stop(); source.close(); });

test('other sites and other paths are turned away without asking the source', async () => {
  assert.equal((await ask('https://example.com')).status, 403); assert.equal((await ask(null)).status, 403); assert.equal((await ask(SITE, '/')).status, 404);
  assert.equal(calls.length, 0);
});
test('fifty visitors at once cost one request, and the key stays inside', async () => {
  const all = await Promise.all(Array.from({ length: 50 }, () => ask())); assert.ok(all.every(r => r.status === 200));
  assert.equal(calls.length, 1); assert.equal(calls[0].key, 'pretend-key'); assert.match(calls[0].url, /^\/v2\/lat\/40\.72\/lon\/-73\.98\/dist\/90\?with=route$/);
  assert.equal(all[0].headers.get('access-control-allow-origin'), SITE); assert.ok(!(await all[0].text()).includes('pretend-key'));
});
test('only drawable planes that did not ask for privacy are passed on', async () => {
  const { planes, credit } = await (await ask()).json(); assert.deepEqual(planes.map(p => p.id), ['aa7f01', 'a41e90']);
  assert.deepEqual([planes[0].flight, planes[0].feet, planes[0].real, planes[0].from, planes[0].to], ['UAL1826', 16275, 16430, 'EWR', 'DEN']); assert.equal(planes[1].ground, true); assert.equal(planes[1].feet, 0); assert.match(credit, /FlyItalyADSB/);
});
test('the source is asked again after 10 seconds, and after an error it is left alone', async () => {
  await new Promise(r => setTimeout(r, 10_200)); answer = 429; assert.equal((await ask()).status, 200); assert.equal(calls.length, 2);   // still the last good answer
  await new Promise(r => setTimeout(r, 10_200)); await ask(); assert.equal(calls.length, 2);
});
