// The small pictures of the surroundings that glass mirrors (js/mirror.js, around() in js/light.js): the sides must lie where the shader looks for them, and one set must melt into the next without a jump.
import test from 'node:test'; import assert from 'node:assert/strict'; import { register } from 'node:module';
const root = new URL('../site/', import.meta.url); register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) { return s === 'three' ? { url: '${root}vendor/three.module.js', shortCircuit: true } : n(s, c); }`));
const THREE = await import('../site/vendor/three.module.js'), { Mirror, SIDES } = await import('../site/js/mirror.js'), { OPEN, light } = await import('../site/js/light.js');
const make = () => { const m = new Mirror({ getContext: () => ({ getExtension: () => ({}) }), domElement: { addEventListener() {} } }); m.steps = 0; m.start = () => { m.target = {}; m.uniforms = { uSunLight: { value: new THREE.Color() }, uSkyLight: { value: new THREE.Color() }, uBox: { value: new THREE.Vector3() } }; }; m.early = () => true; m.draw = () => { m.steps++; }; return m; };
const city = { near: { children: [] }, icons: { children: [] }, skyline: { children: [] }, trees: { cells: new Map() } }, white = new THREE.Color(1, 1, 1);
const run = (m, camera, ms, off = false, force = false) => m.update(city, { box: [0, 0, 0, 1000] }, camera, 500, 1, white, white, ms, .0167, force, off, false), weights = () => [light.uRoundAt.value[3], light.uRoundAt.value[7]];

test('each side lies where the shader looks for it', () => {
  const a = OPEN.indexOf('vec3 a = abs(q);'), b = OPEN.indexOf('float rim', a); assert.ok(a > 0 && b > a); assert.ok(!OPEN.includes('fwidth'));   // light.js gives that word another meaning, with a value that is only known further down
 
  const look = new Function('q', 'V', 'let a = V(Math.abs(q.x), Math.abs(q.y), Math.abs(q.z)), v, m, f;' + OPEN.slice(a, b).replace('vec3 a = abs(q); vec2 v; float m, f;', '').replaceAll('vec2(', 'V(') + 'return [f, v.x / m * .5 + .5, v.y / m * .5 + .5];'), V = (x, y, z) => ({ x, y, z }), m = make(), eye = m.eye;
  SIDES.forEach((side, k) => {
    m.turn(k, new THREE.Vector3(3 + k * 50, 40, -7));   // from a new place each time: a side must not be turned by the place before
    for (const [s, t] of [[0, 0], [.7, .2], [-.4, .8], [.1, -.9]]) { const p = new THREE.Vector3(s, t, .5).unproject(eye), q = p.clone().sub(eye.position), got = look(q, V); assert.equal(got[0], k); assert.ok(Math.abs(got[1] - s / 2 - .5) < 1e-3 && Math.abs(got[2] - t / 2 - .5) < 1e-3, `side ${k}: ${got} for ${s}, ${t}`); }
  });
});
test('flying: one light step a picture, and the glass changes little by little', () => {
  const m = make(), camera = { position: new THREE.Vector3(0, 400, 0) }; let ms = 0, before = null, places = new Set();
  for (let i = 0; i < 600; i++) {
    camera.position.x += 3; const n = m.steps; run(m, camera, ms += 16.7); assert.ok(m.steps - n <= 1); const now = weights(), sum = now[0] + now[1]; assert.ok(sum >= 0 && sum <= 1.0001);
    if (before) assert.ok(Math.abs(now[0] - before[0]) < .12 && Math.abs(now[1] - before[1]) < .12, `jump at picture ${i}: ${before} to ${now}`); before = now; places.add(m.at.x);
  }
  assert.ok(places.size > 8); assert.ok(Math.abs(weights()[0] + weights()[1] - 1) < 1e-4);
});
test('at rest nothing is drawn, and a slow computer gives it up', () => {
  const m = make(), camera = { position: new THREE.Vector3(0, 400, 0) }; let ms = 0; run(m, camera, ms, false, true); assert.equal(m.steps, 12); for (let i = 0; i < 400; i++) run(m, camera, ms += 16.7); assert.equal(m.steps, 12); assert.ok(weights()[0] + weights()[1] > .999);
  for (let i = 0; i < 60; i++) run(m, camera, ms += 16.7, true); assert.equal(weights()[0] + weights()[1], 0); assert.equal(m.steps, 12);
});
test('its drawing programs say every value only once', () => {
  const seen = [], props = new Map(), get = o => { if (!props.has(o)) props.set(o, {}); return props.get(o); }, m = new Mirror({ getContext: () => ({ getExtension: () => ({}) }), domElement: { addEventListener() {} }, initRenderTarget() {}, properties: { get }, getRenderTarget: () => null, setRenderTarget() {}, compile() {} });
  try { m.start({ earth: { sky: { material: { uniforms: {} } }, uniforms: {} }, styles: {}, trees: {} }, { high: {} }); } catch (e) { if (!m.leaves) throw e; }   // what comes after the last program needs a real graphics card
  for (const s of [m.houses, m.back.material, m.leaves]) for (const k of ['vertexShader', 'fragmentShader']) {
    const text = s[k].replace(/\/\*[^]*?\*\//g, '').replace(/\/\/[^\n]*/g, ''), names = [...text.matchAll(/\buniform\s+(?:(?:low|medium|high)p\s+)?\w+\s+([^;]+);/g)].flatMap(a => a[1].split(',').map(n => n.trim().replace(/\[.*/, ''))); assert.deepEqual(names.filter((n, i) => names.indexOf(n) !== i), [], k); seen.push(names.length);
  }
  assert.ok(seen.length === 6 && seen[1] > 10 && seen[3] > 10 && seen[5] > 10);
});
