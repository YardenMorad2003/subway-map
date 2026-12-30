// Live trains of the Long Island Rail Road and Metro-North, matched to our tracks. README: "Live railroads".
// Their feeds differ from the subway's: stops are plain numbers without a direction, the whole trip stays listed with its passed stops, and Metro-North reports its vehicles
// apart from its trips. Where a train is comes from its times at the stops, which the railroads keep up to date with its delay.
export const RAILROADS = [['LI', 'LIRR'], ['MN', 'Metro-North']];   // in the order the helper hands them out
const LONGEST = 5 * 3600;   // no train of theirs is under way longer; yesterday's trips stay in the feed at times

export class Rails {
  constructor(net, timetable) { this.net = net; this.timetable = timetable; this.feeds = new Map(); this.matched = new Map(); this.lines = new Map(RAILROADS.map(([k]) => [k, net.patterns.filter(p => p.route.startsWith(k))])); }

  /** Take in one railroad's feed. */
  accept(system, feed) {
    const old = this.feeds.get(system); if (old && old.timestamp > feed.timestamp) return; const runs = [], dropped = [];
    for (const t of feed.trips.values()) if (t.stops.length) { const r = this.run(t, feed.timestamp, system); r ? runs.push(r) : dropped.push(t); }
    this.feeds.set(system, { timestamp: feed.timestamp, runs, dropped });
  }
  /** The railroads whose news is recent, and that have any trains: an empty feed is a fault, not a railroad standing still. */
  fresh(now, stale) { return new Set([...this.feeds].filter(([, f]) => now - f.timestamp < stale && f.runs.length).map(([k]) => k)); }
  all(now, stale) { const on = this.fresh(now, stale); return [...this.feeds].filter(([k]) => on.has(k)).flatMap(([, f]) => f.runs); }
  runs(now, stale) { return this.all(now, stale).filter(r => now > r.arr[r.from] && now < r.dep[r.to] && r.dep[r.to] - r.arr[r.from] < LONGEST); }

  /** The way of ours that makes these stops in this order, with as few others as possible; on its own line if there is one. */
  match(system, route, ids) {
    const memo = system + route + '|' + ids.join(); if (this.matched.has(memo)) return this.matched.get(memo); let best = null, least = Infinity;
    for (const p of this.lines.get(system)) {
      let k = 0; for (const s of ids) { k = p.stops.indexOf(s, k) + 1; if (!k) break; } if (!k) continue;
      const more = p.stops.length - ids.length + (p.route === system + route ? 0 : 1000) + (p.stops[p.stops.length - 1] === ids[ids.length - 1] ? 0 : .5); if (more < least) { least = more; best = p; }
    }
    if (this.matched.size > 4000) this.matched.clear(); this.matched.set(memo, best); return best;
  }

  run(t, feedTime, system) {
    const stops = []; for (const s of t.stops) { const i = this.net.byId.get(system + s.stop)?.i, at = s.arr || s.dep; if (i !== undefined && (at || !stops.length)) stops.push([i, at, s.dep || at]); }   // some first stops have no time: the train was there
    while (stops.length && !stops[0][1]) stops.shift(); if (!stops.length) return null;
    const p = this.match(system, t.route, stops.map(s => s[0])); if (!p) return null; const n = p.stops.length, arr = new Array(n).fill(0), dep = new Array(n).fill(0), served = new Set(); let k = 0, first = -1, last = -1;
    for (const [i, a, d] of stops) { const j = p.stops.indexOf(i, k); k = j + 1; served.add(j); arr[j] = a; dep[j] = Math.max(a, d); if (first < 0) first = j; last = j; }
    // Seldom a stop is named that our way passes without the feed saying so: share the time by distance.
    for (let j = first + 1; j < last; j++) if (!served.has(j)) { let e = j; while (!served.has(e)) e++; const s = j - 1, from = dep[s], span = p.pos[e] - p.pos[s] || 1; for (; j < e; j++) arr[j] = dep[j] = from + (arr[e] - from) * (p.pos[j] - p.pos[s]) / span; }
    if (first === last) return null;   // one stop is no journey
    // One time for each stop: the doors are open for some seconds around it, as in the timetable.
    for (let j = last; j >= first; j--) if (served.has(j)) { const gap = j > first ? arr[j] - dep[j - 1] : 0, next = j < last ? arr[j + 1] - dep[j] : 0; arr[j] -= j === first ? 40 : Math.min(12, Math.max(0, gap) * .15); dep[j] += j === last ? 30 : j === first ? 0 : Math.min(13, Math.max(0, next) * .15); }
    for (let j = first + 1; j <= last; j++) { arr[j] = Math.max(arr[j], dep[j - 1] + 1); dep[j] = Math.max(dep[j], arr[j]); }
    return { key: system + t.key, route: p.route, pattern: p, from: first, to: last, arr, dep, hold: null, moving: arr[first] <= feedTime, feedTime, head: this.net.stations[p.stops[last]].name, skips: i => i > first && !served.has(i) };
  }
}
