// Which row house has what on its front: the kind of stoop and door, stone round the windows, a bay, shutters, flowers, ivy. rowhouse-shapes.js has the shapes.
//
// plan() runs in the worker, as part of front-places.js, and decides what needs the neighbours: is there room? dress() runs when the camera comes near a house and lists its many small parts, so that they take no room in memory before.
// All of it is made up to fit the kind of house. Doors, windows and cornices sit where facade.js draws its flat ones, so the sums are the same as there: change both together.
import { ALL, FRAMED, HOOD, LEDGE, PARLOUR, UPPERMOST, styleOf } from './wall-styles.js';
import { pane } from './walls-same.js';
export const FIRST = 16, NO_DOOR = 160, [IRON_STOOP, STONE_STOOP, SIDE_STOOP, PEDIMENT, BEAM, ARCHED, STONE, GABLE, FLATTER, ROUND, GUARD, SHUTTERS, BOX, BAY, BAY_FOOT, BAY_UNDER, BAY_TOP, CORNICE, RAILS, POT, BED, IVY, PAVING, PORCH] = Array.from({ length: 24 }, (_, i) => FIRST + i);   // their numbers in KINDS of front-shapes.js
export const HOME = 24, HOME_FAR = 86;   // numbers for each house; metres to which its small parts are drawn
const { floor, max, min, hypot, round, cos, sin, PI } = Math, fract = v => v - floor(v), SILL = .55;
/** A thing's own number, 0 to 1: three yes-or-no bits that choose its form, the rest its paint. */
const own = (a, b, c, rest) => ((a ? 128 : 0) + (b ? 64 : 0) + (c ? 32 : 0) + floor(min(.999, max(0, rest)) * 32) + .5) / 255.99, luckOf = (x, y) => fract(Math.sin(x * 12.9898 + y * 78.233) * 43758.5453), pick = (list, a) => list[min(list.length - 1, floor(a * list.length))];
export const pack = c => c.reduce((s, v, i) => s + round(255 * min(1, max(0, v)) ** (1 / 2.2)) * 256 ** i, 0);   // a linear colour as one number

/** For a house of a row, a luck that all houses of the row share, so that a row has one kind of stoop, door, stone and bay; null for a house that stands alone. Rows have the numbers 4, 12, 20 ... (shapes.js), which one house in eight has by chance. */
export const rowLuck = (seed, sub) => { const no = round(seed * 255); return no % 8 === 4 ? q => luckOf(no * 3.1 + sub * 17.7 + q * 9.1, no * .7 + q * 3.7) : null; };
const AWNINGS = [[.70, .70, .68], [.70, .70, .68], [.55, .56, .55], [.06, .16, .09], [.20, .09, .05], [.62, .58, .48]];
const BROWNSTONE = [.155, .083, .060], LIMESTONE = [.44, .40, .33], CREAM = [.60, .56, .48], CONCRETE = [.33, .325, .31], BLUESTONE = [.135, .155, .175], OLD_BRICK = [.27, .115, .075], IRON = [[.012, .012, .013], [.012, .012, .013], [.014, .024, .018]];
/** What the wall is made of, as facade.js decides it: 0 brick, 1 light stone, 2 brownstone, 3 plaster or paint. */
const made = v => { const [r, g] = v.lin, warm = g / max(r, .001); return v.grey > .3 ? v.own < .5 ? 1 : 0 : warm > .33 && v.grey < .2 ? 2 : warm < .6 ? 0 : 3; };

/** @param v what wallOf() found; `t` the tools of front() in front-places.js */
export function plan(v, t) {
  const { long, n, cx, cy, foot, high, seed, last: floors, own: own2, own3 } = v, { luck, clear, busy, shed, homes } = t; if (n < .5) return;
  const add = (kind, along, off, up, turned, sx, sy, sz, a, colour) => t.add(kind, along, off, up, turned, sx, sy, sz, a, colour), row = rowLuck(seed, v.sub), m = made(v), trim = v.trim, door = v.flag < NO_DOOR - 4, end = own2 >= .5, at = ((end ? n - 1 : 0) + .5) * cx, room = t.curb(at), iron = pick(IRON, (row || luck)(1)), tall = min(2.75, cy * .84);
  const heavy = m === 2 ? (row || luck)(40) < .5 : m === 0 ? (row || luck)(40) < .14 : (row || luck)(40) < .42, stone = m === 2 || m === 1 ? v.wall.map(c => c * .97) : m === 3 ? trim.map(c => c * .9) : (row || luck)(41) < .72 ? BROWNSTONE.map(c => c * (.85 + .3 * (row || luck)(42))) : LIMESTONE.map(c => c * .82);
  const kind = (row || luck)(43) < (m === 2 ? .52 : m === 0 ? .26 : .30) ? PEDIMENT : (row || luck)(43) < (m === 2 ? .88 : m === 0 ? .52 : .74) ? ARCHED : BEAM, paint = luck(44); let deep = 0, yard = 0, [from, bays, bay] = v.bay || [0, 0, 0];   // a small house may have its bay already, see small-houses.js
  if (!door) { } else if (foot > 0 && !shed && long > 1.7) {
    const out = min(3.7, room - 1.6); if (out >= 2.3 && clear(at - .72, at + .72, out, .5)) { add(heavy ? STONE_STOOP : IRON_STOOP, at, 0, 0, 0, out, 1, 1, own((row || luck)(45) < .45, (row || luck)(46) < .5, 0, luck(47)), stone); deep = out; busy.push([at - 1.1, at + 1.1]); }
    else if (room > 2.7 && long > 5.1 && clear(end ? at - 3.9 : at - .95, end ? at + .95 : at + 3.9, 1.3)) { add(SIDE_STOOP, at, 0, 0, 0, 1, 1, end ? 1 : -1, 0, stone); deep = 1.25; busy.push([end ? at - 3.9 : at - 1, end ? at + 1 : at + 3.9]); }
  } else if (!foot && room > 1.8 && clear(at - .7, at + .7, .8)) {
    add(t.STEP, at, 0, 0, 0, 1, 1, 1, luck(3), stone); busy.push([at - .8, at + .8]); deep = .8;
    // Rows without a high stoop, as Queens and outer Brooklyn have them: owners hung metal awnings over their doors, on some rows most of them did, each in a colour of his own.
    if (m !== 2 && high > 3.6 && luck(56) < ((row || luck)(57) < .5 ? .68 : .12)) add(t.HOOD, at, 0, 2.72, 0, 1.6, 1, 1, luck(58), pick(AWNINGS, luck(59)));
  }
  // The door itself, with what stands round it, is drawn even where there was no room for steps.
  const lamp = luck(48) < .62; if (!door) { } else if (foot > 0) add(kind, at, 0, foot, 0, 1, tall, 1.3, own((row || luck)(49) < .5, (row || luck)(50) < .4, lamp, paint), trim); else if (high > 3.4) add(kind === PEDIMENT ? BEAM : kind, at, 0, .3, 0, 1, 2.32, 1.02, own(0, 0, lamp, paint), trim);

  // Bays come in rows: a builder put the same front on several houses.
  const escape = v.tall > 12.5 && v.tall < 25 && t.hung(), rows = luckOf(floor(v.x / 48) + 3, floor(v.y / 48)) < .30; const [A, B, , out] = v.paved || [0, long, 0, 0]; yard = v.paved && out > 1.3 ? min(out - .16, room - 2, 12.5) : min(1.55, room - 2.1);
  if (foot > 0 && door && v.mates < 2 && n > 2.5 && floors > .5 && !escape && !shed && (row ? row(51) < (m === 2 ? .34 : m === 0 ? .16 : .26) : luck(51) < (rows ? .72 : m === 0 ? .05 : .10))) {
    const mid = end ? cx : long - cx, wide = min(2 * cx - .34, 3.9), F = floors < 5 && (row || luck)(52) < .6 ? floors : min(floors, 1 + floor((row || luck)(53) * 2)), tone = m === 0 ? trim : v.wall.map(c => c * .98); if (clear(mid - wide / 2, mid + wide / 2, 1)) {
      from = end ? 0 : n - 2; bays = 2; bay = F; const down = yard > 1.05 && room > 3.2; add(down ? BAY_FOOT : BAY_UNDER, mid, 0, down ? 0 : foot, 0, 1, 1, wide, own(0, 0, 0, luck(54)), tone); for (let q = 0; q < F; q++) add(BAY, mid, 0, foot + q * cy, 0, 1, cy, wide, own(0, 0, 0, luck(54)), tone); add(BAY_TOP, mid, 0, foot + F * cy, 0, 1, 1, wide, own(0, 0, 0, luck(54)), tone);
    }
  }

  // The sunken yard in front of the low floor, behind an iron fence.
  let fenced = 0; const curls = (row || luck)(55) < .5, rails = (a, b) => { if (b - a < .5 || !t.free(a, b, yard)) return false; const parts = max(1, round((b - a) / 1.25)), wide = (b - a) / parts; for (let q = 0; q < parts; q++) add(RAILS, a + (q + .5) * wide, yard, 0, 0, 1, 1, wide, own(q % 3 === 0, curls, 0, 0), iron); return true; };
  if ((deep > 2 || out > 2.4 && door) && yard > .8 && (row || luck)(5) < .93) {
    const left = rails(A + .08, at - 1.06), right = rails(at + 1.06, B - .08); if (left || right) fenced = yard; const edge = end ? A + .08 : B - .08, far = max(1, round(yard / 1.25)); if (end ? left : right) for (let q = 0; q < far; q++) add(RAILS, edge, yard * (q + .5) / far, 0, PI / 2, 1, 1, yard / far, own(1, curls, 0, 0), iron);
    if (!bay && v.mates < 2 && fenced) { const many = floor(luck(7) * 3.1), side = end ? 1 : -1; for (let q = 0; q < many; q++) { const s = (end ? at - 1.5 : at + 1.5) - side * q * .68; if (s > .4 && s < long - .4) add(t.BIN, s, .42 + luck(q + 30) * .1, 0, (luck(q + 8) - .5) * .3, 1, 1, 1, luck(q + 11), [.05, .055, .06]); } }
  }
  const id = homes.length; homes.length += HOME; [v.x, v.y, v.turn, long, high, foot, n, cx, cy, floors, seed, own3, pack(trim), from, bays, bay, (m) + (escape ? 8 : 0) + (shed ? 16 : 0) + (end ? 32 : 0) + (door ? 0 : 64), deep, fenced, room, A, B, v.sub, 0].forEach((q, i) => homes[id + i] = q);
}

/** Paving from the walls of a building out to where the sidewalk begins; in the yard of a row house often bluestone or brick. */
export function pave(add, v, rowhouse, luck) {
  const [a, b, from, to] = v.paved, kind = luck(60), deep = to - from; if (!rowhouse || deep > 14) return add(PAVING, (a + b) / 2, from, 0, 0, deep, 1, b - a, own(0, 0, 0, luck(61)), CONCRETE);
  add(PAVING, (a + b) / 2, from, 0, 0, deep, 1, b - a, kind < .46 ? own(1, 0, 0, luck(61)) : kind < .62 ? own(0, 1, 0, luck(61)) : own(0, 0, 0, luck(61)), kind < .46 ? BLUESTONE : kind < .62 ? OLD_BRICK : CONCRETE);
}

/** All small parts of a house as rows of `ROW` numbers, like those of front-places.js. `h` holds HOME numbers from `o` on. */
export function dress(h, o, ROW) {
  const [x, y, turn, long, high, foot, n, cx, cy, floors, seed, , trim, from, bays, bay, flags, deep, fenced, room, A, B, sub] = h.subarray(o, o + HOME), style = styleOf(1, sub, seed), { over } = style, nx = cos(turn), ny = sin(turn), tx = ny, ty = -nx, m = flags & 7, escape = flags & 8, shed = flags & 16, end = flags & 32, bare = flags & 64, out = [];
  const luck = q => luckOf(x * 1.7 + q * 9.1, y + long + q * 3.7), row = rowLuck(seed, sub) || luck, add = (kind, along, off, up, turned, sx, sy, sz, a, colour) => out.push(kind, x + tx * along + nx * off, y + ty * along + ny * off, up, turn + turned, sx, sy, sz, floor(a * 255.99), typeof colour === 'number' ? colour : pack(colour));
  const door = bare ? -9 : end ? n - 1 : 0, framed = over === LEDGE || over === HOOD || over === FRAMED, grand = over === HOOD ? row(70) < .8 : over !== LEDGE && row(70) < .3, gables = over === HOOD && grand && row(71) < .35, leafy = luck(72) < .36, blinds = m !== 2 && style.sash === 2 && cx > 1.9 && !escape && !bay && row(73) < .24, planks = pick([[.012, .025, .018], [.016, .022, .045], [.012, .012, .013], [.05, .012, .01], [.30, .31, .30]], luck(74)), tub = pick([[.55, .54, .50], [.014, .030, .020], [.23, .085, .045], [.016, .016, .018]], luck(75));
  for (let r = 0; r < floors; r++) for (let q = 0; q < n; q++) {
    const first = r === 0; if (first && q === door || bay > r && q >= from && q < from + bays) continue; const [L, R, LO, HI] = pane(style, q, n, r, floors, seed), W = (R - L) * cx, s = (q + (L + R) / 2) * cx, lo = foot + (r + (first && foot > 0 ? .10 : LO)) * cy, hi = foot + (r + HI - (foot > 0 && floors > 2.5 && r > floors - 1.5 ? .07 : 0)) * cy, tall = hi - lo; if (hi < 1.4 || lo < .3) continue;
    const up = r > floors - 1.5, arc = style.arch && (style.where === ALL || style.where === UPPERMOST && up || style.where === PARLOUR && (up || foot > 0 && first)) ? style.arch < .9 ? style.arch : min(W / 2, 1.15) : 0, rich = grand && r < 2, a = own(rich, gables && first, arc > 0, 0);
    if (framed) add(STONE, s, 0, lo, 0, 1, tall - arc, W, a, trim); if (arc > .2) add(ROUND, s, 0, hi - W / 2, 0, 1, W, W, a, trim); else if (arc && framed) add(FLATTER, s, 0, hi, 0, 1, 1, W, a, trim); else if (rich && over === HOOD && !escape) add(GABLE, s, 0, hi, 0, 1, 1, W, a, trim);
    if (blinds) add(SHUTTERS, s, 0, lo, 0, 1, tall, W, 0, planks); if (leafy && r < 2 && !escape && luck(80 + q + r * 9) < .75) add(BOX, s, .13, lo + .02, 0, 1, 1, W * .98, own(0, 0, 0, luck(76)), tub);
  }
  if (foot > 0) for (let q = 0; q < n; q++) { if (q === door || bay && q >= from && q < from + bays) continue; const s = (q + .5) * cx, tall = min(foot - .45, 1.95) - SILL; const [L, R] = pane(style, q, n, 0, floors, seed), W = (R - L) * cx; if (framed) add(STONE, s, 0, SILL, 0, 1, tall, W, own(0, 0, 0, 0), trim); if (!shed) add(GUARD, s, 0, SILL, 0, 1, tall, W, 0, IRON[0]); }
  if (high > 5 && (style.crown === 1 || style.crown === 2 || style.crown === 4)) { const many = max(1, floor(long / .82 + .5)), wide = long / many; for (let q = 0; q < many; q++) add(CORNICE, (q + .5) * wide, 0, high, 0, 1, 1, wide, own(q === 0, q === many - 1, 0, 0), trim); }
  if (shed) return new Float32Array(out);

  // Green things: pots at the foot of the stoop and in the yard, a bed behind the fence, ivy between the windows.
  const s = (bare ? -.6 : door + .5) * cx, side = end ? -1 : 1, clay = [.30, .115, .055], blue = [.05, .085, .16], tone = q => luck(q) < .72 ? clay : luck(q) < .86 ? [.10, .10, .105] : blue, pot = (along, off, q) => add(POT, along, off, 0, luck(q) * 6.28, .85 + .5 * luck(q + 1), .85 + .6 * luck(q + 2), .85 + .5 * luck(q + 1), own(luck(q + 3) < .55, luck(q + 4) < .45, luck(q + 5) < .5, luck(q + 6)), tone(q + 7));
  if (fenced) {
    const a = end ? A + .5 : s + 1.45, b = end ? s - 1.45 : B - .5, garden = fenced > 2.4; if (b > a) if (garden ? luck(77) < .72 : luck(77) < .30 && !bay) { const parts = max(1, round((b - a) / 1.25)); for (let q = 0; q < parts; q++) for (let row = 0; row < (garden ? fenced > 6 ? 4 : 2 : 1); row++) add(BED, a + (q + .5) * (b - a) / parts, fenced - .42 - row * .66, 0, 0, 1.1, .8 + .5 * luck(110 + q + row * 7) + row * .35, (b - a) / parts / 1.25, own(luck(78 + row) < .7, 0, 0, luck(79 + row)), clay); } else for (let q = 0, many = floor(luck(78) * 3.4); q < many; q++) pot(a + (b - a) * (q + .3 + .4 * luck(120 + q)) / max(1, many), fenced - .34 - .25 * luck(130 + q), 140 + q * 10);
    if (b > a && luck(79) < .42 && room - fenced > 2.4) for (let q = 0, many = 1 + floor(luck(170) * 2.4); q < many; q++) pot(a + (b - a) * (q + .5) / many, fenced + .30, 180 + q * 10);
  } else if (!foot) { if (!bare && luck(77) < .62) { pot(s + side * 1.25, .35, 140); if (luck(179) < .4) pot(s + side * 1.95, .33, 150); } }
  else if (!bay && room > 2.7 && luck(77) < .55) for (let q = 0; q < n - 1; q++) { const at = (end ? q : q + 2) * cx; if (at > .4 && at < long - .4 && Math.abs(at - s) > 1.5 && luck(200 + q) < .7) pot(at, .36 + .1 * luck(205 + q), 140 + q * 10); }   // against the wall, between the windows
  if (deep > 2 && luck(171) < .62) pot(s + side * 1.28, min(deep - .1, room - 1.75), 210);
  if (m !== 1 && !bay && !escape && n > 1.5 && luck(172) < .16) { const at = luck(173) < .5 ? (end ? 0 : n) * cx - (end ? -.75 : .75) : (end ? n - 1 : 1) * cx, up = min(high - 1.4, 3 + 6 * luck(174)); add(IVY, at, 0, 0, 0, 1, up, 1.5 + .6 * luck(175), own(0, 0, 0, luck(176)), clay); if (luck(177) < .5) add(IVY, at + (end ? 1 : -1) * .7, 0, 0, 0, 1, up * .55, 1.5, own(0, 0, 0, luck(178)), clay); }
  return new Float32Array(out);
}
