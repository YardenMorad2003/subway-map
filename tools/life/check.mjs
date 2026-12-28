// Runs the people and cars of site/js/life-moves.js on real streets without a screen and looks for trouble: cars that overlap or run a red light, traffic that jams, people out in the road, jumps.
//   node tools/life/check.mjs [x y [hour [minutes]]]      a place on the map in metres; without one, six places
import fs from 'node:fs'; import { register } from 'node:module';
const root = new URL('../../site/', import.meta.url); register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) { return s === 'three' ? { url: '${root}vendor/three.module.js', shortCircuit: true } : n(s, c); }`));
const { streets } = await import(root + 'js/street-shapes.js'), { unzip } = await import(root + 'js/shapes.js'), { Things } = await import(root + 'js/things.js'), { BIKE, Moves, STEP } = await import(root + 'js/life-moves.js');
const packed = async (d, i, j) => { const f = new URL(`data/${d}/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`, root); if (!fs.existsSync(f)) return null; const t = JSON.parse(fs.readFileSync(f))[`${i}_${j}`]; return t && unzip(t); };
async function world(x, y) {
  const lanes = { cells: new Map() }, things = { cells: new Map() }, reach = 600;
  for (let i = Math.floor((x - reach) / 2000); i <= Math.floor((x + reach) / 2000); i++) for (let j = Math.floor((y - reach) / 2000); j <= Math.floor((y + reach) / 2000); j++) {
    const g = await packed('g', i, j), o = await packed('o', i, j); let along = []; if (g) { const v = streets(g); lanes.cells.set(i + '_' + j, { ways: v.ways }); along = v.along; }
    if (o) { const c = { i, j, n: 0 }; Things.prototype.fill.call({ unlight() {}, was: {}, glow: { attributes: { position: null } }, lights: { add() {}, remove() {} }, gleam: null, unlight() {} }, c, o, along); things.cells.set(i + '_' + j, c); }
  } return [lanes, things];
}
const PLACES = { 'Madison Square': [-3285, 1385, 14], 'Grand Central': [-2301, 2524, 17], 'West Village': [-4620, 350, 12], 'Park Slope': [-2600, -6350, 10], Astoria: [2600, 3900, 18], 'Downtown Brooklyn, night': [-3300, -4200, 23] }, own = process.argv.slice(2).map(Number), list = own.length ? { here: [own[0], own[1], own[2] ?? 14] } : PLACES;
for (const [name, [x, y, hour]] of Object.entries(list)) {
  const m = new Moves(...await world(x, y), false), steps = (own[3] || 5) * 60 / STEP; let t0 = 0, cars = 0, moving = 0, folk = 0, hits = 0, red = 0, jump = 0, jumpP = 0, road = 0, gone = 0, stuck = 0, walked = 0; const held = new Map(), seen = new Set(), where = [], bad = [];
  m.clock = 1000; for (let n = 0; n < steps; n++) {
    m.clock += STEP; const was = new Map(m.cars.map(v => [v, v.l])), before = performance.now(); m.step(x, y, 2, hour); if (n) t0 += performance.now() - before; cars += m.cars.length; folk += m.folk.length;
    for (const v of m.cars) {
      if (v.v > .5) moving++; const h = v.h; if (Math.hypot(h[3][0] - h[2][0], h[3][1] - h[2][1]) > 9) { jump++; bad.push(['jump', v.kind, v.x, v.y]); } if (was.get(v) && was.get(v) !== v.l && v.l.curve) { const s = m.since(v.l.from.to); if (s !== null && s > 31.6) red++; }
      const s = v.v < .2 ? (held.get(v) || 0) + STEP : 0; held.set(v, s); if (s > 100) stuck++; if (s === 100) bad.push(['stuck', v.kind, v.x, v.y, v.l.curve ? 'crossing' : 'lane', v.l.len - v.s, !!v.next]); if (v.lost > 2.5 && !seen.has(v)) { seen.add(v); gone++; }
    }
    if (n % 4 === 0) for (let a = 0; a < m.cars.length; a++) for (let b = a + 1; b < m.cars.length; b++) {   // two circles for each car
      const p = m.cars[a], q = m.cars[b]; if (Math.abs(p.x - q.x) + Math.abs(p.y - q.y) > 16 || p.kind === BIKE || q.kind === BIKE) continue; let near = 9; for (const i of [-.33, 0, .33]) for (const j of [-.33, 0, .33]) near = Math.min(near, Math.hypot(p.x + Math.cos(p.turn) * p.long * i - q.x - Math.cos(q.turn) * q.long * j, p.y + Math.sin(p.turn) * p.long * i - q.y - Math.sin(q.turn) * q.long * j)); if (near < 1.7) { hits++; if (hits % 40 === 1) bad.push(['hit', p.kind, q.kind, p.x, p.y, !!p.l.curve, !!q.l.curve, p.l === q.l]); }
    }
    for (const p of m.folk) { const h = p.h; walked += Math.hypot(h[3][0] - h[2][0], h[3][1] - h[2][1]); if (Math.hypot(h[3][0] - h[2][0], h[3][1] - h[2][1]) > 1.8) { jumpP++; if (jumpP % 50 === 1) bad.push(['person jumps', p.mode, p.x, p.y, Math.hypot(h[3][0] - h[2][0], h[3][1] - h[2][1])]); } }
  }
  console.log(`${name}: ${(cars / steps).toFixed(0)} cars, ${(moving / cars * 100).toFixed(0)}% moving, ${(folk / steps).toFixed(0)} people; ${(t0 / steps).toFixed(2)} ms a step; overlaps ${hits}, red lights run ${red}, jumps ${jump} and ${jumpP}, dead ends ${gone}, waited over 100 s ${[...held.values()].filter(v => v > 100).length}`); for (const b of bad.slice(0, +process.env.SHOW || 0)) console.log('  ', b.map(v => typeof v === 'number' ? +v.toFixed(1) : v).join(' '));
}
