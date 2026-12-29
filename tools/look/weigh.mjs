// What a view costs, in seconds instead of minutes, because nothing is painted: the triangles that each part of the map sends to the graphics card.
//   node tools/look/weigh.mjs '[x, y, h, D, az, polar]' ...      thousands of triangles over six pictures, and each part's share for the view and for shadows, with draw calls. The goal is 1200 on average and 1800 at the worst.
//   node tools/look/weigh.mjs --missing 10 [--seed 1]            looks along random streets, with and without leaving out what the houses hide (hidden.js): no pixel may change, so this one does paint. With views, it looks at those instead.
// BASE is the address of the site, http://localhost:8080 if not given. --phone for a phone. Needs playwright. Places are written as for go.py.
import { createRequire } from 'module'; const { chromium } = createRequire(process.env.NODE_PATH ? process.env.NODE_PATH + '/' : '/opt/')('playwright');
const a = process.argv.slice(2), take = name => { const i = a.indexOf('--' + name); return i < 0 ? null : a.splice(i, 2)[1]; }, missing = +take('missing') || 0, seed = +take('seed') || 1, phone = a.includes('--phone'), views = a.filter(v => v[0] === '[').map(v => JSON.parse(v));
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), size = phone ? { width: 390, height: 760 } : missing ? { width: 640, height: 420 } : { width: 1200, height: 800 };
const p = await b.newPage({ viewport: size, ...(phone ? { isMobile: true, hasTouch: true } : {}) }); p.on('pageerror', e => console.log('page error: ' + e.message)); p.on('console', m => { if (m.type() === 'error') console.log(m.text().slice(0, 300)); });
await p.goto(`${process.env.BASE || 'http://localhost:8080'}/?still&at=1797960600${process.env.MORE || ""}`); await p.waitForFunction('window.subway && window.subway.city.icons.children.length > 3', null, { timeout: 60000 });
await p.evaluate(() => { const gl = window.subway.renderer.getContext(); window.paint = on => { for (const k of ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced']) if (on) delete gl[k]; else gl[k] = () => {}; }; window.paint(false); });
const go = async v => {
  await p.evaluate(v => { const s = window.subway; s.look(v[0], v[1], v[3], v[4], v[5], v[2]); s.frame(performance.now(), true); }, v);
  for (let i = 0, calm = 0; i < 300 && calm < 4; i++) { await p.waitForTimeout(100); const busy = await p.evaluate(() => { const s = window.subway, c = s.city, on = c.jobs.size || c.earth?.waiting || [...c.cells.values()].some(q => q.wait) || c.changed || c.lanes.changed || c.trees.changed; s.frame(performance.now(), true); c.changed = c.trees.changed = false; return !!on; }); calm = busy ? 0 : calm + 1; }
  for (let i = 0; i < 400 && await p.evaluate(() => { const s = window.subway; s.frame(performance.now()); return s.ready.dim || s.ready.queue > 0; }); i++) await p.waitForTimeout(50);   // until all of it is on the graphics card, or only a part would be counted, and shadows many times over
};
for (const v of missing ? [] : views) {
  await go(v); const { all, parts } = await p.evaluate(() => {
    const s = window.subway, c = s.city, R = s.renderer, out = {}, known = new Map(), all = [], draw = R.renderBufferDirect.bind(R); let at = performance.now() + 1e4;
    const name = o => { const path = []; for (let q = o; q?.parent; q = q.parent) { let n = q.name || q.type; for (const [k, v] of [...Object.entries(c), ...Object.entries(s.tracks), ...Object.entries(s.trains)]) if (v === q || v?.object === q) n = k; path.unshift(q === s.tracks.object ? 'tracks' : q === s.trains.object ? 'trains' : q === c.object ? 'city' : n); } return path.join('/'); };
    R.renderBufferDirect = (camera, scene, g, m, o, group) => { const was = R.info.render.triangles; draw(camera, scene, g, m, o, group); if (!known.has(o)) known.set(o, name(o)); const e = out[known.get(o)] ||= [0, 0, 0]; e[camera.isOrthographicCamera ? 1 : 0] += (R.info.render.triangles - was) / 6e3; e[2] += 1 / 6; };
    for (let i = 0; i < 6; i++) { s.frame(at += 40); all.push(R.info.render.triangles / 1e3); } R.renderBufferDirect = draw; return { all, parts: Object.entries(out).sort((a, b) => b[1][0] + b[1][1] - a[1][0] - a[1][1]) };
  });
  console.log(`${JSON.stringify(v)}: ${Math.round(all.reduce((x, y) => x + y) / 6)} on average, ${Math.round(Math.max(...all))} at the worst, ${Math.round(parts.reduce((n, q) => n + q[1][2], 0))} calls`); for (const [n, q] of parts) if (q[0] + q[1] >= 1) console.log('  ' + n.padEnd(34), 'view', String(Math.round(q[0])).padStart(5), ' shadows', String(Math.round(q[1])).padStart(4), ' calls', Math.round(q[2]));
}
if (missing) {
  let state = seed * 7919 % 2147483647; const chance = () => (state = state * 48271 % 2147483647) / 2147483647, roads = await p.evaluate(async () => { const all = await window.subway.city.roads, have = window.subway.city.have.d, out = []; for (const [k, l] of Object.entries(all)) if (have.has(k)) for (const [, name, x, y, dx, dy] of l) if (name && Math.hypot(dx, dy) > 300) out.push([x / 10 + dx / 20, y / 10 + dy / 20, Math.atan2(-dx, dy)]); return out; }); let bad = 0;
  for (let i = 0; i < (views.length || missing); i++) {
    const [x, y, az] = roads[Math.floor(chance() * roads.length)], v = views[i] || [x, y, 2, 22, az, 1.48].map(q => +q.toFixed(2)); await go(v); const n = await p.evaluate(async () => {
      const s = window.subway, c = s.city, gl = s.renderer.getContext(), look = c.cover.look; let at = performance.now() + 1e5; for (const q of [c.life, c.farCars]) { q.update = () => {}; q.object.visible = false; }   // what drives is somewhere else in each picture
      for (let i = 0, calm = 0; i < 80 && calm < 5; i++) { s.frame(at += 300, i % 2 > 0); await new Promise(ok => setTimeout(ok, 60)); calm = c.jobs.size || c.changed || c.trees.changed || s.ready.dim || s.ready.gone ? 0 : calm + 1; } window.paint(true);   // shop fronts and the like come a little later; from here on the clock stands still, or leaves would move
      const shot = () => { c.lawns.was.x = 1e9; s.frame(at, true); s.frame(at, true); const a = new Uint8Array(gl.drawingBufferWidth * gl.drawingBufferHeight * 4); gl.readPixels(0, 0, gl.drawingBufferWidth, gl.drawingBufferHeight, gl.RGBA, gl.UNSIGNED_BYTE, a); return a; }; shot();
      const a = shot(); c.cover.look = function () { this.on = false; }; const b = shot(); c.cover.look = look; window.paint(false); let n = 0; for (let i = 0; i < a.length; i++) if (Math.abs(a[i] - b[i]) > 24) n++; return n;
    }); bad += n > 60; console.log(JSON.stringify(v), n ? `${n} colour values differ` : 'the same');
  } console.log(bad ? `${bad} places where something is missing` : 'nothing is missing');
}
await b.close();
