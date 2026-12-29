// ?test : a tour of a minute and a half that shows whether this phone can carry the map. It ends with one plain sentence and a screenshot to send; the small print below is for whoever works on the map.
// After each stop it notes how far it came; if the phone closes the page, the lighter map opens instead and says where (phone/js/note.js), with the same request for a screenshot.
const KEY = 'subway-map-test', TOUR = [
  ['the city from above', -1300, 2800, 3900, .95, 1.19, 0, 9], ['over Midtown', -2000, 2800, 900, .5, 1, 0, 9], ['close over the Flatiron Building', -3352, 1190, 620, -.45, .85, 40, 9], ['the street at Madison Square', -3285, 1385, 17, 2.63, 1.45, 2, 12], ['Perry Street', -4531, 609, 17, 1.77, 1.5, 2.1, 12],
  ['the street at Times Square', -3010, 3120, 17, .5, 1.45, 2, 12], ['high over the city again', -3000, 0, 5000, .6, .9, 0, 7], ['a street in Brooklyn', -2250, -6300, 17, .6, 1.45, 2, 12], ['the whole city', -1000, 1000, 42000, 0, .35, 0, 7]];
const read = () => { try { return JSON.parse(localStorage.getItem(KEY)) || { runs: [] }; } catch { return { runs: [] }; } }, write = v => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch {} };

export function tour({ look, renderer, careful, S }) {
  const v = read(), run = { level: careful.level, stop: 0, where: TOUR[0][0], at: Date.now() }; v.runs = v.runs.filter(r => Date.now() - r.at < 36e5).slice(-3); v.runs.push(run); write(v);
  const box = document.createElement('section'), line = (tag, css) => { const e = document.createElement(tag); e.style.cssText = css; box.append(e); return e; }; box.setAttribute('role', 'status');
  box.style.cssText = 'position:fixed;left:8px;right:8px;top:calc(env(safe-area-inset-top) + 62px);padding:12px 14px;background:#fffdf8f5;color:#1b1c1e;font-size:16px;line-height:1.4;border-radius:14px;z-index:99;pointer-events:none';
  const words = line('p', 'margin:0;font-weight:600'), todo = line('p', 'margin:6px 0 0'), small = line('pre', 'margin:8px 0 0;font:11px/1.45 ui-monospace,Menlo,monospace;color:#6a6660;white-space:pre-wrap'), out = line('button', 'margin-top:10px;min-height:44px;padding:0 18px;border:0;border-radius:22px;background:#1b1c1e;color:#fff;font:600 16px system-ui;pointer-events:auto'); out.textContent = 'Look around the map'; out.hidden = true; document.body.append(box);
  let frames = 0, last = performance.now(), from = last, slow = 0; const each = t => { frames++; slow = Math.max(slow, t - last); last = t; requestAnimationFrame(each); }; requestAnimationFrame(each); run.speeds = []; run.pauses = [];
  const lock = () => navigator.wakeLock?.request('screen').then(l => { run.done ? l.release() : awake = l; }, () => {}); let awake = null; lock(); document.addEventListener('visibilitychange', () => { if (!document.hidden && !run.done) lock(); });   // or the phone goes dark halfway
  const fell = v.runs.slice(0, -1).filter(r => !r.done).at(-1), left = () => Math.max(1, Math.round((TOUR.slice(run.stop).reduce((n, t) => n + t[7], 0) - (performance.now() - from) / 1000) / 5) * 5);
  const say = () => {
    const { memory: m, render: d } = renderer.info;
    if (!run.done) { words.textContent = `Testing the new map: ${run.stop + 1} of ${TOUR.length}, ${TOUR[run.stop][0]}`; todo.textContent = `${fell && !run.stop ? 'Last time your phone closed the map, so this try is a little lighter. ' : ''}Just watch, about ${left()} seconds left.`; return; }
    const typical = [...run.speeds].sort((a, b) => a - b)[run.speeds.length >> 1]; words.textContent = fell ? `It worked this time, but before that your phone closed the map at “${TOUR[Math.min(fell.stop, TOUR.length - 1)][0]}”.` : typical < 14 ? 'The new map works on this phone, but it moves slowly.' : 'The new map works on this phone.';
    todo.textContent = 'Please take a screenshot now and send it to Claude in the chat.'; small.textContent = [`pictures a second ${run.speeds.join(' ')}`, `longest pause ${run.pauses.map(p => (p / 1000).toFixed(1)).join(' ')} s`, `step ${v.runs.map(r => r.level + (r.done ? '' : '!' + r.stop)).join(' ')}, ${S.look}, ${renderer.getPixelRatio().toFixed(2)}x of ${screen.width} x ${screen.height}, ${m.textures} textures, ${m.geometries} shapes, ${d.calls} draws`].join('\n'); out.hidden = false;
  };
  const go = () => { const [, x, y, D, az, polar, h, wait] = TOUR[run.stop]; look(x, y, D, az, polar, h); S.still = performance.now(); frames = slow = 0; from = performance.now(); setTimeout(() => {
    run.speeds.push(Math.round(frames / (performance.now() - from) * 1000)); run.pauses.push(Math.round(slow)); if (++run.stop === TOUR.length) { run.done = true; run.stop--; awake?.release(); } run.where = TOUR[run.stop][0]; write(v); if (run.done) { clearInterval(tick); say(); } else go(); }, wait * 1000); };
  const tick = setInterval(() => { S.still = performance.now(); say(); }, 500); out.onclick = () => { box.remove(); const t = TOUR[1]; look(t[1], t[2], t[3], t[4], t[5], t[6]); S.still = performance.now(); }; go(); say();
}
