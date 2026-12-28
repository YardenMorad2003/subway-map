// Who a passer-by might be. Everyone here is invented: tools/persons/build.py makes them from census statistics, and none is a real person or a survey record.
// How often people go out besides work, what for and where to comes from tools/persons/places.py (city travel survey, MTA trips, shops, museums and so on).
// For one spot and hour we work out who is likely to be outside (neighbors, people who work nearby, visitors) and pick one at random.

const SATURDAY_JOBS = [.12, .1, .1, .3, .25, .15, .15, .6, .55, .2, .1, .3, .1, .1, .35, .05, .5, .65, .7, .4, .25];   // share at work on a weekend day, by sector: our judgment
const REACH = { feet: [350, 350], bikes: [2600, 1300], cars: [7000, 3000] };   // metres: how far from home, and from work, people pass by
const near = (hour, at, wide = .55) => { const d = ((hour - at + 36) % 24) - 12; return Math.exp(-d * d / (2 * wide * wide)); };
const HOUR = 1 / (.55 * Math.sqrt(2 * Math.PI));   // turns one trip into its share of an hour, for near() above
const ROLES = ['home', 'back', 'arrive', 'lunch', 'depart', 'local', 'stroll', 'visit', 'drives'];   // stroll: walked over from home nearby; visit: came from further away
const OUTSIDE = .05;   // visitors from outside the city: our guess, and only people who also work here

/** The same seed always gives the same row of numbers from 0 to 1. */
export function dice(text) {
  let h = 2166136261; for (const c of text) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  return () => { h = Math.imul(h ^ h >>> 15, 2246822507) + 0x6d2b79f5 | 0; let t = Math.imul(h ^ h >>> 13, 3266489909); return ((t ^ t >>> 16) >>> 0) / 4294967296; };
}

export class Persons {
  constructor(raw, places, tourists) {
    Object.assign(this, raw); this.places = places; this.tourists = tourists; const p = raw.people, n = this.count = p.age.length; this.weight = Float32Array.from(p.home, h => raw.homes[h][4]);
    // Workers per borough and industry, to share a neighborhood's jobs among the people who might hold them; and how likely each kind of person is to cycle.
    this.workers = Array.from({ length: 6 }, () => new Float64Array(21)); const type = i => (p.age[i] < 30 ? 0 : p.age[i] < 45 ? 1 : p.age[i] < 60 ? 2 : 3) * 2 + p.woman[i], all = new Float64Array(8), cycle = new Float64Array(8);
    for (let i = 0; i < n; i++) { if (p.work[i] && p.mode[i] !== 11) this.workers[p.work[i]][p.sector[i]] += this.weight[i]; if (p.mode[i]) { all[type(i)] += this.weight[i]; if (p.mode[i] === 9) cycle[type(i)] += this.weight[i]; } }
    const most = Math.max(...cycle.map((v, i) => v / all[i])); this.cycles = Float32Array.from({ length: n }, (_, i) => cycle[type(i)] / all[type(i)] / most);
    this.keen = this.cycles.reduce((a, v, i) => a + v * this.weight[i] * (p.mode[i] === 9 ? 6 : 1), 0) / this.weight.reduce((a, b) => a + b, 0);
    const ages = [25, 35, 45, 55, 65, 75], incomes = [25e3, 5e4, 75e3, 1e5, 2e5], band = (list, v) => list.reduce((n, c) => n + (v >= c), 0);
    this.habits = Array.from({ length: n }, (_, i) => { const a = places.income[band(incomes, (p.together[i] || p.income[i]) * 500)], b = places.age[band(ages, p.age[i])]; return a.map((v, u) => v * b[u]); });
    const jobs = test => new Set(raw.jobs.flatMap((j, i) => test.test(j) ? [i] : [])); this.driving = jobs(/^(Taxi or app driver|Truck or delivery driver|Shuttle driver)/); this.courier = jobs(/^Courier/);
  }
  /** How many people in each part of life are likely to be outside at (x, y): one weight per person and role. */
  odds(x, y, kind, hour) {
    const { people: p, count, weight, places: go, habits } = this, day = Math.floor(hour / 24) % 7, h = hour % 24, off = day > 4 ? 1 : 0, now = Math.floor(h), [homeReach, workReach] = REACH[kind], H = this.homes.length;
    const lives = new Float64Array(H), close = new Float64Array(H), works = Array.from({ length: 6 }, () => new Float64Array(21)); let closest = null, gap = Infinity;
    for (const t of this.tracts) {
      const d = Math.hypot(t[0] - x, t[1] - y); if (d < gap) { gap = d; closest = t; } const a = Math.exp(-((d / homeReach) ** 2)), b = Math.exp(-((d / workReach) ** 2));
      close[t[2]] += t[3] * Math.exp(-(d + 120) / 420); if (a > 1e-3) lives[t[2]] += t[3] * a; if (b > 1e-3 && t.length > 4) { const w = works[this.homes[t[2]][1]]; for (let s = 1; s <= 20; s++) w[s] += t[3 + s] * b; }
    }
    if (!lives.some(v => v)) lives[closest[2]] = 1;   // open country: whoever lives closest
    // Trips that end near here, by reason and home area: on foot from close by, and riding from further away.
    const U = go.why.length, all = close.reduce((a, b) => a + b, 0), foot = new Float64Array(U), ride = Array.from({ length: U }, () => new Float64Array(H)), drawn = go.why.map(() => []), tracts = go.points.length - go.named.length;
    const rest = go.modes.transit + go.modes.car + go.modes.bike, part = { feet: q => go.ride[q], bikes: q => go.ride[q].map((v, u) => (v + go.car[q][u]) * go.modes.bike / rest), cars: q => go.car[q] }[kind];
    go.points.forEach(([px, py], q) => {
      const reach = q < tracts || kind !== 'feet' ? homeReach : 260, k = Math.exp(-((Math.hypot(px - x, py - y) / reach) ** 2)); if (k < 1e-3 || q >= tracts && (now < go.open[q - tracts][0] || now >= go.open[q - tracts][1])) return; const v = part(q);
      for (let u = 0; u < U; u++) { const n = v[u] * k, f = kind === 'feet' ? go.foot[q][u] * k : 0; foot[u] += f; if (n) for (let a = 0; a < go.origin[q].length; a++) ride[u][a] += n * go.origin[q][a] / 1000; if (q >= tracts && n + f) drawn[u].push([go.named[q - tracts], n, f]); }
    });
    const total = this.total ||= this.homes.map((_, q) => p.home.reduce((n, v, i) => n + (v === q ? weight[i] : 0), 0)), O = ROLES.map(() => new Float64Array(count)), away = this.away ||= total.reduce((n, v, q) => n + (this.homes[q][1] ? 0 : v), 0);
    const when = go.hours[off].map((v, u) => v[now] * (go.days[off][u] ?? 1)), back = go.hours[off][U][now], came = ride.map(v => v.reduce((a, b) => a + b, 0) * OUTSIDE), walks = kind === 'feet' ? (go.modes.walk + go.modes.transit) : kind === 'bikes' ? go.modes.bike : go.modes.car, share = walks / (go.modes.walk + rest);
    this.scene = { when, foot, ride, drawn, all, close };
    for (let i = 0; i < count; i++) {
      const m = p.mode[i], w = weight[i], q = p.home[i], s = p.sector[i], local = this.homes[q][1] > 0, commutes = p.work[i] && m !== 11 && p.arrive[i] >= 0, today = off ? SATURDAY_JOBS[s] : .92;
      const suits = kind === 'feet' ? (m === 1 ? .25 : 1) : kind === 'bikes' ? (m === 9 ? 1 : 0) : m === 1 || m === 7 || m === 8 ? 1 : 0;   // does the trip to work look like this one?
      const able = kind === 'feet' ? (p.age[i] > 79 ? .7 : 1) : kind === 'bikes' ? this.cycles[i] * (m === 9 ? 6 : 1) / this.keen : p.car[i] ? 1.5 : .45;
      let free = 1;
      if (commutes) {
        const leave = p.leave[i] / 4, arrive = p.arrive[i] / 4, long = Math.min(12, p.hours[i] / (p.hours[i] >= 35 ? 5 : 4)) + .75, end = arrive + long, since = (h - arrive + 24) % 24; free = (since < long ? 1 - .8 * today : 1) * (1 + .4 * today);   // little spare time at work, a bit more around it
        const here = lives[q] * w / total[q] * suits * today * HOUR, there = works[p.work[i]][s] && this.workers[p.work[i]][s] ? works[p.work[i]][s] * w / this.workers[p.work[i]][s] * today * HOUR : 0;
        O[0][i] = here * near(h, leave); O[1][i] = here * near(h, end + p.minutes[i] / 12);
        O[2][i] = there * suits * near(h, arrive); O[4][i] = there * suits * near(h, end); if (kind === 'feet' && long > 5) O[3][i] = there * .5 * near(h, arrive + long / 2, .8);
      }
      const mine = habits[i], person = w / total[q] * able * free; let trips = 0, strolls = 0, visits = 0;
      for (let u = 0; u < U; u++) { const v = mine[u] * when[u]; trips += mine[u] * go.daily[u] * (.4 * when[u] + .4 * back * (go.days[off][u])); strolls += v * foot[u]; visits += v * (local ? ride[u][q] : came[u]); }
      if (local) { O[5][i] = lives[q] * person * trips * share; O[6][i] = all ? 2 * strolls * person * close[q] / all : 0; }
      O[7][i] = 2 * visits * (local ? person : w / away * able * free);
    }
    // People who drive or deliver for a living. Their share of traffic is our judgment.
    const paid = kind === 'cars' ? this.driving : kind === 'bikes' ? this.courier : null;
    if (paid) {
      const sum = O.reduce((a, o) => a + o.reduce((b, v) => b + v, 0), 0), share = kind === 'bikes' ? .18 : closest && this.homes[closest[2]][1] === 1 ? .35 : .18; let of = 0;
      for (let i = 0; i < count; i++) if (paid.has(p.job[i])) of += O[8][i] = weight[i] * (this.homes[p.home[i]][1] ? 1 : .3); if (of) for (let i = 0; i < count; i++) O[8][i] *= sum * share / (1 - share) / of;
    }
    return O;
  }
  /** Pick someone for this spot and hour, and sum up everyone it could have been. */
  choose(x, y, kind, hour, seed) {
    const O = this.odds(x, y, kind, hour), { people: p, count } = this, both = new Float64Array(count), roll = dice(seed), role = O.map(o => o.reduce((a, b) => a + b, 0)), all = role.reduce((a, b) => a + b, 0);
    for (const o of O) for (let i = 0; i < count; i++) both[i] += o[i];
    const pick = (list, sum) => { let r = roll() * sum; for (let i = 0; i < list.length; i++) if ((r -= list[i]) < 0) return i; return Math.max(0, list.findLastIndex(v => v > 0)); };
    const away = kind === 'feet' && this.tourists ? this.tourists.odds(x, y, hour) : [], visitors = away.reduce((a, b) => a + b, 0), share = visitors / (visitors + all), tourist = visitors > 0 && roll() < share;
    const r = pick(role, all), i = pick(O[r], role[r]);
    // What for, and whether it's one of the well-known places nearby.
    const { when, ride, foot, drawn } = this.scene, role_ = ROLES[r], out = role_ === 'stroll' || role_ === 'visit' || role_ === 'local'; let why = null, to = null;
    if (out) {
      const u = this.habits[i].map((v, u) => v * when[u] * (role_ === 'local' ? this.places.daily[u] : role_ === 'stroll' ? foot[u] : ride[u][p.home[i]] ?? 0)), sum = u.reduce((a, b) => a + b, 0), k = sum ? pick(u, sum) : 0; why = this.places.why[k];
      if (role_ !== 'local') { let n = roll() * (role_ === 'stroll' ? foot[k] : ride[k].reduce((a, b) => a + b, 0)); for (const [name, a, b] of drawn[k]) if ((n -= role_ === 'stroll' ? b : a) < 0) { to = name; break; } }
    }
    const part = test => { let n = 0; for (let j = 0; j < count; j++) if (test(j)) n += both[j]; return n / all; }, jobs = new Map(); let working = 0, squares = 0; const pays = [];
    for (let j = 0; j < count; j++) if (!p.status[j] && both[j]) { working += both[j]; squares += both[j] ** 2; jobs.set(p.job[j], (jobs.get(p.job[j]) || 0) + both[j]); pays.push([p.pay[j] * 500, both[j]]); }
    pays.sort((a, b) => a[0] - b[0]); let half = working / 2; const middle = pays.find(v => (half -= v[1]) <= 0)?.[0];
    const who = tourist ? this.tourists.choose(pick(away, visitors), roll) : { ...this.person(i), role: role_, why, to };
    return { ...who, kind, hour, around: { tourists: kind === 'feet' && this.tourists ? share : null, work: (role[2] + role[3] + role[4]) / all * (1 - share), local: (role[0] + role[1] + role[5] + role[6]) / all * (1 - share), degree: part(j => p.edu[j] >= 4), abroad: part(j => !this.american(p.born[j])), pay: middle, jobs: working ** 2 < squares * 200 ? [] : [...jobs].sort((a, b) => b[1] - a[1]).slice(0, 3).map(([j, n]) => [this.jobs[j], n / working]) } };
  }
  american(b) { this.states ||= new Set(this.born.slice(0, this.born.indexOf('U.S. Virgin Islands') + 1)); return this.states.has(this.born[b]); }
  person(i) {
    const p = this.people, o = { i }; for (const k in p) o[k] = p[k][i]; const [home, boro] = this.homes[o.home], pay = o.pay * 500; let above = this.pay.findIndex(v => v > pay); if (above < 0) above = 99;
    return { ...o, home, boro, pay, above, income: o.income * 500, together: o.together * 500, job: this.jobs[o.job], trade: this.trades[o.trade], native: this.american(o.born), born: this.born[o.born], tongue: this.tongues[o.tongue], rent: o.rent * 50, minutes: o.minutes * 5 };
  }
}
