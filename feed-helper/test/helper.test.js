// Runs the helper on this computer against a pretend MTA. Needs no internet.
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { unstable_dev } from 'wrangler';

const SITE = 'https://yardenmorad2003.github.io', calls = [], broken = new Set(['/f/nyct%2Fgtfs-g']); let helper, source;
const ask = (path = '/subway', origin = SITE) => helper.fetch(path, { headers: origin ? { Origin: origin } : {} });
const open = async r => { const b = new Uint8Array(await r.arrayBuffer()), v = new DataView(b.buffer), out = []; for (let at = 0; at < b.length;) { const n = v.getUint32(at); out.push(new TextDecoder().decode(b.subarray(at + 4, at + 4 + n))); at += 4 + n; } return out; };

before(async () => {
  source = createServer((q, s) => { calls.push(q.url); s.writeHead(broken.has(q.url) ? 500 : 200); s.end('feed ' + q.url.split('%2F')[1]); }); await new Promise(r => source.listen(0, '127.0.0.1', r));
  helper = await unstable_dev('src/index.js', { config: 'wrangler.jsonc', vars: { SOURCE: `http://127.0.0.1:${source.address().port}/f`, SITES: SITE }, experimental: { disableExperimentalWarning: true } });
});
after(async () => { await helper?.stop(); source.close(); });

test('other sites and other paths are turned away without asking the MTA', async () => {
  assert.equal((await ask('/subway', 'https://example.com')).status, 403); assert.equal((await ask('/subway', null)).status, 403); assert.equal((await ask('/planes')).status, 404); assert.equal((await ask('/', null)).status, 200); assert.equal(calls.length, 0);
});
test('fifty visitors at once cost one question for each feed, and a broken feed does not hold up the others', async () => {
  const all = await Promise.all(Array.from({ length: 50 }, () => ask())); assert.ok(all.every(r => r.status === 200)); assert.equal(calls.length, 8); assert.equal(all[0].headers.get('access-control-allow-origin'), SITE);
  assert.deepEqual(await open(all[0]), ['feed gtfs', 'feed gtfs-ace', 'feed gtfs-bdfm', '', 'feed gtfs-jz', 'feed gtfs-nqrw', 'feed gtfs-l', 'feed gtfs-si']);
  assert.deepEqual(await open(await ask('/rail')), ['feed gtfs-lirr', 'feed gtfs-mnr']); assert.equal(calls.length, 10);
});
test('asked again after 15 seconds, but the broken one is left alone for a minute', async () => { await new Promise(r => setTimeout(r, 15_200)); calls.length = 0; assert.equal((await ask()).status, 200); assert.equal(calls.length, 7); });
