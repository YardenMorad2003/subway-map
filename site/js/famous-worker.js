// Draws famous buildings away from the main thread: loads the module of one, lets it build its model (famous-kit.js) and hands the lists for the graphics card back.
import { figure } from './famous-figures.js';
import { Model } from './famous-kit.js';

let carved = null; const done = new Map();
/** The carved figures a building asks for, in the level it needs; 'lion/1' is always the plain one. */
async function figures(base, names, fine) {
  carved ||= fetch(base + 'figures.json').then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).catch(() => { carved = null; return {}; }); const all = await carved, out = {};
  for (const n of names) if (all[n.replace('/1', '')]) { const level = fine > 1 && !n.endsWith('/1') ? 0 : 1, f = n.replace('/1', ''), key = f + level; if (!done.has(key)) done.set(key, figure(all[f], level)); const got = await done.get(key); out[n] = [got, got]; } return out;
}
/** The ornament (tools/famous/ornament.py): slopes across and up, openness to the sky, in red, green and blue. */
async function ornament(url, small) {
  const r = await fetch(url); if (!r.ok) throw new Error('HTTP ' + r.status); const image = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), n = small ? image.width / 2 : image.width, c = new OffscreenCanvas(n, n * 3), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(image, 0, 0, n, n * 3); image.close(); const p = g.getImageData(0, 0, n, n * 3).data, out = new Uint8Array(n * n * 4), k = n * n * 4;
  for (let i = 0; i < k; i += 4) { out[i] = p[i]; out[i + 1] = p[k + i]; out[i + 2] = p[k * 2 + i]; out[i + 3] = 255; } return { data: out, side: n };
}
onmessage = async ({ data: { id, kind, base, small, place, fine } }) => {
  try {
    let out; if (kind === 'ornament') out = await ornament(base + 'ornament.webp', small);
    else { const m = await import(`./famous-${place.file}.js`), model = new Model(place.turn, fine, await figures(base, m.FIGURES?.[place.draw] || [], fine)); m[place.draw](model, place); out = model.done(); }
    postMessage({ id, out }, Object.values(out).filter(v => v.buffer).map(v => v.buffer));
  } catch (e) { postMessage({ id, error: String(e?.stack || e) }); }
};
