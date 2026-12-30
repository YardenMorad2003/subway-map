// Streets that lost their traffic between two versions: metres of lanes for cars in every square of site/data/g/, worked out as the page does it (streets() in street-shapes.js).
//   node tools/look/lost.mjs OLD NEW       two copies of the repository; about a minute each. Prints the squares that lost more than 3 %.
import fs from 'node:fs'; import { fork } from 'node:child_process'; import { register } from 'node:module';
const [a, b, only] = process.argv.slice(2);
if (only) {
  const root = new URL(`file://${fs.realpathSync(a)}/site/`), out = {}, more = new URL('data/drives.json', root), late = fs.existsSync(more) ? JSON.parse(fs.readFileSync(more)) : {}; register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) { return s === 'three' ? { url: '${root}vendor/three.module.js', shortCircuit: true } : n(s, c); }`));
  const { streets } = await import(root + 'js/street-shapes.js'), { unzip } = await import(root + 'js/shapes.js');
  for (const f of fs.readdirSync(new URL('data/g/', root))) for (const [k, t] of Object.entries(JSON.parse(fs.readFileSync(new URL('data/g/' + f, root))))) { let n = 0; try { for (const w of streets(await unzip(t), { drives: late[k] }).ways) n += w.long * w.lanes.filter(l => !l[2]).length; } catch { continue; } out[k] = Math.round(n); }
  process.send(out);
} else {
  const [old, now] = await Promise.all([a, b].map(root => new Promise(done => fork(new URL(import.meta.url), [root, '-', 'only']).on('message', done)))), sum = o => Object.values(o).reduce((s, v) => s + v, 0);
  console.log('metres of lanes for cars:', sum(old), 'before,', sum(now), 'now'); for (const [k, v] of Object.entries(old).sort((p, q) => (now[p[0]] ?? 0) - p[1] - (now[q[0]] ?? 0) + q[1])) if ((now[k] ?? 0) < .97 * v) console.log(`  square ${k}: ${v} > ${now[k] ?? 0}`);
}
