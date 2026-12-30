// What the city's records say about a street, for the cars and people near the camera (life-moves.js) and those seen from the air (tools/life/far.mjs): speed limit, truck route, yellow cabs, people on foot, open street.
// Data: site/data/rules.json, made by tools/life/rules.mjs, which says what is on record and what is our estimate. Computers only; without it, and outside the city, the older rough guesses hold.
const CELL = 2000, { exp, floor, hypot, log, max, min } = Math, bytes = t => Uint8Array.from(atob(t), c => c.charCodeAt(0));
/** Is a day, written as month * 100 + day, in a season that may run over New Year? */
export const within = (day, from, to) => from <= to ? day >= from && day <= to : day >= from || day <= to;
/** Schools are out: about Christmas to New Year, and in July and August. Then nobody closes the street for a school. The days are rough. */
const holidays = day => within(day, 1224, 101) || within(day, 627, 903);
/** What a plan of the open streets says for an hour of the week (0: Monday at midnight) and a day of the year: 0 open to cars, 1 no cars, 2 slow local traffic only. */
export function shut([days, from, to, first, last, kind], week, day) { const d = floor(week / 24) % 7, h = week % 24; return days >> d & 1 && h >= from && h < to && within(day, first, last) && !(kind & 4 && holidays(day)) ? kind & 3 : 0; }

export class Rules {
  constructor(raw, unzip) { this.raw = raw; this.unzip = unzip; this.squares = new Map(); this.shapes = bytes(raw.shapes); this.yellow = raw.yellow; this.trucks = raw.trucks; this.plans = raw.plans; this.day = 0; }
  /** The columns of one square: undefined while they are being unpacked, null where there is nothing. */
  square(k) { const got = this.squares.get(k); if (got !== undefined) return got?.then ? undefined : got; if (!this.raw.blocks[k]) { this.squares.set(k, null); return null; } this.squares.set(k, this.open(k)); return undefined; }
  async open(k) { const a = await this.unzip(this.raw.blocks[k]), n = a.length / 7, open = new Map(), l = this.raw.open[k] || []; for (let i = 0; i < l.length; i += 2) open.set(l[i], this.plans[l[i + 1]]); const got = { n, a, open }; this.squares.set(k, got); return got; }
  /** Give each street of a square its rules. The list has the order of the streets; should the streets have been made anew since, the nearest one within 12 m counts. False while the square is not there yet. */
  learn(k, blocks) {
    const q = this.square(k); if (q === undefined) return false; if (!q) return true; const { n, a, open } = q, [i, j] = k.split('_').map(v => v * CELL), off = (b, m) => hypot(b.x - i - (a[m] + .5) / 256 * CELL, b.y - j - (a[n + m] + .5) / 256 * CELL);
    blocks.forEach((b, at) => { let m = at < n && off(b, at) < 9 ? at : -1; if (m < 0) { let best = 12; for (let u = 0; u < n; u++) { const d = off(b, u); if (d < best) { best = d; m = u; } } } if (m < 0) return;
      b.rule = { mph: (a[n * 2 + m] & 15) * 5, route: a[n * 2 + m] >> 4, cab: a[n * 3 + m] / 80, green: a[n * 4 + m] / 255, people: a[n * 5 + m] ? exp(a[n * 5 + m] / 255 * log(1e4)) * this.raw.shapeScale : 0, shape: a[n * 6 + m] * 168, plan: open.get(m) }; }); return true;
  }
  /** People an hour on both sidewalks together. The hours of the list stand for their middle. */
  walking(rule, week) { const t = (week + 167.5) % 168, u = floor(t), s = v => (this.shapes[rule.shape + v % 168] / 255) ** 2, a = s(u); return rule.people * (a + (s(u + 1) - a) * (t - u)); }
}
/** Metres a second on a free road. Most drive as fast as the limit allows on a wide street, and slower between two rows of parked cars; how much is a guess. */
export const pace = (mph, main) => mph * .447 * (main ? .985 : .752);
