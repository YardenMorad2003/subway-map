// Counts what the map hands to the graphics chip, in real bytes and by kind, on a page the size of a phone. webkit.mjs weighs the page itself; its GRAPHICS=1 can't answer this,
// because graphics made by the processor unpack the photos to eight times their size. Nothing is drawn here, so it is quick, and two runs differ only by what had loaded in time.
//   node tools/look/graphics.mjs site '[[-2000, 2800, 0, 900, 0.5, 1], [-3010, 3120, 2, 17, 0.5, 1.45]]'      folder, then places to jump to: x, y, height, distance, azimuth, polar angle
// WAIT=20 waits longer than 12 seconds at each place, LIST=20 shows more kinds, LEVEL=1 or 2 opens the lighter forms of careful.js. Compare two versions at the same moment. The build that ran on a real iPhone (commit f6ff9ca)
// held 227 MB after opening and 275 over Midtown, 351 at the Flatiron from 250 m, 359 in Times Square, 365 over Central Park; the first version with 8,722 drawn buildings 188, 258, 312, 328 and 305.
import { createRequire } from 'module'; import http from 'http'; import fs from 'fs'; import path from 'path'; const { chromium } = createRequire('/opt/')('playwright');
const [root = 'site', places = '[]'] = process.argv.slice(2), { WAIT = 12, LIST = 8, LEVEL } = process.env, types = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', webp: 'image/webp' };
const web = http.createServer((q, r) => fs.readFile(path.join(root, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')), (e, b) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': types[q.url.split('?')[0].split('.').pop()] || (/\/(\?|$)/.test(q.url) ? 'text/html' : 'application/octet-stream') }); r.end(b); })); await new Promise(r => web.listen(0, r));

function count() {
  const G = WebGL2RenderingContext, P = G.prototype, live = new Map(), textures = new Map(), buffers = new Map(), odd = new Set(); let unit = 0, target = null, programs = 0;
  const one = [G.R8, G.RED, G.R8UI, G.LUMINANCE, G.ALPHA], two = [G.RG8, G.RG, G.RGB565, G.R16F, G.R16UI, G.DEPTH_COMPONENT16], eight = [G.RGBA16F], sixteen = [G.RGBA32F], four = [G.RGBA8, G.SRGB8_ALPHA8, G.RGBA, G.RGB, G.RGB8, G.SRGB8, G.R32F, G.RG16F, G.R32UI, G.RGBA8UI, G.R11F_G11F_B10F, G.DEPTH_COMPONENT24, G.DEPTH_COMPONENT32F, G.DEPTH24_STENCIL8, G.DEPTH_COMPONENT];
  const half = [0x9270, 0x9271, 0x9274, 0x9275, 0x9276, 0x9277, 0x83F0, 0x83F1, 0x8C4C, 0x8C4D];   // ETC2 and BC1 without a see-through part
  const size = f => half.includes(f) ? .5 : f >= 0x9270 && f <= 0x9279 || f === 0x83F2 || f === 0x83F3 || one.includes(f) ? 1 : two.includes(f) ? 2 : eight.includes(f) ? 8 : sixteen.includes(f) ? 16 : four.includes(f) ? 4 : (odd.add(f.toString(16)), 4);
  const on = (k, f) => { const real = P[k]; P[k] = function (...a) { f(...a); return real.apply(this, a); }; }, here = t => textures.get(unit + ':' + (t >= 0x8515 && t <= 0x851A ? 0x8513 : t));
  const picture = (t, f, w, h, d, more) => { const x = here(t); if (x) live.set(x, [`${w} x ${h}${d > 1 ? ' x ' + d : ''}, ${f.toString(16)}`, w * h * d * size(f) * (more ? 4 / 3 : 1) * (t === 0x8513 ? 6 : 1)]); };
  on('activeTexture', u => unit = u); on('bindTexture', (t, x) => textures.set(unit + ':' + t, x)); on('bindBuffer', (t, x) => buffers.set(t, x)); on('bindRenderbuffer', (t, x) => target = x); on('linkProgram', () => programs++);
  on('texStorage2D', (t, l, f, w, h) => picture(t, f, w, h, 1, l > 1)); on('texStorage3D', (t, l, f, w, h, d) => picture(t, f, w, h, d, l > 1));
  on('texImage2D', (t, l, f, ...r) => l || picture(t, f, ...(r.length > 4 ? [r[0], r[1]] : [r[2].width, r[2].height]), 1)); on('texImage3D', (t, l, f, w, h, d) => l || picture(t, f, w, h, d));
  on('renderbufferStorage', (t, f, w, h) => target && live.set(target, ['screen', w * h * size(f)])); on('renderbufferStorageMultisample', (t, n, f, w, h) => target && live.set(target, ['screen', w * h * size(f) * Math.max(1, n)]));
  on('bufferData', (t, d) => { const x = buffers.get(t); if (x) live.set(x, ['shapes', typeof d === 'number' ? d : d?.byteLength || 0]); }); for (const k of ['deleteTexture', 'deleteBuffer', 'deleteRenderbuffer']) on(k, x => live.delete(x));
  for (const k of ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced']) P[k] = () => {};
  window.held = () => { const by = {}; for (const [k, n] of live.values()) { (by[k] ||= [0, 0])[0] += n / 1e6; by[k][1]++; } return { programs, odd: [...odd], all: Object.values(by).reduce((n, e) => n + e[0], 0), by: Object.entries(by).sort((a, b) => b[1][0] - a[1][0]) }; };
}

const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await (await b.newContext({ viewport: { width: 390, height: 760 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true })).newPage();
p.on('pageerror', e => console.log('error', e.message)); await p.addInitScript(count); if (LEVEL) await p.addInitScript(v => localStorage.setItem('subway-map-open', v), JSON.stringify({ make: +fs.readFileSync(path.join(root, 'js/careful.js'), 'utf8').match(/MAKE = (\d+)/)[1], level: +LEVEL, open: false, at: Date.now() })); await p.goto(`http://localhost:${web.address().port}/?full&day`); await p.waitForFunction(() => window.subway, null, { timeout: 60000 });
const say = async name => { await p.waitForTimeout(WAIT * 1000); const s = await p.evaluate(() => held()); console.log(`${name}: ${Math.round(s.all)} MB on the graphics chip, ${s.programs} programs so far${s.odd.length ? ', unknown formats ' + s.odd : ''}`); for (const [k, [n, c]] of s.by.slice(0, +LIST)) console.log(`   ${n.toFixed(1).padStart(6)}  ${k} (${c})`); };
await say('opened'); for (const v of JSON.parse(places)) { await p.evaluate(([x, y, h, D, az, polar]) => window.subway.look(x, y, D, az, polar, h), v); await say(JSON.stringify(v)); }
await b.close(); web.close();
