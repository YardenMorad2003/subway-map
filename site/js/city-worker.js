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

// Each building file holds a 3 x 3 block of squares; keep the last few so neighbours load at once.
const packs = new Map();
function load(url) {
  let p = packs.get(url); packs.delete(url);
  if (!p) { p = fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }); p.catch(() => packs.delete(url)); }
  packs.set(url, p); if (packs.size > 5) packs.delete(packs.keys().next().value);
  return p;
}

onmessage = async ({ data: { id, kind, url, cell, ox = 0, oy = 0 } }) => {
  try {
    const file = await load(url), raw = cell ? file[cell] : file;
    const out = kind === 'base' ? { land: polygons(raw.land), parks: polygons(raw.parks) } : kind === 'models' ? models(raw) : buildings(raw, ox, oy);
    const move = []; for (const g of kind === 'base' ? Object.values(out) : [out]) for (const v of Object.values(g)) move.push(v.buffer);
    postMessage({ id, out }, move);
  } catch (e) { postMessage({ id, error: String(e) }); }
};
