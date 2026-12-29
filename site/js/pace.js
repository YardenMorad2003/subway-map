// How much detail a device gets follows how long it takes over each picture, down and up again.
// While the map moves, every picture is timed. When more than half of them take two beats of the screen, the map goes one step down the ladder below: first fewer pixels, then flat ground instead of hills (hills.js; a device that has no hills anyway passes over that step, see `skip`), then fewer trees,
// street objects, people and cars with shadows that move less often, then fewer pixels again, and only if it still crawls the plain look. When pictures come on the beat for a good while,
// it climbs one step. A step up that had to be taken back within half a minute makes the next try wait four times as long, up to several minutes of movement, so nothing flickers
// between two steps: a device settles on the step it can hold. With the first step that takes a share of the things away (share below 1), the relief on the walls of drawn buildings (relief.js) goes altogether, and the streaks of the shore's lamps on the water at night, the single flashes of the sun's glitter and the foam at piers (water.js, uLamps) go with it. The yards behind row houses with their fences, poles and washing lines (yards.js) are built only where the worker has room for them, so phones never get them and nothing of them needs a step here. The fences, hedges and sheds behind the houses of the suburbs (suburb-yards.js, computers only) go with that same first step, and so do the lines of fields, pools and parking stalls there (suburb-grounds.js). Pictures while the map stands still, loads, or builds a new place don't count; main.js decides that. The wear on walls (wall-wear.js: stains, flaked stone, board marks) is painted only where a pixel covers less than 40 cm of wall, so the first steps, which make the pixels larger, pull it in towards the eye by themselves; phones never run the close program it lives in. The made-up ground floors of drawn buildings (ground-floors.js) are part of the shops, come and go with them near the eye, and are not built on phones. Pictures while the map stands still, loads, or builds a new place don't count; main.js decides that.
export const LADDER = [{ pixels: 1, share: 1, hills: true }, { pixels: .85, share: 1, hills: true }, { pixels: .72, share: 1, hills: true }, { pixels: .72, share: 1 }, { pixels: .72, share: .75 }, { pixels: .72, share: .5 }, { pixels: .58, share: .5 }, { pixels: .45, share: .5 }];
const WINDOW = 45, SLOW = 30, QUICK = 20, CRAWL = 75;   // pictures in one measurement; milliseconds: slower than this is a step down, quicker a good measurement, and slower than CRAWL on the last step ends in the plain look

export class Pace {
  /** set(step): make a step of the ladder real. plain(): switch to the plain look. now(): the clock, for tests. */
  constructor(set, plain, now = () => performance.now()) { this.set = set; this.plain = plain; this.now = now; this.again(); }
  /** Start from the top, as after the visitor chose the look himself. */
  again() { this.step = 0; this.beats = []; this.last = 0; this.good = 0; this.bad = 0; this.slow = 0; this.patience = 12; this.rose = -1e9; this.gave = false; this.typical = 0; }
  /** Call for every beat of the screen: `counts` only while the map moves and nothing loads. Says whether the step changed. */
  beat(ms, counts) {
    const gap = ms - this.last; this.last = ms; if (!counts) { this.beats.length = 0; return false; } if (gap > 250 || gap <= 0) return false;
    this.beats.push(gap); if (this.beats.length < WINDOW) return false;
    const sorted = this.beats.sort((a, b) => a - b), typical = this.typical = sorted[WINDOW >> 1], most = sorted[Math.floor(WINDOW * .8)]; this.beats = [];
    if (typical > SLOW) {
      this.good = 0; if (this.now() - this.rose < 30000) { this.patience = Math.min(400, this.patience * 4); this.rose = -1e9; }   // that step up was one too many
      if (typical < 50 && !this.slow++) return false;   // one slow measurement can be a place being built; two, or a very slow one, are the device
      this.slow = 0; if (this.step < LADDER.length - 1) return this.go(this.step + 1);
      if (typical > CRAWL && ++this.bad >= 3 && !this.gave) { this.gave = true; this.plain(); } return false;
    }
    this.bad = this.slow = 0; if (typical < QUICK && most < SLOW) { if (++this.good >= this.patience && this.step > 0) { this.rose = this.now(); return this.go(this.step - 1); } } else this.good = 0;
    return false;
  }
  go(step) { const way = Math.sign(step - this.step); while (this.skip?.(step) && LADDER[step + way]) step += way; this.step = step; this.good = 0; this.set(LADDER[step]); return true; }
}
