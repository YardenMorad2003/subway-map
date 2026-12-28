// The measured outline of a building in its own axes (famous-kit.js), to draw the detail on. Prints corners [x, y] against the clock.
//   node tools/famous/outline.mjs "Flatiron" 1 20 60 90            one of data/icons.json, cut level at these heights (m)
//   node tools/famous/outline.mjs -2380.5 2210.3 60                the city's own shapes (data/d/) within 60 m of a place on the map: each roof with its height, and the first corner that famous-list.js wants under `bins`
// TURN=-29.24 (degrees) sets how the axes are turned; Manhattan's streets are the default. AT="x,y" sets another middle than the building's own.
import fs from 'fs'; import { read, unzip } from '../../site/js/shapes.js';
const data = new URL('../../site/data/', import.meta.url).pathname, turn = +(process.env.TURN || -29.24) * Math.PI / 180, c = Math.cos(turn), s = Math.sin(turn), [a, ...rest] = process.argv.slice(2), n = v => +v.toFixed(2); let mid = process.env.AT?.split(',').map(Number);
const own = (x, y) => [(x - mid[0]) * c + (y - mid[1]) * s, -(x - mid[0]) * s + (y - mid[1]) * c], area = p => p.reduce((t, q, i) => { const r = p[(i + 1) % p.length]; return t + q[0] * r[1] - r[0] * q[1]; }, 0) / 2, show = p => `${p.length} corners, ${n(Math.abs(area(p)))} m2: ${JSON.stringify((area(p) < 0 ? [...p].reverse() : p).map(q => q.map(n)))}`;
const straight = p => p.filter((q, i) => { const o = p[(i + p.length - 1) % p.length], r = p[(i + 1) % p.length], l = Math.hypot(r[0] - o[0], r[1] - o[1]); return Math.hypot(q[0] - o[0], q[1] - o[1]) > .03 && Math.abs((q[0] - o[0]) * (r[1] - o[1]) - (q[1] - o[1]) * (r[0] - o[0])) / (l || 1) > .02; });
if (isNaN(+a)) {
  const d = JSON.parse(fs.readFileSync(data + 'icons.json')), bytes = await unzip(d.data), v = new Int16Array(bytes.buffer, bytes.byteOffset, bytes.byteLength >> 1); let at = 0;
  for (const [name, x, y, high, faces] of d.list) {
    const mine = name.toLowerCase().includes(a.toLowerCase()), list = []; for (let f = 0; f < faces; f++) { const k = v[at + 1], p = []; at += 2; for (let i = 0; i < k; i++, at += 3) p.push([x + v[at] / 20, y + v[at + 1] / 20, v[at + 2] / 20]); if (mine) list.push(p); } if (!mine) continue;
    mid ||= [x, y]; const [mx, my] = mid; console.log(`${name}: middle ${mx}, ${my}, ${high} m high, turn ${n(turn * 180 / Math.PI)}`); const tops = new Map(); for (const p of list) { const h = p[0][2]; if (p.every(q => Math.abs(q[2] - h) < .06)) { const q = p.map(r => own(r[0], r[1])), m = Math.abs(area(q)); tops.set(n(h), (tops.get(n(h)) || 0) + m); } } console.log('level parts, height: m2 ', [...tops].filter(t => t[1] > 8).sort((p, q) => p[0] - q[0]).slice(0, 60).map(([h, m]) => `${h}: ${Math.round(m)}`).join(', '));
    for (const z of (rest.length ? rest : [1]).map(Number)) {
      const links = []; for (const p of list) { const cut = []; for (let i = 0; i < p.length; i++) { const q = p[i], r = p[(i + 1) % p.length]; if (q[2] > z !== r[2] > z) { const t = (z - q[2]) / (r[2] - q[2]); cut.push([...own(q[0] + (r[0] - q[0]) * t, q[1] + (r[1] - q[1]) * t), r[2] > q[2]]); } } if (cut.length === 2) { if (Math.hypot(cut[0][0] - cut[1][0], cut[0][1] - cut[1][1]) > .02) links.push(cut); } }
      console.log(`at ${z} m:`); const near = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]) < .12; while (links.length) { const [p, q] = links.pop(), ring = [p, q]; for (let go = true; go;) { go = false; for (let i = 0; i < links.length; i++) { const [e, f] = links[i], end = ring.at(-1); if (near(e, end) || near(f, end)) { ring.push(near(e, end) ? f : e); links.splice(i, 1); go = true; break; } } } if (near(ring[0], ring.at(-1))) ring.pop(); const l = straight(ring.map(r => [r[0], r[1]])); if (l.length > 1) console.log('  ' + show(l)); }
    }
  }
} else {
  const x = +a, y = +rest[0], reach = +(rest[1] || 30); mid ||= [x, y]; for (let i = Math.floor((x - reach) / 2000); i <= Math.floor((x + reach) / 2000); i++) for (let j = Math.floor((y - reach) / 2000); j <= Math.floor((y + reach) / 2000); j++) {
    const f = `${data}d/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`; if (!fs.existsSync(f)) continue; const raw = JSON.parse(fs.readFileSync(f))[i + '_' + j]; if (!raw) continue; const d = read(await unzip(raw)); let r = 0, k = 0, bx = 0, by = 0, fo = 0;
    for (let b = 0; b < d.roofs.length; b++) {
      bx += d.x[k]; by += d.y[k]; const first = r, end = r + d.roofs[b], roofs = []; for (; r < end; r++) { const m = d.n[r], p = []; let px = bx, py = by; for (let q = 0; q < m; q++, k++) { if (q === 3 && m === 4) { px = p[0][0] + p[2][0] - p[1][0] + d.x[k]; py = p[0][1] + p[2][1] - p[1][1] + d.y[k]; } else if (q || r > first) { px += d.x[k]; py += d.y[k]; } if ((d.edge[k >> 2] >> (k & 3) * 2 & 3) === 2) fo++; p.push([px, py]); } roofs.push([d.top[r] / 10, p.map(q => [i * 2000 + q[0] / 10, j * 2000 + q[1] / 10])]); }
      if (!roofs.some(([, p]) => p.some(q => Math.hypot(q[0] - x, q[1] - y) < reach))) continue; console.log(`bin [${n(i * 2000 + bx / 10)}, ${n(j * 2000 + by / 10)}]`); for (const [h, p] of roofs) console.log(`  roof at ${h} m, ${show(straight(p.map(q => own(q[0], q[1]))))}`);
    }
  }
}
