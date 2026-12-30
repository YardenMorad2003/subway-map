// Trees outside the five boroughs, where nobody has listed them: they are planted where the photo from above shows crowns. Runs in city-worker.js; trees.js draws them like any other tree.
//
// Real: that there are trees at a place, as far as a pixel of 4 m can tell. Made up: each single tree, its kind and its size. How crowns differ from lawns, roofs and water in the photo was learnt from the city's own
// list of trees: of the pixels taken for crowns there, two in three are, and three in four of all crowns are found.
const SIDE = 2000, EDGE = 5, PX = SIDE / 512, N = 512 + EDGE * 2, GAP = 7.6, LEAST = -.1, { floor, max, min } = Math;   // metres to a square and to a pixel, pixels around the square, metres from tree to tree in a wood
const TILES = 'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile', ZOOM = 15, luck = (x, y) => { const v = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - floor(v); };
let paper = null;

/** The photo of a square with a rim of EDGE pixels. `from`: one of our sheets of 4 x 4 squares, or further out of 16 x 16, for where other sites are out of reach, or null for the federal photo itself, which is sharper. `hazy`: Connecticut's is pale, in places blue, so its darkest and brightest places are first brought to where New Jersey's are. */
async function picture(from, i, j, hazy, hurry) {
  paper ||= new OffscreenCanvas(N, N).getContext('2d', { willReadFrequently: true }); paper.clearRect(0, 0, N, N);
  if (from) {
    const image = await createImageBitmap(await fetch(from).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.blob(); }), { premultiplyAlpha: 'none' }), n = /p\/2\//.test(from) ? 16 : 4, k = image.width / 512 / n, x = (i - floor(i / n) * n) * 512, y = (floor(j / n) * n + n - 1 - j) * 512;
    paper.drawImage(image, (x - EDGE) * k, (y - EDGE) * k, N * k, N * k, 0, 0, N, N); image.close(); return paper.getImageData(0, 0, N, N).data;
  }
  const west = i * SIDE - EDGE * PX, north = (j + 1) * SIDE + EDGE * PX, wide = N * PX, col = x => (x / 84478 - 73.95 + 180) / 360 * 2 ** ZOOM, row = y => (1 - Math.asinh(Math.tan((y / 111049 + 40.73) * Math.PI / 180)) / Math.PI) / 2 * 2 ** ZOOM, a = col(west), b = col(west + wide), c = row(north), d = row(north - wide), kx = N / (b - a), ky = N / (d - c), jobs = [];
  for (let p = floor(a); p < b; p++) for (let q = floor(c); q < d; q++) jobs.push((async () => {   // that site is slow on some days, and now and then says no: `hurry`, where our own photo can stand in, waits four seconds, otherwise it is asked up to three times
      for (let n = hurry ? 1 : 3; ; await new Promise(r => setTimeout(r, 2000))) try { const r = await fetch(`${TILES}/${ZOOM}/${q}/${p}`, { referrerPolicy: 'no-referrer', signal: AbortSignal.timeout?.(hurry ? 4000 : 20000) }); if (!r.ok) throw new Error('HTTP ' + r.status); return [await createImageBitmap(await r.blob()), (p - a) * kx, (q - c) * ky, kx + .6, ky + .6]; } catch (e) { if (!--n) throw e; }
    })());
  for (const [t, ...at] of await Promise.all(jobs)) { paper.drawImage(t, ...at); t.close(); }
  const v = paper.getImageData(0, 0, N, N).data, raw = hazy && v.slice(); if (hazy) for (let c = 0; c < 3; c++) {   // by sixteenths of the square, because the light changes in the middle of some
    const S = N / 4, many = Array.from({ length: 16 }, () => new Uint32Array(256)), of = (x, y) => floor(y / S) * 4 + floor(x / S), at = (m, share) => { let left = share * m.reduce((n, q) => n + q, 0), l = 0; while (l < 255 && (left -= m[l]) > 0) l++; return l; };
    for (let y = 0, k = c; y < N; y++) for (let x = 0; x < N; x++, k += 4) many[of(x, y)][v[k]]++;
    const low = many.map(m => at(m, .02)), wide = many.map((m, q) => max(40, at(m, .98) - low[q])), [to, end] = [[45, 195], [58, 197], [50, 190]][c];
    for (let y = 0, k = c; y < N; y++) for (let x = 0; x < N; x++, k += 4) { const q = of(x, y); v[k] = to + max(0, (v[k] - low[q]) / wide[q]) ** 1.3 * (end - to); }
  }
  if (hazy) for (let k = 0; k < v.length; k += 4) if (raw[k + 1] - (raw[k] + raw[k + 2]) / 2 < 3) v[k + 1] = min(v[k + 1], (v[k] + v[k + 2]) / 2);   // what was grey stays grey
  for (let k = 0; k < v.length; k += 4) { const R = 255 * (v[k] / 255) ** .92, G = 255 * (v[k + 1] / 255) ** .92, B = 255 * (v[k + 2] / 255) ** .92, L = .3 * R + .59 * G + .11 * B; v[k] = (L + (R - L) * 1.22) * 1.02; v[k + 1] = (L + (G - L) * 1.22); v[k + 2] = (L + (B - L) * 1.22) * .95; }   // as outside() in earth-worker.js
  return v;
}

/** How much each pixel looks like a crown: above 0 rather yes than no. The weights are those of a logistic regression; lawns and marsh, which it takes for crowns, are ruled out by being bright or even, shadows by being hardly green, containers by the many colours around them. */
function crowns(v) {
  const n = N * N, sum = () => new Float64Array((N + 1) * (N + 1)), L = new Float32Array(n), G = new Float32Array(n), a = sum(), b = sum(), c = sum(), d = sum(), f = sum(), W = N + 1, out = new Float32Array(n);
  for (let y = 0, k = 0; y < N; y++) { let p = 0, q = 0, r = 0, s = 0, t = 0; for (let x = 0; x < N; x++, k++) { const R = v[k * 4], g = v[k * 4 + 1], B = v[k * 4 + 2], l = L[k] = .3 * R + .59 * g + .11 * B, e = G[k] = g - (R + B) / 2, o = (y + 1) * W + x + 1; p += l; q += l * l; r += e; s += R - B; t += (R - B) ** 2; d[o] = d[o - W] + s; f[o] = f[o - W] + t; a[o] = a[o - W] + p; b[o] = b[o - W] + q; c[o] = c[o - W] + r; } }
  const mean = (s, x, y, h) => { const x0 = max(0, x - h), y0 = max(0, y - h), x1 = min(N, x + h + 1), y1 = min(N, y + h + 1); return (s[y1 * W + x1] - s[y0 * W + x1] - s[y1 * W + x0] + s[y0 * W + x0]) / ((x1 - x0) * (y1 - y0)); };
  for (let y = 0, k = 0; y < N; y++) for (let x = 0; x < N; x++, k++) { const l = L[k], m = mean(a, x, y, 1), green = mean(c, x, y, 1), even = l > 82 && mean(b, x, y, 2) - mean(a, x, y, 2) ** 2 < 30, motley = mean(f, x, y, 4) - mean(d, x, y, 4) ** 2 > 240; out[k] = even || motley || green < 4 ? -9 : -.0338 * l + .0281 * G[k] - .0717 * m + .0734 * green + .1023 * Math.sqrt(max(0, mean(b, x, y, 1) - m * m)) + .0647 * mean(a, x, y, 4) + 9.363 * G[k] / max(l, 10) - 1.115 - .15 * max(0, l - 92); }
  return out;
}

/** Whether a house stands within `r` metres of a place. `rings`: the outlines of the houses, in metres, or for each a list of them, the holes after the outline; `FINE`: metres to a step of the map that is made of them. */
export function built(rings, FINE = 2) {
  const M = SIDE / FINE, map = new Uint8Array(M * M); for (const part of rings) {
    const all = typeof part[0] === 'number' ? [part] : part; let y0 = Infinity, y1 = -Infinity; for (let q = 1; q < all[0].length; q += 2) { y0 = min(y0, all[0][q]); y1 = max(y1, all[0][q]); }
    for (let row = max(0, floor(y0 / FINE)); row < M && row * FINE <= y1; row++) { const y = min(max((row + .5) * FINE, y0 + .01), y1 - .01), cuts = []; for (const r of all) for (let q = 0, n = r.length; q < n; q += 2) { const e = (q + 2) % n; if (r[q + 1] > y !== r[e + 1] > y) cuts.push(r[q] + (r[e] - r[q]) * (y - r[q + 1]) / (r[e + 1] - r[q + 1])); } cuts.sort((a, b) => a - b); for (let q = 0; q + 1 < cuts.length; q += 2) for (let x = max(0, floor(cuts[q] / FINE)); x < M && x * FINE <= cuts[q + 1]; x++) map[row * M + x] = 1; }
  } return (x, y, r) => { for (const [a, b] of [[0, 0], [r, 0], [-r, 0], [0, r], [0, -r]]) { const p = floor((x + a) / FINE), q = floor((y + b) / FINE); if (p >= 0 && q >= 0 && p < M && q < M && map[q * M + p]) return true; } return false; };
}

/** Around the five boroughs, in metres on the map (x, y, x, y ...): the county lines of counties.json to about 25 m, and by hand through the water, where nothing grows. */
const CITY = [2676,20844,7654,18921,7636,19120,7840,19198,7914,19563,8101,19620,8036,19791,8222,19978,8353,19990,8212,19664,8321,19616,8429,19696,8843,19498,8895,19343,9176,19342,9364,18774,9322,18573,9427,18219,10640,17753,10782,17728,10708,17901,14062,16773,16600,15400,15500,12200,14900,10000,14700,7600,15600,6500,16773,5826,16924,5786,20982,2498,21087,1020,20449,-248,19726,-394,18963,-658,18558,-871,18841,-2142,18954,-5598,18793,-6201,18731,-7058,18789,-7652,18886,-7866,19026,-8440,18987,-8640,18607,-8822,18151,-8914,17619,-9229,17620,-9939,17548,-9981,17785,-10471,17744,-10534,17516,-10545,17633,-10299,17541,-10206,17388,-10288,17232,-10526,15424,-11482,15315,-11728,15328,-11865,15411,-12051,15483,-12770,15608,-12777,16049,-13176,16496,-13281,16888,-13144,17276,-13125,17440,-13609,17879,-14141,17870,-14895,17978,-15218,17363,-15224,17086,-15380,16483,-16003,16000,-22000,-20000,-28500,-25400,-26600,-26357,-25652,-25935,-23709,-25132,-22321,-25217,-20489,-24034,-19489,-22682,-19156,-22429,-17046,-21838,-15103,-21331,-13826,-21415,-12049,-21162,-10772,-19852,-10272,-16473,-9717,-13939,-9828,-10982,-8939,-8617,-8329,-7000,-6500,-6332,-2279,-6221,-1325,-5409,3060,-2940,7517,-1114,10761,-239,13449,1370,16902,1705,17622];
/** Stadiums outside the city, whose dark stands look like woods in the photos: x, y and metres (tools/grounds). And Ellis Island and Liberty Island: the city's list has all their trees. */
const BARE = [[-10505, 9275, 145], [-16919, 762, 110], [-9933, 9061, 80], [-7664, -3475, 290], [-8060, -4475, 230]], bare = (x, y) => BARE.some(b => Math.hypot(x - b[0], y - b[1]) < b[2]);
export const outside = (x, y) => { let out = true; for (let q = 0, n = CITY.length, p = n - 2; q < n; p = q, q += 2) if (CITY[q + 1] > y !== CITY[p + 1] > y && x < CITY[q] + (CITY[p] - CITY[q]) * (y - CITY[q + 1]) / (CITY[p + 1] - CITY[q + 1])) out = !out; return out; };
const DOCKS = [[-17500, -7900, -16400, -4400], [-16400, -7900, -15900, -5500]], docks = (x, y) => DOCKS.some(b => x > b[0] && x < b[2] && y > b[1] && y < b[3]);   // the container docks of Newark and Elizabeth, by hand: green containers pass for crowns there
/** Is any of a square outside the city? To about 200 m. */
export function suburban(i, j) { for (let a = 0; a <= 10; a++) for (let b = 0; b <= 10; b++) if (outside((i + a / 10) * SIDE, (j + b / 10) * SIDE)) return true; return false; }

const coasts = new Map(), ROWS = SIDE / 4, kept = url => { if (!coasts.has(url)) { const p = fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).then(v => v.land.flat().map(r => { const out = new Float32Array(r.length); for (let q = 0, x = 0, y = 0; q < r.length; q += 2) { out[q] = (x += r[q]) / 10; out[q + 1] = (y += r[q + 1]) / 10; } return out; })); p.catch(() => coasts.delete(url)); coasts.set(url, p); } return coasts.get(url); };
/** Which places of a square are land, by the outlines of land and lakes in the files `urls` (base.json, wide.json, or both where one ends and the other begins): in rows of 4 m, between which crossings of the shore. */
async function dry(urls, i, j) {
  const cuts = Array.from({ length: ROWS }, () => []), west = i * SIDE, south = j * SIDE;
  for (const r of (await Promise.all(urls.map(kept))).flat()) for (let q = 0, n = r.length, p = n - 2; q < n; p = q, q += 2) {
    const y0 = (r[p + 1] - south) / 4 - .5, y1 = (r[q + 1] - south) / 4 - .5, lo = max(0, Math.ceil(min(y0, y1))), hi = min(ROWS, Math.ceil(max(y0, y1))); if (lo >= hi) continue;
    const x0 = r[p] - west, k = (r[q] - r[p]) / (y1 - y0); for (let row = lo; row < hi; row++) cuts[row].push(x0 + (row - y0) * k);
  }
  return (x, y) => { let land = false; for (const c of cuts[min(ROWS - 1, floor(y / 4))]) if (c < x) land = !land; return land; };
}

const SORTS = [0, 0, 1, 1, 2, 2, 2, 4, 4, 5, 5, 5, 5, 5, 6, 7, 7, 7];   // kinds of trees, about as often as they grow in the city
/** The trees of a square, as felled() in shapes.js gives them; none inside the five boroughs, whose trees are listed. `land`: the files with the shores there. `roads`: the outlines of its roads, where we have them (New Jersey across from Manhattan): a crown over the road belongs to a tree on the sidewalk, so it is moved there. */
export async function planted({ from, i, j, rings, land, hazy, roads, hurry }) {
  const [photo, ground] = await Promise.all([picture(from, i, j, hazy, hurry), dry(land, i, j)]), score = crowns(photo), house = built(rings), many = Math.ceil(SIDE / GAP), X = new Uint16Array(many * many), Y = new Uint16Array(many * many), K = new Uint8Array(many * many); let n = 0;
  const road = roads?.length ? built(roads, 1) : null, spots = new Map(), spot = (x, y) => floor(x / 5) * 1000 + floor(y / 5);
  /** The nearest place beside the road, a step behind the curb; null in the middle of a wide one, or where another tree was moved to already. */
  const beside = (x, y) => {
    if (!road?.(x, y, 1)) return [x, y];
    for (let d = 1; d < 7; d += .75) for (let q = 0; q < 12; q++) { const u = Math.cos(q * Math.PI / 6), w = Math.sin(q * Math.PI / 6), X = x + u * d, Y = y + w * d; if (X < 1 || Y < 1 || X > SIDE - 1 || Y > SIDE - 1 || road(X, Y, 1)) continue; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const [g, h] of spots.get(spot(X + a * 5, Y + b * 5)) || []) if (Math.hypot(g - X, h - Y) < 5) return null; const k = spot(X, Y); if (!spots.has(k)) spots.set(k, []); spots.get(k).push([X, Y]); return [X, Y]; }
    return null;
  };
  const at = (x, y) => score[min(N - 1, floor((SIDE - y) / PX) + EDGE) * N + min(N - 1, floor(x / PX) + EDGE)];
  for (let b = 0; b < many; b++) for (let a = 0; a < many; a++) {
    const own = luck(a + i * many, b + j * many); let best = LEAST, x = 0, y = 0;   // of four places in each step of the grid the greenest
    for (let q = 0; q < 4; q++) { const u = (a + (q % 2 + luck(a * 4 + q, b + own)) / 2) * GAP, w = (b + ((q >> 1) + luck(b * 4 + q, a + own)) / 2) * GAP, s = u < SIDE && w < SIDE ? at(u, w) : -9; if (s > best) { best = s; x = u; y = w; } }
    if (best <= LEAST) continue; const green = [x, y], free = beside(x, y); if (!free) continue; [x, y] = free;
    if (!ground(x, y) || house(x, y, 1.7) || !outside(i * SIDE + x, j * SIDE + y) || docks(i * SIDE + x, j * SIDE + y) || bare(i * SIDE + x, j * SIDE + y)) continue;
    let near = 0; for (const [u, w] of [[-8, 0], [8, 0], [0, -8], [0, 8], [-6, -6], [6, 6], [-6, 6], [6, -6]]) near += at(max(0, min(SIDE - 1, green[0] + u)), max(0, min(SIDE - 1, green[1] + w))) > LEAST;
    if (near < 1 || near < 3 && own < .5) continue;   // one green pixel alone is often a hedge or a shadow
    X[n] = x / SIDE * 4096; Y[n] = y / SIDE * 4096; K[n++] = min(house(x, y, 4.6) || house(x, y, 3.2) ? 6 : 12, floor(4.6 + near * .5 + own * 3)) | SORTS[floor(luck(y, x) * SORTS.length)] << 4;
  }
  return { n, x: X.slice(0, n), y: Y.slice(0, n), kind: K.slice(0, n) };
}
