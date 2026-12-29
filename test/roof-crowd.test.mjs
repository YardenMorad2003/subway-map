// Made-up machines on large bare roofs (site/js/roof-crowd.js): they stand on their roof, away from what the laser scan found, and come out the same each time.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'fs';
import { read, unzip, city } from '../site/js/shapes.js';
import { crowd, LEAST } from '../site/js/roof-crowd.js';

const json = f => JSON.parse(fs.readFileSync(new URL('../site/data/' + f, import.meta.url)));
const inside = (X, Y, x, y) => { let on = false; for (let q = 0, m = X.length, e = m - 1; q < m; e = q++) if (Y[q] > y !== Y[e] > y && x < X[q] + (X[e] - X[q]) * (y - Y[q]) / (Y[e] - Y[q])) on = !on; return on; };
const area = (X, Y) => { let a = 0; for (let q = 0, m = X.length; q < m; q++) { const e = (q + 1) % m; a += X[q] * Y[e] - X[e] * Y[q]; } return Math.abs(a) / 200; };

test('made-up machines stand on large flat roofs, clear of what the scan found', async () => {
  const { palette } = json('looks.json'), d = read(await unzip(json('d/-1_-1.json')['-2_-1'])); let r = 0, c = 0, t = 0, bx = 0, by = 0, made = 0, large = 0;
  for (let b = 0; b < d.roofs.length; b++) {   // the same walk over the lists as in city()
    bx += d.x[c]; by += d.y[c]; const first = r, end = r + d.roofs[b], roofs = [];
    for (; r < end; r++) { const m = d.n[r], X = [], Y = []; let x = bx, y = by; for (let q = 0; q < m; q++, c++) { if (q === 3 && m === 4) { x = X[0] + X[2] - X[1] + d.x[c]; y = Y[0] + Y[2] - Y[1] + d.y[c]; } else if (q || r > first) { x += d.x[c]; y += d.y[c]; } X[q] = x; Y[q] = y; } roofs.push({ X, Y, top: d.top[r], flat: !(d.kind[r] & 7) }); }
    const scan = []; for (const e = t + d.many[b]; t < e; t++) scan.push([bx + d.tx[t], by + d.ty[t], Math.max(d.w[t], d.d[t]) * 2]);
    const kind = (palette[d.wall[b]] || palette[0])[3], out = crowd(roofs, scan, bx, by, kind); assert.deepEqual(crowd(roofs, scan, bx, by, kind), out);
    if (roofs.some(R => R.flat && area(R.X, R.Y) >= LEAST)) large++; made += out.length;
    for (const [sort, x, y, top, w, dd, , h] of out) {
      const on = roofs.filter(R => R.flat && R.top === top && inside(R.X, R.Y, x, y)); assert.ok(on.length && on.some(R => area(R.X, R.Y) >= LEAST), `building ${b}: off its roof`);
      assert.ok(sort >= 0 && sort < 7 && w >= 5 && w < 60 && dd >= 5 && dd < 60 && h > .3 && h < 4.5); for (const s of scan) assert.ok(Math.hypot(s[0] - x, s[1] - y) > s[2], `building ${b}: in a scanned thing`);
    }
  }
  assert.ok(large > 300 && made > 150 && made < large * 3, `${made} on ${large}`);
  const parts = city(d, palette, 2000), faces = parts.reduce((s, p) => s + p.index.length / 3, 0); assert.ok(faces > 1e5 && faces < 2.5e6, String(faces));
});
