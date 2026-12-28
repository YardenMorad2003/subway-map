// How cars, vans, trucks and buses look: paint that mirrors the street, glass with seats behind it, lamps, wheels and number plates. Their shapes are in car-shapes.js.
//
// A car mostly shows what is around it. So the paint looks up a made-up street in the direction it mirrors: sky above, a line of houses on both sides, open air ahead and behind, dark asphalt below. How high the houses
// stand comes from open-sky.js. What is behind the windows is worked out in the shader too, so the glass is an ordinary solid surface and nothing needs sorting.
import * as THREE from 'three';
import { shared } from './railway.js';
import { ART, OF, WORDS } from './car-shapes.js';

const { cos, sin, PI, floor } = Math, SIDE = 1024;
/** The sheet with everything too fine to build: wheels, lamps, grilles, words and number plates. Painted in the browser when the first car shows. */
function draw(c) {
  const g = c.getContext('2d'), at = ([x, y, X, Y], f) => { g.save(); g.beginPath(); g.rect(x * SIDE, y * SIDE, (X - x) * SIDE, (Y - y) * SIDE); g.clip(); g.translate(x * SIDE, y * SIDE); f((X - x) * SIDE, (Y - y) * SIDE); g.restore(); }, disc = (x, y, r, fill) => { g.fillStyle = fill; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }, box = (x, y, w, h, fill, r = 0) => { g.fillStyle = fill; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); }, round = (x, y, r, stops) => { const f = g.createRadialGradient(x, y, 0, x, y, r); for (const [t, q] of stops) f.addColorStop(t, q); return f; }, down = (y0, y1, stops) => { const f = g.createLinearGradient(0, y0, 0, y1); for (const [t, q] of stops) f.addColorStop(t, q); return f; };
  g.fillStyle = '#222'; g.fillRect(0, 0, SIDE, SIDE);
  // Wheels: four kinds of rim side by side, each with its tyre.
  for (let k = 0; k < 4; k++) at([k / 4, 0, k / 4 + .25, .25], w => {
    const m = w / 2, R = m * .985, rim = R * .70; disc(m, m, m * 1.5, '#161617'); disc(m, m, R, round(m, m, R, [[0, '#1c1c1d'], [.70, '#1b1b1c'], [.74, '#101011'], [.80, '#262627'], [.90, '#2d2d2e'], [.97, '#1a1a1b'], [1, '#121213']])); g.strokeStyle = 'rgba(80,80,80,.35)'; g.lineWidth = 1.2; for (const q of [.79, .92]) { g.beginPath(); g.arc(m, m, R * q, 0, 7); g.stroke(); }
    disc(m, m, rim, '#0b0b0c'); disc(m, m, rim * .74, round(m, m, rim * .74, [[0, '#2a2a2c'], [.5, '#55575a'], [.92, '#6a6c6f'], [1, '#2a2b2c']])); disc(m, m, rim * .36, '#202123'); box(m - rim * .74, m - rim * .22, rim * .26, rim * .44, '#2b2d30', 5);   // the brake behind the spokes
    const light = k === 1 ? ['#3a3c3f', '#191a1c'] : k === 2 ? ['#a9adb0', '#7a7e82'] : ['#dfe3e6', '#9aa0a5'], spoke = (a, w0, w1, tone) => { g.save(); g.translate(m, m); g.rotate(a); const f = g.createLinearGradient(-w1, 0, w1, 0); f.addColorStop(0, tone[1]); f.addColorStop(.32, tone[0]); f.addColorStop(.72, tone[0]); f.addColorStop(1, '#4c5054'); g.fillStyle = 'rgba(0,0,0,.55)'; g.beginPath(); g.moveTo(-w0 - 2, 0); g.lineTo(-w1 - 3, rim * .95); g.lineTo(w1 + 3, rim * .95); g.lineTo(w0 + 2, 0); g.fill(); g.fillStyle = f; g.beginPath(); g.moveTo(-w0, rim * .08); g.lineTo(-w1, rim * .97); g.lineTo(w1, rim * .97); g.lineTo(w0, rim * .08); g.fill(); g.restore(); };
    if (k === 0) for (let i = 0; i < 5; i++) for (const d of [-.17, .17]) spoke(i / 5 * 2 * PI + d, rim * .075, rim * .062, light); if (k === 1) for (let i = 0; i < 5; i++) spoke(i / 5 * 2 * PI, rim * .13, rim * .20, light);
    if (k === 2) { disc(m, m, rim * .95, round(m, m, rim, [[0, '#9b9fa2'], [.35, '#b3b7ba'], [.6, '#8b8f92'], [.85, '#aaaeb1'], [1, '#75797c']])); for (let i = 0; i < 10; i++) { const a = i / 10 * 2 * PI; g.save(); g.translate(m + cos(a) * rim * .70, m + sin(a) * rim * .70); g.rotate(a); g.fillStyle = '#111213'; g.beginPath(); g.ellipse(0, 0, rim * .085, rim * .12, 0, 0, 7); g.fill(); g.restore(); } disc(m, m, rim * .34, '#6c7073'); } if (k === 3) for (let i = 0; i < 10; i++) spoke(i / 10 * 2 * PI, rim * .06, rim * .085, light);
    g.lineWidth = rim * .055; g.strokeStyle = k === 1 ? '#5d6063' : k === 2 ? '#a5a9ac' : '#d5d9dc'; g.beginPath(); g.arc(m, m, rim * .965, 0, 7); g.stroke(); g.lineWidth = 2; g.strokeStyle = '#0c0c0d'; g.beginPath(); g.arc(m, m, rim * 1.0, 0, 7); g.stroke();
    disc(m, m, rim * .20, k === 1 ? '#2c2e30' : '#b4b9bd'); disc(m, m, rim * .15, k === 1 ? '#1c1d1f' : '#7d8286'); for (let i = 0; i < 5; i++) { const a = (i + .5) / 5 * 2 * PI; disc(m + cos(a) * rim * .255, m + sin(a) * rim * .255, rim * .030, '#17181a'); }
  });
  // Headlamps. Left is towards the grille.
  ART.head.forEach((a, k) => at(a, (w, h) => {
    box(0, 0, w, h, down(0, h, [[0, '#30353a'], [.5, '#1a1d20'], [1, '#3a4046']])); const eye = (x, y, r) => { disc(x, y, r * 1.18, '#8f979d'); disc(x, y, r * 1.06, round(x, y - r * .3, r * 1.5, [[0, '#23272b'], [.7, '#5a6268'], [1, '#c5ccd1']])); disc(x, y, r * .74, round(x - r * .2, y - r * .25, r * .9, [[0, '#ffffff'], [.25, '#cfdde8'], [.7, '#5a7184'], [1, '#1a2229']])); };
    if (k === 0) { eye(w * .26, h * .55, h * .26); eye(w * .50, h * .50, h * .26); box(w * .66, h * .28, w * .30, h * .34, '#c98a2c', 8); box(w * .05, h * .80, w * .62, h * .09, '#f2f6f8', 5); box(w * .05, h * .08, w * .9, h * .05, '#8d969c', 3); }
    if (k === 1) { box(w * .03, h * .10, w * .94, h * .13, '#f4f8fa', 6); eye(w * .22, h * .60, h * .23); eye(w * .43, h * .58, h * .23); eye(w * .64, h * .54, h * .20); box(w * .80, h * .32, w * .17, h * .40, '#b87a26', 8); }
    if (k === 2) { box(0, 0, w, h, down(0, h, [[0, '#aab4bb'], [.5, '#d9e1e6'], [1, '#8b969d']])); for (let i = 0; i < 9; i++) box(w * (.10 + i * .085), 0, 2, h, 'rgba(70,80,88,.45)'); eye(w * .38, h * .52, h * .36); box(w * .74, 0, w * .26, h, '#c47f22'); for (let i = 0; i < 6; i++) box(w * .74, h * i / 6, w * .26, 3, 'rgba(90,50,5,.4)'); }
    if (k === 3) { eye(w * .30, h * .5, h * .33); eye(w * .72, h * .5, h * .33); g.lineWidth = 7; g.strokeStyle = '#f4f8fa'; for (const x of [.30, .72]) { g.beginPath(); g.arc(w * x, h * .5, h * .42, .2, PI + .4); g.stroke(); } }
    g.fillStyle = down(0, h, [[0, 'rgba(255,255,255,.22)'], [.3, 'rgba(255,255,255,.02)'], [1, 'rgba(0,0,0,.25)']]); g.fillRect(0, 0, w, h); g.strokeStyle = '#0d0f10'; g.lineWidth = 5; g.strokeRect(0, 0, w, h);
  }));
  // Tail lamps. Left is towards the middle.
  ART.tail.forEach((a, k) => at(a, (w, h) => {
    box(0, 0, w, h, down(0, h, [[0, '#8e0f12'], [.5, '#6d0a0d'], [1, '#4d0608']])); const bar = (x, y, X, Y, tone = '#e0262a') => { box(x * w - 3, y * h - 3, X * w + 6, Y * h + 6, '#3c0406', 6); box(x * w, y * h, X * w, Y * h, tone, 5); };
    if (k === 0) { bar(.05, .18, .90, .14); bar(.36, .48, .58, .34, '#b4181c'); box(w * .06, h * .48, w * .24, h * .34, '#c9ced1', 6); box(w * .06, h * .48, w * .24, h * .10, '#eef1f2', 5); }
    if (k === 1) { bar(.10, .08, .80, .34); bar(.10, .72, .80, .20, '#a81518'); box(w * .10, h * .48, w * .80, h * .18, '#c6ccd0', 5); }
    if (k === 2) { bar(.06, .06, .88, .26, '#c21c20'); box(w * .06, h * .38, w * .88, h * .22, '#c77a20', 5); box(w * .06, h * .66, w * .88, h * .26, '#c6ccd0', 5); }
    if (k === 3) { bar(.04, .40, .92, .20); bar(.60, .10, .34, .22, '#a81518'); bar(.60, .68, .34, .22, '#a81518'); }
    for (let i = 1; i < 16; i++) box(w * i / 16, 0, 1.4, h, 'rgba(30,0,0,.22)'); g.fillStyle = down(0, h, [[0, 'rgba(255,255,255,.20)'], [.25, 'rgba(255,255,255,0)'], [1, 'rgba(0,0,0,.25)']]); g.fillRect(0, 0, w, h); g.strokeStyle = '#120203'; g.lineWidth = 5; g.strokeRect(0, 0, w, h);
  }));
  // Grilles. Left is the middle of the car.
  ART.grille.forEach((a, k) => at(a, (w, h) => {
    box(0, 0, w, h, '#08090a'); if (k === 0) { for (let i = 0; i < 6; i++) box(0, h * (.06 + i * .16), w, h * .055, down(h * (.06 + i * .16), h * (.115 + i * .16), [[0, '#8f969b'], [1, '#2b2e31']])); box(0, 0, w, 7, '#c9ced2'); box(0, h - 7, w, 7, '#a9afb3'); box(w - 9, 0, 9, h, '#b9bfc3'); }
    if (k === 1) { for (let i = 0; i < 26; i++) for (let j = 0; j < 9; j++) { g.fillStyle = '#26282b'; g.beginPath(); g.ellipse(w * (i + (j % 2 ? .5 : 0)) / 25, h * (j + .5) / 9, 4.6, 5.6, 0, 0, 7); g.lineWidth = 2; g.strokeStyle = '#2f3235'; g.stroke(); } box(w * .72, h * .12, w * .24, h * .76, '#0a0b0c', 10); disc(w * .84, h * .5, h * .20, '#5f676d'); disc(w * .84, h * .5, h * .15, '#cdd6dc'); }
    if (k === 2) { for (let i = 0; i < 11; i++) box(w * i / 11, 0, w * .045, h, '#34383b'); box(0, 0, w, 9, '#8e959a'); box(0, h * .47, w, 9, '#70777c'); box(0, h - 9, w, 9, '#8e959a'); }
    if (k === 3) { for (let i = 0; i < 4; i++) box(0, h * (.08 + i * .24), w, h * .13, '#25282a'); }
  }));
  ART.word.forEach((a, k) => at(a, (w, h) => {
    const taxi = k === 0, text = WORDS[k]; box(0, 0, w, h, taxi ? '#fff3cf' : '#ffffff'); g.fillStyle = taxi ? '#1a1a1a' : ['', '#16357c', '#1f3d70', '#2c6b3a', '#8c2a22', '#7a4a1e', '#26313a', '#1d5a3a'][k]; g.textAlign = 'center'; g.textBaseline = 'middle'; let s = 50; do { g.font = `bold ${s}px Arial, Helvetica, sans-serif`; s -= 2; } while (g.measureText(text).width > w * .92); g.fillText(text, w / 2, h / 2 + 2);
  }));
  // Number plates, all of them made up. The words are those real ones carry, the numbers are not taken from any car.
  let r = 7; const next = n => { r = (r * 1103515245 + 12345) % 2147483648; return floor(r / 65536) % n; }, letter = () => 'ABCDEFGHJKLMNPRSTUVWXYZ'[next(23)], digits = n => Array.from({ length: n }, () => next(10)).join('');
  for (let k = 0; k < 32; k++) at([(k % 8) / 8, .75 + floor(k / 8) / 16, (k % 8 + 1) / 8, .75 + (floor(k / 8) + 1) / 16], (w, h) => {
    const kind = k < 4 ? 3 : k % 5 === 0 ? 2 : k % 3 ? 0 : 1, [ground, ink, name] = [['#eef0ee', '#1b2f5c', 'NEW YORK'], ['#dfa125', '#14234a', 'NEW YORK'], ['#ead9a0', '#1d1d1b', 'NEW JERSEY'], ['#dfa125', '#14234a', 'NEW YORK']][kind], text = kind === 3 ? `T${digits(6)}C` : kind === 2 ? `${letter()}${digits(2)} ${letter()}Q${letter()}` : `${letter()}${letter()}Q ${digits(4)}`;
    box(0, 0, w, h, '#3a3c3e'); box(3, 3, w - 6, h - 6, ground, 5); if (kind === 0) { box(3, 3, w - 6, 10, '#24407a', 4); } g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = kind === 0 ? '#ffffff' : ink; g.font = 'bold 10px Arial, Helvetica, sans-serif'; g.fillText(name, w / 2, kind === 0 ? 9 : 11); g.fillStyle = ink; g.font = 'bold 29px "Arial Narrow", Arial, Helvetica, sans-serif'; g.save(); g.translate(w / 2, h * .58); const s = Math.min(1, (w - 18) / g.measureText(text).width); g.scale(s, 1.12); g.fillText(text, 0, 0); g.restore();
  });
}
let sheet; export function art() {
  if (sheet) return sheet; const c = document.createElement('canvas'); c.width = c.height = SIDE; draw(c); sheet = new THREE.CanvasTexture(c); sheet.flipY = false; sheet.colorSpace = THREE.SRGBColorSpace; sheet.anisotropy = 8; sheet.wrapS = sheet.wrapT = THREE.ClampToEdgeWrapping; return sheet;
}

const HEAD = `varying vec4 vTint, vTone, vMore; varying vec3 vOwn, vRay, vFace, vSun; varying vec2 vArt, vBrake; uniform float uDay;`;
const VERTEX = moving => `attribute vec4 tint, tone; attribute vec2 art; ${HEAD} uniform vec3 uSunWay; ${moving ? '' : 'attribute vec4 spot;'}
  vec3 turned(vec3 p) { float c = cos(spot.z), s = sin(spot.z); return vec3(p.x * c + p.z * s, p.y, p.z * c - p.x * s); }
  vec3 back(vec3 p) { float c = cos(spot.z), s = sin(spot.z); return vec3(p.x * c - p.z * s, p.y, p.z * c + p.x * s); }`;
const LOOK = `${HEAD} uniform sampler2D uArt; uniform vec3 uHaze, uSkyTop;
  float cloud(vec2 p) { vec2 i = floor(p), f = p - i; f = f * f * (3. - 2. * f); vec4 h = fract(sin(vec4(dot(i, vec2(12.99, 78.23)), dot(i + vec2(1., 0.), vec2(12.99, 78.23)), dot(i + vec2(0., 1.), vec2(12.99, 78.23)), dot(i + 1., vec2(12.99, 78.23)))) * 43758.55); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }
  /** The amber sign of a bus: a letter for the borough and two digits, in dots. Routes are made up. */
  vec3 dots(vec3 p, vec3 way, float route, float fine) {
    bool ends = abs(way.x) > abs(way.z); float high = ends ? p.x > 0. ? .26 : .22 : .18, low = ends ? p.x > 0. ? 2.44 : 2.10 : 2.44, u = ends ? (p.x > 0. ? -p.z : p.z) : (p.x - 3.) * sign(p.z), cell = high / 7.; vec2 g = vec2(u / cell + 5.5, (p.y - low) / cell - 1.), i = floor(g);
    if (i.x < 0. || i.x > 10. || i.y < 0. || i.y > 4.) return vec3(.0); float at = floor(i.x / 4.); int x = int(i.x - at * 4.), y = int(i.y); if (x > 2) return vec3(0.); float n = mod(route, 128.); int d = at < .5 ? route > 127.5 ? 10 : 11 : at < 1.5 ? int(floor(n / 10.)) % 10 : int(mod(n, 10.));
    int glyph = d == 0 ? 31599 : d == 1 ? 11415 : d == 2 ? 29671 : d == 3 ? 29647 : d == 4 ? 23497 : d == 5 ? 31183 : d == 6 ? 31215 : d == 7 ? 29257 : d == 8 ? 31727 : d == 9 ? 31695 : d == 10 ? 24429 : 27566;
    float on = float(glyph >> (y * 3 + 2 - x) & 1); vec2 f = fract(g) - .5; return vec3(1., .52, .06) * on * mix(1. - smoothstep(.30, .48, length(f)), .62, clamp(fine / cell * 1.4, 0., 1.)); }
  /** What lies in a direction, for someone who stands in a street that runs along x. \`open\` is how much of the sky shows. */
  vec3 street(vec3 r, float open, float rough) {
    float flat_ = max(length(r.xz), .001), up = r.y / flat_, across = abs(r.z) / flat_, high = mix(2.6, .22, open) * smoothstep(.10, .75, across) + .05, soft = .10 + rough + high * .12;
    vec3 top = mix(uHaze, uSkyTop, 1. - exp(-max(r.y, 0.) * 2.0)) * 1.12; float s = max(dot(r, vSun), 0.); top += vec3(1., .90, .72) * .35 * pow(s, 24.) * uDay;
    float lit = step(0., -r.z * vSun.z) * .75 + .25; float along = r.x / max(abs(r.z), .05); vec3 wall = mix(vec3(.17, .155, .145), vec3(.34, .29, .24), cloud(vec2(along * 1.7 + step(0., r.z) * 31., 3.))) * mix(.55, 1.15, lit); wall *= .80 + .20 * smoothstep(.35, .65, fract(up * 2.6 + .2));
    vec3 below = mix(vec3(.105, .103, .10), vec3(.055), smoothstep(-.15, -1.6, up)); vec3 day = mix(below, mix(wall, top, smoothstep(high - soft, high + soft, up)), smoothstep(-.07 - rough, .05 + rough, up));
    vec3 dark = mix(vec3(.010, .010, .012), mix(vec3(.050, .038, .026), uHaze * .5 + vec3(.004, .006, .012), smoothstep(high - soft, high + soft, up)), smoothstep(-.06, .10, up)) + vec3(.42, .27, .13) * pow(max(1. - abs(up - .55) * 3.4, 0.), 3.) * smoothstep(.75, 1., sin(along * 2.4 + 1.));
    return mix(dark, day, uDay); }
  float slab(vec2 p, vec2 mid, vec2 half_, float r, float w) { vec2 q = abs(p - mid) - half_ + r; return 1. - smoothstep(-w, w, length(max(q, 0.)) + min(max(q.x, q.y), 0.) - r); }
  /** What one sees through a window: seats, the wheel, perhaps a driver, and daylight from the windows opposite. */
  vec3 within(vec3 p, vec3 d, vec3 size, vec2 ends, float open, float driver, float seed) {
    float seat = size.x * 10. - 5., belt = size.y * 4., roof = size.z * 4., wide = max(abs(p.z), .58) - .03, w = .012; vec3 lining = mix(vec3(.030, .030, .032), vec3(.12, .105, .085), step(.72, fract(seed * .137))), cloth = lining * .85;
    float tz = d.z == 0. ? 1e4 : (sign(d.z) * wide - p.z) / d.z, dash = ends.x * 10. - 5., rear = ends.y * 10. - 5., tx = d.x == 0. ? 1e4 : ((d.x > 0. ? dash + .15 : rear) - p.x) / d.x, ty = d.y == 0. ? 1e4 : ((d.y > 0. ? roof : belt - .38) - p.y) / d.y, t = min(max(tz, 0.), min(max(tx, 0.), max(ty, 0.))); vec3 q = p + d * t, c;
    vec3 out_ = street(d, open, .2) * .55; float edge = .03; if (ty <= t) c = d.y > 0. ? lining * 1.3 : vec3(.010); else { float up = smoothstep(belt - .02, belt + .03, q.y) * (1. - smoothstep(roof - .10, roof - .05, q.y)); if (tz <= t) up *= 1. - slab(q.xy, vec2(seat + .02, belt + .2), vec2(.05, .5), .01, w); c = mix(lining * .5, out_, up); }
    // Seats stand across the car: the backs of the front ones, and those behind.
    if (abs(d.x) > .001) for (int k = 1; k >= 0; k--) {
      float at = seat - float(k) * .92; if (at < rear + .25) continue; float s = (at - p.x) / d.x; if (s <= 0. || s > t) continue; vec2 m = vec2(abs(p.z + d.z * s), p.y + d.y * s); float has = max(slab(m, vec2(.37, belt - .20), vec2(.23, .33), .09, w), slab(m, vec2(.37, belt + .235), vec2(.125, .085), .05, w)); c = mix(c, cloth * (k == 0 ? 1. : .8) * (d.x > 0. ? .8 : 1.5) * smoothstep(belt - .5, belt + .35, m.y), has);
    }
    { float at = seat + .52, s = (at - p.x) / (abs(d.x) < .001 ? .001 : d.x); if (s > 0. && s < t) { vec2 m = vec2(p.z + d.z * s + .37, p.y + d.y * s - belt + .06); float ring = abs(length(m * vec2(1., 1.12)) - .175); c = mix(c, vec3(.018), 1. - smoothstep(.012, .012 + w, ring)); } }
    if (p.x > seat + .3 && d.y < 0.) { float s = (belt + .01 - p.y) / d.y; vec3 m = p + d * s; if (s > 0. && s < t + .4 && m.x > dash - .30) c = mix(lining * .9, vec3(.022), .6); }
    if (driver > .5) { vec3 o = p - vec3(seat + .13, belt + .235, -.37); float b = dot(o * vec3(1., .8, 1.), d), h = dot(o * vec3(1., .8, 1.), o * vec3(1., .8, 1.)) - .0121, D = b * b - h; if (D > 0. && -b > 0.) c = mix(vec3(.30, .19, .13), vec3(.10, .06, .04), step(.5, fract(seed * .31))) * (.35 + .4 * open); o = p - vec3(seat + .13, belt - .16, -.37); vec3 e = vec3(1. / .16, 1. / .24, 1. / .25), oo = o * e, dd = d * e; float A = dot(dd, dd), B = dot(oo, dd), C = dot(oo, oo) - 1.; if (B * B - A * C > 0. && B < 0. && D <= 0.) c = .10 * (.4 + .6 * cos(6.283 * (fract(seed * .173) + vec3(0., .33, .67)))) + .02; }
    return c * mix(.25, 1., uDay); }`;

/** Gives a Lambert material the looks of a car. A moving one gets its place from life.js through `place`: code that sets \`spot\`, and `own`: what it needs before. */
export function carMaterial(m, uniforms, place) {
  m.customProgramCacheKey = () => 'car' + (place ? 1 : 0) + m.type;
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms, { uArt: { value: m.isMeshDepthMaterial ? null : art() } }); const cast = m.isMeshDepthMaterial;
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${place ? place.own : ''}${VERTEX(!!place)}`).replace('#include <beginnormal_vertex>', cast ? '' : `${place ? place.go : ''} vFace = ${place ? 'spun(normal)' : 'normal'}; vec3 objectNormal = turned(vFace);`)
      .replace('#include <begin_vertex>', `${place && cast ? place.go : ''} vec3 own = ${place ? 'rolled(position)' : 'position'}; ${cast ? 'own *= vec3(.985, .975, .95);' : ''} vec3 transformed = turned(own) + vec3(spot.x, 0., spot.y);
        ${cast ? '' : `vTint = vec4(tint.rgb, tint.a * 255.); vTone = tone; vArt = art; vOwn = own; vec3 eye = cameraPosition - modelMatrix[3].xyz - vec3(spot.x, 0., spot.y); vRay = own - back(eye); vSun = back(uSunWay); ${place ? place.more : 'vMore = vec4(spot.w, 0., 0., 0.); vBrake = vec2(0.);'}`}`).replace('#include <defaultnormal_vertex>', '#include <defaultnormal_vertex>\n');
    if (!cast) s.vertexShader = s.vertexShader.replace('#include <fog_vertex>', '#include <fog_vertex>\n vMore.y = shadeOf;').replace('void main() {', 'attribute float shade;\nvoid main() { float shadeOf = shade;'); if (cast) return;
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${LOOK}`).replace('#include <color_fragment>', `
        int made = int(vTint.a + .5); float seed = floor(vMore.x + .5), night = 1. - uDay, light = vMore.y, fine = length(fwidth(vOwn)); vec3 base = pow(vTint.rgb, vec3(2.2)), glow = vec3(0.), seen = vec3(0.); float shine = 0., mirror = .04, rough = 0.;
        vec3 ray = normalize(vRay), face = normalize(vFace); { float d = dot(face, ray); if (d > -.02) face = normalize(face - ray * (d + .02)); } float edge = pow(1. - max(-dot(face, ray), 0.), 5.), open = openAt(cameraPosition - vViewPosition * mat3(viewMatrix) + vec3(0., 1.6, 0.));
        if (made == ${OF.PAINT} || made == ${OF.TONED}) { if (made == ${OF.TONED}) base = texture2D(uArt, vArt).rgb; vec3 tone = pow(vTone.rgb, vec3(2.2)); float pale = dot(tone, vec3(.33)); base *= tone; base *= mix(1.12, .72, sqrt(1. - max(-dot(face, ray), 0.)) * (1. - pale)); shine = 1.; mirror = .05 + .05 * (1. - pale); }
        else if (made == ${OF.METAL}) { shine = 1.; mirror = .34; rough = .12; }
        else if (made == ${OF.GLASS}) { seen = within(vOwn, ray, vTint.rgb, vArt, open, vMore.z, seed); base = vec3(.004); shine = 1.; mirror = .085; }
        else if (made == ${OF.WHEEL}) { vec2 a = vArt; if (a.x < .25) { float k = fract(seed * .381); a.x += k < .45 ? 0. : k < .72 ? .75 : k < .9 ? .25 : .5; } vec4 t = texture2D(uArt, a); base = t.rgb; float pale = smoothstep(.12, .45, t.g); shine = pale; mirror = .22 * pale; rough = .2; }
        else if (made == ${OF.PLATE}) { float k = mod(seed, 28.) + 4.; if (vTint.r < .5) k = mod(seed, 4.); base = texture2D(uArt, vArt + vec2(mod(k, 8.) * .125, floor(k / 8.) * .0625)).rgb; shine = .3; }
        else if (made >= ${OF.PRINT} && made <= ${OF.TAIL}) { base = texture2D(uArt, vArt).rgb * base; shine = made == ${OF.PRINT} ? .45 : 1.; mirror = made == ${OF.PRINT} ? .04 : .07;
          if (made == ${OF.HEAD}) glow = base * vec3(1., .95, .85) * (vBrake.y * mix(3.6, .55, uDay) + .10 * uDay); if (made == ${OF.TAIL}) { float red = smoothstep(.10, .5, base.r - base.g); glow = vec3(1., .03, .02) * red * (vBrake.y * night * .8 + vBrake.x * mix(2.2, 1.5, uDay)) + base * .12 * uDay; } }
        else if (made == ${OF.SIGN}) { base = texture2D(uArt, vArt).rgb; glow = base * night * .9 * vMore.z; shine = .5; }
        else if (made == ${OF.LED}) glow = dots(vOwn, face, vMore.w, fine) * mix(1.5, 1.1, uDay);
        else if (made == ${OF.MATT}) { shine = .10; rough = .3; }
        else if (made == ${OF.AMBER} || made == ${OF.BLINK}) { shine = .8; glow = base * night * .8 * vMore.z; }
        // Dust from the road, more on some cars than on others.
        if (made != ${OF.GLASS} && made != ${OF.PLATE}) { float dust = smoothstep(.75, .12, vOwn.y) * (.25 + .75 * fract(seed * .619)) * (.45 + .55 * cloud(vOwn.xy * vec2(2.3, 5.) + seed)) * .55; base = mix(base, vec3(.115, .105, .092), dust * (made == ${OF.HEAD} || made == ${OF.TAIL} ? .3 : 1.)); shine *= 1. - dust * .8; }
        base *= mix(.35, 1., light); diffuseColor.rgb = base * mix(vec3(.17, .20, .28), vec3(1.), uDay); diffuseColor.a = vTone.a;`)
      .replace('#include <opaque_fragment>', `
        if (night > 0.) glow += base * vec3(1., .66, .34) * night * (.045 + .15 * max(vFace.y, 0.));   // what the street's lamps give, from above
        { vec3 r = reflect(ray, face); float some = clamp((mirror + (1. - mirror) * edge * .92) * shine, 0., 1.) * mix(.30, 1., light), sunny = clamp(dot(reflectedLight.directDiffuse, vec3(1.)) / max(dot(diffuseColor.rgb, vec3(.6)), .003), 0., 1.);
          outgoingLight = mix(outgoingLight + seen, street(r, open, rough), some); float hit = max(dot(r, vSun), 0.);
          outgoingLight += shine * sunny * uDay * vec3(1., .94, .84) * (3.2 * pow(hit, 700.) + (made == ${OF.GLASS} ? 0. : .16 * pow(hit, 22.))); }
        outgoingLight += glow;
        #include <opaque_fragment>`);
  }; return m;
}
