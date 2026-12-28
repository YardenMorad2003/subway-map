// Cuts the aerial photos into the small pieces the map asks for, away from the main thread.
import { KX, KY, LAT0, LON0 } from './network.js';
import { pack as etc } from './etc.js';
import { pack as bc1 } from './bc1.js';
import { free } from './bytes.js';
const SIDE = 512, COPIES = 8, files = new Map(), queue = [], PACK = { etc, bc1 }; let open = null, busy = false;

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
/** One of them, still packed; null where there is none. The last ones are kept, because pieces side by side share tiles: up to 15 MB on computers, 1 MB on phones. */
const kept = new Map(); let most = 900;
function tile(url) {
  let t = kept.get(url); if (t) { kept.delete(url); kept.set(url, t); return t; } t = fetch(url, { referrerPolicy: 'no-referrer', signal: AbortSignal.timeout?.(15000) }).then(r => { if (r.status === 404) return null; if (!r.ok || /json|text/.test(r.headers.get('content-type'))) throw new Error('HTTP ' + r.status); return r.blob(); });
  t.catch(() => kept.delete(url)); kept.set(url, t); if (kept.size > most) kept.delete(kept.keys().next().value); return t;
}
/** The web map tiles for a piece, each with where it goes in the piece. `some`: where there is none, leave it out. */
function tiles(from, [west, north, size, z], some) {
  const a = col(west, z), b = col(west + size, z), c = row(north, z), d = row(north - size, z), kx = SIDE / (b - a), ky = SIDE / (d - c), jobs = [];
  for (let i = Math.floor(a); i < b; i++) for (let j = Math.floor(c); j < d; j++) jobs.push(tile(`${from}/${z}/${j}/${i}`).then(blob => { if (blob) return [blob, (i - a) * kx, (j - c) * ky, kx + .6, ky + .6]; if (some) return null; throw new Error('HTTP 404'); }));
  return Promise.all(jobs);
}
// The same few drawing boards serve every piece; a new one each time would pile up until the browser clears them away.
const board = side => new OffscreenCanvas(side, side).getContext('2d', { willReadFrequently: true }), one = board(SIDE), two = board(SIDE), half = board(SIDE / 2); half.imageSmoothingQuality = 'high';
async function mosaic(list) { if (list.includes(null)) one.clearRect(0, 0, SIDE, SIDE); for (const [blob, ...at] of list.filter(Boolean)) { const t = await createImageBitmap(blob); one.drawImage(t, ...at); t.close(); } return one.getImageData(0, 0, SIDE, SIDE); }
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

/** On computers: the city's photo of 2016 as it is. Of all years it has the softest shade and the straightest houses, and the trees have leaves in most of the city. Its shade is lifted, most where ours is lighter, and loses its blue, white roofs keep their detail,
 *  and where our own photo shows green, the green comes from there. Every pixel is changed by itself, so pieces fit together. Where the city has no photo, ours shows. */
const CITY = year => `https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/NYC_Orthos_${year}/MapServer/tile`;
/** Around the city: the states' own photos, taken in winter and spring; their green comes from the federal one. With each its tone, as best() takes it. */
const ALBANY = year => `https://orthos.its.ny.gov/arcgis/rest/services/wms/${year}/MapServer/tile`;
const STATES = { nj20: ['https://maps.nj.gov/arcgis/rest/services/Basemap/Orthos_Natural_2020_NJ_WM/MapServer/tile', [1.08, 1.05, 1.10, .95, 130]], ny21: [ALBANY(2021), [1, 1.03, 1.04, .95, 130]], ny23: [ALBANY(2023), [1.02, 1.05, 1.05, .95, 130]] };
const part = async (url, sx, sy, side) => { two.drawImage(await sheet(url), sx, sy, side, side, 0, 0, SIDE, SIDE); return two.getImageData(0, 0, SIDE, SIDE).data; };
const LIFT = Float32Array.from({ length: 280 }, (_, l) => l < 124 ? l + 62 * (1 - l / 124) ** 2 : l > 190 ? 190 + (l - 190) * .80 : l), ramp = (a, b, x) => { x = x < a ? 0 : x > b ? 1 : (x - a) / (b - a); return x * x * (3 - 2 * x); };
async function best(list, ours, over, tone = [1.054, 1.061, .99, .85, 120]) {
  const im = await mosaic(list), v = im.data;
  for (let k = 0; k < v.length; k += 4) {
    const r = ours[k], g = ours[k + 1], b = ours[k + 2]; if (v[k + 3] < 128 || v[k] + v[k + 1] + v[k + 2] > 762) { v[k] = r; v[k + 1] = g; v[k + 2] = b; v[k + 3] = 255; continue; }
    const R = v[k] * tone[0], G = v[k + 1] * tone[1], B = v[k + 2] * tone[2], L = .3 * R + .59 * G + .11 * B, M = .3 * r + .59 * g + .11 * b; let to = LIFT[L | 0]; if (to < 100 && M > to) to += (M - to) * ramp(10, 70, M - to) * .5 * (1 - ramp(70, 100, to)); const keep = L < tone[4] ? 1 - tone[3] * (1 - L / tone[4]) : 1; let x = to + (R - L) * keep, y = to + (G - L) * keep, z = to + (B - L) * (B > L ? keep * keep : keep);
    let e = Math.max(x, z, 1) * 1.015; if (y > e) y = e + (y - e) * ramp(1.05, 1.16, y / e); e = Math.min(y, z); if (e > x) x = e - (e - x) * ramp(1.12, 1.35, e / Math.max(x, 1));   // asphalt has a breath of green or teal in this photo, plants have more of it
    const leaf = ramp(1.06, 1.14, g / Math.max(r, b * 1.04, 1)) * (1 - ramp(130, 180, L)) * .75; if (leaf > 0) { e = to / Math.max(M, 12); x += (r * e - x) * leaf; y += (g * e - y) * leaf; z += (b * e - z) * leaf; }
    v[k] = x; v[k + 1] = y; v[k + 2] = z;
  }
  free(ours); if (!over?.length) return im;
  const done = new ImageData(new Uint8ClampedArray(v), SIDE); free(v);
  for (const { year, list, shapes } of over) {
    const im = await mosaic(list), w = im.data, [a, b, c, d, e, f] = TONE[year]; for (let k = 0; k < w.length; k += 4) {
      const R = w[k] * a + b, G = w[k + 1] * c + d, B = w[k + 2] * e + f, L = Math.max(0, .3 * R + .59 * G + .11 * B), to = LIFT[L | 0], keep = L < 110 ? 1 - .8 * (1 - L / 110) : 1; w[k] = to + (R - L) * keep; w[k + 1] = to + (G - L) * keep; w[k + 2] = to + (B - L) * keep;
    }
    two.putImageData(done, 0, 0); one.putImageData(im, 0, 0); free(w); two.save(); two.beginPath(); for (const q of shapes) { for (let k = 0; k < q.length; k += 2) two[k ? 'lineTo' : 'moveTo'](q[k], q[k + 1]); two.closePath(); } two.clip(); two.drawImage(one.canvas, 0, 0); two.restore(); done.data.set(two.getImageData(0, 0, SIDE, SIDE).data);
  }
  return done;
}
/** What was built since then: shapes from tools/photo/newer.py, in which a later photo lies over it, brought to the same brightness and colour. */
const TONE = { 22: [1.07, -20, 1.11, -28, 1.117, -36], 24: [.896, 19, .935, 18, 1.013, -1] }; let fresh = null;
async function newer(root, [west, north, size, z]) {
  const all = await (fresh ||= fetch(root + 'new.json').then(r => r.ok ? r.json() : {}).catch(() => ({}))), i = Math.floor(west / 500), j = Math.floor(-north / 500), x = west - i * 500, y = -north - j * 500, k = SIDE / size, by = {};
  for (const [year, ...q] of all[i + '_' + j] || []) { let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (let n = 0; n < q.length; n += 2) { q[n] = (q[n] - x) * k; q[n + 1] = (q[n + 1] - y) * k; a = Math.min(a, q[n]); c = Math.max(c, q[n]); b = Math.min(b, q[n + 1]); d = Math.max(d, q[n + 1]); } if (a < SIDE && b < SIDE && c > 0 && d > 0) (by[year] ||= []).push(q); }
  return Promise.all(Object.entries(by).map(async ([year, shapes]) => ({ year, shapes, list: await tiles(CITY('20' + year), [west, north, size, z], true) })));
}

/** A piece of an open picture, packed for the graphics card. */
const cut = (image, x, y, tight) => { two.drawImage(image, x, y, SIDE, SIDE, 0, 0, SIDE, SIDE); const v = two.getImageData(0, 0, SIDE, SIDE).data, out = PACK[tight](v, SIDE, COPIES); free(v); return out; };

/** Unpack the pieces one after another, those from the open sheet first. */
async function work() {
  if (busy) return; busy = true;
  while (queue.length) {
    const [{ id, url, sx, sy, side, live, site, fine, gain, list, under, photo, over, tight }] = queue.splice(Math.max(0, queue.findIndex(j => j.url && j.url === open?.url)), 1);
    try {
      let piece; if (live) { const im = fine ? await sharper(list, url, sx, sy, side) : under ? await best(list, (await outside(under, gain)).data, null, STATES[photo][1]) : url ? await best(list, await part(url, sx, sy, side), over) : await outside(list, gain); piece = tight ? PACK[tight](im.data, SIDE, COPIES) : await createImageBitmap(im); free(im.data); }
      else if (sx === undefined) { const image = await createImageBitmap(await file(url)); files.delete(url); piece = image; if (tight) { piece = { width: image.width, parts: [] }; for (let y = 0; y < image.width; y += SIDE) for (let x = 0; x < image.width; x += SIDE) piece.parts.push(cut(image, x, y, tight)); image.close(); } }
      else piece = tight ? cut(await sheet(url), sx, sy, tight) : await createImageBitmap(await sheet(url), sx, sy, SIDE, SIDE);
      postMessage({ id, piece, site }, piece.parts?.map(v => v.buffer) || [piece.buffer || piece]);
    } catch (e) { postMessage({ id, error: String(e), site }); }
  }
  open?.image.close(); open = null; busy = false;
}
onmessage = async ({ data: j }) => {
  if (j.tight === 'etc') most = 60;
  try { [j.list, , j.over, j.under] = await Promise.all([j.live && tiles(j.under ? STATES[j.photo][0] : !j.url ? TILES : j.fine ? FINE : CITY(2016), j.live, j.under || j.url && !j.fine), j.url && file(j.url), j.url && j.live && !j.fine && newer(j.url.replace(/0\/[^/]*$/, ''), j.live), j.under && tiles(TILES, [...j.live.slice(0, 3), j.under])]); } catch (e) { return postMessage({ id: j.id, error: String(e), site: j.site }); }
  queue.push(j); work();
};
