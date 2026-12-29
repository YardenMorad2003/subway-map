// Where cars park and drive in one square, for far-cars.js. Runs in city-worker.js; tools/life/far.mjs writes the packed form, site/data/v/, and reads it back with this.
//
// A square is: four numbers of 4 bytes (rows of parked cars, parked cars, stretches of lane, stretches that don't go on from the one before), then columns, numbers of two bytes with all low bytes first.
// A row: x, y of its first car (1/16 m from the square's corner), the way it runs (4096 to a full turn), how many cars. A car: how far on from the one before it (.2 m), look with 128 more if it faces backwards.
// A stretch, a straight piece of a lane: whether it goes on from the one before it (ON), the share of its cars that drive there at the busiest hour (of 255), x, y of its end (1/16 m, from 1000 m before the corner). Those that don't go on from the one before also have x, y of the start.
// A lane is a run of stretches: how many cars it has, which PACE they keep, a number. The same cars come by again every TURN seconds, which is how long the traffic lights take from green to green. A car: its look (colour 0: a private car, whose colour changes), bits below, how many hops; those that have any also when the first begins (.1 s into HOUR) and where (half metres along the lane, from 2000 m before it).
// A hop, from one red light to the next: how far (half metres), how much longer than drives() it takes (.1 s, plus 100), and how long the car waits after it (.2 s).
export const CELL = 2000, PATCH = 250, SIDE = CELL / PATCH, TURN = 66, HOUR = 3960;   // HOUR: after that time the clock of these cars begins again
export const ON = 1, [REST, BEGIN, END] = [1, 2, 4];   // the car sets off from a red light; it has just turned into this lane; it will turn off at the end
/** Bits of a hop for the shader: it begins from rest, ends at rest, begins the lane, ends it. Above them is the number of the round, for hops that take longer than TURN. */
export const [PULL, BRAKE, COME, LEAVE, ROUND] = [8, 16, 32, 64, 128];
/** Metres a second on side streets, main streets and bus lanes, and how many seconds setting off or stopping takes more. */
export const PACE = [10, 8, 6.5, 5, 4], SLOW = 1.2, drives = (far, pace, rest, halt) => far / pace + (rest ? SLOW : 0) + (halt ? SLOW : 0);
export const [CAR, SUV, VAN, BOX, BUS] = [0, 1, 2, 3, 4];
/** Added to the look of a parked car in New Jersey (tools/life/jersey.py), where cars.js has no better shapes for close by. */
export const ALONE = 64;
/** Colours. A look is one of these and 12 times a shape. */
export const TINTS = ['#e4e6e5', '#101114', '#4c5156', '#a2a7aa', '#1f3f6c', '#4c6d92', '#7f1a1c', '#2b4a3c', '#9a8f7c', '#f2ae0c', '#6ea83a', '#c99a1c'], MANY = TINTS.length;

const hash = (x, y) => { const v = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - Math.floor(v); };

/** Both kinds of car as rows of numbers for the graphics card, sorted by patches of PATCH metres. `ox`, `oy`: the square's corner.
 *  still: x, z, angle, look. going, a row for each hop on each stretch: x, z of where the hop begins, angle, look; when it begins, seconds of driving, seconds until the next hop, metres; from where to where it is on this stretch, bits with the share of 1 as a fraction, number of the car. */
export function farCars(b, ox, oy) {
  const [rows, cars, runs, starts] = new Uint32Array(b.slice(0, 16).buffer); let at = 16; const one = n => b.subarray(at, at += n), two = n => { const lo = one(n), hi = one(n); return i => lo[i] | hi[i] << 8; };
  const X = two(rows), Y = two(rows), way = two(rows), many = one(rows), gap = one(cars), look = one(cars), P = new Float32Array(cars * 4), where = new Uint8Array(cars), rest = SIDE - 1, patch = (x, y) => Math.max(0, Math.min(rest, Math.floor(x / PATCH))) * SIDE + Math.max(0, Math.min(rest, Math.floor(y / PATCH)));
  for (let r = 0, c = 0; r < rows; r++) {
    const a = way(r) / 4096 * 2 * Math.PI, u = Math.cos(a), v = Math.sin(a); let s = 0;
    for (let k = 0; k < many[r]; k++, c++) { s += gap[c] / 5; const x = X(r) / 16 + u * s, y = Y(r) / 16 + v * s, off = (hash(c, r) - .5) * .16; where[c] = patch(x, y); P[c * 4] = ox + x - v * off; P[c * 4 + 1] = -(oy + y + u * off); P[c * 4 + 2] = a + (look[c] > 127 ? Math.PI : 0) + (hash(r, c) - .5) * .035; P[c * 4 + 3] = look[c] & 127; }
  }
  const what = one(runs), busy = one(runs), X1 = two(runs), Y1 = two(runs), X0 = two(starts), Y0 = two(starts), wide = new Float32Array(SIDE * SIDE), metres = v => v / 16 - 1000, sum = v => v.reduce((a, b) => a + b, 0);
  const cast = one(starts), pace = one(starts), lane = two(starts), all = sum(cast), kind = one(all), bits = one(all), many_ = one(all), some = many_.reduce((n, v) => n + (v > 0), 0), begins = two(some), first = two(some), hops = sum(many_), far = two(hops), drive = two(hops), wait = two(hops); let Q, road;
  for (const count of [true, false]) { let n = 0, car = 0, hop = 0, seen = 0; for (let r = 0, s = 0; r < runs; s++) {   // counted first, so that no list has to grow
    const line = []; let x = metres(X0(s)), y = metres(Y0(s)), on = 0; do { const x1 = metres(X1(r)), y1 = metres(Y1(r)), l = Math.hypot(x1 - x, y1 - y); if (l) line.push({ x, y, u: (x1 - x) / l, v: (y1 - y) / l, a: Math.atan2(y1 - y, x1 - x), from: on, to: on += l, share: Math.min(.99, busy[r] / 255) }); x = x1; y = y1; r++; } while (r < runs && what[r] & ON);
    for (const last = car + cast[s]; car < last; car++) { if (!many_[car]) continue; let t = begins(seen) / 10, at = first(seen++) / 2 - 2000, rest = bits[car] & REST; const id = Math.floor(hash(lane(s), last - car) * 4096);
      for (let k = many_[car]; k--; hop++) {
        const long = far(hop) / 2, halt = wait(hop) > 0, move = drives(long, PACE[pace[s]], rest, halt) + (drive(hop) - 100) / 10, stay = move + wait(hop) / 5, rounds = Math.min(6, Math.max(1, Math.ceil(stay / TURN))), flags = (rest ? PULL : 0) | (halt ? BRAKE : 0) | (bits[car] & BEGIN && k === many_[car] - 1 ? COME : 0) | (bits[car] & END && !k ? LEAVE : 0);
        for (const l of line) if (at < l.to && at + long >= l.from) { if (count) { n += rounds; continue; } const lo = Math.max(at, l.from), hi = Math.min(at + long, l.to), mid = (lo + hi) / 2 - l.from, home = patch(l.x + l.u * mid, l.y + l.v * mid); wide[home] = Math.max(wide[home], (hi - lo) / 2);
          for (let q = 0; q < rounds; q++, n++) { road[n] = home; Q.set([ox + l.x + l.u * (at - l.from), -(oy + l.y + l.v * (at - l.from)), l.a, kind[car], t + q * TURN, move, stay, long, l.from - at, l.to - at, rounds + flags + ROUND * q + l.share, id], n * 12); } }
        t += stay; at += long; rest = halt; } } }
  if (count) { Q = new Float32Array(n * 12); road = new Uint8Array(n); } }
  const sorted = (from, home, size) => { const start = new Uint32Array(SIDE * SIDE + 1), out = new Float32Array(from.length); for (const h of home) start[h + 1]++; for (let i = 0; i < SIDE * SIDE; i++) start[i + 1] += start[i]; const next = start.slice(); home.forEach((h, i) => { const to = next[h]++ * size; for (let k = 0; k < size; k++) out[to + k] = from[i * size + k]; }); return [out, start]; };
  const [still, parked] = sorted(P, where, 4), [going, driven] = sorted(Q, road, 12); return { still, parked, going, driven, wide };
}
