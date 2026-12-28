// Finds where the city's large advertising signs hang, from its own list of permits, and writes tools/places/boards.json, which build.py puts into squares.json.
//   node tools/places/boards.mjs RAW_FOLDER site/data      (RAW_FOLDER keeps what is fetched from NYC Open Data; about a minute; run it again after new buildings)
//
// Real (Department of Buildings, sign applications of 2013 to 2017, only approved ones for advertising of 200 square feet and more): the building, the area of the sign, how high it hangs, whether on a wall or a roof, and whether its picture changes.
// Worked out here: the wall, since the list does not say which: the one with the most open air before it at that height; and width against height, from the usual sizes of billboards. Times Square is left out, times.py has it. Signs that shops put up for themselves are left out too.
// Invented: what the signs show (site/js/screens.js).
import fs from 'fs'; import { city, read, unzip } from '../../site/js/shapes.js';

const [raw, site] = process.argv.slice(2), CELL = 2000, FOOT = .3048, OPEN = 'https://data.cityofnewyork.us/resource/'; fs.mkdirSync(raw, { recursive: true });
const kept = async (name, get) => { const f = `${raw}/${name}`; if (!fs.existsSync(f)) fs.writeFileSync(f, JSON.stringify(await get())); return JSON.parse(fs.readFileSync(f)); }, ask = async (set, q) => { const r = await fetch(`${OPEN}${set}.json?${new URLSearchParams(q)}`); if (!r.ok) throw new Error(`${set}: ${r.status}`); return r.json(); };
const signs = (await kept('permits.json', () => ask('nyis-y4yr', { $limit: 20000, $select: 'bin__,sign_type,sign_height_roof,sign_height_curb,sign_sq_footage,sign_changeable_copy,approved', $where: "sign_advertising='ADVERTISING' and approved is not null" })))
  .map(v => { const n = k => +(v[k] || 0); return { bin: (v.bin__ || '').trim(), on: v.sign_type.trim(), top: n('sign_height_curb') / 12 * FOOT, over: n('sign_height_roof') / 12 * FOOT, area: Math.min(n('sign_sq_footage') * FOOT * FOOT, 420), moves: v.sign_changeable_copy?.trim() === 'Y' }; }).filter(v => v.area > 18.5 && /^[1-5]\d{6}$/.test(v.bin) && !v.bin.endsWith('000000'));
const homes = new Map((await kept('outlines.json', async () => { const bins = [...new Set(signs.map(v => v.bin))], out = []; for (let i = 0; i < bins.length; i += 60) out.push(...await ask('5zhs-2jue', { $limit: 1000, $select: 'bin,the_geom,height_roof', $where: `bin in(${bins.slice(i, i + 60).map(b => `'${b}'`)})` })); return out; }))
  .map(v => [v.bin, { ring: v.the_geom.coordinates[0][0].map(([a, b]) => [(a + 73.95) * 84478, (b - 40.73) * 111049]), high: (v.height_roof || 0) * FOOT }]));

const index = JSON.parse(fs.readFileSync(`${site}/index.json`)), { palette } = JSON.parse(fs.readFileSync(`${site}/looks.json`)), files = new Map(), cells = new Map();
/** The walls of a square that reach the ground: x, y, x, y, top. */
async function square(i, j) {
  const k = `${i}_${j}`; if (cells.has(k)) return cells.get(k); const f = `${site}/d/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`; if (!files.has(f)) files.set(f, fs.existsSync(f) ? JSON.parse(fs.readFileSync(f)) : {}); const out = [], c = files.get(f)[k];
  if (c) { const w = city(read(await unzip(c)), palette, CELL)[0]?.walls || []; for (let q = 0; q < w.length; q += 14) out.push([w[q] + i * CELL, w[q + 1] + j * CELL, w[q + 2] + i * CELL, w[q + 3] + j * CELL, w[q + 4]]); } cells.set(k, out); return out;
}
const off = ([x, y], ring) => { let best = 1e9; for (let i = 0; i + 1 < ring.length; i++) { const [a, b] = ring[i], [c, d] = ring[i + 1], l = (c - a) ** 2 + (d - b) ** 2 || 1, t = Math.max(0, Math.min(1, ((x - a) * (c - a) + (y - b) * (d - b)) / l)); best = Math.min(best, Math.hypot(a + t * (c - a) - x, b + t * (d - b) - y)); } return best; };
/** Metres of open air from a point along a direction, before anything as high as z stands there. */
const open = (walls, x, y, dx, dy, z) => { let far = 120; for (const [a, b, c, d, top] of walls) { if (top < z) continue; const ex = c - a, ey = d - b, det = ex * dy - ey * dx; if (Math.abs(det) < 1e-6) continue; const t = ((a - x) * -ey + (b - y) * ex) / det, u = (dx * (b - y) - dy * (a - x)) / det; if (t > .3 && u > -.01 && u < 1.01) far = Math.min(far, t); } return far; };

const rows = [], used = new Map(), count = {}, skip = why => { count[why] = (count[why] || 0) + 1; };
for (const s of signs.sort((a, b) => b.area - a.area)) {
  const home = homes.get(s.bin); if (!home) { skip('no outline'); continue; } const [mx, my] = home.ring.reduce(([x, y], [a, b]) => [x + a / home.ring.length, y + b / home.ring.length], [0, 0]); if (Math.hypot(mx + 2990, my - 3100) < 330) { skip('Times Square'); continue; }
  const near = []; for (let i = Math.floor((mx - 200) / CELL); i <= Math.floor((mx + 200) / CELL); i++) for (let j = Math.floor((my - 200) / CELL); j <= Math.floor((my + 200) / CELL); j++) for (const w of await square(i, j)) if (Math.hypot(w[0] - mx, w[1] - my) < 260) near.push(w);
  const own = near.filter(w => off([(w[0] + w[2]) / 2, (w[1] + w[3]) / 2], home.ring) < 1.2 && off([w[0], w[1]], home.ring) < 1.6); if (!own.length) { skip('no walls'); continue; }
  const roof = Math.max(...own.map(w => w[4])), up = s.on !== 'WALL'; let best;
  for (const w of own) {
    const l = Math.hypot(w[2] - w[0], w[3] - w[1]); if (l < 4) continue; let nx = (w[3] - w[1]) / l, ny = -(w[2] - w[0]) / l; const x = (w[0] + w[2]) / 2, y = (w[1] + w[3]) / 2; if (up && w[4] < roof - 4) continue;
    // free places along the wall: a wall holds more than one sign, side by side or one above the other
    let wide = Math.min(l * .94, Math.sqrt(s.area * (s.area > 100 ? 1.5 : 2.6))), high = s.area / wide; const most = up ? 9 : w[4] - 3.4; if (high > most) { high = most; wide = Math.min(l * .94, s.area / high); } if (high < 2 || wide < 3) continue;
    let low = up ? Math.max(w[4] + (s.on === 'ROOF' ? 1.2 : 1), (s.top || w[4] + s.over) - high) : s.top > high + 2.6 ? s.top - high : Math.max(s.top, 3); if (up) low = Math.min(low, w[4] + 9); else low = Math.max(3, Math.min(low, w[4] - high - .3));
    const free = [.15, .5, .85].map(t => open(near, w[0] + (w[2] - w[0]) * t + nx * .1, w[1] + (w[3] - w[1]) * t + ny * .1, nx, ny, low + 1)), least = Math.min(...free); if (least < 5) continue;
    const taken = used.get(s.bin) || []; let at = l / 2, ok = false; for (const t of [.5, .25, .75, .12, .88]) { const c = Math.max(wide / 2 + .3, Math.min(l - wide / 2 - .3, l * t)), px = w[0] + (w[2] - w[0]) / l * c, py = w[1] + (w[3] - w[1]) / l * c; if (!taken.some(q => Math.hypot(q[0] - px, q[1] - py) < (q[2] + wide) / 2 + .6 && low < q[4] + .5 && low + high > q[3] - .5)) { at = c; ok = true; break; } } if (!ok) continue;
    const worth = Math.min(60, (free[0] + free[1] + free[2]) / 3) + Math.min(l, 25) - Math.abs(high * wide - s.area) * .3 - (up ? 0 : Math.abs(low + high - Math.max(s.top, high)) * .5); if (!best || worth > best.worth) best = { worth, w, l, nx, ny, wide, high, low, at };
  }
  if (!best) { skip('no room'); continue; } const { w, l, nx, ny, wide, high, low, at } = best, ux = (w[2] - w[0]) / l, uy = (w[3] - w[1]) / l, out = up ? -1.6 : .45, p = d => [w[0] + ux * d + nx * out, w[1] + uy * d + ny * out], a = p(at + wide / 2), b = p(at - wide / 2);
  // the first end is on the left of someone who looks at the sign; these walls run with the outside on their right
  if (!used.has(s.bin)) used.set(s.bin, []); used.get(s.bin).push([w[0] + ux * at, w[1] + uy * at, wide, low, low + high]); rows.push([...b, ...a, low, low + high, s.moves && s.area > 60 ? 0 : 2, 200 + rows.length, ...(up ? [0, 0, w[4]] : [])].map(v => +v.toFixed(2))); skip(s.on);
}
fs.writeFileSync(new URL('boards.json', import.meta.url), JSON.stringify(rows)); console.log(rows.length, 'signs', count);
