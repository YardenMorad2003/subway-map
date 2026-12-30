// Open Streets: blocks that the city's program closes to cars, or opens to slow local cars only, on certain days and at certain hours. Shown together with the closed streets (closures.js), in green.
// The newest list the city has published ended in 2025, so whether a block is still in the program is not known. On the map near the camera people take the road at the list's hours (life-moves.js); that is our guess too, not news.
// Data: site/data/open-streets.json (tools/life/rules.mjs).
import * as THREE from 'three';
import { floored, ribbon, ribbonMaterial } from './railway.js';
import { newYork } from './timetable.js';
import { shut } from './rules.js';

const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'], MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
/** The day of the year in New York as month * 100 + day. */
export const dayOf = epoch => { const n = newYork(epoch); return n.month * 100 + n.day; };
const clock = h => { const m = Math.round(h % 1 * 60), k = Math.floor(h) % 24; return `${k % 12 || 12}${m ? ':' + String(m).padStart(2, '0') : ''} ${k < 12 ? 'AM' : 'PM'}`; }, date = d => `${MONTHS[Math.floor(d / 100) - 1]} ${d % 100}`;
/** The days of a plan in words: "every day", "weekdays", "Friday to Sunday", "on Saturdays and Sundays". */
export function days(bits) {
  if (bits === 127) return 'every day'; if (bits === 31) return 'on weekdays'; const on = DAYS.map((d, i) => i).filter(i => bits >> i & 1); if (on.length > 2 && on.at(-1) - on[0] === on.length - 1) return `from ${DAYS[on[0]]} to ${DAYS[on.at(-1)]}`;
  return 'on ' + on.map(i => DAYS[i] + 's').join(', ').replace(/, ([^,]*)$/, ' and $1');
}
/** When a plan holds, as a sentence. */
export const when = ([bits, from, to, first, last]) => `${days(bits)[0].toUpperCase()}${days(bits).slice(1)}, ${clock(from)} to ${to >= 24 ? 'midnight' : clock(to)}, ${first === 101 && last === 1231 ? 'all year' : `from ${date(first)} to ${date(last)}`}.`;

export class OpenStreets {
  constructor(base = 'data/') { this.base = base; this.object = new THREE.Group(); this.object.visible = false; this.all = []; this.key = ''; }
  get on() { return this.object.visible; }
  load(get = fetch) { return this.asked ||= get(this.base + 'open-streets.json').then(r => { if (!r.ok) throw new Error('open-streets.json'); return r.json(); }).then(d => { this.take(d); }).catch(e => { this.asked = null; throw e; }); }
  take({ plans, streets }) { this.all = streets.map(([name, plan, ...p], n) => ({ key: 'open' + n, name: name || 'Open Street', plan: plans[plan], line: Array.from({ length: p.length / 2 }, (_, i) => [p[i * 2], p[i * 2 + 1]]) })); this.key = ''; }
  /** Green where cars are kept out at this hour of the week and day of the year, pale green where the list has other hours. Drawn again only when a block changes. */
  update(week, day) {
    if (!this.on || !this.all.length) return false; let key = ''; for (const b of this.all) { b.now = shut(b.plan, week, day); key += b.now; } if (key === this.key) return false; this.key = key; for (const m of this.object.children) m.geometry.dispose(); this.object.clear();
    this.look ||= [floored(ribbonMaterial({ color: '#9ccfa6', min: 900, opacity: .8 })), floored(ribbonMaterial({ color: '#1f9d55', min: 700 }))];
    for (const now of [0, 1]) { const some = this.all.filter(b => !b.now === !now); if (!some.length) continue; const m = ribbon(some.map(b => ({ pts: b.line.map(p => [p[0], p[1], 0]), half: 4.2 })), this.look[now]); m.renderOrder = -9.2 + now * .1; this.object.add(m); } return true;
  }
  /** What the list says of a block at this hour: 0 open to cars, 1 no cars, 2 slow local ones only. */
  at(b, week, day) { return shut(b.plan, week, day); }
  nearest(x, y, reach) {
    let best = null; for (const b of this.all) for (let i = 1; i < b.line.length; i++) { const [ax, ay] = b.line[i - 1], dx = b.line[i][0] - ax, dy = b.line[i][1] - ay, t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1))), d = Math.hypot(x - ax - dx * t, y - ay - dy * t); if (d < reach) { reach = d; best = { ...b, open: true, x: ax + dx * t, y: ay + dy * t }; } } return best;
  }
}
