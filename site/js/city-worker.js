// Builds the shapes of one square of the city away from the main thread.
import earcut from '../vendor/earcut.js';

function ring(a, from) {
  const out = []; let x = 0, y = 0;
  for (let i = from; i < a.length; i += 2) { x += a[i]; y += a[i + 1]; out.push(x / 10, y / 10); }
  return out;
}
const area = r => { let s = 0; for (let i = 0, n = r.length; i < n; i += 2) s += r[i] * r[(i + 3) % n] - r[(i + 2) % n] * r[i + 1]; return s / 2; };

function buildings(list, ox, oy) {
  const P = [], S = [], I = [];
  list.forEach((b, k) => {
    const h = b[0] / 10, low = (b[1] || 0) / 10, r = ring(b, 2), n = r.length / 2; if (n < 3 || h < 1) return;
    if (area(r) < 0) { for (let i = 0, j = n - 1; i < j; i++, j--) for (const o of [0, 1]) { const t = r[i * 2 + o]; r[i * 2 + o] = r[j * 2 + o]; r[j * 2 + o] = t; } }
    const q = P.length / 3, tone = 205 + (Math.abs(Math.round(r[0] * 7 + r[1] * 13)) % 9) * 5;
    for (let i = 0; i < n; i++) {
      const x = r[i * 2] - ox, z = -(r[i * 2 + 1] - oy);
      P.push(x, low, z, x, h, z); S.push(tone * .72, tone);
      const a = q + i * 2, c = q + ((i + 1) % n) * 2; I.push(a, c, a + 1, a + 1, c, c + 1);
    }
    for (const t of earcut(r)) I.push(q + t * 2 + 1);
  });
  return { position: new Float32Array(P), shade: new Uint8Array(S), index: new Uint32Array(I) };
}

/** The packed buildings of tools/metro/buildings.py, which describes the format. Positions are from the square's corner. */
function packed(cell) {
  const [boxes, shapes] = (cell || ['', '']).map(s => new DataView(Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer)), list = [];
  const n = boxes.byteLength / 8, P = new Float32Array(n * 24), S = new Uint8Array(n * 8), I = new Uint32Array(n * 30);
  for (let k = 0; k < n; k++) {
    const o = k * 8, x = boxes.getUint16(o, true) / 65535 * 2000, y = boxes.getUint16(o + 2, true) / 65535 * 2000, w = boxes.getUint8(o + 4) * .2, d = boxes.getUint8(o + 5) * .2;
    const turn = boxes.getUint8(o + 6) * Math.PI / 256, h = boxes.getUint8(o + 7) * .25, c = Math.cos(turn), s = Math.sin(turn), q = k * 8, tone = 205 + (x * 7 + y * 13 | 0) % 9 * 5;
    for (let i = 0; i < 4; i++) {
      const u = i === 0 || i === 3 ? -w : w, v = i < 2 ? -d : d, px = x + u * c - v * s, pz = -(y + u * s + v * c);
      P.set([px, 0, pz, px, h, pz], (q + i * 2) * 3); S[q + i * 2] = tone * .72; S[q + i * 2 + 1] = tone;
      const a = q + i * 2, b = q + (i + 1) % 4 * 2; I.set([a, b, a + 1, a + 1, b, b + 1], k * 30 + i * 6);
    }
    I.set([q + 1, q + 3, q + 5, q + 1, q + 5, q + 7], k * 30 + 24);
  }
  for (let o = 0; o < shapes.byteLength;) {
    const h = shapes.getUint16(o, true), n = shapes.getUint16(o + 2, true), b = [h, 0]; let x = 0, y = 0; o += 4;
    for (let i = 0; i < n; i++, o += 4) { const px = shapes.getInt16(o, true) * 2.5 + 10000, py = shapes.getInt16(o + 2, true) * 2.5 + 10000; b.push(px - x, py - y); x = px; y = py; }
    list.push(b);
  }
  const g = buildings(list, 0, 0), join = (A, B) => { const all = new A.constructor(A.length + B.length); all.set(A); all.set(B, A.length); return all; };
  for (let i = 0; i < g.index.length; i++) g.index[i] += n * 8;
  return { position: join(P, g.position), shade: join(S, g.shade), index: join(I, g.index) };
}

/** Ready-made 3D shapes: landmark towers and bridges, joined into one. */
function models(list) {
  const P = [], S = [], I = [];
  for (const { x, y, v, i } of list) {
    const q = P.length / 3; for (let k = 0; k < v.length; k += 3) { P.push((x + v[k]) / 10, v[k + 2] / 10, -(y + v[k + 1]) / 10); S.push(v[k + 2] < 50 ? 190 : 236); }
    for (const t of i) I.push(q + t);
  }
  return { position: new Float32Array(P), shade: new Uint8Array(S), index: new Uint32Array(I) };
}

function polygons(list) {
  const P = [], I = [];
  for (const poly of list) {
    const flat = [], holes = [];
    poly.forEach((r, i) => { if (i) holes.push(flat.length / 2); for (const v of ring(r, 0)) flat.push(v); });
    const q = P.length / 3;
    for (let i = 0; i < flat.length; i += 2) P.push(flat[i], 0, -flat[i + 1]);
    for (const t of earcut(flat, holes)) I.push(q + t);
  }
  return { position: new Float32Array(P), index: new Uint32Array(I) };
}

// Each building file holds a block of 3 x 3 squares, 6 x 6 or 12 x 12; keep the last few so neighbours load at once.
const packs = new Map();
function load(url) {
  let p = packs.get(url); packs.delete(url);
  if (!p) { p = fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }); p.catch(() => packs.delete(url)); }
  packs.set(url, p); if (packs.size > 12) packs.delete(packs.keys().next().value);
  return p;
}

onmessage = async ({ data: { id, kind, url, cell, ox = 0, oy = 0 } }) => {
  try {
    const file = await load(url), raw = cell ? file[cell] : file;
    const out = kind === 'base' ? { land: polygons(raw.land), parks: polygons(raw.parks) } : kind === 'models' ? models(raw) : kind === 'packed' ? packed(raw) : buildings(raw, ox, oy);
    const move = []; for (const g of kind === 'base' ? Object.values(out) : [out]) for (const v of Object.values(g)) move.push(v.buffer);
    postMessage({ id, out }, move);
  } catch (e) { postMessage({ id, error: String(e) }); }
};
