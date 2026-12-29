// Cuts the land and the parks into triangles. The land around the city has an outline with thousands of lakes in it, which takes three seconds: for such ones tools/metro/cut.mjs did the work and wrote the triangles into wide-cut.json.
import earcut from '../vendor/earcut.js';

/** A line written in steps of 10 cm, in metres. */
export function ring(a, from = 0) { const out = []; let x = 0, y = 0; for (let i = from; i < a.length; i += 2) { x += a[i]; y += a[i + 1]; out.push(x / 10, y / 10); } return out; }
/** All corners of an outline and its holes, and where the holes begin. */
const outline = poly => { const flat = [], holes = []; poly.forEach((r, i) => { if (i) holes.push(flat.length / 2); for (const v of ring(r)) flat.push(v); }); return [flat, holes]; };
/** Tells whether triangles were made for these very corners. */
const sum = flat => { let n = flat.length; for (const v of flat) n = Math.imul(n, 31) + Math.round(v * 10) | 0; return n; };

/** The triangles of outlines with more than `many` holes, for polygons(): by the sum of their corners, the steps from corner to corner in one byte for every 7 bits, the first, second and third corners each in a list of their own. */
export function prepared(list, many) {
  const out = {}; for (const poly of list) {
    if (poly.length <= many) continue; const [flat, holes] = outline(poly), cut = earcut(flat, holes), b = [];
    for (let k = 0; k < 3; k++) for (let i = k, was = 0; i < cut.length; i += 3) { let v = cut[i] - (k ? cut[i - 1] : was); was = cut[i]; v = v < 0 ? -v * 2 - 1 : v * 2; while (v > 127) { b.push(v & 127 | 128); v >>= 7; } b.push(v); }
    out[sum(flat)] = Uint8Array.from(b);
  } return out;
}
function read(b) {
  let n = 0; for (const v of b) if (v < 128) n++; const out = new Uint32Array(n); let at = 0;
  for (let k = 0; k < 3; k++) for (let i = k, was = 0; i < n; i += 3) { let v = 0, s = 0, c; do { c = b[at++]; v |= (c & 127) << s; s += 7; } while (c > 127); out[i] = was = (k ? out[i - 1] : was) + (v & 1 ? -(v + 1) / 2 : v / 2); } return out;
}
/** Flat shapes for these outlines, each a list of an outer line and its holes. `cut`: what prepared() made of them, if anything. */
export function polygons(list, cut = null) {
  const P = [], I = [];
  for (const poly of list) {
    const [flat, holes] = outline(poly), q = P.length / 3, own = cut && holes.length > 100 && cut[sum(flat)]; for (let i = 0; i < flat.length; i += 2) P.push(flat[i], 0, -flat[i + 1]);
    for (const t of own ? read(own) : earcut(flat, holes)) I.push(q + t);
  }
  return { position: new Float32Array(P), index: new Uint32Array(I) };
}
