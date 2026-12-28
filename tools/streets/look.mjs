// Pictures of the bare streets, without houses, trees or cars, in a few seconds each: to judge asphalt, paint, curbs and sidewalks while working on site/js/streets.js.
//   python3 -m http.server 8080 -d site &      then      node tools/streets/look.mjs OUT [--night] [--shade] [--phone] '[x, y, h, D, az, polar]' ...
// Views as in tools/look/go.py; writes OUT0.jpg, OUT1.jpg ... --shade: as between houses, without the sun. Needs playwright. The time a frame takes without a graphics chip says little by itself, but shows whether a change made the shaders dearer.   BASE, W, H as in tools/look/live.mjs
import { createRequire } from 'module'; import fs from 'fs'; const { chromium } = createRequire('/opt/')('playwright');
const a = process.argv.slice(2), out = a.shift(), has = v => a.includes('--' + v), views = a.filter(v => !v.startsWith('--')).map(v => JSON.parse(v)), W = +(process.env.W || 1200), H = +(process.env.H || 800), base = process.env.BASE || 'http://localhost:8080';
const page = `<!doctype html><body style="margin:0"><canvas id=c></canvas><script type="importmap">{"imports":{"three":"./vendor/three.module.js"}}</script><script type="module">
import * as THREE from 'three'; import { Streets } from './js/streets.js'; import { shared } from './js/railway.js'; import { mood, setLight } from './js/light.js';
const renderer = new THREE.WebGLRenderer({ canvas: c, antialias: true, preserveDrawingBuffer: true }), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(40, ${W / H}, .2, 9000), worker = new Worker('./js/city-worker.js', { type: 'module' }), jobs = new Map(), index = await (await fetch('./data/index.json')).json(); let next = 0; renderer.setSize(${W}, ${H});
worker.onmessage = ({ data }) => { const j = jobs.get(data.id); jobs.delete(data.id); data.error ? j.no(new Error(data.error)) : j.ok(data.out ?? data); };
const ask = (kind, file, extra) => new Promise((ok, no) => { jobs.set(++next, { ok, no }); worker.postMessage({ id: next, kind, url: new URL('./data/' + (index.joined?.[file] || file), location.href).href, ...extra }); });
const night = ${has('night')}, way = new THREE.Vector3(.5, .5, .65).normalize(), m = mood(night ? -.16 : .5), s = new Streets('./data/', ${has('phone')}, ask, { uReal: { value: 1 } }, { sun: way }); s.have = new Set(index.g); window.s = s; scene.add(s.object);
shared.uDay.value = night ? 0 : 1; shared.uHaze.value.copy(m.air); shared.uHazeNear.value = 1e5; shared.uHazeFar.value = 1e6; scene.background = m.air.clone();
window.look = async ([x, y, h, D, az, polar]) => {
  setLight(m, way, night ? 0 : 1, 1, D); if (${has('shade')}) { const t = (await import('./js/light.js')).light.uTone.value; for (let i = 0; i < 3; i++) t[i] *= .42 * [.94, 1, 1.1][i]; }
  camera.position.set(x + D * Math.sin(polar) * Math.sin(az), h + D * Math.cos(polar), -y + D * Math.sin(polar) * Math.cos(az)); camera.lookAt(x, h, -y); camera.updateMatrixWorld(); const pixel = 2 * Math.tan(20 * Math.PI / 180) / ${H};
  for (let i = 0, calm = 0; i < 200 && calm < 4; i++) { s.changed = false; s.update(x, y, camera.position.y, true, 1, pixel); await new Promise(r => setTimeout(r, 60)); calm = jobs.size || s.changed ? 0 : calm + 1; }
  const gl = renderer.getContext(), one = new Uint8Array(4), draw = () => { renderer.render(scene, camera); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, one); }; draw(); draw(); const t = performance.now(); for (let i = 0; i < 6; i++) draw(); const ms = (performance.now() - t) / 6; return [ms, renderer.info.render.triangles, renderer.info.render.calls, c.toDataURL('image/jpeg', .93)];
}; window.ready = 1;
</script>`;
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: W, height: H } }); p.on('pageerror', e => console.log('ERROR', e.message)); p.on('console', m => { if (m.type() !== 'log') console.log(m.text().slice(0, 2500)); });
await p.route('**/ground.html', r => r.fulfill({ contentType: 'text/html', body: page })); await p.goto(base + '/ground.html'); await p.waitForFunction('window.ready', null, { timeout: 60000 });
for (const [k, v] of views.entries()) { const [ms, t, n, u] = await p.evaluate(v => window.look(v), v); fs.writeFileSync(`${out}${k}.jpg`, Buffer.from(u.split(',')[1], 'base64')); console.log(`${out}${k}.jpg: ${t} triangles, ${n} calls, ${ms.toFixed(0)} ms a frame here`); }
await b.close();
