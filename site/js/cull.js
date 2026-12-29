// Leaves out what is not in sight, in tiles: a mesh keeps its corners, and only a list of which of its triangles to draw changes from picture to picture.
import * as THREE from 'three';
import { boxOf, once } from './bytes.js';
export { boxOf };

/** Is any of a box in the map's x and y, up to `top` metres high, on the inner side of these planes? */
export function within(planes, x0, y0, x1, y1, top) {
  for (let i = 0; i < 6; i++) { const { normal: n, constant } = planes[i]; if (n.x * (n.x > 0 ? x1 : x0) + (n.y > 0 ? n.y * top : 0) - n.z * (n.z > 0 ? y0 : y1) + constant < 0) return false; } return true;
}
/** How far a place is from a box, both in the map's x and y. */
export const gap = (b, x, y) => Math.hypot(Math.max(b[0] - x, 0, x - b[2]), Math.max(b[1] - y, 0, y - b[3]));
const SPREAD = Int32Array.from({ length: 4096 }, (_, v) => { let r = 0; for (let i = 0; i < 12; i++) r |= (v >> i & 1) << 2 * i; return r; }), spread = v => SPREAD[v & 4095];

/** A mesh whose triangles are sorted by tiles of `size` metres, neighbours after each other, so that those in sight make few runs. With `kept` they stay in their order, for shapes that lie on top of each other, and are only cut into pieces about that long. */
export class Tiled {
  constructor(m, size, kept = false) {
    const g = m.geometry, p = g.attributes.position.array, all = g.index.array, lists = new Map(); this.mesh = m; this.tiles = [];
    if (kept) {
      let from = 0, x0, x1, z0, z1; const none = () => { x0 = z0 = Infinity; x1 = z1 = -Infinity; }, close = to => { if (to > from) this.tiles.push({ box: boxOf(p, all, undefined, from, to), start: from, count: to - from }); from = to; none(); }; none();
      for (let i = 0; i < all.length; i += 3) { const v = all[i] * 3, x = p[v], z = p[v + 2]; if (Math.max(x1, x) - Math.min(x0, x) > size || Math.max(z1, z) - Math.min(z0, z) > size) close(i); if (x < x0) x0 = x; if (x > x1) x1 = x; if (z < z0) z0 = z; if (z > z1) z1 = z; } close(all.length);
    } else {
      const keys = new Int32Array(all.length / 3); let l = null;   // counted first, so that no list has to grow
      for (let i = 0; i < all.length; i += 3) { const a = all[i] * 3, b = all[i + 1] * 3, c = all[i + 2] * 3, key = keys[i / 3] = spread(Math.floor((p[a] + p[b] + p[c]) / 3 / size) + 2048) | spread(Math.floor((p[a + 2] + p[b + 2] + p[c + 2]) / 3 / size) + 2048) << 1; if (l?.key !== key) { l = lists.get(key); if (!l) lists.set(key, l = { key, count: 0, at: 0 }); } l.count += 3; }
      let at = 0; const sorted = new Uint32Array(all.length), tiles = [...lists.values()].sort((a, b) => a.key - b.key); for (const t of tiles) { t.at = at; at += t.count; } for (let i = 0; i < all.length; i += 3) { if (l.key !== keys[i / 3]) l = lists.get(keys[i / 3]); sorted[l.at++] = all[i]; sorted[l.at++] = all[i + 1]; sorted[l.at++] = all[i + 2]; }
      for (const { key, count, at } of tiles) this.tiles.push({ key, box: boxOf(p, sorted, undefined, at - count, at), start: at - count, count }); g.setIndex(once(new THREE.BufferAttribute(sorted, 1)));
    }
    this.whole = [{ start: 0, count: g.index.array.length, materialIndex: 0 }]; this.all = this.tiles.map(() => ({ start: 0, count: 0, materialIndex: 0 })); this.used = []; this.bridge = 0; this.one = m.material; m.material = [m.material]; g.groups = this.whole; m.frustumCulled = false;
  }
  /** Draw the tiles for which `sees(box)` is true. Where `bridge` is set, a gap of up to so many numbers between two runs is drawn with them: a few triangles out of sight cost less than another call.
   *  Never across a tile for which `never(box)` is true: something else is drawn in its place. */
  pick(sees, never) {
    const { used, all, bridge } = this; used.length = 0; let last = null;
    for (const t of this.tiles) { if (never?.(t.box)) { last = null; continue; } if (!sees(t.box)) continue; if (last && t.start - last.start - last.count <= bridge) { last.count = t.start + t.count - last.start; continue; } last = all[used.length]; last.start = t.start; last.count = t.count; used.push(last); } this.mesh.geometry.groups = used;
  }
  /** The same triangles in blocks of 8 by 8 tiles, as meshes of their own that share the buffers: for a picture that needs one place only (lawns.js). */
  parts() {
    const all = new THREE.Group(), { position } = this.mesh.geometry.attributes, wide = new THREE.Box3(); let last = null;
    const close = () => { if (!last) return; const g = new THREE.BufferGeometry(); g.setAttribute('position', position); g.setIndex(this.mesh.geometry.index); g.setDrawRange(last.start, last.count); g.boundingSphere = wide.getBoundingSphere(new THREE.Sphere()); all.add(new THREE.Mesh(g, this.one)); };
    for (const t of this.tiles) { if (last?.key !== t.key >> 6) { close(); last = { key: t.key >> 6, start: t.start, count: 0 }; wide.makeEmpty(); } last.count += t.count; wide.expandByPoint(new THREE.Vector3(t.box[0], t.box[4], -t.box[1])).expandByPoint(new THREE.Vector3(t.box[2], 0, -t.box[3])); } close(); return all;
  }
}
