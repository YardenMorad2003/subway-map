// The live railroads: feeds of December 30, 2026, 5:41 AM, matched to our tracks, and the helper's answer taken apart.
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs'; import { register } from 'node:module';
register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) { return s === 'three' ? { url: ${JSON.stringify(new URL('../site/vendor/three.module.js', import.meta.url).href)}, shortCircuit: true } : n(s, c); }`));
const [{ Network }, { Timetable }, { join, isRail }, { Live }, { decodeFeed }, { locate }] = await Promise.all(['network', 'timetable', 'rail', 'live', 'gtfsrt', 'motion'].map(m => import(`../site/js/${m}.js`)));
const json = n => JSON.parse(fs.readFileSync(new URL(`../site/data/${n}.json`, import.meta.url))), pb = f => new Uint8Array(fs.readFileSync(new URL(f, import.meta.url)));
const raw = json('network'), table = json('timetable'); join(raw, table, json('rail')); const net = new Network(raw), tt = new Timetable(table, net), lirr = pb('snap4_lirr.pb'), mnr = pb('snap4_mnr.pb'), now = decodeFeed(lirr).timestamp;
const pack = list => { const out = []; for (const b of list) { const n = b?.length || 0; out.push(n >>> 24, n >>> 16 & 255, n >>> 8 & 255, n & 255); if (b) for (const x of b) out.push(x); } return new Uint8Array(out); };
const answer = (rail, subway) => async url => { const body = url.endsWith('/rail') ? rail : subway; return body ? new Response(body) : new Response('', { status: 503 }); };

test('every trip of the LIRR and Metro-North finds its tracks, and the trains under way agree with the timetable', () => {
  const live = new Live(net, tt); live.rails.accept('LI', decodeFeed(lirr)); live.rails.accept('MN', decodeFeed(mnr));
  for (const [k, f] of live.rails.feeds) for (const t of f.dropped) assert.equal(t.stops.length < 3, true, `${k} ${t.id} has no place`);
  for (const k of ['LI', 'MN']) {
    const on = live.railRuns(now).filter(r => r.route.startsWith(k)), plan = tt.runs(now, now, true).filter(r => r.route.startsWith(k)); assert.ok(on.length > 25, `${k}: ${on.length}`);
    const known = on.filter(r => plan.some(q => q.pattern.stops[q.to] === r.pattern.stops[r.to] && Math.abs(q.arr[q.to] - r.arr[r.to]) < 900)); assert.ok(known.length >= on.length * .9, `${k}: ${known.length} of ${on.length} are in the timetable`);
    for (const r of on) { for (let j = r.from + 1; j <= r.to; j++) assert.ok(r.arr[j] > r.dep[j - 1] && r.dep[j] >= r.arr[j], `${r.key} runs backwards`); const { d } = locate(r, now); assert.ok(d >= 0 && d <= r.pattern.pos[r.to] + r.pattern.length); }
  }
});
test('through the helper: subway and railroads arrive, a missing or broken feed does not spoil the others', async () => {
  const live = new Live(net, tt); live.helper = 'https://helper.test'; const l = pb('snap3_gtfs-l.pb'); const asked = [];
  const get = answer(pack([lirr, null]), pack([null, l.slice(0, 500), null, null, null, null, l, null])); await live.refresh(u => { asked.push(u); return get(u); });
  assert.deepEqual(asked.sort(), ['https://helper.test/rail', 'https://helper.test/subway']); assert.deepEqual([...live.railroads(now)], ['LI']); assert.deepEqual([...live.feeds.keys()], ['-l']);
  const planned = tt.runs(now, now, true, live.railroads(now)); assert.ok(planned.some(r => r.route.startsWith('MN'))); assert.ok(!planned.some(r => r.route.startsWith('LI'))); assert.ok(planned.every(r => isRail(r.route)));
  assert.equal(live.railroads(now + 600).size, 0);   // old news: back to the timetable
});
test('without the helper the railroads never read from the MTA', async () => {
  const live = new Live(net, tt); live.helper = ''; const asked = []; await live.refresh(async u => { asked.push(u); return new Response('', { status: 503 }); }); assert.equal(asked.length, 8); assert.ok(asked.every(u => /nyct%2F/.test(u))); assert.equal(live.railroads(now).size, 0);
});
