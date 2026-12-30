// Cuts the aerial photos into the small pieces the map asks for, away from the main thread.
import { KX, KY, LAT0, LON0 } from './network.js';
import { pack as etc } from './etc.js';
import { pack as bc1 } from './bc1.js';
import { free } from './bytes.js';
import { known, pools, LOT } from './ground-paint.js';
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
/** Tiles wait their turn here, not in the browser: a view asks for up to 250, New York State's server sends six at a time (three for each of our two workers), and the 15 seconds after which one counts as lost would run while it waits. From far away or on a slow line that once shut out whole suburbs. */
const lines = {}; function turn(url, go) {
  const host = url.split('/')[2], l = lines[host] ||= { free: /ny\.gov/.test(host) ? 3 : 24, wait: [] }, next = () => { const f = l.wait.shift(); if (f) f(); else l.free++; };
  return new Promise(ok => { if (l.free) { l.free--; ok(); } else l.wait.push(ok); }).then(go).then(async r => { const b = r.ok ? await r.blob() : null; return { ok: r.ok, status: r.status, headers: r.headers, blob: () => b }; }).finally(next);
}
/** One of them, still packed; null where there is none. The last ones are kept, because pieces side by side share tiles: up to 15 MB on computers, 1 MB on phones. */
const kept = new Map(); let most = 900;
function tile(url) {
  let t = kept.get(url); if (t) { kept.delete(url); kept.set(url, t); return t; } t = turn(url, () => fetch(url, { referrerPolicy: 'no-referrer', signal: AbortSignal.timeout?.(15000) })).then(r => { if (r.status === 404) return null; if (!r.ok || /json|text/.test(r.headers.get('content-type'))) throw new Error('HTTP ' + r.status); return r.blob(); });
  t.catch(() => kept.delete(url)); kept.set(url, t); if (kept.size > most) kept.delete(kept.keys().next().value); return t;
}
/** The web map tiles for a piece, each with where it goes in the piece. `some`: where there is none, leave it out; `shapes`: only those that one of these shapes touches, each the corners in pixels of the piece, which for a few new roofs is one tile instead of all twelve. */
function tiles(from, [west, north, size, z], some, shapes) {
  const boxes = shapes?.map(q => { const b = [1e9, 1e9, -1e9, -1e9]; for (let n = 0; n < q.length; n++) { const c = n % 2; b[c] = Math.min(b[c], q[n] - 1); b[c + 2] = Math.max(b[c + 2], q[n] + 1); } return b; });
  const a = col(west, z), b = col(west + size, z), c = row(north, z), d = row(north - size, z), kx = SIDE / (b - a), ky = SIDE / (d - c), jobs = [];
  for (let i = Math.floor(a); i < b; i++) for (let j = Math.floor(c); j < d; j++) if (!boxes || boxes.some(b => (i - a) * kx < b[2] && (i + 1 - a) * kx > b[0] && (j - c) * ky < b[3] && (j + 1 - c) * ky > b[1])) jobs.push(tile(`${from}/${z}/${j}/${i}`).then(blob => { if (blob) return [blob, (i - a) * kx, (j - c) * ky, kx + .6, ky + .6]; if (some) return null; throw new Error('HTTP 404'); }));
  return Promise.all(jobs);
}
// The same few drawing boards serve every piece; a new one each time would pile up until the browser clears them away.
const board = side => new OffscreenCanvas(side, side).getContext('2d', { willReadFrequently: true }), one = board(SIDE), two = board(SIDE);
const outline = (on, shapes) => { on.beginPath(); for (const q of shapes) { for (let k = 0; k < q.length; k += 2) on[k ? 'lineTo' : 'moveTo'](q[k], q[k + 1]); on.closePath(); } };
async function mosaic(list) { one.clearRect(0, 0, SIDE, SIDE); for (const [blob, x, y, w, h, roofs] of list.filter(Boolean)) { const t = await createImageBitmap(blob); if (roofs) { one.save(); outline(one, roofs); one.clip(); } one.drawImage(t, x, y, w, h); if (roofs) one.restore(); t.close(); } return one.getImageData(0, 0, SIDE, SIDE); }
async function outside(list, gain = [1, 1, 1]) {
  const im = await mosaic(list), v = im.data;
  for (let k = 0; k < v.length; k += 4) { const R = CURVE[v[k]], G = CURVE[v[k + 1]], B = CURVE[v[k + 2]], L = .3 * R + .59 * G + .11 * B; v[k] = (L + (R - L) * 1.22) * 1.02 * gain[0]; v[k + 1] = (L + (G - L) * 1.22) * gain[1]; v[k + 2] = (L + (B - L) * 1.22) * .95 * gain[2]; }
  return im;
}

/** Close up in the city: the city's photo of 2016 as it is. Of all years it has the softest shade and the straightest houses, and the trees have leaves in most of the city. Its shade is lifted, most where ours is lighter, and loses its blue, white roofs keep their detail,
 *  and where our own photo shows green, the green comes from there. Every pixel is changed by itself, so pieces fit together. Where the city has no photo, `beyond` shows, the state's, or else ours. */
const CITY = year => `https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/NYC_Orthos_${year}/MapServer/tile`;
/** Around the city: the states' own photos, taken in winter and spring; their green comes from the federal one. With each its tone, as best() takes it. nj25: New Jersey's of 2025, our own squares (tools/photo/jersey25.py); it is so sharp that the federal photo's green would run over the edges of roofs, so there only what it shows green itself gets it. */
const ALBANY = year => `https://orthos.its.ny.gov/arcgis/rest/services/wms/${year}/MapServer/tile`;
const STATES = { nj25: ['', [1.08, 1.05, 1.10, .95, 130, 0, 0, 1]], nj20: ['https://maps.nj.gov/arcgis/rest/services/Basemap/Orthos_Natural_2020_NJ_WM/MapServer/tile', [1.08, 1.05, 1.10, .95, 130]], ny21: [ALBANY(2021), [1, 1.03, 1.04, .95, 130]], ny23: [ALBANY(2023), [1.02, 1.05, 1.05, .95, 130, 20]], ct23: ['https://cteco.uconn.edu/ctraster/rest/services/images/Ortho_2023_tiled/ImageServer/tile', [.99, 1.07, 1.05, .95, 130, 0, .6]] };
const part = async (url, sx, sy, side) => { two.drawImage(await sheet(url), sx, sy, side, side, 0, 0, SIDE, SIDE); return two.getImageData(0, 0, SIDE, SIDE).data; };
const LIFT = Float32Array.from({ length: 280 }, (_, l) => l < 124 ? l + 62 * (1 - l / 124) ** 2 : l > 190 ? 190 + (l - 190) * .80 : l), ramp = (a, b, x) => { x = x < a ? 0 : x > b ? 1 : (x - a) / (b - a); return x * x * (3 - 2 * x); };
/** Puts a rim, a few stains, machines and hatches with their short shade on a plain new roof, the same ones however near the photo is. All made up. */
function fitted(on, q) {
  const k = q.k, n = q.length; let v = q.seed, area = 0, long = 0, way = 0, a = 1e9, b = 1e9, c = -1e9, d = -1e9; const chance = () => { v = Math.sin(v * 12.9898 + 78.233) * 43758.5453; return v -= Math.floor(v); };
  on.beginPath();
  for (let e = 0; e < n; e += 2) { const [x, y, X, Y] = [q[e], q[e + 1], q[(e + 2) % n], q[(e + 3) % n]], l = Math.hypot(X - x, Y - y); area += (x * Y - X * y) / 2; if (l > long) { long = l; way = Math.atan2(Y - y, X - x); } a = Math.min(a, x); b = Math.min(b, y); c = Math.max(c, x); d = Math.max(d, y); on[e ? 'lineTo' : 'moveTo'](x, y); }
  on.closePath(); area = Math.abs(area) / k / k; const shape = new Path2D(), dx = Math.cos(way), dy = Math.sin(way), inside = (x, y) => on.isPointInPath(x, y); for (let e = 0; e < n; e += 2) shape[e ? 'lineTo' : 'moveTo'](q[e], q[e + 1]); shape.closePath();
  const at = (x, y, w, h) => [[-w, -h], [w, -h], [w, h], [-w, h]].map(([u, t]) => [x + (u * dx - t * dy) * k, y + (u * dy + t * dx) * k]), things = [];
  for (let m = Math.min(70, Math.ceil(area / 90)); m > 0; m--) {
    const x = a + chance() * (c - a), y = b + chance() * (d - b), big = chance(), w = big > .86 ? 3 + chance() * 3 : .5 + chance() * 1.4, h = w * (.45 + .5 * chance()), g = chance(); if (at(x, y, w + 1.4, h + 1.4).every(p => inside(...p))) things.push([x, y, w, h, g]);
  }
  on.save(); on.clip(shape); const fill = (p, color) => { on.fillStyle = color; on.beginPath(); p.forEach(([x, y], e) => on[e ? 'lineTo' : 'moveTo'](x, y)); on.closePath(); on.fill(); };
  for (let m = Math.min(24, Math.ceil(area / 160)); m > 0; m--) { on.fillStyle = `rgba(108, 104, 96, ${.05 + .10 * chance()})`; on.beginPath(); on.ellipse(a + chance() * (c - a), b + chance() * (d - b), (1.5 + 7 * chance()) * k, (1 + 3 * chance()) * k, way + (chance() > .5 ? 0 : 1.57), 0, 7); on.fill(); }
  on.lineWidth = 1.9 * k; on.strokeStyle = 'rgba(112, 110, 106, .62)'; on.stroke(shape); on.lineWidth = .7 * k; on.strokeStyle = 'rgba(214, 212, 206, .9)'; on.stroke(shape);
  for (const [x, y, w, h] of things) { const t = w > 2.6 ? 1.9 : .8; fill(at(x - t * .6 * k, y - t * k, w, h), 'rgba(62, 62, 66, .55)'); }
  for (const [x, y, w, h, g] of things) { const t = 118 + g * 100 | 0; fill(at(x, y, w, h), `rgb(${t}, ${t}, ${t - 3})`); if (w > 2.6) fill(at(x, y, w * .8, h * .7), `rgb(${t - 26}, ${t - 25}, ${t - 26})`); }
  on.restore();
}
const PAINT = { 94: 'rgba(146, 138, 124, .88)', 95: 'rgba(142, 141, 137, .86)', 96: 'rgba(178, 177, 172, .86)', 97: 'rgb(88, 98, 68)', 99: 'rgba(92, 160, 182, .84)' };
async function best(list, ours, over, tone = [1.054, 1.061, .99, .85, 120], beyond) {
  const im = await mosaic(list), v = im.data;
  for (let k = 0; k < v.length; k += 4) {
    if (tone[6]) { const l = .3 * v[k] + .59 * v[k + 1] + .11 * v[k + 2] + 1, f = 255 * (l / 255) ** tone[6] / l; v[k] *= f; v[k + 1] *= f; v[k + 2] *= f; }   // Connecticut's photo is much darker
    const r = ours[k], g = ours[k + 1], b = ours[k + 2]; if (v[k + 3] < 128 || v[k] + v[k + 1] + v[k + 2] > 762) { const by = beyond || ours; v[k] = by[k]; v[k + 1] = by[k + 1]; v[k + 2] = by[k + 2]; v[k + 3] = 255; continue; }
    const R = v[k] * tone[0], G = v[k + 1] * tone[1], B = v[k + 2] * tone[2], L = .3 * R + .59 * G + .11 * B, M = .3 * r + .59 * g + .11 * b; let to = LIFT[L | 0]; if (to < 100 && M > to) to += (M - to) * ramp(10, 70, M - to) * .5 * (1 - ramp(70, 100, to)); const keep = L < tone[4] ? 1 - tone[3] * (1 - L / tone[4]) : 1; let x = to + (R - L) * keep, y = to + (G - L) * keep, z = to + (B - L) * (B > L ? keep * keep : keep);
    let e = Math.max(x, z, 1) * 1.015; if (y > e) y = e + (y - e) * ramp(1.05, 1.16, y / e); e = Math.min(y, z); if (e > x) x = e - (e - x) * ramp(1.12, 1.35, e / Math.max(x, 1)) * ramp(45, 85, L); e = Math.min(x, z); if (y < e) { const red = ramp(.03, .12, (x - z) / x); z += (y * .97 - z) * red; y += (e - y) * .7 * (1 - red); }   // asphalt has a breath of green or teal in this photo, plants have more of it; dark roofs and dead reeds a breath of purple, and deep shade is teal
    if (tone[4] === 120 && L > 90) { const copper = ramp(1.08, 1.17, v[k + 1] / Math.max(v[k], 1)) * (1 - ramp(1.07, 1.15, v[k + 2] / Math.max(v[k + 1], 1))) * ramp(95, 122, L); if (copper > 0) { x += (to + (R - L) * keep - x) * copper; y += (to + (G - L) * keep - y) * copper; z += (Math.min(to + (B - L) * keep, y * .95) - z) * copper; } }   // green copper roofs and turf in the sun keep their colour: shade is bluer, asphalt weaker
    if (tone[4] === 120 && L < 125) { const turf = ramp(1.28, 1.45, v[k + 1] / Math.max(v[k], 1)) * ramp(1, 1.06, v[k + 1] / Math.max(v[k + 2], 1)) * (1 - ramp(95, 125, L)); if (turf > 0) { e = LIFT[L | 0]; x += (e * .80 - x) * turf; y += (e * 1.12 - y) * turf; z += (e * .74 - z) * turf; } }   // artificial turf is dark and bluish green, but never as grey as shade: it stays green
    const own = tone[7] ? ramp(1.04, 1.08, G / Math.max(R, B, 1)) : 1, leaf = ramp(1.06, 1.14, g / Math.max(r, b * 1.04, 1)) * (1 - ramp(130, 180, L)) * .75 * own; if (leaf > 0) { e = to / Math.max(M, 12); x += (r * e - x) * leaf; y += (g * e - y) * leaf; z += (b * e - z) * leaf; }
    if (tone[4] === 130) {   // the states' lawns are pale from the winter, and the federal photo shows them in a light green that is hardly more than grey: what either of them takes for grass gets the tone of the city's lawns
      const grass = Math.max(ramp(.94, .97, g / Math.max(r, 1)) * ramp(1.31, 1.42, g / Math.max(b, 1)), ramp(1.10, 1.22, v[k + 1] / Math.max(v[k], 1)) * ramp(1.07, 1.13, v[k + 1] / Math.max(v[k + 2], 1))) * (1 - ramp(125, 165, L)) * (1 - leaf) * .7 * own;
      if (grass > 0) { x += (to * .93 - x) * grass; y += (to * 1.09 - y) * grass; z += (to * .64 - z) * grass; }
    }
    if (tone[5]) { const sand = ramp(165, 195, L) * ramp(1, 8, v[k] - v[k + 2]) * tone[5]; y -= sand * .3; z -= sand; }   // the beaches of Long Island are as warm as those of the city
    v[k] = x; v[k + 1] = y; v[k + 2] = z;
  }
  free(ours); if (!over?.length) return im;
  const done = new ImageData(new Uint8ClampedArray(v), SIDE); free(v);
  for (const { year, list, shapes } of over) {
    if (year === 'pools') { two.save(); two.putImageData(done, 0, 0); pools(two, shapes); two.restore(); done.data.set(two.getImageData(0, 0, SIDE, SIDE).data); continue; }   // of the city's list of pools (ground-paint.js)
    if (year === '93') { two.save(); two.putImageData(done, 0, 0); for (const q of shapes) { outline(two, [q]); two.fillStyle = `rgba(${q.tone >> 16}, ${q.tone >> 8 & 255}, ${q.tone & 255}, .92)`; two.fill(); } two.restore(); done.data.set(two.getImageData(0, 0, SIDE, SIDE).data); continue; }   // roofs that the photo shows blotched or smeared, in their own mean colour (tools/roofs/smudge.py); roof.js lays its wear on them
    if (year > 90) { two.save(); two.putImageData(done, 0, 0); outline(two, shapes); const lawn = year === '98'; if (lawn) two.globalCompositeOperation = 'color'; two.fillStyle = lawn ? 'rgba(92, 118, 56, .85)' : PAINT[year]; two.fill(); if (year === '96') for (const q of shapes) fitted(two, q); if (lawn) { two.globalCompositeOperation = 'multiply'; two.fillStyle = '#aab09c'; two.fill(); } two.restore(); done.data.set(two.getImageData(0, 0, SIDE, SIDE).data); continue; }   // pools, which stand empty in the photo, get water, a few lawns that were still brown get their green, and grass lies over the decks of bridges, which the photo shows on the ground (tools/photo/pools.mjs); houses finished after the photo get a plain roof and pavement around it (tools/photo/sites.py), and lots cleared after it gravel (tools/photo/gone.py)
    const im = await mosaic(list), w = im.data, [a, b, c, d, e, f] = TONE[year]; for (let k = 0; k < w.length; k += 4) {
      const R = w[k] * a + b, G = w[k + 1] * c + d, B = w[k + 2] * e + f, L = Math.max(0, .3 * R + .59 * G + .11 * B), to = LIFT[L | 0], keep = L < 110 ? 1 - .8 * (1 - L / 110) : 1; w[k] = to + (R - L) * keep; w[k + 1] = to + (G - L) * keep; w[k + 2] = to + (B - L) * keep;
    }
    two.putImageData(done, 0, 0); one.putImageData(im, 0, 0); free(w); two.save(); outline(two, shapes); two.clip(); two.drawImage(one.canvas, 0, 0); two.restore(); done.data.set(two.getImageData(0, 0, SIDE, SIDE).data);
  }
  return done;
}
/** What was built since then: shapes from tools/photo/newer.py, in which a later photo lies over it, brought to the same brightness and colour. 84 is 2024 too, for the tiled roofs of Ellis Island, which are paler in it than in 2016 (tools/places/ellis_data.py); `lots` 2024 as well, for the asphalt of parking lots: 150 of them were measured in both years, and this gives the later ones the grey of the earlier. */
const TONE = { 22: [1.07, -20, 1.11, -28, 1.117, -36], 24: [.896, 19, .935, 18, 1.013, -1], 84: [.93, 2, .95, -8, .98, -20], lots: [.94, -7.5, .96, -5.5, .95, -4] }, fresh = {};
/** The same for New Jersey from tools/photo/lean.py, with [east, north] instead of a year: tall houses lean in the state's photo (`from`), and this roof lies so many metres beside its place there. */
async function newer(file, [west, north, size, z], from) {
  const all = await (fresh[file] ||= fetch(file).then(r => r.ok ? r.json() : {}).catch(() => ({}))), i = Math.floor(west / 500), j = Math.floor(-north / 500), x = west - i * 500, y = -north - j * 500, k = SIDE / size, by = {};
  for (const [year, ...q] of all[i + '_' + j] || []) { if (year === 93) q.tone = q.shift(); if (year === 96) Object.assign(q, { seed: q[0] * 13 + q[1] * 7 + i * 31 + j * 17, k }); let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (let n = 0; n < q.length; n += 2) { q[n] = (q[n] - x) * k; q[n + 1] = (q[n + 1] - y) * k; a = Math.min(a, q[n]); c = Math.max(c, q[n]); b = Math.min(b, q[n + 1]); d = Math.max(d, q[n + 1]); } if (a < SIDE && b < SIDE && c > 0 && d > 0) (by[year] ||= []).push(q); }
  return Promise.all(Object.entries(by).map(async ([year, shapes]) => {
    const [e, n] = year.split(',').map(Number); if (n === undefined) return { year, shapes, list: year < 90 && await tiles(CITY(year > 80 ? 1940 + +year : '20' + year), [west, north, size, z], true, shapes) };
    return { moved: (await tiles(from, [west + e, north + n, size, z], true, shapes)).filter(Boolean).map(t => [...t, shapes]) };
  }));
}

/** All that lies over the city's photo in a piece: the parking lots in the photo of 2024, whose cars are the ones that things.js and far-cars.js draw there, what was built since, and the pools of the city's list. */
async function listed(url, live) {
  const [there, over] = await Promise.all([known(url.replace(/p\/0\/[^/]*$/, 'y/'), live, SIDE).catch(() => []), newer(url.replace(/0\/[^/]*$/, 'new.json'), live)]), lots = there.filter(v => v[0] === LOT).flatMap(v => v[2]), water = there.filter(v => v[0] < LOT);
  if (lots.length) over.unshift({ year: 'lots', shapes: lots, list: await tiles(CITY(2024), live, true, lots).catch(() => null) }); if (water.length) over.push({ year: 'pools', shapes: water }); return over.filter(o => o.list !== null);
}

/** A piece of an open picture, packed for the graphics card. */
const cut = (image, x, y, tight) => { two.drawImage(image, x, y, SIDE, SIDE, 0, 0, SIDE, SIDE); const v = two.getImageData(0, 0, SIDE, SIDE).data, out = PACK[tight](v, SIDE, COPIES); free(v); return out; };

/** Unpack the pieces one after another, those from the open sheet first. */
async function work() {
  if (busy) return; busy = true;
  while (queue.length) {
    const [{ id, url, sx, sy, side, live, site, gain, list, under, photo, over, tight, state, near }] = queue.splice(Math.max(0, queue.findIndex(j => j.url && j.url === open?.url)), 1);
    try {
      let piece; if (live) {
        const abroad = async (list, over) => best(list, under ? (await outside(under, gain)).data : await part(near.url, near.sx, near.sy, near.side), over, STATES[photo][1]), beyond = state && (await abroad(state)).data;
        const im = url ? await best(list, await part(url, sx, sy, side), over, undefined, beyond) : photo ? await abroad(list, over) : await outside(list, gain); if (beyond) free(beyond); piece = tight ? PACK[tight](im.data, SIDE, COPIES) : await createImageBitmap(im); free(im.data); }
      else if (sx === undefined) { const image = await createImageBitmap(await file(url)); files.delete(url); piece = image; if (tight) { piece = { width: image.width, parts: [] }; for (let y = 0; y < image.width; y += SIDE) for (let x = 0; x < image.width; x += SIDE) piece.parts.push(cut(image, x, y, tight)); image.close(); } }
      else piece = tight ? cut(await sheet(url), sx, sy, tight) : await createImageBitmap(await sheet(url), sx, sy, SIDE, SIDE);
      postMessage({ id, piece, site }, piece.parts?.map(v => v.buffer) || [piece.buffer || piece]);
    } catch (e) { postMessage({ id, error: String(e), site }); }
  }
  open?.image.close(); open = null; busy = false;
}
onmessage = async ({ data: j }) => {
  if (j.tight === 'etc') most = 90;
  try {
    const { live, under: zoom, url, photo, lean, near, finest } = j, main = finest ? Promise.all(finest.map(async ([f, ...at]) => [await tile(f), ...at])).then(l => { if (l.some(t => !t[0])) throw new Error('HTTP 404'); return l; }) : live && tiles(url ? CITY(2016) : zoom ? STATES[photo][0] : TILES, live, zoom || url);
    /** The federal photo below a state's, for its green. That site is slow on some days: a second and a half after the state's own tiles are there, our own coarser copy does (`near`, a piece of a sheet); after six seconds where that is so coarse that roofs turn green, too. */
    const below = () => { const all = tiles(TILES, [...live.slice(0, 3), zoom]); return near ? Promise.race([all, main.then(() => new Promise(ok => setTimeout(ok, near.wait, null)))]).catch(() => main.then(() => null)) : all; };
    [j.list, , j.over, j.under] = await Promise.all([main, url && file(url), live && (url ? listed(url, live) : lean && newer(lean, live, STATES[photo][0])), !url && zoom && below()]);
    if (lean) { for (const o of j.over) if (o.moved) j.list.push(...o.moved); j.over = j.over.filter(o => !o.moved); }
    // Where the city's photo ends, its tiles are PNG files with clear parts, all others JPEG. The state's photo goes on from there; it has no level as fine as the city's finest, where the next one shows instead.
    if (url && photo && (await Promise.all(j.list.map(async t => !t || new Uint8Array(await t[0].slice(0, 1).arrayBuffer())[0] === 137))).includes(true)) { if (!zoom) return postMessage({ id: j.id, error: 'the photo ends here' }); [j.state, j.under] = await Promise.all([tiles(STATES[photo][0], live, true), below()]); }
  } catch (e) { return postMessage({ id: j.id, error: String(e), site: j.site }); }
  queue.push(j); work();
};
