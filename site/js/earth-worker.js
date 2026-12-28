// Cuts the aerial photos into the small pieces the map asks for, away from the main thread.
import { KX, KY, LAT0, LON0 } from './network.js';
import { pack } from './etc.js';
import { free } from './bytes.js';
const SIDE = 512, COPIES = 8, files = new Map(), queue = []; let open = null, busy = false;

/** A file as it comes over the network, still packed. The last few are kept, because neighbouring pieces come from the same sheet. */
function file(url) {
  let f = files.get(url); files.delete(url); if (!f) { f = fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.blob(); }); f.catch(() => files.delete(url)); }
  files.set(url, f); if (files.size > 12) files.delete(files.keys().next().value); return f;
}
/** A sheet of our own photos, unpacked. Only one is open at a time: it takes 16 MB, and phones end a page that takes too much. */
async function sheet(url) {
  if (open?.url === url) return open.image; open?.image.close(); open = null;
  open = { url, image: await createImageBitmap(await file(url), { premultiplyAlpha: 'none' }) }; return open.image;
}
/** Outside the city's own photos: federal ones, in web map tiles. The same touch of colour as in tools/photo/bake.py. */
const TILES = 'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile';
const col = (x, z) => (x / KX + LON0 + 180) / 360 * 2 ** z, row = (y, z) => (1 - Math.asinh(Math.tan((y / KY + LAT0) * Math.PI / 180)) / Math.PI) / 2 * 2 ** z;
const CURVE = Uint8Array.from({ length: 256 }, (_, i) => 255 * (i / 255) ** .92);
/** The web map tiles for a piece, still packed, each with where it goes in the piece. */
function tiles(from, [west, north, size, z]) {
  const a = col(west, z), b = col(west + size, z), c = row(north, z), d = row(north - size, z), kx = SIDE / (b - a), ky = SIDE / (d - c), jobs = [];
  for (let i = Math.floor(a); i < b; i++) for (let j = Math.floor(c); j < d; j++) jobs.push(fetch(`${from}/${z}/${j}/${i}`, { referrerPolicy: 'no-referrer' }).then(async r => { if (!r.ok) throw new Error('HTTP ' + r.status); return [await r.blob(), (i - a) * kx, (j - c) * ky, kx + .6, ky + .6]; }));
  return Promise.all(jobs);
}
// The same few drawing boards serve every piece; a new one each time would pile up until the browser clears them away.
const board = side => new OffscreenCanvas(side, side).getContext('2d', { willReadFrequently: true }), one = board(SIDE), two = board(SIDE), half = board(SIDE / 2); half.imageSmoothingQuality = 'high';
async function mosaic(list) { for (const [blob, ...at] of list) { const t = await createImageBitmap(blob); one.drawImage(t, ...at); t.close(); } return one.getImageData(0, 0, SIDE, SIDE); }
async function outside(list, gain = [1, 1, 1]) {
  const im = await mosaic(list), v = im.data;
  for (let k = 0; k < v.length; k += 4) { const R = CURVE[v[k]], G = CURVE[v[k + 1]], B = CURVE[v[k + 2]], L = .3 * R + .59 * G + .11 * B; v[k] = (L + (R - L) * 1.22) * 1.02 * gain[0]; v[k + 1] = (L + (G - L) * 1.22) * gain[1]; v[k + 2] = (L + (B - L) * 1.22) * .95 * gain[2]; }
  return im;
}

/** Close up in the city: the city's own tiles are sharper than our files. Take only their fine detail, so the light and the summer trees stay as they are in ours. */
const FINE = 'https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/NYC_Orthos_2024/MapServer/tile';
async function sharper(list, url, sx, sy, side) {
  const a = (await mosaic(list)).data; half.drawImage(one.canvas, 0, 0, side, side); two.drawImage(half.canvas, 0, 0, side, side, 0, 0, SIDE, SIDE); const b = two.getImageData(0, 0, SIDE, SIDE).data;
  two.drawImage(await sheet(url), sx, sy, side, side, 0, 0, SIDE, SIDE); const im = two.getImageData(0, 0, SIDE, SIDE), v = im.data;
  for (let k = 0; k < v.length; k += 4) { const A = .3 * a[k] + .59 * a[k + 1] + .11 * a[k + 2], B = .3 * b[k] + .59 * b[k + 1] + .11 * b[k + 2], r = Math.max(.45, Math.min(1.9, (A + 9) / (B + 9))), e = 1 + (r - 1) * .85; for (let c = 0; c < 3; c++) v[k + c] = v[k + c] * e + (a[k + c] - A - b[k + c] + B) * .7; }
  free(a); free(b); return im;
}

/** A piece of an open picture, packed for a phone's graphics card. */
const cut = (image, x, y) => { two.drawImage(image, x, y, SIDE, SIDE, 0, 0, SIDE, SIDE); const v = two.getImageData(0, 0, SIDE, SIDE).data, out = pack(v, SIDE, COPIES); free(v); return out; };

/** Unpack the pieces one after another, those from the open sheet first. */
async function work() {
  if (busy) return; busy = true;
  while (queue.length) {
    const [{ id, url, sx, sy, side, live, gain, list, tight }] = queue.splice(Math.max(0, queue.findIndex(j => j.url && j.url === open?.url)), 1);
    try {
      let piece; if (live) { const im = url ? await sharper(list, url, sx, sy, side) : await outside(list, gain); piece = tight ? pack(im.data, SIDE, COPIES) : await createImageBitmap(im); free(im.data); }
      else if (sx === undefined) { const image = await createImageBitmap(await file(url)); files.delete(url); piece = image; if (tight) { piece = { width: image.width, parts: [] }; for (let y = 0; y < image.width; y += SIDE) for (let x = 0; x < image.width; x += SIDE) piece.parts.push(cut(image, x, y)); image.close(); } }
      else piece = tight ? cut(await sheet(url), sx, sy) : await createImageBitmap(await sheet(url), sx, sy, SIDE, SIDE);
      postMessage({ id, piece }, piece.parts?.map(v => v.buffer) || [piece.buffer || piece]);
    } catch (e) { postMessage({ id, error: String(e), live: !!live }); }
  }
  open?.image.close(); open = null; busy = false;
}
onmessage = async ({ data: j }) => {
  try { [j.list] = await Promise.all([j.live && tiles(j.url ? FINE : TILES, j.live), j.url && file(j.url)]); } catch (e) { return postMessage({ id: j.id, error: String(e), live: !!j.live }); }
  queue.push(j); work();
};
