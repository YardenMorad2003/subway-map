// Has the graphics card translate drawing programs while the map goes on.
//
// three.js makes a program the first time something is drawn with it, and the picture waits until it is there. On Windows that takes from a tenth of a second to half a minute each, one after the other. Here everything about to be drawn is looked at first: what has no program yet is drawn with a simpler one, or left out for a moment, while its own is made in the background, several at a time.
export class Ready {
  /** `instead` says which material may stand in for another until that one can be used. */
  constructor(renderer, camera, scene, instead = new Map()) { Object.assign(this, { renderer, camera, scene, instead }); this.known = new WeakMap(); this.open = new Set(); this.held = []; this.gone = 0; }
  /** How many programs are being made. */
  get waiting() { for (const r of this.open) this.look(r); return this.open.size; }
  look(r) { if (!r.done && r.programs.every(p => p.isReady())) { r.done = true; this.open.delete(r); } return r.done; }
  /** Can o be drawn with material m without waiting? The first time somebody asks, its program is ordered. */
  has(o, m) {
    let all = this.known.get(m); if (!all) this.known.set(m, all = []); const sort = (o.isInstancedMesh ? o.instanceColor ? 2 : 1 : 0) + (m.vertexColors && o.geometry.attributes.color?.itemSize === 4 ? 3 : 0);   // what three.js makes different programs for
    const r = all[sort] ||= this.order(o, m); return r.done || this.look(r);
  }
  order(o, m) {
    const { renderer } = this, own = () => [...renderer.properties.get(m).programs?.values() || []], had = new Set(own()), kept = o.material, r = { done: false, programs: [] };
    o.material = m; try { renderer.compile({ traverseVisible() {}, traverse(f) { f(o); } }, this.camera, this.scene); } finally { o.material = kept; }
    r.programs = own().filter(p => !had.has(p)); if (!r.programs.length) r.programs = own(); this.open.add(r); return r;
  }
  /** The simplest way out: the first of its stand-ins that is ready. */
  other(o, m) { while (m = this.instead.get(m)) if (this.has(o, m)) return m; return null; }
  /** Before each picture. `gone` counts what had to be left out. Some groups choose what to show while the places of all things are worked out, so that comes first, and only once. */
  hold() {
    this.scene.updateMatrixWorld(); this.scene.matrixWorldAutoUpdate = false; this.gone = 0;
    const visit = o => {
      if (!o.visible) return; const m = o.material;
      if (Array.isArray(m)) { let bad = 0; for (const g of o.geometry.groups) { const k = g.materialIndex; if (g.count && m[k] && !(bad >> k & 1) && !this.has(o, m[k])) bad |= 1 << k; } if (bad) { this.held.push(o, m, -1); o.material = m.map((n, k) => bad >> k & 1 ? this.other(o, n) : n); } }
      else if (m && m.visible && o.layers.mask && !this.has(o, m)) { const n = this.other(o, m); this.held.push(o, m, o.layers.mask); if (n) o.material = n; else { o.layers.mask = 0; this.gone++; } }
      for (const c of o.children) visit(c);
    }; visit(this.scene);
  }
  /** And after it. */
  release() { const { held } = this; this.scene.matrixWorldAutoUpdate = true; for (let i = 0; i < held.length; i += 3) { held[i].material = held[i + 1]; if (held[i + 2] >= 0) held[i].layers.mask = held[i + 2]; } held.length = 0; }
  /** Makes all that something needs ahead of time, whether it is in sight or not. */
  async prepare(o) { const list = []; o.traverse(o => { if (o.material) for (const m of [o.material].flat()) if (m) list.push([o, m]); }); for (const [o, m] of list) while (!this.has(o, m)) await new Promise(ok => setTimeout(ok, 50)); }
}
