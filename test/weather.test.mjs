// The weather, the tide and closed streets, read from answers as the services gave them on 30 December 2026.
import test from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';
const root = new URL('../site/', import.meta.url); register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) { return s === 'three' ? { url: '${root}vendor/three.module.js', shortCircuit: true } : n(s, c); }`));
globalThis.matchMedia ||= () => ({ matches: false, addEventListener() {} }); globalThis.innerWidth ||= 1200; globalThis.document ||= { createElementNS: () => ({ getContext: () => null, style: {} }), createElement: () => ({ getContext: () => null, style: {} }) };
const { TRIALS, Weather, degrees, read, words } = await import('../site/js/weather.js'), { blocks, today, why } = await import('../site/js/closures.js'), { Tide } = await import('../site/js/tide.js');
const obs = (at, o = {}) => ({ properties: { timestamp: at, temperature: { value: .6 }, visibility: { value: 4020 }, windSpeed: { value: 0 }, windDirection: { value: 0 }, precipitationLastHour: { value: 1.8 }, textDescription: 'Light Snow and Fog/Mist', presentWeather: [{ intensity: 'light', weather: 'snow' }, { intensity: null, weather: 'fog_mist' }], cloudLayers: [{ base: { value: 180 }, amount: 'BKN' }, { base: { value: 300 }, amount: 'OVC' }], ...o } }), now = Date.parse('2026-12-30T10:00:00Z') / 1000;

test('light snow under a closed sky', () => {
  const w = read([obs('2026-12-30T09:39:00Z'), obs('2026-12-30T08:51:00Z')], 0, now); assert.equal(w.cloud, 1); assert.equal(w.rain, 0); assert.equal(w.snow, .35); assert.equal(w.sight, 4020); assert.ok(w.white > .1 && w.white < .46); assert.equal(words(w), 'Light snow and fog'); assert.equal(degrees(w), '33°');
});
test('rain that stopped leaves wet streets for a while, and old or empty reports count for nothing', () => {
  const dry = { textDescription: 'Clear', presentWeather: [], cloudLayers: [{ base: { value: null }, amount: 'CLR' }], precipitationLastHour: { value: null }, visibility: { value: 16090 } }, rain = { presentWeather: [{ intensity: 'heavy', weather: 'rain' }], temperature: { value: 9 } };
  const w = read([obs('2026-12-30T09:51:00Z', { ...dry, temperature: { value: 9 } }), obs('2026-12-30T08:51:00Z', rain)], null, now); assert.equal(w.rain, 0); assert.equal(w.cloud, 0); assert.ok(w.wet > .4 && w.wet < .6); assert.equal(w.white, 0);
  assert.equal(read([obs('2026-12-30T03:51:00Z')], 0, now), null); assert.equal(read([], 0, now), null); assert.equal(read(undefined, null, now), null);
  assert.equal(read([obs('2026-12-30T09:55:00Z', { temperature: { value: null } }), obs('2026-12-30T09:39:00Z')], 0, now).temp, .6);
  for (const v of Object.values(read([obs('2026-12-30T09:51:00Z', { visibility: null, windSpeed: { value: null }, cloudLayers: null, presentWeather: null })], null, now))) assert.ok(!Number.isNaN(v));
});
test('no weather in a replayed moment or in the week simulation, and a clear end when it is switched off', () => {
  const p = q => new URLSearchParams(q); assert.equal(new Weather(p('at=1')).goal(true), null); assert.equal(new Weather(p('at=1&weather=rain')).goal(true), TRIALS.rain);
  const w = new Weather(p('weather=storm')); assert.equal(w.goal(false), null); w.step(0, true, true); assert.equal(w.share, 1); assert.equal(w.deck, 1); w.on = false; for (let i = 0; i < 900; i++) w.step(.03, true); assert.equal(w.share, 0); assert.equal(w.deck, 0);
  const m = { up: .5 }; assert.equal(w.tint(m), m);
});
test('snow depth and reports are asked for once each, and a service that is down does no harm', async () => {
  const asked = [], w = new Weather(new URLSearchParams()); await w.refresh(async u => { asked.push(u); return { ok: true, json: async () => u.includes('acis') ? { data: [['2026-12-29', '3'], ['2026-12-30', 'M']] } : { features: [obs(new Date(Date.now() - 6e5).toISOString())] } }; });
  assert.equal(asked.length, 2); assert.equal(w.found.inches, 3); assert.ok(w.found.white > .9); const x = new Weather(new URLSearchParams()); await x.refresh(async () => { throw new Error('down'); }); assert.equal(x.found, null); assert.equal(x.goal(true), null);
});
test('several permits for one block are one block, in plain words', () => {
  const row = (o = {}) => ({ the_geom: { type: 'MultiLineString', coordinates: [[[-74.1997, 40.5185], [-74.2003, 40.5185]]] }, segmentid: '1087', onstreetname: 'WEST   42 STREET', fromstreetname: 'DEAD END', tostreetname: 'AVENUE OF THE AMERICAS', work_start_date: '2026-10-27T00:00:00.000', work_end_date: '2027-01-01T00:00:00.000', purpose: 'INSTALLATION OF POLES', ...o });
  const b = blocks([row(), row({ purpose: 'REPAIR GAS', work_end_date: '2027-02-01T00:00:00.000' }), row({ segmentid: '2', work_end_date: '2026-12-29T00:00:00.000' }), row({ segmentid: '3', the_geom: undefined })], '2026-12-30');
  assert.equal(b.length, 1); assert.deepEqual([b[0].name, b[0].between[1], b[0].until], ['West 42nd Street', 'Avenue of the Americas', '2027-02-01']); assert.deepEqual(b[0].why, ['Putting up or taking down poles', 'Gas line work']); assert.equal(why('SOMETHING NEW'), 'Construction work'); assert.equal(today(Date.parse('2026-12-30T03:00:00Z') / 1000), '2026-12-29');
});
test('the tide and its next turns', async () => {
  const t = new Tide(); await t.refresh(now, async u => ({ ok: true, json: async () => u.includes('hilo') ? { predictions: [{ t: '2026-12-30 06:11', v: '0.621', type: 'H' }, { t: '2026-12-30 12:22', v: '-0.686', type: 'L' }, { t: '2026-12-30 18:24', v: '0.529', type: 'H' }] } : { data: [{ t: '2026-12-30 09:54', v: '-0.103' }] } }));
  assert.equal(t.level.feet.toFixed(1), '-0.3'); assert.deepEqual(t.turns(now).map(p => p.high), [false, true]);
});
