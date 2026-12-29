// Shapes keep their lists of numbers on the page until the graphics card has them, and it takes them only when they are first drawn. What stands behind the visitor
// or beyond the edge of the picture so waited for minutes: about 60 MB in a street, and a phone ends a page that holds too much. Here such shapes are handed over
// a few at a time without being drawn: a mesh that draws nothing of them is enough for three.js to send their lists, after which bytes.js lets go of them.
import { Mesh, MeshBasicMaterial, Scene } from 'three';

const SCAN = 2500, AGE = 2, MOST = 24;
/** Bytes of a shape that are given back once the graphics card has them (see once() in bytes.js). */
export const waiting = g => { let n = 0; if (g.index?.lean && g.index.array) n += g.index.array.byteLength; for (const k in g.attributes) { const a = g.attributes[k]; if (a.lean && a.array) n += a.array.byteLength; } return n; };

export class Sooner {
  /** scene: where the shapes are looked for. */
  constructor(scene) {
    this.scene = scene; this.stage = new Scene(); this.stage.matrixWorldAutoUpdate = false; this.material = new MeshBasicMaterial({ colorWrite: false, depthWrite: false, depthTest: false });
    this.stands = []; this.seen = new WeakMap(); this.never = new WeakSet(); this.queue = []; this.due = 0; this.sent = 0;
  }
  /** Which shapes in the scene still wait: those found for the second time are queued, so that nothing is taken that is just being made or about to be drawn anyway. */
  scan() {
    const found = new Set(); this.scene.traverse(o => { const g = o.geometry; if (g?.isBufferGeometry && g.attributes.position && !this.never.has(g) && !found.has(g) && waiting(g)) found.add(g); });
    for (const g of found) { const n = (this.seen.get(g) || 0) + 1; this.seen.set(g, n); if (n >= AGE) this.queue.push(g); }
    this.queue.sort((a, b) => waiting(a) - waiting(b));   // the largest go first, from the end
  }
  /** Every picture, before it is drawn: hands up to `bytes` over. True if something was sent. */
  work(renderer, camera, ms, bytes = 3e6) {
    if (!this.queue.length) { if (ms < this.due) return false; this.due = ms + SCAN; this.scan(); if (!this.queue.length) return false; }
    const now = [], ranges = []; let n = 0;
    while (this.queue.length && now.length < MOST && n < bytes) { const g = this.queue.pop(), size = waiting(g); if (!size) continue; n += size; now.push(g); }
    if (!now.length) return false;
    for (const [i, g] of now.entries()) { const m = this.stands[i] ||= Object.assign(new Mesh(g, this.material), { frustumCulled: false, matrixAutoUpdate: false }); m.geometry = g; ranges.push(g.drawRange.start, g.drawRange.count); g.setDrawRange(0, 0); this.stage.add(m); }
    const clear = renderer.autoClear; renderer.autoClear = false;
    try { renderer.render(this.stage, camera); } catch { for (const g of now) this.never.add(g); } finally {
      renderer.autoClear = clear; for (const [i, g] of now.entries()) { g.setDrawRange(ranges[i * 2], ranges[i * 2 + 1]); if (waiting(g)) this.never.add(g); this.stands[i].geometry = null; } this.stage.clear();
    }
    this.sent += n; return true;
  }
}
