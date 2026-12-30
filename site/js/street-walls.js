// Fronts for the houses of Hudson County and Newark: which wall looks onto a street, and what the house is made of. Runs in city-worker.js, on computers only.
//
// In the city the building file knows both. Out here there is an outline, a height, a byte from the state's tax maps (site/data/fronts-nj.json, tools/metro/fronts.py) and the middle lines of the streets.
// Real: brick or wood, a shop downstairs or not, how old, for how many families, where those are known; which way a house faces, from its outline and the street. Made up: colours, the kind of front that goes with it, stoops, bays, cornices, and everything about the shops.
import { Net } from './front-places.js';
export const SIDE = 32, FRONT = 128, NO_DOOR = 160, SHOPS = 255;   // what a wall is, as `front` in shapes.js; SIDE is one between neighbours
const [BRICK, ROW, SLAB, HOUSE, WORKS] = [0, 1, 4, 5, 6], FAR = 25, HALF = [7.5, 6, 4.6, 4.6, , , , , 9, 0], { hypot, abs, min, max } = Math;   // HALF: metres from the middle of a street to its curb, by its class in streets.json; 8: a highway of the suburbs, which only shops look onto; 9: the edge of a railway, rails.json

/** Is there anything known about this square? The box of the squares in fronts-nj.json. */
export const known = (i, j) => i >= -13 && i <= -2 && j >= -5 && j <= 5;

/** Which numbers of `look` in city-worker.js stand for which kind of wall, see city.js. */
export const PLACE = { 0: 0, 32: 1, 64: 2, 128: 3, 160: 4, 255: 5 };

/** The pieces of street near a square, from site/data/streets.json: [x0, y0, x1, y1, class] over and over, in metres from its corner. */
export function lanes(all, i, j, size) {
  const out = [], ox = i * size, oy = j * size, on = (a, b) => max(a, b) > -40 && min(a, b) < size + 40;
  for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const [kind, , ...v] of all[(i + a) + '_' + (j + b)] || []) {
    let x = v[0] / 10 - ox, y = v[1] / 10 - oy; for (let q = 2; q < v.length; q += 2) { const X = x + v[q] / 10, Y = y + v[q + 1] / 10; if (on(x, X) && on(y, Y) && (x !== X || y !== Y)) out.push(x, y, X, Y, kind); x = X; y = Y; }
  }
  return new Float32Array(out);
}

/** Curbs to both sides of the streets, for places() in front-places.js where no plan of the sidewalks is at hand. The road lies to the right of each line. */
export function curbs(lanes, rails = false) {   // rails: only the edges of railways, else all but those
  const net = new Net(); for (let q = 0; q < lanes.length; q += 5) { const [a, b, c, d, kind] = lanes.subarray(q, q + 5); if (rails !== (kind === 9) || kind === 8) continue; const l = hypot(c - a, d - b), h = HALF[kind] ?? 4.6, x = -(d - b) / l * h, y = (c - a) / l * h; net.add(a + x, b + y, c + x, d + y); net.add(c - x, d - y, a - x, b - y); } return net;
}

/** The houses of a square and its streets. `rings`: outlines in metres, against the clock. */
export class Streets {
  constructor(rings, lanes) {
    this.fast = new Net(); for (let q = 0; q < lanes.length; q += 5) if (lanes[q + 4] === 8) this.fast.add(...lanes.subarray(q, q + 4)); if (this.fast.lines.length) { const own = []; for (let q = 0; q < lanes.length; q += 5) if (lanes[q + 4] !== 8) own.push(...lanes.subarray(q, q + 5)); lanes = new Float32Array(own); }
    this.roads = new Net(); this.solid = new Net(); this.lanes = lanes; for (let q = 0; q < lanes.length; q += 5) this.roads.add(...lanes.subarray(q, q + 4));
    for (const r of rings) for (let i = 0, n = r.length; i < n; i += 2) this.solid.add(r[i], r[i + 1], r[(i + 2) % n], r[(i + 3) % n]);
  }
  /** What each wall of an outline is, and how wide its front is; null if none of them looks onto a street. With a shop downstairs its windows are in the front, and around the corner if that street is as busy or the wall short: not in the alley behind. */
  of(r, shop, reach = FAR, raised = null) {
    const n = r.length / 2, walls = [], out = new Uint8Array(n); let shared = null;
    for (let q = 0; q < n; q++) {
      const e = (q + 1) % n, dx = r[e * 2] - r[q * 2], dy = r[e * 2 + 1] - r[q * 2 + 1], l = hypot(dx, dy); if (l < .3) continue; const u = dy / l, v = -dx / l, w = { q, l, u, v, x: (r[q * 2] + r[e * 2]) / 2, y: (r[q * 2 + 1] + r[e * 2 + 1]) / 2, d: reach, rank: 3, next: false }; walls.push(w); if (l < 1.2) continue;
      if (l > 4) { const near = s => this.solid.hit(w.x + dx * s + u * .03, w.y + dy * s + v * .03, u, v, .9) < .9; if (near(-.3) && near(.3)) { w.next = true; shared ||= w; continue; } }
      const d = this.roads.hit(w.x, w.y, u, v, reach); if (d >= reach) continue; const o = this.roads.which, L = this.roads.lines, a = L[o + 2] - L[o], b = L[o + 3] - L[o + 1]; if (abs(a * u + b * v) > .5 * hypot(a, b)) continue;   // it must run along the wall
      if (this.solid.hit(w.x + u * .15, w.y + v * .15, u, v, d) >= d - 1) { w.d = d; w.rank = this.lanes[o / 4 * 5 + 4]; }
    }
    const open = walls.filter(w => w.d < reach); if (!open.length && shop) return this.aside(walls, out, raised); if (!open.length) return null; const short = min(...open.filter(w => w.l > 3).map(w => w.l), 99);
    // The door is in the wall across from none of the neighbours, near the street, and rather in the narrow end of a house; of several that look the same way in the widest.
    const good = w => -w.d * .12 - (w.l > short * 1.35 && w.l > 9 ? 1.6 : 0) + (shared && abs(w.u * shared.u + w.v * shared.v) < .4 ? 2 : 0) + min(w.l, 8) * .25 - min(w.rank, 3) * (shop ? 1.4 : .5); let best = open[0]; for (const w of open) if (good(w) > good(best)) best = w;
    for (const w of walls) { if (w.d < reach) out[w.q] = shop && (w === best || w.u * best.u + w.v * best.v > .5 || w.u * best.u + w.v * best.v > -.5 && (w.rank <= best.rank && w.l < 30 || w.l < 9)) ? SHOPS : w === best ? FRONT : NO_DOOR; else if (w.next || open.some(o => abs(o.u * w.u + o.v * w.v) < .4)) out[w.q] = SIDE; }
    let wide = 0; for (const w of open) if (w.u * best.u + w.v * best.v > .9) wide += w.l; const far = open.reduce((a, w) => out[w.q] === SHOPS && w.l > 8 && w.d - (HALF[w.rank] ?? 4.6) > a.d - (HALF[a.rank] ?? 4.6) ? w : a, best), free = far.d - (HALF[far.rank] ?? 4.6) - 3.2;
    return { walls: out, wide, post: shop && free > 14 ? [far.x + far.u * free, far.y + far.v * free, far.u, far.v] : null };   // post: where a tall sign can stand, at the edge of the street before the parking lot, and the way to the street
  }
}

/** The way out of a rule, for a shop on no street: its front looks onto a highway up to 110 m off, or else to where there is most room, which is where people park; `raised`: walls that carry a raised front in the laser scan, a strong hint. */
Streets.prototype.aside = function (walls, out, raised) {
  let best = null, most = 0, fast = 0; for (const w of walls) {
    if (w.next || w.l < 5) continue; const room = min(60, this.solid.hit(w.x + w.u * .15, w.y + w.v * .15, w.u, w.v, 60)), d = this.fast.hit(w.x, w.y, w.u, w.v, 110), near = d < 110 && room >= min(d, 60) - 1; w.room = room; if (room < 7) continue;
    const good = room / 60 + min(w.l, 40) / 50 + (near ? .7 : 0) + (raised?.has(w.q) ? .6 : 0); if (good > most) { most = good; best = w; fast = near ? d : 0; }
  }
  if (!best) return null; let wide = 0; for (const w of walls) { const same = w.u * best.u + w.v * best.v > .9 && w.room > 7; out[w.q] = same ? SHOPS : SIDE; if (same) wide += w.l; }
  const free = fast - HALF[8] - 4; return { walls: out, wide, post: free > 14 ? [best.x + best.u * free, best.y + best.v * free, best.u, best.v] : null };
};

/** The same for a house further out, of which only the side towards its street is known, see tools/metro/doors.py: the door is in the longest wall that looks there. `code`: 0, or 1 + the direction in steps of 24 degrees. */
export function towards(r, code) {
  if (!code) return null; const u = Math.cos((code - 1) * Math.PI / 7.5), v = Math.sin((code - 1) * Math.PI / 7.5), n = r.length / 2, walls = new Uint8Array(n); let best = -1, most = 2.4;
  for (let q = 0; q < n; q++) { const e = (q + 1) % n, dx = r[e * 2] - r[q * 2], dy = r[e * 2 + 1] - r[q * 2 + 1], l = hypot(dx, dy); if (dy * u - dx * v < .7 * l || l < 2.4) continue; walls[q] = NO_DOOR; if (l > most) { most = l; best = q; } }
  if (best < 0) return null; walls[best] = FRONT; return { walls };
}

/** The share of brick among the houses of a square, for those without a record. */
export function brick(facts) { let brick = 1, wood = 1; for (const v of facts) if ((v & 3) === 1) brick++; else if ((v & 3) === 2) wood++; return brick / (brick + wood); }

/** Under a pitched roof for sure: what was built since 1985, wood or brick, and houses with a half storey. */
export const steep = facts => facts > 127 || (facts >> 3 & 3) === 3;
/** Old wooden or brick houses of three whole storeys have flat roofs there, and so do shops and everything large: so the state's photo of 2020 shows in Jersey City, Union City, North Bergen and Newark. */
export const level = (facts, h, size = 0) => size > 320 || (facts & 4) > 0 || !steep(facts) && (facts & 3) > 0 && (facts >> 3 & 3) < 2 && h > 8.4;

// Brick and brownstone, yellow brick and cream paint, white and pale grey, grey, blue, red and yellow paint. How often each comes was estimated by eye in two free photos of November 2021 (Harsimus Cove and Hoboken, by King of Hearts, Wikimedia Commons, CC BY-SA 4.0): half red or brown, a quarter yellow or cream, one in six white or pale grey. Which house gets which is chance.
const red = p => p[0] < 150 && p[0] > p[2] * 1.18 && p[0] < p[2] * 2.4, cream = p => p[0] >= 150 && p[0] > p[2] * 1.12 && p[0] < p[2] * 1.8, pale = p => p[0] >= 150 && p[0] <= p[2] * 1.12, coat = p => !red(p) && !cream(p) && !pale(p);

/** Kind of wall, style in wall-styles.js and which colours suit, for a house of `size` square metres with a front `wide` metres long; null leaves it as likely() has it. `a`, `b`: the house's own numbers, 0 to 1. */
export function dressed(facts, h, size, wide = Math.sqrt(size) * .7, brick, a, b, large = false) {
  const wall = facts & 3, shop = facts >> 2 & 1, age = facts >> 3 & 3, homes = facts >> 5 & 3, of = list => list[Math.floor(b * list.length * .999)]; if (h < 2.6 || size > 1500 && !(shop && large)) return null;   /* a large store has its row of fronts towards its parking lot, see `reach` in of() */ if (shop ? h < 6.5 && size > 60 : !wall && !homes && h < 9 && size > 200) return [WORKS, shop ? of([2, 1]) : of([1, 2, 2, 3]), () => true]; if (h < 4) return null;   // low stores, garages and workshops
  const made = wall || (homes || shop ? (age === 3 ? b < .7 : a < brick) ? 1 : 2 : 0), hue = a * 13 % 1, clad = p => p[0] < p[2] * 1.45;
  if (made === 2 && h < 15) return [HOUSE, age === 3 ? 5 : age === 2 ? of([6, 1]) : h < 6.5 ? 3 : level(facts, h) ? 7 : of([0, 0, 1, 6]), clad];
  if (made === 1 || made === 2) {
    if (h < 17 && wide < 9.6 && size < 260 && homes < 3) return [ROW, age === 3 ? of([10, 10, 8]) : age === 2 ? of([9, 8, 7]) : h < 7.5 ? of([8, 7, 0]) : of([2, 3, 7, 5, 2, 8, 1]), hue < .5 ? red : hue < .76 ? cream : hue < .93 ? pale : coat];
    if (!homes && !shop) return null;
    return [BRICK, age === 3 ? 10 : age === 2 ? of([8, 12]) : h < 20 ? of([0, 2, 5, 12, 0, 1]) : of([2, 5, 4]), hue < .56 ? red : hue < .86 ? cream : pale];
  }
  return wall === 3 && homes ? [SLAB, age === 3 ? 6 : 3, p => p[0] > 150] : null;
}
