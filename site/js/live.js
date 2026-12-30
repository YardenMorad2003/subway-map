// Trains as they are: the MTA's live feeds, matched to our track shapes.
import { decodeFeed } from './gtfsrt.js';
import { RAILROADS, Rails } from './rails.js';

// Our own small server, which keeps a copy of the feeds (feed-helper/README.md). The MTA's terms ask for that: visitors shouldn't read straight from its servers.
// Empty: it isn't set up yet. Then the subway is read as before and the railroads follow their timetables; they never read from the MTA directly.
export const HELPER = '';

const BASE = 'https://api-endpoint.mta.info/Dataservice/mtagtfsfeeds/nyct%2Fgtfs';
export const FEEDS = ['', '-ace', '-bdfm', '-g', '-jz', '-nqrw', '-l', '-si'];
const LINES = { '': '1 2 3 4 5 6 7', '-ace': 'A C E', '-bdfm': 'B D F M', '-g': 'G', '-jz': 'J Z', '-nqrw': 'N Q R W', '-l': 'L', '-si': 'SIR' };
const STALE = 240;

export class Live {
  constructor(net, timetable) {
    this.net = net; this.timetable = timetable; this.feeds = new Map(); this.matched = new Map(); this.rails = new Rails(net, timetable); this.helper = HELPER.replace(/\/+$/, '');
    this.byRoute = new Map();
    for (const p of net.patterns) this.byRoute.set(p.route, [...(this.byRoute.get(p.route) || []), p]);
  }

  async refresh(get = fetch) {
    if (this.helper) return void await Promise.all([this.group('subway', FEEDS, (f, feed) => this.accept(f, feed), get), this.group('rail', RAILROADS.map(r => r[0]), (k, feed) => this.rails.accept(k, feed), get)]);
    await Promise.all(FEEDS.map(async f => {
      const stop = new AbortController(), timer = setTimeout(() => stop.abort(), 12000);
      try {
        const r = await get(BASE + f, { signal: stop.signal, cache: 'no-store' });
        if (!r.ok) throw new Error('HTTP ' + r.status);
        this.accept(f, decodeFeed(new Uint8Array(await r.arrayBuffer())));
      } catch { /* keep the last good copy until it goes stale */ } finally { clearTimeout(timer); }
    }));
  }

  /** Several feeds in one answer of the helper: for each, four bytes with its length, then the feed; length 0 means there is none right now. */
  async group(name, names, accept, get) {
    const stop = new AbortController(), timer = setTimeout(() => stop.abort(), 12000);
    try {
      const r = await get(`${this.helper}/${name}`, { signal: stop.signal, cache: 'no-store' }); if (!r.ok) throw new Error('HTTP ' + r.status);
      const all = new Uint8Array(await r.arrayBuffer()), view = new DataView(all.buffer); let at = 0;
      for (const f of names) { if (at + 4 > all.length) break; const n = view.getUint32(at); at += 4; if (n) try { accept(f, decodeFeed(all.subarray(at, at + n))); } catch { /* one broken feed doesn't spoil the others */ } at += n; }
    } catch { /* keep the last good copy until it goes stale */ } finally { clearTimeout(timer); }
  }

  accept(name, feed) {
    const old = this.feeds.get(name);
    if (old && old.timestamp > feed.timestamp) return;
    const runs = [], dropped = [];
    for (const t of feed.trips.values()) { const r = this.run(t, feed.timestamp, name); r ? runs.push(r) : dropped.push(t); }
    this.feeds.set(name, { timestamp: feed.timestamp, runs, dropped });
  }

  status(now) {
    const fresh = [...this.feeds].filter(([, f]) => now - f.timestamp < STALE);
    const missing = FEEDS.filter(f => !fresh.some(([n]) => n === f)).map(f => LINES[f]);
    return { ok: fresh.length > 0, missing, age: fresh.length ? Math.max(0, now - Math.min(...fresh.map(([, f]) => f.timestamp))) : null };
  }

  all(now) { return [...this.feeds.values()].filter(f => now - f.timestamp < STALE).flatMap(f => f.runs); }

  /** The railroads that are live now, as the first two letters of their lines, and their trains. */
  railroads(now) { return this.rails.fresh(now, STALE); }
  railRuns(now) { return this.rails.runs(now, STALE); }
  railAll(now) { return this.rails.all(now, STALE).filter(r => now < r.dep[r.to]); }

  runs(now) {
    return this.all(now).filter(r => {
      if (r.assigned === false && !r.moving) return false;                          // planned, but no train has been given to it
      if (!r.moving && r.dep[r.from] - now > 120) return false;                 // waiting to start
      if (r.moving && r.dep[r.to] < r.feedTime - 900) return false;                 // abandoned hours ago but never removed
      const gone = Math.max(r.arr[r.to] + 45, r.moving ? r.feedTime + 60 : 0);
      return now < gone;
    });
  }

  match(t) {
    const route = t.route === 'SS' ? 'SI' : t.route, suffix = t.id.split('_')[1] || '';
    const ids = t.stops.map(s => this.net.byId.get(s.stop.slice(0, -1))?.i).filter(i => i !== undefined);
    if (!ids.length && t.at) { const s = this.net.byId.get(t.at.stop.slice(0, -1)); if (s) ids.push(s.i); }
    if (!ids.length) return null;
    const dir = (t.stops[0]?.stop || t.at?.stop || '').slice(-1) === 'S' ? 1 : 0;
    const memo = suffix + '|' + route + '|' + dir + '|' + ids.join();
    if (this.matched.has(memo)) return this.matched.get(memo);
    const score = p => {
      let k = 0, hit = 0;
      for (const s of ids) { const j = p.stops.indexOf(s, k); if (j >= 0) { hit++; k = j + 1; } }
      return hit;
    };
    const pick = list => {
      let best = null, top = 0;
      for (const p of list) {
        if (p.dir !== dir) continue;
        const v = score(p) - (p.stops.length - ids.length) * .001 - (p.stops[p.stops.length - 1] === ids[ids.length - 1] ? 0 : .3);
        if (v > top) { top = v; best = p; }
      }
      return best;
    };
    let p = (this.net.byShape.get(suffix) || []).find(q => score(q) === ids.length)
      || pick(this.byRoute.get(route) || []);
    if (!p || score(p) < ids.length) { const other = pick(this.net.patterns); if (other && (!p || score(other) > score(p) + 1)) p = other; }  // rerouted over another line
    if (this.matched.size > 6000) this.matched.clear();
    this.matched.set(memo, p);
    return p;
  }

  run(t, feedTime, feedName) {
    // Finished trips linger in the feed with no stops left, sometimes for hours.
    if (!t.stops.length && (!t.at || feedTime - t.at.time > 300)) return null;
    const p = this.match(t); if (!p) return null;
    const n = p.stops.length, arr = new Array(n).fill(0), dep = new Array(n).fill(0);
    let first = -1, last = -1, k = 0;
    for (const s of t.stops) {
      const i = this.net.byId.get(s.stop.slice(0, -1))?.i, j = i === undefined ? -1 : p.stops.indexOf(i, k);
      if (j < 0) continue;
      k = j + 1; arr[j] = s.arr || s.dep; dep[j] = Math.max(s.dep || s.arr, arr[j]);
      if (dep[j] === arr[j]) { arr[j] -= 8; dep[j] += 14; }
      if (first < 0) first = j; last = j;
    }
    const atStop = t.at ? this.net.byId.get(t.at.stop.slice(0, -1))?.i : undefined;
    const at = atStop === undefined ? -1 : p.stops.indexOf(atStop);
    if (first < 0) { if (at < 0) return null; first = last = at; arr[at] = dep[at] = t.at.time || feedTime; }
    // Stops the train skips on this pattern, or that the feed leaves out: share the time by distance.
    for (let j = first + 1; j < last; j++) if (!arr[j]) {
      let e = j; while (!arr[e]) e++;
      const s = j - 1, span = p.pos[e] - p.pos[s] || 1;
      for (let q = j; q < e; q++) arr[q] = dep[q] = dep[s] + (arr[e] - dep[s]) * (p.pos[q] - p.pos[s]) / span;
      j = e;
    }
    const served = new Set(t.stops.map(s => this.net.byId.get(s.stop.slice(0, -1))?.i));
    let from = first; 
    // A trip nobody has been assigned to carries a placeholder report stamped with its future start.
    const moving = !!t.at && (t.assigned === true || t.at.time <= feedTime);
    // The feed drops stops once passed, so work back to the previous one from the usual running time.
    const left = moving && feedName !== '' && t.at.status === 1 && at >= 0 && at < first;
    if (left) {
      from = at; dep[at] = Math.max(t.at.time, t.at.time >= feedTime - 20 ? feedTime + 5 : 0); arr[at] = dep[at] - 25;
      for (let j = at + 1; j < first; j++) arr[j] = dep[j] = dep[at] + (arr[first] - dep[at]) * (p.pos[j] - p.pos[at]) / (p.pos[first] - p.pos[at] || 1);
    } else if (moving && first > 0 && !(at === first && t.at.status === 1)) {
      const usual = this.timetable.runtime(p.stops[first - 1], p.stops[first]);
      from = first - 1; dep[from] = arr[first] - usual; arr[from] = dep[from] - 25;
      if (at === from && t.at.status === 1) dep[from] = Math.max(dep[from], feedTime + 5);
    }
    const settle = () => { for (let j = from + 1; j <= last; j++) { arr[j] = Math.max(arr[j], dep[j - 1] + 1); dep[j] = Math.max(dep[j], arr[j]); } };
    // Numbered lines say "stopped" once, on arrival. Lettered lines keep re-stamping it while the train
    // stands there, so an old stamp means the train left at about that time.
    const trusted = feedName === '' || t.at?.status !== 1 || t.at.time >= feedTime - 20;
    settle();
    const hold = moving && trusted && at >= from && at <= last ? { i: at, stopped: t.at.status === 1 } : null;
    return { key: t.key, route: t.route === 'SS' ? 'SI' : t.route || p.route, pattern: p, from, to: last, arr, dep, hold, moving, feedTime,
      assigned: t.assigned, seen: t.at?.time || 0, head: this.net.stations[p.stops[last]].name, skips: i => i > from && !served.has(p.stops[i]) };
  }
}
