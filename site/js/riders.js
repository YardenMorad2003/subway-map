// How busy stations and trains are. Station counts are the MTA's; riders per train are our estimate.
import { newYork } from './timetable.js';
import { isRail } from './rail.js';
import { bullet } from './network.js';

const SEATS = { LI: 105, MN: 105, PA: 35 };   // a car, roughly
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
  loads(rows) { this.load = new Map([...this.load || [], ...rows.map(([r, d, a, b, v]) => [`${r}|${d}|${this.net.byId.get(a).i}|${this.net.byId.get(b).i}`, v])]); }
  /** Metro-North, LIRR and PATH. Their loads come as three days of 24 hours; one row per stretch, in the same order as above. */
  rail(raw) {
    const week = ([work, sat, sun]) => [...Array(5).fill(work), sat, sun].flat(), sum = v => v.reduce((a, b) => a + b, 0);
    this.loads(raw.loads.map(([r, d, a, b, ...days]) => [r, d, a, b, week(days)]));
    for (const [id, s] of Object.entries(raw.stations)) this.byStop.set(id, s.hours ? { rail: true, weekday: sum(s.hours[0]), sat: sum(s.hours[1]), sun: sum(s.hours[2]), hours: week(s.hours) } : { rail: true, year: s.year });
  }
  station(group) {
    const own = group.members.map(s => [this.byStop.get(s.id), bullet(s.routes[0] || '').letter]).filter(([s]) => s); if (!own[0]?.[0].year) return own[0]?.[0];
    return { rail: true, year: own.reduce((sum, [s]) => sum + (s.year || 0), 0), of: [...new Set(own.map(([, name]) => name === 'MNR' ? 'Metro-North' : name))].join(' and ') };
  }

  aboard(run, next, state, when) {
    if (!this.load) return null;
    const p = run.pattern, i = state === 'station' ? Math.min(next + 1, run.to) : next; if (i < 1) return null;
    const v = this.load.get(`${p.route}|${p.dir}|${p.stops[i - 1]}|${p.stops[i]}`); if (!v) return null;
    // Blend between the middles of neighbouring hours, ignoring hours when no train runs this stretch.
    const t = when - .5, h = Math.floor(t), f = t - h, a = v[(h + 168) % 168], b = v[(h + 1) % 168]; if (!a && !b) return null;
    const n = !a ? b : !b ? a : a + (b - a) * f, round = n => Math.max(5, n < 100 ? Math.round(n / 5) * 5 : Math.round(n / 10) * 10);
    if (isRail(p.route)) { const seats = p.cars * SEATS[p.route.slice(0, 2)]; return { rail: true, riders: round(n), seats, limit: seats }; }
    const r = p.route.length === 2 && p.route[1] === 'X' ? p.route[0] : p.route, [cars, max, seats] = this.cars[r] || [p.cars, 145, 42];
    return { riders: round(n), seats: cars * seats, limit: cars * max };
  }
}
