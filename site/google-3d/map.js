// The live trains in Google's 3D city. The city is drawn by Google's own map; only the lines and the trains on it are ours.
// The visitor brings a key of their own, which stays in their browser.
import { Network, KX, KY, LON0, LAT0, at, laneAt, bullet } from '../js/network.js';
import { Timetable } from '../js/timetable.js';
import { join, isRail } from '../js/rail.js';
import { Live } from '../js/live.js';
import { locate, glide } from '../js/motion.js';

const $ = id => document.getElementById(id), KEY = 'google-3d-key', { min, max, hypot, cos, sin, tan, PI } = Math;
const store = { get() { try { return localStorage.getItem(KEY); } catch { return null; } }, set(v) { try { v ? localStorage.setItem(KEY, v) : localStorage.removeItem(KEY); } catch { /* a private window: the key lasts as long as the page */ } } };
const globe = (x, y, altitude = 0) => ({ lat: y / KY + LAT0, lng: x / KX + LON0, altitude }), flat = p => [(p.lng - LON0) * KX, (p.lat - LAT0) * KY];
const PLACES = [   // name, where to look, metres away, tilt, heading
  ['Midtown', -2700, 2900, 1500, 62, 20], ['Times Square', -2990, 3290, 620, 64, 25], ['Downtown', -5150, -2300, 1900, 64, 15], ['Brooklyn Bridge', -3900, -2300, 1500, 66, -60], ['Central Park', -1700, 5200, 2600, 62, 28], ['Yankee Stadium', 1984, 11059, 1300, 60, 0], ['Coney Island', -2300, -17000, 1700, 62, 0],
];
const S = { list: [], trains: new Map(), live: false, picked: null, follow: false, lines: true };
let map, kit, net, timetable, live, tracks = [], marks = [];

function wrong(text) { $('start').hidden = false; $('map').hidden = $('bar').hidden = $('note').hidden = $('card').hidden = true; const p = $('wrong'); p.textContent = text; p.hidden = false; $('key').focus(); }

/** Google's map code, with the visitor's key. */
function load(key) {
  return new Promise((ok, no) => {
    window.gm_authFailure = () => { store.set(null); wrong('Google did not accept this key. Copy the whole key again and paste it here.'); };
    window.googleReady = () => ok(google.maps.importLibrary('maps3d')); const s = document.createElement('script'); s.onerror = () => no(new Error('unreachable'));
    s.src = 'https://maps.googleapis.com/maps/api/js?' + new URLSearchParams({ key, v: 'weekly', libraries: 'maps3d', loading: 'async', callback: 'googleReady' }); document.head.append(s);
  });
}

// --- the lines ---------------------------------------------------------------------
const thick = range => max(2, min(9, 6 * innerHeight / (2 * range * tan(35 * PI / 360))));   // pixels for a bed of 6 m, seen from so far away
/** Pieces of track with the same lines that meet end to end, joined into long ones: Google's map is quicker with few long lines than with many short ones. */
function chains(list) {
  const out = [], ends = new Map(), id = (t, p) => t.routes.join() + '|' + Math.round(p[0]) + ',' + Math.round(p[1]), put = t => { for (const p of [t.pts[0], t.pts.at(-1)]) { const k = id(t, p); ends.set(k, [...(ends.get(k) || []), t]); } }, left = new Set(); for (const t of list) { const v = { routes: t.routes, pts: t.pts }; left.add(v); put(v); }
  for (const t of left) {
    left.delete(t); for (const last of [true, false]) for (;;) { const p = last ? t.pts.at(-1) : t.pts[0], next = (ends.get(id(t, p)) || []).find(v => left.has(v)); if (!next) break; left.delete(next); const pts = id(next, next.pts[0]) === id(t, p) === last ? next.pts : [...next.pts].reverse(); t.pts = last ? [...t.pts, ...pts.slice(1)] : [...pts.slice(0, -1), ...t.pts]; }
    out.push(t);
  }
  return out;
}
function drawLines() {
  for (const t of chains(net.tracks)) {
    const colors = [...new Set(t.routes.map(r => net.routes[r].color))].slice(0, 3), rail = t.routes.every(isRail);
    colors.forEach((strokeColor, k) => {
      const side = (k - (colors.length - 1) / 2) * 5, path = [], spot = i => { const a = t.pts[max(0, i - 1)], b = t.pts[min(t.pts.length - 1, i + 1)], L = hypot(b[0] - a[0], b[1] - a[1]) || 1, p = t.pts[i]; return [p[0] + (b[1] - a[1]) / L * side, p[1] - (b[0] - a[0]) / L * side, max(0, p[2]) + 2.5]; };
      for (let i = 0, was; i < t.pts.length; i++) { const p = spot(i), n = was ? Math.ceil(hypot(p[0] - was[0], p[1] - was[1]) / 90) : 1; for (let j = 1; j <= n; j++) path.push(globe(...p.map((v, q) => was ? was[q] + (v - was[q]) * j / n : v))); was = p; }   // a corner every 90 m at least, so that the line follows the hills
      if (path.length > 1) { const e = new kit.Polyline3DElement({ path, strokeColor, strokeWidth: 3, altitudeMode: 'RELATIVE_TO_GROUND', drawsOccludedSegments: false }); e.rail = rail; tracks.push(e); map.append(e); }
    });
  }
}

// --- the trains --------------------------------------------------------------------
function sync(now) {
  const status = live.status(now); S.live = status.ok; const runs = S.live ? [...live.runs(now), ...timetable.runs(now, now, true)] : timetable.runs(now), keep = new Set();
  for (const run of runs) { keep.add(run.key); let t = S.trains.get(run.key); if (!t) S.trains.set(run.key, t = { key: run.key, run, d: undefined, spot: {} }); if (t.run.pattern !== run.pattern) t.d = undefined; t.run = run; }
  for (const [k, t] of S.trains) if (!keep.has(k)) { t.line?.remove(); S.trains.delete(k); if (S.picked === t) pick(null); }
  S.list = [...S.trains.values()]; const b = $('status'); b.className = 'plain ' + (S.live ? 'live' : 'plan'); b.lastElementChild.textContent = S.live ? `${S.list.length} trains, live ${Math.round(status.age)} s ago` : `${S.list.length} trains, by timetable`;
}
const tone = t => net.routes[t.run.route]?.color || '#55534e', place = (p, d, out) => { at(p.shape, d, out); const l = laneAt(p, d); out.x += out.ty * l; out.y -= out.tx * l; return out; };
/** The train's body along its own track, tail to nose, as a thick line with a pale rim. */
function body(t) {
  const p = t.run.pattern, n = max(1, Math.ceil(p.length / 40)), path = [], q = {}; for (let i = 0; i <= n; i++) { place(p, t.d - p.length * (1 - i / n), q); path.push(globe(q.x, q.y, max(0, q.h) + 3)); } return path;
}
let far = 0;
function move(now, dt, eye) {
  const w = max(3.5, min(15, thick(eye.range) * 1.6)); far = (far + 1) % 8;
  S.list.forEach((t, i) => {
    const near = hypot((t.spot.x ?? 1e9) - eye.x, (t.spot.y ?? 1e9) - eye.y) < eye.range * 1.6 + 400; t.wait = (t.wait || 0) + dt; if (t.d !== undefined && !near && (i + far) % 8) return;   // trains out of sight move once a second or two
    const go = locate(t.run, now); S.live ? glide(t, go.d, t.wait) : t.d = go.d; t.wait = 0; t.next = go.next; t.state = go.state; place(t.run.pattern, t.d - t.run.pattern.length / 2, t.spot); t.near = near;
    const path = body(t); if (!t.line) { t.line = new kit.Polyline3DInteractiveElement({ path, strokeColor: tone(t), strokeWidth: w, outerColor: '#ffffff', outerWidth: .3, altitudeMode: 'RELATIVE_TO_GROUND', drawsOccludedSegments: true, zIndex: 5 }); t.line.addEventListener('gmp-click', e => { e.stopPropagation?.(); pick(t); }); map.append(t.line); } else { t.line.path = path; if (t.w !== w) t.line.strokeWidth = w; } t.w = w;
  });
}
/** The round sign of its line above each of the nearest trains. */
function sign(t) {
  const { letter, diamond } = bullet(t.run.route), c = tone(t), ink = net.routes[t.run.route]?.text || '#fff', wide = letter.length > 1 ? 14 + letter.length * 9 : 28, box = document.createElement('template');
  box.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="${wide}" height="28" viewBox="0 0 ${wide} 28">${letter.length > 1 ? `<rect x="1" y="3" width="${wide - 2}" height="22" rx="6" fill="${c}" stroke="#fff" stroke-width="2"/>` : diamond ? `<path d="M14 1 27 14 14 27 1 14z" fill="${c}" stroke="#fff" stroke-width="2"/>` : `<circle cx="14" cy="14" r="12.500" fill="${c}" stroke="#fff" stroke-width="2"/>`}<text x="${wide / 2}" y="19" text-anchor="middle" font-family="Helvetica Neue,Helvetica,Arial,sans-serif" font-weight="700" font-size="${letter.length > 1 ? 13 : 15}" fill="${ink}">${letter}</text></svg>`;
  return box;
}
function signs(eye) {
  const want = eye.range > 5200 ? [] : S.list.filter(t => t.near).map(t => [hypot(t.spot.x - eye.x, t.spot.y - eye.y), t]).sort((a, b) => a[0] - b[0]).slice(0, 36).map(v => v[1]), on = new Set(want); if (S.picked) on.add(S.picked);
  marks = marks.filter(t => { if (on.has(t) && S.trains.get(t.key) === t) return true; t.mark.remove(); t.mark = null; return false; });
  for (const t of on) { const position = globe(t.spot.x, t.spot.y, max(0, t.spot.h) + 16); if (t.mark) { t.mark.position = position; continue; } t.mark = new kit.Marker3DInteractiveElement({ position, altitudeMode: 'RELATIVE_TO_GROUND', drawsWhenOccluded: true, sizePreserved: true, title: `${bullet(t.run.route).letter} train to ${t.run.head}` }); t.mark.append(sign(t)); t.mark.addEventListener('gmp-click', e => { e.stopPropagation?.(); pick(t); }); map.append(t.mark); marks.push(t); }
}

// --- the card of one train ------------------------------------------------------------
function pick(t) { S.picked = t; S.follow = false; if (!t) { $('card').hidden = true; return; } card(Date.now() / 1000); $('card').querySelector('button').focus({ preventScroll: true }); }
function card(now) {
  const t = S.picked, box = $('card'); if (!t) return; const r = t.run, { letter } = bullet(r.route), route = net.routes[r.route], rows = [];
  for (let i = t.next; i <= r.to && rows.length < 4; i++) if (!r.skips?.(i)) { const m = Math.round((r.arr[i] - now) / 60); rows.push([net.stations[r.pattern.stops[i]].name, i === t.next && t.state === 'station' ? 'here now' : m < 1 ? 'arriving' : `${m} min`]); }
  const say = JSON.stringify([rows, S.follow]); if (box.dataset.say === say + t.key && !box.hidden) return; box.dataset.say = say + t.key; const held = box.contains(document.activeElement) ? document.activeElement.dataset.do : null; box.textContent = ''; box.hidden = false;
  const h = document.createElement('h2'), b = document.createElement('span'), ul = document.createElement('ul'), row = document.createElement('div'); b.className = 'b' + (letter.length > 1 ? ' wide' : ''); b.style.setProperty('--c', route.color); b.style.setProperty('--t', route.text); b.textContent = letter; h.append(b, `To ${r.head}`);
  for (const v of rows) { const li = document.createElement('li'); li.append(...v.map(s => Object.assign(document.createElement('span'), { textContent: s }))); ul.append(li); }
  row.className = 'row'; for (const [what, text, go] of [['follow', S.follow ? 'Stop following' : 'Follow', () => { S.follow = !S.follow; if (S.follow) ride(); card(Date.now() / 1000); }], ['close', 'Close', () => pick(null)]]) { const k = Object.assign(document.createElement('button'), { className: 'pill' + (what === 'follow' ? ' dark' : ''), textContent: text, onclick: go }); k.dataset.do = what; row.append(k); }
  box.append(h, ul, row); if (held) box.querySelector(`[data-do=${held}]`)?.focus({ preventScroll: true });
}
function ride() { const t = S.picked; S.landing = performance.now() + 1700; map.flyCameraTo({ endCamera: { center: globe(t.spot.x, t.spot.y, max(0, t.spot.h) + 5), range: min(map.range, 420), tilt: 66, heading: map.heading }, durationMillis: 1600 }); }

// --- opening ----------------------------------------------------------------------
async function open(key) {
  $('wrong').hidden = true; const get = f => fetch('../data/' + f).then(r => { if (!r.ok) throw new Error(f); return r.json(); });
  const data = Promise.all([get('network.json'), get('timetable.json'), get('rail.json').catch(() => null)]); data.catch(() => {});
  try { kit = await load(key); } catch { return wrong('Google’s map could not be reached. Check the connection and try again.'); }
  store.set(key); $('start').hidden = true; $('map').hidden = $('bar').hidden = $('note').hidden = false;
  const [, x, y, range, tilt, heading] = PLACES[0]; map = new kit.Map3DElement({ center: globe(x, y, 40), range: 9000, tilt: 45, heading, mode: 'SATELLITE', description: 'Google’s 3D map of New York with the subway trains running now' });
  map.addEventListener('gmp-error', () => wrong('Google’s 3D map could not start. The key may be out of openings for today, or this browser can’t draw it.')); map.addEventListener('gmp-click', () => pick(null)); $('map').append(map);
  let [a, b, c] = await data; if (c) join(a, b, c); net = new Network(a); timetable = new Timetable(b, net); live = new Live(net, timetable); c = null;
  drawLines(); map.flyCameraTo({ endCamera: { center: globe(x, y, 40), range, tilt, heading }, durationMillis: 5000 });
  await Promise.race([live.refresh(), new Promise(r => setTimeout(r, 2500))]); const poll = async () => { if (!document.hidden) await live.refresh(); setTimeout(poll, 20000); }; setTimeout(poll, 20000);
  let last = performance.now(), second = 0; setInterval(() => {
    if (document.hidden || !map.center) { last = performance.now(); return; } const t = performance.now(), dt = min(2, (t - last) / 1000), now = Date.now() / 1000, c = map.center, [x, y] = flat(c), eye = { x, y, range: map.range || 1500 }; last = t;
    if (t - second > 1000) { second = t; sync(now); const w = Math.round(thick(eye.range) * 2) / 2; if (w !== S.w) { S.w = w; for (const e of tracks) e.strokeWidth = e.rail ? w * .7 : w; } card(now); } move(now, dt, eye); signs(eye);
    if (S.follow && S.picked && t > S.landing) map.center = globe(S.picked.spot.x, S.picked.spot.y, max(0, S.picked.spot.h) + 5);
  }, 200);
}
for (const [name, x, y, range, tilt, heading] of PLACES) $('places').append(Object.assign(document.createElement('button'), { className: 'pill', textContent: name, onclick() { S.follow = false; map?.flyCameraTo({ endCamera: { center: globe(x, y, 30), range, tilt, heading }, durationMillis: 3500 }); } }));
$('lines').onclick = e => { S.lines = !S.lines; e.currentTarget.setAttribute('aria-pressed', S.lines); for (const v of tracks) S.lines ? map.append(v) : v.remove(); };
$('names').onclick = e => { const on = map.mode !== 'HYBRID'; map.mode = on ? 'HYBRID' : 'SATELLITE'; e.currentTarget.setAttribute('aria-pressed', on); };
$('forget').onclick = () => { store.set(null); location.reload(); };
$('form').onsubmit = e => { e.preventDefault(); const key = $('key').value.trim(); if (!/^[\w.-]{30,}$/.test(key)) return wrong('That doesn’t look like a whole key. Copy all of it, without spaces.'); if (window.google) { store.set(key); location.reload(); return; } open(key); };
window.city3d = { S, get map() { return map; }, get tracks() { return tracks; } };
if (store.get()) open(store.get());
