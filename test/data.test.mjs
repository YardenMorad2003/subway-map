// node --test test/   (uses feeds captured from the MTA on 22 December 2026)
import test from 'node:test'; import { Persons } from '../site/js/persons.js';
import assert from 'node:assert/strict'; import fs from 'node:fs'; import zlib from 'node:zlib';
import { Network, at, under } from '../site/js/network.js'; import { Timetable } from '../site/js/timetable.js'; import { join, isRail } from '../site/js/rail.js';
import { bytes } from '../site/js/bytes.js'; import { prepared } from '../site/js/cut.js'; import { dense } from '../tools/dense.mjs';
import { Riders, hourOfWeek } from '../site/js/riders.js'; import { Homes, KINDS } from '../site/js/homes.js'; import { aerial, state } from '../site/js/photo.js'; import { blocks, city, faces as unfold, felled, read, readSigns, unzip } from '../site/js/shapes.js';
import { Flights, WEEK } from '../site/js/flights.js';
import { Live, FEEDS } from '../site/js/live.js'; import { locate } from '../site/js/motion.js'; import { decodeFeed } from '../site/js/gtfsrt.js';
const json = f => JSON.parse(fs.readFileSync(new URL('../site/data/' + f, import.meta.url)));
const net = new Network(json('network.json')), tt = new Timetable(json('timetable.json'), net);
const idx = JSON.parse(fs.readFileSync(new URL('index.json', import.meta.url))), now = idx.captured_at;
const pb = f => new Uint8Array(fs.readFileSync(new URL('snap3_gtfs' + f + '.pb', import.meta.url)));

test('timetable has a busy weekday and quiet night', () => {
  const day = tt.runs(now).length, night = tt.runs(now + 15 * 3600).length;
  console.log('scheduled now', day, '3 am', night); assert(day > 350 && day < 900); assert(night > 60 && night < 300);
});
test('Christmas runs a Sunday timetable', () => {
  assert.deepEqual(tt.servicesOn(2026, 12, 25), ['Sunday']); assert.deepEqual(tt.servicesOn(2026, 12, 24), ['Weekday']);
});
test('scheduled trains move forward at subway speeds', () => {
  let top = 0;
  for (const r of tt.runs(now)) for (let t = 0, d; t < 600; t += 5) {
    const e = locate(r, now + t).d; if (d !== undefined) { assert(e >= d - .01); top = Math.max(top, (e - d) / 5); } d = e;
  }
  console.log('top speed m/s', top.toFixed(1)); assert(top < 45);
});
test('live feeds decode and nearly every trip matches a track', () => {
  const live = new Live(net, tt); let trips = 0, dropped = [];
  for (const f of FEEDS) {
    const d = decodeFeed(pb(f)); assert.equal(d.timestamp, idx.feeds.find(x => x.id === 'gtfs' + f).feed_timestamp);
    live.accept(f, d); trips += d.trips.size; dropped.push(...live.feeds.get(f).dropped);
  }
  const shown = live.runs(now), at = shown.map(r => ({ r, ...locate(r, now) }));
  const count = {}; for (const { state } of at) count[state] = (count[state] || 0) + 1;
  let partial = 0; for (const f of live.feeds.values()) for (const r of f.runs) if (r.pattern.route !== r.route) partial++;
  console.log({ trips, dropped: dropped.length, shown: shown.length, reported: [...live.feeds.values()].flatMap(f => f.runs).filter(r => r.moving).length, count, onOtherLine: partial, status: live.status(now) });
  console.log(dropped.slice(0, 5).map(t => [t.id, t.stops.length, t.at]));
  assert(dropped.length < trips * .05); assert(shown.length > 250);
  for (const a of at) assert(Number.isFinite(a.d) && a.d > -50 && a.d < a.r.pattern.shape.length + 200, a.r.key + ' ' + a.d);
});

test('invented people suit the place and the hour, and stay the same for the same figure', () => {
  const persons = new Persons(json('persons.json'), json('places.json')), wall = [-4984, -2610], bronx = [5069, 13881];
  const work = persons.choose(...wall, 'feet', 32.5, 'a'), home = persons.choose(...bronx, 'feet', 135, 'a');
  assert(work.around.work > .6); assert(home.around.local > .6); const met = [-1100, 5400], tuesday = persons.choose(...met, 'feet', 34, 'a').around, far = a => 1 - a.work - a.local; assert(far(tuesday) > .25 && far(home.around) < .25, 'museums draw people from further away'); assert(work.around.pay > home.around.pay); assert.deepEqual(persons.choose(...wall, 'feet', 32.5, 'a'), work);
  for (const kind of ['feet', 'bikes', 'cars']) for (let hour = 0; hour < 168; hour += 5) { const p = persons.choose(...bronx, kind, hour, 'b' + hour); assert(p.age >= 18 && p.home && Number.isFinite(p.pay), `${kind} ${hour}`); }
});

test('railroads join the subway and run every kind of day, also beside live trains', () => {
  const read = f => JSON.parse(fs.readFileSync(new URL('../site/data/' + f, import.meta.url))), a = read('network.json'), b = read('timetable.json'); join(a, b, read('rail.json'));
  const net = new Network(a), table = new Timetable(b, net), at = s => Date.parse(s + '-05:00') / 1000;
  for (const day of ['2026-12-24T08:30:00', '2026-12-26T12:00:00', '2026-12-27T12:00:00', '2027-02-03T17:30:00', '2027-03-03T17:30:00']) {
    const runs = table.runs(at(day)), rail = table.runs(at(day), at(day), true); assert.equal(rail.length, runs.filter(r => isRail(r.route)).length); assert.ok(rail.length < runs.length / 2);
    for (const system of ['LI', 'MN', 'PA', 'NJ', 'AM']) assert.ok(rail.filter(r => r.route.startsWith(system)).length > 8, `${system} on ${day}`);
  }
  for (const { pattern: p, offsets: o } of table.profiles) if (isRail(p.route)) for (let i = 1; i < o.length; i++) { const v = (p.pos[i] - p.pos[i - 1]) / (o[i] - o[i - 1]); assert.ok(v >= 0 && v < 45, `${p.route} runs at ${v} m/s`); }
});

test('census figures cover the metro area once, without inventing withheld ones', () => {
  const metro = json('people_metro.json'), city = json('people.json'), names = metro.places.map(p => p[0]);
  assert.deepEqual(names.slice(18), ['Fairfield County', 'New Haven County', 'Orange County', 'Dutchess County']); assert.ok(names.includes('Nassau County') && names.includes('Ocean County'));
  assert.ok(metro.hoods.length > 600); assert.ok(city.hoods.length > 190);
  const beyond = metro.hoods.filter(h => h[2] === 'beyond'); assert.ok(beyond.length > 48 && beyond.every(h => h[6] === null) && beyond.some(h => h[0] === 'Greenwich'));
  const withheld = metro.hoods.filter(h => h[2] === 'withheld'); assert.deepEqual(withheld.map(h => h[0]).sort(), ['Brentwood', 'Wyandanch']); for (const h of withheld) assert.deepEqual(h.slice(6, 9), [null, null, null]);
});

test('trains keep their identity through the whole second', () => {
  const keys = t => tt.runs(t).map(r => r.key).sort(); assert.deepEqual(keys(now + .9), keys(now + .1));
});

/** Ordinary towers, as [building number of the city, metres on its record, x, y]: the plain shapes must have their real height. All stand in one square of the Bronx, and none has a taller neighbour. */
const SQUARE = [1, 4], ORDINARY = [['2091989', 61.9, 3826, 9511], ['2097050', 61.9, 2154, 9669]];
const ordinary = () => { const drawn = json('icons.json').list, left = ORDINARY.filter(([, , x, y]) => !drawn.some(b => Math.hypot(b[1] - x, b[2] - y) < 95)); assert.ok(left.length > 1, 'choose other ordinary towers'); return left; };   // one near a drawn building may have been drawn itself

test('packed buildings can be read, and well-known towers have their real height', async () => {
  const index = json('index.json'); assert.ok(index.m.length > 200 && index.f.length > 50);
  const tallest = async (folder, side, x, y) => {   // the greatest height whose outline starts within 90 m of a spot
    const i = Math.floor(x / 2000), j = Math.floor(y / 2000), list = blocks(await unzip(json(`${folder}/${Math.floor(i / side)}_${Math.floor(j / side)}.json`)[`${i}_${j}`]));
    return Math.max(0, ...list.filter(b => Math.hypot(b[2] / 10 + i * 2000 - x, b[3] / 10 + j * 2000 - y) < 90).map(b => b[0] / 10));
  };
  const at = (lat, lon) => [(lon + 73.95) * 84478, (lat - 40.73) * 111049];
  for (const [name, h, x, y] of ordinary()) assert.ok(Math.abs(await tallest('f', 12, x, y) - h) < 6, name);
  for (const [name, ...spot] of [['MetLife Building', 40.75351, -73.97665], ['Solow Building', 40.76384, -73.97494], ['425 Park Avenue', 40.76044, -73.97105]]) assert.ok(await tallest('f', 12, ...at(...spot)) < 190, `${name} is drawn twice`);
});

test('trees can be read, and stand inside their square', async () => {
  let n = 0; for (const f of fs.readdirSync(new URL('../site/data/t/', import.meta.url))) for (const text of Object.values(json('t/' + f))) { const t = felled(await unzip(text)); n += t.n; assert.ok(t.x.every(v => v >= 0 && v < 4096) && t.y.every(v => v >= 0 && v < 4096), f); }
  assert.ok(n > 1.6e6, `${n} trees`);   // 3.3 million while woods were an invented grid, 2 million since every crown is one that shows in the laser scan (tools/trees/crowns.py)
  const here = new URL('../site/data/z/', import.meta.url); if (fs.existsSync(here)) for (const f of fs.readdirSync(here)) for (const text of Object.values(json('z/' + f))) { const t = felled(await unzip(text)); assert.ok(t.x.every(v => v >= 0 && v < 4096) && t.y.every(v => v >= 0 && v < 4096) && t.kind.every(v => v >> 8 & 15), f); }
});

test('a tree keeps the measures of its crown', () => {
  const two = v => [...v.map(n => n & 255), ...v.map(n => n >> 8)], bytes = more => Uint8Array.from([...two([20, 3]), ...two([8, 5]), 0x95, 0x12, ...more]), a = felled(bytes([])), b = felled(bytes([...two([0x1234, 0]), 0, 0, 0, 3]));   // three empty bytes and their number
  assert.deepEqual([[...a.x], [...a.y], [...a.kind]], [[10, 8], [4, 1], [0x95, 0x12]]); assert.deepEqual([b.n, ...b.kind], [2, 0x123495, 0x12]);
});

test('planes land, taxi, park and take off without jumping', () => {
  const planes = new Flights(json('planes.json')), n = planes.flights.at.length, seen = {}; assert.ok(n > 15000);
  for (let i = 0; i < n; i += 97) {
    const { at, hold, path } = planes.flights, p = planes.paths[path[i]], [a, b] = p.arriving ? [-p.seconds, hold[i] * 60] : [-hold[i] * 60, p.seconds]; let last = null;
    for (let s = a + 1; s < b; s += 3) {
      const o = {}; assert.ok(planes.locate(i, (at[i] + s + WEEK) % WEEK, o), `flight ${i} is missing at ${s}`); assert.ok(o.up >= 0 && [o.x, o.y, o.z].every(Number.isFinite)); seen[o.state] = 1;
      if (last) assert.ok(Math.hypot(o.x - last.x, o.z - last.z) < 3 * 275, `flight ${i} jumps ${Math.round(Math.hypot(o.x - last.x, o.z - last.z))} m at ${s}, ${last.state} to ${o.state}`); last = o;
    }
  }
  assert.deepEqual(Object.keys(seen).sort(), ['climbing', 'gate', 'in', 'landed', 'landing', 'out', 'ready', 'takeoff']);
});

test('Amtrak and NJ Transit trains have believable riders', () => {
  const { loads, stations, seats } = json('rail_riders.json'), top = {}, some = {};
  for (const [route, , , , ...days] of loads) { const k = route.slice(0, 2), most = Math.max(...days.flat()); top[k] = Math.max(top[k] || 0, most); some[k] = (some[k] || 0) + (most > 0); if (seats[route]) assert.ok(most <= seats[route] * 1.05, `${route} has ${most} riders for ${seats[route]} seats`); }
  assert.ok(top.NJ > 700 && top.NJ < 1250 && top.AM > 300, JSON.stringify(top)); assert.ok(some.NJ > 400 && some.AM > 150);
  assert.ok(stations.AMNYP.year > 6e6 && !loads.some(v => v[0] === 'NJ9'));
});

test('every LIRR and Metro-North train has riders, on weekdays, weekends and holidays', () => {
  const a = json('network.json'), b = json('timetable.json'); join(a, b, json('rail.json')); const net = new Network(a), table = new Timetable(b, net), riders = new Riders(json('stations.json'), net); riders.rail(json('rail_riders.json'));
  for (const when of ['2026-12-26T16:20:00', '2026-12-29T08:15:00', '2026-12-29T23:30:00', '2027-01-09T13:00:00', '2027-01-10T18:00:00']) {
    const now = Date.parse(when + '-05:00') / 1000, runs = table.runs(now, now, true).filter(r => /^(LI|MN|NJ6|NJ14)/.test(r.route)); assert.ok(runs.length > 40);
    for (const run of runs) { const at = locate(run, now); if (at?.next === undefined) continue; assert.ok(riders.aboard(run, at.next, at.state, hourOfWeek(now)), `${run.route} to ${run.head} at ${when}, stop ${at.next}`); }
  }
});

test('home prices can be read, and match the areas they are drawn on', async () => {
  const raw = json('homes.json'), hoods = json('people.json').hoods.length + json('people_metro.json').hoods.length, homes = new Homes(raw); assert.equal(raw.hoods.length, hoods); for (const v of Object.values(raw.error)) assert.equal(v.length, KINDS.length);
  for (const row of raw.hoods) if (row) assert.equal(row.length, raw.measures.length);
  let lots = 0, priced = 0, named = 0;
  for (const [n, box] of raw.files.entries()) for (const [cell, packed] of Object.entries(json(`h/${n}.json`))) {
    const [i, j] = cell.split('_').map(Number); assert.ok(i >= box[0] && i <= box[2] && j >= box[1] && j <= box[3]);
    for (const l of await homes.read(packed, i * 2000, j * 2000)) {
      lots++; named += !!l.address; assert.ok(KINDS[l.kind] && l.x >= i * 2000 && l.x <= i * 2000 + 2000 && l.y >= j * 2000 && l.y <= j * 2000 + 2000); assert.ok(!l.built || l.built > 1770 && l.built < 2028);
      if (l.price) { priced++; assert.ok(l.price >= 40000 && l.low <= l.price && l.high >= l.price, JSON.stringify(l)); } if (l.sold) assert.ok(l.sold.price > 10000 && l.sold.year >= 2015 && l.sold.month < 12, JSON.stringify(l));
    }
  }
  assert.ok(lots > 4e6 && priced > lots * .99 && named > lots * .9, `${lots} lots, ${priced} with a price, ${named} with an address`);
});

test('school districts have believable figures and shapes, and every city zone sits in a named school', () => {
  const { measures, states, city, districts, zones, private: schools, links } = json('schools.json'), keys = measures.filter(m => !m.spot).map(m => m.key); assert.equal(city, 32); assert.ok(districts.length > 630 && zones.length > 730);
  assert.deepEqual(states.map(s => s[0]), ['New York', 'New Jersey', 'Connecticut']);
  districts.forEach(([name, title, state, , layer, grades, year, x, y, values, tests, shape], i) => {
    assert.ok(name && title && states[state] && layer < 3 && /^(PK|KG|\d\d)-\d\d$/.test(grades) && /^202\d-2\d$/.test(year), title); assert.equal(i < city, /^School District \d+$/.test(title), title);
    assert.equal(values.length, keys.length); for (const k of ['better', 'graduate', 'poor']) { const v = values[keys.indexOf(k)]; assert.ok(v === null || v >= 0 && v <= 100, title); } for (const v of tests || []) assert.ok(v === null || v >= 0 && v <= 100, title);
    const spend = values[keys.indexOf('spend')]; assert.ok(spend === null || spend > 10000 && spend % 10 === 0, title);
    assert.ok(shape.length && shape.every(p => p.every(r => r.length > 5 && r.every(Number.isInteger))), title); assert.ok(Math.hypot(shape[0][0][0] - x, shape[0][0][1] - y) < 60000, title);
  });
  for (const layer of [1, 2]) assert.ok(districts.some(d => d[4] === layer)); assert.ok(districts.findIndex(d => d[4] === 2) > districts.findLastIndex(d => d[4] === 1));   // lower grades are painted over upper ones
  for (const [schools, , shape] of zones) { assert.ok(shape.length); for (const [code, name] of schools) assert.ok(/^\d\d[MXKQR]\d{3}$/.test(code) && name, code); }
  const spots = measures.filter(m => m.spot).map(m => m.key); assert.deepEqual(spots, ['income', 'wealth', 'ivy', 'fees']); assert.ok(schools.length > 1900);
  for (const [name, x, y, place, type, , grades, pupils, , [income, wealth, ivy, fees], basis, range, low, , aid, , from] of schools) {
    assert.ok(name && place && type && Math.abs(x) < 220000 && Math.abs(y) < 200000, name); assert.ok(/^(ungraded|(PK|K|\d+)(-(K|\d+))?)$/.test(grades), `${name} ${grades}`);
    if (income === null) assert.ok(wealth === null && (basis === null || basis === 4) && range === null, name); else assert.ok(basis >= 0 && basis < 4 && range[0] <= income && income <= range[1] && range[2] <= wealth && wealth <= range[3] && range[5] <= range[4] && range[4] <= range[6] && range[4] > wealth && (pupils === null || pupils >= 30), name);   // an estimate always comes with its range
    if (ivy !== null) assert.ok(ivy > 0 && ivy < 60, name); if (from) assert.ok(/^https:/.test(links[from[4]]) && /^20\d\d/.test(from[2]), name); else assert.equal(ivy, null, name);   // never a share without its source
    assert.ok(aid === null || aid >= 0 && aid <= 100, name); assert.ok(fees === null || low === null || low <= fees && fees < 200000, name);
  }
});

test('home pictures ask the right state for the right place', () => {
  assert.deepEqual(['Manhattan', 'Nassau County', 'Hudson County', 'Fairfield County', undefined].map(state), ['NY', 'NY', 'NJ', 'CT', 'NY']);
  const u = new URL(aerial(0, 0, 1, 'Brooklyn').src), [w, s, e, n] = u.searchParams.get('bbox').split(',').map(Number);
  assert.ok(Math.abs((w + e) / 2 + 73.95) < 1e-5 && Math.abs((s + n) / 2 - 40.73) < 1e-5); assert.ok(u.host === 'orthos.its.ny.gov' && !/address/i.test(u.search));
});

test('the city\'s buildings unpack into sound shapes with known walls', async () => {
  const { palette } = json('looks.json'), { d, m, f } = json('index.json'), block = (k, n) => k.split('_').map(v => Math.floor(v / n)).join('_'), files = new Map(), count = { buildings: 0, sloping: 0, shops: 0, streets: 0 }, here = f => fs.existsSync(new URL('../site/data/' + f, import.meta.url));
  for (const k of d) { const b = block(k, 3); if (!files.has(b)) files.set(b, json(`d/${b}.json`)); } assert.equal(d.length, [...files.values()].reduce((s, v) => s + Object.keys(v).length, 0));
  for (const k of m) assert.ok(here(`m/${k}.json`), k); for (const k of f) assert.ok(here(`f/${k}.json`), k);
  for (const k of d) {
    const v = read(await unzip(files.get(block(k, 3))[k])); count.buildings += v.roofs.length; count.sloping += v.eaves.length; assert.equal(v.roofs.reduce((s, n) => s + n, 0), v.n.length, k); assert.equal(v.n.reduce((s, n) => s + n, 0), v.x.length, k);
    for (const w of [...v.wall, ...v.face]) if (w >= palette.length) assert.fail(k); for (const s of v.small) if (s & 2) count.shops++; for (const e of v.edge) for (let q = 0; q < 8; q += 2) if ((e >> q & 3) === 3) count.streets++; for (const t of v.top) assert.ok(t < 5500, `${k} ${t}`);
  }
  assert.ok(count.buildings > 1e6 && count.sloping > 4e5 && count.shops > 5e4 && count.shops < 1.2e5 && count.streets > 1e6, JSON.stringify(count));
  for (const [k, there] of [['-2_1', []], ['-1_1', []], [SQUARE.join('_'), ordinary()], ['-3_-1', []], ['-4_-6', []], ['9_-2', []]]) {   // the last two are mostly houses
    const parts = city(read(await unzip(files.get(block(k, 3))[k])), palette, 2000);
    for (const [name, h, x, y] of there) { let top = 0; for (const { position: p } of parts) for (let i = 0; i < p.length; i += 3) if (Math.hypot(p[i] - x + SQUARE[0] * 2000, p[i + 2] + y - SQUARE[1] * 2000) < 60) top = Math.max(top, p[i + 1]); assert.ok(Math.abs(top - h) < 8, `${name} ${top}`); }
    for (const g of parts) {
      const corners = g.position.length / 3; assert.equal(g.index.length % 3, 0); assert.ok(g.tall <= g.far && g.far <= g.index.length); for (const i of g.index) if (i >= corners) assert.fail(k);
      let walls = 0, ended = 0; for (let i = g.far; i < g.index.length; i += 3) { const v = [0, 1, 2].map(q => g.index[i + q]), [a, b, c] = v.map(q => g.position.subarray(q * 3, q * 3 + 3)), upright = Math.abs((b[0] - a[0]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[0] - a[0])) < 1e-3, way = v.map(q => g.wall[q * 4 + 3] % 16); assert.ok(Math.max(...way) < 8, k); if (g.wall[v[0] * 4 + 3] >> 4 < 9 && upright) { walls++; if (Math.min(...way) > 0 && Math.max(...way) > Math.min(...way)) ended++; } }
      assert.ok(ended > walls * .85 - 4, `${k}: ${ended} of ${walls} walls know their ends`);   // close up, facade.js needs them for whole windows and doors; where nearly all houses are drawn ones, a few walls are left, and four of them say little
      for (let i = 0; i < corners; i++) { const x = g.position[i * 3], up = g.position[i * 3 + 1], z = g.position[i * 3 + 2]; if (!(x > -400 && x < 2400 && z < 400 && z > -2400 && up >= -1 && up < 550)) assert.fail(`${k}: ${x} ${up} ${z}`); }
    }
  }
});

test('famous buildings are sound shapes with walls of their own, and stand nowhere twice', async () => {
  const drawn = json('icons.json'), { styles, list } = drawn, v = await unfold(drawn), names = new Map(list.map(r => [r[0], r])); let at = 0;
  assert.ok(list.length > 120 && names.size === list.length && styles.length <= 16384); for (const s of styles) assert.ok(s.length === 24 && s.every(Number.isFinite) && s[0] > 0 && s[1] > 0 && s[2] >= 0 && s[2] <= 3);
  for (const [name, x, y, high, faces] of list) {
    let top = 0, roofs = 0; assert.ok(Math.abs(x) < 36000 && Math.abs(y) < 38000 && faces > 4, name);
    for (let f = 0; f < faces; f++) { const id = v[at++], n = v[at++]; if (!(id >= 0 && id < styles.length && n > 2)) assert.fail(name); if (!id) roofs++; for (let i = 0; i < n; i++, at += 3) { if (Math.hypot(v[at], v[at + 1]) > 20 * 300 || v[at + 2] < -60) assert.fail(`${name} ${v[at] / 20} ${v[at + 1] / 20} ${v[at + 2] / 20}`); top = Math.max(top, v[at + 2] / 20); } }
    assert.ok(Math.abs(top - high) < .2, `${name} ${top}`);
  }
  assert.equal(at, v.length);
  // Roofs are no walls: a level face with windows would vanish with the walls when famous.js puts its model there.
  at = 0; for (const [name, , , , faces] of list) { let level = 0; for (let f = 0; f < faces; f++) { const id = v[at++], n = v[at++]; let a = [0, 0, 0]; for (let i = 0; i < n; i++) { const p = at + i * 3, q = at + (i + 1) % n * 3; for (let k = 0; k < 3; k++) a[k] += (v[p + (k + 1) % 3] - v[q + (k + 1) % 3]) * (v[p + (k + 2) % 3] + v[q + (k + 2) % 3]) / 800; } at += n * 3; if (id && styles[id][2] < 3 && Math.hypot(...a) > 13 && Math.abs(a[2]) > .99 * Math.hypot(...a)) level += Math.hypot(...a); } assert.ok(level < 50, `${name}: ${Math.round(level)} square metres of roof with windows`); }
  for (const [name, h] of [['Solow Building', 207], ['Empire State Building', 443], ['Chrysler Building', 319], ['One World Trade Center', 541], ['MetLife Building', 246], ['56 Leonard Street', 250], ['Steinway Tower', 435], ['Statue of Liberty', 47], ['Flatiron Building', 93], ['425 Park Avenue', 262], ['One Manhattan Square', 258], ['30 Park Place', 286]]) assert.ok(Math.abs(names.get(name)[3] - h) < 9, `${name} ${names.get(name)[3]}`);
  const old = json('landmarks.json'); for (const m of old) for (const [name, x, y, high] of list) assert.ok(Math.hypot(m.x / 10 - x, m.y / 10 - y) > 12 || m.h < high / 2, `${name} is drawn twice`);   // a low base around it may stay
});

test('signs carry readable names and stand on the walls of buildings', async () => {
  const { colours, files } = json('s/index.json'), { d } = json('index.json'), names = new Set(); let many = 0; assert.ok(colours.length < 256 && colours.every(p => p.length === 2 && p.every(c => /^[0-9a-f]{6}$/.test(c))));
  for (const f of files) for (const [k, v] of Object.entries(json(`s/${f}.json`))) for (const s of readSigns(await unzip(v))) {
    many++; names.add(s.text); if (!(s.x >= 0 && s.x <= 2000 && s.y >= 0 && s.y <= 2000 && s.z > 1 && s.z < 260 && s.w > 1 && s.w <= 51 && s.size >= .9 && s.size < 8 && s.colour < colours.length && s.text.length > 1 && s.text.length < 31 && !/@|https?:|\bLLC\b| \d{5}|, ?M\.?D\b/.test(s.text))) assert.fail(`${k} ${JSON.stringify(s)}`); assert.ok(d.includes(k), k);
  }
  assert.ok(many > 4e4, many); for (const n of ['MetLife', "Katz's Delicatessen", 'RADIO CITY MUSIC HALL', 'Starbucks']) assert.ok(names.has(n), n);
});

test('every large building has a wall material, and the photo files are all there', () => {
  const looks = json('looks.json'), photos = json('p/index.json'), bytes = k => Buffer.from(looks.by[k], 'base64'), here = f => fs.existsSync(new URL('../site/data/' + f, import.meta.url));
  for (const p of looks.palette) assert.ok(p.length === 4 && p.every(v => v >= 0 && v < 256) && p[3] <= 9);
  for (const f of ['tall', 'tall_nj', 'tall_metro', 'landmarks']) assert.equal(bytes(f).length, json(f + '.json').length, f);
  assert.ok(here('p/3.webp') && here('p/3s.webp')); photos.slice(0, 3).forEach((list, i) => { assert.ok(list.length > 30); for (const k of list) assert.ok(here(`p/${i}/${k}.webp`)); }); for (const k of photos[3]) assert.ok(here(`t/${k}.json`));
});

test('every big employer says what its number counts, and only those without a main site have no pin', () => {
  const rows = json('employers.json'); assert.equal(rows.length, 500); assert.equal(new Set(rows.map(r => r[0])).size, 500);
  for (const [name, type, owner, jobs, counts, , town, date, source, rough, , link, , x, y] of rows) {
    assert.ok(name && type && ['Government', 'Nonprofit', 'Public company', 'Private company'].includes(owner) && counts && date && /^about [\d,]+$/.test(jobs) && link && !/\d/.test(town || ''), name); assert.equal(rough, source === 'Weak', name);
    if (x !== null) assert.ok(Math.abs(x) < 110000 && Math.abs(y) < 120000, name);
  }
  assert.equal(rows.filter(r => r[9]).length, 14); assert.equal(rows.filter(r => r[13] === null).length, 73);
});

test('every city public school has a place, believable figures and a card for the zones that name it', () => {
  const { measures, fields, typical, schools, tests } = json('public_schools.json'), { zones, private: closed } = json('schools.json'), codes = new Set(schools.map(s => s[0])), share = fields.map(f => /_pct|pct_of/.test(f) && !/change|full/.test(f));
  assert.ok(schools.length > 1850 && codes.size === schools.length); assert.deepEqual(measures.map(m => m.key), ['beats', 'finish', 'low', 'absent', 'full', 'size', 'shsat', 'offers', 'score']); assert.equal(typical.length, fields.length);
  for (const [code, name, x, y, place, charter, , , , district, address, values] of schools) {
    assert.ok(name && place && address && (code === 'HUNTER' ? district === null : /^\d\d[MXKQR]\d{3}$/.test(code) && district > 0 && district < 33), name); assert.ok(Math.abs(x) < 26000 && Math.abs(y) < 26000, name); assert.equal(values.length, fields.length);
    values.forEach((v, i) => assert.ok(!share[i] || v === null || v >= 0 && v <= 100, `${name} ${fields[i]}`)); if (charter) for (const f of ['ela_2026_pct', 'math_2026_pct', 'class_size']) assert.equal(values[fields.indexOf(f)], null, name);
  }
  const named = zones.flatMap(z => z[0].map(s => s[0])); assert.ok(named.filter(c => codes.has(c)).length > named.length * .97);
  const kinds = k => Object.values(tests).filter(t => t[0] === k).map(t => t[1]); assert.equal(kinds('shsat').length, 8); assert.deepEqual(kinds('audition'), ['LaGuardia']); assert.ok(kinds('own').includes('Hunter'));   // LaGuardia never says test
  for (const [code, [kind, short, how]] of Object.entries(tests)) assert.ok(codes.has(code) && /^(shsat|own|audition)$/.test(kind) && short && how.endsWith('.'), code);
  const of = (s, f) => s[11][fields.indexOf(f)]; for (const s of schools) { assert.equal(of(s, 'shsat_lowest_score') !== null, tests[s[0]]?.[0] === 'shsat', s[1]); for (const f of ['shsat_took_pct', 'shsat_offered_pct']) assert.ok(of(s, f) === null || of(s, 'eighth_graders_applying_to_high_school') > 5, s[1]); }   // a hidden small number never turns into a share
  assert.ok(!closed.some(s => /Hunter College/.test(s[0])));   // public, so no estimate of what its families earn
});
test('stoops, awnings and sheds stand on the fronts of buildings and stay out of the road', async () => {
  const { city, read, unzip } = await import('../site/js/shapes.js'), P = await import('../site/js/front-places.js'), H = await import('../site/js/rowhouses.js'), json = f => JSON.parse(fs.readFileSync(new URL('../site/data/' + f, import.meta.url))), real = json('fronts.json'), palette = json('looks.json').palette;
  const k = '-2_-4', walls = city(read(await unzip(json('d/-1_-2.json')[k])), palette, 2000)[0].walls, mids = new Set(); for (let i = 0; i < walls.length; i += 14) mids.add([0, 1].map(d => Math.round(((walls[i + d] + walls[i + 2 + d]) / 2 + 200) / 2400 * 65535)).join('_'));
  for (const [kind, size] of [['sheds', 2], ['cafes', 3]]) { const a = new Uint16Array(new Uint8Array(Buffer.from(real[kind][k], 'base64')).buffer); assert.ok(a.length > 0); for (let q = 0; q < a.length; q += size) assert.ok([-1, 0, 1].some(i => [-1, 0, 1].some(j => mids.has(a[q] + i + '_' + (a[q + 1] + j)))), `${kind} at a wall that is no longer there: run tools/fronts/pack.mjs again`); }
  P.keep(k, walls); const { list, homes } = await P.places(k, null, await unzip(json('g/-1_-2.json')[k]), real), many = {}; assert.ok(list.every(Number.isFinite)); for (let q = 0; q < list.length; q += P.ROW) many[list[q]] = (many[list[q]] || 0) + 1;
  assert.ok(many[H.IRON_STOOP] + many[H.STONE_STOOP] > 2000 && many[P.AWNING] > 500 && many[P.SHED] > 300 && many[P.ESCAPE] > 1000, JSON.stringify(many));
  assert.ok(homes.length % H.HOME === 0 && homes.length > 2000 * H.HOME); for (let o = 0; o < homes.length; o += H.HOME * 7) {   // what stands on a row house stays on it
    const rows = H.dress(homes, o, P.ROW), [x, y, turn, long, high, foot] = homes.subarray(o, o + 6); assert.ok(rows.every(Number.isFinite)); for (let q = 0; q < rows.length; q += P.ROW) { const along = (rows[q + 1] - x) * Math.sin(turn) - (rows[q + 2] - y) * Math.cos(turn); if (rows[q] < H.POT) assert.ok(along > 0 && along < long && rows[q + 3] <= high && rows[q + 3] > .2, `${rows[q]} at ${along} of ${long}`); }
  }
});

test('street signs unpack onto poles with known faces, and the corner of 5 Av and Broadway says so', async () => {
  const code = f => fs.readFileSync(new URL('../site/js/' + f, import.meta.url), 'utf8').replace(/^import .*$/gm, ''), { open, unpack } = await import('data:text/javascript,' + encodeURIComponent(code('corner-signs.js'))), index = json('c/index.json'), book = await open(index); let poles = 0, stops = 0, corner = null;
  for (const f of index.files) for (const [k, t] of Object.entries(json(`c/${f}.json`))) {
    const [i, j] = k.split('_').map(Number); for (const [x, y, kind, signs] of unpack(t, book)) {
      poles++; assert.ok(x >= -1 && x <= 2001 && y >= -1 && y <= 2001 && kind >= 0 && kind <= 3 && signs.length, k); for (const [face, way] of signs) { assert.match(face, /^[goh=twuABPSXMCLTO]\S?/, k); assert.ok(way >= 0 && way < 128); if (face === '=stop') stops++; }
      if (Math.hypot(x + i * 2000 + 3298.4, y + j * 2000 - 1377.1) < 1) corner = signs.map(s => s[0]);
    }
  }
  assert.ok(poles > 290000 && stops > 30000, `${poles} poles, ${stops} stop signs`); assert.ok(corner.includes('g5 Av') && corner.includes('gBroadway'));
});

test('the denser text for the Claude page reads back as the same bytes', () => {
  for (let n = 0; n < 600; n++) { const b = Uint8Array.from({ length: n % 211 }, (_, i) => n % 5 === 0 ? 0 : n % 5 === 1 ? 255 : (i * 2654435761 + n * 97) >>> 13 & 255), t = dense(b); assert.deepEqual(bytes(t), b); assert.equal(JSON.stringify(t).length, t.length + 2); assert.deepEqual(bytes(Buffer.from(b).toString('base64')), b); }
});

test('the land around the city is cut into triangles as its outlines stand', () => {
  const { land } = json('wide.json'), cut = json('wide-cut.json'), made = prepared(land, 1000), read = t => [...zlib.inflateRawSync(bytes(t))]; assert.deepEqual(Object.keys(cut), Object.keys(made), 'run node tools/metro/cut.mjs site/data');
  for (const k in made) assert.deepEqual(read(cut[k]), [...made[k]]);
});
test('trains are underground where the subway runs in a tunnel, and in the open on bridges and elevated lines', () => {
  const raw = json('network.json'); join(raw, json('timetable.json'), json('rail.json')); const net = new Network(raw);
  const way = (route, name) => { const i = net.stations.findIndex(s => s.name === name && s.routes.includes(route)), p = net.patterns.find(p => p.route === route && p.stops.includes(i)); return [p, p.pos[p.stops.indexOf(i)]]; };
  for (const [route, name, deep] of [['R', '23 St', true], ['Q', 'Canal St', true], ['7', 'Court Sq', false], ['1', '125 St', false], ['F', 'Smith-9 Sts', false], ['MN1', 'Grand Central', true], ['LI10', 'Woodside', false]]) assert.equal(under(...way(route, name)), deep, `${route} at ${name}`);
  const [q, canal] = way('Q', 'Canal St'), [, dekalb] = way('Q', 'DeKalb Av'); assert.equal(under(q, (canal + dekalb) / 2), false, 'the Manhattan Bridge');
  // At its true side of the street: raised lines above it, tunnels below, and the train's own way goes up and down without a jump.
  const high = (route, name) => { const [p, d] = way(route, name); return at(p.shape, d, {}).h; }; assert.ok(high('1', '191 St') < -35 && high('7', '34 St-Hudson Yards') < -25 && high('6', '33 St') < -5 && high('7', '40 St-Lowery St') > 4 && high('1', '125 St') > 4);
  for (const p of net.patterns) for (let d = 0, was = null; d < p.shape.length; d += 20) { const { h } = at(p.shape, d, {}), low = under(p, d); if (low) assert.ok(h < .5, `${p.route} at ${d}: ${h} m in a tunnel`); if (was && low && was.low) assert.ok(Math.abs(h - was.h) < 9, `${p.route} at ${d}: from ${was.h} to ${h} m`); was = { h, low }; }
});

test('the squares have whole shapes, and everything stands somewhere in the area', () => {
  const d = json('squares.json'), size = zlib.inflateRawSync(Buffer.from(d.data, 'base64')).length; assert.equal(size, d.parts.reduce((a, [, ...v]) => a + v.reduce((a, [, n, faces]) => a + n * 8 + faces * 6, 0), 0));
  for (const [name, ...v] of d.parts) { assert.ok(v.length && v.every(([step, n, faces]) => step > 0 && n > 2 && n < 65536 && faces > 0), name); for (let i = 1; i < v.length; i++) assert.ok(v[i][3] > v[i - 1][3] && (v[i][2] <= v[i - 1][2] || name === 'bryant lawn'), name); }   // the lawn is only for the view from above
  for (const p of d.put) { assert.ok(p.length === 7 && p.every(Number.isFinite) && d.parts[p[0]] && p[5] > 0 && p[6] >= 0 && p[6] < 256); assert.ok(Math.abs(p[1]) < 30000 && Math.abs(p[2]) < 30000, d.parts[p[0]][0]); }
  for (const s of d.screens) assert.ok(s[5] > s[4] && Math.hypot(s[2] - s[0], s[3] - s[1]) > .5 && Math.hypot(s[0] + 2990, s[1] - 3100) < 500, String(s));
  for (const b of d.boards) assert.ok(b[5] > b[4] && Math.hypot(b[2] - b[0], b[3] - b[1]) > 1 && (b[6] === 0 || b[6] === 2) && (b.length === 8 || b.length === 11 && b[10] <= b[4]), String(b));
  // The Statue of Liberty stands on her pedestal, which is one of the famous buildings (47 m), and holds her torch 93 m up.
  const raw = zlib.inflateRawSync(Buffer.from(d.data, 'base64')); let at = 0; for (const [name, ...v] of d.parts) { if (name === 'liberty') { const [step, n] = v[0]; let z = 0, top = 0; for (let i = 0; i < n; i++) { const q = raw[at + n * 4 + i] | raw[at + n * 5 + i] << 8; z += q & 1 ? -(q + 1) / 2 : q / 2; top = Math.max(top, z); } const p = d.put.find(p => d.parts[p[0]][0] === name); assert.ok(Math.abs(p[3] + top * step * p[5] - 93) < 1.5, String(p[3] + top * step)); } for (const [, n, faces] of v) at += n * 8 + faces * 6; }
  for (const name of ['washington arch', 'unisphere', 'liberty', 'wonder wheel', 'red steps', 'bull']) assert.ok(d.put.some(p => d.parts[p[0]][0] === name), name);
});

test('cars seen from the air stand and drive on their own squares', async () => {
  const { ALONE, CELL, MANY, SIDE, farCars } = await import('../site/js/far-cars-data.js'), { g, v: more } = json('index.json'), have = new Set([...g, ...more]), alone = new Set(more); let parked = 0, road = 0;   // `v`: squares outside the city, where no better shapes take over close by
  for (const f of fs.readdirSync(new URL('../site/data/v/', import.meta.url))) for (const [k, text] of Object.entries(json('v/' + f))) {
    const [i, j] = k.split('_').map(Number), v = farCars(await unzip(text), i * CELL, j * CELL); assert(have.has(k)); assert.equal(`${Math.floor(i / 6)}_${Math.floor(j / 6)}.json`, f); have.delete(k);
    assert.equal(v.parked[SIDE * SIDE] * 4, v.still.length); assert.equal(v.driven[SIDE * SIDE] * 12, v.going.length); parked += v.still.length / 4;
    for (let q = 0; q < v.still.length; q += 4) assert(v.still[q] > i * CELL - 60 && v.still[q] < (i + 1) * CELL + 60 && -v.still[q + 1] > j * CELL - 60 && -v.still[q + 1] < (j + 1) * CELL + 60 && v.still[q + 3] - (alone.has(k) && v.still[q + 3] >= ALONE ? ALONE : 0) >= 0 && v.still[q + 3] - (alone.has(k) && v.still[q + 3] >= ALONE ? ALONE : 0) < MANY * 5, `${k}: car ${q / 4}`);   // in the suburbs the cars along the streets have better shapes close by (tools/suburbs/far.mjs), those of the parking lots don't
    for (let q = 0; q < v.going.length; q += 12) {   // a hop: how long it drives, how long until the next, how far; from where to where it is on this stretch
      const [, , , look, from, move, stay, long, lo, hi, bits] = v.going.subarray(q, q + 12), rounds = Math.floor(bits) % 8; assert(look >= 0 && look < MANY * 5 && from >= 0 && move > 0 && stay >= move && long >= 0 && long / move < 11 && lo < hi && hi - lo < 330 && lo <= long + .01 && hi > 0 && rounds >= 1 && rounds < 7 && bits % 1 < .995, `${k}: hop ${q / 12}: ${v.going.subarray(q, q + 12)}`); if (bits < 128) road += Math.min(1, (bits % 1)) * stay / 66 * Math.min(1, (Math.min(hi, long) - Math.max(lo, 0)) / Math.max(long, .1)); }
  }
  assert.equal(have.size, 0); assert(parked > 9e5 && road > 6e4 && road < 3e5, `${parked} parked, ${road} on the road`);
});
test('every square of New Jersey\'s photo of 2025 in the list is there, and none besides', () => {
  const list = json('p/index.json')[5] || [], want = list.flatMap(([i, ...v]) => v.flatMap((from, k) => k % 2 ? [] : Array.from({ length: v[k + 1] }, (_, n) => `${i}_${from + n}.avif`))).sort(), dir = new URL('../site/data/p/n/', import.meta.url);
  assert.deepEqual(fs.existsSync(dir) ? fs.readdirSync(dir).sort() : [], want);
});
