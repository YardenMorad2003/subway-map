// Draws what stands out of the walls of the drawn buildings near the camera: piers, sills, lintels, cornices, balconies. relief-shapes.js makes the shapes in the worker and says what they are;
// fire escapes go to fronts.js. Only on computers and in the realistic look, and the first thing to go when pace.js finds the device slow (after pixels).
//
// The shapes wear the walls' own material and rows of the table of wall patterns, so they have the walls' colours, light, shadows and night without a drawing program of their own.
// Each corner knows its place on the wall and how far it stands out. As the camera comes near it moves out, from 3 cm behind the wall to its full depth: nothing appears from one picture to the next.
import * as THREE from 'three';
import { DEEP, SPAN } from './icons.js';
import { FINE, REACH } from './relief-shapes.js';
export { ROOM } from './relief-room.js';

const MOST = 150000, AGAIN = 7, BEHIND = .03, FADE = [[REACH - AGAIN - 1, 16], [FINE - AGAIN - 1, 6]];   // triangles; metres the camera moves before a building is made again; how far inside the wall a piece waits; for both ranks of pieces from where they show and over how many metres they grow

export class Relief {
  constructor(city) { this.city = city; this.object = new THREE.Group(); this.meshes = new Map(); this.most = 1; this.busy = false; this.more = false; this.asked = null; this.faces = 0; this.rows = []; this.table = null; this.turn = 0; this.waiting = 0; this.escapes = false; }
  /** Before each picture. `eye` is the camera on the map: x, y, and h metres up. */
  update(eye, on) {
    const { city } = this; on &&= this.most >= 1 && city.drawn && !!city.drew; this.object.visible = on; if (!on) { if (this.meshes.size) this.clear(); return; }
    if (!this.escapes) { this.escapes = true; city.ask('relief', 'icons.json', { relief: { escapes: true } }).then(out => city.fronts.extra(out.cells)).catch(e => console.warn('No fire escapes on drawn buildings', e)); }
    const t = city.styles.uStyle.value; if (t !== this.table) { this.table = t; this.write(this.rows); }
    this.fade(eye); const a = this.asked; if (this.busy || eye.h > 300 || a && !this.more && Math.hypot(eye.x - a.x, eye.y - a.y, eye.h - a.h) < 2) return;
    this.busy = true; this.waiting = 1; const have = []; for (const [i, m] of this.meshes) have.push([i, m.at.x, m.at.y, m.at.h]); const at = this.asked = { x: eye.x, y: eye.y, h: eye.h };
    city.ask('relief', 'icons.json', { relief: { ...at, have, budget: MOST } }).then(out => this.take(out, at)).catch(e => { console.warn('No relief', e); this.most = 0; }).then(() => { this.busy = false; this.waiting = this.more ? 1 : 0; });
  }
  take({ keep, parts, rows, more }, at) {
    const { city } = this; this.more = more; if (rows.length) { this.rows.push(...rows); this.write(rows); } const stay = new Set(keep);
    for (const p of parts) { this.drop(p.i); const m = p.plane ? this.mesh(p, p.i) : {}; m.at = at; m.faces = p.plane ? p.index.length / 3 : 0; this.meshes.set(p.i, m); if (m.isMesh) { this.object.add(m); this.move(m, city.eye || at); } }
    for (const i of [...this.meshes.keys()]) if (!stay.has(i)) this.drop(i); this.faces = 0; for (const m of this.meshes.values()) this.faces += m.faces; city.changed = true;
  }
  /** A building's pieces. They throw no shadow: tried, and the shadow map is too coarse for a ledge of half a metre. */
  mesh({ plane, out, dir, rank, wall, look, spot, index }, i) {
    const g = new THREE.BufferGeometry(), four = v => new THREE.BufferAttribute(v, 4, true), position = new THREE.BufferAttribute(new Float32Array(plane.length), 3); position.setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('position', position); g.setAttribute('wall', four(wall)); g.setAttribute('look', four(look)); g.setAttribute('spot', new THREE.BufferAttribute(spot, 2)); g.setAttribute('home', new THREE.BufferAttribute(new Uint16Array(spot.length / 2).fill(i + 1), 1)); g.setIndex(new THREE.BufferAttribute(index, 1));
    const box = new THREE.Box3().setFromArray(plane); g.boundingSphere = box.getBoundingSphere(new THREE.Sphere()); g.boundingSphere.radius += 2;
    const m = new THREE.Mesh(g, this.city.wallNew); m.receiveShadow = true; m.renderOrder = -39; return Object.assign(m, { plane, out, dir, rank, moved: null });
  }
  /** Sets every corner of a mesh as far out of its wall as the distance to the eye allows. */
  move(m, eye) {
    const { plane, out, dir, rank } = m, p = m.geometry.attributes.position, a = p.array, ex = eye.x, ez = -eye.y, eh = eye.h;
    for (let k = 0, n = out.length; k < n; k++) { const q = k * 3, x = plane[q], y = plane[q + 1], z = plane[q + 2], [from, over] = FADE[rank[k]], f = Math.min(1, Math.max(0, (from - Math.hypot(x - ex, y - eh, z - ez)) / over)), o = (out[k] * f - BEHIND * (1 - f)) / 127; a[q] = x + dir[k * 2] * o; a[q + 1] = y; a[q + 2] = z + dir[k * 2 + 1] * o; }
    p.needsUpdate = true; m.moved = { x: eye.x, y: eye.y, h: eye.h };
  }
  /** A few meshes a picture, those first that have waited longest. */
  fade(eye) {
    const all = [...this.meshes.values()].filter(m => m.isMesh && Math.hypot(m.moved.x - eye.x, m.moved.y - eye.y, m.moved.h - eye.h) > 1); if (!all.length) return; let room = 90000;
    for (let k = 0; k < all.length && room > 0; k++) { const m = all[(this.turn + k) % all.length]; room -= m.out.length; this.move(m, eye); } this.turn++; this.city.changed = true;
  }
  /** Puts rows into the table of wall patterns, behind those of the buildings. */
  write(rows) { const t = this.table, { data, width, height } = t.image; let any = false; for (const [id, s] of rows) { if (id % DEEP >= height || Math.floor(id / DEEP) * SPAN + 6 > width) continue; data.set(s, ((id % DEEP) * width + Math.floor(id / DEEP) * SPAN) * 4); any = true; } if (any) t.needsUpdate = true; }
  drop(i) { const m = this.meshes.get(i); if (!m) return; this.meshes.delete(i); if (m.isMesh) { this.object.remove(m); m.geometry.dispose(); } }
  clear() { for (const i of [...this.meshes.keys()]) this.drop(i); this.asked = null; this.more = false; this.faces = 0; }
}
