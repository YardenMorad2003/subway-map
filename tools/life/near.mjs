import fs from 'node:fs'; import { register } from 'node:module';
const root = new URL('../../site/', import.meta.url); register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) { return s === 'three' ? { url: '${root}vendor/three.module.js', shortCircuit: true } : n(s, c); }`));
const { streets } = await import(root + 'js/street-shapes.js'), { unzip } = await import(root + 'js/shapes.js'), { Things } = await import(root + 'js/things.js'), { BIKE, BUS, Moves, STEP, drive } = await import(root + 'js/life-moves.js');
const late = JSON.parse(fs.readFileSync(new URL('data/drives.json', root)));   // the streets that drives.mjs gave lanes
const { Rules } = await import(root + 'js/rules.js'), file = new URL('data/rules.json', root), rules = fs.existsSync(file) && process.env.RULES !== '0' ? new Rules(JSON.parse(fs.readFileSync(file)), unzip) : null;   // speed limits, truck routes, cabs, walkers and open streets; RULES=0 leaves them out, DAY=704 sets the day (July 4)
if (rules) { rules.day = +process.env.DAY || 1015; for (const k of Object.keys(rules.raw.blocks)) rules.square(k); await Promise.all([...rules.squares.values()]); }
const packed = async (d, i, j) => { const f = new URL(`data/${d}/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`, root); if (!fs.existsSync(f)) return null; const t = JSON.parse(fs.readFileSync(f))[`${i}_${j}`]; return t && unzip(t); };
async function world(x, y) {
  const lanes = { cells: new Map(), stops: late.stops, counts: late.cars }, things = { cells: new Map() }, reach = 600;
  for (let i = Math.floor((x - reach) / 2000); i <= Math.floor((x + reach) / 2000); i++) for (let j = Math.floor((y - reach) / 2000); j <= Math.floor((y + reach) / 2000); j++) {
    const g = await packed('g', i, j), o = await packed('o', i, j); let along = []; if (g) { const v = streets(g, { drives: late[`${i}_${j}`], stops: late.stops[`${i}_${j}`] }); lanes.cells.set(i + '_' + j, { ways: v.ways }); along = v.along; }
    if (o) { const c = { i, j, n: 0 }; Things.prototype.fill.call({ unlight() {}, was: {}, glow: { attributes: { position: null } }, lights: { add() {}, remove() {} }, gleam: null, unlight() {} }, c, o, along); things.cells.set(i + '_' + j, c); }
  } return [lanes, things];
}
// Cars near the eye: how many drive in each ring of 50 m round the camera, against what fill() of life-moves.js wants there, at the start and every half minute.
//   node tools/life/near.mjs [x y hour]      without a place: five shopping streets
const PLACES = { 'Broadway in SoHo': [-4030, -633, 13], 'Fifth Avenue at 50th': [-2300, 3158, 13], '34th Street': [-3337, 2277, 13], '125th Street': [144, 8773, 13], 'Canal Street': [-4145, -1402, 13] }, own = process.argv.slice(2).map(Number), list = own.length ? { here: [own[0], own[1], own[2] ?? 13] } : PLACES, RINGS = 9;
for (const [name, [x, y, hour]] of Object.entries(list)) {
  const m = Object.assign(new Moves(...await world(x, y), false), { rules }), want = new Float64Array(RINGS), A = {}, rows = []; m.clock = 1000;
  const count = () => { const n = new Float64Array(RINGS); for (const v of m.cars) if (v.kind !== BIKE && v.kind !== BUS) n[Math.min(RINGS - 1, Math.floor(Math.hypot(v.x - x, v.y - y) / 50))]++; return n; };
  for (let n = 0; n <= 150 / STEP; n++) { m.clock += STEP; m.step(x, y, 2, hour);
    if (n === 0) for (const b of m.blocks) for (const [, , sort] of b.lanes) if (!sort) for (let k = 0; k < 8; k++) { b.path.at((k + .5) / 8 * b.path.len, A); const d = Math.hypot(A.x - x, A.y - y); if (d < m.reach) want[Math.min(RINGS - 1, Math.floor(d / 50))] += b.path.len / 8 * (b.main ? .007 + .014 * b.busy : .003 + .011 * b.busy) * drive(hour); }
    if (n % (30 / STEP) === 0) rows.push(count()); }
  if (process.env.SHOW) for (const b of m.blocks) if (Math.hypot(b.x - x, b.y - y) < +process.env.SHOW) console.log('   street at', Math.round(b.x - x), Math.round(b.y - y), b.main ? 'main' : 'side', Math.round(b.path.len) + ' m,', b.lanes.map((q, i) => { const l = m.lane(b, i); return `${q[1] > 0 ? '>' : '<'}${['car', 'bike', 'bus'][q[2]] ?? q[2]} has ${l.list.length}${q[2] ? '' : ' of ' + (b.path.len * (b.main ? .007 + .014 * b.busy : .003 + .011 * b.busy) * drive(hour)).toFixed(1)}, ways on ${m.onward(l.to).map(w => w ? 1 : 0).join('')}, light ${m.since(l.to) === null ? 'none' : 'yes'}, no way on for ${l.list.filter(v => !v.next).length}`; }).join(' | '));
  console.log(`${name}, reach ${m.reach} m, ${m.cars.length} cars and bikes\n  ring (m)   ` + [...want].map((_, i) => String(i * 50).padStart(5)).join('') + '\n  wanted     ' + [...want].map(v => v.toFixed(0).padStart(5)).join('') + '\n' + rows.map((r, i) => `  at ${String(i * 30).padStart(3)} s   ` + [...r].map(v => String(v).padStart(5)).join('')).join('\n'));
}
