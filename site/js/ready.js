// Has the graphics card translate drawing programs while the map goes on.
//
// three.js makes a program the first time something is drawn with it, and the picture waits until it is there. On Windows that takes from a tenth of a second to half a minute each, one after the other. Here everything about to be drawn is looked at first: what has no program yet is drawn with a simpler one, or left out for a moment, while its own is made in the background, several at a time.
import * as THREE from 'three';
import { breath } from './helper.js';

const ROOM = 8e6, ASIDE = new THREE.WebGLRenderTarget(1, 1, { depthBuffer: false }), FLIPPED = [THREE.BackSide, THREE.FrontSide, THREE.DoubleSide];

// Before the first use of a program three.js asks for the names of its inputs, and the answer comes only when the graphics card has gone through all it was sent before, such as the shapes of the whole city. So the question waits for a
// moment when little is under way: a mark is sent along at the end of a picture, and once the card has passed it, settle() asks for all programs that are translated.
const known = new WeakSet(), asked = new Set(); let mark = null, turns = 0;
const usable = p => known.has(p) || (p.isReady() && asked.add(p), false);
const sent = gl => { if (!mark) { mark = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush(); } };
function settle(gl) {
  if (!mark || !asked.size || gl.getSyncParameter(mark, gl.SYNC_STATUS) !== gl.SIGNALED && ++turns < 40) return; gl.deleteSync(mark); mark = null; turns = 0;
  const from = performance.now(); for (const p of asked) { asked.delete(p); if (p.program) { p.getUniforms(); p.getAttributes(); } known.add(p); if (performance.now() - from > 8) break; }
}
/** The same for what is drawn into a picture of its own, not on the screen: orders the programs for [thing, material] pairs, drawn as part of `scene`, and returns a function that says whether all are there. */
export function aside(renderer, camera, scene, pairs) {
  const was = renderer.getRenderTarget(), kept = pairs.map(([o]) => o.material); renderer.setRenderTarget(ASIDE);   // for the screen three.js would make another program
  try { for (const [o, m] of pairs) { o.material = m; renderer.compile({ traverseVisible() {}, traverse(f) { f(o); } }, camera, scene); } } finally { pairs.forEach(([o], i) => { o.material = kept[i]; }); renderer.setRenderTarget(was); }
  let left = pairs.flatMap(([, m]) => [...renderer.properties.get(m).programs?.values() || []]); return () => !(left = left.filter(p => !usable(p))).length;
}
/** Waits until what aside() has ordered is there, for work that is done only once. */
export async function there(renderer, all) { const gl = renderer.getContext(); while (!all()) { await new Promise(ok => setTimeout(ok, 30)); if (asked.size) { sent(gl); settle(gl); } } }
/** Something to draw that has only corners, for aside(). */
export const blank = () => new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)));

export class Ready {
  /** `instead` says which material may stand in for another until that one can be used. */
  constructor(renderer, camera, scene, instead = new Map()) { Object.assign(this, { renderer, camera, scene, instead }); this.known = new WeakMap(); this.open = new Set(); this.held = []; this.gone = 0; this.dark = []; this.casts = new Map(); this.dim = false; this.unseen = () => []; this.sent = new WeakSet(); this.room = this.queue = this.spent = 0; this.view = new THREE.Frustum(); this.mix = new THREE.Matrix4(); }
  /** How many programs are being made. */
  get waiting() { for (const r of this.open) this.look(r); return this.open.size + (this.spent > 12); }
  look(r) { if (!r.done && r.programs.every(usable)) { r.done = true; this.open.delete(r); } return r.done; }
  /** Can o be drawn with material m without waiting? The first time somebody asks, its program is ordered. */
  has(o, m) {
    let all = this.known.get(m); if (!all) this.known.set(m, all = []); const sort = (o.isInstancedMesh ? o.instanceColor ? 2 : 1 : 0) + (m.vertexColors && o.geometry.attributes.color?.itemSize === 4 ? 3 : 0);   // what three.js makes different programs for
    const r = all[sort] ||= this.time(() => this.order(o, m)); return !!r && (r.done || this.look(r));
  }
  /** Orders programs before there is anything to draw with them, one after the other: the longest take many seconds on Windows, and so they are made while the map still loads. */
  async early(list) { const o = blank(); for (const m of list) { await breath(); this.spent = 0; this.has(o, m); } }
  /** Writing out a program and handing it over takes some milliseconds too, so a picture orders only a few. */
  time(what) { if (this.spent > 12) return null; const from = performance.now(), r = what(); this.spent += performance.now() - from; return r; }
  order(o, m) {
    const { renderer } = this, own = () => [...renderer.properties.get(m).programs?.values() || []], had = new Set(own()), kept = o.material, r = { done: false, programs: [] };
    o.material = m; try { renderer.compile({ traverseVisible() {}, traverse(f) { f(o); } }, this.camera, this.scene); } finally { o.material = kept; }
    r.programs = own().filter(p => !had.has(p)); if (!r.programs.length) r.programs = own(); this.open.add(r); return r;
  }
  /** Can o throw its shadow without waiting? three.js draws shadow maps with a material of its own, and has a program for each of these differences. */
  throws(o, m) {
    const own = o.customDepthMaterial, side = m.shadowSide ?? FLIPPED[m.side], cut = m.alphaToCoverage ? .5 : m.alphaTest, k = side + (cut > 0 ? 3 : 0) + (o.isInstancedMesh ? o.instanceColor ? 12 : 6 : 0) + (o.geometry.attributes.normal ? 18 : 0); let all = this.casts.get(own); if (!all) this.casts.set(own, all = []);
    if (!all[k]) { const d = own || new THREE.MeshDepthMaterial(), { fog } = this.scene; d.side = side; d.alphaTest = cut; this.scene.fog = null; try { all[k] = this.time(() => ({ ready: aside(this.renderer, this.camera, this.scene, [[o, d]]), done: false })); } finally { this.scene.fog = fog; } }
    return !!all[k] && (all[k].done ||= all[k].ready());
  }
  /** The graphics card gets new shapes a few megabytes a picture. Is it this one's turn? What is not in sight gets nothing sent and needs no turn, unless it throws a shadow. */
  fits(o) {
    const g = o.geometry; if (this.sent.has(g) || o.frustumCulled && !o.castShadow && !this.view.intersectsObject(o)) return true;
    const lists = [g.index, ...Object.values(g.attributes)].map(a => a?.data || a).filter(a => a?.array && !this.sent.has(a)), size = lists.reduce((n, a) => n + a.array.byteLength, 0); if (size > this.room + (size > 2e5 ? 0 : 2e6) && this.room < ROOM) return false;
    this.room -= size; this.sent.add(g); for (const a of lists) this.sent.add(a); return true;
  }
  /** The simplest way out: the first of its stand-ins that is ready. */
  other(o, m) { while (m = this.instead.get(m)) if (this.has(o, m)) return m; return null; }
  /** Before each picture. `gone` counts what had to be left out, `queue` how much of that only waits for its turn. Some groups choose what to show while the places of all things are worked out, so that comes first, and only once. `shadows`: a shadow map is drawn with this picture; `dim` then says whether some things have to throw theirs later. `unseen` lists things that a shadow map may show even where the picture itself does not. */
  hold(shadows) {
    this.scene.updateMatrixWorld(); this.scene.matrixWorldAutoUpdate = false; this.gone = this.queue = 0; this.room = ROOM; this.spent = 0; settle(this.renderer.getContext()); this.view.setFromProjectionMatrix(this.mix.multiplyMatrices(this.camera.projectionMatrix, this.camera.matrixWorldInverse)); if (shadows) this.dim = false;
    const cast = o => { const m = o.material; if (m && o.castShadow && o.layers.mask && !(Array.isArray(m) ? o.geometry.groups.every(g => !m[g.materialIndex] || this.throws(o, m[g.materialIndex])) : this.throws(o, m))) { o.castShadow = false; this.dark.push(o); this.dim = true; } };
    if (shadows) for (const o of this.unseen()) if (o) cast(o);
    const visit = o => {
      if (!o.visible) return; const m = o.material;
      if (m && o.isMesh && o.layers.mask && !this.fits(o)) { this.held.push(o, m, o.layers.mask); o.layers.mask = 0; this.gone++; this.queue++; if (o.castShadow) this.dim = true; }
      else if (Array.isArray(m)) { let bad = 0; for (const g of o.geometry.groups) { const k = g.materialIndex; if (g.count && m[k] && !(bad >> k & 1) && !this.has(o, m[k])) bad |= 1 << k; } if (bad) { this.held.push(o, m, -1); o.material = m.map((n, k) => bad >> k & 1 ? this.other(o, n) : n); } }
      else if (m && m.visible && o.layers.mask && !this.has(o, m)) { const n = this.other(o, m); this.held.push(o, m, o.layers.mask); if (n) o.material = n; else { o.layers.mask = 0; this.gone++; } }
      if (shadows) cast(o);
      for (const c of o.children) visit(c);
    }; visit(this.scene);
  }
  /** And after it. */
  release() { const { held, dark } = this; if (asked.size) sent(this.renderer.getContext()); for (const o of dark) o.castShadow = true; dark.length = 0; this.scene.matrixWorldAutoUpdate = true; for (let i = 0; i < held.length; i += 3) { held[i].material = held[i + 1]; if (held[i + 2] >= 0) held[i].layers.mask = held[i + 2]; } held.length = 0; }
  /** Makes all that something needs ahead of time, whether it is in sight or not. */
  async prepare(o) { const list = []; this.spent = 0; o.traverse(o => { if (o.material) for (const m of [o.material].flat()) if (m) list.push([o, m]); }); for (const [o, m] of list) while (!this.has(o, m)) { await new Promise(ok => setTimeout(ok, 50)); this.spent = 0; } }
}
