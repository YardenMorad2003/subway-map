// The raised highways around the city, see tools/bridges/beyond.mjs.
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs'; import { register } from 'node:module';
const root = new URL('../site/', import.meta.url); register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) { return s === 'three' ? { url: '${root}vendor/three.module.js', shortCircuit: true } : n(s, c); }`));
const { great, plan, raised, TILE } = await import(root + 'js/bridge-shapes.js'), { unzip } = await import(root + 'js/shapes.js'), { outside } = await import(root + 'js/suburb-trees.js'), file = JSON.parse(fs.readFileSync(new URL('data/raised.json', root)));

test('every square of raised highways builds, with cars above the ground and outside the city', async () => {
  let cars = 0, most = 0, inside = 0; for (const [key, raw] of Object.entries(file.tiles)) {
    const g = raised(await unzip(raw), false, key, file.tones[key], file.steel.includes(key)), [i, j] = key.split('_').map(Number); assert.ok(g.index.length, key); assert.ok(g.position.every(Number.isFinite), key); most = Math.max(most, g.index.length / 3);
    for (const { path } of g.traffic) for (let k = 0; k < path.length; k += 3) { cars++; if (!outside(i * TILE + path[k], j * TILE + path[k + 1])) inside++; assert.ok(path[k + 2] >= 0 && path[k + 2] < 60, `${path[k + 2]} m high: ${key}`); if (k) assert.ok(Math.abs(path[k + 2] - path[k - 1]) <= .08 * Math.hypot(path[k] - path[k - 3], path[k + 1] - path[k - 2]) + .3, `too steep: ${key}`); }
  } assert.ok(cars > 3000); assert.ok(inside < 5, `${inside} places in the city, whose bridges are in bridges.json`); assert.ok(most < 40000, `${most} triangles in a square`);
});
test('the great bridges among them build', () => { const p = plan(file); assert.equal(p.great.length, file.great.length); file.great.forEach((b, k) => { const g = great(file, k, null, false); assert.ok(g.index.length > 300, b.name); assert.equal(b.high.length, (b.s[1] - b.s[0]) / 20 + 1); }); });

test('streets cross the water outside the city on strips of land', () => {
  const { land, parks } = JSON.parse(fs.readFileSync(new URL('data/crossings.json', root))); assert.ok(land.length > 500); assert.deepEqual(parks, []); let city = 0;
  for (const [r] of land) { let x = 0, y = 0, area = 0; const p = []; for (let i = 0; i < r.length; i += 2) p.push([x += r[i], y += r[i + 1]]); p.forEach(([a, b], i) => { const [c, d] = p[(i + 1) % p.length]; area += (a * d - c * b) / 200; }); assert.ok(p.length > 2 && Math.abs(area) > 10, `an empty strip at ${p[0]}`); if (!outside(p[0][0] / 10, p[0][1] / 10)) city += Math.abs(area); }
  assert.ok(city < 40000, `${city} square metres inside the city, where only freight railways need them`);
});

test('cars on the city\'s highways and bridges follow the traffic counts', async () => {
  const { Flow } = await import(root + 'js/bridge-traffic.js'), f = {}, near = []; Flow.prototype.learn.call(f, JSON.parse(fs.readFileSync(new URL('data/flows.json', root)))); let known = 0, all = 0;
  for (const [key, roads] of Object.entries(JSON.parse(fs.readFileSync(new URL('data/highways.json', root))))) { const [i, j] = key.split('_').map(Number); for (const [lanes, , ...p] of roads) { let x = 0, y = 0; const path = []; for (let k = 0; k < p.length; k += 2) path.push((x += p[k]) / 10, (y += p[k + 1]) / 10, 0); if (path.length < 6 || outside(i * 2000 + path[0], j * 2000 + path[1])) continue; const v = Flow.prototype.load.call(f, { x: i * 2000, y: j * 2000 }, { lanes, way: 1, path }, 1); all++; if (v) { known++; near.push(v); } } }
  assert.ok(known > all * .75, `${known} of ${all} roads`); for (const [gap, pace] of near) assert.ok(gap >= 10.5 && pace > 3 && pace < 30, `a car every ${gap} m at ${pace} m a second`);
});
