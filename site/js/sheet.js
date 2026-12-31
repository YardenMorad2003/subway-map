// The panel at the bottom (at the left on a computer): one train, one station, or one line.
import { EXAMS } from './labels.js';
import { bullet, serves } from './network.js';
import { isRail } from './rail.js';
import { locate } from './motion.js';
import { hourOfWeek } from './riders.js';
import { say } from './people.js';
import { dollars } from './firms.js';
import { KINDS, rough, tag } from './homes.js';
import { photo } from './photo.js';
import { OWNERS } from './employers.js';
import { degrees, words } from './weather.js';
import { when } from './open-streets.js';

const el = (tag, props = {}, ...kids) => { const n = document.createElement(tag); for (const [k, v] of Object.entries(props)) k.startsWith('on') ? n.addEventListener(k.slice(2), v) : k === 'class' ? n.className = v : k === 'css' ? Object.entries(v).forEach(([a, b]) => n.style.setProperty(a, b)) : n.setAttribute(k, v); n.append(...kids.filter(k => k !== null && k !== undefined)); return n; };
const ICON = { ride: 'M4 5h16v10H4zM7 19l2-4M17 19l-2-4M4 11h16', line: 'M3 12h18M6 9l-3 3 3 3M18 9l3 3-3 3', close: 'M6 6l12 12M18 6 6 18', plane: 'M12 3v6l8 5v1l-8-2v5l2 2h-4l2-2v-5l-8 2v-1l8-5', find: 'M12 3v4M12 17v4M3 12h4M17 12h4M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8' };
const icon = d => { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), p = document.createElementNS(s.namespaceURI, 'path'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('class', 'line'); p.setAttribute('d', d); s.append(p); return s; };

export function distance(m) {
  const mi = m / 1609.34; return mi < .1 ? Math.max(0, Math.round(m * 3.281 / 10) * 10) + ' ft' : mi.toFixed(1) + ' mi';
}
export const minutes = s => s < 30 ? 'Now' : Math.max(1, Math.round(s / 60)) + ' min';

const num = n => n.toLocaleString('en-US'), clock = h => `${h % 12 || 12} ${h < 12 ? 'AM' : 'PM'}`, time = s => { const m = Math.floor(s / 60) % 1440, h = Math.floor(m / 60); return `${h % 12 || 12}:${String(m % 60).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`; }, DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

const grade = g => ({ PK: 'pre-K', KG: 'K', K: 'K' })[g] || String(+g), grades = g => g === 'ungraded' ? 'Ungraded' : `Grades ${g.split('-').map(grade).join(' to ')}`;

/** A number of students, which the city hides when it is 5 or less. */
const few = n => n === null ? '' : n === '0 to 5' ? '5 or fewer' : num(n);
const took = v => v.shsat_took_pct === null ? null : `${Math.round(v.shsat_took_pct)}% of its ${num(v.eighth_graders_applying_to_high_school)} eighth graders`;

export class Sheet {
  constructor(root, net, act) { this.root = root; this.net = net; this.act = act; this.key = ''; }
  badge(route, small) {
    const { letter, diamond } = bullet(route), i = this.net.routes[route] || this.net.routes.GS;
    return el('span', { class: 'b' + (small ? ' s' : '') + (diamond ? ' express' : '') + (letter.length > 1 ? ' wide' : ''), css: { '--c': i.color, '--t': i.text }, 'aria-label': `${letter} train` }, el('span', {}, letter));
  }
  close() { this.root.hidden = true; this.root.replaceChildren(); this.key = ''; }
  /** Rebuild only when the contents change, so scrolling and focus survive the clock ticking. */
  show(key, build) {
    if (this.key === key) return false;
    const top = this.key.split('#')[0] === key.split('#')[0] ? [this.root.scrollTop, this.root.querySelector('.stops')?.scrollLeft || 0] : [0, 0];
    this.key = key; this.root.replaceChildren(...build()); this.root.hidden = false; this.root.scrollTop = top[0];
    const s = this.root.querySelector('.stops'); if (s) s.scrollLeft = top[1]; return true;
  }
  head(badge, title) { return el('header', {}, ...(badge ? [badge] : []), el('h2', {}, title), el('button', { class: 'icon', type: 'button', 'aria-label': 'Close', onclick: () => this.act.clear() }, icon(ICON.close))); }
  action(name, label, on, go) { return el('button', { class: 'pill' + (on ? ' on' : ''), 'aria-pressed': String(on), onclick: go }, icon(ICON[name]), label); }

  train(t, now, { ride, only, follow }) {
    const { run, info } = t, p = run.pattern, at = i => this.net.stations[p.stops[i]], edge = i => at(i).name === '~edge', name = i => edge(i) ? 'Leaves the map' : at(i).name;
    const ahead = []; for (let i = info.next; i <= run.to; i++) if (!run.skips?.(i)) ahead.push(i);
    this.show(`t${t.key}#${info.next}${ride}${only}${follow}${ahead.length}`, () => [
      this.head(this.badge(run.route), 'to ' + run.head), el('p', { class: 'now' }),
      el('ol', { class: 'stops', css: { '--c': (this.net.routes[run.route] || {}).color } }, ...ahead.map(i => el('li', {}, edge(i) ? el('div', { class: 'edge' }, name(i), el('small', { 'data-i': i })) : el('button', { onclick: () => this.act.station(at(i).group) }, name(i), el('small', { 'data-i': i }))))),
      el('div', { class: 'actions' },
        this.action('ride', 'Ride along', ride, () => this.act.ride()),
        this.action('line', 'Whole line', !!only, () => this.act.line(only ? null : run.route)),
        follow ? null : this.action('find', 'Back to train', false, () => this.act.train(t))),
      el('div', { class: 'stats', id: 'aboard' }),
    ]);
    this.aboard(t, now);
    const wait = run.arr[info.next] + info.late - now, idle = info.next === run.from && info.state === 'approaching' && wait > 180;   // a live train parked at its first station
    const left = distance(info.left), next = name(info.next), s = this.root.querySelector('.now');
    s.textContent = edge(info.next) ? (info.next ? `Leaving the map on the way to ${run.head}` : 'Coming onto the map') : info.state === 'station' ? `At ${next}` : idle ? `Waiting at ${next}, leaves in ${minutes(wait)}` : info.state === 'approaching' ? `Arriving at ${next}` : `Next stop ${next}, ${left}, ${minutes(run.arr[info.next] + info.late - now).toLowerCase()}`;
    for (const x of this.root.querySelectorAll('small[data-i]')) { const i = +x.dataset.i; x.textContent = i === info.next && info.state === 'station' ? 'Here' : minutes(run.arr[i] + info.late - now) + (i === info.next && !idle ? ' · ' + left : ''); }
  }

  total(trains, now) { const w = hourOfWeek(now); let n = 0; for (const t of trains) n += this.riders?.aboard(t.run, t.info.next ?? 0, t.info.state, w)?.riders || 0; return n; }

  aboard(t, now) {
    const box = this.root.querySelector('#aboard'), p = t.run.pattern, r = this.riders?.aboard(t.run, t.info.next, t.info.state, hourOfWeek(now));
    const a = locate(t.run, now), b = locate(t.run, now + 1), mph = a.state === 'moving' && b.d > a.d ? Math.round((b.d - a.d) * 2.237) : 0;
    const facts = `${isRail(p.route) ? `${this.net.routes[p.route].name}. ` : ''}${p.cars} ${p.cars === 1 ? 'car' : 'cars'}, ${num(Math.round(p.length * 3.281 / 10) * 10)} ft long${mph ? `, about ${mph} mph` : ''}.`;
    const key = JSON.stringify([r?.riders, facts]); if (box.dataset.key === key) return; box.dataset.key = key;
    if (!r) { box.replaceChildren(el('p', {}, facts)); return; }
    if (r.rail) {
      const full = r.riders / r.seats; box.replaceChildren(el('div', { class: 'big' }, el('b', {}, `About ${num(r.riders)} riders`), el('span', {}, full < .7 ? 'Plenty of seats' : full < (r.amtrak ? .95 : 1) ? 'Most seats taken' : r.amtrak ? 'About full' : 'Some people standing')),
        el('p', {}, `An estimate for a typical train here at this hour, not a count${r.amtrak ? '' : `, with about ${num(r.seats < 200 ? Math.round(r.seats / 10) * 10 : Math.round(r.seats / 50) * 50)} seats`}. ${facts}`)); return;
    }
    const share = r.riders / r.limit, seats = r.seats / r.limit * 100 + '%', mood = r.riders <= r.seats * .7 ? 'Plenty of seats' : r.riders <= r.seats * 1.1 ? 'Most seats taken' : share < .7 ? 'Standing room' : share < 1 ? 'Crowded' : 'Packed';
    box.replaceChildren(el('div', { class: 'big' }, el('b', {}, `About ${num(r.riders)} riders`), el('span', {}, mood)),
      el('div', { class: 'fill', role: 'img', 'aria-label': `${Math.round(share * 100)} percent of the MTA planning limit` }, el('i', { css: { width: Math.min(100, share * 100) + '%', background: (this.net.routes[t.run.route] || {}).color } }), el('u', { css: { left: seats } })),
      el('div', { class: 'ends' }, el('span', { css: { left: seats } }, `${num(r.seats)} seats`), el('span', {}, `${num(r.limit)} planned limit`)),
      el('p', {}, `An estimate for a typical train here at this hour, not a count. ${facts}`));
  }

  teaser(group) {
    const s = this.riders?.station(group); if (!s || s.weekday === null) return [];
    const year = n => n >= 1e6 ? (n / 1e6).toFixed(1) + ' million' : num(n >= 1e4 ? Math.round(n / 5000) * 5000 : Math.round(n / 500) * 500 || 500);
    if (s.rail) return this.riders.starts(group).map(r => el('p', { class: 'now' }, r.name === 'PATH' ? `${num(r.day)} PATH riders enter on a weekday`
      : r.day ? `About ${num(r.day)} ${r.name} trips start here on a weekday` : `About ${year(r.year)} ${r.name} trips start here a year${r.name === 'Amtrak' ? '' : ', estimated from ticket sales'}`));
    return [el('p', { class: 'now' }, `${num(s.weekday)} riders on a weekday, ${s.rank === 1 ? 'the busiest station in the system' : `No. ${s.rank} of ${this.riders.ranked} stations`}`)];
  }

  figures(group, now) {
    const s = this.riders?.station(group); if (!s || s.year || s.day) return [];
    const box = el('div', { class: 'stats' }), step = s.ada === 1 ? 'Step-free access.' : s.ada === 2 ? 'Partly step-free.' : s.rail ? 'These are PATH’s own counts for 2025.' : 'No step-free access.';
    if (s.weekday === null) { box.append(el('p', {}, `The MTA doesn’t count riders at this station. ${step}`)); return [box]; }
    const w = hourOfWeek(now), d = Math.floor(w / 24), h = Math.floor(w % 24), day = s.hours.slice(d * 24, d * 24 + 24).map(v => v || 0), top = Math.max(...day, 1), peak = day.indexOf(top);
    box.append(el('div', { class: 'big' }, el('b', {}, `${num(s.weekday)} ${s.rail ? 'PATH ' : ''}riders a weekday`), s.rail ? null : el('span', {}, s.rank === 1 ? 'Busiest station' : `No. ${s.rank} of ${this.riders.ranked}`)),
      el('div', { class: 'bars', role: 'img', 'aria-label': `People entering by hour on a ${DAYS[d]}, busiest at ${clock(peak)}` }, ...day.map((v, i) => el('i', { class: i === h ? 'on' : '', title: `${clock(i)}: ${num(v)}`, css: { height: Math.max(2, v / top * 100) + '%' } }))),
      el('div', { class: 'ends' }, el('span', {}, '12 AM'), el('span', {}, 'Noon'), el('span', {}, '11 PM')),
      el('p', {}, `On a ${DAYS[d]}, about ${num(day[h])} people enter between ${clock(h)} and ${clock((h + 1) % 24)}. The busiest hour starts at ${clock(peak)}, with ${num(top)}. Saturdays see ${num(s.sat)} riders and Sundays ${num(s.sun)}. ${s.rail ? '' : 'Connected stations are counted together. '}${step}`));
    return [box];
  }

  station(group, runs, now) {
    const ways = new Map();
    for (const run of runs) for (const s of group.members) {
      const i = run.pattern.stops.indexOf(s.i); if (i < run.from || i >= run.to || run.skips?.(i)) continue;
      const { next, late } = locate(run, now), wait = run.arr[i] + late - now;
      if (next > i || wait > 3600 || run.dep[i] + late < now) continue;
      const way = (run.pattern.dir ? s.south : s.north) || (run.pattern.dir ? 'Southbound' : 'Northbound');
      const key = isRail(run.route) ? `${way}|${bullet(run.route).letter}` : way;   // one list for each railroad
      if (!ways.has(key)) ways.set(key, []); ways.get(key).push({ run, wait });
    }
    const many = group.routes.length > 1 && group.members.some(s => s.routes.some(isRail)), system = r => bullet(r).letter, same = v => many && new Set(v.map(x => system(x.run.route))).size === 1 ? system(v[0].run.route) : '';   // where railroads share a station, name them
    const variety = v => new Set(v.map(x => x.run.route)).size, list = [...ways].sort((a, b) => variety(b[1]) - variety(a[1]) || a[0].localeCompare(b[0]));
    for (const [, v] of list) { v.sort((a, b) => a.wait - b.wait); v.length = Math.min(v.length, variety(v) > 1 ? 5 : 3); }
    this.show(`s${group.key}#${Math.floor(hourOfWeek(now))}${!!this.riders}${list.map(([w, v]) => w + v.map(x => x.run.key + minutes(x.wait))).join()}`, () => [
      this.head(null, group.name), el('div', { class: 'bullets under' }, ...group.routes.map(r => this.badge(r === 'S' ? 'GS' : r === 'SIR' ? 'SI' : r, true))),
      ...this.teaser(group),
      list.length ? el('div', { class: 'ways' }, ...list.map(([w, v]) => el('div', {}, el('h3', {}, same(v) ? `${same(v)} ${w[0].toLowerCase()}${w.split('|')[0].slice(1)}` : w.split('|')[0]), ...v.map(({ run, wait }) =>
        el('button', { onclick: () => this.act.key(run.key) }, isRail(run.route) && (!many || same(v)) ? el('i', { class: 'branch', title: this.net.routes[run.route].name, css: { background: this.net.routes[run.route].color } }) : this.badge(run.route, true), el('span', {}, run.head), el('b', {}, minutes(wait))))))) : el('p', { class: 'now' }, 'No trains due here in the next hour.'),
      ...this.figures(group, now),
    ]);
  }

  /** One plane. */
  plane(p, { ride, follow }) {
    const a = p.about, o = p.pos, mins = s => { const m = Math.max(1, Math.round(s / 60)); return `${m} ${m === 1 ? 'minute' : 'minutes'}`; }, feet = num(Math.max(100, Math.round(o.up * 3.281 / 100) * 100)), mph = Math.round(o.speed * 2.237 / 5) * 5, at = a.airport.name;
    const now = { landing: `Landing at ${at} in ${mins(-o.since)}. ${feet} ft up, about ${mph} mph.`, landed: `Just landed on runway ${a.runway}, slowing down.`, in: `On its way to gate ${a.gate}, ${distance(o.left)} to go.`, gate: a.arriving ? `At gate ${a.gate}. It landed ${mins(o.since)} ago.` : `At gate ${a.gate}. It takes off in ${mins(-o.since)}.`,
      out: `On its way to runway ${a.runway}, ${distance(o.left)} to go.`, ready: `Waiting to take off from runway ${a.runway}.`, takeoff: `Taking off from runway ${a.runway}, about ${mph} mph.`, climbing: `Climbing. ${feet} ft up, about ${mph} mph.` }[o.state];
    this.show(`p${p.i}#${ride}${follow}`, () => [
      this.head(el('i', { class: 'branch', css: { background: a.color } }), `${a.airline} ${a.arriving ? 'from' : 'to'} ${a.city}`), el('p', { class: 'now' }),
      el('div', { class: 'actions' }, this.action('ride', 'Ride along', ride, () => this.act.ride()), this.action('plane', at, false, () => this.act.airport(a.airport)), follow ? null : this.action('find', 'Back to plane', false, () => this.act.plane(p))),
      el('div', { class: 'stats' }, el('p', {}, [a.number ? `Flight ${a.code} ${a.number}` : '', a.type ? (/^\d/.test(a.type) ? 'Boeing ' : /^E1/.test(a.type) ? 'Embraer ' : 'Airbus ') + a.type : ''].filter(Boolean).join(', ') + (a.number || a.type ? '. ' : '') + (a.late === null ? 'A real route, but the time is our estimate, and so are the gate and the path.'
        : `Planned for ${time(a.planned)}, and ${Math.abs(a.late) < 3 ? 'it used the runway on time' : `it used the runway ${mins(Math.abs(a.late) * 60)} ${a.late > 0 ? 'later' : 'earlier'}`}. The gate and the path are our estimate.`)),
        el('p', {}, 'This is not a live plane. The map repeats a real week, October 19 to 25, 2026.'))]);
    const s = this.root.querySelector('.now'); if (s.textContent !== now) s.textContent = now;
  }

  /** An airport: what lands and leaves next, and how busy the day is. */
  airport(a, planes, w) {
    const soon = arriving => planes.between(a.code, arriving, w, w + 5400).slice(0, 5), lists = [['Landing next', soon(true)], ['Taking off next', soon(false)]], d = Math.floor(w / 86400), h = Math.floor(w / 3600) % 24;
    this.show(`a${a.code}#${h}${lists.map(([, v]) => v.map(([i, s]) => i + minutes(s))).join()}`, () => {
      const all = [true, false].flatMap(k => planes.between(a.code, k, d * 86400, d * 86400 + 86399)), day = Array(24).fill(0); for (const [, s] of all) day[Math.floor(s / 3600)]++; const peak = day.indexOf(Math.max(...day));
      return [this.head(null, a.name), el('p', { class: 'now' }, `${num(all.length)} flights land or take off here on this ${DAYS[d]}`),
        el('div', { class: 'ways' }, ...lists.map(([title, v]) => el('div', {}, el('h3', {}, title), ...(v.length ? v : []).map(([i, s]) => { const f = planes.about(i); return el('button', { onclick: () => this.act.flight(i) }, el('i', { class: 'branch', title: f.airline, css: { background: f.color } }), el('span', {}, f.city, el('small', { class: 'by' }, f.airline)), el('b', {}, minutes(s))); }), v.length ? null : el('p', {}, 'None in the next hour and a half.')))),
        el('div', { class: 'stats' }, ...this.day(day, h, d, 'Flights', 'plane'), el('p', {}, `The busiest hour on this ${DAYS[d]} starts at ${clock(peak)}, with ${day[peak]} flights. This repeats a real week in October 2026. Flights within the US are real, times of foreign flights are our estimate, and small regional, cargo and private planes are missing.`))];
    });
  }

  /** A day in bars, with the current hour picked out. */
  day(values, h, d, what, kind) {
    const top = Math.max(...values, .1), peak = values.indexOf(top);
    return [el('div', { class: `bars ${kind}`, role: 'img', 'aria-label': `${what} by hour on a ${DAYS[d]}, busiest at ${clock(peak)}` }, ...values.map((v, k) => el('i', { class: k === h ? 'on' : '', title: `${clock(k)}: about ${num(Math.round(v))}`, css: { height: Math.max(2, v / top * 100) + '%' } }))),
      el('div', { class: 'ends' }, el('span', {}, '12 AM'), el('span', {}, 'Noon'), el('span', {}, '11 PM'))];
  }

  /** The weather in Central Park and the tide at the Battery. */
  weather(w, tide, now) {
    const v = w.trial ? { text: '', ...w.trial } : w.found; if (!v) return; const hm = s => new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }).format(s * 1000), turns = tide.turns(now), l = tide.level, mph = Math.round(v.wind / 1.609), far = v.sight / 1609.34, feet = Math.abs(l?.feet || 0).toFixed(1);
    this.show(`weather#${v.at}${w.on}${l?.at}${turns[0]?.at}`, () => [this.head(null, words(v)), el('div', { class: 'stats flat' },
      el('div', { class: 'big' }, el('b', {}, degrees(v) ? degrees(v) + 'F' : 'No temperature'), v.at ? el('span', {}, `Central Park, ${hm(v.at)}`) : null),
      el('p', {}, `${mph < 2 ? 'Almost no wind' : `Wind ${mph} mph`}. You can see ${far >= 9.5 ? '10 miles or more' : far < 1 ? `about ${num(Math.round(v.sight * 3.281 / 100) * 100)} feet` : `about ${far < 3 ? Math.round(far * 2) / 2 : Math.round(far)} miles`}.${v.inches >= .5 ? ` ${v.inches} inches of snow lay on the ground this morning.` : ''}`),
      el('p', {}, 'Measured by the National Weather Service at one station. It can be different where you’re looking. The drops, flakes and clouds are drawn, and from high up we thin the fog so that you can still see the city.')),
      el('div', { class: 'actions' }, el('button', { class: 'pill' + (w.on ? ' on' : ''), 'aria-pressed': String(w.on), onclick: () => this.act.fair() }, w.on ? 'Weather is on the map' : 'Show it on the map')),
      l || turns.length ? el('div', { class: 'stats' }, el('div', { class: 'big' }, el('b', {}, 'Tide at the Battery'), turns[0] ? el('span', {}, turns[0].high ? 'Rising' : 'Falling') : null),
        l ? el('p', {}, `The water is ${feet === '0.0' ? 'at its average level' : `${feet} feet ${l.feet > 0 ? 'above' : 'below'} its average level`} (${hm(l.at)}).`) : null, turns.length ? el('p', {}, turns.map((t, i) => `${i ? 'then ' : 'Next '}${t.high ? 'high' : 'low'} tide at ${hm(t.at)}`).join(', ') + '. The water on the map doesn’t move with it.') : null) : null].filter(Boolean));
  }
  /** A block with a permit to close it. */
  closed(b) {
    this.show('closed' + b.key, () => [this.head(null, b.name), el('div', { class: 'stats flat' }, el('div', { class: 'big' }, el('b', {}, 'May be closed to cars')), el('p', {}, `Between ${b.between.map(s => /^Dead End$/i.test(s) ? 'the dead end' : s).join(' and ')}.`), ...b.why.map(w => el('p', {}, w + '.')),
      el('p', {}, `The city’s permit runs until ${new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', month: 'long', day: 'numeric', year: 'numeric' }).format(Date.parse(b.until + 'T12:00:00Z'))}. The street can be open for part of that time: the list doesn’t give hours.`))]);
  }
  /** A block of the Open Streets program; `now` as in open-streets.js. */
  openStreet(b, now) {
    const slow = (b.plan[5] & 3) === 2, school = b.plan[5] & 4; this.show(b.key + '#' + now, () => [this.head(null, b.name), el('div', { class: 'stats flat' }, el('div', { class: 'big' }, el('b', {}, 'Open Street'), el('span', {}, now === 1 ? 'No cars at this hour' : now === 2 ? 'Slow local cars only at this hour' : 'Open to cars at this hour')),
      el('p', {}, `${school ? 'A school’s street: at these hours children have the road instead of cars. ' : slow ? 'At these hours only slow local traffic may drive here. ' : 'At these hours people have the road instead of cars. '}${when(b.plan)}`),
      el('p', {}, 'This is from the city’s last list, which ended in 2025. We don’t know if this street is still in the program. The people and barriers on the road here are drawn from that list, not from live news.'))]);
  }
  street(s, hour) {
    const flow = s.flow, bikes = flow.style.kind === 'bikes', cars = flow.style.kind === 'cars', d = Math.floor(hour / 24), h = Math.floor(hour % 24), i = s.i, least = bikes ? 5 : 20;
    const about = n => n < least ? `Fewer than ${least}` : 'About ' + num(n < 200 ? Math.round(n / (bikes ? 5 : 10)) * (bikes ? 5 : 10) : n < 1000 ? Math.round(n / 50) * 50 : Math.round(n / 100) * 100), low = t => t[0].toLowerCase() + t.slice(1);
    this.show(`${flow.style.kind}${i}#${d}/${h}`, () => {
      const day = Array.from({ length: 24 }, (_, k) => flow.hourly(i, d * 24 + k)), top = Math.max(...day), peak = day.indexOf(top), c = flow.counted.get(i), thing = cars ? 'vehicles' : bikes ? 'bikes' : 'people', mph = cars && flow.measured(i, hour);
      const seen = !c ? null : cars ? `The city counted about ${num(c[0])} vehicles a weekday here in ${c[1]}.` : !bikes ? `The city has counted people here. Its average since 2023: ${num(c[0])} an hour on a weekday morning, ${num(c[1])} in the late afternoon and ${num(c[2])} at Saturday midday.`
        : c[2] === 'counter' ? `The city has a bike counter here. Its autumn average is ${num(c[0])} bikes a weekday and ${num(c[1])} a day on weekends.` : `When the city last counted here by hand, it saw about ${num(c[0])} bikes from 7 AM to 7 PM on a weekday.`;
      return [this.head(null, s.name), el('div', { class: 'stats flat' },
        el('div', { class: 'big' }, el('b', {}, `${about(day[h])} ${thing} an hour`), el('span', {}, `${DAYS[d]}, ${clock(h)}`)),
        ...this.day(day, h, d, cars ? 'Vehicles' : bikes ? 'Bikes' : 'People walking', cars ? 'car' : bikes ? 'bike' : 'walk'),
        el('p', {}, `The busiest hour on a ${DAYS[d]} starts at ${clock(peak)}, with ${low(about(top))} ${thing}. This is an estimate for ${cars ? (flow.forward[i] % 255 ? 'both directions' : 'one direction') + ' on a fall day' : bikes ? 'both directions on an October day' : 'both sidewalks on a mild day'}, not a count.`),
        mph ? el('p', {}, `City sensors measure an average of ${mph} mph here at this hour.`) : null, seen ? el('p', {}, seen) : null)];
    });
  }

  /** The companies in one building, or one of them. */
  /** Someone on the street. `p` is null while the figures load, false if they couldn't. */
  person(w, p, following) {
    this.show(`w${w.id}#${p ? p.i : p}${following}${p ? w.street : ''}`, () => {
      const kind = w.flow.style.kind, noun = { feet: 'walker', bikes: 'cyclist', cars: 'driver' }[kind], street = w.flow.title(w.street);
      const actions = el('div', { class: 'actions' }, p ? el('button', { class: 'pill', onclick: () => this.act.another() }, 'Guess again') : null, following ? null : el('button', { class: 'pill', onclick: () => this.act.follow() }, `Follow this ${noun}`), el('button', { class: 'pill', onclick: () => this.act.street(w.flow.piece(w.k)) }, `About ${street}`));
      if (!p) return [this.head(null, `A ${noun}`), el('p', { class: 'now' }, p === null ? 'Working out who this might be…' : 'The figures couldn’t load. Check your connection, close this and tap again.'), actions];
      const row = (a, b) => el('div', { class: 'row two' }, el('span', {}, a), el('b', {}, b)), usd = n => '$' + num(n), cash = n => n >= 4e5 ? '$400,000 or more' : usd(n), h = Math.floor(p.hour % 24), when = `${DAYS[Math.floor(p.hour / 24) % 7]} around ${clock(h)}`, a = p.around, pct = v => Math.round(v * 100) + '%';
      if (p.tourist) return this.tourist(p, actions, { row, usd, crowd: this.crowd(a, noun, when, row, pct, usd) });
      const time = q => { const m = q * 15 % 60, t = Math.floor(q / 4); return `${t % 12 || 12}:${String(m).padStart(2, '0')} ${t < 12 ? 'AM' : 'PM'}`; }, works = !p.status;
      const doing = { home: 'Probably on the way to work', back: 'Probably on the way home from work', arrive: 'Probably on the way to work', lunch: 'Probably on a break from work nearby', depart: 'Probably just left work', drives: kind === 'bikes' ? 'Probably making deliveries' : 'Probably driving for work' }[p.role]
        || (p.to ? `Probably visiting ${p.to}` : 'Probably ' + { shop: 'out shopping', eat: 'going out to eat or for a coffee', outdoors: 'out for exercise or fresh air', social: 'visiting friends or family', culture: 'out for fun, such as a show or a museum', community: 'going to a service or community event', errand: 'running an errand or picking someone up' }[p.why]) + (p.role === 'visit' ? '' : ', close to home');
      const job = works ? p.job : p.status === 1 ? 'Looking for work' : p.student && p.age < 45 ? 'Student' : p.age > 64 ? 'Probably retired' : 'Not in paid work', others = p.size - 1, BORO = ['outside the city', 'Manhattan', 'the Bronx', 'Brooklyn', 'Queens', 'Staten Island'];
      const home = !p.tenure ? 'Shared housing, such as a dormitory' : [p.married && others ? (others > 1 ? `Married, home of ${p.size}` : 'With a spouse') : others ? `Home of ${p.size === 8 ? '8 or more' : p.size}` : 'Alone', p.kids && others > (p.married ? 1 : 0) ? 'with children' : ''].filter(Boolean).join(', ');
      const trip = ['', 'Car', 'Bus', 'Subway', 'Commuter train', 'Light rail', 'Ferry', 'Taxi or ride app', 'Motorcycle', 'Bicycle', 'On foot', 'Works from home', 'Other'][p.mode], school = ['No high school diploma', 'High school', 'Some college', 'Two-year degree', 'Bachelor’s degree', 'Master’s degree', 'Doctorate, law or medical degree'][p.edu];
      return [this.head(null, `${p.woman ? 'Woman' : 'Man'}, ${p.age > 89 ? '90 or older' : p.age}`), el('p', { class: 'now' }, doing), el('p', { class: 'invented' }, el('b', {}, 'Invented person. '), 'A guess from census statistics, not a real individual.'),
        el('div', { class: 'stats flat' }, el('div', { class: 'big' }, el('b', {}, job)), el('div', { class: 'big income' }, el('span', {}, 'Yearly income'), el('b', {}, cash(p.income))),
          el('p', {}, !p.income ? 'No income of their own. About one adult in eight in the city has none.' : !works ? `Probably from ${p.age > 61 ? 'Social Security, a pension or savings' : 'benefits, family support or earlier work'}.` : !p.pay ? 'None of it is pay from a job.' : (p.income > p.pay ? `${cash(p.pay)} is pay from the job. That pay is` : (p.own ? 'Mostly from their own business. That is' : 'Mostly from the job. That is')) + ` higher than about ${p.above}% of working New Yorkers.`)), actions,
        el('div', { class: 'stats table facts' }, ...[works && row('Industry', p.trade), works && p.own ? row('Employment', 'Self-employed') : null, works && p.hours ? row('Hours a week', p.hours) : null, works && p.mode && p.mode !== 11 ? row('Works in', p.work ? BORO[p.work] : 'Outside the city') : null,
          works && p.mode ? row('Usual trip to work', trip + (p.mode === 11 || !p.minutes ? '' : `, ${p.minutes} min`)) : null, works && p.mode && p.mode !== 11 && p.leave >= 0 ? row('Leaves home', 'About ' + time(p.leave)) : null, row('Education', school + (p.student && works ? ', still studying' : '')),
          row('Lives in', p.home.replace(/, &/g, ' &')), row('Household', home), p.size > 1 && p.together ? row('Household income', cash(p.together)) : null, p.tenure ? row('Home', p.tenure === 1 ? 'Owned' : p.rent ? `Rented, ${usd(p.rent)} a month` : 'No rent') : null, row('Born in', p.born), row('Language at home', p.tongue || 'English')].filter(Boolean)),
        this.crowd(a, noun, when, row, pct, usd)];
    });
  }
  /** Everyone it could have been at this spot and hour. */
  crowd(a, noun, when, row, pct, usd) {
    const rest = Math.max(0, 1 - a.work - a.local - (a.tourists || 0));
    return el('div', { class: 'stats' }, el('h3', {}, `Likely ${noun}s here, ${when}`), el('div', { class: 'table' }, row('Working nearby', pct(a.work)), row('Living nearby', pct(a.local)), a.tourists === null ? null : row('Tourists', pct(a.tourists)), row('From elsewhere in the area', pct(rest))),
      el('h3', {}, a.tourists === null ? 'About them' : 'Leaving tourists out'), el('div', { class: 'table' }, row('Four-year degree', pct(a.degree)), row('Born abroad', pct(a.abroad)), a.pay ? row('Typical pay from a job', usd(a.pay)) : null),
      el('p', {}, (a.jobs.length ? `Most common jobs: ${a.jobs.map(([j]) => j[0].toLowerCase() + j.slice(1)).join('; ')}. ` : '') + 'Adults only.' + (a.tourists === null ? ` Tourists are counted among walkers, not ${noun}s.` : '')));
  }
  tourist(p, actions, { row, usd, crowd }) {
    const doing = p.to ? `Probably visiting ${p.to}` : 'Probably ' + { hotel: 'on the way to or from a hotel nearby', sight: 'seeing the sights', shop: 'out shopping', eat: 'going out to eat', show: 'on the way to a show', host: 'staying with friends or family nearby' }[p.place];
    const why = ['Vacation', 'Business', 'Visiting friends or family'][p.why], with_ = p.party === 1 ? 'Alone' : p.kids ? `Family of ${p.party}` : p.party === 2 ? 'With one other person' : `Group of ${p.party}`;
    return [this.head(null, `${p.woman ? 'Woman' : 'Man'}, ${p.age}`), el('p', { class: 'now' }, doing), el('p', { class: 'invented' }, el('b', {}, 'Invented person. '), 'A guess from visitor statistics, not a real individual.'),
      el('div', { class: 'stats flat' }, el('div', { class: 'big' }, el('b', {}, `Tourist from ${p.from}`)), el('div', { class: 'big income' }, el('span', {}, 'Household income, yearly'), el('b', {}, usd(p.income * 1000))), el('p', {}, 'Before taxes, in U.S. dollars.')), actions,
      el('div', { class: 'stats table facts' }, row('Reason for the trip', why), row('In the city for', p.nights ? `${p.nights} ${p.nights === 1 ? 'night' : 'nights'}` : 'The day'), p.nights ? row('Staying', ['At a hotel', 'With friends or family', 'In a rented home'][p.stay]) : null, row('Traveling', with_), row('Spends in the city', `About ${usd(p.spend)} a day`)), crowd];
  }
  site(s, firm, all) {
    this.show(`b${s.x},${s.y}#${firm ? firm.name + firm.trade : ''}${all.trade}`, () => {
      if (!firm) {
        const most = 40, rows = s.list.slice(0, most), total = s.list.reduce((n, f) => n + (f.jobs || 0), 0);
        return [this.head(null, `${num(s.list.length)} companies here`), el('p', { class: 'now' }, `About ${num(total)} estimated jobs in total`),
          el('div', { class: 'stats table' }, ...rows.map(f => el('button', { class: 'row two', onclick: () => this.act.site(s, f, false) }, el('span', {}, f.name, el('small', {}, all.industries[f.trade])), el('b', {}, f.hidden || f.jobs === null ? '' : `${num(f.jobs)} ${f.jobs === 1 ? 'job' : 'jobs'}`)))),
          el('div', { class: 'stats' }, el('p', {}, `${s.list.length > most ? `Showing the ${most} largest. ` : ''}Jobs are estimates. A company’s jobs are all counted at one address, often its head office.`))];
      }
      const basis = all.basis[firm.basis], row = (a, b) => el('div', { class: 'row two' }, el('span', {}, a), el('b', {}, b)), low = dollars(firm.low), high = dollars(firm.high);
      const why = { ppp: 'Jobs come from its 2020 or 2021 pandemic loan, moved forward by its industry’s trend. Revenue and value come from industry averages.', 'ppp+plan': 'Jobs come from its 2020 or 2021 pandemic loan and its retirement plan filings. Revenue and value come from industry averages.', plan: 'Jobs are the people in its retirement plan, so the real number may be higher or lower. Revenue and value come from industry averages.', adviser: 'Based on its filing with the federal securities regulator (SEC). The value is a guess from industry averages.', fundraising: 'Based on a fundraising notice it filed with the SEC. The value is a guess from the money raised.' }[basis];
      return [this.head(null, firm.name), el('p', { class: 'now' }, all.industries[firm.trade]),
        el('div', { class: 'stats table' }, ...(firm.hidden ? [el('p', {}, 'This small company carries a person’s name, so its figures aren’t shown.')] : [row('Jobs', firm.jobs === null ? 'Unknown' : 'About ' + num(firm.jobs)), row('Yearly revenue', firm.revenue === null ? 'Unknown' : 'About ' + dollars(firm.revenue)), row('Company value', low === high ? 'About ' + low : `${low} to ${high}`)])),
        firm.hidden ? null : el('div', { class: 'stats' }, el('p', {}, `These are estimates, not reported figures. ${why}`)),
        s.list.length > 1 ? el('div', { class: 'actions back' }, el('button', { class: 'pill', onclick: () => { this.act.site(s, null, false); } }, `All ${num(s.list.length)} companies here`)) : null].filter(Boolean);
    });
  }

  /** One big employer. What its number counts always stands beside the number. */
  employer(e) {
    this.show(`e${e.name}`, () => {
      const row = (a, b) => el('div', { class: 'row two' }, el('span', {}, a), el('b', {}, b)), pinned = e.x !== null;
      return [this.head(null, e.name), el('p', { class: 'now' }, [e.type, e.town].filter(Boolean).join(', ')), el('p', { class: 'now' }, `${OWNERS[e.owner][1]}.`),
        el('div', { class: 'stats' }, el('div', { class: 'big' }, el('b', {}, `${e.jobs[0].toUpperCase()}${e.jobs.slice(1)} jobs`), el('span', {}, e.rough ? 'Rough number' : '')), e.rough ? el('p', {}, 'This number is rough, so don’t rely on it.') : null),
        el('div', { class: 'stats table facts' }, row('What it counts', e.counts), row('Date', e.date), row('How good the source is', e.source), pinned && e.site && !/^(Main|Largest) (site|offices?)$/.test(e.site) ? row('Main site', e.site) : null),
        el('div', { class: 'stats' }, el('p', {}, !pinned ? 'It has no pin on the map, because it has no single main site we could mark.' : e.single ? 'The pin marks where these jobs are.' : 'The pin marks one main site. Many of the jobs are in other places.'), e.note ? el('p', {}, e.note) : null,
          el('p', {}, /^https:/.test(e.link) ? el('a', { href: e.link, target: '_blank', rel: 'noopener noreferrer' }, /\.zip$/.test(e.link) ? 'Where the number comes from (downloads a large data file)' : 'Where the number comes from') : `The number comes from: ${e.link}.`)),
        el('div', { class: 'actions back' }, el('button', { class: 'pill', onclick: () => this.act.employers() }, 'All big employers'))];
    });
  }

  /** Every big employer, or the few behind one pin. A long list is folded by kind, and stays as it was left after a look at one of them. */
  employers(list, all) {
    const whole = list === all.all; if (whole) list = all.shown; let back = null;
    const fresh = this.show(`E${whole ? '' : list.map(e => e.name)}#${whole ? all.owner : ''}`, () => {
      const row = e => { const b = el('button', { class: 'row two', onclick: () => { all.last = e; this.act.employer(e); } }, el('span', {}, e.name, el('small', {}, `${e.owner}. ${e.counts}. ${e.date}.${e.rough ? ' Rough number.' : ''}${e.x === null ? ' No pin.' : ''}`)), el('b', {}, e.jobs)); if (whole && e === all.last) back = b; return b; };
      const fold = type => { const few = list.filter(e => e.type === type), d = el('details', { ontoggle: () => all.open[d.open ? 'add' : 'delete'](type) }, el('summary', {}, el('span', {}, type), el('b', {}, num(few.length))), el('div', { class: 'table' }, ...few.map(row))); d.open = all.open.has(type); return d; };
      return [this.head(null, whole && !all.owner ? `${list.length} big employers` : whole ? `${OWNERS[all.owner][0]}: ${list.length}` : `${list.length} big employers here`),
        whole ? el('div', { class: 'choices owners', role: 'group', 'aria-label': 'Who owns them' }, ...[null, ...Object.keys(OWNERS)].map(o => el('button', { class: 'pill', 'aria-pressed': String(all.owner === o), onclick: () => this.act.owner(o) }, o ? OWNERS[o][0] : 'All'))) : null,
        el('p', { class: 'now' }, 'The numbers count different things, and some people are counted twice. So don’t add them up.'),
        list.length > 12 ? el('div', { class: 'stats folds' }, ...[...new Set(list.map(e => e.type))].map(fold)) : el('div', { class: 'stats table' }, ...list.map(row))].filter(Boolean);
    });
    if (fresh && back) back.scrollIntoView({ block: 'center' });
  }

  /** One home, or one building of homes, with its estimated price. */
  home(l, hood, p, homes, schools) {
    this.show(`o${l.x},${l.y}#${!!schools}`, () => {
      const districts = schools?.over(l.x, l.y) || [], zone = districts[0]?.city ? schools.zone(l.x, l.y) : null;
      const row = (a, b) => el('div', { class: 'row two' }, el('span', {}, a), el('b', {}, b)), many = l.kind > 2, flat = l.kind === 4 || l.kind === 5, at = p.census, city = !hood?.outer, off = homes.raw.error[city ? 0 : hood.boro]?.[l.kind], kind = ['houses', 'houses', 'houses', 'whole buildings', 'condos', 'co-ops', 'whole buildings'][l.kind], typical = hood?.values?.[at], change = hood?.values?.[p.measures.findIndex(m => m.key === 'homes_year')], months = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
      return [this.head(null, l.address || KINDS[l.kind]), el('p', { class: 'now' }, [l.address ? KINDS[l.kind] : '', l.homes > 1 && many ? `${num(l.homes)} homes` : '', l.built ? `built ${l.built > 1899 ? l.built : 'before 1900'}` : ''].filter(Boolean).join(', ')),
        photo(l, p.places[hood?.boro]?.name, el),
        el('div', { class: 'stats' }, ...(l.price ? [el('div', { class: 'big' }, el('b', {}, `About ${rough(l.price)}`), el('span', {}, 'Our estimate')),
          el('p', {}, `${flat ? 'For a typical apartment here.' : l.kind ? 'For the whole building, if it were sold.' : 'For the house and its land.'} The likely range is ${rough(l.low)} to ${rough(l.high)}.`)] : [el('p', {}, l.kind === 7 ? 'City records list this as public or fully tax-exempt, and such buildings are rarely sold, so we don’t estimate a price.' : 'We don’t have enough to go on for a fair estimate here.')])),
        el('div', { class: 'stats table' }, l.foot ? row('Per square foot', `About $${num(Math.round(l.foot / 10) * 10)}`) : null, l.sold ? row(flat ? 'Latest apartment sale' : 'Last sale', `$${num(l.sold.price)}`) : null, l.sold ? row('Sold in', `${months[l.sold.month]} ${l.sold.year}`) : null, l.sold && flat && l.sold.many > 1 ? row('Apartments sold since 2024', num(l.sold.many)) : null,
          typical ? el('button', { class: 'row two', onclick: () => this.act.area({ hood }, false) }, el('span', {}, `Typical home in ${hood.name}`), el('b', {}, tag(typical))) : null, change !== null && change !== undefined ? row('Change there in a year', say({ unit: 'change' }, change)) : null,
          ...districts.map((d, i) => el('button', { class: 'row two', onclick: () => this.act.district([d, ...districts.filter(o => o !== d)], l) }, el('span', {}, districts.length > 1 ? `School district, ${i ? 'upper' : 'lower'} grades` : 'School district'), el('b', {}, d.name))),
          ...(zone?.schools || []).map(s => this.zoned(s, schools, 'Zoned elementary school'))),
        !l.price ? null : el('div', { class: 'stats' }, el('p', {}, `${['This is an estimate from public sale records, not an appraisal or an asking price.', 'This is an estimate from the town’s tax value, brought up to today’s prices with state figures. It isn’t an appraisal or an asking price. New York doesn’t publish single sales here, so we couldn’t test it. Where we could test this kind of estimate, half were off by more than 12% to 20%.', 'This is only a rough estimate from prices nearby, because the records here are incomplete.'][l.method]}${l.method < 1 && off ? ` When we tested it on recent sales, half our estimates for ${kind}${city ? '' : ` in ${p.places[hood.boro].name}`} were within ${off}% of the real price.` : ''} It can’t see condition, views or renovations${l.kind === 5 ? ', and it’s far too high for co-ops with income limits' : l.kind === 3 || l.kind === 6 ? ', or whether rents are regulated' : ''}.`))].filter(Boolean);
    });
  }

  /** What homes cost in a neighborhood or town. */
  prices(hood, p, homes) {
    const at = p.at, m = p.measure, boro = p.places[hood.boro], wide = hood.outer ? boro : p.places[0], figure = (q, v) => say(q, v, q.unit === 'price'), r = p.rank(hood), top = r.high <= r.low, n = top ? r.high : r.low, nth = n + (n % 100 > 10 && n % 100 < 14 ? 'th' : { 1: 'st', 2: 'nd', 3: 'rd' }[n % 10] || 'th');
    this.show(`q${hood.i}#${at}`, () => [this.head(null, hood.name), el('p', { class: 'now' }, hood.name === boro.name ? 'Whole county' : boro.name),
      el('div', { class: 'stats' }, el('div', { class: 'big' }, el('b', {}, say(m, hood.values[at])), el('span', {}, hood.values[at] === null ? '' : `${n === 1 ? '' : nth + ' '}${top ? 'highest' : 'lowest'} of ${r.of}${hood.outer ? ' towns' : ''}`)), el('p', {}, [m.title, ...[...new Set([boro, wide])].filter(o => o.values[at] !== null).map(o => `${o.name}: ${say(m, o.values[at])}`)].join('. ') + '.')),
      el('div', { class: 'stats table' }, el('div', { class: 'row' }, el('span', {}, 'Tap a figure to color the map by it'), el('b', {}, 'Here'), el('b', {}, hood.outer ? 'County' : 'City')),
        ...p.measures.map((q, i) => q.family !== 'homes' || hood.values[i] === null ? null : el('button', { class: 'row' + (i === at ? ' on' : ''), onclick: () => this.act.measure(q.key) }, el('span', {}, q.title), el('b', {}, figure(q, hood.values[i])), el('b', {}, wide.values[i] === null ? '' : figure(q, wide.values[i]))))),
      el('div', { class: 'actions' }, el('button', { class: 'pill', onclick: () => this.act.houses(hood) }, 'See each home’s price here')),
      el('div', { class: 'stats' }, el('p', {}, `${homes.raw.sources[homes.raw.source[hood.i]] || ''}${hood.values[p.measures.findIndex(q => q.key === 'homerent')] === null ? '' : ' Rent is the middle of what renters pay, from the census (2020 to 2024), so new leases cost more.'}${hood.outer && !homes.raw.error[hood.boro] ? '' : ' Zoom in and tap a building to see an estimate for it.'}`))]);
  }

  /** How a neighborhood voted in the election that colours the map, beside its borough and the city, and its other elections. */
  votes({ hood, tract }, p) {
    const m = p.measure, at = p.at, boro = p.places[hood.boro], t = p.close ? p.tracts.indexOf(tract) : -1;
    this.show(`v${hood.i}#${at},${t}`, () => {
      const here = p.counted(0, hood.i), wide = p.counted(2, hood.boro), city = p.counted(2, 0), small = t >= 0 ? p.counted(1, t) : null, pct = (a, b) => b ? say({ unit: 'pct' }, a / b * 100) : '';
      const others = el('div', { class: 'stats table' }, el('div', { class: 'row two' }, el('span', {}, 'Tap an election to color the map by it'), el('b', {}, 'Here')),
        ...p.measures.map((q, i) => q.family !== 'votes' || hood.values[i] === null ? null : el('button', { class: 'row two' + (i === at ? ' on' : ''), onclick: () => this.act.measure(q.key) }, el('span', {}, q.title), el('b', {}, say(q, hood.values[i], true)))));
      const source = el('div', { class: 'stats' }, el('p', {}, 'Votes are counted in election districts of a few blocks, whose borders change from year to year. We share each district’s votes among the areas it overlaps, so these figures are close, not exact. Areas with fewer than 10 votes show nothing. Source: Board of Elections in the City of New York' + (m.turnout ? ' and the Campaign Finance Board.' : '.')));
      if (!here) return [this.head(null, hood.name), el('p', { class: 'now' }, boro.name), el('div', { class: 'stats' }, el('p', {}, 'Too few votes were cast here to show a result.')), others, source];
      if (m.turnout) return [this.head(null, hood.name), el('p', { class: 'now' }, boro.name),
        el('div', { class: 'stats' }, el('div', { class: 'big' }, el('b', {}, pct(here[1], here[0])), el('span', {}, 'of registered voters voted')),
          el('p', {}, `${m.title}. About ${num(here[1])} of ${num(here[0])} registered voters here. ${boro.name}: ${pct(wide[1], wide[0])}. New York City: ${pct(city[1], city[0])}.`),
          small ? el('p', {}, `The small area you tapped is a census tract. There, about ${num(small[1])} of ${num(small[0])} registered voters voted: ${pct(small[1], small[0])}.`) : null), others, source];
      const names = [...m.names, 'Other candidates and write-ins'], n = names.length, all = c => c.slice(0, n).reduce((a, b) => a + b, 0), total = all(here), v = hood.values[at], ahead = Math.round(v);
      return [this.head(null, hood.name), el('p', { class: 'now' }, `${boro.name}, about ${num(total)} votes`),
        el('div', { class: 'stats' }, el('div', { class: 'big' }, el('b', {}, ahead ? m.names[ahead > 0 ? 0 : 1] : 'Even'), el('span', {}, ahead ? `ahead by ${Math.abs(ahead)} point${Math.abs(ahead) === 1 ? '' : 's'}` : '')),
          el('p', {}, `${m.title}. ${m.ranked ? 'This was a ranked-choice election: these are the votes in the last round, when two candidates were left.' : 'A candidate’s votes on several party lines are added together.'}`)),
        el('div', { class: 'stats table' }, el('div', { class: 'row' }, el('span', {}, 'Share of votes'), el('b', {}, 'Here'), el('b', {}, 'City')),
          ...names.map((name, i) => !here[i] && !city[i] ? null : el('div', { class: 'row three' }, el('span', {}, name, el('small', {}, `${num(here[i])} vote${here[i] === 1 ? '' : 's'}`)), el('b', {}, pct(here[i], total)), el('b', {}, pct(city[i], all(city)))))),
        el('div', { class: 'stats' }, m.ranked && here[n] ? el('p', {}, `Another ${num(here[n])} ballots here ranked neither of the two.`) : null,
          el('p', {}, `${boro.name}: ${say(m, boro.values[at])}. New York City: ${say(m, p.places[0].values[at])}.`),
          small ? el('p', {}, `The small area you tapped is a census tract with about ${num(all(small))} votes: ${m.names.slice(0, 2).map((name, i) => `${name} ${pct(small[i], all(small))}`).join(', ')}.`) : null), others, source];
    });
  }

  /** A school district, its results beside the state's, and in the city the elementary school of that spot. */
  district({ list: [d, ...others], spot }, p) {
    this.show(`d${d.i},${d.city ? [spot.x, spot.y] : ''}#${p.at}`, () => {
      const COUNTY = { Kings: 'Brooklyn', Richmond: 'Staten Island', 'New York': 'Manhattan', Bronx: 'The Bronx', Queens: 'Queens' }, state = d.state.name, scored = state === 'Connecticut';
      const [reading, math, tested] = d.tests || [], [better] = d.values, zone = d.city && p.zone(spot.x, spot.y), pct = v => v === null || v === undefined ? 'Not published' : scored ? String(Math.round(v)) : Math.round(v) + '%';
      const row = (key, title, here, there = '') => { const i = p.measures.findIndex(m => m.key === key); return el('button', { class: 'row' + (i === p.at && title === p.measures[i].title ? ' on' : ''), onclick: () => this.act.measure(key) }, el('span', {}, title), el('b', {}, here), el('b', {}, there)); };
      const figure = (key, there) => { const i = p.measures.findIndex(m => m.key === key), m = p.measures[i], v = d.values[i]; return v === null ? null : row(key, m.title, m.unit === 'num' ? num(v) : say(m, v), there); };
      return [this.head(null, d.title), el('p', { class: 'now' }, `${COUNTY[d.county] && d.city ? COUNTY[d.county] : d.county ? `${d.county} County, ${state}` : state}. ${grades(d.grades)}.`),
        better === null ? null : el('div', { class: 'stats' }, el('div', { class: 'big' }, el('b', {}, `Beats ${better > 99 ? 'over 99%' : better < 1 ? 'under 1%' : better + '%'}`), el('span', {}, `of ${state} districts on tests`))),
        el('div', { class: 'stats table' }, el('div', { class: 'row' }, el('span', {}, 'Tap a figure to color the map by it'), el('b', {}, 'Here'), el('b', {}, 'State')),
          d.tests ? row('better', scored ? 'Reading score, out of 100' : 'Meet the state’s standard in reading', pct(reading), pct(d.state.reading)) : null, d.tests ? row('better', scored ? 'Math score, out of 100' : 'Meet the state’s standard in math', pct(math), pct(d.state.math)) : null,
          figure('graduate', Math.round(d.state.graduate) + '%'), figure('spend'), figure('poor'), figure('pupils'), d.city ? row('beats', 'Public schools here', num(p.within(d, 'public'))) : null, row('income', 'Private schools here', num(p.within(d, 'private')))),
        ...(zone ? [el('div', { class: 'stats table' }, el('h3', {}, 'Elementary school zone at this spot'), ...zone.schools.map(s => this.zoned(s, p)), zone.note ? el('p', {}, zone.note) : zone.schools.length ? null : el('p', {}, 'No school is zoned here, so families choose one.'))] : []),
        ...others.map(o => this.action('find', `${o.layer === 1 ? 'Upper' : 'Lower'} grades: ${o.name}`, false, () => this.act.district([o, d], spot))),
        el('div', { class: 'stats' }, el('p', {}, `${tested !== null && tested < 80 ? `Only ${tested}% of students took the tests, so the results may not describe this district. ` : ''}Students and tests are from the school year ${d.year.replace('-', ' to 20')}. Each state has its own test, so compare reading and math only within a state.${d.city ? ' Zones are from 2024 to 2025. Check with the city before you rely on one.' : ''}`))].filter(Boolean);
    });
  }

  /** A zone's school, with a way to its card where we have one. */
  zoned(s, p, title) {
    const own = p.codes.get(s.code), inside = title ? [el('span', {}, title), el('b', {}, own?.name || s.name)] : [el('span', {}, own?.name || s.name), el('b', {}, s.reading === null || s.math === null ? '' : `${s.reading}% reading, ${s.math}% math`)];
    return own ? el('button', { class: 'row two', onclick: () => this.act.school(own) }, ...inside) : el('div', { class: 'row two' }, ...inside);
  }

  /** One of the city's public schools. Results follow family income closely, so they always stand beside those of schools with similar students. */
  publicSchool(s, p) {
    this.show(`p${s.code}#${p.at}`, () => {
      const v = s.all, city = p.typical, pct = x => x === null || x === undefined ? '' : x > 0 && x < 1 ? 'Under 1%' : x > 99 && x < 100 ? 'Over 99%' : `${Math.round(x)}%`, hidden = x => x === 95 ? 'Over 95%' : x === 5 ? 'Under 5%' : pct(x), transfer = s.program === 'Transfer School', won = typeof v.specialized_offers === 'number' && typeof v.specialized_test_takers === 'number' ? v.specialized_offers / v.specialized_test_takers * 100 : null, upper = s.grades && !/(^9|1\d)$/.test(s.grades);
      const row = (title, small, here, there, key) => { const i = p.measures.findIndex(m => m.spot === 'public' && m.key === key), inside = [el('span', {}, title, small ? el('small', {}, small) : null), el('b', {}, here), el('b', {}, there ?? '')]; return here === '' ? null : i < 0 ? el('div', { class: 'row three' }, ...inside) : el('button', { class: 'row' + (i === p.at ? ' on' : ''), onclick: () => this.act.measure(key) }, ...inside); };
      const table = (title, there, ...rows) => rows.some(Boolean) ? el('div', { class: 'stats table' }, el('div', { class: 'row' }, el('span', {}, title), el('b', {}, 'Here'), el('b', {}, there)), ...rows) : null;
      const kind = s.program === 'University' ? 'Public school run by Hunter College, outside the city’s school system. It’s free' : s.charter ? 'Charter school' : s.test && s.test.kind !== 'own' ? 'Specialized high school, run by the city' : { 'Special Education': 'Public school for students with disabilities', 'Transfer School': 'Public transfer school, for students who fell behind elsewhere', 'Career Technical': 'Public career and technical school', 'Home School': 'Public school for students taught at home' }[s.program] || 'City-run public school';
      const people = [['Hispanic', v.hispanic_pct], ['Black', v.black_pct], ['Asian', v.asian_pct], ['White', v.white_pct], ['More than one race', v.multiracial_pct], ['Native American', v.native_pct]].filter(x => x[1] >= 1).sort((a, b) => b[1] - a[1]), most = Math.max(1, ...people.map(x => x[1])), beats = v.tests_beats_pct_of_schools;
      return [this.head(null, s.name), el('p', { class: 'now' }, `${kind}. ${s.grades ? `Grades ${s.grades}` : s.level || 'Ungraded'}.`), el('p', { class: 'now' }, `${s.address}, ${s.place}${s.district ? ` (School District ${s.district})` : ''}`),
        s.test ? el('div', { class: 'stats' }, el('div', { class: 'big' }, el('b', {}, s.test.kind === 'audition' ? 'Audition, not a test' : 'Entrance test needed'), el('span', { class: 'exam', css: { background: EXAMS[s.test.kind][1] } }, EXAMS[s.test.kind][0])), el('p', {}, s.test.how)) : null,
        v.shsat_lowest_score === null ? null : table('SHSAT, to start in fall 2026', '', row('Lowest score with an offer', 'It changes every year', num(v.shsat_lowest_score), '', 'score'), row('Lowest for 10th grade', 'Only a few places', num(v.shsat_lowest_score_10th_grade)), row('Offers made', null, num(v.shsat_offers_given))),
        beats === null ? null : el('div', { class: 'stats' }, el('div', { class: 'big' }, el('b', {}, `Beats ${beats > 99 ? 'over 99%' : beats < 1 ? 'under 1%' : beats + '%'}`), el('span', {}, 'of city schools on tests')), el('p', {}, 'Our own ranking, from the spring 2025 results in reading and math, charter schools included. Test results mostly follow family income, so look at similar schools too.')),
        table('Met the state’s standard', 'Similar', row('Reading, 2025', null, pct(v.ela_2025_pct), pct(v.ela_2025_similar_schools_pct), 'beats'), row('Math, 2025', null, pct(v.math_2025_pct), pct(v.math_2025_similar_schools_pct), 'beats'), row('Reading, 2026', 'Fell across the city, from 57% to 51%', pct(v.ela_2026_pct)), row('Math, 2026', null, pct(v.math_2026_pct))),
        table('High school', 'Similar', transfer ? null : row('Finish in 4 years', upper ? 'Its high school grades may be elsewhere' : 'Class of 2025', pct(v.grad_4yr_2025_pct), pct(v.grad_4yr_similar_schools_pct), 'finish'), row('Finish in 6 years', transfer ? 'Fairer here, because students start behind' : null, pct(v.grad_6yr_pct)), row('Advanced diploma', null, pct(v.advanced_diploma_pct)), row('In college, training or public service', 'Six months after finishing', pct(v.after_school_6mo_pct)), row('Average SAT score', 'Of those who took it, out of 1600', v.sat_average === null ? '' : num(v.sat_average))),
        table('Students and classes', 'City', row('Students', 'October 2025', v.students === null ? '' : num(v.students), num(city.students), 'size'), row('Change in 4 years', null, v.students_change_4_years_pct === null ? '' : say({ unit: 'change' }, v.students_change_4_years_pct), say({ unit: 'change' }, city.students_change_4_years_pct)), row('From low-income homes', null, hidden(v.poverty_pct), pct(city.poverty_pct), 'low'), row('With disabilities', null, pct(v.disabilities_pct), pct(city.disabilities_pct)), row('Learning English', null, pct(v.english_learners_pct), pct(city.english_learners_pct)),
          row('Often absent', 'Missed at least 1 day in 10', pct(v.often_absent_pct), pct(city.often_absent_pct), 'absent'), row('Students in a class', null, v.class_size === null ? '' : String(Math.round(v.class_size)), String(Math.round(city.class_size))), row('Students per teacher', null, v.students_per_teacher === null ? '' : String(Math.round(v.students_per_teacher)), String(Math.round(city.students_per_teacher))), row('How full it is', v.full_pct > 100 ? 'More students than it has space for' : 'Students for each 100 places', pct(v.full_pct), pct(city.full_pct), 'full'),),
        table('SHSAT, to start in fall 2026', 'City', row('Took the test', took(v), few(v.specialized_test_takers), '', 'shsat'), row('Were offered a place', v.specialized_offers_2025 === null ? null : `${few(v.specialized_offers_2025)} the year before`, few(v.specialized_offers), '', 'offers'),
          row('Offers per 100 test takers', 'City: everyone who took it, private schools too', won === null ? '' : String(Math.round(won)), String(Math.round(p.shsat.offers / p.shsat.takers * 100))), typeof v.specialized_discovery_offers === 'number' ? row('Discovery program offers', 'For low-income students who scored just below', String(v.specialized_discovery_offers)) : null),
        people.length ? el('div', { class: 'stats' }, el('h3', {}, 'Who goes here'), el('div', { class: 'shares' }, ...people.map(([name, a]) => el('div', {}, el('span', {}, name), el('div', { class: 'fill' }, el('i', { css: { width: a / most * 100 + '%' } })), el('b', {}, pct(a)))))) : el('p', { class: 'now' }, s.program === 'University' ? 'The city doesn’t publish figures for this school, because it doesn’t run it.' : 'This school is new or has moved, so the city hasn’t published figures for it yet.'),
        s.shares ? el('div', { class: 'stats table' }, el('h3', {}, 'Schools at the same address'), ...s.shares.filter(o => o !== s).map(o => el('button', { class: 'row two', onclick: () => this.act.school(o, false) }, el('span', {}, o.name), el('b', {}, o.grades || '')))) : null,
        el('div', { class: 'stats' }, el('p', {}, `“Similar” is the average of schools the city picked because their students are alike. “City” is the middle public school. ${s.charter ? 'The city publishes fewer figures for charter schools, and their low-income share may be too low. ' : ''}From ${s.program === 'University' ? 'New York State' : 'NYC Public Schools'} and NYC Open Data.`))].filter(Boolean);
    });
  }

  /** A private school. What its families earn and own is always our estimate, with its range and how weak it is. */
  school(s, p) {
    this.show(`k${s.name},${s.x},${s.y},${s.grades}#${p.at}`, () => {
      const [income, wealth, ivy, fees] = s.values, dollar = v => '$' + num(v), ivyFrom = s.ivy && p.links[s.ivy[4]], upper = /12$|ungraded/.test(s.grades), near = p.private.filter(o => o !== s && Math.hypot(o.x - s.x, o.y - s.y) < 15);
      const row = (key, title, small, here) => { const i = p.measures.findIndex(m => m.key === key), inside = [el('span', {}, title, small ? el('small', {}, small) : null), el('b', {}, here)]; return i < 0 ? el('div', { class: 'row two' }, ...inside) : el('button', { class: 'row two' + (i === p.at ? ' on' : ''), onclick: () => this.act.measure(key) }, ...inside); };
      const why = ['It rests on the school’s tuition and on where its students probably live, so it’s rough.', 'It rests on the average fees in the school’s tax filing and on where its students probably live, so it’s rough.', 'We found no price for this school, so this mostly reflects the area. It’s very rough.', 'This is a special education or tuition-free school, so this mostly reflects the area. It’s very rough.'][s.basis];
      return [this.head(null, s.name), el('p', { class: 'now' }, `${s.special ? 'Private special education' : `${s.type} private`} school, ${s.place}. ${grades(s.grades)}.`),
        el('div', { class: 'stats' }, ...(income ? [el('div', { class: 'big' }, el('b', {}, `About ${dollar(income)}`), el('span', {}, 'Our estimate')), el('p', {}, `Yearly income of the middle family at this school: half earn more, half less. The likely range is ${dollar(s.range[0])} to ${dollar(s.range[1])}. ${why}`)] : [el('p', {}, `We don’t estimate family income or wealth here, because ${s.basis === 4 ? 'donations pay for most of this school, so its low fees say little about the families' : 'the school is very small or its number of students isn’t published'}.`)])),
        el('div', { class: 'stats table' },
          wealth ? row('wealth', 'Wealth of the middle family', `Our estimate: ${tag(s.range[2])} to ${tag(s.range[3])}, after debts`, `About ${tag(wealth)}`) : null,
          wealth ? row('', 'Average wealth', `Our estimate: ${tag(s.range[5])} to ${tag(s.range[6])}. A few very rich families raise it`, `About ${tag(s.range[4])}`) : null,
          s.ivy || upper ? row('ivy', 'Go to an Ivy League college', !s.ivy ? null : s.ivy[0] === null ? `Classes of ${s.ivy[2].replace('-', ' to ')}` : `${num(s.ivy[0])}${s.ivy[1] ? ` of ${num(s.ivy[1])}` : ''} students, ${s.ivy[2].replace('-', ' to ')}`, ivy !== null ? `${s.ivy[3] ? 'At least ' : ''}${Math.round(ivy)}%` : s.ivy ? 'Share unknown' : 'Not published') : null,
          fees !== null ? row('fees', 'Tuition', s.priced, fees === 0 ? 'Free' : s.low !== null && s.low < fees ? `${dollar(s.low)} to ${dollar(fees)}` : dollar(fees)) : s.fee ? row('', 'Average fees paid', 'From its tax filing', dollar(s.fee)) : row('', 'Tuition', null, 'Not found'),
          s.aid !== null ? row('', 'Students on financial aid', null, Math.round(s.aid) + '%') : null, s.pupils ? row('', 'Students', s.year, num(s.pupils)) : null),
        ...near.slice(0, 4).map(o => this.action('find', `Same address: ${o.name}, ${grades(o.grades).toLowerCase()}`, false, () => this.act.school(o, false))),
        el('div', { class: 'stats' }, el('p', {}, 'No school publishes what its families earn or own. These are estimates for the whole school, never for a real family. ', ivyFrom ? el('a', { href: ivyFrom, target: '_blank', rel: 'noopener noreferrer' }, 'Where the Ivy League figure comes from') : null))];
    });
  }

  /** A neighborhood's census profile. Every row recolours the map when tapped. */
  area({ hood, tract }, p) {
    const m = p.measure, at = p.at, city = p.places[hood.outer ? 6 : 0], area = hood.outer ? 'metro area' : 'city', boro = p.places[hood.boro], near = p.close && tract.values;
    this.show(`a${hood.i}#${at}${near ? p.tracts.indexOf(tract) : ''}`, () => {
      const v = hood.values[at], r = p.rank(hood), top = r.high <= r.low, n = top ? r.high : r.low, nth = n + (n % 100 > 10 && n % 100 < 14 ? 'th' : { 1: 'st', 2: 'nd', 3: 'rd' }[n % 10] || 'th');
      const t = near && tract.values[at], moe = near && tract.moe[at], rough = u => u === 'usd' ? '$' + num(m.key === 'rent' ? Math.round(moe / 10) * 10 : Math.round(moe / 100) * 100) : u === 'pct' ? Math.max(1, Math.round(moe)) + ' points' : moe.toFixed(1) + ' years';
      const bars = (title, names, mine, theirs, most) => {
        const list = names.map((name, i) => [name, mine[i] / 10, theirs[i] / 10]); if (most) { list.sort((a, b) => b[1] - a[1]); list.length = Math.min(most, list.length); } const wide = Math.max(...list.map(x => Math.max(x[1], x[2])), 1);
        return [el('h3', {}, title), el('div', { class: 'shares' }, ...list.map(([name, a, b]) => el('div', {}, el('span', {}, name), el('div', { class: 'fill' }, el('i', { css: { width: a / wide * 100 + '%' } }), el('u', { css: { left: Math.min(99, b / wide * 100) + '%' } })), el('b', {}, say({ unit: 'pct' }, a)))))];
      };
      return [this.head(null, hood.name), el('p', { class: 'now' }, `${boro.name}, about ${num(Math.round(hood.pop / 100) * 100)} people`),
        el('div', { class: 'stats' }, el('div', { class: 'big' }, el('b', {}, say(m, v)), el('span', {}, v === null ? '' : `${n === 1 ? '' : nth + ' '}${top ? 'highest' : 'lowest'} of ${r.of}${hood.outer ? ' towns' : ''}`)),
          el('p', {}, `${m.title}${m.of ? `, ${m.of}` : ''}. ${boro.name}: ${say(m, boro.values[at])}. ${city.name}: ${say(m, city.values[at])}.`),
          near && t !== null ? el('p', {}, `The small area you tapped is a census tract of about ${num(Math.round(tract.pop / 100) * 100)} people. Its figure: ${say(m, t)}${moe ? `, give or take ${rough(m.unit)}` : ''}.`) : null),
        el('div', { class: 'stats' }, ...p.mixes.flatMap(([title, names], i) => bars(title, names, hood.mix[i], city.mix[i], [0, 0, 6, 6][i])),
          el('p', {}, `The line on each bar is the ${area} average.`),
          hood.born?.length ? el('h3', {}, 'Most common birthplaces abroad') : null, hood.born?.length ? el('p', { class: 'plain-text' }, hood.born.map(([k, c]) => `${p.born[k].replace(/ \(.*/, '')} (${num(Math.round(c / 100) * 100 || c)})`).join(', ') + '.') : null),
        el('div', { class: 'stats table' }, el('div', { class: 'row' }, el('span', {}, 'Tap a figure to color the map by it'), el('b', {}, 'Here'), el('b', {}, hood.outer ? 'Metro' : 'City')),
          ...p.measures.slice(0, p.census).map((q, i) => el('button', { class: 'row' + (i === at ? ' on' : ''), onclick: () => this.act.measure(q.key) }, el('span', {}, q.title), el('b', {}, say(q, hood.values[i])), el('b', {}, say(q, city.values[i]))))),
        el('div', { class: 'stats' }, el('p', {}, `Survey averages for 2020 to 2024 from the US Census Bureau, so they have a margin of error. ${hood.outer ? 'Town' : 'Neighborhood'} medians are our estimate from its income and rent brackets. Population change compares the 2010 and 2020 census counts.`))];
    });
  }

  /** A bridge, tunnel or zone entry where vehicles are counted one by one. */
  gate(g, hour) {
    const d = Math.floor(hour / 24), h = Math.floor(hour % 24), zone = g.kind === 'zone';
    this.show(`g${g.i}#${d}/${h}`, () => {
      const top = [this.head(null, g.name), el('p', { class: 'now' }, zone ? 'Entry to the congestion zone' : g.kind === 'port' ? 'Port Authority crossing, into New York only' : 'MTA crossing')];
      if (!g.hours) return [...top, el('div', { class: 'stats' }, el('div', { class: 'big' }, el('b', {}, `${num(Math.round(g.extra / 100) * 100 || g.taxis)} vehicles a day`)), el('p', {}, `A real count for September 2026, still preliminary. ${g.trucks}% were trucks. The Port Authority doesn’t publish hours or the other direction.`))];
      const day = g.hours.slice(d * 24, d * 24 + 24), sum = day.reduce((a, b) => a + b, 0);
      return [...top, el('div', { class: 'stats' }, el('div', { class: 'big' }, el('b', {}, `${num(Math.round(sum / 100) * 100)} vehicles on a ${DAYS[d]}`), el('span', {}, `${num(day[h])} at ${clock(h)}`)),
        ...this.day(day, h, d, 'Vehicles', 'car'),
        el('p', {}, `Real counts${zone ? ' of vehicles entering the zone' : g.extra ? ', one direction only' : ', both directions'}, averaged over four ordinary weeks from October to December 2026. ${g.trucks}% are trucks${g.taxis === null ? '' : ` and ${g.taxis}% are taxis or app cars`}.`))];
    });
  }

  dock(k, docks, hour) {
    const d = Math.floor(hour / 24), h = Math.floor(hour % 24), week = d < 5;
    this.show(`d${k.i}#${d}/${h}`, () => {
      const day = k.hours.slice(week ? 0 : 24, week ? 24 : 48), n = day[h];
      return [this.head(null, k.name), el('p', { class: 'now' }, `Citi Bike station${k.size ? `, ${k.size} docks` : ''}. No. ${num(k.rank)} of ${num(docks.list.length)} for rides.`),
        el('div', { class: 'stats' }, el('div', { class: 'big' }, el('b', {}, `${num(week ? k.weekday : k.weekend)} rides a ${week ? 'weekday' : 'weekend day'}`), el('span', {}, `${n < 1.5 ? 'About 1' : num(Math.round(n))} at ${clock(h)}`)),
          ...this.day(day, h, d, 'Citi Bike rides', 'bike'),
          el('p', {}, `Real rides starting or ending here, averaged over ${docks.month}. ${k.electric}% of rides from here are on electric bikes.`),
          k.top.length ? el('h3', {}, 'Where people ride from here') : null, ...k.top.map(([i, v]) => el('button', { class: 'to', onclick: () => this.act.dock(docks.list[i]) }, el('span', {}, docks.list[i].name), el('b', {}, `${v < 1.5 ? 'About 1' : num(Math.round(v))} a day`))))];
    });
  }

  line(route, trains, now) {
    const mine = trains.filter(t => serves(route, t.run.route)), n = mine.length, sum = Math.round(this.total(mine, now) / 100) * 100, info = this.net.routes[route];
    this.show(`l${route}#${n}/${sum}`, () => [this.head(this.badge(route), info.name || 'Shuttle'),
      el('p', { class: 'now' }, n ? `${n} ${n === 1 ? 'train' : 'trains'} running now${sum ? `, with about ${num(sum)} riders aboard (estimate)` : ''}. Tap one to follow it.` : 'No trains running right now.'),
      el('div', { class: 'actions' }, this.action('line', 'Show all lines', false, () => this.act.clear()))]);
  }
}
