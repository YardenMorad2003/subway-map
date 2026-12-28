// ?test : a tour of one minute that shows on the screen whether this phone can carry the map, for a screenshot. After each stop it notes how far it came; if the phone closes the page, the next start says where.
const KEY = 'subway-map-test', TOUR = [
  ['the city from above', -1300, 2800, 3900, .95, 1.19, 0, 9], ['over Midtown', -2000, 2800, 900, .5, 1, 0, 9], ['Street level at Madison Square', -3285, 1385, 17, 2.63, 1.45, 2, 12], ['Street level on Perry Street', -4531, 609, 17, 1.77, 1.5, 2.1, 12],
  ['Street level at Times Square', -3010, 3120, 17, .5, 1.45, 2, 12], ['back above the city', -3000, 0, 5000, .6, .9, 0, 7], ['Street level in Brooklyn', -2250, -6300, 17, .6, 1.45, 2, 12], ['the whole city', -1000, 1000, 42000, 0, .35, 0, 7]];
const read = () => { try { return JSON.parse(localStorage.getItem(KEY)) || { runs: [] }; } catch { return { runs: [] }; } }, write = v => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch {} };

export function tour({ look, renderer, careful, S }) {
  const v = read(), run = { level: careful.level, stop: 0, at: Date.now() }; v.runs = v.runs.filter(r => Date.now() - r.at < 36e5).slice(-3); v.runs.push(run); write(v);
  const box = document.createElement('pre'); box.style.cssText = 'position:fixed;left:8px;right:8px;top:calc(env(safe-area-inset-top) + 74px);margin:0;padding:10px 12px;background:#fffffff2;color:#222;font:600 13px/1.45 ui-monospace,Menlo,monospace;border-radius:10px;z-index:99;white-space:pre-wrap;pointer-events:none'; document.body.append(box);
  let frames = 0, slow = 0, last = performance.now(), from = last; const each = t => { frames++; slow = Math.max(slow, t - last); last = t; requestAnimationFrame(each); }; requestAnimationFrame(each); run.speeds = [];
  const say = () => {
    const past = v.runs.slice(0, -1).map((r, k) => `Try ${k + 1} (step ${r.level}): ${r.done ? 'finished' : `closed by the phone at "${TOUR[Math.min(r.stop, TOUR.length - 1)][0]}"`}`), { memory: m, render: d } = renderer.info;
    box.textContent = [...past, `Try ${v.runs.length} (step ${run.level}): ${run.done ? 'FINISHED. Please take a screenshot.' : `stop ${run.stop + 1} of ${TOUR.length}, ${TOUR[run.stop][0]}`}`, `Pictures a second: ${run.speeds.join(' ') || '...'}`, `${Math.round(d.triangles / 1000)}k triangles, ${d.calls} draws, ${m.textures} textures, ${m.geometries} shapes, ${S.look}, ${renderer.getPixelRatio().toFixed(2)}x, ${screen.width} x ${screen.height}`].join('\n');
  };
  const go = () => { const [, x, y, D, az, polar, h, wait] = TOUR[run.stop]; look(x, y, D, az, polar, h); S.still = performance.now(); frames = 0; from = performance.now(); setTimeout(() => { run.speeds.push(Math.round(frames / (performance.now() - from) * 1000)); if (++run.stop === TOUR.length) { run.done = true; run.stop--; write(v); return; } write(v); go(); }, wait * 1000); };
  setInterval(() => { S.still = performance.now(); say(); }, 500); go();
}
