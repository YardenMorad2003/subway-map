// The lit screens of Times Square, and large advertising signs all over the city: adverts for things that do not exist, on the real walls. All brands, shows and pictures are invented and drawn here in code.
// Where the screens hang and how large they are comes from tools/places/times.py (squares.json, `screens`), for the rest of the city from boards.mjs (`boards`).
//
// A screen shows three adverts in turn. Each is put together in the shader from a moving background, a picture and a name out of one sheet that is drawn when the first screen comes near,
// so that an advert fits a tower as well as a ribbon, and nothing has to be downloaded or written anew while it runs.
import * as THREE from 'three';
import { AIR, light } from './light.js';
import { floored, shared } from './railway.js';

const NAMES = ['VELTRANO', 'Zuppli', 'KORBY', 'mirellune', 'QUIBBO', 'Tumbry & Vole', 'NUVARRO', 'Frostibell', 'THE LAST LAMPLIGHTER', 'Midnight on Marrow St.', 'Oh, Penelope!', 'halvorix', 'Pim Pam Cola', 'WEARTHLY', 'SKYLARKIN', 'Dottie’s Noodles'];
const LINES = ['the new season', 'fizz for everyone', 'run like nobody’s watching', 'eau de parfum', 'play it loud', 'time, well kept', 'now in every pocket', 'soft serve, strong opinions', 'a new musical', 'eight times a week', 'strictly limited run', 'see further', 'ice cold since tuesday', 'wear the weather', 'fly somewhere silly', 'open all night'];

/** The sheet: 12 pictures of 512 x 512 on a clear ground, then 16 names with a line under each, 512 x 128. */
function sheet(side) {
  const c = document.createElement('canvas'); c.width = c.height = side; const g = c.getContext('2d'); g.scale(side / 2048, side / 2048); const { PI, sin, cos } = Math, T = PI * 2;
  const fade = (x0, y0, x1, y1, ...stops) => { const f = g.createLinearGradient(x0, y0, x1, y1); stops.forEach((s, i) => f.addColorStop(i / (stops.length - 1), s)); return f; }, ball = (x, y, r, ...stops) => { const f = g.createRadialGradient(x - r * .3, y - r * .35, r * .05, x, y, r); stops.forEach((s, i) => f.addColorStop(i / (stops.length - 1), s)); return f; };
  const path = (fill, draw) => { g.beginPath(); draw(); g.fillStyle = fill; g.fill(); }, round = (x, y, w, h, r) => g.roundRect(x, y, w, h, r), line = (colour, wide, draw) => { g.beginPath(); draw(); g.strokeStyle = colour; g.lineWidth = wide; g.lineCap = g.lineJoin = 'round'; g.stroke(); };
  const pictures = [
    () => {   // perfume
      path(fade(130, 0, 390, 0, '#8a4a12', '#f7c469', '#fff0c4', '#e39a35', '#7a3c0e'), () => round(130, 190, 260, 270, 34)); path(fade(130, 190, 130, 460, 'rgba(255,255,255,.55)', 'rgba(255,255,255,0)', 'rgba(120,40,0,.35)'), () => round(130, 190, 260, 270, 34)); path('rgba(255,255,255,.75)', () => round(150, 212, 14, 222, 7)); path(fade(200, 0, 320, 0, '#5a4a2a', '#fff3c9', '#c79a4b', '#4a3a1c'), () => { round(215, 120, 90, 72, 8); round(190, 40, 140, 88, 14); }); path('#fff7e2', () => round(190, 290, 140, 76, 4)); line('#8a4a12', 4, () => { g.moveTo(212, 318); g.lineTo(308, 318); g.moveTo(226, 340); g.lineTo(294, 340); }); },
    () => {   // a shoe
      path(fade(0, 380, 0, 440, '#ffffff', '#c9ced6'), () => { g.moveTo(34, 372); g.lineTo(478, 366); g.quadraticCurveTo(498, 400, 470, 432); g.lineTo(60, 436); g.quadraticCurveTo(26, 420, 34, 372); }); path(fade(60, 140, 420, 400, '#ff5a2a', '#ff2d6e', '#8a1bd1'), () => { g.moveTo(40, 374); g.lineTo(52, 190); g.quadraticCurveTo(80, 150, 120, 172); g.quadraticCurveTo(170, 220, 226, 168); g.quadraticCurveTo(290, 262, 392, 288); g.quadraticCurveTo(478, 306, 480, 368); g.closePath(); }); for (const [x, r] of [[150, 26], [212, 20], [264, 15]]) path('rgba(255,255,255,.9)', () => g.arc(x, 300 + (x - 150) * .16, r, 0, T)); for (let i = 0; i < 5; i++) line('#fff', 10, () => { g.moveTo(226 + i * 30, 196 + i * 18); g.lineTo(262 + i * 30, 176 + i * 22); }); path('rgba(0,0,0,.25)', () => { g.moveTo(330, 300); g.quadraticCurveTo(420, 300, 478, 366); g.lineTo(350, 368); g.closePath(); }); },
    () => {   // a can with drops
      const w = 200, x = 156; path(fade(x, 0, x + w, 0, '#5c0014', '#e3122f', '#ff7d7d', '#d00f2b', '#5c0014'), () => round(x, 60, w, 400, 26)); path(fade(x, 0, x + w, 0, '#666', '#f4f4f4', '#aaa', '#555'), () => { g.ellipse(x + w / 2, 66, w / 2 - 8, 20, 0, 0, T); g.rect(x + 14, 448, w - 28, 18); }); path('#fff', () => { g.moveTo(x, 300); g.bezierCurveTo(x + 60, 200, x + 140, 330, x + w, 210); g.lineTo(x + w, 256); g.bezierCurveTo(x + 140, 376, x + 60, 246, x, 346); g.closePath(); }); for (let i = 0; i < 60; i++) { const a = x + 8 + (i * 73.7) % (w - 16), b = 90 + (i * 131.3) % 350, r = 3 + i % 5; path('rgba(255,255,255,.55)', () => g.arc(a, b, r, 0, T)); path('rgba(120,0,20,.5)', () => g.arc(a + 1.5, b + 1.5, r * .6, 0, T)); } },
    () => {   // an eye, painted
      path(fade(0, 60, 0, 450, '#f3b995', '#e09a78', '#b86a52'), () => g.ellipse(256, 256, 250, 236, 0, 0, T)); path(fade(0, 100, 0, 250, 'rgba(60,20,200,0)', 'rgba(70,40,230,.75)', '#141050'), () => { g.moveTo(24, 262); g.bezierCurveTo(130, 70, 380, 70, 494, 230); g.bezierCurveTo(380, 150, 140, 150, 24, 262); }); path('#fbf7f4', () => { g.moveTo(40, 268); g.bezierCurveTo(140, 150, 370, 150, 470, 262); g.bezierCurveTo(370, 356, 150, 360, 40, 268); }); path(ball(262, 254, 82, '#d8fff0', '#25b38c', '#0b5a52', '#04231f'), () => g.arc(262, 254, 80, 0, T)); path('#050505', () => g.arc(262, 254, 36, 0, T)); path('#fff', () => { g.arc(238, 226, 15, 0, T); g.arc(288, 276, 7, 0, T); }); line('#0a0508', 13, () => { g.moveTo(26, 270); g.bezierCurveTo(140, 144, 370, 144, 484, 254); }); for (let i = 0; i < 26; i++) { const t = i / 25, x = 40 + t * 440, y = 262 - sin(t * PI) * 84 - t * 6; line('#0a0508', 7 - 4 * Math.abs(t - .5), () => { g.moveTo(x, y); g.quadraticCurveTo(x + (t - .5) * 40, y - 34, x + (t - .42) * 130, y - 58 - 30 * sin(t * PI)); }); } line('rgba(80,30,20,.8)', 26, () => { g.moveTo(56, 96); g.bezierCurveTo(170, 24, 350, 24, 452, 74); }); },
    () => {   // headphones
      line(fade(60, 0, 450, 0, '#222', '#eee', '#777', '#111'), 34, () => g.arc(256, 260, 170, PI * 1.02, PI * 1.98)); for (const s of [0, 1]) { const x = s ? 426 : 86; path(ball(x, 310, 96, '#fffbe0', '#ffd400', '#c07800'), () => g.ellipse(x, 310, 62, 96, 0, 0, T)); path('#1a1a1c', () => g.ellipse(x + (s ? -34 : 34), 310, 34, 84, 0, 0, T)); path('rgba(255,255,255,.7)', () => g.ellipse(x - 14, 270, 10, 28, .3, 0, T)); } },
    () => {   // a watch
      path(fade(180, 0, 330, 0, '#3a1f10', '#8a5230', '#3a1f10'), () => { round(186, 6, 140, 170, 16); round(186, 336, 140, 170, 16); }); path(ball(256, 256, 160, '#fff', '#c8ccd2', '#6b7078', '#e8e8ea'), () => g.arc(256, 256, 156, 0, T)); path(ball(256, 256, 132, '#24426e', '#0c1d3a', '#050b18'), () => g.arc(256, 256, 130, 0, T)); for (let i = 0; i < 12; i++) line('#f4efe0', i % 3 ? 5 : 11, () => { const a = i / 12 * T; g.moveTo(256 + 104 * cos(a), 256 + 104 * sin(a)); g.lineTo(256 + 120 * cos(a), 256 + 120 * sin(a)); }); line('#fff', 10, () => { g.moveTo(256, 256); g.lineTo(196, 210); }); line('#fff', 7, () => { g.moveTo(256, 256); g.lineTo(322, 176); }); line('#ff8a2a', 3, () => { g.moveTo(256, 280); g.lineTo(256, 146); }); path('rgba(255,255,255,.12)', () => { g.moveTo(150, 190); g.quadraticCurveTo(230, 100, 350, 160); g.quadraticCurveTo(240, 180, 176, 300); }); },
    () => {   // a phone full of bubbles
      path(fade(140, 0, 370, 0, '#0c0c10', '#55565e', '#0c0c10'), () => round(142, 16, 228, 480, 44)); path(fade(150, 30, 360, 480, '#19e0c8', '#3b5bff', '#c02bff', '#ff4d7e'), () => round(154, 28, 204, 456, 34)); for (let i = 0; i < 9; i++) path(ball(190 + (i * 57) % 140, 90 + i * 42, 30, 'rgba(255,255,255,.95)', 'rgba(255,255,255,.35)', 'rgba(255,255,255,.12)'), () => g.arc(190 + (i * 57) % 140, 90 + i * 42, 16 + i * 5 % 22, 0, T)); path('#0c0c10', () => round(216, 40, 80, 20, 10)); },
    () => {   // soft ice
      path(fade(170, 0, 340, 0, '#b86c22', '#f6c069', '#c67a2a'), () => { g.moveTo(164, 300); g.lineTo(348, 300); g.lineTo(266, 508); g.lineTo(246, 508); g.closePath(); }); for (let i = -4; i < 9; i++) line('rgba(120,60,10,.5)', 4, () => { g.moveTo(164 + i * 24, 300); g.lineTo(230 + i * 24, 508); }); const rows = [[110, 290], [98, 232], [78, 178], [54, 130], [28, 88]]; for (const [r, y] of rows) path(fade(256 - r, y, 256 + r, y, '#ffd9ea', '#ffffff', '#ff9fc8'), () => g.ellipse(256, y, r, 38, -.08, 0, T)); path('#fff', () => { g.moveTo(236, 80); g.quadraticCurveTo(256, 10, 280, 40); g.quadraticCurveTo(268, 60, 276, 86); }); for (let i = 0; i < 40; i++) { g.save(); g.translate(170 + (i * 67) % 170, 110 + (i * 97) % 200); g.rotate(i); path(['#ff3a5e', '#29b6f6', '#ffd400', '#6ddc4b'][i % 4], () => round(-9, -3, 18, 6, 3)); g.restore(); } },
    () => {   // a lamplighter before the moon
      path(ball(256, 236, 226, '#fffbe6', '#ffe9a0', '#f2b23c'), () => g.arc(256, 236, 222, 0, T)); const d = '#0d0a1c'; path(d, () => { for (let i = 0; i < 11; i++) { const h = 60 + (i * 53) % 96; g.rect(i * 48, 512 - h, 44, h); } }); line(d, 12, () => { g.moveTo(352, 500); g.lineTo(352, 190); }); path(d, () => { g.moveTo(326, 190); g.lineTo(378, 190); g.lineTo(368, 120); g.lineTo(336, 120); }); path('#fff3b0', () => g.arc(352, 156, 17, 0, T)); path(d, () => { g.arc(204, 214, 24, 0, T); g.rect(172, 178, 64, 9); g.rect(184, 138, 40, 44); g.moveTo(180, 240); g.lineTo(232, 240); g.lineTo(262, 404); g.lineTo(150, 404); g.closePath(); g.rect(170, 400, 22, 90); g.rect(216, 400, 22, 90); }); line(d, 17, () => { g.moveTo(222, 256); g.lineTo(282, 236); }); line(d, 7, () => { g.moveTo(236, 300); g.lineTo(346, 128); }); },
    () => {   // two dancers
      for (const [x, k, c] of [[176, 1, '#ff2f6d'], [336, -1, '#ffd23a']]) { g.save(); g.translate(x, 0); g.scale(k, 1); path(c, () => { g.arc(0, 92, 30, 0, T); }); line(c, 34, () => { g.moveTo(0, 150); g.lineTo(-14, 270); }); line(c, 20, () => { g.moveTo(4, 150); g.lineTo(76, 96); g.lineTo(100, 26); g.moveTo(-4, 152); g.lineTo(-70, 200); g.lineTo(-120, 160); }); line(c, 25, () => { g.moveTo(-14, 280); g.lineTo(52, 360); g.lineTo(34, 480); g.moveTo(-14, 280); g.lineTo(-80, 350); g.lineTo(-140, 330); }); path(c, () => { g.moveTo(-30, 200); g.lineTo(20, 200); g.quadraticCurveTo(66, 300, 40, 352); g.quadraticCurveTo(-20, 310, -86, 352); g.closePath(); }); g.restore(); } },
    () => {   // sun glasses with a beach in them
      for (const x of [140, 372]) { path(fade(0, 170, 0, 350, '#1238a8', '#ff7ac0', '#ffd36a', '#0fa6b8'), () => g.ellipse(x, 262, 116, 96, 0, 0, T)); path('rgba(255,250,200,.95)', () => g.arc(x + 20, 262, 24, 0, T)); path('rgba(10,40,60,.8)', () => g.ellipse(x, 336, 90, 26, 0, 0, T)); path('rgba(255,255,255,.5)', () => g.ellipse(x - 50, 210, 34, 14, -.6, 0, T)); line('#111', 17, () => g.ellipse(x, 262, 118, 98, 0, 0, T)); } line('#111', 17, () => { g.moveTo(236, 232); g.quadraticCurveTo(256, 214, 276, 232); }); },
    () => {   // a bowl of noodles
      path(fade(0, 60, 0, 300, '#fff1c0', '#ffb84a'), () => g.ellipse(256, 262, 206, 62, 0, 0, T)); for (let i = 0; i < 24; i++) line(i % 2 ? '#ffd873' : '#f1ae3c', 9, () => { g.moveTo(80 + i * 15, 260 + 26 * sin(i)); g.bezierCurveTo(130 + i * 12, 190 + 40 * sin(i * 2), 220 + i * 5, 300, 110 + i * 14, 232 + 30 * cos(i)); }); for (const [x, y] of [[170, 232], [330, 240]]) { path('#fffdf4', () => g.ellipse(x, y, 46, 30, .2, 0, T)); path('#ff9d1c', () => g.ellipse(x, y, 22, 16, .2, 0, T)); } path(fade(40, 0, 470, 0, '#0b3a6e', '#2f86d8', '#0b3a6e'), () => { g.moveTo(44, 266); g.bezierCurveTo(60, 440, 150, 470, 190, 474); g.lineTo(322, 474); g.bezierCurveTo(370, 470, 452, 440, 468, 266); g.bezierCurveTo(400, 350, 110, 350, 44, 266); }); line('#fff', 8, () => { for (let i = 0; i < 9; i++) { g.moveTo(112 + i * 34, 380); g.arc(100 + i * 34, 380, 12, 0, PI); } }); for (const x of [0, 26]) line('#7a1f12', 13, () => { g.moveTo(300 + x, 230); g.lineTo(452 + x, 20 + x); }); },
  ];
  pictures.forEach((draw, i) => { g.save(); g.translate(i % 4 * 512 + 20, Math.floor(i / 4) * 512 + 20); g.scale(472 / 512, 472 / 512); draw(); g.restore(); });
  g.fillStyle = '#fff'; g.textAlign = 'center'; NAMES.forEach((name, i) => { const x = i % 4 * 512 + 256, y = 1536 + Math.floor(i / 4) * 128, face = ['900 %px "Helvetica Neue", Helvetica, Arial, sans-serif', '700 italic %px Georgia, "Times New Roman", serif', '800 %px "Avenir Next", "Trebuchet MS", Verdana, sans-serif', '400 %px Didot, "Bodoni MT", Georgia, serif'][i % 4]; let s = 88; do { s -= 2; g.font = face.replace('%', s); } while (g.measureText(name).width > 468); g.fillText(name, x, y + 78); g.font = '600 26px "Helvetica Neue", Helvetica, Arial, sans-serif'; g.fillText(LINES[i], x, y + 114); });
  const t = new THREE.CanvasTexture(c); t.flipY = false; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 4; t.colorSpace = THREE.SRGBColorSpace; return t;
}

const SHOW = `const float FITS[12] = float[12](3., 2., 12., 11., 4., 5., 6., 7., 8., 10., 14., 15.), ELSE[12] = float[12](0., 2., 1., 11., 4., 5., 6., 7., 8., 9., 13., 15.);   // which names suit a picture
  uniform sampler2D uSheet; uniform float uNow, uDay; varying vec2 vAt, vSize; varying vec3 vAbout, vRay; ${AIR}
  float die(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  float smoke(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(die(i), die(i + vec2(1., 0.)), f.x), mix(die(i + vec2(0., 1.)), die(i + 1.), f.x), f.y); }
  vec3 hue(float h, float s, float v) { return v * mix(vec3(1.), clamp(abs(fract(h + vec3(1., .667, .333)) * 6. - 3.) - 1., 0., 1.), s); }
  /** A cell of the sheet; q runs from 0 to 1 over it, w is the width of a pixel in that measure. */
  vec4 cell(vec2 from, vec2 size, vec2 q, vec2 w) { if (q.x < 0. || q.x > 1. || q.y < 0. || q.y > 1.) return vec4(0.); return textureLod(uSheet, from + size * vec2(q.x, 1. - q.y), max(0., log2(max(w.x * size.x, w.y * size.y) * 2048.))); }
  /** One advert on a screen s metres large, at place p on it. */
  vec3 advert(float n, vec2 p, vec2 s, float t, float w) {
    vec4 h = fract(sin((n + 1.) * vec4(12.9898, 78.233, 37.719, 93.989)) * 43758.5453); float tint = h.x, wide = s.x / s.y; vec2 u = p / s; vec3 c; int way = int(h.y * 5.);
    vec3 deep = hue(tint, .86, .16 + .30 * h.z), strong = hue(tint + .06 + .10 * h.w, .84, .95), other = hue(tint + .5 + .2 * (h.z - .5), .70, 1.);
    vec2 q = p / min(s.x, s.y); float drift = smoke(q * 1.7 + vec2(t * .22, -t * .13)) * .65 + smoke(q * 4.1 - t * .3) * .35;
    if (way == 0) c = mix(deep, strong, smoothstep(.15, .95, u.y * .6 + drift * .6)); else if (way == 1) { float r = length(q - .5 * s / min(s.x, s.y)); c = mix(strong * 1.05, deep, smoothstep(.1, 1.1, r + .12 * sin(r * 14. - t * 2.2))); }
    else if (way == 2) { float b = fract((q.x + q.y) * 1.6 - t * .16), e = min(.5, w / min(s.x, s.y) * 4. + .01); c = mix(strong, other, smoothstep(.5 - e, .5 + e, b) - smoothstep(1. - e, 1., b)); }
    else if (way == 3) { c = mix(vec3(.93, .92, .89), strong, smoothstep(.55, .75, drift + .25 * (u.x - .5))); } else c = mix(deep * .4, other, pow(drift, 3.) * 1.6);
    // sparks that rise
    { vec2 g = q * 9. + vec2(sin(t * .3) * .6, -t * (.5 + h.z)), i = floor(g); float r = die(i + n); vec2 o = fract(g) - .5 - .3 * vec2(sin(r * 40.), cos(r * 17.)); c += vec3(1., .95, .85) * smoothstep(.10 * r + .02, .0, length(o)) * step(.72, r) * .5; }
    float pic = floor(h.w * 12.), other_ = step(.5, fract(h.z * 7.3)), name = wide > 6. ? floor(fract(h.z * 7.3) * 16.) : mix(FITS[int(pic)], ELSE[int(pic)], other_); vec4 a, b; float dark = way == 3 ? 1. : way == 2 ? step(.75, dot(strong, vec3(.3, .59, .11))) : 0.; vec3 ink = mix(vec3(1., .99, .96), deep * .5, dark);
    if (wide > 6.) {   // a ribbon: the name runs along it
      float high = s.y * .92, run = high * 4.; float x = p.x + t * 2.2, k = floor(x / (run * 1.25)); vec2 v = vec2((x - k * run * 1.25) / run, p.y / s.y); float which = mod(k * 5. + name, 16.); b = cell(vec2(mod(which, 4.) * .25, .75 + floor(which / 4.) * .0625), vec2(.25, .0625), vec2(v.x, (v.y - .04) / .92), vec2(w / run, w / high)); return mix(c * .55, vec3(1.), b.a);
    }
    float breathe = 1. + .035 * sin(t * .9 + n), size; vec2 mid, text; float room;
    if (wide > 1.25) { size = min(s.y * 1.02, s.x * .55); mid = vec2(s.x * (h.y > .5 ? .27 : .73), s.y * .5); room = min(s.x * .46, s.y * 1.9); text = vec2(s.x * (h.y > .5 ? .74 : .26), s.y * .5); } else { size = min(s.x * 1.02, s.y * .72); mid = vec2(s.x * .5, s.y * .60); room = s.x * .92; text = vec2(s.x * .5, s.y * .14); }
    size *= breathe; mid.y += .015 * s.y * sin(t * .7 + n * 2.); vec2 v = (p - mid) / size + .5; float glow_ = exp(-dot(v - .5, v - .5) * 5.); c += strong * .28 * glow_;
    { vec4 sh = cell(vec2(mod(pic, 4.), floor(pic / 4.)) * .25, vec2(.25), v + vec2(-.025, .03), vec2(max(w / size, .02))); c *= 1. - .35 * sh.a; } a = cell(vec2(mod(pic, 4.), floor(pic / 4.)) * .25, vec2(.25), v, vec2(w / size)); c = mix(c, a.rgb / max(a.a, .02), a.a);
    float in_ = smoothstep(.2, 1.1, fract(t / 7.) * 7.); vec2 z = (p - text - vec2((1. - in_) * room * .2, 0.)) / vec2(room, room * .25) + .5; b = cell(vec2(mod(name, 4.) * .25, .75 + floor(name / 4.) * .0625), vec2(.25, .0625), z, vec2(w / room, w / room * 4.)); vec4 bs = cell(vec2(mod(name, 4.) * .25, .75 + floor(name / 4.) * .0625), vec2(.25, .0625), z + vec2(-.004, .02), vec2(w / room + .006)); c *= 1. - .45 * bs.a * in_ * (1. - dark); return mix(c, ink, b.a * in_);
  }`;

/** The shape of a list of screens, around the middle of them all: [x, y, x, y, foot, top, kind, seed] on the map, the first end on the left of someone looking at the screen. Kind 0 has a frame, 1 has none, 2 is printed and hangs still.
 *  For one picture that runs round a corner follow where on it this piece begins, and its whole length. Boards on a roof have the height of that roof as an eleventh number and stand on legs. */
function hung(rows, thick) {
  const P = [], A = [], S = [], B = [], I = []; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const [a, b, c, d] of rows) { x0 = Math.min(x0, a, c); x1 = Math.max(x1, a, c); y0 = Math.min(y0, b, d); y1 = Math.max(y1, b, d); } const mx = Math.round((x0 + x1) / 2), my = Math.round((y0 + y1) / 2);
  const quad = (p, at, size, about) => { const n = P.length / 3; for (const [x, y, z] of p) P.push(x - mx, z, -(y - my)); for (const v of at) A.push(...v); for (let i = 0; i < 4; i++) { S.push(...size); B.push(...about); } I.push(n, n + 1, n + 2, n, n + 2, n + 3); }, none = [[0, 0], [0, 0], [0, 0], [0, 0]];
  for (const [ax, ay, bx, by, low, high, kind, seed, from = 0, whole, roof] of rows) {
    const w = Math.hypot(bx - ax, by - ay), h = high - low, ux = (bx - ax) / w, uy = (by - ay) / w, nx = uy, ny = -ux, deep = kind === 2 ? .3 : thick, rim = kind === 1 ? 0 : .22, W = whole || w, f = [seed, kind, 1]; const at = (u, v, o) => [ax + ux * u + nx * o, ay + uy * u + ny * o, low + v];
    quad([at(0, 0, 0), at(w, 0, 0), at(w, h, 0), at(0, h, 0)], [[from, 0], [from + w, 0], [from + w, h], [from, h]], [W, h], [seed, kind, 0]);
    for (const [u, U, v, V] of rim ? [[-rim, w + rim, h, h + rim], [-rim, w + rim, -rim, 0], [-rim, 0, 0, h], [w, w + rim, 0, h]] : []) quad([at(u, v, .06), at(U, v, .06), at(U, V, .06), at(u, V, .06)], none, [1, 1], f);
    /** Four sides of a box from u to U along the board, v to V up and o to O outwards; a board has a lid, a floor and a back too. */
    const box = (u, U, v, V, o, O, all) => { quad([at(u, v, o), at(u, v, O), at(u, V, O), at(u, V, o)], none, [1, 1], f); quad([at(U, v, O), at(U, v, o), at(U, V, o), at(U, V, O)], none, [1, 1], f); quad([at(U, v, o), at(u, v, o), at(u, V, o), at(U, V, o)], none, [1, 1], f); if (all) { quad([at(u, V, O), at(U, V, O), at(U, V, o), at(u, V, o)], none, [1, 1], f); quad([at(u, v, o), at(U, v, o), at(U, v, O), at(u, v, O)], none, [1, 1], f); } else quad([at(u, v, O), at(U, v, O), at(U, V, O), at(u, V, O)], none, [1, 1], f); };
    box(-rim, w + rim, -rim, h + rim, -deep, .06, true);
    if (roof) for (let n = Math.max(2, Math.round(w / 3.5)), i = 0; i < n; i++) { const u = w * (i + .5) / n; box(u - .09, u + .09, roof - low - .3, h * .8, -.55, -.35); box(u - .07, u + .07, roof - low - .3, .3, -2.3, -2.15); }
  }
  const g = new THREE.BufferGeometry(); for (const [k, v, n] of [['position', P, 3], ['at', A, 2], ['size', S, 2], ['about', B, 3]]) g.setAttribute(k, new THREE.Float32BufferAttribute(v, n)); g.setIndex(I); g.computeBoundingSphere(); return { g, x: mx, y: my, box: [x0, y0, x1, y1] };
}

export class Screens {
  /** rows: the screens of Times Square; boards: signs all over the city, both as in hung(). */
  constructor(rows, boards, small) {
    this.object = new THREE.Group(); this.small = small; const { g, x, y, box } = hung(rows, 1.35); this.x = x; this.y = y;
    this.now = { value: 0 }; this.map = { value: null }; const uniforms = this.uniforms = { uNow: this.now, uSheet: this.map, uDay: shared.uDay, uAir: shared.uAir, uAirSun: shared.uAirSun, uSunWay: shared.uSunWay, uAirFrom: shared.uAirFrom, uFilm: light.uFilm, uFrame: light.uFrame };
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms, vertexShader: `attribute vec2 at, size; attribute vec3 about; varying vec2 vAt, vSize; varying vec3 vAbout, vRay; void main() { vAt = at; vSize = size; vAbout = about; vec4 p = modelMatrix * vec4(position, 1.); vRay = p.xyz - cameraPosition; gl_Position = projectionMatrix * viewMatrix * p; }`,
      fragmentShader: `${SHOW} void main() {
        vec3 c; bool print = vAbout.y > 1.5; float id = floor(vAbout.x + .5), w = max(length(dFdx(vAt)), length(dFdy(vAt))) * .8;   // rounded: a varying is never quite whole, and the dice below would fall differently in every pixel
        if (vAbout.z > .5) c = vec3(.012, .013, .015) * (1. + 4. * uDay);
        else if (print) {   // paper or cloth: the sun lights it by day, a row of lamps along its foot at night
          vec3 n = normalize(cross(dFdx(vRay), dFdy(vRay))); vec2 e = min(vAt, vSize - vAt); c = advert(id * 3., vAt, vSize, 3. + id * 7., w); c = mix(vec3(.80, .79, .76), c, smoothstep(.10, .10 + max(w, .01), min(e.x, e.y))) * .82;
          c *= mix((.20 + .42 * exp(-vAt.y * .22)) * vec3(1., .93, .80), vec3(.40 + .62 * max(dot(n, uSunWay), 0.)), uDay); c = film(c);
        }
        else {
          float t = uNow + id * 1.37, turn = floor(t / 7.), part = fract(t / 7.) * 7., k = smoothstep(0., .55, part); vec2 p = vAt; float now = mod(turn, 3.) + id * 3., was = mod(turn - 1., 3.) + id * 3.; bool ribbon = vSize.x > vSize.y * 6.;
          if (ribbon) c = advert(id * 3., p, vSize, t, w); else { bool slide = mod(id, 2.) < 1.; float edge = slide ? p.x / vSize.x : 1. - p.y / vSize.y; c = advert(edge < k ? now : was, p, vSize, edge < k ? t : t, w); }
          vec2 d = vAt / .045; float near = 1. - smoothstep(.25, .55, w / .045); if (near > 0.) c *= mix(1., 1.35 * smoothstep(.50, .22, length(fract(d) - .5)), near * .8);   // single lamps, from close by
          { vec2 b = abs(fract(vAt / 1.92) - .5) * 1.92; c *= 1. - .10 * smoothstep(.945, .96, max(b.x, b.y)) * (1. - smoothstep(.02, .08, w)); }   // it is made of panels
          c = c * c * (3. - 2. * min(c, vec3(1.))) * .55 + c * .45; c = max(c, 0.) * mix(1.35, .95, uDay) + .03 * uDay;
        }
        gl_FragColor = vec4(aired(c, vRay), 1.);
        #include <colorspace_fragment>
      }` })); m.position.set(x, 0, -y); this.object.add(m); this.mesh = m; this.glow(rows, ...box);
    if (boards?.length) { const b = hung(boards, .4), all = this.boards = new THREE.Mesh(b.g, m.material); all.position.set(b.x, 0, -b.y); this.object.add(all); }
  }
  /** The light the screens throw on the ground, added up once for a coarse grid; it brightens what is there. */
  glow(rows, x0, y0, x1, y1) {
    const pad = 45, step = 5; x0 -= pad; y0 -= pad; x1 += pad; y1 += pad; const n = Math.ceil((x1 - x0) / step), m = Math.ceil((y1 - y0) / step), data = new Uint8Array(n * m * 4);
    for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) {
      const x = x0 + (i + .5) * step, y = y0 + (j + .5) * step, c = [0, 0, 0]; for (const [ax, ay, bx, by, low, high, , seed] of rows) { const w = Math.hypot(bx - ax, by - ay), nx = (by - ay) / w, ny = -(bx - ax) / w, dx = x - (ax + bx) / 2, dy = y - (ay + by) / 2, z = (low + high) / 2, out = dx * nx + dy * ny; if (out < 0) continue; const d2 = dx * dx + dy * dy + z * z + w * 2, k = w * (high - low) * out * z / (d2 * d2) * 1.1, h = Math.abs(Math.sin((seed * 3 + 1) * 12.9898) * 43758.5453) % 1; for (let q = 0; q < 3; q++) c[q] += k * (.45 + .55 * Math.max(0, Math.min(1, Math.abs(((h + [1, .667, .333][q]) % 1) * 6 - 3) - 1))); }
      const edge = Math.min(1, Math.min(i, j, n - 1 - i, m - 1 - j) / 5); for (let q = 0; q < 3; q++) data[(j * n + i) * 4 + q] = Math.min(255, 255 * (1 - Math.exp(-c[q] * 1.6)) * edge);
    }
    const t = new THREE.DataTexture(data, n, m); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; const g = new THREE.PlaneGeometry(x1 - x0, y1 - y0).rotateX(-Math.PI / 2);
    const mesh = this.pool = new THREE.Mesh(g, floored(new THREE.ShaderMaterial({ transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.DstColorFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: { uMap: { value: t }, uDay: shared.uDay, uNow: this.now }, vertexShader: `varying vec2 vAt; void main() { vAt = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`, fragmentShader: `uniform sampler2D uMap; uniform float uDay, uNow; varying vec2 vAt; void main() { vec3 c = texture2D(uMap, vec2(vAt.x, vAt.y)).rgb; gl_FragColor = vec4(c * mix(1.9, .05, uDay) * (.93 + .07 * sin(uNow * 1.3 + vAt.y * 9.)), 1.); }` }))); mesh.position.set((x0 + x1) / 2, 0, -(y0 + y1) / 2); mesh.renderOrder = -9; this.object.add(mesh);
  }
  update(camera, on, ms) {
    const h = camera.position.y, d = Math.hypot(camera.position.x - this.x, camera.position.z + this.y), here = d < 9000, all = !!this.boards && h < (this.small ? 700 : 2600); this.object.visible = on && (here || all); if (!this.object.visible) return;
    this.now.value = ms / 1000 % 4200; if (!this.map.value && (d < 7000 || all)) this.map.value = sheet(this.small ? 1024 : 2048); this.mesh.visible = here; this.pool.visible = d < 2500 && h < 1500; if (this.boards) this.boards.visible = all;
  }
}
