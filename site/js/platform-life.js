// People who wait for a train on the platforms of raised stations: standing behind the yellow strip and sitting on the benches.
//
// They are the passers-by of life.js with a height (`up`), put there by the same model (life-moves.js) when a stretch of platform comes near and let go when it is far, so the
// share of people a slow device gets (pace.js) holds for them too, and phones have none. Known: where the platforms are (viaduct.js). Made up: everybody on them, how many
// wait at which hour, and where they stand.
import { someone } from './person-looks.js';
import { edge, FLOOR } from './viaduct.js';
import { rows } from './islands.js';

const { hypot, floor, atan2, PI, min, max } = Math, PART = 24;
// People for each metre of platform by the hour of the day, in the direction with more riders; the model's own curve is for sidewalks.
const WAIT = [.012, .008, .006, .006, .010, .03, .08, .16, .20, .15, .09, .08, .09, .09, .10, .13, .17, .20, .17, .12, .08, .06, .04, .02];
const some = (seed => () => (seed = seed * 1664525 + 1013904223 >>> 0) / 4294967296);

/** Teach the model of the streets to fill the platforms. `moves`: Moves of life-moves.js; `viaduct`: Viaduct of viaduct.js. */
export function platformLife(moves, viaduct) {
  if (!moves || moves.small || !viaduct || moves.platforms) return; moves.platforms = true; const settle = moves.settle.bind(moves);
  moves.settle = (x, y, all) => {
    settle(x, y, all); if (moves.walk <= 0) return; const reach = moves.walk + 18, per = WAIT[floor(moves.hour) % 24] ?? .08;
    for (const v of viaduct.stations) {
      if (hypot(v.x - x, v.y - y) > reach + 130) continue; const c = viaduct.plan(v); if (!c) continue; const { way, cells, mid, long } = c, lines = v.s.group?.routes?.length || 1;
      for (let a = 0, n = 0; a < way.length; a += PART, n++) {
        const b = min(way.length, a + PART), m = way.at((a + b) / 2); if (hypot(m[0] - x, m[1] - y) > reach) continue;
        const key = `platform${v.s.i}_${n} ${floor(m[0] / 100)} ${floor(m[1] / 100)}`; if (moves.set.has(key)) continue; moves.set.add(key); const random = some((v.s.i * 977 + n * 131 + floor(moves.hour) * 7) >>> 0); random();
        if (c.island) {   // platforms in the middle: people at both edges, turned outward
          const covered = s => Math.abs(s - mid) < long * (c.rail ? .22 : .30), stairs = s => c.hall?.some(g => Math.abs(s - g.s) < 3.2);
          for (const [m, e] of rows(c.island)) for (const q of [-1, 1]) { const busy = per * (.75 + .25 * min(4, lines)) * (q * (v.s.i % 2 ? 1 : -1) > 0 ? 1 : .55);
            for (let s = max(a, 4); s < min(b, way.length - 4); s += 1) {
              const on = covered(s), put = (ds, x, turn, look, up) => { const w = way.at(s + ds), l = hypot(w[3], w[4]) || 1; return moves.stay(w[0] + w[3] * x, w[1] + w[4] * x, atan2(q * w[4] / l, q * w[3] / l) + turn, look, w[2] + up); };
              if (on && round6(s) && round(s / 6) % 6 === 3) { for (const z of [-.6, 0, .6]) if (random() < min(.8, busy * 5)) { const look = someone(moves.month, moves.hour, 'sit'), p = put(z + (random() - .5) * .1, m + q * .34, (random() - .5) * .3, look, FLOOR + .47 - .46 * look.tall); if (p) p.seat = p.up; } continue; }
              if (random() > busy * (on ? 1.3 : .55) || stairs(s)) continue; const kind = random(), turn = kind < .55 ? (random() - .5) * .9 : kind < .8 ? (random() < .5 ? 1 : -1) * (1.1 + random() * .5) : random() * 2 * PI;
              put(random() * .8, m + q * (e - .75 - random() * random() * (e - 1.4)), turn, someone(moves.month, moves.hour, 'stand', false), FLOOR);
            } }
          continue;
        }
        for (const q of [-1, 1]) {
          const busy = per * (.75 + .25 * min(4, lines)) * (q * (v.s.i % 2 ? 1 : -1) > 0 ? 1 : .55), covered = s => Math.abs(s - mid) < long * (c.rail ? .22 : .30);
          const free = s => { const k = floor((s - cells.from) / 5); return k >= 0 && k < cells.n && cells[q][k] ? edge(cells.half[k]) : null; }, stairs = s => c.hall?.some(g => Math.abs(s - g.s) < 3.2);
          const spot = (s, off, turn, look, up, seat) => { const w = way.at(s), l = hypot(w[3], w[4]) || 1, p = moves.stay(w[0] + w[3] * off * q, w[1] + w[4] * off * q, atan2(-q * w[4] / l, -q * w[3] / l) + turn, look, w[2] + up); if (p && seat) p.seat = w[2] + up; return p; };
          for (let s = max(a, 4); s < min(b, way.length - 4); s += 1) {
            const e = free(s); if (!e) continue; const [out, wide] = e, on = covered(s);
            if (round6(s) && on && round(s / 6) % 6 === 3) { for (const z of [-.6, 0, .6]) if (random() < min(.8, busy * 5)) { const look = someone(moves.month, moves.hour, 'sit'); spot(s + z + (random() - .5) * .1, out + wide - .62, (random() - .5) * .3, look, FLOOR + .47 - .46 * look.tall, true); } continue; }   // the bench of viaduct.js
            if (random() > busy * (on ? 1.3 : .55) || stairs(s)) continue;
            const off = out + .75 + random() * random() * (wide - 1.5), kind = random(), turn = kind < .55 ? (random() - .5) * .9 : kind < .8 ? (random() < .5 ? 1 : -1) * (1.1 + random() * .5) : random() * 2 * PI;   // most look at the track, some along it for the train
            if (kind > .9 && off < out + wide - 1.3) { const t = random() * 2 * PI; for (const g of [0, PI]) { const w = way.at(s), l = hypot(w[3], w[4]) || 1, ax = Math.cos(t + g) * .42, ay = Math.sin(t + g) * .42; const p = moves.stay(w[0] + w[3] * off * q + ax, w[1] + w[4] * off * q + ay, t + g + PI, someone(moves.month, moves.hour, 'talk'), w[2] + FLOOR); if (!p) break; } s += 1; continue; }   // two who talk
            spot(s + random() * .8, off, turn, someone(moves.month, moves.hour, 'stand', false), FLOOR);
          }
        }
      }
    }
  };
}
const round = Math.round, round6 = s => Math.abs(s / 6 - round(s / 6)) < 1e-6;
