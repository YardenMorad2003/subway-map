// Trains as planned: the MTA's published timetable.
import { isRail } from './rail.js';
const DAY = 86400;
const clock = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', second: 'numeric' });

export function newYork(epoch) {
  const p = Object.fromEntries(clock.formatToParts(new Date(epoch * 1000)).map(x => [x.type, +x.value]));
  return { ...p, seconds: p.hour * 3600 + p.minute * 60 + p.second };
}

export class Timetable {
  constructor(raw, net) {
    this.net = net; this.raw = raw;
    this.profiles = raw.profiles.map(([p, gaps]) => {
      let t = 0; return { pattern: net.patterns[p], offsets: [0, ...gaps.map(g => t += g)] };
    });
    this.services = {};
    for (const [name, groups] of Object.entries(raw.services)) {
      const trips = [];
      for (const [k, starts] of groups) for (const s of starts) {
        const f = this.profiles[k]; trips.push({ profile: k, start: s, end: s + f.offsets[f.offsets.length - 1] });
      }
      this.services[name] = trips.sort((a, b) => a.start - b.start);
    }
    // Usual minutes between neighbouring stops, for filling gaps in the live feed.
    const sum = new Map();
    for (const { pattern: p, offsets: o } of this.profiles) for (let i = 1; i < o.length; i++) {
      const k = p.stops[i - 1] * 10000 + p.stops[i], v = sum.get(k) || [0, 0]; v[0] += o[i] - o[i - 1]; v[1]++; sum.set(k, v);
    }
    this.runtime = (a, b) => { const v = sum.get(a * 10000 + b); return v ? v[0] / v[1] : 100; };
    this.cache = new Map();
  }

  servicesOn(y, m, d) {
    const date = new Date(Date.UTC(y, m - 1, d)), key = date.toISOString().slice(0, 10).replace(/-/g, ''), w = date.getUTCDay();
    const on = new Set([w === 0 ? 'Sunday' : w === 6 ? 'Saturday' : 'Weekday']);
    const ex = this.raw.exceptions[key] || [];
    for (const [s, type] of ex) type === 1 ? on.add(s) : on.delete(s);
    return [...on, ...(this.raw.dates?.[key] || [])];
  }

  /** Every run under way between epochs a and b. */
  runs(a, b = a, rail = false, live = null) {   // rail: only the railroads; live: those of them (LI, MN) whose trains come from their live feed instead
    const ny = newYork(a), out = new Map(), midnight = Math.floor(a) - ny.seconds;
    for (const back of [0, 1]) {
      const day = new Date(Date.UTC(ny.year, ny.month - 1, ny.day - back)), zero = midnight - back * DAY;
      for (const name of this.servicesOn(day.getUTCFullYear(), day.getUTCMonth() + 1, day.getUTCDate())) {
        if (rail && !isRail(name) || live?.has(name.slice(0, 2))) continue;
        for (const t of this.services[name] || []) {
          if (zero + t.start - 40 > b) break;
          if (zero + t.end + 30 < a) continue;
          const key = `${zero}/${name}/${t.profile}/${t.start}`;
          out.set(key, this.cache.get(key) || this.make(key, t, zero));
        }
      }
    }
    if (a === b) this.cache = out;
    return [...out.values()];
  }

  make(key, t, zero) {
    const { pattern, offsets } = this.profiles[t.profile], last = offsets.length - 1, s = zero + t.start;
    const gap = i => offsets[i] - offsets[i - 1];
    // The timetable gives one time per stop; allow about 25 seconds with the doors open, less on short hops.
    return { key, route: pattern.route, pattern, from: 0, to: last, head: pattern.head,
      arr: offsets.map((o, i) => s + o - (i ? Math.min(12, gap(i) * .15) : 40)),
      dep: offsets.map((o, i) => s + o + (i === last ? 30 : i ? Math.min(13, gap(i + 1) * .15) : 0)) };
  }
}
