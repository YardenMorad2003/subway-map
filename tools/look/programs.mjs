// Which drawing programs does the map use before the graphics card has them ready? Each makes the page stand still until it is translated.
//   node tools/look/programs.mjs [--wait 25] [ADDRESS]      (default address http://map.localhost:8090; a server for site/ must run)
// The browser without a screen has no KHR_parallel_shader_compile, so a graphics card is played: a program is ready LATE ms after its order, and whoever uses it sooner has to wait for the rest. LATE is made up; only which
// programs are named, and that a pause is there, says something about a real graphics card. Nothing is painted. The small test program of hills.js always shows up: it is used at once on purpose.
import { createRequire } from 'module'; const { chromium } = createRequire('/opt/')('playwright');
const args = process.argv.slice(2), at = args.indexOf('--wait'), wait = at < 0 ? 25 : +args.splice(at, 2)[1], base = args[0] || 'http://map.localhost:8090';
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 1511, height: 812 } }); p.on('pageerror', e => console.log('page error: ' + e.message));
await p.addInitScript(() => {
  addEventListener('DOMContentLoaded', () => document.head.append(Object.assign(document.createElement('style'), { textContent: '#scene { visibility: hidden }' })));
  const P = WebGL2RenderingContext.prototype, LATE = 1500, DONE = 0x91B1, made = new WeakMap(), used = new WeakSet(), out = window.programs = { orders: 0, stood: 0, early: [], gaps: [] }; Error.stackTraceLimit = 60;
  for (const k of ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced', 'generateMipmap', 'blitFramebuffer']) P[k] = () => {};
  const { linkProgram: link, getProgramParameter: get, getExtension: ext, useProgram: use, getProgramInfoLog: log } = P;
  const stack = () => new Error().stack.split('\n').filter(l => /js\//.test(l) && !/three\.module/.test(l)).slice(0, 5).map(l => l.trim().replace(/^at |https?:.*\/js\//g, '')).join(' < ');
  const check = (gl, q) => {
    if (used.has(q) || !made.has(q)) return; used.add(q); const age = performance.now() - made.get(q); if (age >= LATE) return;
    const src = gl.getAttachedShaders(q).map(s => gl.getShaderSource(s)).join('\n'); while (performance.now() - made.get(q) < LATE); out.stood += LATE - age;
    out.early.push([`at ${Math.round(made.get(q) + age)} ms`, `${Math.round(age)} ms after its order`, src.match(/#define SHADER_TYPE (.*)/)?.[1] || '', src.length + ' letters', stack()].join(' | '));
  };
  P.getExtension = function (n) { return n === 'KHR_parallel_shader_compile' ? { COMPLETION_STATUS_KHR: DONE } : ext.call(this, n); }; P.linkProgram = function (q) { made.set(q, performance.now()); out.orders++; return link.call(this, q); };
  P.getProgramParameter = function (q, k) { if (k === DONE) return performance.now() - made.get(q) > LATE; check(this, q); return get.call(this, q, k); }; P.useProgram = function (q) { if (q) check(this, q); return use.call(this, q); }; P.getProgramInfoLog = function (q) { check(this, q); return log.call(this, q); };
  let was = performance.now(); const f = () => { const t = performance.now(); if (t - was > 300) out.gaps.push([Math.round(was), Math.round(t - was)]); was = t; requestAnimationFrame(f); }; requestAnimationFrame(f);
});
await p.goto(base + '/?at=1797960600&look=real'); await p.waitForTimeout(wait * 1000); const { orders, stood, early, gaps } = await p.evaluate(() => programs);
console.log(`${orders} programs, ${early.length} used before they were ready, the page stood still ${Math.round(stood)} ms for them`); for (const v of early) console.log(v); console.log('longest pauses [from, ms]', JSON.stringify(gaps.sort((a, b) => b[1] - a[1]).slice(0, 5))); await b.close();
