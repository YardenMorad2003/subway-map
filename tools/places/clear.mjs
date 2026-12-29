// Takes the city's plain shapes out of site/data/d/ where squares.json has something better: the Washington Arch, kiosks, the Parachute Jump.   node tools/places/clear.mjs site/data
// gone.json, written by build.py, lists places as [x, y, metres]: a building whose first corner lies there goes. A second argument names another list of such places (tools/icons/clear.py). Safe to run again; needed again after tools/shapes/pack.py.
import fs from 'fs'; import zlib from 'zlib'; import { read } from '../../site/js/shapes.js';
const site = process.argv[2], gone = process.argv[3] ? JSON.parse(fs.readFileSync(process.argv[3])) : JSON.parse(fs.readFileSync(new URL('gone.json', import.meta.url))).buildings, CELL = 2000, files = new Map();
for (const [x, y] of gone) for (const [u, v] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) { const i = Math.floor((x + u * 30) / CELL), j = Math.floor((y + v * 30) / CELL), f = `${site}/d/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`; if (!files.has(f)) files.set(f, new Set()); files.get(f).add(i + '_' + j); }
const two = a => { const n = a.length, b = new Uint8Array(n * 2); for (let i = 0; i < n; i++) { b[i] = a[i] & 255; b[i + n] = a[i] >> 8 & 255; } return b; }, signed = a => two(a.map(v => v < 0 ? -v * 2 - 1 : v * 2));
for (const [file, squares] of files) {
  if (!fs.existsSync(file)) continue; const all = JSON.parse(fs.readFileSync(file)); let changed = false;
  for (const k of squares) {
    if (!all[k]) continue; const raw = new Uint8Array(zlib.inflateRawSync(Buffer.from(all[k], 'base64'))), d = read(raw), [ox, oy] = k.split('_').map(v => v * CELL), o = Object.fromEntries(Object.keys(d).map(q => [q, []])), edge = []; let r = 0, c = 0, f = 0, s = 0, t = 0, bx = 0, by = 0, lx = 0, ly = 0, out = 0, house = 0;
    for (let b = 0; b < d.roofs.length; b++) {
      bx += d.x[c]; by += d.y[c]; const X = ox + bx / 10, Y = oy + by / 10, drop = gone.some(g => Math.hypot(g[0] - X, g[1] - Y) < g[2]), r0 = r, put = (name, i) => drop || o[name].push(d[name][i]); if (drop) { out++; console.log(k, 'without the building at', X.toFixed(1), Y.toFixed(1)); }
      for (const n of ['roofs', 'wall', 'face', 'many', 'small']) put(n, b); if (d.style.length) { put('style', b); if (d.style[b] > 127) put('row', house++); }
      for (; r < r0 + d.roofs[b]; r++) {
        for (const n of ['n', 'top', 'kind']) put(n, r); if (d.kind[r] & 7) { put('eaves', s); put('rise', s); s++; }
        for (let q = 0; q < d.n[r]; q++, c++) { const w = d.edge[c >> 2] >> (c & 3) * 2 & 3, first = !q && r === r0; if (!drop) { o.x.push(first ? bx - lx : d.x[c]); o.y.push(first ? by - ly : d.y[c]); edge.push(w); } if (w === 2) { put('foot', f); f++; } }
      }
      for (const e = t + d.many[b]; t < e; t++) for (const n of ['on', 'tx', 'ty', 'w', 'd', 'turn', 'h']) put(n, t);
      if (!drop) { lx = bx; ly = by; }
    }
    if (!out) continue; if (!o.roofs.length) { delete all[k]; changed = true; const list = JSON.parse(fs.readFileSync(`${site}/index.json`)); list.d = list.d.filter(q => q !== k); fs.writeFileSync(`${site}/index.json`, JSON.stringify(list)); continue; }   // nothing is left there
    const packed = new Uint8Array(Math.ceil(edge.length / 4)); edge.forEach((w, i) => packed[i >> 2] |= w << (i & 3) * 2); const head = new Uint32Array(raw.slice(0, 28).buffer); head.set([o.roofs.length, o.n.length, o.x.length, o.eaves.length, o.foot.length, o.on.length, d.style.length ? o.row.length + 1 : 0]); const u = Uint8Array.from;
    const bytes = Buffer.concat([new Uint8Array(head.buffer), ...['roofs', 'wall', 'face', 'many', 'small'].map(n => u.call(Uint8Array, o[n])), two(o.n), two(o.top), u.call(Uint8Array, o.kind), signed(o.x), signed(o.y), packed, two(o.foot), two(o.eaves), u.call(Uint8Array, o.rise), u.call(Uint8Array, o.on), signed(o.tx), signed(o.ty), ...['w', 'd', 'turn', 'h', 'style', 'row'].map(n => u.call(Uint8Array, o[n]))]);
    const again = read(new Uint8Array(bytes)); if (again.roofs.length !== d.roofs.length - out) throw new Error(k + ' was not packed as expected'); all[k] = zlib.deflateRawSync(bytes, { level: 9 }).toString('base64'); changed = true;
  }
  if (changed) fs.writeFileSync(file, JSON.stringify(all));
}
