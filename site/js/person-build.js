// Unpacks the people of the streets for person-shapes.js: their shapes, the picture of their seams, folds and faces, and all their poses. Runs in maker-worker.js, because it leaves more than 100 MB of short-lived lists behind.
import { poses } from './person-poses.js';
import { unzip } from './shapes.js';

/** Reads person-shapes.json (see pack() in build.py): shapes by name, each with near, middle or far. */
async function read(base) {
  const d = await (await fetch(base + 'person-shapes.json')).json(), all = await unzip(d.data), rows = []; let from = 0; for (const n of d.streams) { rows.push(all.subarray(from, from + n)); from += n; } const at = new Int32Array(rows.length);
  const one = i => rows[i][at[i]++], two = i => rows[i][at[i]++] | rows[i + 1][at[i + 1]++] << 8, step = i => { const z = two(i); return z >> 1 ^ -(z & 1); };
  const shape = ([n, m], pictured) => {
    const P = new Int32Array(n * 3), U = new Int32Array(n * 2), bone = new Uint8Array(n * 4), same = new Uint16Array(n), index = new Uint16Array(m * 3), over = new Map(), across = new Map(), key = (a, b) => a < b ? a * 65536 + b : b * 65536 + a; let top = -1;
    for (let t = 0; t < m; t++) {
      const old = top, f = [0, 0, 0]; for (let k = 0; k < 3; k++) { const v = top + 1 - two(15); f[k] = index[t * 3 + k] = v; if (v > top) top = v; }
      for (let k = 0; k < 3; k++) {
        const v = f[k]; if (v <= old) continue; const known = [f[(k + 1) % 3], f[(k + 2) % 3]].filter(q => q < v), a = known[0] ?? Math.max(v - 1, 0), b = known[1] ?? a, s = same[v] = v - two(0);
        if (s === v) { const o = over.get(key(same[a], same[b])); for (let c = 0; c < 3; c++) P[v * 3 + c] = step(2 + c * 2) + (o !== undefined ? P[a * 3 + c] + P[b * 3 + c] - P[o * 3 + c] : v ? P[a * 3 + c] + P[b * 3 + c] >> 1 : 0); bone[v * 4] = one(12); const q = one(13); bone[v * 4 + 1] = q >> 3; bone[v * 4 + 3] = q & 7; bone[v * 4 + 2] = 132 + one(14) * 8; }
        else { P.copyWithin(v * 3, s * 3, s * 3 + 3); bone.copyWithin(v * 4, s * 4, s * 4 + 4); } const o = across.get(key(a, b)); for (let c = 0; c < 2; c++) U[v * 2 + c] = step(8 + c * 2) + (o !== undefined ? U[a * 2 + c] + U[b * 2 + c] - U[o * 2 + c] : v ? U[a * 2 + c] + U[b * 2 + c] >> 1 : 0);
      }
      for (let k = 0; k < 3; k++) { const a = f[k], b = f[(k + 1) % 3], c = f[(k + 2) % 3]; over.set(key(same[a], same[b]), same[c]); across.set(key(a, b), c); }
    }
    const position = new Float32Array(n * 3), paint = new Float32Array(n * 2), scale = pictured ? [.5 / 1024, .5 / d.high] : [2 / 254, .5]; for (let i = 0; i < n * 3; i++) position[i] = P[i] / 1000; for (let i = 0; i < n * 2; i++) paint[i] = U[i] * scale[i & 1]; return { position, paint, bone, index, normal: smooth(position, index) };
  }, out = { rigs: d.rigs, high: d.high, outfits: {}, heads: {}, far: {} };
  for (const kind of ['outfits', 'heads', 'far']) for (const [name, e] of Object.entries(d[kind])) { const o = out[kind][name] = { rig: e.rig }; for (const size of ['near', 'middle', 'far']) if (e[size]) o[size] = shape(e[size], size === 'near'); } return out;
}
/** Which way the surface looks at each corner; corners at the same place count as one. */
export function smooth(P, I) {
  const N = new Float32Array(P.length), one = new Map(), at = new Uint16Array(P.length / 3); for (let i = 0; i < at.length; i++) { const k = P[i * 3].toFixed(3) + P[i * 3 + 1].toFixed(3) + P[i * 3 + 2].toFixed(3); if (!one.has(k)) one.set(k, i); at[i] = one.get(k); }
  for (let t = 0; t < I.length; t += 3) { const [a, b, c] = [I[t] * 3, I[t + 1] * 3, I[t + 2] * 3], ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], n = [uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx], l = Math.sqrt(Math.hypot(...n)) || 1; for (const i of [I[t], I[t + 1], I[t + 2]]) for (let k = 0; k < 3; k++) N[at[i] * 3 + k] += n[k] / l; }
  for (let i = 0; i < at.length; i++) { const o = at[i] * 3, l = Math.hypot(N[o], N[o + 1], N[o + 2]) || 1; if (at[i] === i) for (let k = 0; k < 3; k++) N[o + k] /= l; else for (let k = 0; k < 3; k++) N[i * 3 + k] = N[o + k]; } return N;
}
/** The two grey pictures as one of two channels: how light, and which colour. */
async function pictured(base) {
  const [light, dye] = await Promise.all(['person-light.webp', 'person-dyes.webp'].map(async f => { const image = await createImageBitmap(await (await fetch(base + f)).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), g = new OffscreenCanvas(image.width, image.height).getContext('2d', { willReadFrequently: true }), { width, height } = image; g.drawImage(image, 0, 0); image.close(); return g.getImageData(0, 0, width, height); }));
  const { width, height } = light, data = new Uint8Array(width * height * 2); for (let i = 0; i < width * height; i++) { data[i * 2] = light.data[i * 4]; data[i * 2 + 1] = dye.data[i * 4]; } return { data, width, height };
}
/** @param base the full address of site/data/ */
export async function people(base) { const shapes = await read(base), picture = await pictured(base); return { shapes, picture, poses: poses(shapes.rigs) }; }
