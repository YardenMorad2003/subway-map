// Builds the shapes of one square of the city away from the main thread.
import earcut from '../vendor/earcut.js';
import { Grown, bytes, facing, free } from './bytes.js';
import { leanFile } from './lean-file.js';
import { polygons, ring } from './cut.js';
import { STEP, axis, blocks, city, faces, folded, read, readTops, unfold, unfolded, unzip, wholly } from './shapes.js';
import { FINE, fill, lows, solids } from './hidden.js';
import { tiles } from './tiling.js';
import { outward, straighten } from './outward.js';
import { part as opened } from './parts.js';
import { casts } from './casts.js';
import { skyline } from './skyline.js';
import { FINE as SMALL, REACH, Reliefs } from './relief-shapes.js';
import { likely as usual, together } from './wall-styles.js';
import { tops as roofs } from './roof-shapes.js';
import { roads as ways, streets } from './street-shapes.js';
import { lanes as drives, middles, suburb } from './suburb-streets.js';
import { farCars } from './far-cars-data.js';
import { keep, places } from './front-places.js';
import { distant, great, plan, raised, strips } from './bridge-shapes.js';
import { lawns, piers } from './lawn-shapes.js';
import { spared } from './famous-list.js';
import { yards } from './yards.js';
import { ponds } from './ground-paint.js';
import { planted } from './suburb-trees.js';
import { SHINGLE, machines, pitched, rows } from './low-houses.js';
import { fronts as raisedFronts, pylon, raised as built, scanned } from './scanned.js';
import { onRoof, stepped } from './flat-roofs.js';
import { remade, unpacked } from './measured.js';
import { SHOPS, PLACE, Streets, brick, curbs, dressed, level, steep, towards } from './street-walls.js';

/** A growing list, and in the end a copy of just what it holds. */
class Row extends Grown {
  constructor(Kind, n = 4096) { super(Kind, n); }
  done() { const v = this.v.slice(0, this.length); this.end(); return v; }
}
const area = r => { let s = 0; for (let i = 0, n = r.length; i < n; i += 2) s += r[i] * r[(i + 3) % n] - r[(i + 2) % n] * r[i + 1]; return s / 2; };

// Wall materials, from tools/photo/looks.py: a palette of [red, green, blue, kind of wall], and which entry each building has.
let looks = { palette: [[196, 188, 176, 0]], by: {} };
const kinds = {}; const learn = v => { looks = v; for (const k in kinds) delete kinds[k]; v.palette.forEach((p, i) => (kinds[p[3]] ||= []).push(i)); };
const [BRICK, , , GLASS, SLAB, HOUSE, WORKS, , PANEL] = [0, 1, 2, 3, 4, 5, 6, 7, 8], scatter = (x, y) => { const v = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - Math.floor(v); };
/** A likely wall for a building without records, by its size. The same building always gets the same one. */
function likely(x, y, h, floor, suburb = false) {
  const a = scatter(x, y), b = scatter(y, x), kind = h < 13 ? floor < 420 ? HOUSE : floor < 900 && a < .6 ? BRICK : WORKS : h < 32 ? a < .55 ? BRICK : a < .8 ? SLAB : PANEL : a < .4 && !suburb ? GLASS : a < .75 ? SLAB : BRICK, of = kinds[kind];   // the glass towers out there are drawn one by one
  if (suburb && kind === HOUSE && of) { const clad = a > .16, some = of.filter(i => looks.palette[i][0] < looks.palette[i][2] * 1.45 === clad); return some[Math.floor(b * some.length)] ?? of[0]; }   // outside the city five of six houses have boards on their walls, not bricks
  return of ? of[Math.floor(b * of.length)] : 0;
}
/** Per corner: `spot` is a place at the building in whole metres (of the whole map in lists for all of it, where 16 bits end 33 km out), `wall` is red, green, blue, kind with how far along its wall it is (see Pile.corner in shapes.js); `look` is the way it faces (see axis() in shapes.js), foot (0) or top (1) of the wall, a number that differs per building, and six times its style with where the wall is, see PLACE in street-walls.js. */
// Boards on houses outside the city (wood, aluminium, vinyl) come in more colours than the palette of the city has: white and cream most often, then beige, greys, pale blue, yellow and green, now and then barn red, brown shingles or a dark grey. Large sheds and halls keep to white, cream, beige and grey (the first six).
// How often each comes is made up, from what such streets usually look like; which house gets which is chance. True colours, as in the palette: what a wall sends back of the light. [red, green, blue, kind, share].
const SIDING = [[226, 226, 222, .22], [222, 214, 194, .12], [205, 190, 165, .09], [176, 158, 134, .05], [190, 192, 192, .10], [150, 154, 156, .07], [176, 192, 206, .07], [112, 134, 156, .04], [226, 212, 160, .06], [158, 170, 148, .05], [84, 104, 86, .015], [116, 60, 52, .02], [112, 88, 68, .04], [92, 96, 100, .03], [214, 188, 172, .025]];
let own_ = null;   // the colour of the house being built, where it is not one of the palette
const sided = (at, x, y, size) => { const p = looks.palette[at]; if (!p || p[3] !== HOUSE || p[0] >= p[2] * 1.45) return null; const of = size > 260 ? SIDING.slice(0, 6) : SIDING; let a = scatter(x + 11, y + 5) * of.reduce((t, c) => t + c[3], 0); for (const c of of) if ((a -= c[3]) <= 0) return [c[0], c[1], c[2], HOUSE]; return null; };
const paint = (W, L, at, axis, foot, seed, way = 0, style = 0, place = 0) => { const p = own_ || looks.palette[at] || looks.palette[0], k = .93 + seed * .14; W.push(Math.min(255, p[0] * k), Math.min(255, p[1] * k), Math.min(255, p[2] * k), p[3] * 16 + way); L.push(axis, foot, seed * 255, style * 6 + place); };

const turned = r => { const out = []; for (let i = r.length - 2; i >= 0; i -= 2) out.push(r[i], r[i + 1]); return out; };
/** A colour for a kind of wall, of those in the palette that suit. */
const among = ([kind, , suits], a) => { const all = kinds[kind] || [0], some = all.filter(i => suits(looks.palette[i])), of = some.length ? some : all; return of[Math.floor(a * of.length * .999)]; };

/** `tiled`: a square of houses outside the city, in tiles. `tops` then has a byte for each roof from tools/photo/roofs.py, and `hues` their colours; `bare`: nothing on the roofs; `few`: with the least corners, for phones. `street`: what street-walls.js needs to give the houses their fronts; the walls are then kept for front-places.js. `doors`: further out, on which side each house has its door, two to a byte. `scan`: what the federal laser scan says of each house, see scanned.js. */
function buildings(list, ox, oy, known, tiled = false, few = false, tops = null, hues = null, bare = false, street = null, doors = null, scan = null) {
  const P = new Row(Float32Array), W = new Row(Uint8Array), L = new Row(Uint8Array), A = new Row(tiled ? Int16Array : Float32Array), parts = Array.from({ length: tiled ? 27 : 1 }, () => new Row(Uint32Array, 256)), third = v => Math.max(0, Math.min(2, v * 3 / 2000 | 0)); let I = parts[0], R = I; const own = known && bytes(known), sure = own?.length === list.length, outlines = tiled && list.map(b => ring(b, 2)), rowed = tiled && rows(outlines); if (tops?.length !== list.length) tops = null; if (street?.facts?.length !== list.length) street = null; if (scan?.length !== list.length) scan = null; const along = street?.lanes && new Streets(outlines.map(r => area(r) < 0 ? turned(r) : r), street.lanes), walls = [], fine = along && new Uint8Array(FINE * FINE), lids = (along || doors) && parts.map(() => new Row(Uint32Array, 256));   // lids: roofs, in lists of their own, since the program for walls close by leaves them out
  const lone = k => !rowed[k] && Math.abs(Math.abs(area(outlines[k])) - 130) < 90, usually = tiled && list.filter((b, k) => lone(k)).map(b => b[0] / 10).sort((a, b) => a - b), most = tiled && Math.max(9.5, 1.6 * (usually[usually.length >> 1] || 0));   // a small house that stands alone and is far taller than its neighbours was measured with the tree above it
  list.forEach((b, k) => {
    let h = tiled && lone(k) ? Math.min(b[0] / 10, most) : b[0] / 10, r = ring(b, 2), n = r.length / 2; const low = (b[1] || 0) / 10; if (n < 3 || h < 1) return;
    const on = scan?.tops?.[k], whole = on ? on.roof : scan?.[k]?.whole, before = whole && (on || scan[k].fronts?.length) && r.slice(), lifted = before && scan[k]?.fronts || []; if (whole) h = whole; let [X0, Y0] = r; const seen = scan?.[k] && !whole ? built(r, scan[k], scatter(r[0], r[1])) : null; if (seen) { r = seen.main.ring; n = 4; h = (seen.main.eaves + seen.main.high) / 2; }   // the main block takes the place of the outline
    if (area(r) < 0) { for (let i = 0, j = n - 1; i < j; i++, j--) for (const o of [0, 1]) { const t = r[i * 2 + o]; r[i * 2 + o] = r[j * 2 + o]; r[j * 2 + o] = t; } }
    if (!seen) [X0, Y0] = r;   // its colours and all else that chance decides hang on this corner
    const wings = on && whole ? stepped(before, on, h, scatter(X0, Y0)) : null; if (wings) { r = wings.ring; n = r.length / 2; }   // a large flat roof: what the scan saw on it, and the outline without its lower wings
    const wall = q => wings ? wings.from.indexOf(q) : area(before) < 0 ? (2 * n - 2 - q) % n : q;   // which wall of `r` that one of the outline is now
    if (tiled) { const q = (h > 18 ? 0 : h > 13 || Math.abs(area(r)) > 250 ? 9 : 18) + third(X0) + third(Y0) * 3; I = parts[q]; R = lids ? lids[q] : I; }
    const q = P.length / 3, tone = axis(r.filter((_, i) => i % 2 < 1), r.filter((_, i) => i % 2)) * 255, seed = scatter(X0, Y0), facts = street ? street.facts[k] : 0, town = street && (!street.only || facts & 4), faced = along && town && !low && h > 2.4 ? along.of(r, facts & 4, street.only && facts & 4 && Math.abs(area(r)) > 1500 ? 110 : undefined, facts & 4 && lifted.length ? new Set(lifted.filter(g => g.deep < 9).map(g => wall(g.edge))) : null) : doors && !low && h > 2.4 && Math.abs(area(r)) > 45 ? towards(r, doors[k >> 1] >> (k & 1) * 4 & 15) : null, suited = town ? dressed(facts, h, Math.abs(area(r)), faced?.wide, street.brick, scatter(X0 + 3, Y0), scatter(Y0, X0 + 7), !!street.only) : null, at = suited ? among(suited, scatter(Y0, X0)) : sure ? own[k] : likely(X0, Y0, h, Math.abs(area(r)), tiled && !rowed[k]), style = suited ? suited[1] : usual(looks.palette[at]?.[3] ?? 0, h, scatter(Y0, X0 + 7));
    own_ = tiled && h < 13 ? sided(at, X0, Y0, Math.abs(area(r))) : null;
    const size = Math.abs(area(r)), slant = facts && steep(facts) && size < 240, house = (looks.palette[at]?.[3] === HOUSE || slant && suited) && h < 13 && !rowed?.[k], sign = tops ? tops[k] >> 5 : 0, hue = hues && tops ? hues[tops[k] & 31] : null, even = town && level(facts, h, size) || sign === 3 && h > 7 && !slant || hue && size > 45 && hue[0] + hue[1] + hue[2] > 520, /* white is a coat on a flat roof */ roof = seen ? seen.main.flat && !seen.parts.length ? null : { eaves: seen.main.eaves, lid: seen.main.flat, slopes: seen.slopes, gables: seen.gables, bits: seen.bits } : tiled && !few && house && !even && !whole ? pitched(r, h, seed, sign, size) : null;
    const gable = !roof && (!tiled || few) && house && n === 4 && h > 4.5, top = roof ? roof.eaves : gable ? h * .7 : h;
    if (seen && faced) for (const p of seen.parts) for (let i = 0; i < 4; i++) {   // a porch or a wing before the wall with the door: it gets the door
      const e = (i + 1) % 4, l = Math.hypot(r[e * 2] - r[i * 2], r[e * 2 + 1] - r[i * 2 + 1]) || 1, x = (r[i * 2] + r[e * 2]) / 2 + (r[e * 2 + 1] - r[i * 2 + 1]) / l * .6, y = (r[i * 2 + 1] + r[e * 2 + 1]) / 2 - (r[e * 2] - r[i * 2]) / l * .6;
      if (faced.walls[i] && p.eaves > 2.1 && covers(p.ring, x, y)) { (p.walls ||= [0, 0, 0, 0])[i] = faced.walls[i]; faced.walls[i] = 0; }
    }
    const spot = [Math.round(X0 - ox), Math.round(oy - Y0)]; if (fine && !low) fill(fine, r.filter((_, i) => i % 2 < 1).map(v => v * 10), r.filter((_, i) => i % 2).map(v => v * 10), top * 10);
    if (along && town) { const p = own_ || looks.palette[at], g = .93 + seed * .14, kind = p[3], rgb = [0, 1, 2].map(q => Math.floor(Math.min(255, p[q] * g))), all = (r, n, top, faced) => { for (let i = 0; i < n; i++) { const e = (i + 1) % n, f = faced?.[i] || 0; walls.push(r[i * 2], r[i * 2 + 1], r[e * 2], r[e * 2 + 1], top, kind + style / 32, Math.floor(seed * 255), f, ...spot, ...rgb, k); } }; all(r, n, top, faced?.walls); if (seen) for (const p of seen.parts) if (p.walls) all(p.ring, 4, p.eaves, p.walls); }
    const apart = (i, r, n, top, place, low = 0) => {   // a wall that differs from its neighbours has corners of its own; a tower on a wide base (`low`) has windows, a low top part none
      const o = P.length / 3; for (const [e, way] of [[i, 1], [(i + 1) % n, 7]]) { const x = r[e * 2] - ox, z = -(r[e * 2 + 1] - oy); A.push(...spot, ...spot); P.push(x, low, z, x, top, z); paint(W, L, at, tone, !low ? 0 : top - low > 6 ? Math.round(low / top * 255) : 255, seed, way, style, place); paint(W, L, at, tone, 255, seed, way, style, place); } I.push(o, o + 2, o + 1, o + 1, o + 2, o + 3);
    };
    const mark = i => PLACE[faced.walls[i]]; if (faced && along && town) for (let i = 0; i < n; i++) apart(i, r, n, top, mark(i));
    else {
      for (let i = 0; i < n; i++) {
        const x = r[i * 2] - ox, z = -(r[i * 2 + 1] - oy); A.push(...spot, ...spot);
        P.push(x, low, z, x, top, z); const way = n % 2 ? 0 : i % 2 ? 7 : 1; paint(W, L, at, tone, 0, seed, way, style); paint(W, L, at, tone, 255, seed, way, style);
        const a = q + i * 2, c = q + ((i + 1) % n) * 2; if (!faced?.walls[i] && (!seen || seen.main.open[i])) I.push(a, c, a + 1, a + 1, c, c + 1);
      }
      if (faced) for (let i = 0; i < n; i++) if (faced.walls[i]) apart(i, r, n, top, mark(i));
    }
    if (seen) for (const p of seen.parts) for (let i = 0; i < 4; i++) if (p.open[i]) apart(i, p.ring, 4, p.eaves, PLACE[p.walls?.[i] || 0]);
    if (wings) for (const p of wings.wings) for (let i = 0, m = p.ring.length / 2; i < m; i++) apart(i, p.ring, m, p.top, PLACE[0], p.low);
    if (gable) {   // a pitched roof, its ridge along the longer side
      const c = i => [r[i * 2 % 8] - ox, r[i * 2 % 8 + 1] - oy], len = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]), s = len(c(0), c(1)) > len(c(1), c(2)) ? 1 : 0, mid = i => { const a = c(i), b = c(i + 1); return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; }, v = i => q + ((i % 4) * 2) + 1, e = q + 8;
      for (const m of [mid(s), mid(s + 2)]) { A.push(...spot); P.push(m[0], h, -m[1]); paint(W, L, at, tone, 255, seed, 4, style); }
      I.push(v(s), v(s + 1), e, v(s + 2), v(s + 3), e + 1, v(s + 1), v(s + 2), e + 1, v(s + 1), e + 1, e, v(s + 3), v(s), e, v(s + 3), e, e + 1); return;
    }
    if (!tiled || few) { for (const t of earcut(r)) I.push(q + t * 2 + 1); return; }
    // Roofs with a colour of their own, and so with corners of their own.
    const coat = hue || tile(roof, seed), shade = .94 + .12 * scatter(Y0, X0), put = (x, y, z, tint = coat) => { A.push(...spot); P.push(x - ox, z, oy - y); W.push(Math.min(255, tint[0] * shade), Math.min(255, tint[1] * shade), Math.min(255, tint[2] * shade), SHINGLE * 16); L.push(tone, 255, seed * 255, style * 6); return P.length / 3 - 1; };
    if (!roof || roof.lid) { const o = P.length / 3; for (let i = 0; i < n; i++) put(r[i * 2], r[i * 2 + 1], top); for (const t of n === 4 ? SQUARE : earcut(r)) R.push(o + t); }
    if (roof) for (const [a, b, c, d, e, f, hip] of roof.slopes) { const A = put(...a), B = put(...b), C = put(...c), D = put(...d), E = put(...e), F = put(...f); R.push(A, B, F, A, F, E, C, D, E, C, E, F); if (hip) R.push(D, A, E, B, C, F); }
    const front = lifted.length ? raisedFronts(before, lifted, h, seed, q => (facts & 4) > 0 && faced?.walls[wall(q)] === SHOPS) : null;   // what stands above the edge of a flat roof
    if (roof || front) for (const g of (roof || front).gables) { const o = P.length / 3; g.forEach(([x, y, z], i) => { A.push(...spot); P.push(x - ox, z, oy - y); paint(W, L, at, tone, 255, seed, [1, 7, 4][i], style); }); I.push(o, o + 1, o + 2); }
    const post = !few && faced?.post && size > 500 && h < 14 ? pylon(faced.post, Math.round(faced.wide / 9), seed) : null; if (front) for (const [corners, faces, rgb] of front.bits) { const o = P.length / 3; for (const c of corners) put(...c, rgb || coat); for (const v of faces) R.push(o + v); }
    if (wings) for (const p of wings.wings) { const o = P.length / 3; for (let i = 0; i < p.ring.length; i += 2) put(p.ring[i], p.ring[i + 1], p.top); for (const t of earcut(p.ring)) R.push(o + t); }
    if (!bare || seen || wings) for (const [corners, faces, rgb] of wings ? wings.bits : bare ? seen.bits : roof ? seen?.main.flat ? [...roof.bits, ...machines(r, top, seed, size)] : roof.bits : machines(r, top, seed, size)) { const o = P.length / 3; for (const c of corners) put(...c, rgb || coat); for (const v of faces) R.push(o + v); }
    if (post) { spot[0] = Math.round(faced.post[0] - ox); spot[1] = Math.round(oy - faced.post[1]); for (const [corners, faces, rgb] of post) { const o = P.length / 3; for (const c of corners) put(...c, rgb); for (const v of faces) R.push(o + v); } }   // last, as it stands on ground of its own
  });
  if (along) keep(street.cell + '_m', new Float32Array(walls));
  const out = { position: P.done(), wall: W.done(), look: L.done(), spot: A.done() }; if (!tiled) return { ...out, index: I.done() };
  // In 3 x 3 tiles, as Pile.done() in shapes.js; there is no fuller shape for close by.
  const upright = lids && new Uint32Array(27); if (lids) parts.forEach((l, q) => { upright[q] = l.length; for (const v of lids[q].done()) l.push(v); });   // how many of each list are walls
  const count = (from, to) => parts.slice(from, to).reduce((n, l) => n + l.length, 0), index = new (P.length < 196608 ? Uint16Array : Uint32Array)(count(0, 27)), tiles = new Float32Array(9 * 14); let at = 0;
  for (let t = 0; t < 9; t++) tiles.set([Infinity, Infinity, -Infinity, -Infinity, 0], t * 14); parts.forEach((l, q) => { const t = q % 9 * 14; l = l.done(); index.set(l, at); tiles[t + 5 + (q / 9 | 0) * 2] = at; tiles[t + 6 + (q / 9 | 0) * 2] = l.length; at += l.length; for (const v of l) { const x = out.position[v * 3], y = -out.position[v * 3 + 2]; tiles[t] = Math.min(tiles[t], x); tiles[t + 1] = Math.min(tiles[t + 1], y); tiles[t + 2] = Math.max(tiles[t + 2], x); tiles[t + 3] = Math.max(tiles[t + 3], y); tiles[t + 4] = Math.max(tiles[t + 4], out.position[v * 3 + 1]); } });
  const made = { ...out, index, tall: count(0, 9), big: count(0, 18), far: at, tiles, ...fine && { low: lows(fine) }, ...upright && { front: upright } }; if (few || !at) return made;
  // Once more the tall ones, and those with the big ones, their walls by the way they face, for views from afar and shadows: see Pile.done() in shapes.js.
  const both = [made.tall, made.big].map(n => facing(out.position, [index.subarray(0, n)])); made.index = new index.constructor(at + made.tall + made.big); made.index.set(index); [made.turned, made.turned2] = both.map(({ list, starts, rest }) => { const from = at; made.index.set(list, at); made.index.set(rest, at += list.length); at += rest.length; return [...starts, list.length + rest.length].map(v => v + from); }); return made;
}

const SQUARE = [0, 1, 2, 0, 2, 3];
/** A made-up colour for a roof no photo tells us about: shingles in grey, black or brown, and on flat ones tar, gravel or a white coat. */
const SHINGLES = [[112, 110, 108], [84, 84, 86], [134, 128, 120], [104, 90, 80], [70, 70, 73], [146, 140, 134], [120, 96, 84]], FLAT = [[92, 91, 90], [150, 147, 142], [116, 112, 106], [196, 196, 194], [74, 74, 76]];
const tile = (roof, seed) => { const of = roof ? SHINGLES : FLAT; return of[Math.floor((seed * 53.7 % 1) * of.length)]; };

/** All other buildings, as tools/tight.py packs them. `tops`: the roofs of this square, see tools/photo/roofs.py. */
/** The outlines of a square's houses, and of those from the squares around it, as far as they are in the same file, that reach over its border: no tree grows through a large roof there. */
const about = async (file, cell) => {
  const [i, j] = cell.split('_').map(Number), out = []; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { const raw = file[`${i + a}_${j + b}`]; if (!raw) continue; for (const h of blocks(await unzip(raw))) {
    const r = ring(h, 2); if (!a && !b) { out.push(r); continue; } let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (let q = 0; q < r.length; q += 2) { r[q] += a * 2000; r[q + 1] += b * 2000; x0 = Math.min(x0, r[q]); x1 = Math.max(x1, r[q]); y0 = Math.min(y0, r[q + 1]); y1 = Math.max(y1, r[q + 1]); }
    if (x1 > 0 && x0 < 2000 && y1 > 0 && y0 < 2000) out.push(r); } } return out; };
const packed = (b, few, bare, tops, hues, street, doors, scan) => buildings(b ? blocks(b) : [], 0, 0, null, true, few, tops, hues, bare, street, doors, scan);
const covers = (r, x, y) => { for (let i = 0; i < 8; i += 2) { const e = (i + 2) % 8; if ((r[e] - r[i]) * (y - r[i + 1]) - (r[e + 1] - r[i + 1]) * (x - r[i]) < 0) return false; } return true; };   // whether a corner-to-corner box holds a place

/** Ready-made 3D shapes: landmark towers and bridges, joined into one. */
/** Heights of a landmark's top and of the foot of its spire, the part less than 14 m across, which gets no windows. Bridges are all spire. */
function spire(v) {
  const order = Array.from({ length: v.length / 3 }, (_, k) => k * 3).sort((a, b) => v[b + 2] - v[a + 2]); let w = 1e9, e = -1e9, s = 1e9, n = -1e9;
  for (const k of order) { w = Math.min(w, v[k]); e = Math.max(e, v[k]); s = Math.min(s, v[k + 1]); n = Math.max(n, v[k + 1]); if (Math.min(e - w, n - s) > 140) return [v[order[0] + 2], v[k + 2]]; }
  return [v[order[0] + 2], -1];
}
function models(list, known) {
  const P = [], W = [], L = [], A = [], I = [], own = known && bytes(known); let n = 0;
  for (const { x, y, v, i } of list) {
    own_ = null; const q = P.length / 3, at = own?.length === list.length ? own[n] : 0, [top, crown] = spire(v), style = usual(looks.palette[at]?.[3] ?? 0, top / 10, scatter(x, y)); n++; for (let k = 0; k < v.length; k += 3) { P.push((x + v[k]) / 10, v[k + 2] / 10, -(y + v[k + 1]) / 10); A.push(Math.round(x / 10), Math.round(-y / 10)); paint(W, L, at, 172, v[k + 2] > crown ? 255 : Math.max(0, v[k + 2]) / top * 255, .5, 0, style); }
    for (const t of i) I.push(q + t);
  }
  return { position: new Float32Array(P), wall: new Uint8Array(W), look: new Uint8Array(L), spot: new Float32Array(A), index: new Uint32Array(I), high: tops(P, I) };
}
/** Famous buildings from tools/icons: flat faces, one after another, each a style, a number of corners and the corners in steps of 5 cm. Style 0 is a roof with the photo on it. Also where their walls meet the ground, for shops.js: [x, y of one end, way along it, length, colour] over and over; and the ground floors of tools/icons/ground.py apart from these, with their outer side to the left: also height, width of a bay, what it is, whose. */
const LAID = [];
/** The tone for the stone of a ground floor that shops.js builds near the eye: of the wall's and the sills' tone the darker one. With the wall's tone alone, a house whose pattern shows mostly sills turned from grey to cream at its foot when one flew down to it (job 218). */
/** From the lowest to the highest corner of a face. */
const rises = (F, m) => { let lo = 1e9, hi = -1e9; for (let i = 1; i < m; i += 3) { if (F[i] < lo) lo = F[i]; if (F[i] > hi) hi = F[i]; } return hi - lo; };
const footTone = s => { const wall = s[8] * .3 + s[9] * .59 + s[10] * .11, sill = s[12] * .3 + s[13] * .59 + s[14] * .11; return sill < wall ? s.slice(12, 15) : s.slice(8, 11); };   // the corners of one face laid flat, for earcut: one list for all faces   // the corners of one face laid flat, for earcut: one list for all faces
function icons({ styles, list, base = { first: 1e9 } }, v, few) {
  const axes = few ? null : new Float32Array(list.length), about = few ? null : [], cut = few ? null : [];   // for outward(): the ways the sides of each building look, its faces, and where their triangles begin
  const names = [], ends = [], ground = [], lobby = [], plain = [], feet = few ? null : []; const last = base.kinds ? base.first + base.kinds.length : 1e9; let at = 0, N = 0, T = 0, widest = 0;   // from style `last` on: parapets, and what else tools/icons/rims.py and tops.py put on roofs
  let most_ = 0; for (const [, , , , faces] of list) { most_ = Math.max(most_, faces); for (let f = 0; f < faces; f++) { const n = v[at + 1]; N += n; T += n * 3; widest = Math.max(widest, n); at += 2 + n * 3; } }   // counted first, so that no list has to grow
  const P = new Float32Array(N * 3), W = new Uint8Array(N * 4), L = new Uint8Array(N * 4), A = new Float32Array(N * 2), I = new Uint32Array(T), fine = new Uint8Array(N), home = few ? null : new Uint16Array(N), F = new Float64Array(widest * 3 + 3), whole = new Int32Array(most_); let q = 0, t = 0; at = 0;   // fine: 2 for corners of parapets, which phones leave out, 1 for strips narrower than 80 cm; nobody sees either from far away, nor those marked 3, narrower than 2.5 m and of less than 16 square metres, from further still, nor 4, 5 m and 40, from the other end of the city, but for the tops of towers. Not where a building consists of them
  // home: the number of its building in the list, and one; feet: where its walls meet the ground, [number, x and y of both ends, the way it faces] over and over: with hills a drawn building stands on one level as a whole, see homes() in hills.js.
  for (const [name, ox, oy, tall, faces] of list) { const from = q, whim = (scatter(Math.round(ox), Math.round(oy)) % 1 + 1) % 1; let strips = 0, middling = 0, wider = 0, area = 0, told = 0; wholly(v, at, faces, styles, whole); for (let f = 0; f < faces; f++) {
    const id = v[at++], n = v[at++], m = n * 3, style = styles[id]; let nx = 0, ny = 0, nz = 0, least = 1e9, most = -1e9, peak = 0, foot = 1e9, most2 = 0, long = 0;
    for (let i = 0; i < m; i += 3, at += 3) { F[i] = ox + v[at] / 20; const h = F[i + 1] = v[at + 2] / 20; F[i + 2] = -oy - v[at + 1] / 20; if (h > peak) peak = h; if (h < foot) foot = h; } if (whole[f]) peak = whole[f] / 20; F[m] = F[0]; F[m + 1] = F[1]; F[m + 2] = F[2];   // the first corner once more at the end; peak: the top of its wall, to say how far below it each corner is, see styled()
    for (let i = 0; i < m; i += 3) { const x = F[i], y = F[i + 1], z = F[i + 2], X = F[i + 3], Y = F[i + 4], Z = F[i + 5], a = x - X, b = y - Y, c = z - Z, l = a * a + b * b + c * c; nx += b * (z + Z); ny += c * (x + X); nz += a * (y + Y); if (l > most2) most2 = l; }
    long = Math.sqrt(most2); let tx = -nz, tz = nx; const l = Math.sqrt(tx * tx + tz * tz) || 1, size = Math.sqrt(nx * nx + ny * ny + nz * nz); tx /= l; tz /= l; for (let i = 0; i < m; i += 3) { const u = (F[i] - ox) * tx + (F[i + 2] + oy) * tz; if (u < least) least = u; if (u > most) most = u; }
    const bay = style[0], bays = Math.max(1, Math.round((most - least) / bay)); let fit = (most - least) / bays / bay, by = 0; if (id < base.first && (bays > 3 || style[3] < -2) && Math.abs(ny) < .1 * size) { by = together(style, whim, most - least); if (by) { const m = by > 2 ? 4 : by + 1; fit = (most - least) / Math.max(1, Math.round((most - least) / bay / m)) / m / bay; } }
    if (fit < (style[19] > .5 ? .02 : .45)) fit = 0; fit = Math.min(3.98, fit);   // whole bays fill the wall
    const wide = Math.floor(fit * 64), rest = Math.min(63, Math.round((fit * 64 - wide) * 64)) * 4 + by, skew = Math.abs(ny) > .97 * size, way = Math.round(Math.atan2(nz, nx) / Math.PI * 128 + 256) & 255;   // way: where it faces, for city.js
    for (let i = 0; i < n; i++) { const k = q + i, f = i * 3, w = k * 4; P[k * 3] = F[f]; P[k * 3 + 1] = F[f + 1]; P[k * 3 + 2] = F[f + 2]; A[k * 2] = ox + tx * least; A[k * 2 + 1] = -oy + tz * least; W[w] = id ? wide : 176; W[w + 1] = id ? rest : 171; W[w + 2] = id ? way : 162; W[w + 3] = id ? 160 : 144; L[w] = skew ? 236 : 225; L[w + 1] = Math.min(255, (peak - F[f + 1]) / 2); L[w + 2] = id & 255; L[w + 3] = id >> 8; }
    if (feet && foot < .01 && Math.abs(ny) < .3 * size) for (let i = 0; i < m; i += 3) if (F[i + 1] < .01 && F[i + 4] < .01) feet.push(names.length, F[i], -F[i + 2], F[i + 3], -F[i + 5], nx / l, -nz / l);
    if (id && Math.abs(ny) < .1 * size) { let a = 1e9, b = -1e9, low = 1e9, top = 0; for (let i = 0; i < m; i += 3) { const u = (F[i] - ox) * tx + (F[i + 2] + oy) * tz, h = F[i + 1]; if (h < low) low = h; if (h > top) top = h; if (h < 1) { if (u < a) a = u; if (u > b) b = u; } } if (low < .6 && top > 3.2 && b - a > 3) { const o = (F[0] - ox) * -tz + (F[2] + oy) * tx; const row = [ox + tx * a - tz * o, oy - tz * a - tx * o, tx, -tz, b - a, ...footTone(styles[id])]; if (id >= base.first && styles[id][2] < 3) lobby.push(...row, top, bay, +base.kinds[id - base.first], names.length); else { ground.push(...row); plain.push(peak, names.length, style[2], style[0], style[1], style[5] - style[4], style[6] * style[1], style[11]); } } }
    { const size_ = size / 2; if (id >= last && size_ < 1.6 * long) { if (few) continue; fine.fill(2, q, q + n); } else { area += size_; if (size_ < .8 * long) { strips += size_; fine.fill(1, q, q + n); } else if (tall < 100 || foot < .88 * tall) { if (size_ < 2.5 * long && size_ < 16) { middling += size_; fine.fill(3, q, q + n); } else if (size_ < 5 * long && size_ < 40) { wider += size_; fine.fill(4, q, q + n); } } } }
    if (about && (fine[q] === 1 || fine[q] === 2) && size > 5) { const up = rises(F, m); if (up > 8 && size > .6 * up) fine.fill(0, q, q + n); }   // a strip as high as a house and wider than 30 cm is no trifle: without it one would look through the house now that its back is not drawn (35XV)
    if (about && fine[q] !== 2) { const up = Math.abs(ny) > .1 * l ? 0 : Math.abs(ny) < .02 * l && size > .2 ? 1 : 2; if (up < 2 && (up || fine[q] !== 1)) { const o = told++ * 6; about[o] = q; about[o + 1] = n; about[o + 2] = nx; about[o + 3] = ny; about[o + 4] = nz; about[o + 5] = up; cut[o / 6] = t; } }
    if (n < 5) for (let i = 2; i < n; i++) { I[t++] = q; I[t++] = q + i - 1; I[t++] = q + i; }
    else { const level = Math.abs(ny) > Math.max(Math.abs(nx), Math.abs(nz)), a = level ? 0 : Math.abs(nx) > Math.abs(nz) ? 2 : 0, b = level ? 2 : 1; LAID.length = 0; for (let i = 0; i < m; i += 3) LAID.push(F[i + a], F[i + b]); const cut = earcut(LAID); for (let k = 0; k < cut.length; k++) I[t++] = q + cut[k]; }
    q += n;
  } const few1 = strips <= .06 * area, few3 = strips + middling <= .25 * area, few4 = strips + middling + wider <= .4 * area; if (!few1 || !few3 || !few4) for (let i = from; i < q; i++) { let k = fine[i]; if (k === 1 && !few1) k = 3; if (k === 3 && !few3) k = 4; if (k === 4 && !few4) k = 0; fine[i] = k; } if (about) axes[names.length] = outward(P, about, told * 6, (f, side, round) => { const a = about[f * 6], n = about[f * 6 + 1]; if (side >= 0) for (let i = a; i < a + n; i++) fine[i] |= side + 1 << 3; straighten(P, I, cut[f], t, a, n, round ? -about[f * 6 + 2] : about[f * 6 + 2], round ? -about[f * 6 + 4] : about[f * 6 + 4]); }) ?? 0;   /* the shadow maps draw backs only, so each of its triangles must go round as the wall looks: in the data one wall in eight does not, and earcut turns those with five corners and more as it likes */ if (home) home.fill(names.length + 1, from, q); names.push(name); ends.push(t); }   // which triangles are whose, for famous.js
  const index = I.slice(0, t); free(I); return { names, ends, ground: new Float32Array(ground), lobby: new Float32Array(lobby), plain: new Float32Array(plain), position: P, wall: W, look: L, spot: A, index, fine, axes, home, feet: feet && new Float32Array(feet), high: few ? tops(P, index) : null, styles };
}
/** The same for phones, already in tiles: one square of 700 m, or 1,400 m where there is little, after the other, each building whole, so that the lists in between stay small and can be let go of at once. Each square is sent as soon as it is ready, but no more than the page can hand on to the graphics card, see portion(). */
async function iconsLean({ styles, list, base }, fd, send) {
  const squares = new Map(), out = { names: [], tiles: [] }, ground = [], lobby = [], high = []; let at = 0;
  list.forEach((l, i) => { const k = Math.floor(l[1] / 700) + '_' + Math.floor(l[2] / 700); let q = squares.get(k); if (!q) squares.set(k, q = { list: [], parts: [], n: 0 }); q.list.push(l); q.parts.push(i); q.n += fd.size[i]; });   // parts: which buildings, unfolded only when their square's turn comes
  const wide = new Map(); for (const [k, q] of squares) { const w = k.split('_').map(v => Math.floor(v / 2)).join('_'); (wide.get(w) || wide.set(w, []).get(w)).push(q); }
  const some = [...wide.values()].flatMap(l => l.reduce((n, q) => n + q.n, 0) > 2e5 ? l : [{ list: l.flatMap(q => q.list), parts: l.flatMap(q => q.parts), n: l.reduce((n, q) => n + q.n, 0) }]);   // 200,000 numbers are about 55,000 corners, which 16 bits can still count
  for (const q of some) {
    const own = new Int16Array(q.n); let n = 0; for (const i of q.parts) n = unfold(fd, i, own, n); const g = icons({ styles, list: q.list, base }, own, true); free(own); for (let i = 11; i < g.lobby.length; i += 12) g.lobby[i] += out.names.length;
    out.names.push(...q.list.map(l => l[0])); ground.push(g.ground); lobby.push(g.lobby); for (let i = 0; i < g.high.length; i += 3) high.push(((g.high[i] + 32768) * 65536 + g.high[i + 1] + 32768) * 16384 + Math.round(g.high[i + 2] * 20)); const part = { tiles: tiles(g, Infinity, true) }; if (q === some[0]) part.styles = styles; await send(part);
  }
  const joined = lists => { const all = new Float32Array(lists.reduce((n, l) => n + l.length, 0)); let n = 0; for (const l of lists) { all.set(l, n); n += l.length; } return all; }, sorted = Float64Array.from(high).sort(), tops = []; out.ground = joined(ground); out.lobby = joined(lobby);
  for (let i = 0; i < sorted.length; i++) { const k = Math.floor(sorted[i] / 16384); if (i + 1 < sorted.length && Math.floor(sorted[i + 1] / 16384) === k) continue; tops.push(Math.floor(k / 65536) - 32768, k % 65536 - 32768, (sorted[i] % 16384) / 20); } out.high = Int16Array.from(tops); return out;
}
/** Where these towers stand, in steps of STEP metres, and how high: [x, y, metres] over and over, sorted by x and then y. City.over() looks there. */
function tops(P, I) {
  const at = new Map(), of = v => Math.round(v * 20) / 20, X = k => of(P[k * 3]) / STEP - .5, Y = k => -of(P[k * 3 + 2]) / STEP - .5, H = k => of(P[k * 3 + 1]); for (let t = 0; t < I.length; t += 3) {
    const a = I[t], b = I[t + 1], c = I[t + 2], ax = X(a), ay = Y(a), bx = X(b), by = Y(b), cx = X(c), cy = Y(c), up = Math.max(H(a), H(b), H(c)), size = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay); if (Math.abs(size) < 1e-3) continue;
    for (let x = Math.ceil(Math.min(ax, bx, cx)); x <= Math.max(ax, bx, cx); x++) for (let y = Math.ceil(Math.min(ay, by, cy)); y <= Math.max(ay, by, cy); y++) {
      const u = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / size, v = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / size; if (u < 0 || v < 0 || u + v > 1) continue; const k = (x + 32768) * 65536 + y + 32768; if (up > (at.get(k) || 0)) at.set(k, up);
    }
  }
  const out = new Int16Array(at.size * 3); let o = 0; for (const k of Float64Array.from(at.keys()).sort()) { out[o++] = Math.floor(k / 65536) - 32768; out[o++] = k % 65536 - 32768; out[o++] = at.get(k); } return out;
}

// Each building file holds a block of 3 x 3 squares, 6 x 6 or 12 x 12; keep the last few so neighbours load at once, on phones fewer: each can take 2.5 MB.
const packs = new Map(); let most = 12;
function load(url) {
  let p = packs.get(url); packs.delete(url);
  if (!p) { p = fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }); p.catch(() => packs.delete(url)); }
  packs.set(url, p); if (packs.size > most) packs.delete(packs.keys().next().value);
  return p;
}

/** Is this the file of the large houses alone, which are seen from afar? */
const large = url => /\/f\/[^/]*$/.test(url);
/** What street-walls.js needs for a square: the byte of each house from site/data/fronts-nj.json, the share of brick among them, and the streets. */
async function town(file, cell, url, lanes) { const all = file && await load(file).catch(() => null), own = all?.[large(url) ? cell + 'f' : cell]; if (!own) return null; const facts = await unzip(own), near = all[cell] ? await unzip(all[cell]) : facts; return { cell, facts, brick: all.only ? .35 : brick(near), lanes: large(url) ? null : lanes, only: !!all.only }; }   // only: in the suburbs just the houses with a shop are known (tools/suburbs/shops.py), the others stay as they were
/** The bytes for the roofs of a square, and what colours they stand for. */
async function colours(file, cell, url) { const all = file && await load(file).catch(() => null), own = all?.[large(url) ? cell + 'f' : cell]; return own ? [await unzip(own), all.palette] : []; }

/** On which side the houses of a square further out have their door, from site/data/e/; empty where nothing is known, null where nobody asked, as on phones. */
async function doorsOf(file, cell) { const own = file && (await load(file).catch(() => null))?.[cell]; return own ? unzip(own) : file ? new Uint8Array(0) : null; }

/** What the laser scan says of the houses of a square, from site/data/q/. */
async function shapesOf(file, cell, url) { const all = file && await load(file).catch(() => null), key = large(url) ? cell + 'f' : cell, own = all?.[key]; if (!own) return null; const shapes = scanned(await unzip(own)), more = all[key + 't'] && onRoof(await unzip(all[key + 't'])); if (more?.length === shapes.length) shapes.tops = more; return shapes; }

/** Triangles made ahead of time, for the one file that needs them, see cut.js. */
async function cuts(url) { if (!/wide\.json$/.test(url)) return null; const all = await fetch(url.replace('.json', '-cut.json')).then(r => r.ok ? r.json() : null).catch(() => null); for (const k in all) all[k] = await unzip(all[k]); return all; }

let materials = null; const spans = new Map();
/** What stands on this square's hand-drawn buildings, or null where the scan of roofs was not read. */
let standing = null; const allTops = looks => standing ||= load(looks.replace('looks.json', 'tops.json')).catch(() => ({})), onTowers = async (looks, cell) => { const f = await allTops(looks); return f[cell] ? readTops(await unzip(f[cell])) : null; };
/** Gives back a square's numbers once its shapes are made. */
const spent = (d, b) => { for (const k in d) free(d[k]); free(b); };
/** The numbers of a square of the city, on computers with its small houses as the laser scan saw them, from site/data/j/ (measured.js). `from`: the address of looks.json. */
const scan = async (b, cell, from, few) => { const d = read(b); if (few) return d; const [i, j] = cell.split('_').map(v => Math.floor(v / 3)), base = from.replace('looks.json', ''), index = await load(base + 'index.json').catch(() => null); if (!index?.j?.includes(i + '_' + j)) return d; const file = `j/${i}_${j}.json`, own = (await load(base + (index.joined?.[file] || file)).catch(() => null))?.[cell]; return own ? remade(d, unpacked(await unzip(own))) : d; };
const shaped = async (raw, cell, from, few, lanes) => { const b = await unzip(raw), d = await scan(b, cell, from, few), pools = few ? [] : await ponds(from.replace('looks.json', 'y/'), cell), out = city(d, looks.palette, 2000, await onTowers(from, cell) || [], few ? null : (walls, into) => yards(walls, into, lanes && [curbs(lanes, false), curbs(lanes, true)], pools)); spent(d, b); if (out.length) { keep(cell, Object.assign(spared(out[0].walls, cell), { extra: d.extra })); delete out[0].walls; } return out; };
const topped = async (raw, cell, from, few) => { const b = await unzip(raw), d = await scan(b, cell, from, few), out = roofs(d, looks.palette, 2000, await onTowers(from, cell), few); spent(d, b); return out; };
let towers = null, heights = null;   // the drawn towers' faces, kept for the job that comes a little later, and on computers their shapes for tops(), so that they are on the screen sooner
const lists = part => part.tiles.flatMap(t => Object.values(t).filter(v => v?.buffer).map(v => v.buffer));
/** Phones get the drawn buildings in portions: while more than AHEAD bytes are still in the page's lists, the next has to wait, or all 100 MB would lie there at once. The page says what the graphics card has taken (`took`). While it is too busy to draw, or nobody looks, another AGAIN bytes go out after PAUSE milliseconds. */
const AHEAD = 16e6, AGAIN = 12e6, PAUSE = 250; let ahead = 0, onward = null;
const portion = async (id, part) => { const move = lists(part), size = move.reduce((n, b) => n + b.byteLength, 0); postMessage({ id, part, size }, move); ahead += size; if (ahead > AHEAD) await new Promise(ok => { const t = setTimeout(() => { ahead -= AGAIN; onward = null; ok(); }, PAUSE); onward = () => { if (ahead <= AHEAD) { clearTimeout(t); onward = null; ok(); } }; }); };
/** Computers read the drawn buildings from files by place (site/data/icons/, see parts.js): each is shaped by itself in whichever worker is free, those that the first view shows before the others. `from`: how many buildings stand in the files before; the worker that `keeps` holds on to the faces, others give them back. */
const kept = [];
const block = async ({ bytes: file, k, from, keeps }, url, size) => {
  const [{ styles, base }, { list, faces: v }] = await Promise.all([load(url), opened(file)]), out = icons({ styles, list, base }, v);
  if (keeps) { kept[k] = { list, faces: v }; (heights ||= []).push([out.position.slice(), out.index.slice()]); } else { out.raw = { list, faces: v }; out.high = tops(out.position, out.index); } out.tiles = tiles(out, size); for (const t of out.tiles) { t.who = t.who.map(i => i + from); for (let i = 0; i < t.home.length; i++) t.home[i] += from; } for (let i = 0; i < out.feet.length; i += 7) out.feet[i] += from;
  for (const k of ['position', 'wall', 'look', 'spot', 'home', 'index', 'fine', 'axes', 'ends', 'styles']) delete out[k]; return out;
};
/** Once all of them stand: puts them together in the worker that keeps them, for the jobs that follow (solids, casts, relief). `parts`: what the other workers gave back; `shown`: box and buildings of all tiles. */
const whole = async ({ parts, shown }, url) => {
  const { styles, base } = await load(url), all = Array.from(parts, (p, k) => p || kept[k]), list = all.flatMap(p => p.list), v = new Int16Array(all.reduce((n, p) => n + p.faces.length, 0)); let at = 0; for (const p of all) { v.set(p.faces, at); at += p.faces.length; } kept.length = 0;
  towers = [list, v, above({ base }), styles, joined(shown)]; reliefs = new Reliefs(list, v, styles, base, scatter, wholly); packs.delete(url); return {};
};
const drawn = async (raw, few, id) => {
  const v = few ? await folded(raw) : await faces(raw); if (few) raw.faces = null; const out = few ? await iconsLean(raw, v, part => portion(id, part)) : icons(raw, v);
  towers = [raw.list, v, above(raw), raw.styles]; if (!few) { reliefs = new Reliefs(raw.list, v, raw.styles, raw.base, scatter, wholly); heights = [[out.position.slice(), out.index.slice()]]; } return out;
};
/** Relief on the walls of the drawn buildings near the eye, for relief.js: those the page has (`have`: number and the eye they were made for) stay while the eye is within 7 m of that, the others are made, the nearest first and a few
 * at a time, and what would go beyond `budget` triangles is left out. With `escapes`, the fire escapes of all of them, for fronts.js. */
let reliefs = null;
function carve(R, { x, y, h, have, budget, escapes }) {
  if (!R) return { keep: [], parts: [], rows: [], more: false, cells: {} }; if (escapes) return { cells: R.escapes() };
  const was = new Map(have.map(([i, ...at]) => [i, at])), keep = [], parts = [], from = R.sent || 0; let total = 0, built = 0, more = false;
  for (const [i] of R.near(x, y, h, REACH)) {
    const at = was.get(i), fresh = at && Math.hypot(at[0] - x, at[1] - y, at[2] - h) < 7; if (!fresh && (built > 50000 || parts.length >= 10)) { more = true; if (at) { keep.push(i); total += R.cost.get(i) || 0; } continue; }
    const g = fresh ? null : R.build(i, x, y, h, REACH, SMALL); total += R.cost.get(i) || 0; if (total > budget && keep.length) break; keep.push(i); if (!fresh) { built += R.cost.get(i); parts.push({ i, ...g }); }
  }
  R.sent = R.rows.length; return { keep, parts, rows: R.rows.slice(from), more };
}
/** From this style on come parapets and small things on roofs. */
const above = ({ base }) => base?.kinds ? base.first + base.kinds.length : 1e9;
const crowns = () => heights?.map(h => tops(...h)) || [], stood = async (raw, few) => { const own = towers || [raw.list, await faces(raw)]; if (few) towers = null; heights = null; if (own[1].b) own[1] = unfolded(own[1]); return own; };
/** Tiles of icons() joined into squares of AREA metres for the skyline: [{ which tiles, the box around them, for each the numbers of the buildings in it }], tiles side by side one after another. */
const AREA = 2000, joined = tiles => {
  const all = new Map(), at = tiles.map(({ box: b }) => [b[0] + b[2], b[1] + b[3]].map(v => v / 2)), order = tiles.map((_, i) => i).sort((i, j) => Math.round(at[i][1] / 350) - Math.round(at[j][1] / 350) || at[i][0] - at[j][0]);
  for (const i of order) { const b = tiles[i].box, k = at[i].map(v => Math.floor(v / AREA)).join(), a = all.get(k) || all.set(k, { which: [], box: b.slice(), who: [] }).get(k); a.which.push(i); a.who.push(tiles[i].who); a.box = b.map((v, q) => (q < 2 ? Math.min : Math.max)(v, a.box[q])); } return [...all.values()];
};
/** The shapes for the shadows from afar, and those of the skyline, which say in `which` for which tiles of icons() they stand. The last that is asked about the drawn towers, only on computers. */
const thrown = async raw => { const [list, v, last, styles, whose] = towers || [raw.list, await faces(raw), above(raw)]; towers = null; return [...casts(list, v, last), ...whose ? casts(list, v, last, 8, 10) : [], ...whose ? skyline(list, v, last, styles, whose.map(a => a.who)).flatMap((g, i) => g ? [{ ...g, which: whose[i].which, box: whose[i].box }] : []) : []]; };
onmessage = async ({ data: { id, kind, url, cell, ox = 0, oy = 0, looks: from, by, roads, real, land, pave, few, what, rim, bare, tops, wood, facts, lanes, doors, shapes, streets: lines, size = 700, took, relief, part } }) => {
  if (took) { ahead -= took; onward?.(); return; }
  if (kind === 'relief') { try { const out = carve(reliefs, relief), move = [...out.parts || [], out.cells || {}].flatMap(p => Object.values(p).filter(a => a?.buffer).map(a => a.buffer)); postMessage({ id, out, size: 0 }, move); } catch (e) { postMessage({ id, error: String(e) }); } return; }
  if (kind === 'block' || kind === 'whole') { try { const out = await (kind === 'block' ? block(part, url, size) : whole(part, url)), move = out.tiles ? [...lists(out), ...[out.ground, out.lobby, out.high, out.plain, out.feet, out.raw?.faces].flatMap(a => a?.buffer || [])] : []; postMessage({ id, out, size: move.reduce((n, b) => n + b.byteLength, 0) }, move); } catch (e) { postMessage({ id, error: String(e) }); } return; }
  if (few) most = 6; try {
    if (lines && !lanes) lanes = await load(lines).then(async all => all[cell] ? middles(await unzip(all[cell])) : new Float32Array(0), () => new Float32Array(0));   // the streets of a square of the suburbs, for the fronts of its shops
    if (kind === 'city') allTops(from);   // asked for now, not only when the square is here
    if (from) await (materials ||= fetch(from).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).then(learn).catch(() => {}));   // without it every wall looks alike
    const outside = async raw => { const [t, hues] = await colours(tops, cell, url); return packed(raw && await unzip(raw), few, large(url), t, hues, await town(facts, cell, url, lanes), await doorsOf(doors, cell), await shapesOf(shapes, cell, url)); };
    const file = (kind === 'solids' || kind === 'casts') && towers ? {} : await (what ? spans.get(url) || spans.set(url, load(url)).get(url) : kind === 'icons' && few ? leanFile(url, 'faces') : load(url)), raw = cell ? file[cell] : file, known = looks.by[by];
    const out = kind === 'bridges' ? what.far ? distant(raw) : what.plan ? plan(raw) : what.great ? great(raw, ...what.great) : raised(await unzip(raw.tiles[what.tile]), what.fine, what.tile, raw.tones?.[what.tile], raw.steel?.includes(what.tile), raw.banks?.[what.tile] ? await unzip(raw.banks[what.tile]) : raw.banks && [], what.away) : kind === 'base' ? { land: polygons(raw.land, await cuts(url)), parks: polygons(raw.parks) } : kind === 'models' ? models(raw, known) : kind === 'icons' ? await drawn(raw, few, id) : kind === 'solids' ? { high: crowns(), solid: solids(...await stood(raw, few)) } : kind === 'casts' ? await thrown(raw) : kind === 'grove' ? await planted({ ...wood, roads: wood.roads && await load(wood.roads).then(async f => f[cell] ? (wood.sub ? drives : ways)(await unzip(f[cell])) : null).catch(() => null), rings: await about(file, cell) }) : kind === 'packed' ? await outside(raw) : kind === 'streets' ? streets(await unzip(raw), pave) : kind === 'suburb' ? suburb(await unzip(raw), pave) : kind === 'lawns' ? lawns(await unzip(raw)) : kind === 'far' ? farCars(await unzip(raw), ox, oy) : kind === 'piers' ? bare ? piers(await unzip(raw[0])) : piers(await unzip(raw[0]), await unzip(raw[1]), (await load(land)).land, rim, raw[2] && await unzip(raw[2])) : kind === 'city' ? await shaped(raw, cell, from, few, lanes) : kind === 'fronts' ? await places(lanes ? cell + '_m' : cell, () => lanes ? outside(raw) : shaped(raw, cell, from, few, lanes), roads && await load(roads).then(f => f[cell] && unzip(f[cell])), await load(real).catch(() => null), lanes && curbs(lanes), few) : kind === 'roofs' ? await topped(raw, cell, from, few) : buildings(raw, ox, oy, known);
    if (what?.cast) Object.assign(out, strips(out, what.tile));
    if (out.index && (kind === 'icons' || kind === 'models' || kind === 'buildings')) { out.tiles = tiles(out, size); if (kind === 'icons') towers[4] = joined(out.tiles); for (const k of ['position', 'wall', 'look', 'spot', 'home', 'index', 'fine', 'axes', 'ends']) delete out[k]; }
    if (few && !cell && kind !== 'base') { packs.delete(url); packs.delete(land); }   // these come only once
    const move = []; for (const g of kind === 'base' || kind === 'city' || kind === 'piers' || kind === 'casts' ? Object.values(out) : [out]) for (const v of Object.values(g)) for (const a of Array.isArray(v) ? v : [v]) if (a?.buffer) move.push(a.buffer);
    if (Array.isArray(out.tiles)) move.push(...lists(out));
    postMessage({ id, out, size: move.reduce((n, b) => n + b.byteLength, 0) }, move);
  } catch (e) { postMessage({ id, error: String(e) }); }
};
