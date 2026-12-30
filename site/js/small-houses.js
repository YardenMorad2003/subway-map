// The fronts of small houses as Brooklyn, Queens, the Bronx and Staten Island have them: a front yard with grass, shrubs or paving and a low fence, a path to the door, a driveway beside the house or before its garage, porches open or closed in, bays, metal awnings.
//
// Where the laser scan of 2017 was read (measured.js), porches stand only where it shows one, as deep, wide and high as it says; what carries their roofs is made up here, and whether they have a floor.
// Runs in the worker, as part of front-places.js, for each building with a small house's walls. On computers only, and not in Manhattan.
// Measured: the house, the curb and the sidewalk, and so how deep the yard is and how much room there is to the neighbour. Everything that stands there is made up, by what the city's tax photos of the 1980s show most often on fifteen streets picked by chance. Houses of a row share most of it.
import { BAY, BAY_TOP, NO_DOOR, PORCH, rowLuck } from './rowhouses.js';
import { pane } from './walls-same.js';

export const SMALL_FIRST = 40, [CLOSED, VISOR, GARAGE, FENCE, HEDGE, SHRUB] = Array.from({ length: 6 }, (_, i) => SMALL_FIRST + i);   // their numbers in KINDS of front-shapes.js
export const DECK = 52;   // the last one there
export const [GRASS, GARDEN, PAVED] = [3, 5, 16];   // kinds of ground, as in lawn-shapes.js
const { floor, max, min, round, hypot, PI } = Math, HOUSE = 5, ROW = 1, REACH = 11;
const bits = (a, b, c, rest = .5) => ((a ? 128 : 0) + (b ? 64 : 0) + (c ? 32 : 0) + floor(min(.999, max(0, rest)) * 32) + .5) / 255.99, pick = (list, a) => list[min(list.length - 1, floor(a * list.length))];
const METAL = [[.72, .72, .70], [.72, .72, .70], [.05, .16, .08], [.24, .10, .05], [.50, .43, .30], [.10, .14, .26], [.42, .06, .04]], DOORS = [[.66, .66, .64], [.66, .66, .64], [.58, .54, .46], [.24, .15, .09], [.40, .41, .42]], LOW = [[.27, .115, .075], [.36, .33, .29], [.42, .40, .37]], PALE = [.72, .72, .70];

// Manhattan's shores, roughly, in metres of the map: its houses have stoops and areaways instead, see rowhouses.js.
const ISLAND = [[-6758, -4442], [-5238, 3331], [-1267, 11105], [845, 16657], [3379, 16102], [1943, 13326], [1352, 11105], [1352, 8884], [1858, 7996], [1098, 6663], [676, 4997], [-676, 2998], [-1689, 1110], [-1689, -555], [-2112, -2221], [-3801, -2554], [-5069, -3331]];
export const inManhattan = (x, y) => ISLAND.reduce((inside, [a, b], i) => { const [c, d] = ISLAND.at(i - 1); return b > y !== d > y && x < (c - a) * (y - b) / (d - b) + a ? !inside : inside; }, false);

/** Is this the front of a small house? Row houses with a high stoop have yards of their own, see rowhouses.js. */
export const small = v => (v.k === HOUSE || v.k === ROW && !v.foot) && !v.shops && v.high < 13.5 && v.long > 1.6;

/** What a small house has. `own`: its walls on streets, from wallOf(); `t`: tools of front-places.js: push(a thing), lot(kind, turn, corners), chance(x, y), walk(x, y, dx, dy, far): metres to the sidewalk, curb(...) to the road, solid(...) to a wall, and inside(): did that last one lead out of a house? Sets `done` on a wall whose door has its porch or steps from here. */
export function smallHouse(own, t) {
  const mine = own.filter(small), main = mine.reduce((a, v) => v.flag < NO_DOOR - 4 && (!a || v.long > a.long) ? v : a, null); if (!main || own.some(v => v.shops)) return;
  const luck = q => t.chance(main.x * 1.3 + q * 7.3, main.y + main.long + q * 5.9), row = rowLuck(main.seed, main.sub) || luck, style = luck(1);
  let ground = PAVED; const edge = row(302) < .30 ? 0 : row(302) < .62 ? 1 : row(302) < .76 ? 2 : row(302) < .86 ? 3 : 4, stone = pick(LOW, row(303));   // no fence, iron, mesh, wall, hedge
  const sides = []; for (const v of mine) { const s = sides.find(s => s.v.nx * v.nx + s.v.ny * v.ny > .94); if (s) s.all.push(v); else sides.push({ v, all: [v] }); }
  for (const v of mine) v.small = true; for (const s of sides) if (s.all.includes(main)) s.v = main; sides.sort((a, b) => (b.v === main) - (a.v === main)); for (const s of sides) side(s.v, s.all);   // the front first

  function side(v, all) {
    const { nx, ny, tx, ty, long } = v, at = (s, off) => [v.x + tx * s + nx * off, v.y + ty * s + ny * off], door = v === main, things = (kind, s, off, up, turned, sx, sy, sz, a, colour) => { const [x, y] = at(s, off); t.push(kind, x, y, up, v.turn + turned, sx, sy, sz, a, colour); };
    // How far out the sidewalk begins; no yard where it touches the house.
    const [g0, g1, g2] = [.1, long / 2, long - .1].map(s => { const [x, y] = at(s, .02), d = t.walk(x, y, nx, ny, REACH), c = t.curb(x, y, nx, ny, 18); return c < 18 && d < c - 1 ? d : 0; }), G = min(g0, g1, g2), lean = Math.abs(g0 + g2 - 2 * g1) < .5 ? max(-.5, min(.5, (g2 - g0) / (long - .2))) : 0, to = s => g1 + lean * (s - long / 2), fall = Math.atan(lean);   // the sidewalk may run askew
    if (door) { const lawn = G > 6 ? .82 : G > 3.5 ? .66 : .44; ground = row(301) < lawn ? GRASS : row(301) < lawn + .07 ? GARDEN : PAVED; }   // small yards are paved more often
    if (door) dress(v, G, things); if (G < 1.1) return; for (const o of all) o.yard = true;
    // To the sides: half of the way to the neighbour, all of it to the sidewalk of the next street.
    const beside = (s, way) => { const ray = off => [...at(s + way * .06, off), tx * way, ty * way], a = ray(.25), back = t.solid(...ray(-1.5), 9), wall = t.inside() && back < 9 ? 0 : min(t.solid(...a, 9), back), walk = t.walk(...a, 9); return walk < wall ? { room: walk - .05, corner: true } : { room: wall < 9 ? wall / 2 : 1.6, wall }; };
    let a = 0, b = long, first = v, last = v; for (const o of all) for (const s of [0, o.long]) { const [x, y] = o.at(s), l = (x - v.x) * tx + (y - v.y) * ty; if (l < a - .05) { a = l; first = o; } if (l > b + .05) { b = l; last = o; } } if (b - a > 24) return;
    const L = beside(a, -1), R = beside(b, 1), A = a - max(0, L.room), B = b + max(0, R.room), corner = (s, off) => at(s, off), plate = (kind, s0, s1, o0) => { if (s1 - s0 > .2 && min(to(s0), to(s1)) - o0 > .2) t.lot(kind, v.turn, [corner(s0, o0), corner(s1, o0), corner(s1, to(s1) + .08), corner(s0, to(s0) + .08)]); };
    const off = o => (o.x - v.x) * nx + (o.y - v.y) * ny; for (const o of all) { const [x, y] = o.at(o.long), l0 = (o.x - v.x) * tx + (o.y - v.y) * ty, l1 = (x - v.x) * tx + (y - v.y) * ty; plate(ground, min(l0, l1), max(l0, l1), off(o) - .02); }
    const gaps = [];   // where the fence has an opening
    for (const [side, from, to] of [[L, A, a], [R, b, B]]) {   // a driveway to the back, shared with the neighbour as often as not
      const drive = !side.corner && side.wall > 2.3 && side.wall < 9 && to - from > 1.1 && t.chance(round(at((from + to) / 2, 0)[0] / 3), round(at((from + to) / 2, 0)[1] / 3)) < .8; plate(drive ? PAVED : ground, from, to, drive ? -9 : -.4); if (drive) gaps.push([from - .5, to + .1]);
    }
    if (door) {
      const p = v.gate ?? v.doorway; if (ground !== PAVED) plate(PAVED, p - .62, p + .62, 0); gaps.push([p - .62, p + .62]); if (v.garage !== undefined) { plate(PAVED, v.garage - 1.45, v.garage + 1.45, 0); gaps.push([v.garage - 1.45, v.garage + 1.45]); }
      // Shrubs under the windows, and one or two by the path.
      const lead = v.ahead || 0; if (G > lead + 1.2) for (let q = 0, many = ground === PAVED ? luck(20) * 2 : 1 + luck(20) * 3.6; q < floor(many); q++) { const s = a + (b - a) * (q + .3 + .4 * luck(21 + q)) / floor(many); if (gaps.some(([x, y]) => s > x - .5 && s < y + .5)) continue; const big = .75 + .5 * luck(25 + q); things(SHRUB, s, lead + .6 + .2 * luck(29 + q), 0, luck(33 + q) * 6.28, big, big * (.8 + .5 * luck(37 + q)), big, bits(luck(41 + q) < .62, 0, 0), [1, 1, 1]); }
    }
    // The fence along the sidewalk, and one side of it: the neighbour draws the other.
    if (!edge || G < 1.5) return; gaps.sort((x, y) => x[0] - y[0]); const run = (s0, s1, place) => { const l = s1 - s0; if (l < .5) return; const n = max(1, round(l / 2.5)); for (let q = 0; q < n; q++) { const [s, o, turned] = place(s0 + (q + .5) * l / n); if (edge === 4) things(HEDGE, s, o, 0, turned, 1, .8 + .25 * row(304), l / n, .5, [1, 1, 1]); else things(FENCE, s, o, 0, turned, 1, edge === 3 ? 1 : .85 + .3 * row(304), l / n, bits(edge === 1, edge === 2, edge === 3), edge === 3 ? stone : [.022, .022, .024]); } }, line = s => to(s) - (edge === 4 ? .40 : .12);
    let s = A + .06; for (const [x, y] of [...gaps, [B - .06, 0]]) { if (x > s) run(s, min(x, B - .06), s => [s, line(s), -fall]); s = max(s, y); }
    if (R.corner || !(gaps.at(-1)?.[1] > B - .2)) if (!R.corner) run(.2, line(B), o => [B - .06, o, PI / 2]);
  }

  /** Porch, garage and awnings on the front with the door. `G`: metres to the sidewalk. */
  function dress(v, G, things) {
    const { long, n, cx, cy, high, seed, sub, own: mine, last: floors } = v, end = v.k === HOUSE ? mine >= .5 : mine >= .5, bay = end ? n - 1 : 0; v.doorway = (bay + .5) * cx; if (n < .5) return;
    const curb = (() => { const [x, y] = v.at(long / 2); return t.curb(x, y, v.nx, v.ny, 18); })(), wood = v.k === HOUSE, roofed = high > 4.2, share = !wood || sub === 4 || sub === 5 ? 0 : [.72, .50, .22, .55, 0, 0, .10, .45][sub] ?? 0;
    // A porch across the front, as deep as the yard lets it be.
    const p = (t.porches?.(v.id) || []).find(g => { const dx = g.x - v.x, dy = g.y - v.y; return Math.cos(g.way) * v.nx + Math.sin(g.way) * v.ny > .94 && Math.abs(dx * v.nx + dy * v.ny) < .7 && Math.abs(dx * v.tx + dy * v.ty - v.doorway) < g.half + .3; });   // the scan shows one at the door
    if (p) { const c = (p.x - v.x) * v.tx + (p.y - v.y) * v.ty; p.door = v.doorway > c ? 1 : -1; v.done = true; v.ahead = p.deep; v.gate = c + p.door * max(0, p.half - .72); }
    const deep = min(2.25, G - .9, curb - 2.9); if (!v.done && !t.scan && n > 1.5 && roofed && share && row(310) < share && deep > 1.25 && long > 4.2 && long < 11 && t.clear(v, .1, long - .1, deep)) {
      const shut = row(311) < (sub === 3 ? .7 : .5), wide = end ? long - .1 : .1 - long;   // the door at the same end as in the wall behind
      if (shut) things(CLOSED, long / 2, 0, 0, 0, deep, 1, wide, bits(row(312) < .45, 0, 0, luck(313)), v.wall); else things(PORCH, long / 2, 0, 0, 0, deep, 1, end ? long - .3 : .3 - long, luck(61), PALE); v.done = true; v.ahead = deep; v.gate = end ? long - .72 : .72;
    }
    // A garage in the house, for those of 1930 to 1970 that fill their lot.
    if (!v.done && G > 3.2 && n > 1.5 && long > 5 && high > 4.6 && (wood ? sub === 6 : sub === 9 || sub === 8 && row(314) < .25) && row(315) < .62 && t.clear(v, end ? .2 : long - 3, end ? 3 : long - .2, 2)) { const s = (end ? .5 : n - .5) * cx, wide = min(2.6, long - cx - .3); if (wide > 2) { v.garage = max(1.45, min(long - 1.45, s)); things(GARAGE, v.garage, 0, 0, 0, 1, 1, wide, bits(0, 0, row(316) < .5, luck(317)), pick(DOORS, luck(318))); } }
    // A bay of angled windows beside the door, up to the second floor.
    const bayed = wood ? [.34, 0, 0, 0, 0, 0, .16, .34][sub] ?? 0 : sub === 8 ? .5 : sub === 7 ? .3 : 0, many = n > 2.5 && cx < 2.1 ? 2 : 1, wide = min(many * cx - .24, 3.7), first = end ? 0 : n - many, mid = (first + many / 2) * cx, up = min(2, floors, floor((high - .55) / cy));
    if (!v.done && v.garage === undefined && n > 1.5 && row(330) < bayed && wide > 1.9 && up > .5 && min(G || 9, curb - 2.6) > 1.05 && t.clear(v, mid - wide / 2, mid + wide / 2, 1)) { for (let q = 0; q < up; q++) things(BAY, mid, 0, q * cy, 0, 1, cy, wide, bits(0, 0, 0, luck(331)), v.wall); things(BAY_TOP, mid, 0, up * cy, 0, 1, 1, wide, bits(0, 0, 0, luck(331)), v.wall); v.bay = [first, many, up]; v.ahead = .95; }
    // Metal awnings over the windows: on some rows most houses have them.
    const often = row(320) < .20 ? .75 : .10; if (luck(321) > often || high > 11 || sub === 5 && wood || sub === 2 && wood) return; const colour = pick(METAL, luck(322)), stripes = luck(323) < .45 ? .2 : .7;
    for (let r = 0; r < min(3, floors); r++) for (let q = 0; q < n; q++) { if (v.bay && r < v.bay[2] && q >= first && q < first + many || r === 0 && (q === bay || v.done || v.garage !== undefined && Math.abs((q + .5) * cx - v.garage) < 1.6)) continue; const [l, w, lo, hi] = pane(v.style, q, n, r, floors, seed), W = (w - l) * cx + .22, s = (q + (l + w) / 2) * cx, up = v.foot + (r + hi) * cy + .10; if (W < .6 || up > high - .1 || hi < lo) continue; things(VISOR, s, 0, up, 0, 1, 1, W, stripes, colour); }
    if (!v.done && wood) { things(VISOR, v.doorway, 0, 2.72, 0, 1.45, 1.1, 1.7, stripes, colour); v.hooded = true; }
  }
}

/** Posts under the measured porch roofs `list` of a house: at its door with a floor, a railing and steps, elsewhere as an awning has them. After smallHouse(). */
export function carried(list, t) { for (const g of list) { if (g.low < 1.9) continue; t.push(DECK, g.x, g.y, 0, g.way, g.deep, g.low - .2, (g.door || 1) * g.half * 2, bits(!!g.door, 0, 0), PALE); } }
