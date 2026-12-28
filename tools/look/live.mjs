// Keeps the real app open in a browser without a screen and takes pictures on command, which is much faster than starting it each time. Needs playwright and a server for site/.
//   BASE=http://localhost:8080 LIVE=/tmp/live node tools/look/live.mjs &      (W, H, DPR: size of the picture; AT: the time shown, in unix seconds, for example 1797986000 for night; PHONE=1: as on a phone)
//   LIVE=/tmp/live python3 tools/look/go.py '{"views": [[x, y, h, D, az, polar]], "out": "/tmp/a"}'      (see go.py; "shot": "/tmp/b.jpg" also takes the whole page, with its buttons and labels)
import { createRequire } from 'module'; import fs from 'fs'; const { chromium } = createRequire('/opt/')('playwright');
const W = +(process.env.W || 1200), H = +(process.env.H || 800), dir = (process.env.LIVE || '/tmp/live').replace(/\/$/, '') + '/', AT = process.env.AT || 1797960600;
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
let p, log = []; const open = async () => { if (p) await p.close(); log = []; p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: +(process.env.DPR || 1), ...(process.env.PHONE ? { isMobile: true, hasTouch: true } : {}) }); p.on('pageerror', e => log.push('PAGEERROR ' + e.message)); p.on('console', m => { if (m.type() === 'error' || m.type() === 'warning' || /shader|THREE/i.test(m.text())) log.push(m.text().slice(0, 1800)); });
  await p.goto(`${process.env.BASE || 'http://localhost:8080'}/?still&at=${AT}`, { waitUntil: 'load' }); await p.waitForFunction('window.subway && window.subway.city.icons.children.length > 3', null, { timeout: 40000 }); }; await open();
// While the city comes in the screen is not drawn, only what other pictures are made of: drawing without a graphics card takes a second or more a time.
const settle = async () => { await p.evaluate(() => { const r = window.subway.renderer; r.draw ??= r.render; r.render = (...a) => { if (r.getRenderTarget()) r.draw(...a); }; window.subway.city.fronts.eye ??= window.subway.camera; }); for (let i = 0, calm = 0; i < 80 && calm < 5; i++) { await p.waitForTimeout(150); const busy = await p.evaluate(() => { const s = window.subway, c = s.city; let w = c.jobs.size + (c.earth?.waiting ?? 0) + (c.famous?.waiting ?? 0) + (c.shops?.waiting ? 1 : 0) + (c.fronts?.object.visible && (!c.fronts.ready || c.shops && !c.shops.near.value) ? 1 : 0); for (const q of c.cells.values()) w += q.wait; const n = w || c.changed || c.lanes?.changed || c.trees?.changed; s.frame(performance.now(), true); c.changed = false; if (c.trees) c.trees.changed = false; return !!n; }); calm = busy ? 0 : calm + 1; } await p.evaluate(() => { const r = window.subway.renderer; r.render = r.draw; }); };
for (const d of ['in', 'out']) fs.mkdirSync(dir + d, { recursive: true }); fs.writeFileSync(dir + 'ready', '1'); let last = Date.now();
while (Date.now() - last < 3600e3) {
  const f = fs.readdirSync(dir + 'in').filter(v => v.endsWith('.json')).sort()[0]; if (!f) { await new Promise(r => setTimeout(r, 120)); continue; } last = Date.now(); const job = JSON.parse(fs.readFileSync(dir + 'in/' + f)); fs.unlinkSync(dir + 'in/' + f); let out = '';
  try {
    if (job.reload) await open(); if (job.eval) out += JSON.stringify(await p.evaluate(job.eval)) + '\n';
    for (const [k, v] of (job.views || []).entries()) { await p.evaluate(v => { const s = window.subway; s.look(v[0], v[1], v[3], v[4], v[5], v[2]); s.frame(performance.now(), true); }, v); await settle(); const u = await p.evaluate(() => { const s = window.subway; s.frame(performance.now() + 500, true); s.frame(performance.now() + 900, true); const i = s.renderer.info.render; return [s.renderer.domElement.toDataURL('image/jpeg', .93), i.triangles, i.calls]; }); fs.writeFileSync(`${job.out}${job.views.length > 1 ? k : ''}.jpg`, Buffer.from(u[0].split(',')[1], 'base64')); out += `${k}: ${u[1]} triangles, ${u[2]} calls\n`; }
    if (job.shot) await p.screenshot({ path: job.shot, type: 'jpeg', quality: 90, timeout: 60000 });
    if (job.after) out += JSON.stringify(await p.evaluate(job.after)) + '\n';
  } catch (e) { out += 'FAILED ' + e.message.slice(0, 1500); }
  out += log.splice(0).slice(0, 12).join('\n'); fs.writeFileSync(dir + 'out.tmp', out); fs.renameSync(dir + 'out.tmp', dir + 'out/' + f.replace('.json', '.txt'));
}
await b.close();
