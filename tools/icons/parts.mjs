// Cuts the drawn buildings of icons.json into files by place, for computers, in three quarters of the space and without rounding anything (see site/js/parts.js): what the first view shows is read first, the rest once that stands.
// Run by tools/first.mjs.
// It writes site/data/icons/: styles.json (the table of walls), 0.bin, 1.bin ..., and into index.json where they are: near (how many of them the first view shows), files, from (how many buildings stand in the files before), styles. The mark behind their names changes with icons.json, so that no browser mixes files of two versions.
// Phones, and a map without these files, read icons.json as before.
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib'; import { createHash } from 'node:crypto';
import { faces } from '../../site/js/shapes.js'; import { columns, part } from '../../site/js/parts.js';

// The borders lie on the lines at which tiles() in tiling.js joins thin tiles (2.8 km), so that no tile is made twice, but for the few triangles of a building that reaches across.
const inside = (x, y, x0, y0, x1, y1) => x >= x0 && x < x1 && y >= y0 && y < y1;
const PARTS = [
  (x, y) => inside(x, y, -5600, 0, 0, 2800),                                                       // Midtown south of about 52nd Street, down to 14th
  (x, y) => inside(x, y, -5600, 2800, 0, 5600),                                                    // the rest of Midtown
  (x, y) => inside(x, y, -5600, 5600, 0, 8400) || inside(x, y, -8400, 0, 2800, 5600),              // the Upper East and West Side, Long Island City, Hoboken
  (x, y) => y < 0,                                                                                 // downtown, Brooklyn, Staten Island: not in the first view, which looks north-west over Midtown
  () => true];                                                                                     // everything else
const NEAR = 3;

/** The file for some rows of icons.json and their faces. */
export function packed(list, v) {
  const { columns: S, ...more } = columns(list, v), head = Buffer.from(JSON.stringify({ list, ...more, columns: S.map(([name, size, l]) => [name, size, l.length]) })), size = Buffer.alloc(4); size.writeUInt32LE(head.length);
  return zlib.deflateRawSync(Buffer.concat([size, head, ...S.map(([, size, l]) => { const b = Buffer.alloc(l.length * size); l.forEach((v, i) => { b[i] = v & 255; if (size > 1) b[i + l.length] = v >> 8; }); return b; })]), { level: 9, memLevel: 9 });
}
/** Which rows go into which file, and the faces of each. */
export function sorted(list, v) {
  const rows = PARTS.map(() => []), runs = PARTS.map(() => []); let at = 0; for (const l of list) { const from = at, k = PARTS.findIndex(f => f(l[1], l[2])); for (let f = 0; f < l[4]; f++) at += 2 + v[at + 1] * 3; rows[k].push(l); runs[k].push(from, at); }
  return rows.map((list, k) => { const r = runs[k], own = new Int16Array(r.reduce((n, v, i) => n + (i & 1 ? v : -v), 0)); let o = 0; for (let i = 0; i < r.length; i += 2) { own.set(v.subarray(r[i], r[i + 1]), o); o += r[i + 1] - r[i]; } return { list, faces: own }; });
}
/** Writes site/data/icons/ and gives what index.json has to say about it. */
export async function parts(data) {
  const file = f => path.join(data, f), text = fs.readFileSync(file('icons.json')), raw = JSON.parse(text), mark = '?' + createHash('sha1').update(text).digest('hex').slice(0, 8), files = [], from = [], bytes = []; let n = 0;
  fs.mkdirSync(file('icons'), { recursive: true }); fs.writeFileSync(file('icons/styles.json'), JSON.stringify({ base: raw.base, styles: raw.styles }));
  for (const [k, { list, faces: own }] of sorted(raw.list, await faces(raw)).entries()) {
    const z = packed(list, own), back = await part(z); if (JSON.stringify(back.list) !== JSON.stringify(list) || Buffer.compare(Buffer.from(back.faces.buffer), Buffer.from(own.buffer))) throw new Error(`part ${k} does not come back as it was`);
    files.push(`icons/${k}.bin${mark}`); from.push(n); n += list.length; bytes.push(z.length / 1e6); fs.writeFileSync(file(`icons/${k}.bin`), z);
  }
  console.log(`${n} drawn buildings in ${files.length} files: ${bytes.map(b => b.toFixed(2)).join(', ')} MB; the first ${NEAR} come before the first picture`); return { near: NEAR, files, from, styles: 'icons/styles.json' + mark };
}
