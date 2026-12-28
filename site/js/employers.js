// Big employers, a pin on each one's main site. Each number counts something different, so they are never added up or drawn to size. Data: tools/employers/.
import * as THREE from 'three';

/** Who owns an employer: the word for several of them, and what it means. */
export const OWNERS = {
  Government: ['Government', 'Government'], Nonprofit: ['Nonprofits', 'Nonprofit'],
  'Public company': ['Public companies', 'Public company: it’s on the stock market, or belongs to a company that is'], 'Private company': ['Private companies', 'Private company: it isn’t on the stock market'],
};

export class Employers {
  constructor(rows) {
    this.all = rows.map(([name, type, owner, jobs, counts, site, town, date, source, rough, single, link, note, x, y]) => ({ name, short: name.replace(/ \(.*/, ''), type, owner, jobs, counts, site, town, date, source, rough, single, link, note, x, y, roof: null }));
    this.open = new Set(); this.last = null; this.on = false; this.ray = new THREE.Raycaster(); this.turn = 0; this.choose(null);
  }
  /** Show only what one kind of owner has, or with null, everything. */
  choose(owner) { this.owner = owner; this.shown = this.all.filter(e => !owner || e.owner === owner); this.pins = this.shown.filter(e => e.x !== null); }
  /** Lift pins near the view onto their roofs, one at a time because looking for a roof is slow. The buildings may still be loading, so a pin without one is tried again. */
  raise(x, y, D, city) {
    if (D > 7000 || city.squash < .1) return;
    const low = this.pins.filter(e => e.roof === null && Math.hypot(e.x - x, e.y - y) < D * 2), e = low[this.turn++ % low.length]; if (!e) return;
    this.ray.ray.origin.set(e.x, 900, -e.y); this.ray.ray.direction.set(0, -1, 0);
    const hit = this.ray.intersectObjects([...city.near.children, ...city.mid.children.filter(m => m.userData.on)], false)[0]; if (hit) e.roof = hit.point.y / city.squash;
  }
  /** Employers with a word that starts like this. */
  search(q) { return this.all.filter(e => { const i = e.name.toLowerCase().indexOf(q); return i === 0 || i > 0 && !/[a-z0-9]/i.test(e.name[i - 1]); }).slice(0, 8); }
}
