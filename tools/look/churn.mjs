// Which lines of the page make short-lived objects, in MB: while the map opens, on the way into a street, standing there, and from the air. They wait in memory until the browser clears up, which a phone does late.
//   node tools/look/churn.mjs      BASE is the address of the site, http://localhost:8080 if not given; N=40 shows more lines. Chrome's engine at the size of a phone; Safari's makes about twice the bytes.
import { createRequire } from 'module'; const { chromium, devices } = createRequire('/opt/')('playwright'); const { defaultBrowserType, ...iphone } = devices['iPhone 14'];
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await (await b.newContext(iphone)).newPage(); p.on('pageerror', e => console.log('error', e.message));
const cdp = await p.context().newCDPSession(p); await cdp.send('HeapProfiler.enable');
await p.goto((process.env.BASE || 'http://localhost:8080') + '/?full'); await p.waitForFunction('window.subway', null, { timeout: 60000 });
const phase = async (name, ms, act) => { await cdp.send('HeapProfiler.startSampling', { samplingInterval: 16384, includeObjectsCollectedByMajorGC: true, includeObjectsCollectedByMinorGC: true }); const t = Date.now(); if (act) await act(); await p.waitForTimeout(Math.max(0, ms - (Date.now() - t))); const { profile } = await cdp.send('HeapProfiler.stopSampling'); const by = {}; let all = 0; const walk = (node, up) => { const f = node.callFrame, k = `${f.url.split('/').pop()}:${f.lineNumber + 1} ${f.functionName}`; if (node.selfSize) { const key = k + ' < ' + up; by[key] = (by[key] || 0) + node.selfSize; all += node.selfSize; } for (const c of node.children) walk(c, k + ' < ' + up.split(' < ')[0]); }; walk(profile.head, ''); console.log(name, 'allocated', Math.round(all / 1e6), 'MB in', ms / 1000, 's'); for (const [k, v] of Object.entries(by).sort((a, b) => b[1] - a[1]).slice(0, +process.env.N || 22)) console.log('  ', (v / 1e6).toFixed(1).padStart(6), k.slice(0, 150)); };
await phase('opening, 20 s', 20000);
await phase('to the street, 14 s', 14000, () => p.evaluate(() => subway.look(-3285, 1385, 17, 2.63, 1.45, 2)));
await phase('standing in the street, 10 s', 10000);
await phase('from the air still, 10 s', 10000, () => p.evaluate(() => subway.look(-2000, 2800, 900, .5, 1, 0)));
await b.close();
