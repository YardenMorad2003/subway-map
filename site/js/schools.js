// School districts: the ground coloured like the census figures, one figure at a time. Data: tools/schools/.
import { People, inside, points } from './people.js';

/** Districts in the form the census colours expect: one area each, painted in the order of the file. */
const areas = ({ measures, districts, city }) => ({
  measures, mixes: [], born: [], places: [], inner: [city, city],
  hoods: districts.map(([name, , , , , , , x, y, values, , shape]) => [name, 0, 0, values[4] || 0, x, y, values, null, null, shape]),
  tracts: districts.map(([, , , , , , , , , values, , shape], i) => [i, 0, 0, values, null, shape]),
});

export class Schools extends People {
  constructor(raw, renderer) {
    super(areas(raw), renderer);
    this.states = raw.states.map(([name, reading, math, graduate]) => ({ name, reading, math, graduate }));
    raw.districts.forEach(([, title, state, county, layer, grades, year, , , , tests], i) => Object.assign(this.hoods[i], { title, state: this.states[state], county, layer, grades, year, tests, city: i < raw.city }));
    this.zones = raw.zones.map(([schools, note, shape]) => ({ schools: schools.map(([code, name, pupils, reading, math]) => ({ code, name, pupils, reading, math })), note, rings: shape.map(p => p.map(r => points(r))) }));
  }
  /** Every district at a point. Where lower and upper grades have their own, the one for lower grades comes first. */
  over(x, y) { return this.tracts.filter(t => this.holds(t, x, y)).map(t => this.hoods[t.hood]).sort((a, b) => (a.layer === 1) - (b.layer === 1)); }
  /** The city's elementary school zone at a point. */
  zone(x, y) { return this.zones.find(z => z.rings.some(p => inside(p, x, y))) || null; }
}
