// Which row house has what on its front: the kind of stoop and door, stone round the windows, a bay, shutters, flowers, ivy. rowhouse-shapes.js has the shapes.
//
// plan() runs in the worker, as part of front-places.js, and decides what needs the neighbours: is there room? dress() runs when the camera comes near a house and lists its many small parts, so that they take no room in memory before.
// All of it is made up to fit the kind of house. Doors, windows and cornices sit where facade.js draws its flat ones, so the sums are the same as there: change both together.
export const FIRST = 16, [IRON_STOOP, STONE_STOOP, SIDE_STOOP, PEDIMENT, BEAM, ARCHED, STONE, GABLE, LOW, ROUND, GUARD, SHUTTERS, BOX, BAY, BAY_FOOT, BAY_UNDER, BAY_TOP, CORNICE, RAILS, POT, BED, IVY, PAVING] = Array.from({ length: 23 }, (_, i) => FIRST + i);   // their numbers in KINDS of front-shapes.js
export const HOME = 24, HOME_FAR = 86;   // numbers for each house; metres to which its small parts are drawn
const { floor, max, min, hypot, round, cos, sin, PI } = Math, fract = v => v - floor(v), L = .27, R = .73, LO = .22, HI = .82, SILL = .55;   // the window of kind 1 in PANE, as shares of a bay and a floor
/** A thing's own number, 0 to 1: three yes-or-no bits that choose its form, the rest its paint. */
const own = (a, b, c, rest) => ((a ? 128 : 0) + (b ? 64 : 0) + (c ? 32 : 0) + floor(min(.999, max(0, rest)) * 32) + .5) / 255.99, luckOf = (x, y) => fract(Math.sin(x * 12.9898 + y * 78.233) * 43758.5453), pick = (list, a) => list[min(list.length - 1, floor(a * list.length))];
export const pack = c => c.reduce((s, v, i) => s + round(255 * min(1, max(0, v)) ** (1 / 2.2)) * 256 ** i, 0);   // a linear colour as one number

const BROWNSTONE = [.155, .083, .060], LIMESTONE = [.44, .40, .33], CREAM = [.60, .56, .48], CONCRETE = [.33, .325, .31], BLUESTONE = [.135, .155, .175], OLD_BRICK = [.27, .115, .075], IRON = [[.012, .012, .013], [.012, .012, .013], [.014, .024, .018]];
/** What the wall is made of, as facade.js decides it: 0 brick, 1 light stone, 2 brownstone, 3 plaster or paint. */
const made = v => { const [r, g] = v.lin, warm = g / max(r, .001); return v.grey > .3 ? v.own < .5 ? 1 : 0 : warm > .33 && v.grey < .2 ? 2 : warm < .6 ? 0 : 3; };
/** The colour of sills, lintels, door surround and cornice. */
const trimOf = (v, m) => { const wall = v.wall, own4 = fract(v.seed * 17.3); return m === 2 ? wall.map(c => c * 1.04) : m === 0 && v.grey < .3 ? own4 < .42 ? BROWNSTONE : own4 < .75 ? LIMESTONE : CREAM : m === 0 ? LIMESTONE : wall.map((c, i) => min(.62, c * 1.02 + [.02, .018, .014][i])); };

/** @param v what wallOf() found; `t` the tools of front() in front-places.js */
export function plan(v, t) {
  const { long, n, cx, cy, foot, high, seed, last: floors, own: own2, own3 } = v, { luck, clear, busy, shed, homes } = t; if (n < .5) return;
  const add = (kind, along, off, up, turned, sx, sy, sz, a, colour) => t.add(kind, along, off, up, turned, sx, sy, sz, a, colour), m = made(v), trim = trimOf(v, m), end = own2 >= .5, at = ((end ? n - 1 : 0) + .5) * cx, room = min(t.curb(at), 9), iron = pick(IRON, luck(1)), tall = min(2.75, cy * .84);
  const heavy = m === 2 ? luck(40) < .5 : m === 0 ? luck(40) < .14 : luck(40) < .42, stone = m === 2 || m === 1 ? v.wall.map(c => c * .97) : m === 3 ? trim.map(c => c * .9) : luck(41) < .72 ? BROWNSTONE.map(c => c * (.85 + .3 * luck(42))) : LIMESTONE.map(c => c * .82);
  const kind = luck(43) < (m === 2 ? .52 : m === 0 ? .26 : .30) ? PEDIMENT : luck(43) < (m === 2 ? .88 : m === 0 ? .52 : .74) ? ARCHED : BEAM, paint = luck(44); let deep = 0, yard = 0, bay = 0, bays = 0, from = 0;
  if (foot > 0 && !shed && long > 3.4) {
    const out = min(3.7, room - 1.6); if (out >= 2.3 && clear(at - 1, at + 1, out)) { add(heavy ? STONE_STOOP : IRON_STOOP, at, 0, 0, 0, out, 1, 1, own(luck(45) < .45, luck(46) < .5, 0, luck(47)), stone); deep = out; busy.push([at - 1.1, at + 1.1]); }
    else if (room > 2.7 && long > 5.1 && clear(end ? at - 3.9 : at - .95, end ? at + .95 : at + 3.9, 1.3)) { add(SIDE_STOOP, at, 0, 0, 0, 1, 1, end ? 1 : -1, 0, stone); deep = 1.25; busy.push([end ? at - 3.9 : at - 1, end ? at + 1 : at + 3.9]); }
  } else if (!foot && room > 1.8 && clear(at - .7, at + .7, .8)) { add(t.STEP, at, 0, 0, 0, 1, 1, 1, luck(3), stone); busy.push([at - .8, at + .8]); deep = .8; }
  // The door itself, with what stands round it, is drawn even where there was no room for steps.
  const lamp = luck(48) < .62; if (foot > 0) add(kind, at, 0, foot, 0, 1, tall, 1.3, own(luck(49) < .5, luck(50) < .4, lamp, paint), trim); else if (high > 3.4) add(kind === PEDIMENT ? BEAM : kind, at, 0, .3, 0, 1, 2.32, 1.02, own(0, 0, lamp, paint), trim);

  // Bays come in rows: a builder put the same front on several houses.
  const escape = high > 12.5 && high < 25 && seed > .3 && t.hung(), rows = luckOf(floor(v.x / 48) + 3, floor(v.y / 48)) < .30; yard = min(1.55, room - 2.1);
  if (foot > 0 && n > 2.5 && floors > .5 && !escape && !shed && luck(51) < (rows ? .72 : m === 0 ? .05 : .10)) {
    const mid = end ? cx : long - cx, wide = min(2 * cx - .34, 3.9), F = floors < 5 && luck(52) < .6 ? floors : min(floors, 1 + floor(luck(53) * 2)), tone = m === 0 ? trim : v.wall.map(c => c * .98); if (clear(mid - wide / 2, mid + wide / 2, 1)) {
      from = end ? 0 : n - 2; bays = 2; bay = F; const down = yard > 1.05 && room > 3.2; add(down ? BAY_FOOT : BAY_UNDER, mid, 0, down ? 0 : foot, 0, 1, 1, wide, own(0, 0, 0, luck(54)), tone); for (let q = 0; q < F; q++) add(BAY, mid, 0, foot + q * cy, 0, 1, cy, wide, own(0, 0, 0, luck(54)), tone); add(BAY_TOP, mid, 0, foot + F * cy, 0, 1, 1, wide, own(0, 0, 0, luck(54)), tone);
    }
  }

  // The sunken yard in front of the low floor, behind an iron fence.
  let fenced = 0; const a = end ? .08 : at + 1.06, b = end ? at - 1.06 : long - .08; if (deep > 2 && yard > .8 && luck(5) < .93 && b - a > .9 && clear(a, b, yard + .05)) {
    const parts = max(1, round((b - a) / 1.25)), wide = (b - a) / parts, curls = luck(55) < .5; for (let q = 0; q < parts; q++) add(RAILS, a + (q + .5) * wide, yard, 0, 0, 1, 1, wide, own(q % 3 === 0, curls, 0, 0), iron); const far = max(1, round(yard / 1.25)); for (let q = 0; q < far; q++) add(RAILS, end ? a : b, yard * (q + .5) / far, 0, PI / 2, 1, 1, yard / far, own(1, curls, 0, 0), iron); fenced = yard;
    if (!bay) { const many = floor(luck(7) * 3.1), side = end ? 1 : -1; for (let q = 0; q < many; q++) add(t.BIN, (end ? b - .45 : a + .45) - side * q * .68, .42 + luck(q + 30) * .1, 0, (luck(q + 8) - .5) * .3, 1, 1, 1, luck(q + 11), [.05, .055, .06]); }
  }
  const id = homes.length; homes.length += HOME; [v.x, v.y, v.turn, long, high, foot, n, cx, cy, floors, seed, own3, pack(trim), from, bays, bay, (m) + (escape ? 8 : 0) + (shed ? 16 : 0) + (end ? 32 : 0) + (v.over ? 64 : 0) + (v.street ? 128 : 0), deep, fenced, room, t.walk, 0, 0, 0].forEach((q, i) => homes[id + i] = q);
}

/** Paving from a wall out to where the sidewalk begins `gap` metres away, and in the yard behind the fence. */
export function pave(add, long, gap, fenced, luck, rowhouse) {
  const kind = luck(60), inner = kind < .5 ? [own(1, 0, 0, luck(61)), BLUESTONE] : kind < .72 ? [own(0, 1, 0, luck(61)), OLD_BRICK] : [own(0, 0, 0, luck(61)), CONCRETE], plain = [own(0, 0, 0, luck(61)), CONCRETE], lay = (from, to, [a, c]) => to - from > .02 && add(PAVING, long / 2, from, 0, 0, to - from, 1, long, a, c);
  if (fenced) { lay(0, fenced + .09, inner); lay(fenced + .09, gap, plain); } else lay(0, gap, rowhouse && gap < 1.2 ? inner : plain);
}

/** All small parts of a house as rows of `ROW` numbers, like those of front-places.js. `h` holds HOME numbers from `o` on. */
export function dress(h, o, ROW) {
  const [x, y, turn, long, high, foot, n, cx, cy, floors, seed, own3, trim, from, bays, bay, flags, deep, fenced, room] = h.subarray(o, o + HOME), nx = cos(turn), ny = sin(turn), tx = ny, ty = -nx, m = flags & 7, escape = flags & 8, shed = flags & 16, end = flags & 32, over = flags & 64, street = flags & 128, out = [];
  const luck = q => luckOf(x * 1.7 + q * 9.1, y + long + q * 3.7), add = (kind, along, off, up, turned, sx, sy, sz, a, colour) => out.push(kind, x + tx * along + nx * off, y + ty * along + ny * off, up, turn + turned, sx, sy, sz, floor(a * 255.99), typeof colour === 'number' ? colour : pack(colour));
  const W = (R - L) * cx, door = end ? n - 1 : 0, grand = m === 2 ? luck(70) < .8 : luck(70) < .35, gables = grand && luck(71) < .35, leafy = luck(72) < .36, blinds = m !== 2 && own3 <= .55 && cx > 1.9 && !escape && !bay && luck(73) < .24, planks = pick([[.012, .025, .018], [.016, .022, .045], [.012, .012, .013], [.05, .012, .01], [.30, .31, .30]], luck(74)), tub = pick([[.55, .54, .50], [.014, .030, .020], [.23, .085, .045], [.016, .016, .018]], luck(75));
  if (street) for (let r = 0; r < floors; r++) for (let q = 0; q < n; q++) {
    const first = r === 0; if (first && q === door || bay > r && q >= from && q < from + bays) continue; const s = (q + .5) * cx, lo = foot + (r + (first && foot > 0 ? .10 : LO)) * cy, hi = foot + (r + HI) * cy, tall = hi - lo; if (hi < 1.4 || lo < .3) continue;
    const arc = own3 > .55 ? own3 > .85 && (r > floors - 1.5 || foot > 0 && first) ? W / 2 : .13 : 0, rich = grand && r < 2, a = own(rich, gables && first, arc > 0, 0);
    add(STONE, s, 0, lo, 0, 1, tall - arc, W, a, trim); if (arc > .2) add(ROUND, s, 0, hi - W / 2, 0, 1, W, W, a, trim); else if (arc) add(LOW, s, 0, hi, 0, 1, 1, W, a, trim); else if (rich && !escape) add(GABLE, s, 0, hi, 0, 1, 1, W, a, trim);
    if (blinds) add(SHUTTERS, s, 0, lo, 0, 1, tall, W, 0, planks); if (leafy && r < 2 && !escape && luck(80 + q + r * 9) < .75) add(BOX, s, .13, lo + .02, 0, 1, 1, W * .98, own(0, 0, 0, luck(76)), tub);
  }
  if (street && foot > 0) for (let q = 0; q < n; q++) { if (q === door || bay && q >= from && q < from + bays) continue; const s = (q + .5) * cx, tall = min(foot - .45, 1.95) - SILL; add(STONE, s, 0, SILL, 0, 1, tall, W, own(0, 0, 0, 0), trim); if (!shed) add(GUARD, s, 0, SILL, 0, 1, tall, W, 0, IRON[0]); }
  if (over && high > 5) { const many = max(1, floor(long / .82 + .5)), wide = long / many; for (let q = 0; q < many; q++) add(CORNICE, (q + .5) * wide, 0, high, 0, 1, 1, wide, own(q === 0, q === many - 1, 0, 0), trim); }
  if (!street || shed) return new Float32Array(out);

  // Green things: pots at the foot of the stoop and in the yard, a bed behind the fence, ivy between the windows.
  const s = (door + .5) * cx, side = end ? -1 : 1, clay = [.30, .115, .055], blue = [.05, .085, .16], tone = q => luck(q) < .72 ? clay : luck(q) < .86 ? [.10, .10, .105] : blue, pot = (along, off, q) => add(POT, along, off, 0, luck(q) * 6.28, .85 + .5 * luck(q + 1), .85 + .6 * luck(q + 2), .85 + .5 * luck(q + 1), own(luck(q + 3) < .55, luck(q + 4) < .45, luck(q + 5) < .5, luck(q + 6)), tone(q + 7));
  if (fenced) {
    const a = end ? .5 : s + 1.45, b = end ? s - 1.45 : long - .5; if (luck(77) < .30 && !bay) { const parts = max(1, round((b - a) / 1.25)); for (let q = 0; q < parts; q++) add(BED, a + (q + .5) * (b - a) / parts, fenced - .42, 0, 0, 1, .8 + .5 * luck(110 + q), (b - a) / parts / 1.25, own(luck(78) < .7, 0, 0, luck(79)), clay); } else for (let q = 0, many = floor(luck(78) * 3.4); q < many; q++) pot(a + (b - a) * (q + .3 + .4 * luck(120 + q)) / max(1, many), fenced - .34 - .25 * luck(130 + q), 140 + q * 10);
    if (luck(79) < .42 && room - fenced > 2.4) for (let q = 0, many = 1 + floor(luck(170) * 2.4); q < many; q++) pot(a + (b - a) * (q + .5) / many, fenced + .30, 180 + q * 10);
  } else if (!foot && luck(77) < .5) pot(s + side * 1.25, .35, 140);
  if (deep > 2 && luck(171) < .45) pot(s + side * 1.28, min(deep - .1, room - 1.75), 210);
  if (m !== 1 && !bay && !escape && n > 1.5 && luck(172) < .16) { const at = luck(173) < .5 ? (end ? 0 : n) * cx - (end ? -.75 : .75) : (end ? n - 1 : 1) * cx, up = min(high - 1.4, 3 + 6 * luck(174)); add(IVY, at, 0, 0, 0, 1, up, 1.5 + .6 * luck(175), own(0, 0, 0, luck(176)), clay); if (luck(177) < .5) add(IVY, at + (end ? 1 : -1) * .7, 0, 0, 0, 1, up * .55, 1.5, own(0, 0, 0, luck(178)), clay); }
  return new Float32Array(out);
}
