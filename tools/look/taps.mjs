// Taps on moving trains at phone size, at rest and while the map still glides after a swipe: how often the train that was touched is the one that opens.
//   python3 -m http.server 8098 -d site &   node tools/look/taps.mjs http://localhost:8098
// Drawing is switched off after loading. Without a graphics card a picture takes a second here, the trains are elsewhere by then and most taps miss, which says nothing about a phone.
// "other" is mostly another train at the same spot: two bullets lie on top of each other when trains pass.
import { createRequire } from 'module'; const { chromium, devices } = createRequire('/opt/')('playwright');
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), c = await b.newContext({ ...devices['iPhone 14'], defaultBrowserType: undefined }), p = await c.newPage(), bad = []; p.on('pageerror', e => bad.push(e.message));
await p.goto(`${process.argv[2] || 'http://localhost:8098'}/?day`, { waitUntil: 'load' }); await p.waitForFunction('window.subway?.S?.list?.length > 50 && subway.labels && !document.getElementById("loading")', null, { timeout: 80000 }); await p.waitForTimeout(3000);
await p.evaluate(() => { window.subway.renderer.render = () => {}; }); const cdp = await c.newCDPSession(p), touch = (type, x, y) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y }] });
for (const wait of [40, 200, 0]) { const got = { hit: 0, other: 0, none: 0 };
  for (let i = 0; i < 20; i++) {
    await p.evaluate(() => { const s = window.subway; s.act.clear(); s.look(-2450, 2660, 1200, .5, 1); }); await p.waitForTimeout(800);
    if (wait) { await touch('touchStart', 120, 450); for (let k = 1; k < 6; k++) { await touch('touchMove', 120 + k * 28, 450 - k * 14); await p.waitForTimeout(14); } await touch('touchEnd'); await p.waitForTimeout(wait); }
    const t = await p.evaluate(i => { const s = window.subway, L = s.labels, l = L.hits.filter(h => h.train && !h.box && h.x > 20 && h.x < 370 && h.y > 80 && h.y < 600 && document.elementFromPoint(h.x, h.y) === s.renderer.domElement && L.pick(h.x, h.y)?.train === h.train); if (!l.length) return null; const h = l[i * 7 % l.length]; window.want = h.train; return [h.x, h.y]; }, i); if (!t) continue;
    await touch('touchStart', t[0], t[1]); await p.waitForTimeout(90); await touch('touchEnd'); await p.waitForTimeout(50);
    got[await p.evaluate(() => { const S = window.subway.S; return S.selected === window.want ? 'hit' : S.selected ? 'other' : 'none'; })]++;
  } console.log(wait ? `${wait} ms after a swipe` : 'at rest', JSON.stringify(got)); }
console.log('errors', bad); await b.close();
