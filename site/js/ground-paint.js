// What the city's lists know about the ground, painted into its photo before it goes to the graphics card (earth-worker.js; computers only): backyard and public pools, parking lots as they were in 2024, community gardens.
// The data, site/data/y/, comes from tools/opendata/ground.py, whose header describes the bytes. No triangle and no draw call is spent on any of this.
export const [POOL, ROUND, LOT, BED, PLOT] = [0, 1, 2, 3, 4]; const CELL = 2000, TILE = 500, files = new Map();

/** Reads a square: for each of its 16 tiles a list of [kind, own number, rings], each ring [x, y, x, y ...] in metres from the tile's corner. */
export function read(b) {
  let at = 0; const next = () => { let v = 0, m = 1, c; do { c = b[at++]; v += (c & 127) * m; m *= 128; } while (c > 127); return v & 1 ? -(v + 1) / 2 : v / 2; }, out = [];
  for (let t = 0; t < 16; t++) { let x = 0, y = 0; const l = []; for (let n = next(); n > 0; n--) { const kind = next(), own = next(), rings = []; for (let r = next(); r > 0; r--) { const ring = []; for (let c = next(); c > 0; c--) { x += next(); y += next(); ring.push(x / 10, y / 10); } rings.push(ring); } l.push([kind, own, rings]); } out.push(l); }
  return out;
}
const unzip = async text => new Uint8Array(await new Response(new Blob([Uint8Array.from(atob(text), c => c.charCodeAt(0))]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer());
/** The square (i, j), kept: neighbouring pieces ask for the same one. */
function square(base, i, j) {
  const key = i + '_' + j, name = `${Math.floor(i / 3)}_${Math.floor(j / 3)}`; let v = files.get(key); if (v) return v; let f = files.get(name + '.json');
  if (!f) { f = fetch(`${base}${name}.json`).then(r => r.ok ? r.json() : {}).catch(() => { files.delete(name + '.json'); return {}; }); files.set(name + '.json', f); }
  v = f.then(all => all[key] ? unzip(all[key]).then(read) : null); files.set(key, v); if (files.size > 60) files.delete(files.keys().next().value); return v;
}
/** The pools of a square as rings in metres from its corner, for yards.js. */
export async function ponds(base, cell) { const [i, j] = cell.split('_').map(Number), s = await square(base, i, j).catch(() => null); return (s || []).flatMap((l, t) => l.filter(p => p[0] < LOT).map(p => p[2][0].map((v, q) => v + TILE * (q & 1 ? t >> 2 : t & 3)))); }
/** What lies in a piece of the photo, `side` pixels wide: [kind, own number, rings in pixels, pixels to a metre]. */
export async function known(base, [west, north, size], side) {
  const i = Math.floor(west / TILE), j = Math.floor((north - .5) / TILE), s = await square(base, Math.floor(i / 4), Math.floor(j / 4)), k = side / size, x = west - i * TILE, y = north - j * TILE, out = [];
  for (const [kind, own, rings] of s?.[(i - Math.floor(i / 4) * 4) + 4 * (j - Math.floor(j / 4) * 4)] || []) {
    const r = rings[0], rim = kind < LOT ? 2 : 0; let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (let q = 0; q < r.length; q += 2) { a = Math.min(a, r[q]); c = Math.max(c, r[q]); b = Math.min(b, r[q + 1]); d = Math.max(d, r[q + 1]); }
    if (a - rim > x + size || c + rim < x || b - rim > y || d + rim < y - size) continue; out.push([kind, own, rings.map(r => r.map((v, q) => q & 1 ? (y - v) * k : (v - x) * k)), k]);
  }
  return out;
}

const path = (on, rings, dx = 0, dy = 0) => { on.beginPath(); for (const r of rings) { for (let q = 0; q < r.length; q += 2) on[q ? 'lineTo' : 'moveTo'](r[q] + dx, r[q + 1] + dy); on.closePath(); } };
const WATER = [[96, 172, 190], [84, 158, 184], [110, 184, 196], [76, 146, 178], [104, 176, 184], [70, 150, 168]], rgb = (c, f, a = 1) => `rgba(${c.map(v => Math.min(255, v * f) | 0).join(', ')}, ${a})`;
/** Pools: a pale rim, water that is deeper at one end, the shade of the edge towards the sun. One that stands on the ground has a white wall and throws a shadow to the north. */
export function pools(on, list) {
  on.save(); on.lineJoin = 'round';
  for (const [kind, own, rings, k] of list) {
    const r = rings[0], tone = WATER[own % WATER.length], up = kind === ROUND; let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (let q = 0; q < r.length; q += 2) { a = Math.min(a, r[q]); c = Math.max(c, r[q]); b = Math.min(b, r[q + 1]); d = Math.max(d, r[q + 1]); }
    if (up) { path(on, rings, .15 * k, -1.0 * k); on.fillStyle = 'rgba(24, 26, 30, .42)'; on.fill(); }
    path(on, rings); on.strokeStyle = up ? 'rgba(226, 228, 226, .95)' : `rgba(${206 - own % 5 * 7}, ${198 - own % 5 * 8}, ${184 - own % 5 * 9}, .85)`; on.lineWidth = Math.max(up ? .45 * k : (own & 8 ? 1.7 : 1.1) * k, .7); on.stroke();
    const long = c - a > d - b, turn = own & 1, g = up ? on.createRadialGradient((a + c) / 2, (b + d) / 2, 0, (a + c) / 2, (b + d) / 2, (c - a) / 2) : on.createLinearGradient(...long ? [turn ? c : a, 0, turn ? a : c, 0] : [0, turn ? d : b, 0, turn ? b : d]);
    g.addColorStop(0, rgb(tone, up ? .96 : 1.10)); g.addColorStop(up ? .8 : .45, rgb(tone, 1)); g.addColorStop(1, rgb(tone, up ? 1.08 : .74)); path(on, rings); on.fillStyle = g; on.fill();
    if (k > 1.5) { on.save(); path(on, rings); on.clip(); path(on, rings, 0, .5 * k); on.strokeStyle = 'rgba(18, 62, 84, .34)'; on.lineWidth = .9 * k; on.stroke();   // the edge in the south shades the water beside it
      if (k > 4 && !up) { on.fillStyle = 'rgba(228, 226, 218, .8)'; const s = .55 * k, x = long ? turn ? a + s : c - s : (a + c) / 2, y = long ? (b + d) / 2 : turn ? b + s : d - s; for (let n = 0; n < 3; n++) { on.globalAlpha = .75 - .2 * n; long ? on.fillRect(turn ? a + n * .35 * k : c - (n + 1) * .35 * k, y - .9 * k, .30 * k, 1.8 * k) : on.fillRect(x - .9 * k, turn ? b + n * .35 * k : d - (n + 1) * .35 * k, 1.8 * k, .30 * k); } on.globalAlpha = 1; }   // steps at the shallow end
      on.restore(); }
  }
  on.restore();
}
