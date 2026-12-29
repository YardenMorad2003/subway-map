// Where cars park and drive in one square, for far-cars.js. Runs in city-worker.js; tools/life/far.mjs writes the packed form, site/data/v/, and reads it back with this.
//
// A square is: four numbers of 4 bytes (rows of parked cars, parked cars, stretches of lane, stretches that don't go on from the one before), then columns, numbers of two bytes with all low bytes first.
// A row: x, y of its first car (1/16 m from the square's corner), the way it runs (4096 to a full turn), how many cars. A car: how far on from the one before it (.2 m), look with 128 more if it faces backwards.
// A stretch: what it is (bits below), how busy it is (255: every place taken), x, y of its end (1/16 m, from 1000 m before the corner). Those that don't go on from the one before also have x, y of the start and where on the lane that is (half metres).
export const CELL = 2000, PATCH = 250, SIDE = CELL / PATCH;
export const [MAIN, COACH, TOWN, FIRST, LAST, ON] = [1, 2, 4, 8, 16, 32];   // three or more lanes; for buses; in Manhattan; where the lane begins and ends; goes on from the one before
/** Metres between the places for cars on a lane, and metres a second: side streets, main streets, bus lanes. */
export const SLOT = [30, 20, 60], PACE = [5.5, 8, 7];
export const [CAR, SUV, VAN, BOX, BUS] = [0, 1, 2, 3, 4];
/** Added to the look of a parked car in New Jersey (tools/life/jersey.py), where cars.js has no better shapes for close by. */
export const ALONE = 64;
/** Colours. A look is one of these and 12 times a shape. */
export const TINTS = ['#e4e6e5', '#101114', '#4c5156', '#a2a7aa', '#1f3f6c', '#4c6d92', '#7f1a1c', '#2b4a3c', '#9a8f7c', '#f2ae0c', '#6ea83a', '#c99a1c'], MANY = TINTS.length;

const hash = (x, y) => { const v = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - Math.floor(v); };

/** Both kinds of car as rows of numbers for the graphics card, sorted by patches of PATCH metres. `ox`, `oy`: the square's corner.
 *  still: x, z, angle, look. going: x, z, angle, number of its place; length of the stretch, where on the lane it begins, places on it, what it is and how busy (256 to one). */
export function farCars(b, ox, oy) {
  const [rows, cars, runs, starts] = new Uint32Array(b.slice(0, 16).buffer); let at = 16; const one = n => b.subarray(at, at += n), two = n => { const lo = one(n), hi = one(n); return i => lo[i] | hi[i] << 8; };
  const X = two(rows), Y = two(rows), way = two(rows), many = one(rows), gap = one(cars), look = one(cars), P = new Float32Array(cars * 4), where = new Uint8Array(cars), rest = SIDE - 1, patch = (x, y) => Math.max(0, Math.min(rest, Math.floor(x / PATCH))) * SIDE + Math.max(0, Math.min(rest, Math.floor(y / PATCH)));
  for (let r = 0, c = 0; r < rows; r++) {
    const a = way(r) / 4096 * 2 * Math.PI, u = Math.cos(a), v = Math.sin(a); let s = 0;
    for (let k = 0; k < many[r]; k++, c++) { s += gap[c] / 5; const x = X(r) / 16 + u * s, y = Y(r) / 16 + v * s, off = (hash(c, r) - .5) * .16; where[c] = patch(x, y); P[c * 4] = ox + x - v * off; P[c * 4 + 1] = -(oy + y + u * off); P[c * 4 + 2] = a + (look[c] > 127 ? Math.PI : 0) + (hash(r, c) - .5) * .035; P[c * 4 + 3] = look[c] & 127; }
  }
  const what = one(runs), busy = one(runs), X1 = two(runs), Y1 = two(runs), X0 = two(starts), Y0 = two(starts), from = two(starts), wide = new Float32Array(SIDE * SIDE), metres = v => v / 16 - 1000; let Q, road;
  for (const count of [true, false]) { let n = 0; for (let r = 0, s = 0, x1, y1, on; r < runs; r++) {   // counted first, so that no list has to grow
    let x0 = x1, y0 = y1; if (!(what[r] & ON)) { x0 = metres(X0(s)); y0 = metres(Y0(s)); on = from(s++) / 2; } x1 = metres(X1(r)); y1 = metres(Y1(r)); const long = Math.hypot(x1 - x0, y1 - y0), slot = SLOT[what[r] & COACH ? 2 : what[r] & MAIN], places = Math.ceil(long / slot) + 2; if (count) { n += places; continue; } const home = patch((x0 + x1) / 2, (y0 + y1) / 2), a = Math.atan2(y1 - y0, x1 - x0); wide[home] = Math.max(wide[home], long / 2);
    for (let k = 0; k < places; k++, n++) { road[n] = home; Q[n * 8] = ox + x0; Q[n * 8 + 1] = -(oy + y0); Q[n * 8 + 2] = a; Q[n * 8 + 3] = k; Q[n * 8 + 4] = long; Q[n * 8 + 5] = on; Q[n * 8 + 6] = places; Q[n * 8 + 7] = what[r] * 256 + busy[r]; } on += long;
  } if (count) { Q = new Float32Array(n * 8); road = new Uint8Array(n); } }
  const sorted = (from, home, size) => { const start = new Uint32Array(SIDE * SIDE + 1), out = new Float32Array(from.length); for (const h of home) start[h + 1]++; for (let i = 0; i < SIDE * SIDE; i++) start[i + 1] += start[i]; const next = start.slice(); home.forEach((h, i) => { const to = next[h]++ * size; for (let k = 0; k < size; k++) out[to + k] = from[i * size + k]; }); return [out, start]; };
  const [still, parked] = sorted(P, where, 4), [going, driven] = sorted(Q, road, 8); return { still, parked, going, driven, wide };
}
