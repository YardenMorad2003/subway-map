// The biggest employers, a pin on each one's main site. Each number counts something different, so they are never added up or drawn to size. Data: tools/employers/.
import * as THREE from 'three';

export class Employers {
  constructor(rows) {
    this.all = rows.map(([name, type, jobs, counts, site, town, date, source, rough, single, link, note, x, y]) => ({ name, short: name.replace(/ \(.*/, ''), type, jobs, counts, site, town, date, source, rough, single, link, note, x, y, roof: null }));
    this.pins = this.all.filter(e => e.x !== null); this.on = false; this.ray = new THREE.Raycaster(); this.turn = 0;
  }
  get types() { return [...new Set(this.all.map(e => e.type))]; }
  /** Lift pins near the view onto their roofs, one at a time because looking for a roof is slow. The buildings may still be loading, so a pin without one is tried again. */
  raise(x, y, D, city) {
    if (D > 7000 || city.squash < .1) return;
    const low = this.pins.filter(e => e.roof === null && Math.hypot(e.x - x, e.y - y) < D * 2), e = low[this.turn++ % low.length]; if (!e) return;
    this.ray.ray.origin.set(e.x, 900, -e.y); this.ray.ray.direction.set(0, -1, 0);
    const hit = this.ray.intersectObjects([...city.near.children, ...city.mid.children.filter(m => m.visible)], false)[0]; if (hit) e.roof = hit.point.y / city.squash;
  }
  /** Employers with a word that starts like this. */
  search(q) { return this.all.filter(e => { const i = e.name.toLowerCase().indexOf(q); return i === 0 || i > 0 && !/[a-z0-9]/i.test(e.name[i - 1]); }).slice(0, 8); }
}
