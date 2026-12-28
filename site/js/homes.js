// Home prices: an estimate for each residential lot in the city, with price tags close up. Data: tools/homes/export.py.

import { unzip } from './shapes.js';

const CELL = 2000, ROW = 24, NEAR = 1200;   // metres: the side of a square; bytes per lot; how far from the middle of the view prices load
export const KINDS = ['One-family house', 'Two-family house', 'Three-family house', 'Building with four to six homes', 'Condo building', 'Co-op building', 'Rental building', 'Public or tax-exempt housing'];
/** Dollars, short enough for a tag: $845K, $1.25M. */
export const tag = v => v >= 1e6 ? '$' + (v / 1e6).toFixed(v >= 1e7 ? 1 : 2).replace(/\.?0+$/, '') + 'M' : '$' + Math.round(v / 1000) + 'K';
/** Dollars in full, rounded to three figures because they are estimates. */
export const rough = v => '$' + Number(v.toPrecision(3)).toLocaleString('en-US');

export class Homes {
  constructor(raw) { this.raw = raw; this.cells = new Map(); this.packs = new Map(); this.shown = []; this.key = ''; }

  /** Load the squares around a point. The answer to whether anything new arrived is in `changed`. */
  near(x, y) {
    const n = Math.ceil(NEAR / CELL), cx = Math.floor(x / CELL), cy = Math.floor(y / CELL);
    for (let i = cx - n; i <= cx + n; i++) for (let j = cy - n; j <= cy + n; j++) {
      const dx = Math.max(i * CELL - x, 0, x - (i + 1) * CELL), dy = Math.max(j * CELL - y, 0, y - (j + 1) * CELL); if (Math.hypot(dx, dy) < NEAR) this.load(i, j);
    }
  }
  load(i, j) {
    const k = i + '_' + j, file = this.raw.files.findIndex(([a, b, c, d]) => i >= a && i <= c && j >= b && j <= d); let c = this.cells.get(k); if (c || file < 0) return c?.ready;
    let pack = this.packs.get(file);
    if (!pack) { pack = fetch(`data/h/${file}.json`).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }); pack.catch(() => this.packs.delete(file)); this.packs.set(file, pack); if (this.packs.size > 6) this.packs.delete(this.packs.keys().next().value); }
    c = { lots: [] }; this.cells.set(k, c); if (this.cells.size > 24) this.cells.delete(this.cells.keys().next().value);
    return c.ready = pack.then(async all => { if (all[k]) c.lots = await this.read(all[k], i * CELL, j * CELL); this.key = ''; }).catch(() => { this.cells.delete(k); });
  }
  async read([packed, streets], ox, oy) {
    const flat = await unzip(packed), n = flat.length / ROW, two = k => i => flat[k * n + i] | flat[k * n + n + i] << 8, out = [], money = v => (v & 0x3fff) * 1000 * 10 ** (v >> 14);   // stored column by column
    const steps = k => { const at = two(k), all = new Uint16Array(n); for (let i = 0, v = 0; i < n; i++) { const s = at(i); all[i] = v += s & 1 ? -(s + 1 >> 1) : s >> 1; } return all; };   // each number is a step from the one before: up if even, down if odd
    const streetOf = steps(0), numbers = steps(2), X = steps(4), Y = steps(6), homes = two(8), prices = two(12), feet = two(16), sales = two(18), months = two(20), sold = two(22), kinds = 10 * n, years = 11 * n, lows = 14 * n, highs = 15 * n;
    for (let i = 0; i < n; i++) {
      const price = money(prices(i)), number = numbers[i], street = streetOf[i], year = flat[years + i], sale = money(sales(i)), when = months(i), kind = flat[kinds + i];
      out.push({ x: ox + X[i] / 4096 * CELL, y: oy + Y[i] / 4096 * CELL, homes: homes(i), kind: kind & 7, method: kind >> 3, built: year ? 1770 + year : null, price, low: price * flat[lows + i] / 100, high: price * (1 + flat[highs + i] / 100), foot: feet(i),
        sold: sale ? { price: sale, year: 2000 + Math.floor(when / 12), month: when % 12, many: sold(i) } : null, address: street < streets.length ? `${!number ? '' : number & 0x8000 ? `${(number & 0x7fff) >> 7 || ''}-${String(number & 127).padStart(2, '0')}` : number} ${streets[street]}`.trim() : null });
    }
    return out;
  }

  /** The lot nearest to a point, if one is close enough. */
  nearest(x, y, reach) { let best = null, least = reach; for (const c of this.cells.values()) for (const l of c.lots) { const d = Math.hypot(l.x - x, l.y - y); if (d < least) { least = d; best = l; } } return best; }
  /** Lots around the middle of the view that can carry a price tag, nearest first. */
  tags(x, y, D) {
    const k = [Math.round(x / 40), Math.round(y / 40), Math.round(D / 60)].join(); if (k === this.key) return this.shown; this.near(x, y); this.key = k;
    const R = Math.min(NEAR, D * .9), all = []; for (const c of this.cells.values()) for (const l of c.lots) { if (!l.price) continue; const d = Math.hypot(l.x - x, l.y - y); if (d < R) all.push([d, l]); }
    return this.shown = all.sort((a, b) => a[0] - b[0]).slice(0, 400).map(v => v[1]);
  }
}

/** The spot on a building closest to the middle of a lot, looking straight down in growing circles. On a large lot the house can stand far from the middle. `ray` is any raycaster. */
export function house(l, ray, city) {
  const at = { x: l.x, y: l.y }, meshes = [...city.near.children, ...city.mid.children.filter(m => m.userData.on)]; ray.ray.direction.set(0, -1, 0);
  for (const r of [0, 9, 18, 30, 45, 60]) for (let k = 0; k < (r ? 8 : 1); k++) {
    const x = l.x + r * Math.cos(k * Math.PI / 4), y = l.y + r * Math.sin(k * Math.PI / 4); ray.ray.origin.set(x, 900, -y); if (ray.intersectObjects(meshes, false).length) return { x, y };
  } return at;
}

/** Where a tap lands on the buildings, moved a little way inside the wall. */
export function touch(ray, city) {
  const hit = ray.intersectObjects([...city.near.children, ...city.mid.children.filter(m => m.userData.on)], false)[0]; if (!hit) return null;
  const n = hit.face.normal.clone(); if (Math.abs(n.y) > .5) return hit.point; if (n.dot(ray.ray.direction) > 0) n.negate(); return hit.point.clone().addScaledVector(n.setY(0).normalize(), -4);
}
