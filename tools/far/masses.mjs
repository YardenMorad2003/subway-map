// The far city: what is left of low houses and trees when one sees them from 4 to 20 km away, as simple blocks for site/js/far-city.js.
//   python3 tools/far/photo.py site/data WORK && node tools/far/masses.mjs WORK site/data [i_j ...]      (after d/, m/, t/ are final; three minutes)
//
// From 4 km on a pixel covers four metres. A house alone is a speck there, but a row of houses still has a front, a roof and a height, and hides the street behind it. So houses that stand side by side become one
// block of the same height, laid along the streets of the place, and the crowns of trees become clumps.  Three sizes: `near`, only what the map leaves out from 3 km on (houses up to 13 m high and 250 square metres), and from
// 7 km on all houses up to 18 m, `far` in cells of 16 m and from 14 km on `gross` in cells of 32 m.
// Measured: where they stand, how high they are, the colour of roofs and crowns (from our aerial photos), in the city also the colour of walls and where the trees are. Made up: walls outside the city, the height of trees.
//
// site/data/x/I_Jn.bin (near), I_Jf.bin (far) and I_Jg.bin (gross) hold 6 x 6 squares of 2 km, row by row from the south-west: deflated, first for each square two numbers of 32 bits (how many houses and trees), then the columns: x, y (two bytes, 65536 to 2000 m, low bytes first),
// half width, half depth (0.5 m), angle (256 to half a turn), height (0.2 m), roof and wall (two bytes, 5 + 6 + 5 bits).
import fs from 'fs'; import zlib from 'zlib'; import { Worker, isMainThread, workerData, parentPort } from 'worker_threads';
import { blocks, felled, read, siding, unzip } from '../../site/js/shapes.js';
import { rows } from '../../site/js/low-houses.js'; import { ring } from '../../site/js/cut.js';
import { outside } from '../../site/js/suburb-trees.js';
const SIDE = 2000, PX = 2, { floor, ceil, max, min, round, hypot, abs } = Math, luck = (x, y) => { const v = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - floor(v); };
const SIDING = [[226, 226, 222, .22], [222, 214, 194, .12], [205, 190, 165, .09], [176, 158, 134, .05], [190, 192, 192, .10], [150, 154, 156, .07], [176, 192, 206, .07], [112, 134, 156, .04], [226, 212, 160, .06], [158, 170, 148, .05], [84, 104, 86, .015], [116, 60, 52, .02], [112, 88, 68, .04], [92, 96, 100, .03], [214, 188, 172, .025]], BRICKS = [[149, 104, 86], [133, 95, 80], [149, 114, 100], [119, 86, 73], [140, 121, 102], [175, 150, 122]];   // as in city-worker.js
const pack = c => (min(31, round(c[0] / 255 * 31)) << 11 | min(63, round(c[1] / 255 * 63)) << 5 | min(31, round(c[2] / 255 * 31))) || 1;

/** The houses of a square in the city: outline of each part, height, colour of the front. */
function inCity(d, palette) {
  const out = []; let r = 0, c = 0, bx = 0, by = 0; for (let b = 0; b < d.roofs.length; b++) {
    bx += d.x[c]; by += d.y[c]; const first = r, end = r + d.roofs[b], p = palette[d.face[b]] || palette[0], own = luck(bx, by), wall = p[3] === 5 ? siding(p, 1, own * 255, d.face[b]) : p.slice(0, 3); let away = !!(d.small[b] & 1);
    for (; r < end; r++) { const m = d.n[r], X = [], Y = []; let x = bx, y = by; for (let q = 0; q < m; q++, c++) { if (q === 3 && m === 4) { x = X[0] + X[2] - X[1] + d.x[c]; y = Y[0] + Y[2] - Y[1] + d.y[c]; } else if (q || r > first) { x += d.x[c]; y += d.y[c]; } X[q] = x; Y[q] = y; } if (!away) out.push({ ring: X.flatMap((x, q) => [x / 10, Y[q] / 10]), h: d.top[r] / 10, wall }); }
  } return out;
}
const beyond = b => { const list = blocks(b), rowed = rows(list.map(v => ring(v, 2))); return list.map((v, k) => { const ring = []; let x = 0, y = 0; for (let q = 2; q < v.length; q += 2) ring.push((x += v[q]) / 10, (y += v[q + 1]) / 10); let a = luck(ring[0] + 11, ring[1] + 5), wall = BRICKS[floor(luck(ring[1], ring[0]) * BRICKS.length)]; if (rowed[k] || v[0] > 110 ? luck(ring[1] + 3, ring[0]) > .72 : true) for (const s of SIDING) if ((a -= s[3]) <= 0) { wall = s; break; } return { ring, h: v[0] / 10, wall }; }); };   // three of four in rows, and of the higher ones, are brick
const area = r => { let s = 0; for (let i = 0, n = r.length; i < n; i += 2) s += r[i] * r[(i + 3) % n] - r[(i + 2) % n] * r[i + 1]; return abs(s / 2); };

/** The colour of a place on our photos: a function of metres from the square's corner, with the mean over `r` pixels around it. */
const sheets = new Map(), sheet = (work, level, k) => { const f = `${work}/${level}/${k}.rgb`; if (!sheets.has(f)) { if (sheets.size > 6) sheets.delete(sheets.keys().next().value); sheets.set(f, fs.existsSync(f) ? fs.readFileSync(f) : null); } return sheets.get(f); };
function photo(work, i, j) {
  let n = 4, v = sheet(work, 1, floor(i / 4) + '_' + floor(j / 4)); if (!v) { n = 16; v = sheet(work, 2, floor(i / 16) + '_' + floor(j / 16)); } if (!v) return null;
  const px = SIDE * n / 2048, x0 = (i - floor(i / n) * n) * SIDE, y0 = (j - floor(j / n) * n) * SIDE;
  return { fine: n === 4, px, at: (x, y) => { const a = max(0, min(2047, floor((x + x0) / px))), b = 2047 - max(0, min(2047, floor((y + y0) / px))), o = (b * 2048 + a) * 3; return [v[o], v[o + 1], v[o + 2]]; } };
}

/** Cuts a grid of cells into boxes: `ok(a, b)` whether a cell is taken, `like(cell, cell)` whether two may be one. Returns [a, b, how many across, how many up]. */
function boxes(W, H, long, ok, like) {
  const done = new Uint8Array(W * H), out = []; for (let b = 0; b < H; b++) for (let a = 0; a < W; a++) {
    const o = b * W + a, free = (x, y) => x < W && y < H && !done[y * W + x] && ok(y * W + x) && like(o, y * W + x); if (done[o] || !ok(o)) continue;
    let u = 1, v = 1; for (let more = true; more;) { more = false; if (u < long && (u <= v * 9)) { let all = true; for (let y = 0; y < v && all; y++) all = free(a + u, b + y); if (all) { u++; more = true; } } if (v < long) { let all = true; for (let x = 0; x < u && all; x++) all = free(a + x, b + v); if (all) { v++; more = true; } } }
    for (let y = 0; y < v; y++) for (let x = 0; x < u; x++) done[(b + y) * W + a + x] = 1; out.push([a, b, u, v]);
  } return out;
}
/** Houses as blocks. `step`: cells of so many pixels of PX metres; `long`: so many cells at most in a block; `full`: how much of a cell has to be covered; `tall`: how much heights may differ. */
function masses(houses, look, { step, long, full, tall, least }) {
  const out = [], tiles = new Map(); for (const h of houses) { let x = 0, y = 0; const n = h.ring.length / 2; for (let q = 0; q < n; q++) { x += h.ring[q * 2] / n; y += h.ring[q * 2 + 1] / n; } h.x = x; h.y = y; const k = floor(x / 500) + '_' + floor(y / 500); if (!tiles.has(k)) tiles.set(k, []); tiles.get(k).push(h); }
  for (const list of tiles.values()) {
    const bins = new Float64Array(90); for (const { ring } of list) for (let q = 0, n = ring.length; q < n; q += 2) { const dx = ring[(q + 2) % n] - ring[q], dy = ring[(q + 3) % n] - ring[q + 1], l = hypot(dx, dy); if (l > 3) bins[(round(Math.atan2(dy, dx) * 180 / Math.PI) % 90 + 90) % 90] += l * l; }
    let way = 0, most = -1; for (let k = 0; k < 90; k++) { let s = 0; for (let e = -3; e <= 3; e++) s += bins[(k + e + 90) % 90]; if (s > most) { most = s; way = k; } }
    const turn = way * Math.PI / 180, c = Math.cos(turn), s = Math.sin(turn); let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const h of list) { h.r = []; for (let q = 0; q < h.ring.length; q += 2) { const u = h.ring[q] * c + h.ring[q + 1] * s, v = h.ring[q + 1] * c - h.ring[q] * s; h.r.push(u, v); x0 = min(x0, u); x1 = max(x1, u); y0 = min(y0, v); y1 = max(y1, v); } }
    const cell = step * PX, W = ceil((x1 - x0) / cell) + 1, H = ceil((y1 - y0) / cell) + 1, w = W * step, map = new Int32Array(w * H * step).fill(-1); if (W * H > 1e6) continue;
    list.forEach((h, k) => { const r = h.r; let lo = 1e9, hi = -1e9; for (let q = 1; q < r.length; q += 2) { lo = min(lo, r[q]); hi = max(hi, r[q]); } for (let b = max(0, floor((lo - y0) / PX)); b <= (hi - y0) / PX; b++) { const y = y0 + (b + .5) * PX, cuts = []; for (let q = 0, n = r.length; q < n; q += 2) { const e = (q + 2) % n; if (r[q + 1] > y !== r[e + 1] > y) cuts.push(r[q] + (r[e] - r[q]) * (y - r[q + 1]) / (r[e + 1] - r[q + 1])); } cuts.sort((a, b) => a - b); for (let q = 0; q + 1 < cuts.length; q += 2) for (let a = max(0, ceil((cuts[q] - x0) / PX - .5)); a <= (cuts[q + 1] - x0) / PX - .5; a++) { const o = b * w + a; if (map[o] < 0 || list[map[o]].h < h.h) map[o] = k; } } });
    const some = new Float32Array(W * H), high = new Float32Array(W * H); for (let b = 0; b < H * step; b++) for (let a = 0; a < w; a++) { const k = map[b * w + a]; if (k >= 0) { const o = floor(b / step) * W + floor(a / step); some[o]++; high[o] += list[k].h; } } for (let o = 0; o < W * H; o++) { if (some[o]) high[o] /= some[o]; some[o] /= step * step; }
    for (const [a, b, u, v] of boxes(W, H, long, o => some[o] >= full, (p, q) => abs(high[p] - high[q]) <= tall)) {
      let A0 = 1e9, A1 = -1, B0 = 1e9, B1 = -1, n = 0, up = 0; const cols = new Uint16Array(u * step), rows = new Uint16Array(v * step), who = []; for (let y = 0; y < v * step; y++) for (let x = 0; x < u * step; x++) { const k = map[(b * step + y) * w + a * step + x]; if (k >= 0) { n++; up += list[k].h; cols[x]++; rows[y]++; if (n % 7 === 1) who.push(k); } }
      for (let x = 0; x < cols.length; x++) if (cols[x] > v * step * .3) { A0 = min(A0, x); A1 = x; } for (let y = 0; y < rows.length; y++) if (rows[y] > u * step * .3) { B0 = min(B0, y); B1 = y; } if (A1 < 0 || B1 < 0) continue;
      const U0 = x0 + (a * step + A0) * PX, U1 = x0 + (a * step + A1 + 1) * PX, V0 = y0 + (b * step + B0) * PX, V1 = y0 + (b * step + B1 + 1) * PX, mu = (U0 + U1) / 2, mv = (V0 + V1) / 2, x = mu * c - mv * s, y = mu * s + mv * c; if (x < 0 || y < 0 || x >= SIDE || y >= SIDE || (U1 - U0) * (V1 - V0) < least) continue;
      let R = 0, G = 0, B = 0, m = 0; for (let y = floor(A0 / 2) * 0 + B0; y <= B1; y += 2) for (let x = A0; x <= A1; x += 2) if (map[(b * step + y) * w + a * step + x] >= 0) { const p = x0 + (a * step + x + .5) * PX, q = y0 + (b * step + y + .5) * PX, t = look.at(p * c - q * s, p * s + q * c); R += t[0]; G += t[1]; B += t[2]; m++; }
      out.push([x, y, (U1 - U0) / 2, (V1 - V0) / 2, turn, up / n, pack(m ? [R / m, G / m, B / m] : [120, 118, 114]), pack(list[who[floor(luck(x, y) * who.length)]].wall)]);
    }
  } return out;
}

/** Where crowns are, in cells of 4 m: from the city's list of trees, and outside the city from the photo, by the rule of suburb-trees.js. */
function crowns(look, trees, i, j) {
  const N = 500, R = 5, M = N + 2 * R, P = SIDE / N, W = M + 1, sum = () => new Float64Array(W * W), L = new Float32Array(M * M), G = new Float32Array(M * M), a = sum(), b = sum(), c = sum(), d = sum(), f = sum(), out = new Uint8Array(N * N);
  if (trees) for (let k = 0; k < trees.n; k++) { const x = trees.x[k] / 4096 * SIDE, y = trees.y[k] / 4096 * SIDE, r = max(2.2, (trees.kind[k] & 15) * .5 + .6); for (let q = max(0, floor((y - r) / P + .5)); q < min(N, (y + r) / P + .5); q++) for (let p = max(0, floor((x - r) / P + .5)); p < min(N, (x + r) / P + .5); p++) if (hypot((p + .5) * P - x, (q + .5) * P - y) <= r + 1) out[q * N + p] = 1; }
  if (!look.fine) return out;
  const v = new Float32Array(M * M * 3); for (let y = 0, k = 0; y < M; y++) for (let x = 0; x < M; x++, k += 3) { const t = look.at((x - R + .5) * P, (y - R + .5) * P).map(v => 255 * (v / 255) ** .92), l = .3 * t[0] + .59 * t[1] + .11 * t[2]; v[k] = (l + (t[0] - l) * 1.22) * 1.02; v[k + 1] = l + (t[1] - l) * 1.22; v[k + 2] = (l + (t[2] - l) * 1.22) * .95; }
  for (let y = 0, k = 0; y < M; y++) { let p = 0, q = 0, r = 0, s = 0, t = 0; for (let x = 0; x < M; x++, k++) { const [r0, g, b0] = [v[k * 3], v[k * 3 + 1], v[k * 3 + 2]], l = L[k] = .3 * r0 + .59 * g + .11 * b0, e = G[k] = g - (r0 + b0) / 2, o = (y + 1) * W + x + 1; p += l; q += l * l; r += e; s += r0 - b0; t += (r0 - b0) ** 2; d[o] = d[o - W] + s; f[o] = f[o - W] + t; a[o] = a[o - W] + p; b[o] = b[o - W] + q; c[o] = c[o - W] + r; } }
  const mean = (s, x, y, h) => { const x0 = max(0, x - h), y0 = max(0, y - h), x1 = min(M, x + h + 1), y1 = min(M, y + h + 1); return (s[y1 * W + x1] - s[y0 * W + x1] - s[y1 * W + x0] + s[y0 * W + x0]) / ((x1 - x0) * (y1 - y0)); };
  for (let q = 0; q < N; q++) for (let p = 0; p < N; p++) { if (!outside(i * SIDE + (p + .5) * P, j * SIDE + (q + .5) * P)) continue; const x = p + R, y = q + R, k = y * M + x, l = L[k], m = mean(a, x, y, 1), green = mean(c, x, y, 1), even = l > 82 && mean(b, x, y, 2) - mean(a, x, y, 2) ** 2 < 30, motley = mean(f, x, y, 4) - mean(d, x, y, 4) ** 2 > 240; if (!even && !motley && green >= 4 && -.0338 * l + .0281 * G[k] - .0717 * m + .0734 * green + .1023 * Math.sqrt(max(0, mean(b, x, y, 1) - m * m)) + .0647 * mean(a, x, y, 4) + 9.363 * G[k] / max(l, 10) - 1.115 - .15 * max(0, l - 92) > -.1) out[q * N + p] = 1; }
  return out;
}
/** Takes away what the photo shows as crowns but lies in the water by the map's shores: reeds and green shallows. */
const shores = {}; function dry(site, map, i, j) {
  const N = 500, files = [abs(i + .5) < 23.5 && j > -25 && j < 20 && 'base.json', !(abs(i + .5) < 22 && j > -24 && j < 19) && 'wide.json'].filter(Boolean), cuts = Array.from({ length: N }, () => []), west = i * SIDE, south = j * SIDE;
  for (const f of files) for (const r of shores[f] ||= JSON.parse(fs.readFileSync(`${site}/${f}`)).land.flat().map(r => { const out = new Float32Array(r.length); for (let q = 0, x = 0, y = 0; q < r.length; q += 2) { out[q] = (x += r[q]) / 10; out[q + 1] = (y += r[q + 1]) / 10; } return out; })) for (let q = 0, n = r.length, p = n - 2; q < n; p = q, q += 2) { const y0 = (r[p + 1] - south) / 4 - .5, y1 = (r[q + 1] - south) / 4 - .5, lo = max(0, ceil(min(y0, y1))), hi = min(N, ceil(max(y0, y1))); if (lo < hi) { const x0 = r[p] - west, k = (r[q] - r[p]) / (y1 - y0); for (let row = lo; row < hi; row++) cuts[row].push(x0 + (row - y0) * k); } }
  for (let y = 0; y < N; y++) { const c = cuts[y].sort((a, b) => a - b); let q = 0; for (let x = 0; x < N; x++) { while (q < c.length && c[q] < (x + .5) * 4) q++; if (!(q & 1)) map[y * N + x] = 0; } } return map;
}
/** Crowns as clumps, `step` x 4 m to a cell. */
function clumps(map, look, step, long, full, least) {
  const N = 500, W = floor(N / step), some = new Float32Array(W * W); for (let y = 0; y < W * step; y++) for (let x = 0; x < W * step; x++) some[floor(y / step) * W + floor(x / step)] += map[y * N + x] / step / step;
  return boxes(W, W, long, o => some[o] >= full, () => true).map(([a, b, u, v]) => {
    let n = 0, R = 0, G = 0, B = 0, x0 = 1e9, x1 = -1, y0 = 1e9, y1 = -1; for (let y = b * step; y < (b + v) * step; y++) for (let x = a * step; x < (a + u) * step; x++) if (map[y * N + x]) { const t = look.at((x + .5) * 4, (y + .5) * 4); R += t[0]; G += t[1]; B += t[2]; n++; x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y); }
    const x = (x0 + x1 + 1) * 2, y = (y0 + y1 + 1) * 2, l = luck(x, y), big = min(1, (u + v) * step / 12); return [x, y, (x1 - x0 + 1) * 2, (y1 - y0 + 1) * 2, (l - .5) * .7 + Math.PI, 7 + 5 * big + 5 * luck(y, x), pack([R / n, G / n, B / n]), 1];
  }).filter(c => c[2] * c[3] * 4 >= least);
}

const NEAR = { step: 3, long: 7, full: .42, tall: 2, least: 45 }, FAR = { step: 8, long: 5, full: .3, tall: 5, least: 150 }, GROSS = { step: 16, long: 4, full: .25, tall: 8, least: 500 };   // `least`: square metres, smaller ones are left out
async function square(work, site, i, j, own, looks) {
  const k = i + '_' + j, look = photo(work, i, j); if (!look) return null; const houses = [], { d, m, t } = own; if (d) houses.push(...inCity(read(await unzip(d)), looks.palette)); if (m) houses.push(...beyond(await unzip(m)));
  const low = houses.filter(h => h.h > 2.2 && h.h <= 18 && h.ring.length >= 6 && area(h.ring) > 24), map = dry(site, crowns(look, t && felled(await unzip(t)), i, j), i, j);
  return [look.fine ? masses(low.filter(h => h.h <= 13 && area(h.ring) <= 250), look, NEAR) : [], look.fine ? clumps(map, look, 3, 3, .45, 130) : [], masses(low, look, FAR), clumps(map, look, 5, 3, .4, 350), masses(low, look, GROSS), clumps(map, look, 12, 3, .4, 1500)];
}

const [work, site, ...only] = isMainThread ? process.argv.slice(2) : workerData.args;
if (isMainThread) {
  const all = new Set([...fs.readdirSync(site + '/d'), ...fs.readdirSync(site + '/m'), ...fs.readdirSync(site + '/t')].map(f => f.replace('.json', '')).filter(k => { const [a, b] = k.split('_').map(Number); return !only.length ? hypot((a + .5) * 12, (b + .5) * 12) < 62 : only.includes(k); })), list = [...all], cores = 4; fs.mkdirSync(site + '/x', { recursive: true }); let bytes = 0, sum = [0, 0, 0, 0, 0, 0];
  await Promise.all(Array.from({ length: cores }, () => new Promise((ok, no) => { const w = new Worker(new URL(import.meta.url), { workerData: { args: [work, site] } }), next = () => w.postMessage(list.pop() || null); w.on('message', v => { bytes += v.size; v.sum.forEach((n, q) => sum[q] += n); next(); }); w.on('error', no); w.on('exit', ok); next(); })));
  const kept = fs.readdirSync(site + '/x').map(f => f.slice(0, -4)).sort(), index = JSON.parse(fs.readFileSync(site + '/index.json')); index.x = kept; fs.writeFileSync(site + '/index.json', JSON.stringify(index)); console.log(`${kept.length} files, ${(bytes / 1e6).toFixed(1)} MB; near ${sum[0]} blocks, ${sum[1]} clumps; far ${sum[2]} and ${sum[3]}; gross ${sum[4]} and ${sum[5]}`);
} else {
  const looks = JSON.parse(fs.readFileSync(site + '/looks.json')), file = (kind, a, b) => { const f = `${site}/${kind}/${a}_${b}.json`; return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f)) : {}; };
  parentPort.on('message', async f => {
    if (!f) return parentPort.close(); const [I, J] = f.split('_').map(Number), d = file('d', I, J), m = file('m', I, J), t = file('t', I, J), head = [], rows = [], sum = [0, 0, 0, 0, 0, 0];
    for (let j = J * 6; j < J * 6 + 6; j++) for (let i = I * 6; i < I * 6 + 6; i++) { const k = i + '_' + j, all = d[k] || m[k] || t[k] ? await square(work, site, i, j, { d: d[k], m: m[k], t: t[k] }, looks) : null; for (let q = 0; q < 6; q++) { const l = all?.[q] || []; head.push(l.length); sum[q] += l.length; l.sort((a, b) => floor(a[1] / 125) - floor(b[1] / 125) || a[0] - b[0]); rows.push(...l); } }
    let size = 0; for (const [q, name] of [[0, 'n'], [2, 'f'], [4, 'g']]) {
      const list = []; let from = 0; head.forEach((v, h) => { if (h % 6 === q || h % 6 === q + 1) for (let e = from; e < from + v; e++) list.push(rows[e]); from += v; }); const n = list.length; if (!n) { fs.rmSync(`${site}/x/${f}${name}.bin`, { force: true }); continue; }
      const out = Buffer.alloc(288 + n * 12); head.filter((v, h) => h % 6 === q || h % 6 === q + 1).forEach((v, h) => out.writeUInt32LE(v, h * 4)); let at = 288; const byte = v => out[at++] = max(0, min(255, round(v))), two = of => { const v = list.map(of); for (const w of v) out[at++] = w & 255; for (const w of v) out[at++] = w >> 8; };
      two(r => min(65535, round(r[0] / SIDE * 65536))); two(r => min(65535, round(r[1] / SIDE * 65536))); for (const r of list) byte(max(1, r[2] * 2)); for (const r of list) byte(max(1, r[3] * 2)); for (const r of list) out[at++] = round(r[4] / Math.PI * 256) & 255; for (const r of list) byte(r[5] * 5); two(r => r[6]); two(r => r[7]);
      const z = zlib.deflateRawSync(out, { level: 9 }); fs.writeFileSync(`${site}/x/${f}${name}.bin`, z); size += z.length;
    } parentPort.postMessage({ size, sum });
  });
}
