// How busy stations and trains are. Station counts are the MTA's; riders per train are our estimate.
import { newYork } from './timetable.js';
import { isRail } from './rail.js';
import { bullet } from './network.js';

const SEATS = { LI: 105, MN: 105, PA: 35, NJ: 120, NJ4: 68, NJ13: 68 };   // a car, roughly
export const hourOfWeek = epoch => { const n = newYork(epoch), d = (new Date(Date.UTC(n.year, n.month - 1, n.day)).getUTCDay() + 6) % 7; return d * 24 + n.seconds / 3600; };

export class Riders {
  constructor(raw, net) {
    this.net = net; this.cars = raw.cars; this.byStop = new Map(); this.ranked = raw.stations.filter(s => s[4] !== null).length;
    this.week = new Float32Array(168);
    for (const [, stops, borough, ada, weekday, sat, sun, rank, hours] of raw.stations) {
      const s = { borough, ada, weekday, sat, sun, rank, hours }; for (const id of stops) this.byStop.set(id, s);
      if (hours) hours.forEach((v, i) => this.week[i] += v || 0);
    }
  }
  /** Riders per train on each stretch of line, by hour of the week. */
  loads(rows) { this.load = new Map([...this.load || [], ...rows.map(([r, d, a, b, v]) => [`${r}|${d}|${this.net.byId.get(a).i}|${this.net.byId.get(b).i}`, Float32Array.from(v)])]); }
  /** The railroads. Their loads come as three days of 24 hours; one row per stretch, in the same order as above. */
  rail(raw) {
    const week = ([work, sat, sun]) => [...Array(5).fill(work), sat, sun].flat(), sum = v => v.reduce((a, b) => a + b, 0);
    this.loads(raw.loads.map(([r, d, a, b, ...days]) => [r, d, a, b, week(days)]));
    this.trainSeats = raw.seats;   // Amtrak's, by route
    for (const [id, s] of Object.entries(raw.stations)) this.byStop.set(id, s.hours ? { rail: true, weekday: sum(s.hours[0]), sat: sum(s.hours[1]), sun: sum(s.hours[2]), hours: week(s.hours) } : { rail: true, ...s });
  }
  station(group) {
    const own = group.members.map(s => this.byStop.get(s.id)).filter(Boolean); return own.find(s => s.hours) || own[0];
  }

  /** At a railroad station: how many trips start there, for each railroad. */
  starts(group) {
    const all = new Map();
    for (const s of group.members) {
      const n = this.byStop.get(s.id); if (!n?.rail) continue;
      const name = n.tram ? 'light rail' : n.mnr ? 'Metro-North' : s.id.startsWith('NJ') ? 'NJ Transit' : { MNR: 'Metro-North' }[bullet(s.routes[0]).letter] || bullet(s.routes[0]).letter, sum = all.get(name) || { name, year: 0, day: 0 };
      sum.year += n.year || 0; sum.day += n.day || (n.hours ? n.weekday : 0); all.set(name, sum);
    }
    return [...all.values()].sort((a, b) => (b.year / 300 + b.day) - (a.year / 300 + a.day));
  }

  aboard(run, next, state, when) {
    if (!this.load) return null;
    const p = run.pattern, i = state === 'station' ? Math.min(next + 1, run.to) : next; if (i < 1) return null;
    const v = this.load.get(`${p.route}|${p.dir}|${p.stops[i - 1]}|${p.stops[i]}`); if (!v) return null;
    // Blend between the middles of neighbouring hours, ignoring hours when no train runs this stretch.
    const t = when - .5, h = Math.floor(t), f = t - h, a = v[(h + 168) % 168], b = v[(h + 1) % 168] || (a ? 0 : v[(h + 167) % 168]); if (!a && !b) return null;   // a long stretch can have begun an hour earlier
    const n = !a ? b : !b ? a : a + (b - a) * f, round = n => Math.max(5, n < 100 ? Math.round(n / 5) * 5 : Math.round(n / 10) * 10);
    if (isRail(p.route)) { const amtrak = p.route.startsWith('AM'), seats = amtrak ? this.trainSeats?.[p.route] || 300 : p.cars * (SEATS[p.route] || SEATS[p.route.slice(0, 2)]); return { rail: true, amtrak, riders: round(n), seats, limit: seats }; }
    const r = p.route.length === 2 && p.route[1] === 'X' ? p.route[0] : p.route, [cars, max, seats] = this.cars[r] || [p.cars, 145, 42];
    return { riders: round(n), seats: cars * seats, limit: cars * max };
  }
}
