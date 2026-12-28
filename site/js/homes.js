// Home prices: an estimate for each residential lot in the city, with price tags close up. Data: tools/homes/export.py.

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
    const flat = new Uint8Array(await new Response(new Blob([Uint8Array.from(atob(packed), c => c.charCodeAt(0))]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer()), n = flat.length / ROW, rows = new Uint8Array(flat.length);
    for (let k = 0; k < ROW; k++) for (let i = 0; i < n; i++) rows[i * ROW + k] = flat[k * n + i];   // stored column by column
    const v = new DataView(rows.buffer), out = [], word = o => v.getUint16(o, true), money = o => (word(o) & 0x3fff) * 1000 * 10 ** (word(o) >> 14);
    for (let o = 0; o < v.byteLength; o += ROW) {
      const price = money(o + 8), number = word(o + 20), street = word(o + 22), year = v.getUint8(o + 7), sold = money(o + 14);
      out.push({ x: ox + word(o) / 65535 * CELL, y: oy + word(o + 2) / 65535 * CELL, homes: word(o + 4), kind: v.getUint8(o + 6) & 7, method: v.getUint8(o + 6) >> 3, built: year ? 1770 + year : null, price, low: price * v.getUint8(o + 10) / 100, high: price * (1 + v.getUint8(o + 11) / 100), foot: word(o + 12),
        sold: sold ? { price: sold, year: 2000 + Math.floor(word(o + 16) / 12), month: word(o + 16) % 12, many: word(o + 18) } : null, address: street < streets.length ? `${!number ? '' : number & 0x8000 ? `${(number & 0x7fff) >> 7 || ''}-${String(number & 127).padStart(2, '0')}` : number} ${streets[street]}`.trim() : null });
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
