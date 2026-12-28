// Invented tourists. tools/persons/tourists.py makes them from published visitor statistics; none is a real person.
// Each place that draws tourists (hotels, sights, shopping and eating streets) has the number of visits it gets from them on an average day and a clock of when they come.

const REACH = 320;   // metres: how far around a hotel or a sight its visitors are seen on foot

export class Tourists {
  constructor(raw) { Object.assign(this, raw); this.count = raw.people.from.length; }
  /** Tourists likely to be on foot around (x, y): one weight per place that draws them, in the same units as Persons.odds. */
  odds(x, y, hour) {
    const day = Math.floor(hour / 24) % 7, off = day > 4 ? 1 : 0, now = Math.floor(hour % 24);
    return this.points.map(([px, py, visits, clock]) => { const k = Math.exp(-((Math.hypot(px - x, py - y) / REACH) ** 2)); return k < 1e-3 ? 0 : 2 * visits * k * this.clocks[clock][off][now]; });
  }
  /** One tourist drawn to place q. */
  choose(q, roll) {
    const [, , , clock, name, foreign] = this.points[q], p = this.people, business = this.business[clock], place = this.kinds[clock]; let i = 0;
    for (let n = 0; n < 200; n++) {
      i = Math.floor(roll() * this.count); const fits = place === 'hotel' ? p.nights[i] && p.stay[i] === 0 : place !== 'host' || p.stay[i] === 1;
      if (fits && (p.from[i] >= this.abroad ? foreign : 1 - foreign) > roll() && roll() < (p.why[i] === 1 ? business : 1)) break;
    }
    const o = { i }; for (const k in p) o[k] = p[k][i];
    return { ...o, tourist: true, foreign: o.from >= this.abroad, from: this.places[o.from], place, to: name >= 0 ? this.names[name] : null };
  }
}
