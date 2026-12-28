// Cuts the aerial photos into the small pieces the map asks for, away from the main thread.
import { KX, KY, LAT0, LON0 } from './network.js';
const SIDE = 512, sheets = new Map();

/** A whole sheet from our own files, kept for a while because neighbouring pieces come from the same one. */
function sheet(url) {
  let s = sheets.get(url); sheets.delete(url);
  if (!s) { s = fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.blob(); }).then(b => createImageBitmap(b, { premultiplyAlpha: 'none' })); s.catch(() => sheets.delete(url)); }
  sheets.set(url, s); while (sheets.size > 3) { const [old, b] = sheets.entries().next().value; sheets.delete(old); b.then(b => setTimeout(() => b.close(), 4000), () => {}); } return s;
}
/** Outside the city's own photos: federal ones, in web map tiles. The same touch of colour as in tools/photo/bake.py. */
const TILES = 'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile';
const col = (x, z) => (x / KX + LON0 + 180) / 360 * 2 ** z, row = (y, z) => (1 - Math.asinh(Math.tan((y / KY + LAT0) * Math.PI / 180)) / Math.PI) / 2 * 2 ** z;
const CURVE = Uint8Array.from({ length: 256 }, (_, i) => 255 * (i / 255) ** .92);
async function mosaic(from, west, north, size, z) {
  const a = col(west, z), b = col(west + size, z), c = row(north, z), d = row(north - size, z), canvas = new OffscreenCanvas(SIDE, SIDE), g = canvas.getContext('2d', { willReadFrequently: true }), jobs = [];
  for (let i = Math.floor(a); i < b; i++) for (let j = Math.floor(c); j < d; j++) jobs.push(fetch(`${from}/${z}/${j}/${i}`, { referrerPolicy: 'no-referrer' }).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.blob(); }).then(createImageBitmap).then(t => {
    const kx = SIDE / (b - a), ky = SIDE / (d - c); g.drawImage(t, (i - a) * kx, (j - c) * ky, kx + .6, ky + .6); t.close(); }));
  await Promise.all(jobs); return canvas;
}
async function outside([west, north, size, z], gain = [1, 1, 1]) {
  const canvas = await mosaic(TILES, west, north, size, z), g = canvas.getContext('2d'), im = g.getImageData(0, 0, SIDE, SIDE), v = im.data;
  for (let k = 0; k < v.length; k += 4) { const R = CURVE[v[k]], G = CURVE[v[k + 1]], B = CURVE[v[k + 2]], L = .3 * R + .59 * G + .11 * B; v[k] = (L + (R - L) * 1.22) * 1.02 * gain[0]; v[k + 1] = (L + (G - L) * 1.22) * gain[1]; v[k + 2] = (L + (B - L) * 1.22) * .95 * gain[2]; }
  g.putImageData(im, 0, 0); return canvas.transferToImageBitmap();
}

/** Close up in the city: the city's own tiles are sharper than our files. Take only their fine detail, so the light and the summer trees stay as they are in ours. */
const FINE = 'https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/NYC_Orthos_2024/MapServer/tile';
async function sharper([west, north, size, z], url, sx, sy, side) {
  const [ours, fine] = await Promise.all([sheet(url), mosaic(FINE, west, north, size, z)]), small = new OffscreenCanvas(side, side), s = small.getContext('2d'), soft = new OffscreenCanvas(SIDE, SIDE), g = soft.getContext('2d', { willReadFrequently: true }), f = fine.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, SIDE, SIDE);
  s.imageSmoothingQuality = 'high'; s.drawImage(fine, 0, 0, side, side); g.drawImage(small, 0, 0, SIDE, SIDE); const b = g.getImageData(0, 0, SIDE, SIDE).data;
  g.drawImage(ours, sx, sy, side, side, 0, 0, SIDE, SIDE); const im = g.getImageData(0, 0, SIDE, SIDE), v = im.data, a = f.data;
  for (let k = 0; k < v.length; k += 4) { const A = .3 * a[k] + .59 * a[k + 1] + .11 * a[k + 2], B = .3 * b[k] + .59 * b[k + 1] + .11 * b[k + 2], r = Math.max(.45, Math.min(1.9, (A + 9) / (B + 9))), e = 1 + (r - 1) * .85; for (let c = 0; c < 3; c++) v[k + c] = v[k + c] * e + (a[k + c] - A - b[k + c] + B) * .7; }
  g.putImageData(im, 0, 0); return soft.transferToImageBitmap();
}

onmessage = async ({ data: { id, url, sx, sy, side, live, gain } }) => {
  try {
    let piece; if (live && url) piece = await sharper(live, url, sx, sy, side); else if (live) piece = await outside(live, gain);
    else { const s = await sheet(url); piece = sx === undefined ? await createImageBitmap(s, sy ? { resizeWidth: sy, resizeHeight: sy, resizeQuality: 'high' } : {}) : await createImageBitmap(s, sx, sy, SIDE, SIDE); }
    postMessage({ id, piece }, [piece]);
  } catch (e) { postMessage({ id, error: String(e), live: !!live }); }
};
