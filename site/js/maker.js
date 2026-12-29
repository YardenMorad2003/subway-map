// Has shapes built away from the page. Growing trees, people or a lamp from a few numbers leaves hundreds of megabytes of short-lived lists behind, which on a phone is more than the page can spare;
// in a helper that ends soon after its last piece of work they go away with it. What can be built is listed in maker-worker.js.
import * as THREE from 'three';
import { Helper } from './helper.js';
import { once } from './bytes.js';

const jobs = new Map(); let next = 0;
const helper = new Helper(new URL('./maker-worker.js', import.meta.url), 1500, ({ data: [id, out, error] }) => { const j = jobs.get(id); jobs.delete(id); error ? j.no(new Error(error)) : j.ok(out); });
/** What the builder `what` returns for these arguments. One is built after the other, in the order asked. */
export const made = (what, ...how) => new Promise((ok, no) => { jobs.set(next, { ok, no }); helper.send([next++, what, ...how]); });
/** three.js asks for one, and by then the lists to work it out from are gone. Good for things that are drawn in many places at once, and so never left out. */
export const AROUND = new THREE.Sphere(new THREE.Vector3(), 400);
/** Lists of lists.js as a geometry. The page forgets them once the graphics card has them. A second geometry from the same lists shares them (`own`), because by then they may be gone here. */
export function geometry(s, g = new THREE.BufferGeometry()) {
  for (const [name, v] of Object.entries(s)) if (v?.itemSize) { const a = v.own ||= once(new THREE.BufferAttribute(v.array, v.itemSize, v.normalized)); if (name === 'index') g.setIndex(a); else g.setAttribute(name, a); } g.boundingSphere = AROUND; return g;
}
